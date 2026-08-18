"""Étape 2 : résolution ELI et téléchargement des manifestations EUR-Lex."""
from __future__ import annotations

from enum import Enum
import re
import os
import zipfile
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import requests
from bs4 import BeautifulSoup
from joblib import Parallel, delayed

import config
from modules.http_client import build_session
from modules.rts_download import (
    CELEX_CODE_TO_TYPE,
    TYPE_TO_CELEX_CODE,
    build_eurlex_pdf_url,
)


TYPE_TO_ELI_CANDIDATES = {
    "regulation": ("reg", "reg_del", "reg_impl"),
    "delegated regulation": ("reg_del", "reg"),
    "implementing regulation": ("reg_impl", "reg"),
    "directive": ("dir", "dir_del", "dir_impl"),
    "delegated directive": ("dir_del", "dir"),
    "implementing directive": ("dir_impl", "dir"),
    "decision": ("dec",),
}


def _today() -> str:
    return date.today().isoformat()


def _eli_candidates(doc_type: str) -> tuple[str, ...]:
    key = str(doc_type).strip().lower()
    if key in TYPE_TO_ELI_CANDIDATES:
        return TYPE_TO_ELI_CANDIDATES[key]

    # Accepte aussi les tokens ELI déjà normalisés.
    if key in {"reg", "reg_del", "reg_impl", "dir", "dir_del", "dir_impl", "dec"}:
        return (key,)

    raise ValueError(f"Type ELI non supporté : {doc_type!r}")


def _legal_resources(soup: BeautifulSoup) -> list[str]:
    urls = []
    for tag in soup.find_all("meta", attrs={"typeof": "eli:LegalResource"}):
        about = tag.get("about")
        if about:
            urls.append(about)
    return urls


def is_in_force_eli(
    eli_url: str,
    proxies: Optional[dict] = None,
    timeout=None,
    session: Optional[requests.Session] = None,
) -> bool:
    own_session = session is None
    session = session or build_session(proxies)

    try:
        response = session.get(
            eli_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        if not _legal_resources(soup):
            return False

        in_force_meta = soup.find("meta", attrs={"property": "eli:in_force"})
        if in_force_meta is None:
            # P1-06L6B: dated consolidated ELI pages may omit eli:in_force.
            # In that narrow case, reuse an explicit status from the same
            # act's original /oj representation instead of assuming True.
            if _resource_expression_date(eli_url) is not None:
                oj_url = eli_url.rstrip("/").rsplit("/", 1)[0] + "/oj"

                try:
                    oj_response = session.get(
                        oj_url,
                        timeout=timeout or config.REQUEST_TIMEOUT,
                        headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
                    )
                    oj_response.raise_for_status()
                    oj_soup = BeautifulSoup(oj_response.text, "lxml")

                    if _legal_resources(oj_soup):
                        oj_meta = oj_soup.find(
                            "meta",
                            attrs={"property": "eli:in_force"},
                        )

                        if oj_meta is not None:
                            oj_status = (
                                oj_meta.get("resource")
                                or oj_meta.get("content")
                                or ""
                            )
                            return str(oj_status).lower().endswith(
                                "inforce-inforce"
                            )

                except requests.RequestException:
                    # Out of scope for L6B: preserve the historical fallback
                    # when the /oj status cannot be obtained.
                    pass

            return True

        status = (
            in_force_meta.get("resource")
            or in_force_meta.get("content")
            or ""
        )
        return str(status).lower().endswith("inforce-inforce")

    finally:
        if own_session:
            session.close()


def _resource_expression_date(resource_url: str) -> Optional[date]:
    matches = re.findall(
        r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)",
        str(resource_url),
    )

    for value in reversed(matches):
        try:
            return date.fromisoformat(value)
        except ValueError:
            continue

    return None


class InForceStatus(str, Enum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


def get_in_force_status_eli(
    eli_url: str,
    proxies: Optional[dict] = None,
    timeout=None,
    session: Optional[requests.Session] = None,
) -> InForceStatus:
    own_session = session is None
    session = session or build_session(proxies)

    def status_from_soup(soup: BeautifulSoup) -> InForceStatus:
        if not _legal_resources(soup):
            return InForceStatus.UNKNOWN

        in_force_meta = soup.find(
            "meta",
            attrs={"property": "eli:in_force"},
        )

        if in_force_meta is None:
            return InForceStatus.UNKNOWN

        status = (
            in_force_meta.get("resource")
            or in_force_meta.get("content")
            or ""
        )

        normalized = str(status).lower()

        if normalized.endswith("inforce-inforce"):
            return InForceStatus.TRUE

        if normalized.endswith("inforce-notinforce"):
            return InForceStatus.FALSE

        return InForceStatus.UNKNOWN

    try:
        response = session.get(
            eli_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        direct_status = status_from_soup(soup)

        if direct_status is not InForceStatus.UNKNOWN:
            return direct_status

        if _resource_expression_date(eli_url) is None:
            return InForceStatus.UNKNOWN

        oj_url = eli_url.rstrip("/").rsplit("/", 1)[0] + "/oj"
        oj_response = session.get(
            oj_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
        oj_response.raise_for_status()

        oj_soup = BeautifulSoup(oj_response.text, "lxml")
        return status_from_soup(oj_soup)

    finally:
        if own_session:
            session.close()

def _is_in_force_eli_confirmed(
    eli_url: str,
    proxies: Optional[dict] = None,
    timeout=None,
    session: Optional[requests.Session] = None,
) -> bool:
    # P1-06N3/N6: ranking requires positive evidence, not historical
    # unknown=>True fallback semantics from public is_in_force_eli().
    own_session = session is None
    session = session or build_session(proxies)

    try:
        response = session.get(
            eli_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        if not _legal_resources(soup):
            return False

        in_force_meta = soup.find(
            "meta",
            attrs={"property": "eli:in_force"},
        )

        if in_force_meta is not None:
            status = (
                in_force_meta.get("resource")
                or in_force_meta.get("content")
                or ""
            )
            return str(status).lower().endswith("inforce-inforce")

        if _resource_expression_date(eli_url) is None:
            return False

        oj_url = eli_url.rstrip("/").rsplit("/", 1)[0] + "/oj"
        oj_response = session.get(
            oj_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
        oj_response.raise_for_status()

        oj_soup = BeautifulSoup(oj_response.text, "lxml")

        if not _legal_resources(oj_soup):
            return False

        oj_meta = oj_soup.find(
            "meta",
            attrs={"property": "eli:in_force"},
        )

        if oj_meta is None:
            return False

        oj_status = (
            oj_meta.get("resource")
            or oj_meta.get("content")
            or ""
        )

        return str(oj_status).lower().endswith("inforce-inforce")

    finally:
        if own_session:
            session.close()


def _select_dated_eli_resource(
    resources: list[str],
    reference_date: str,
    proxies: Optional[dict],
    session: requests.Session,
) -> tuple[Optional[str], bool]:
    # Returns (selection, handled).
    try:
        reference = date.fromisoformat(str(reference_date))
    except ValueError:
        return None, False

    dated: list[tuple[date, str]] = []

    for resource in resources:
        expression_date = _resource_expression_date(resource)
        if expression_date is None:
            return None, False
        dated.append((expression_date, resource))

    eligible = [
        row
        for row in dated
        if row[0] <= reference
    ]

    if not eligible:
        return None, True

    eligible.sort(
        key=lambda row: (row[0], row[1]),
        reverse=True,
    )

    for _, eli_url in eligible:
        try:
            if _is_in_force_eli_confirmed(
                eli_url,
                proxies=proxies,
                session=session,
            ):
                return eli_url, True
        except requests.RequestException:
            continue

    return eligible[0][1], True



class _EliResolutionStatus(str, Enum):
    RESOLVED = "resolved"
    CONFIRMED_NOT_FOUND = "confirmed_not_found"
    TRANSIENT_FAILURE = "transient_failure"
    INDETERMINATE = "indeterminate"


class _EliResolutionError(requests.RequestException):
    def __init__(
        self,
        status: _EliResolutionStatus,
        message: str,
        *,
        cause: Optional[BaseException] = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.cause = cause

    def __reduce__(self):
        # BaseException normally reconstructs subclasses from ``self.args``.
        # This class requires (status, message), while RequestException.args
        # historically contains only ``message``. Supply constructor arguments
        # explicitly and preserve the instance dictionary so ``status`` and the
        # optional ``cause`` survive process transport.
        return (
            type(self),
            (self.status, str(self)),
            self.__dict__,
        )


def _eli_celex_id(
    doc_type: str,
    year: int,
    number: int,
) -> Optional[str]:
    candidates = _eli_candidates(doc_type)
    if not candidates:
        return None

    first = str(candidates[0]).lower()

    if first.startswith("reg"):
        code = "R"
    elif first.startswith("dir"):
        code = "L"
    elif first.startswith("dec"):
        code = "D"
    else:
        return None

    return f"3{int(year):04d}{code}{int(number):04d}"


def _confirm_celex_after_eli_absence(
    doc_type: str,
    year: int,
    number: int,
    *,
    timeout,
    session: requests.Session,
) -> tuple[_EliResolutionStatus, Optional[BaseException]]:
    celex_id = _eli_celex_id(doc_type, year, number)

    if not celex_id:
        return _EliResolutionStatus.INDETERMINATE, None

    source_url = (
        "https://publications.europa.eu/resource/celex/"
        f"{celex_id}"
    )

    try:
        response = session.get(
            source_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "application/rdf+xml"},
        )
    except requests.RequestException as exc:
        return _EliResolutionStatus.TRANSIENT_FAILURE, exc

    if response.status_code == 404:
        return _EliResolutionStatus.CONFIRMED_NOT_FOUND, None

    if (
        response.status_code in {408, 425, 429}
        or 500 <= response.status_code <= 599
    ):
        error = requests.HTTPError(
            f"Temporary CELEX verification HTTP {response.status_code} for {source_url}",
            response=response,
        )
        return _EliResolutionStatus.TRANSIENT_FAILURE, error

    try:
        response.raise_for_status()
    except requests.RequestException as exc:
        return _EliResolutionStatus.INDETERMINATE, exc

    try:
        _validate_rdf_notice_bytes(response.content, source_url)
    except ValueError as exc:
        return _EliResolutionStatus.INDETERMINATE, exc

    if celex_id.encode("ascii") not in response.content:
        return (
            _EliResolutionStatus.INDETERMINATE,
            ValueError(
                f"CELLAR RDF response does not confirm requested CELEX {celex_id}"
            ),
        )

    return _EliResolutionStatus.INDETERMINATE, None



def _eli_base_legal_identity(
    eli_url: str,
) -> Optional[tuple[str, int, int]]:
    """Extract base ELI legal identity as (kind, year, number)."""
    match = re.search(
        r"/eli/"
        r"(?P<kind>"
        r"reg(?:_del|_impl)?"
        r"|dir(?:_del|_impl)?"
        r"|dec(?:_del|_impl)?"
        r")/"
        r"(?P<year>\d{4})/"
        r"(?P<number>\d+)"
        r"(?:/|$)",
        str(eli_url),
        re.IGNORECASE,
    )
    if not match:
        return None

    return (
        match.group("kind").lower().split("_", 1)[0],
        int(match.group("year")),
        int(match.group("number")),
    )


def _requested_eli_base_legal_identity(
    doc_type: str,
    year: int,
    number: int,
) -> tuple[str, int, int]:
    """Return the base ELI identity implied by the requested tuple."""
    candidates = _eli_candidates(doc_type)
    if not candidates:
        raise ValueError(
            f"No ELI candidate for document type {doc_type!r}"
        )

    return (
        str(candidates[0]).lower().split("_", 1)[0],
        int(year),
        int(number),
    )


def _eli_resource_matches_request(
    eli_url: str,
    doc_type: str,
    year: int,
    number: int,
) -> bool:
    """Return True iff the selected persistent ELI identifies the request."""
    actual = _eli_base_legal_identity(eli_url)
    if actual is None:
        return False

    expected = _requested_eli_base_legal_identity(
        doc_type,
        year,
        number,
    )
    return actual == expected


def _find_eli_once(
    doc_type: str,
    year: int,
    number: int,
    proxies: Optional[dict],
    timeout,
    core_url: str,
    reference_date: str,
    session: requests.Session,
) -> tuple[
    _EliResolutionStatus,
    Optional[str],
    Optional[BaseException],
]:
    candidates = _eli_candidates(doc_type)
    not_found_count = 0
    saw_transient = False
    saw_indeterminate = False
    last_error: Optional[BaseException] = None

    for eli_type in candidates:
        url = (
            f"{core_url}/{eli_type}/"
            f"{int(year)}/{int(number)}/"
            f"{reference_date}"
        )

        try:
            response = session.get(
                url,
                timeout=timeout or config.REQUEST_TIMEOUT,
                headers={
                    "Accept":
                        "text/html,"
                        "application/xhtml+xml,"
                        "*/*;q=0.8"
                },
            )
            if response.status_code == 202:
                raise requests.HTTPError(
                    f"Temporary ELI HTTP 202 for {url}"
                )

        except requests.RequestException as exc:
            saw_transient = True
            last_error = exc
            continue

        if response.status_code == 404:
            not_found_count += 1
            continue

        if (
            response.status_code in {408, 425, 429}
            or 500 <= response.status_code <= 599
        ):
            saw_transient = True
            last_error = requests.HTTPError(
                f"Temporary ELI HTTP {response.status_code} for {url}",
                response=response,
            )
            continue

        try:
            response.raise_for_status()
        except requests.RequestException as exc:
            saw_indeterminate = True
            last_error = exc
            continue

        soup = BeautifulSoup(response.text, "lxml")
        resources = _legal_resources(soup)

        resources = [
            resource
            for resource in resources
            if _eli_resource_matches_request(
                resource,
                doc_type,
                year,
                number,
            )
        ]

        if not resources:
            saw_indeterminate = True
            last_error = ValueError(
                "Successful ELI response contains no eli:LegalResource "
                "matching requested legal identity "
                f"{doc_type}/{year}/{number}: {url}"
            )
            continue

        if not resources:
            saw_indeterminate = True
            last_error = ValueError(
                f"Successful ELI response contains no eli:LegalResource metadata: {url}"
            )
            continue

        try:
            reference = date.fromisoformat(str(reference_date))
        except ValueError:
            reference = None

        if reference is not None:
            resources = [
                resource
                for resource in resources
                if (
                    (expression_date := _resource_expression_date(resource))
                    is None
                    or expression_date <= reference
                )
            ]

            if not resources:
                saw_indeterminate = True
                last_error = ValueError(
                    f"ELI resources exist but none is eligible at reference date "
                    f"{reference_date}: {url}"
                )
                continue

        dated_resources = [
            resource
            for resource in resources
            if _resource_expression_date(resource) is not None
        ]

        if dated_resources:
            resources = dated_resources

        if len(resources) == 1:
            resource = resources[0]
            expression_date = _resource_expression_date(resource)

            if expression_date is not None:
                try:
                    reference = date.fromisoformat(str(reference_date))
                except ValueError:
                    reference = None

                if (
                    reference is not None
                    and expression_date > reference
                ):
                    saw_indeterminate = True
                    last_error = ValueError(
                        f"Selected ELI resource is after reference date "
                        f"{reference_date}: {resource}"
                    )
                    continue

            return _EliResolutionStatus.RESOLVED, resource, None

        selection, handled = _select_dated_eli_resource(
            resources,
            str(reference_date),
            proxies,
            session,
        )

        if handled:
            if selection is not None:
                return _EliResolutionStatus.RESOLVED, selection, None

            saw_indeterminate = True
            last_error = ValueError(
                f"Dated ELI resources were handled but no eligible selection "
                f"was produced for {url}"
            )
            continue

        for eli_url in reversed(resources):
            try:
                if is_in_force_eli(
                    eli_url,
                    proxies=proxies,
                    session=session,
                ):
                    return _EliResolutionStatus.RESOLVED, eli_url, None
            except requests.RequestException as exc:
                saw_transient = True
                last_error = exc
                continue

        return _EliResolutionStatus.RESOLVED, resources[-1], None

    if saw_transient:
        return _EliResolutionStatus.TRANSIENT_FAILURE, None, last_error

    if saw_indeterminate:
        return _EliResolutionStatus.INDETERMINATE, None, last_error

    if candidates and not_found_count == len(candidates):
        status, error = _confirm_celex_after_eli_absence(
            doc_type,
            year,
            number,
            timeout=timeout,
            session=session,
        )
        return status, None, error

    return _EliResolutionStatus.INDETERMINATE, None, last_error


def find_eli(
    doc_type: str,
    year: int,
    number: int,
    proxies: Optional[dict] = None,
    max_recursion: int = config.ELI_MAX_RECURSION,
    recursion_depth: int = 0,
    timeout=None,
    core_url: str = config.ELI_BASE_URL,
    reference_date: Optional[str] = None,
    session: Optional[requests.Session] = None,
) -> Optional[str]:
    # Recherche la version ELI valable à la date de référence.
    # P1-06W3: None is reserved for a confirmed absence.
    reference_date = (
        reference_date
        or config.REFERENCE_DATE
        or _today()
    )

    own_session = session is None
    base_session = session or build_session(proxies)
    current_session = base_session
    retry_sessions: list[requests.Session] = []

    try:
        current_depth = max(0, int(recursion_depth))
        max_depth = max(current_depth, int(max_recursion))

        while True:
            status, resolved_url, error = _find_eli_once(
                doc_type,
                int(year),
                int(number),
                proxies,
                timeout,
                core_url,
                str(reference_date),
                current_session,
            )

            if status is _EliResolutionStatus.RESOLVED:
                return resolved_url

            if status is _EliResolutionStatus.CONFIRMED_NOT_FOUND:
                return None

            if current_depth >= max_depth:
                message = (
                    "ELI resolution did not reach a definitive result for "
                    f"{doc_type}/{year}/{number}: {status.value}"
                )
                raise _EliResolutionError(
                    status,
                    message,
                    cause=error,
                ) from error

            current_depth += 1

            if isinstance(base_session, requests.Session):
                retry_session = build_session(proxies)
                retry_sessions.append(retry_session)
                current_session = retry_session

                import time

                time.sleep(
                    min(
                        2 ** max(0, current_depth - 1),
                        8,
                    )
                )
            else:
                current_session = base_session

    finally:
        for retry_session in retry_sessions:
            retry_session.close()

        if own_session:
            base_session.close()


def _parse_manifestations(
    notice_soup: BeautifulSoup,
) -> Dict[Tuple[str, str], List[str]]:
    manifestation_types = {
        "fmx4": "xml",
        "pdfa1a": "pdf",
        "pdfa2a": "pdf",
        "xhtml": "html",
    }

    content_urls: Dict[Tuple[str, str], List[str]] = {}
    notice_tag = notice_soup.find("notice")
    if notice_tag is None:
        return content_urls

    for tag in notice_tag.find_all("manifestation"):
        manifest_type = tag.get("manifestation-type")
        if manifest_type not in manifestation_types:
            continue

        key = (manifestation_types[manifest_type], manifest_type)
        urls: List[str] = []

        for item in tag.find_all("manifestation_has_item"):
            sameas = item.find("sameas")
            value = sameas.find("value") if sameas else None
            if value and value.get_text(strip=True):
                urls.append(value.get_text(strip=True))

        if urls:
            content_urls[key] = urls

    return content_urls


def _safe_filename_from_url(url: str, fallback: str) -> str:
    name = url.rstrip("/").split("/")[-1].split("?")[0]
    return name or fallback


# P2-04S2 — CELLAR / streaming / terminal availability / audit helpers.
_CELLAR_RESOURCE_BASE = "https://publications.europa.eu/resource"
_CELLAR_SPARQL_ENDPOINT = "https://publications.europa.eu/webapi/rdf/sparql"
_CELLAR_FORMAT_PREFERENCES = {
    "xml": ("fmx4", "fmx3", "fmx2"),
    "pdf": ("pdfa2a", "pdfa1a", "pdf"),
    "html": ("xhtml", "html"),
}
_STAGE2_TERMINAL_CLASSIFICATIONS = {
    "ENGLISH_CONSOLIDATION_NOT_AVAILABLE",
    "ENGLISH_PDF_MANIFESTATION_NOT_AVAILABLE",
}
_STAGE2_AUDIT_SHEETS = (
    "Run_Summary",
    "Stage2_Documents",
    "Stage2_Attempts",
    "Stage2_Formats",
    "Stage2_Decisions",
    "Evidence",
    "Audit_Definitions",
)
_FORMEX_SEMANTIC_ROOTS = {
    "DOC",
    "ACT",
    "CONS.ACT",
    "CONS.DOC",
    "ANNEX",
    "CONS.ANNEX",
    "ARTICLE",
    "ART",
    "PUBLICATION",
}
_CELLAR_CELEX_RE = re.compile(
    r"\b[03]\d{4}[A-Z]\d{4}(?:-\d{8})?\b",
    re.IGNORECASE,
)
_CELLAR_WORK_URI_RE = re.compile(
    rb"https?://publications\.europa\.eu/resource/cellar/"
    rb"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    rb"[0-9a-fA-F]{4}-[0-9a-fA-F]{12})(?![.\w])"
)


def _cellar_base_celex(
    doc_type: str,
    year: int,
    number: int,
) -> str:
    key = str(doc_type).strip().casefold()

    if (
        "regulation" in key
        or key in {"reg", "reg_del", "reg_impl"}
    ):
        descriptor = "R"
    elif (
        "directive" in key
        or key in {"dir", "dir_del", "dir_impl"}
    ):
        descriptor = "L"
    elif (
        "decision" in key
        or key in {"dec", "dec_del", "dec_impl"}
    ):
        descriptor = "D"
    else:
        raise ValueError(
            f"Unsupported CELEX derivation type: {doc_type!r}"
        )

    return (
        f"3{int(year):04d}"
        f"{descriptor}"
        f"{int(number):04d}"
    )


def _cellar_consolidation_candidates(
    base_celex: str,
    identifiers: List[str],
    reference_date: str,
) -> List[str]:
    compact = str(reference_date).replace("-", "")
    if not re.fullmatch(r"\d{8}", compact):
        raise ValueError(
            f"Invalid reference date: {reference_date!r}"
        )

    stem = str(base_celex).upper()[1:]
    rows: List[Tuple[str, str]] = []

    for value in identifiers:
        upper = str(value).upper()

        if (
            not upper.startswith("0")
            or "-" not in upper
        ):
            continue

        celex_part, date_part = upper.rsplit("-", 1)

        if celex_part[1:] != stem:
            continue

        if not re.fullmatch(r"\d{8}", date_part):
            continue

        if date_part <= compact:
            rows.append(
                (date_part, upper)
            )

    return [
        value
        for _, value
        in sorted(set(rows))
    ]


def _cellar_request_meta(
    *,
    provider: str,
    route: str,
    url: str,
    response=None,
    classification: str,
    started_at: str = "",
    elapsed_seconds: Optional[float] = None,
    error: Optional[str] = None,
) -> dict:
    return {
        "provider": provider,
        "route": route,
        "url": str(url),
        "http_status": (
            int(response.status_code)
            if response is not None
            and getattr(response, "status_code", None) is not None
            else None
        ),
        "content_type": (
            response.headers.get("Content-Type")
            if response is not None
            else None
        ),
        "content_length": (
            response.headers.get("Content-Length")
            if response is not None
            else None
        ),
        "classification": classification,
        "started_at": started_at,
        "elapsed_seconds": elapsed_seconds,
        "error": error,
    }


def _cellar_select_exact_identity(
    doc_type: str,
    year: int,
    number: int,
    session: requests.Session,
    reference_date: Optional[str] = None,
) -> dict:
    from urllib.parse import unquote

    selected_reference_date = str(
        reference_date
        or getattr(config, "REFERENCE_DATE", None)
        or _today()
    )

    base_celex = _cellar_base_celex(
        doc_type,
        int(year),
        int(number),
    )

    url = (
        f"{_CELLAR_RESOURCE_BASE}/celex/"
        f"{base_celex}"
    )

    response = session.get(
        url,
        headers={
            "Accept": "application/rdf+xml;notice=tree",
            "Accept-Language": "eng",
        },
        timeout=config.REQUEST_TIMEOUT,
        allow_redirects=True,
    )

    if response.status_code != 200:
        raise requests.HTTPError(
            "CELLAR base tree notice unavailable "
            f"for {base_celex}: HTTP {response.status_code}",
            response=response,
        )

    body = response.content or b""
    if not body:
        raise ValueError(
            f"Empty CELLAR base tree notice for {base_celex}"
        )

    text = unquote(
        body.decode(
            "utf-8",
            errors="replace",
        )
    )

    identifiers = sorted({
        match.group(0).upper()
        for match in _CELLAR_CELEX_RE.finditer(text)
    })

    candidates = (
        _cellar_consolidation_candidates(
            base_celex,
            identifiers,
            selected_reference_date,
        )
    )

    selected_celex = (
        candidates[-1]
        if candidates
        else base_celex
    )

    return {
        "base_celex": base_celex,
        "selected_celex": selected_celex,
        "selected_is_consolidated": (
            selected_celex != base_celex
        ),
        "reference_date": selected_reference_date,
        "consolidated_candidates": candidates,
        "notice_identifiers": identifiers,
        "attempt": _cellar_request_meta(
            provider="CELLAR",
            route="BASE_TREE_NOTICE",
            url=url,
            response=response,
            classification="CELLAR_BASE_TREE_200",
        ),
    }


def _cellar_exact_identity_route(
    selected_celex: str,
) -> dict:
    from urllib.parse import quote

    selected = str(
        selected_celex
    ).upper()

    match = re.fullmatch(
        r"0(\d{4}[A-Z]\d{4})-(\d{8})",
        selected,
    )

    if match:
        production_system_id = (
            f"{match.group(1)}/"
            f"{match.group(2)}"
        )
        return {
            "production_system":
                "consolidation",
            "production_system_id":
                production_system_id,
            "url": (
                f"{_CELLAR_RESOURCE_BASE}/"
                f"consolidation/"
                f"{quote(production_system_id, safe='')}"
                "?language=eng"
            ),
        }

    return {
        "production_system": "celex",
        "production_system_id": selected,
        "url": (
            f"{_CELLAR_RESOURCE_BASE}/celex/"
            f"{quote(selected, safe='')}"
            "?language=eng"
        ),
    }


def _cellar_resolve_exact_work(
    selected_celex: str,
    session: requests.Session,
) -> dict:
    route = _cellar_exact_identity_route(
        selected_celex
    )

    response = session.get(
        route["url"],
        headers={
            "Accept":
                "application/xml;notice=identifiers",
            "Accept-Language": "eng",
        },
        timeout=config.REQUEST_TIMEOUT,
        allow_redirects=True,
    )

    if not (
        200
        <= int(response.status_code)
        < 300
    ):
        raise requests.HTTPError(
            "CELLAR identifiers notice unavailable "
            f"for {selected_celex}: "
            f"HTTP {response.status_code}",
            response=response,
        )

    body = response.content or b""
    uuids = sorted({
        match.decode(
            "ascii"
        ).lower()
        for match
        in _CELLAR_WORK_URI_RE.findall(
            body
        )
    })

    if len(uuids) != 1:
        raise ValueError(
            "Exact selected identity did not resolve "
            "to exactly one CELLAR Work: "
            f"{selected_celex} -> {uuids!r}"
        )

    work_uri = (
        "http://publications.europa.eu/"
        f"resource/cellar/{uuids[0]}"
    )

    return {
        **route,
        "cellar_work_uri": work_uri,
        "attempt": _cellar_request_meta(
            provider="CELLAR",
            route="EXACT_IDENTIFIERS_NOTICE",
            url=route["url"],
            response=response,
            classification="CELLAR_EXACT_WORK_RESOLVED",
        ),
    }


def _cellar_normalize_format(
    value: Optional[str],
) -> str:
    raw = str(
        value or ""
    ).strip().lower()

    for token in (
        "fmx4",
        "fmx3",
        "fmx2",
        "pdfa2a",
        "pdfa1a",
        "pdf",
        "xhtml",
        "html",
    ):
        if (
            raw == token
            or raw.endswith("/" + token)
            or raw.endswith("#" + token)
            or raw.endswith("=" + token)
        ):
            return token

    return raw


def _cellar_eng_manifestations(
    work_uri: str,
    session: requests.Session,
) -> dict:
    query = f"""
PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
PREFIX purl: <http://purl.org/dc/elements/1.1/>

SELECT DISTINCT
    ?expr
    ?langCode
    ?manif
    (STR(?format) AS ?format)
WHERE {{
    VALUES ?work {{ <{work_uri}> }}
    ?expr cdm:expression_belongs_to_work ?work ;
          cdm:expression_uses_language ?lang .
    ?lang purl:identifier ?langCode .
    ?manif cdm:manifestation_manifests_expression ?expr ;
           cdm:manifestation_type ?format .
}}
ORDER BY ?langCode ?format ?manif
LIMIT 10000
""".strip()

    response = session.get(
        _CELLAR_SPARQL_ENDPOINT,
        params={
            "query": query,
            "format":
                "application/sparql-results+json",
        },
        headers={
            "Accept":
                "application/sparql-results+json"
        },
        timeout=config.REQUEST_TIMEOUT,
        allow_redirects=True,
    )
    response.raise_for_status()

    payload = response.json()
    bindings = (
        (payload.get("results") or {})
        .get("bindings")
        or []
    )

    rows = []

    for binding in bindings:
        row = {
            key: str(
                (binding.get(key) or {})
                .get("value")
                or ""
            )
            for key in (
                "expr",
                "langCode",
                "manif",
                "format",
            )
        }
        row["format"] = (
            _cellar_normalize_format(
                row["format"]
            )
        )
        rows.append(row)

    eng_rows = [
        row
        for row in rows
        if str(
            row.get("langCode")
            or ""
        ).upper() == "ENG"
    ]

    eng_formats = sorted({
        str(row.get("format") or "")
        for row in eng_rows
        if row.get("format")
    })

    eng_expressions = sorted({
        str(row.get("expr") or "")
        for row in eng_rows
        if row.get("expr")
    })

    return {
        "rows": rows,
        "eng_rows": eng_rows,
        "eng_formats": eng_formats,
        "eng_expression_exists": bool(
            eng_expressions
        ),
        "eng_expression_count": len(
            eng_expressions
        ),
        "all_expression_count": len({
            str(row.get("expr") or "")
            for row in rows
            if row.get("expr")
        }),
        "eng_pdf_manifestation_exists": any(
            fmt in {
                "pdfa2a",
                "pdfa1a",
                "pdf",
            }
            for fmt in eng_formats
        ),
        "attempt": _cellar_request_meta(
            provider="CELLAR",
            route="WEMI_SPARQL",
            url=_CELLAR_SPARQL_ENDPOINT,
            response=response,
            classification=(
                "CELLAR_WEMI_ROWS"
                if rows
                else "CELLAR_WEMI_ZERO_ROWS"
            ),
        ),
    }


def _validate_formex_package(
    path: Path,
) -> dict:
    from collections import Counter
    import xml.etree.ElementTree as ElementTree

    result = {
        "valid": False,
        "family": None,
        "member_count": 0,
        "xml_member_count": 0,
        "parseable_xml_member_count": 0,
        "semantic_xml_member_count": 0,
        "asset_count": 0,
        "root_counts": {},
        "error": None,
    }

    if (
        not path.is_file()
        or path.stat().st_size == 0
    ):
        result["family"] = "EMPTY"
        return result

    if zipfile.is_zipfile(path):
        result["family"] = "ZIP"
        roots = Counter()

        try:
            with zipfile.ZipFile(
                path,
                "r",
            ) as archive:
                infos = [
                    info
                    for info
                    in archive.infolist()
                    if not info.is_dir()
                ]

                result[
                    "member_count"
                ] = len(infos)

                xml_count = 0
                parseable = 0
                semantic = 0
                assets = 0

                for info in infos:
                    suffix = (
                        Path(
                            info.filename
                        ).suffix.lower()
                    )

                    if suffix in {
                        ".tif",
                        ".tiff",
                        ".png",
                        ".jpg",
                        ".jpeg",
                        ".gif",
                        ".svg",
                    }:
                        assets += 1

                    if suffix != ".xml":
                        continue

                    xml_count += 1

                    try:
                        with archive.open(
                            info,
                            "r",
                        ) as handle:
                            tree = (
                                ElementTree.parse(
                                    handle
                                )
                            )

                        tag = str(
                            tree.getroot().tag
                        )
                        if "}" in tag:
                            tag = tag.rsplit(
                                "}",
                                1,
                            )[-1]

                        root = tag.upper()
                        roots[root] += 1
                        parseable += 1

                        if (
                            root
                            in _FORMEX_SEMANTIC_ROOTS
                        ):
                            semantic += 1

                    except Exception:
                        continue

                result.update({
                    "xml_member_count":
                        xml_count,
                    "parseable_xml_member_count":
                        parseable,
                    "semantic_xml_member_count":
                        semantic,
                    "asset_count":
                        assets,
                    "root_counts":
                        dict(roots),
                    "valid": bool(
                        xml_count > 0
                        and parseable
                        == xml_count
                        and semantic > 0
                    ),
                })
                return result

        except Exception as exc:
            result["error"] = (
                f"{type(exc).__name__}: "
                f"{exc}"
            )
            return result

    result["family"] = "RAW_XML"

    try:
        tree = ElementTree.parse(
            path
        )
        tag = str(
            tree.getroot().tag
        )
        if "}" in tag:
            tag = tag.rsplit(
                "}",
                1,
            )[-1]

        root = tag.upper()
        result["root_counts"] = {
            root: 1
        }
        result["xml_member_count"] = 1
        result[
            "parseable_xml_member_count"
        ] = 1
        result[
            "semantic_xml_member_count"
        ] = int(
            root
            in _FORMEX_SEMANTIC_ROOTS
        )
        result["valid"] = bool(
            root
            in _FORMEX_SEMANTIC_ROOTS
        )
        return result

    except Exception as exc:
        result["error"] = (
            f"{type(exc).__name__}: {exc}"
        )
        return result


def _cellar_file_family(
    path: Path,
) -> str:
    if (
        not path.is_file()
        or path.stat().st_size == 0
    ):
        return "EMPTY"

    if zipfile.is_zipfile(path):
        return "ZIP"

    with path.open(
        "rb"
    ) as handle:
        head = handle.read(
            65536
        )

    stripped = head.lstrip()
    lowered = stripped.lower()

    if stripped.startswith(
        b"%PDF-"
    ):
        return "PDF"

    if (
        lowered.startswith(
            b"<!doctype html"
        )
        or lowered.startswith(
            b"<html"
        )
        or b"<html"
        in lowered[:65536]
    ):
        return "HTML"

    if (
        head.startswith(
            b"II*\x00"
        )
        or head.startswith(
            b"MM\x00*"
        )
    ):
        return "TIFF"

    if head.startswith(
        b"\x89PNG\r\n\x1a\n"
    ):
        return "PNG"

    if head.startswith(
        b"\xff\xd8\xff"
    ):
        return "JPEG"

    if (
        stripped.startswith(
            b"<?xml"
        )
        or stripped.startswith(
            b"<"
        )
    ):
        return "XML"

    return "OTHER"


def _validate_cellar_collection(
    path: Path,
    required_class: str,
) -> dict:
    required = str(
        required_class
    ).strip().lower()

    if required == "xml":
        return (
            _validate_formex_package(
                path
            )
        )

    family = (
        _cellar_file_family(
            path
        )
    )

    if family == "ZIP":
        result = {
            "valid": False,
            "family": "ZIP",
            "primary_member_count": 0,
            "member_count": 0,
            "error": None,
        }

        try:
            with zipfile.ZipFile(
                path,
                "r",
            ) as archive:
                infos = [
                    info
                    for info
                    in archive.infolist()
                    if not info.is_dir()
                ]
                result[
                    "member_count"
                ] = len(infos)

                primary = 0

                for info in infos:
                    suffix = (
                        Path(
                            info.filename
                        ).suffix.lower()
                    )

                    with archive.open(
                        info,
                        "r",
                    ) as handle:
                        head = handle.read(
                            65536
                        )

                    stripped = (
                        head.lstrip()
                    )
                    lowered = (
                        stripped.lower()
                    )

                    if (
                        required == "pdf"
                        and (
                            suffix == ".pdf"
                            or stripped.startswith(
                                b"%PDF-"
                            )
                        )
                        and stripped.startswith(
                            b"%PDF-"
                        )
                    ):
                        primary += 1

                    if (
                        required == "html"
                        and (
                            suffix
                            in {
                                ".html",
                                ".htm",
                                ".xhtml",
                            }
                            or lowered.startswith(
                                b"<!doctype html"
                            )
                            or lowered.startswith(
                                b"<html"
                            )
                            or b"<html"
                            in lowered[:65536]
                        )
                    ):
                        primary += 1

                result[
                    "primary_member_count"
                ] = primary
                result["valid"] = (
                    primary > 0
                )
                return result

        except Exception as exc:
            result["error"] = (
                f"{type(exc).__name__}: "
                f"{exc}"
            )
            return result

    return {
        "valid": (
            family == "PDF"
            if required == "pdf"
            else family == "HTML"
        ),
        "family": family,
        "primary_member_count": int(
            (
                required == "pdf"
                and family == "PDF"
            )
            or (
                required == "html"
                and family == "HTML"
            )
        ),
        "member_count": 1,
        "error": None,
    }


def _safe_extract_zip(
    archive_path: Path,
    destination: Path,
) -> None:
    destination.mkdir(
        parents=True,
        exist_ok=True,
    )
    root = destination.resolve()

    with zipfile.ZipFile(
        archive_path,
        "r",
    ) as archive:
        for info in archive.infolist():
            candidate = (
                destination
                / info.filename
            ).resolve()

            try:
                candidate.relative_to(
                    root
                )
            except ValueError as exc:
                raise ValueError(
                    "Unsafe ZIP member path: "
                    f"{info.filename}"
                ) from exc

        archive.extractall(
            destination
        )


def _stream_response_to_temp(
    session: requests.Session,
    url: str,
    temp_dir: Path,
    *,
    headers: Optional[dict] = None,
    timeout=None,
    label: str = "",
) -> dict:
    import hashlib
    import shutil
    import tempfile
    import time

    temp_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    started = time.monotonic()
    response = None
    temp_path = None

    result = {
        "label": label,
        "url": str(url),
        "status_code": None,
        "content_type": None,
        "content_length": None,
        "body_bytes": 0,
        "sha256": None,
        "streamed_to_disk": False,
        "disk_preflight_ok": None,
        "classification": "EXCEPTION",
        "error": None,
        "temp_path": None,
        "elapsed_seconds": None,
    }

    try:
        response = session.get(
            url,
            headers=headers or {},
            timeout=(
                timeout
                or config.DOWNLOAD_TIMEOUT
            ),
            allow_redirects=True,
            stream=True,
        )

        result["status_code"] = (
            int(response.status_code)
        )
        result["content_type"] = (
            response.headers.get(
                "Content-Type"
            )
        )
        result["content_length"] = (
            response.headers.get(
                "Content-Length"
            )
        )

        if not (
            200
            <= int(response.status_code)
            < 300
        ):
            result[
                "classification"
            ] = (
                f"HTTP_{response.status_code}"
            )
            return result

        length = None
        try:
            if result[
                "content_length"
            ] is not None:
                length = int(
                    result[
                        "content_length"
                    ]
                )
        except (
            TypeError,
            ValueError,
        ):
            length = None

        free = shutil.disk_usage(
            temp_dir
        ).free

        if length is not None:
            result[
                "disk_preflight_ok"
            ] = (
                free
                >= length
                + 256 * 1024 * 1024
            )

            if not result[
                "disk_preflight_ok"
            ]:
                result[
                    "classification"
                ] = (
                    "INSUFFICIENT_TEMP_DISK"
                )
                return result
        else:
            result[
                "disk_preflight_ok"
            ] = True

        descriptor, name = (
            tempfile.mkstemp(
                prefix=".stage2_",
                suffix=".part",
                dir=temp_dir,
            )
        )
        os.close(
            descriptor
        )
        temp_path = Path(
            name
        )

        hasher = hashlib.sha256()
        total = 0

        with temp_path.open(
            "wb"
        ) as handle:
            for chunk in (
                response.iter_content(
                    chunk_size=1024 * 1024
                )
            ):
                if not chunk:
                    continue
                handle.write(
                    chunk
                )
                hasher.update(
                    chunk
                )
                total += len(
                    chunk
                )

        result[
            "body_bytes"
        ] = total
        result["sha256"] = (
            hasher.hexdigest()
            if total
            else None
        )
        result[
            "streamed_to_disk"
        ] = True
        result[
            "temp_path"
        ] = str(
            temp_path
        )

        result[
            "classification"
        ] = (
            "HTTP_2XX_STREAMED_NONEMPTY"
            if total
            else "HTTP_2XX_STREAMED_EMPTY"
        )

        if total == 0:
            temp_path.unlink(
                missing_ok=True
            )
            temp_path = None
            result[
                "temp_path"
            ] = None

        return result

    except Exception as exc:
        if (
            temp_path is not None
            and temp_path.exists()
        ):
            temp_path.unlink(
                missing_ok=True
            )
        temp_path = None
        result[
            "temp_path"
        ] = None
        result["error"] = (
            f"{type(exc).__name__}: "
            f"{exc}"
        )
        return result

    finally:
        result[
            "elapsed_seconds"
        ] = round(
            time.monotonic()
            - started,
            3,
        )

        if response is not None:
            response.close()


def _cellar_download_collection(
    *,
    work_uri: str,
    selected_celex: str,
    required_class: str,
    manifestation_type: str,
    target_dir: Path,
    session: requests.Session,
    extract_zips: bool,
) -> dict:
    url = (
        f"{work_uri}"
        "?language=eng"
    )

    streamed = (
        _stream_response_to_temp(
            session,
            url,
            target_dir,
            headers={
                "Accept": (
                    "application/zip;"
                    f"mtype={manifestation_type}"
                ),
                "Accept-Language":
                    "eng",
            },
            label=(
                "CELLAR_COLLECTION_"
                f"{required_class}_"
                f"{manifestation_type}"
            ),
        )
    )

    temp_path = (
        Path(
            streamed["temp_path"]
        )
        if streamed.get(
            "temp_path"
        )
        else None
    )

    result = {
        "ready": False,
        "required_class":
            required_class,
        "manifestation_type":
            manifestation_type,
        "provider": "CELLAR",
        "route":
            "WORK_COLLECTION",
        "path": None,
        "bytes":
            streamed.get(
                "body_bytes"
            ),
        "sha256":
            streamed.get(
                "sha256"
            ),
        "container_type": None,
        "validation": None,
        "attempt": {
            "provider": "CELLAR",
            "route": (
                "WORK_COLLECTION_"
                f"{manifestation_type}"
            ),
            "url": url,
            "http_status":
                streamed.get(
                    "status_code"
                ),
            "content_type":
                streamed.get(
                    "content_type"
                ),
            "content_length":
                streamed.get(
                    "content_length"
                ),
            "classification":
                streamed.get(
                    "classification"
                ),
            "elapsed_seconds":
                streamed.get(
                    "elapsed_seconds"
                ),
            "error":
                streamed.get(
                    "error"
                ),
        },
    }

    if (
        temp_path is None
        or not temp_path.is_file()
        or temp_path.stat().st_size
        == 0
    ):
        return result

    try:
        validation = (
            _validate_cellar_collection(
                temp_path,
                required_class,
            )
        )
        result[
            "validation"
        ] = validation

        if not validation.get(
            "valid"
        ):
            return result

        is_zip = (
            zipfile.is_zipfile(
                temp_path
            )
        )
        result[
            "container_type"
        ] = (
            "ZIP"
            if is_zip
            else "RAW"
        )

        suffix = (
            ".zip"
            if is_zip
            else {
                "xml": ".xml",
                "pdf": ".pdf",
                "html": ".html",
            }[
                required_class
            ]
        )

        final_path = (
            target_dir
            / (
                f"{selected_celex}_"
                f"{manifestation_type}"
                f"{suffix}"
            )
        )

        temp_path.replace(
            final_path
        )
        temp_path = None

        if (
            is_zip
            and extract_zips
        ):
            _safe_extract_zip(
                final_path,
                target_dir,
            )

        result["path"] = str(
            final_path
        )
        result["ready"] = True
        return result

    finally:
        if (
            temp_path is not None
            and temp_path.exists()
        ):
            temp_path.unlink(
                missing_ok=True
            )


def _cellar_items_for_manifestation(
    manifestation_uri: str,
    session: requests.Session,
) -> dict:
    query = f"""
PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>

SELECT DISTINCT ?item
WHERE {{
    ?item cdm:item_belongs_to_manifestation <{manifestation_uri}> .
}}
ORDER BY ?item
LIMIT 5000
""".strip()

    response = session.get(
        _CELLAR_SPARQL_ENDPOINT,
        params={
            "query": query,
            "format":
                "application/sparql-results+json",
        },
        headers={
            "Accept":
                "application/sparql-results+json"
        },
        timeout=config.REQUEST_TIMEOUT,
        allow_redirects=True,
    )
    response.raise_for_status()

    payload = response.json()
    bindings = (
        (payload.get("results") or {})
        .get("bindings")
        or []
    )

    items = sorted({
        str(
            (binding.get("item") or {})
            .get("value")
            or ""
        )
        for binding in bindings
        if (
            (binding.get("item") or {})
            .get("value")
        )
    })

    return {
        "items": items,
        "attempt": _cellar_request_meta(
            provider="CELLAR",
            route="MANIFESTATION_ITEMS_SPARQL",
            url=_CELLAR_SPARQL_ENDPOINT,
            response=response,
            classification=(
                "CELLAR_ITEM_ROWS"
                if items
                else "CELLAR_ITEM_ZERO_ROWS"
            ),
        ),
    }


def _cellar_item_fallback(
    *,
    eng_rows: List[dict],
    selected_celex: str,
    required_class: str,
    manifestation_type: str,
    target_dir: Path,
    session: requests.Session,
) -> dict:
    from urllib.parse import urlparse

    manifestations = sorted({
        str(row.get("manif") or "")
        for row in eng_rows
        if (
            row.get("manif")
            and _cellar_normalize_format(
                row.get("format")
            )
            == manifestation_type
        )
    })

    result = {
        "ready": False,
        "required_class":
            required_class,
        "manifestation_type":
            manifestation_type,
        "provider": "CELLAR",
        "route":
            "MANIFESTATION_ITEMS",
        "path": None,
        "bytes": 0,
        "sha256": None,
        "container_type":
            "ITEM_SET",
        "validation": {
            "primary_valid_count": 0,
            "item_count": 0,
        },
        "attempts": [],
    }

    if not manifestations:
        return result

    target_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    for manifestation_uri in manifestations:
        item_query = (
            _cellar_items_for_manifestation(
                manifestation_uri,
                session,
            )
        )
        result["attempts"].append(
            item_query["attempt"]
        )

        primary_valid = 0
        saved_paths = []
        total_bytes = 0

        for index, item_url in enumerate(
            item_query["items"],
            start=1,
        ):
            streamed = (
                _stream_response_to_temp(
                    session,
                    item_url,
                    target_dir,
                    headers={
                        "Accept": "*/*",
                        "Accept-Language":
                            "eng",
                    },
                    label=(
                        "CELLAR_ITEM_"
                        f"{required_class}_"
                        f"{index}"
                    ),
                )
            )

            result[
                "attempts"
            ].append({
                "provider": "CELLAR",
                "route":
                    "MANIFESTATION_ITEM",
                "url": item_url,
                "http_status":
                    streamed.get(
                        "status_code"
                    ),
                "content_type":
                    streamed.get(
                        "content_type"
                    ),
                "content_length":
                    streamed.get(
                        "content_length"
                    ),
                "classification":
                    streamed.get(
                        "classification"
                    ),
                "elapsed_seconds":
                    streamed.get(
                        "elapsed_seconds"
                    ),
                "error":
                    streamed.get(
                        "error"
                    ),
            })

            temp_path = (
                Path(
                    streamed[
                        "temp_path"
                    ]
                )
                if streamed.get(
                    "temp_path"
                )
                else None
            )

            if (
                temp_path is None
                or not temp_path.is_file()
                or temp_path.stat().st_size
                == 0
            ):
                continue

            try:
                family = (
                    _cellar_file_family(
                        temp_path
                    )
                )

                valid_primary = False

                if required_class == "xml":
                    if (
                        family == "ZIP"
                        or family == "XML"
                    ):
                        valid_primary = bool(
                            _validate_formex_package(
                                temp_path
                            ).get(
                                "valid"
                            )
                        )
                elif (
                    required_class == "pdf"
                ):
                    valid_primary = (
                        family == "PDF"
                    )
                elif (
                    required_class == "html"
                ):
                    valid_primary = (
                        family == "HTML"
                    )

                if valid_primary:
                    primary_valid += 1

                parsed = urlparse(
                    item_url
                )
                candidate = (
                    Path(
                        parsed.path
                    ).name
                    or (
                        f"item_{index:03d}"
                    )
                )

                if "." not in candidate:
                    extension = {
                        "PDF": ".pdf",
                        "HTML": ".html",
                        "XML": ".xml",
                        "TIFF": ".tif",
                        "PNG": ".png",
                        "JPEG": ".jpg",
                        "ZIP": ".zip",
                    }.get(
                        family,
                        ".bin",
                    )
                    candidate += extension

                final_path = (
                    target_dir
                    / candidate
                )

                if final_path.exists():
                    final_path = (
                        target_dir
                        / (
                            f"{final_path.stem}_"
                            f"{index:03d}"
                            f"{final_path.suffix}"
                        )
                    )

                temp_path.replace(
                    final_path
                )
                temp_path = None
                saved_paths.append(
                    str(final_path)
                )
                total_bytes += int(
                    streamed.get(
                        "body_bytes"
                    )
                    or 0
                )

                if (
                    family == "ZIP"
                    and required_class
                    in {
                        "xml",
                        "html",
                        "pdf",
                    }
                ):
                    _safe_extract_zip(
                        final_path,
                        target_dir,
                    )

            finally:
                if (
                    temp_path
                    is not None
                    and temp_path.exists()
                ):
                    temp_path.unlink(
                        missing_ok=True
                    )

        result[
            "validation"
        ] = {
            "primary_valid_count":
                primary_valid,
            "item_count":
                len(
                    item_query[
                        "items"
                    ]
                ),
        }

        if primary_valid > 0:
            result["ready"] = True
            result["path"] = (
                saved_paths[0]
                if saved_paths
                else None
            )
            result["bytes"] = (
                total_bytes
            )
            return result

    return result


def _selected_celex_from_eli_url(
    base_celex: str,
    eli_url: str,
) -> str:
    matches = re.findall(
        r"/(\d{4}-\d{2}-\d{2})(?:/|$)",
        str(eli_url),
    )

    if not matches:
        return str(
            base_celex
        ).upper()

    return (
        "0"
        + str(
            base_celex
        ).upper()[1:]
        + "-"
        + matches[-1].replace(
            "-",
            "",
        )
    )


def _document_file_inventory(
    doc_path: Path,
) -> dict:
    import hashlib

    rows = []

    for folder in (
        "xml",
        "pdf",
        "html",
        "rdf",
    ):
        directory = (
            doc_path
            / folder
        )

        if not directory.is_dir():
            continue

        for path in sorted(
            directory.rglob("*")
        ):
            if not path.is_file():
                continue

            hasher = (
                hashlib.sha256()
            )

            with path.open(
                "rb"
            ) as handle:
                for chunk in iter(
                    lambda:
                        handle.read(
                            1024
                            * 1024
                        ),
                    b"",
                ):
                    hasher.update(
                        chunk
                    )

            rows.append({
                "format": folder,
                "path": str(path),
                "size_bytes":
                    path.stat().st_size,
                "sha256":
                    hasher.hexdigest(),
            })

    ready = {
        folder: any(
            row["format"]
            == folder
            for row in rows
        )
        for folder in (
            "xml",
            "pdf",
            "html",
            "rdf",
        )
    }

    return {
        "files": rows,
        "ready": ready,
    }


def _stage2_candidate_kind(
    candidate_celex: str,
    base_celex: str,
) -> str:
    return (
        "ORIGINAL"
        if str(candidate_celex).upper()
        == str(base_celex).upper()
        else "CONSOLIDATED"
    )


def _stage2_candidate_date(
    candidate_celex: str,
) -> Optional[str]:
    match = re.fullmatch(
        r"0\d{4}[A-Z]\d{4}-(\d{8})",
        str(candidate_celex).upper(),
    )
    if not match:
        return None

    compact = match.group(1)
    return (
        compact[0:4]
        + "-"
        + compact[4:6]
        + "-"
        + compact[6:8]
    )


def _stage2_rebase_paths(
    value,
    old_root: Path,
    new_root: Path,
):
    if isinstance(value, dict):
        return {
            key: _stage2_rebase_paths(
                item,
                old_root,
                new_root,
            )
            for key, item
            in value.items()
        }

    if isinstance(value, list):
        return [
            _stage2_rebase_paths(
                item,
                old_root,
                new_root,
            )
            for item
            in value
        ]

    if isinstance(value, str):
        old_text = str(old_root)
        if value.startswith(old_text):
            return (
                str(new_root)
                + value[len(old_text):]
            )

    return value


def _stage2_promote_candidate_tree(
    staged_doc_path: Path,
    final_doc_path: Path,
) -> None:
    import shutil

    if not staged_doc_path.is_dir():
        raise RuntimeError(
            "Selected Stage-2 candidate has no staged document tree: "
            f"{staged_doc_path}"
        )

    final_doc_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if final_doc_path.exists():
        if final_doc_path.is_dir():
            shutil.rmtree(
                final_doc_path
            )
        else:
            final_doc_path.unlink()

    staged_doc_path.replace(
        final_doc_path
    )


def _stage2_ladder_entry(
    *,
    candidate_rank: int,
    candidate_celex: str,
    base_celex: str,
    candidate_result: dict,
    decision: str,
) -> dict:
    formats = (
        candidate_result.get(
            "formats"
        )
        or {}
    )

    def ready(name: str) -> bool:
        return bool(
            (
                formats.get(name)
                or {}
            ).get("ready")
        )

    return {
        "candidate_rank":
            int(candidate_rank),
        "candidate_celex":
            str(candidate_celex).upper(),
        "candidate_kind":
            _stage2_candidate_kind(
                candidate_celex,
                base_celex,
            ),
        "candidate_date":
            _stage2_candidate_date(
                candidate_celex
            ),
        "status":
            candidate_result.get(
                "status"
            ),
        "classification":
            candidate_result.get(
                "classification"
            ),
        "xml_ready":
            ready("xml"),
        "pdf_ready":
            ready("pdf"),
        "html_ready":
            ready("html"),
        "rdf_ready":
            ready("rdf"),
        "decision":
            decision,
        "rejection_reason":
            (
                candidate_result.get(
                    "decision_reason"
                )
                if decision
                != "SELECTED"
                else None
            ),
        "provider":
            candidate_result.get(
                "provider"
            ),
        "route":
            candidate_result.get(
                "route"
            ),
    }


def _cellar_acquire_candidate(
    doc_tuple: tuple[str, int, int],
    *,
    output_path: str | Path,
    session: requests.Session,
    selected_celex: str,
    base_celex: str,
    selected_is_consolidated: bool,
    extract_zips: bool = True,
) -> dict:
    doc_type, year, number = (
        doc_tuple
    )

    result = {
        "success": False,
        "terminal": False,
        "retryable": True,
        "status": "FAILED",
        "classification":
            "CELLAR_ACQUISITION_FAILED",
        "decision_code": None,
        "decision_reason": None,
        "provider": "CELLAR",
        "route":
            "CELLAR_EXACT_IDENTITY",
        "base_celex": None,
        "selected_celex": None,
        "selected_is_consolidated":
            None,
        "cellar_work_uri": None,
        "requested_language": "ENG",
        "selected_language": None,
        "formats": {},
        "attempts": [],
        "warnings": [],
        "error": None,
    }

    try:
        result["base_celex"] = str(base_celex).upper()
        result["selected_celex"] = str(selected_celex).upper()
        result["selected_is_consolidated"] = bool(
            selected_is_consolidated
        )

        exact = (
            _cellar_resolve_exact_work(
                result["selected_celex"],
                session,
            )
        )

        result[
            "cellar_work_uri"
        ] = exact[
            "cellar_work_uri"
        ]
        result["attempts"].append(
            exact["attempt"]
        )

        manifestations = (
            _cellar_eng_manifestations(
                exact[
                    "cellar_work_uri"
                ],
                session,
            )
        )

        result["attempts"].append(
            manifestations[
                "attempt"
            ]
        )

        if not manifestations[
            "eng_expression_exists"
        ]:
            result.update({
                "terminal": True,
                "retryable": False,
                "status":
                    "TERMINAL_UNAVAILABLE",
                "classification":
                    "ENGLISH_CONSOLIDATION_NOT_AVAILABLE",
                "decision_code":
                    "NO_RETRY_LANGUAGE_GAP",
                "decision_reason": (
                    "Exact selected consolidation exists "
                    "in CELLAR but no ENG Expression is "
                    "published."
                ),
                "selected_language":
                    None,
            })
            return result

        result[
            "selected_language"
        ] = "ENG"

        base_celex = str(
            result[
                "base_celex"
            ]
        )
        selected_celex = str(
            result[
                "selected_celex"
            ]
        )

        doc_path = (
            Path(output_path)
            / base_celex
        )
        doc_path.mkdir(
            parents=True,
            exist_ok=True,
        )

        eng_rows = (
            manifestations[
                "eng_rows"
            ]
        )
        eng_formats = set(
            manifestations[
                "eng_formats"
            ]
        )
        result["_eng_formats"] = sorted(
            eng_formats
        )

        for required_class in (
            "xml",
            "pdf",
            "html",
        ):
            target_dir = (
                doc_path
                / required_class
            )
            format_result = None

            for manifestation_type in (
                _CELLAR_FORMAT_PREFERENCES[
                    required_class
                ]
            ):
                collection = (
                    _cellar_download_collection(
                        work_uri=exact[
                            "cellar_work_uri"
                        ],
                        selected_celex=
                            selected_celex,
                        required_class=
                            required_class,
                        manifestation_type=
                            manifestation_type,
                        target_dir=
                            target_dir,
                        session=session,
                        extract_zips=
                            extract_zips,
                    )
                )

                result[
                    "attempts"
                ].append(
                    collection[
                        "attempt"
                    ]
                )

                if collection[
                    "ready"
                ]:
                    format_result = (
                        collection
                    )
                    break

            if format_result is None:
                for manifestation_type in (
                    _CELLAR_FORMAT_PREFERENCES[
                        required_class
                    ]
                ):
                    if (
                        manifestation_type
                        not in eng_formats
                    ):
                        continue

                    fallback = (
                        _cellar_item_fallback(
                            eng_rows=
                                eng_rows,
                            selected_celex=
                                selected_celex,
                            required_class=
                                required_class,
                            manifestation_type=
                                manifestation_type,
                            target_dir=
                                target_dir,
                            session=session,
                        )
                    )

                    result[
                        "attempts"
                    ].extend(
                        fallback.get(
                            "attempts"
                        )
                        or []
                    )

                    if fallback[
                        "ready"
                    ]:
                        format_result = (
                            fallback
                        )
                        break

            result[
                "formats"
            ][
                required_class
            ] = (
                format_result
                or {
                    "ready": False,
                    "required_class":
                        required_class,
                    "provider": "CELLAR",
                    "route":
                        "NO_VALID_CONTENT",
                    "path": None,
                    "bytes": 0,
                    "sha256": None,
                    "container_type":
                        None,
                    "validation":
                        None,
                }
            )

        required_ready = {
            key: bool(
                result[
                    "formats"
                ][key].get(
                    "ready"
                )
            )
            for key in (
                "xml",
                "pdf",
                "html",
            )
        }

        if all(
            required_ready.values()
        ):
            result.update({
                "success": True,
                "terminal": False,
                "retryable": False,
                "status": "SUCCESS",
                "classification":
                    "CELLAR_EXACT_REQUIRED_FORMATS_READY",
                "decision_code":
                    "CELLAR_EXACT_RECOVERY",
                "decision_reason": (
                    "Exact selected identity acquired "
                    "in ENG with FORMEX/XML, PDF and HTML."
                ),
            })

        elif (
            required_ready["xml"]
            and required_ready["html"]
            and not required_ready["pdf"]
            and not manifestations[
                "eng_pdf_manifestation_exists"
            ]
        ):
            result.update({
                "success": False,
                "terminal": True,
                "retryable": False,
                "status":
                    "TERMINAL_UNAVAILABLE",
                "classification":
                    "ENGLISH_PDF_MANIFESTATION_NOT_AVAILABLE",
                "decision_code":
                    "NO_RETRY_PDF_MANIFESTATION_GAP",
                "decision_reason": (
                    "Exact selected identity has ENG "
                    "FORMEX/XML and HTML but no ENG PDF "
                    "Manifestation is published."
                ),
            })

        else:
            missing = [
                key
                for key, ready
                in required_ready.items()
                if not ready
            ]

            result.update({
                "success": False,
                "terminal": False,
                "retryable": True,
                "status": "FAILED",
                "classification":
                    "CELLAR_REQUIRED_FORMATS_NOT_READY",
                "decision_code":
                    "RETRY_TRANSIENT_CONTENT_GAP",
                "decision_reason": (
                    "Required exact ENG format(s) "
                    "not yet retrievable: "
                    + ", ".join(
                        missing
                    )
                ),
            })

        try:
            rdf_stats = (
                _download_rdf_notices(
                    base_celex,
                    doc_path,
                    session,
                )
            )
            result[
                "formats"
            ]["rdf"] = {
                "ready": any(
                    bool(value)
                    for value
                    in rdf_stats.values()
                ),
                "required": False,
                "stats": rdf_stats,
            }
        except Exception as exc:
            result[
                "warnings"
            ].append(
                "RDF_OPTIONAL_FAILURE: "
                f"{type(exc).__name__}: "
                f"{exc}"
            )
            result[
                "formats"
            ]["rdf"] = {
                "ready": False,
                "required": False,
                "stats": {},
            }

        marker = (
            doc_path
            / "selected_identity.json"
        )

        marker.write_text(
            __import__(
                "json"
            ).dumps(
                {
                    "base_celex":
                        result[
                            "base_celex"
                        ],
                    "selected_celex":
                        result[
                            "selected_celex"
                        ],
                    "selected_is_consolidated":
                        result[
                            "selected_is_consolidated"
                        ],
                    "cellar_work_uri":
                        result[
                            "cellar_work_uri"
                        ],
                    "requested_language":
                        "ENG",
                    "selected_language":
                        result[
                            "selected_language"
                        ],
                    "provider":
                        result[
                            "provider"
                        ],
                    "classification":
                        result[
                            "classification"
                        ],
                },
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )

        return result

    except Exception as exc:
        result[
            "error"
        ] = (
            f"{type(exc).__name__}: "
            f"{exc}"
        )
        result[
            "classification"
        ] = (
            "CELLAR_TRANSIENT_OR_IDENTITY_FAILURE"
        )
        result[
            "decision_code"
        ] = (
            "RETRY_CELLAR_FAILURE"
        )
        result[
            "decision_reason"
        ] = result[
            "error"
        ]
        result[
            "retryable"
        ] = True
        return result


def _cellar_acquire_exact_selected(
    doc_tuple: tuple[str, int, int],
    *,
    output_path: str | Path,
    session: requests.Session,
    extract_zips: bool = True,
    reference_date: Optional[str] = None,
) -> dict:
    import json
    import shutil
    import tempfile

    doc_type, year, number = doc_tuple

    base_celex = _cellar_base_celex(
        str(doc_type),
        int(year),
        int(number),
    )

    base_result = {
        "success": False,
        "terminal": False,
        "retryable": True,
        "status": "FAILED",
        "classification":
            "CELLAR_ACQUISITION_FAILED",
        "decision_code": None,
        "decision_reason": None,
        "provider": "CELLAR",
        "route":
            "CELLAR_VERSION_LADDER",
        "base_celex": base_celex,
        "selected_celex": None,
        "selected_is_consolidated":
            None,
        "cellar_work_uri": None,
        "requested_language": "ENG",
        "selected_language": None,
        "formats": {},
        "attempts": [],
        "warnings": [],
        "error": None,
        "candidate_ladder": [],
        "fallback_used": False,
        "fallback_depth": 0,
        "selected_candidate_rank": None,
        "selected_candidate_celex": None,
        "original_fallback_used": False,
    }

    try:
        identity = _cellar_select_exact_identity(
            str(doc_type),
            int(year),
            int(number),
            session,
            reference_date,
        )
    except Exception as exc:
        base_result.update({
            "classification":
                "CELLAR_TRANSIENT_OR_IDENTITY_FAILURE",
            "decision_code":
                "RETRY_CELLAR_IDENTITY_DISCOVERY",
            "decision_reason":
                f"{type(exc).__name__}: {exc}",
            "error":
                f"{type(exc).__name__}: {exc}",
            "retryable": True,
        })
        return base_result

    base_celex = str(
        identity["base_celex"]
    ).upper()
    base_result["base_celex"] = (
        base_celex
    )

    discovery_attempt = dict(
        identity["attempt"]
    )
    discovery_attempt.update({
        "candidate_rank": -1,
        "candidate_celex":
            base_celex,
        "candidate_kind":
            "DISCOVERY",
    })

    aggregate_attempts = [
        discovery_attempt
    ]

    candidates = list(
        reversed(
            list(
                identity.get(
                    "consolidated_candidates"
                )
                or []
            )
        )
    )

    candidates = [
        str(value).upper()
        for value in candidates
    ]

    if base_celex not in candidates:
        candidates.append(
            base_celex
        )

    ladder = []

    staging_root = (
        Path(output_path)
        / ".stage2_candidate_staging"
        / base_celex
    )
    staging_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    try:
        for rank, candidate_celex in enumerate(
            candidates
        ):
            candidate_kind = (
                _stage2_candidate_kind(
                    candidate_celex,
                    base_celex,
                )
            )

            temp_root = Path(
                tempfile.mkdtemp(
                    prefix=(
                        f"{rank:03d}_"
                        f"{candidate_celex}_"
                    ),
                    dir=staging_root,
                )
            )

            candidate = (
                _cellar_acquire_candidate(
                    (
                        str(doc_type),
                        int(year),
                        int(number),
                    ),
                    output_path=
                        temp_root,
                    session=session,
                    selected_celex=
                        candidate_celex,
                    base_celex=
                        base_celex,
                    selected_is_consolidated=(
                        candidate_kind
                        == "CONSOLIDATED"
                    ),
                    extract_zips=
                        extract_zips,
                )
            )

            annotated_attempts = []
            for attempt in (
                candidate.get(
                    "attempts"
                )
                or []
            ):
                row = dict(
                    attempt
                )
                row.update({
                    "candidate_rank":
                        rank,
                    "candidate_celex":
                        candidate_celex,
                    "candidate_kind":
                        candidate_kind,
                })
                annotated_attempts.append(
                    row
                )

            aggregate_attempts.extend(
                annotated_attempts
            )
            candidate["attempts"] = (
                annotated_attempts
            )

            if (
                not candidate.get("success")
                and not candidate.get("terminal")
                and candidate.get("retryable")
                and candidate.get("classification")
                == "CELLAR_REQUIRED_FORMATS_NOT_READY"
            ):
                formats = (
                    candidate.get(
                        "formats"
                    )
                    or {}
                )
                missing = [
                    required
                    for required
                    in (
                        "xml",
                        "pdf",
                        "html",
                    )
                    if not bool(
                        (
                            formats.get(
                                required
                            )
                            or {}
                        ).get(
                            "ready"
                        )
                    )
                ]

                advertised = set(
                    candidate.get(
                        "_eng_formats"
                    )
                    or []
                )

                missing_unadvertised = [
                    required
                    for required
                    in missing
                    if not any(
                        token in advertised
                        for token
                        in _CELLAR_FORMAT_PREFERENCES[
                            required
                        ]
                    )
                ]

                if (
                    missing
                    and set(
                        missing_unadvertised
                    )
                    == set(missing)
                ):
                    candidate.update({
                        "terminal": True,
                        "retryable": False,
                        "status":
                            "TERMINAL_UNAVAILABLE",
                        "classification": (
                            "ENGLISH_PDF_MANIFESTATION_NOT_AVAILABLE"
                            if missing
                            == ["pdf"]
                            else
                            "ENGLISH_CONSOLIDATION_NOT_AVAILABLE"
                        ),
                        "decision_code":
                            "VERSION_CANDIDATE_REQUIRED_FORMAT_UNAVAILABLE",
                        "decision_reason": (
                            "Candidate rejected because required ENG "
                            "manifestation class(es) are not published: "
                            + ", ".join(
                                missing
                            )
                        ),
                    })

            if candidate.get(
                "success"
            ):
                entry = (
                    _stage2_ladder_entry(
                        candidate_rank=
                            rank,
                        candidate_celex=
                            candidate_celex,
                        base_celex=
                            base_celex,
                        candidate_result=
                            candidate,
                        decision=
                            "SELECTED",
                    )
                )
                ladder.append(
                    entry
                )

                staged_doc_path = (
                    temp_root
                    / base_celex
                )
                final_doc_path = (
                    Path(output_path)
                    / base_celex
                )

                candidate = (
                    _stage2_rebase_paths(
                        candidate,
                        staged_doc_path,
                        final_doc_path,
                    )
                )

                _stage2_promote_candidate_tree(
                    staged_doc_path,
                    final_doc_path,
                )

                candidate.update({
                    "route":
                        "CELLAR_VERSION_LADDER",
                    "classification": (
                        "CELLAR_EXACT_REQUIRED_FORMATS_READY"
                        if rank == 0
                        else
                        "CELLAR_VERSION_FALLBACK_REQUIRED_FORMATS_READY"
                    ),
                    "decision_code":
                        "CELLAR_VERSION_LADDER_SUCCESS",
                    "decision_reason": (
                        "First eligible candidate with all required ENG "
                        "formats selected from newest-to-oldest ladder."
                    ),
                    "attempts":
                        aggregate_attempts,
                    "candidate_ladder":
                        ladder,
                    "fallback_used":
                        rank > 0,
                    "fallback_depth":
                        rank,
                    "selected_candidate_rank":
                        rank,
                    "selected_candidate_celex":
                        candidate_celex,
                    "original_fallback_used": (
                        candidate_celex
                        == base_celex
                        and rank > 0
                    ),
                })

                marker = (
                    final_doc_path
                    / "selected_identity.json"
                )
                marker.write_text(
                    json.dumps(
                        {
                            "base_celex":
                                base_celex,
                            "selected_celex":
                                candidate_celex,
                            "selected_is_consolidated": (
                                candidate_kind
                                == "CONSOLIDATED"
                            ),
                            "cellar_work_uri":
                                candidate.get(
                                    "cellar_work_uri"
                                ),
                            "requested_language":
                                "ENG",
                            "selected_language":
                                candidate.get(
                                    "selected_language"
                                ),
                            "provider":
                                candidate.get(
                                    "provider"
                                ),
                            "classification":
                                candidate.get(
                                    "classification"
                                ),
                            "fallback_used":
                                candidate.get(
                                    "fallback_used"
                                ),
                            "fallback_depth":
                                candidate.get(
                                    "fallback_depth"
                                ),
                            "selected_candidate_rank":
                                rank,
                            "candidate_ladder":
                                ladder,
                        },
                        ensure_ascii=False,
                        indent=2,
                        sort_keys=True,
                    )
                    + "\n",
                    encoding="utf-8",
                )

                shutil.rmtree(
                    temp_root,
                    ignore_errors=True,
                )
                return candidate

            if candidate.get(
                "terminal"
            ):
                ladder.append(
                    _stage2_ladder_entry(
                        candidate_rank=
                            rank,
                        candidate_celex=
                            candidate_celex,
                        base_celex=
                            base_celex,
                        candidate_result=
                            candidate,
                        decision=
                            "REJECTED",
                    )
                )
                shutil.rmtree(
                    temp_root,
                    ignore_errors=True,
                )
                continue

            ladder.append(
                _stage2_ladder_entry(
                    candidate_rank=
                        rank,
                    candidate_celex=
                        candidate_celex,
                    base_celex=
                        base_celex,
                    candidate_result=
                        candidate,
                    decision=
                        "ABORTED_TECHNICAL",
                )
            )

            candidate.update({
                "route":
                    "CELLAR_VERSION_LADDER",
                "attempts":
                    aggregate_attempts,
                "candidate_ladder":
                    ladder,
                "fallback_used":
                    rank > 0,
                "fallback_depth":
                    rank,
                "selected_candidate_rank":
                    None,
                "selected_candidate_celex":
                    None,
                "original_fallback_used":
                    False,
            })

            shutil.rmtree(
                temp_root,
                ignore_errors=True,
            )
            return candidate

        final = dict(
            candidate
            if "candidate" in locals()
            else base_result
        )

        final.update({
            "success": False,
            "terminal": True,
            "retryable": False,
            "status":
                "TERMINAL_UNAVAILABLE",
            "route":
                "CELLAR_VERSION_LADDER",
            "decision_code":
                "NO_RETRY_ALL_VERSION_CANDIDATES_UNAVAILABLE",
            "decision_reason": (
                "All eligible consolidated versions and the original/base "
                "identity were exhausted in newest-to-oldest order."
            ),
            "attempts":
                aggregate_attempts,
            "candidate_ladder":
                ladder,
            "fallback_used":
                len(ladder) > 1,
            "fallback_depth":
                max(
                    0,
                    len(ladder) - 1,
                ),
            "selected_candidate_rank":
                None,
            "selected_candidate_celex":
                None,
            "original_fallback_used":
                False,
        })

        return final

    finally:
        shutil.rmtree(
            staging_root,
            ignore_errors=True,
        )



def _acquire_from_tuple_result(
    doc_tuple: tuple[str, int, int],
    proxies: Optional[dict] = None,
    output_path: str | Path = ".",
    *,
    route_hint: Optional[str] = None,
) -> dict:
    doc_type, year, number = (
        doc_tuple
    )

    base_celex = _cellar_base_celex(
        str(doc_type),
        int(year),
        int(number),
    )

    session = build_session(
        proxies
    )

    attempts = []
    eli_url = None

    try:
        if (
            str(
                route_hint
                or ""
            ).upper()
            != "CELLAR_ONLY"
        ):
            try:
                eli_url = find_eli(
                    str(doc_type),
                    int(year),
                    int(number),
                    proxies=proxies,
                    session=session,
                )

                attempts.append({
                    "provider": "ELI",
                    "route":
                        "ELI_RESOLUTION",
                    "url":
                        eli_url,
                    "http_status":
                        None,
                    "classification": (
                        "ELI_RESOLVED"
                        if eli_url
                        else "ELI_NOT_FOUND"
                    ),
                    "error": None,
                    "candidate_rank":
                        -1,
                    "candidate_celex":
                        (
                            _selected_celex_from_eli_url(
                                base_celex,
                                eli_url,
                            )
                            if eli_url
                            else None
                        ),
                    "candidate_kind":
                        "DISCOVERY",
                })

            except _EliResolutionError as exc:
                attempts.append({
                    "provider": "ELI",
                    "route":
                        "ELI_RESOLUTION",
                    "url": None,
                    "http_status":
                        getattr(
                            exc,
                            "status",
                            None,
                        ).value
                        if getattr(
                            exc,
                            "status",
                            None,
                        ) is not None
                        else None,
                    "classification":
                        "ELI_RESOLUTION_NON_DEFINITIVE",
                    "error":
                        str(exc),
                    "candidate_rank":
                        -1,
                    "candidate_celex":
                        None,
                    "candidate_kind":
                        "DISCOVERY",
                })

            except Exception as exc:
                attempts.append({
                    "provider": "ELI",
                    "route":
                        "ELI_RESOLUTION",
                    "url":
                        eli_url,
                    "http_status":
                        None,
                    "classification":
                        "ELI_RESOLUTION_FAILED",
                    "error": (
                        f"{type(exc).__name__}: "
                        f"{exc}"
                    ),
                    "candidate_rank":
                        -1,
                    "candidate_celex":
                        None,
                    "candidate_kind":
                        "DISCOVERY",
                })

        cellar = _cellar_acquire_exact_selected(
            (
                str(doc_type),
                int(year),
                int(number),
            ),
            output_path=
                output_path,
            session=session,
            extract_zips=True,
        )

        cellar["attempts"] = (
            attempts
            + list(
                cellar.get(
                    "attempts"
                )
                or []
            )
        )
        cellar["eli_url"] = (
            eli_url
        )

        if eli_url:
            cellar[
                "eli_selected_celex"
            ] = (
                _selected_celex_from_eli_url(
                    base_celex,
                    eli_url,
                )
            )
            cellar[
                "eli_matches_final_selected"
            ] = (
                str(
                    cellar.get(
                        "selected_celex"
                    )
                    or ""
                ).upper()
                ==
                str(
                    cellar.get(
                        "eli_selected_celex"
                    )
                    or ""
                ).upper()
            )

        return cellar

    finally:
        session.close()


def _acquire_documents_parallel_results(
    df: pd.DataFrame,
    proxies: Optional[dict] = None,
    output_path: str | Path = ".",
    n_jobs: int = config.N_JOBS,
    verbose: int = config.JOBLIB_VERBOSE,
    limit: Optional[int] = None,
    route_hints: Optional[List[Optional[str]]] = None,
) -> List[dict]:
    doc_tuples = [
        (
            str(row["Type"]),
            int(row["Year"]),
            int(row["Number"]),
        )
        for _, row
        in df.iterrows()
    ]

    if limit is not None:
        doc_tuples = (
            doc_tuples[:limit]
        )

    if not doc_tuples:
        return []

    hints = list(
        route_hints
        or [
            None
            for _ in doc_tuples
        ]
    )

    if len(hints) != len(
        doc_tuples
    ):
        raise ValueError(
            "route_hints cardinality does not match document batch"
        )

    return Parallel(
        n_jobs=n_jobs,
        verbose=verbose,
    )(
        delayed(
            _acquire_from_tuple_result
        )(
            doc_tuple,
            proxies,
            output_path,
            route_hint=hint,
        )
        for doc_tuple, hint
        in zip(
            doc_tuples,
            hints,
        )
    )


def _stage2_migrate_resume_state_v2(
    state: dict,
    max_attempts: int,
) -> dict:
    version = state.get(
        "version"
    )

    if version == 2:
        return state

    if version != 1:
        raise RuntimeError(
            "Unsupported Stage-2 resume state version: "
            f"{version!r}"
        )

    documents = state.get(
        "documents"
    )

    if not isinstance(
        documents,
        list,
    ):
        raise RuntimeError(
            "Stage-2 resume documents are invalid"
        )

    for document in documents:
        original_attempts = int(
            document.get(
                "attempts",
                0,
            )
        )
        original_status = str(
            document.get(
                "status",
                "PENDING",
            )
        )

        history = []

        for attempt_number in range(
            1,
            original_attempts + 1,
        ):
            history.append({
                "provider":
                    "ELI_LEGACY",
                "route":
                    "LEGACY_RESUME_STATE",
                "attempt":
                    attempt_number,
                "classification": (
                    "LEGACY_SUCCESS"
                    if (
                        original_status
                        == "SUCCESS"
                        and attempt_number
                        == original_attempts
                    )
                    else "LEGACY_FAILED_OR_UNKNOWN"
                ),
            })

        if (
            original_status
            == "IN_PROGRESS"
        ):
            restored_attempts = max(
                0,
                original_attempts - 1,
            )
            status = "PENDING"
        else:
            restored_attempts = (
                original_attempts
            )

            if (
                original_status
                == "SUCCESS"
            ):
                status = "SUCCESS"
            elif (
                original_status
                == "FAILED"
                and original_attempts
                >= max_attempts
            ):
                status = (
                    "PENDING_CELLAR"
                )
            elif original_status in {
                "FAILED",
                "PENDING",
            }:
                status = "PENDING"
            else:
                raise RuntimeError(
                    "Unsupported legacy Stage-2 status: "
                    f"{original_status!r}"
                )

        document.clear()
        document.update({
            "attempts":
                restored_attempts,
            "legacy_attempts":
                original_attempts,
            "legacy_terminal_status":
                original_status,
            "cellar_attempts": 0,
            "status": status,
            "retryable": (
                status
                in {
                    "PENDING",
                    "PENDING_CELLAR",
                }
            ),
            "final_classification": (
                "LEGACY_SUCCESS"
                if status == "SUCCESS"
                else None
            ),
            "decision_code": None,
            "decision_reason": None,
            "result": None,
            "attempt_history":
                history,
        })

    state[
        "version"
    ] = 2
    state[
        "migration"
    ] = {
        "from_version": 1,
        "to_version": 2,
        "preserved_legacy_attempts":
            True,
        "cellar_recovery_lane":
            True,
    }

    return state


def _write_stage2_audit_workbook_base(
    *,
    state: dict,
    scope: List[dict],
    output_path: Path,
    scope_fingerprint: str,
) -> Path:
    import hashlib
    import json
    from datetime import datetime, timezone
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    workspace = (
        Path(
            config.DATA_PATH
        ).parent
    )
    audit_dir = (
        workspace
        / "output"
        / "audit"
    )
    audit_dir.mkdir(
        parents=True,
        exist_ok=True,
    )
    audit_path = (
        audit_dir
        / "PIPELINE_AUDIT.xlsx"
    )

    documents = (
        state.get(
            "documents"
        )
        or []
    )

    if len(documents) != len(
        scope
    ):
        raise RuntimeError(
            "Cannot build Stage-2 audit: state/scope cardinality mismatch"
        )

    workbook = Workbook()
    workbook.remove(
        workbook.active
    )

    for name in (
        _STAGE2_AUDIT_SHEETS
    ):
        workbook.create_sheet(
            name
        )

    def append_table(
        sheet_name: str,
        rows: List[dict],
    ) -> None:
        sheet = workbook[
            sheet_name
        ]

        if not rows:
            sheet.append(
                ["No data"]
            )
            return

        headers = []
        seen = set()

        for row in rows:
            for key in row:
                if key not in seen:
                    seen.add(key)
                    headers.append(
                        key
                    )

        sheet.append(
            headers
        )

        for cell in sheet[1]:
            cell.font = Font(
                bold=True,
            )
            cell.fill = PatternFill(
                fill_type="solid",
                fgColor="D9EAF7",
            )

        for row in rows:
            values = []

            for header in headers:
                value = row.get(
                    header
                )

                if isinstance(
                    value,
                    (
                        dict,
                        list,
                        tuple,
                        set,
                    ),
                ):
                    value = (
                        json.dumps(
                            value,
                            ensure_ascii=False,
                            sort_keys=True,
                        )
                    )

                values.append(
                    value
                )

            sheet.append(
                values
            )

        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = (
            sheet.dimensions
        )

        for index, header in enumerate(
            headers,
            start=1,
        ):
            width = min(
                40,
                max(
                    12,
                    len(
                        str(
                            header
                        )
                    )
                    + 2,
                ),
            )
            sheet.column_dimensions[
                get_column_letter(
                    index
                )
            ].width = width

    def resolve_audit_doc_path(
        base_celex: str,
        selected_hint: str | None,
    ) -> Path:
        output_root = Path(output_path)

        base_candidate = output_root / base_celex

        if selected_hint:
            selected_text = str(
                selected_hint
            )
            selected_candidate = (
                output_root
                / selected_text
            )

            if (
                selected_text.upper()
                == base_celex.upper()
            ):
                return base_candidate

            existing = [
                candidate
                for candidate
                in (
                    base_candidate,
                    selected_candidate,
                )
                if candidate.is_dir()
            ]

            if len(existing) == 1:
                return existing[0]

            if len(existing) > 1:
                marker_matches = []

                for candidate in existing:
                    marker = (
                        candidate
                        / "selected_identity.json"
                    )

                    if not marker.is_file():
                        continue

                    try:
                        marker_payload = (
                            json.loads(
                                marker.read_text(
                                    encoding="utf-8"
                                )
                            )
                        )
                    except Exception:
                        continue

                    marker_selected = str(
                        marker_payload.get(
                            "selected_celex"
                        )
                        or ""
                    ).upper()

                    if (
                        marker_selected
                        == selected_text.upper()
                    ):
                        marker_matches.append(
                            candidate
                        )

                if len(marker_matches) == 1:
                    return marker_matches[0]

                raise RuntimeError(
                    "Cannot build Stage-2 audit: ambiguous structured "
                    "physical storage for "
                    f"{base_celex} / {selected_text}: "
                    + repr(
                        sorted(
                            candidate.name
                            for candidate
                            in existing
                        )
                    )
                )

            # Structured terminal rows may legitimately have no physical
            # directory (for example NO_ENGLISH_EXPRESSION). Keep the exact
            # selected identity in audit metadata, but use the base location
            # as the empty physical inventory path.
            return base_candidate

        candidates = []
        if base_candidate.is_dir():
            candidates.append(base_candidate)

        consolidated_prefix = "0" + base_celex[1:] + "-"
        if output_root.is_dir():
            for candidate in output_root.iterdir():
                name = candidate.name.upper()
                suffix = name[len(consolidated_prefix):]
                if (
                    candidate.is_dir()
                    and name.startswith(consolidated_prefix)
                    and len(name) == len(consolidated_prefix) + 8
                    and suffix.isdigit()
                ):
                    candidates.append(candidate)

        unique = []
        seen = set()
        for candidate in candidates:
            key = str(candidate.resolve()).casefold()
            if key not in seen:
                seen.add(key)
                unique.append(candidate)

        if len(unique) == 1:
            return unique[0]

        if len(unique) > 1:
            raise RuntimeError(
                "Cannot build Stage-2 audit: ambiguous legacy physical identity for "
                f"{base_celex}: "
                + repr(sorted(candidate.name for candidate in unique))
            )

        return base_candidate

    doc_rows = []
    attempt_rows = []
    format_rows = []
    decision_rows = []

    status_counts = {}

    for position, (
        scope_row,
        document,
    ) in enumerate(
        zip(
            scope,
            documents,
        )
    ):
        doc_type = str(
            scope_row["type"]
        )
        year = int(
            scope_row["year"]
        )
        number = int(
            scope_row["number"]
        )
        base_celex = (
            _cellar_base_celex(
                doc_type,
                year,
                number,
            )
        )

        result = (
            document.get(
                "result"
            )
            or {}
        )

        doc_path = (
            resolve_audit_doc_path(
                base_celex,
                result.get(
                    "selected_celex"
                ),
            )
        )

        selected_celex = (
            result.get(
                "selected_celex"
            )
        )

        if not selected_celex:
            identity_marker = (
                doc_path
                / "selected_identity.json"
            )

            if identity_marker.is_file():
                try:
                    selected_celex = (
                        json.loads(
                            identity_marker.read_text(
                                encoding="utf-8"
                            )
                        ).get(
                            "selected_celex"
                        )
                    )
                except Exception:
                    selected_celex = None

        eli_url = None
        eli_marker = (
            doc_path
            / "eli_url.txt"
        )

        if eli_marker.is_file():
            try:
                eli_url = (
                    eli_marker.read_text(
                        encoding="utf-8"
                    ).strip()
                )
            except OSError:
                eli_url = None

        if (
            not selected_celex
            and eli_url
        ):
            selected_celex = (
                _selected_celex_from_eli_url(
                    base_celex,
                    eli_url,
                )
            )

        selected_celex = (
            selected_celex
            or (
                doc_path.name.upper()
                if doc_path.is_dir()
                else base_celex
            )
        )

        selected_is_consolidated = (
            str(
                selected_celex
            ).startswith("0")
            and "-"
            in str(
                selected_celex
            )
        )

        selected_date = None
        if selected_is_consolidated:
            selected_date = str(
                selected_celex
            ).rsplit(
                "-",
                1,
            )[-1]

        status = str(
            document.get(
                "status"
            )
        )
        status_counts[
            status
        ] = (
            status_counts.get(
                status,
                0,
            )
            + 1
        )

        inventory = (
            _document_file_inventory(
                doc_path
            )
            if doc_path.is_dir()
            else {
                "files": [],
                "ready": {
                    "xml": False,
                    "pdf": False,
                    "html": False,
                    "rdf": False,
                },
            }
        )

        final_classification = (
            document.get(
                "final_classification"
            )
            or result.get(
                "classification"
            )
            or (
                "LEGACY_SUCCESS"
                if status == "SUCCESS"
                else None
            )
        )

        provider = (
            result.get(
                "provider"
            )
            or (
                "ELI_LEGACY"
                if status
                == "SUCCESS"
                else None
            )
        )

        doc_rows.append({
            "run_id":
                scope_fingerprint,
            "position":
                position,
            "document_type":
                doc_type,
            "year": year,
            "number": number,
            "base_celex":
                base_celex,
            "selected_celex":
                selected_celex,
            "selected_is_consolidated":
                selected_is_consolidated,
            "selected_consolidation_date":
                selected_date,
            "requested_language":
                "ENG",
            "selected_language":
                result.get(
                    "selected_language"
                )
                or (
                    "ENG"
                    if status
                    == "SUCCESS"
                    else None
                ),
            "eli_url":
                eli_url,
            "acquisition_provider":
                provider,
            "acquisition_route":
                result.get(
                    "route"
                ),
            "cellar_work_uri":
                result.get(
                    "cellar_work_uri"
                ),
            "legacy_attempt_count":
                document.get(
                    "legacy_attempts",
                    document.get(
                        "attempts",
                        0,
                    ),
                ),
            "cellar_attempt_count":
                document.get(
                    "cellar_attempts",
                    0,
                ),
            "final_status":
                status,
            "final_classification":
                final_classification,
            "decision_code":
                document.get(
                    "decision_code"
                )
                or result.get(
                    "decision_code"
                ),
            "decision_reason":
                document.get(
                    "decision_reason"
                )
                or result.get(
                    "decision_reason"
                ),
            "base_substitution_used":
                False,
            "language_substitution_used":
                False,
            "xml_ready":
                inventory[
                    "ready"
                ][
                    "xml"
                ],
            "pdf_ready":
                inventory[
                    "ready"
                ][
                    "pdf"
                ],
            "html_ready":
                inventory[
                    "ready"
                ][
                    "html"
                ],
            "rdf_ready":
                inventory[
                    "ready"
                ][
                    "rdf"
                ],
        })

        history = list(
            document.get(
                "attempt_history"
            )
            or []
        )

        for attempt_index, attempt in enumerate(
            history,
            start=1,
        ):
            attempt_rows.append({
                "run_id":
                    scope_fingerprint,
                "position":
                    position,
                "base_celex":
                    base_celex,
                "selected_celex":
                    selected_celex,
                "attempt_index":
                    attempt_index,
                "provider":
                    attempt.get(
                        "provider"
                    ),
                "route":
                    attempt.get(
                        "route"
                    ),
                "url":
                    attempt.get(
                        "url"
                    ),
                "http_status":
                    attempt.get(
                        "http_status"
                    ),
                "content_type":
                    attempt.get(
                        "content_type"
                    ),
                "content_length":
                    attempt.get(
                        "content_length"
                    ),
                "classification":
                    attempt.get(
                        "classification"
                    ),
                "elapsed_seconds":
                    attempt.get(
                        "elapsed_seconds"
                    ),
                "error":
                    attempt.get(
                        "error"
                    ),
            })

        for file_row in (
            inventory[
                "files"
            ]
        ):
            format_rows.append({
                "run_id":
                    scope_fingerprint,
                "position":
                    position,
                "base_celex":
                    base_celex,
                "selected_celex":
                    selected_celex,
                "format":
                    file_row[
                        "format"
                    ],
                "path":
                    file_row[
                        "path"
                    ],
                "size_bytes":
                    file_row[
                        "size_bytes"
                    ],
                "sha256":
                    file_row[
                        "sha256"
                    ],
                "required":
                    file_row[
                        "format"
                    ]
                    in {
                        "xml",
                        "pdf",
                        "html",
                    },
            })

        decision_rows.append({
            "run_id":
                scope_fingerprint,
            "position":
                position,
            "base_celex":
                base_celex,
            "selected_celex":
                selected_celex,
            "status":
                status,
            "classification":
                final_classification,
            "retryable":
                document.get(
                    "retryable"
                ),
            "decision_code":
                document.get(
                    "decision_code"
                )
                or result.get(
                    "decision_code"
                ),
            "decision_reason":
                document.get(
                    "decision_reason"
                )
                or result.get(
                    "decision_reason"
                ),
            "base_substitution_used":
                False,
            "language_substitution_used":
                False,
        })

    run_rows = [
        {
            "key":
                "run_id",
            "value":
                scope_fingerprint,
        },
        {
            "key":
                "generated_at_utc",
            "value":
                datetime.now(
                    timezone.utc
                ).isoformat(),
        },
        {
            "key":
                "stage2_scope_count",
            "value":
                len(scope),
        },
        {
            "key":
                "state_version",
            "value":
                state.get(
                    "version"
                ),
        },
        {
            "key":
                "status_counts",
            "value":
                status_counts,
        },
        {
            "key":
                "requested_language",
            "value":
                "ENG",
        },
        {
            "key":
                "required_formats",
            "value":
                "FORMEX/XML + PDF + HTML",
        },
        {
            "key":
                "rdf_policy",
            "value":
                "OPTIONAL_BEST_EFFORT",
        },
        {
            "key":
                "large_payload_policy",
            "value":
                "STREAM_TO_DISK_NO_ARBITRARY_SIZE_CEILING",
        },
    ]

    evidence_rows = [
        {
            "phase": "P2-04H",
            "sha256":
                "bb4397b7665510b56eed63c953197c6379ddb88ff5ad4e01efb5cffd7762a334",
            "finding":
                "108/108 ELI failures had a CELEX/CELLAR alternate identity route.",
        },
        {
            "phase": "P2-04O5",
            "sha256":
                "66dd1b7b49b2a4d12fd18e83320ae71d6824252fd479ec4b9112bcbfe28810f3",
            "finding":
                "17/17 exact consolidation gaps have no ENG Expression.",
        },
        {
            "phase": "P2-04P",
            "sha256":
                "23ff5a0eb78a46c3e7b6701e55297d10e3a67a48483902acd64ae0ce1c7365df",
            "finding":
                "91/91 non-language-gap exact identities resolved; item validation exposed 7 gaps.",
        },
        {
            "phase": "P2-04Q",
            "sha256":
                "c10e8e5f74b4357cb057f05021f231aa4c6ebfce8c24fd22c6ab14ebb984fcc0",
            "finding":
                "6/7 P gaps recovered with package semantics; FORMEX TIFF assets are legitimate.",
        },
        {
            "phase": "P2-04R",
            "sha256":
                "05302f2554dad0c652171bdd67242506ce42051be38a3028fe0fea559e8e37b3",
            "finding":
                "02016R0522-20260805 has no ENG PDF Manifestation.",
        },
        {
            "phase": "P2-04S0",
            "sha256":
                "6e88893a6b05e9ce9f1e9a597da233d6a2cace32a07d24f99cc3c0fd366ecca7",
            "finding":
                "Exact pre-patch production source contract captured.",
        },
        {
            "phase": "P2-04S1",
            "sha256":
                "53150d229f4a43955ec25549f85590def0fb1e25669baab23bea79d237b23652",
            "finding":
                "14/14 target production capabilities proven RED before patch.",
        },
    ]

    definition_rows = [
        {
            "term":
                "SUCCESS",
            "definition":
                "Exact requested English identity acquired with FORMEX/XML, PDF and HTML.",
        },
        {
            "term":
                "TERMINAL_UNAVAILABLE",
            "definition":
                "Exact identity is known but the frozen English product contract cannot be satisfied; no blind retry or substitution.",
        },
        {
            "term":
                "ENGLISH_CONSOLIDATION_NOT_AVAILABLE",
            "definition":
                "Exact consolidation Work exists but no ENG Expression is published.",
        },
        {
            "term":
                "ENGLISH_PDF_MANIFESTATION_NOT_AVAILABLE",
            "definition":
                "ENG Expression exists and FORMEX/HTML are available, but no ENG PDF Manifestation is published.",
        },
        {
            "term":
                "RDF",
            "definition":
                "Optional best-effort format; RDF failure never blocks Stage-2 content success.",
        },
        {
            "term":
                "Large payload",
            "definition":
                "Downloaded in streaming mode to disk with incremental hashing; no arbitrary body-size ceiling.",
        },
        {
            "term":
                "Substitution",
            "definition":
                "Base act, OJ, alternate consolidation date, or non-ENG language used in place of the exact selected ENG identity. Frozen policy: forbidden.",
        },
    ]

    append_table(
        "Run_Summary",
        run_rows,
    )
    append_table(
        "Stage2_Documents",
        doc_rows,
    )
    append_table(
        "Stage2_Attempts",
        attempt_rows,
    )
    append_table(
        "Stage2_Formats",
        format_rows,
    )
    append_table(
        "Stage2_Decisions",
        decision_rows,
    )
    append_table(
        "Evidence",
        evidence_rows,
    )
    append_table(
        "Audit_Definitions",
        definition_rows,
    )

    workbook.save(
        audit_path
    )

    return audit_path


def _write_stage2_audit_workbook(
    *,
    state: dict,
    scope: List[dict],
    output_path: Path,
    scope_fingerprint: str,
) -> Path:
    import json
    from openpyxl import load_workbook

    audit_path = (
        _write_stage2_audit_workbook_base(
            state=state,
            scope=scope,
            output_path=output_path,
            scope_fingerprint=
                scope_fingerprint,
        )
    )

    workbook = load_workbook(
        audit_path
    )

    try:
        if list(
            workbook.sheetnames
        ) != list(
            _STAGE2_AUDIT_SHEETS
        ):
            raise RuntimeError(
                "Stage-2 audit sheet contract drift"
            )

        documents = (
            state.get(
                "documents"
            )
            or []
        )

        by_position = {
            position: document
            for position, document
            in enumerate(
                documents
            )
        }

        def headers(sheet):
            return {
                str(cell.value):
                    index
                for index, cell
                in enumerate(
                    sheet[1],
                    start=1,
                )
                if cell.value is not None
            }

        def ensure_columns(
            sheet,
            names,
        ):
            mapping = headers(
                sheet
            )
            next_col = (
                sheet.max_column
                + 1
            )

            for name in names:
                if name in mapping:
                    continue
                sheet.cell(
                    row=1,
                    column=next_col,
                    value=name,
                )
                mapping[
                    name
                ] = next_col
                next_col += 1

            return mapping

        attempt_sheet = workbook[
            "Stage2_Attempts"
        ]
        attempt_headers = (
            ensure_columns(
                attempt_sheet,
                [
                    "candidate_rank",
                    "candidate_celex",
                    "candidate_kind",
                ],
            )
        )

        position_col = attempt_headers[
            "position"
        ]
        attempt_index_col = (
            attempt_headers[
                "attempt_index"
            ]
        )

        for row_number in range(
            2,
            attempt_sheet.max_row + 1,
        ):
            position = int(
                attempt_sheet.cell(
                    row=row_number,
                    column=position_col,
                ).value
            )
            attempt_index = int(
                attempt_sheet.cell(
                    row=row_number,
                    column=attempt_index_col,
                ).value
            )

            history = list(
                by_position[
                    position
                ].get(
                    "attempt_history"
                )
                or []
            )

            attempt = (
                history[
                    attempt_index - 1
                ]
                if (
                    1
                    <= attempt_index
                    <= len(history)
                )
                else {}
            )

            for name in (
                "candidate_rank",
                "candidate_celex",
                "candidate_kind",
            ):
                attempt_sheet.cell(
                    row=row_number,
                    column=
                        attempt_headers[
                            name
                        ],
                    value=
                        attempt.get(name),
                )

        decision_sheet = workbook[
            "Stage2_Decisions"
        ]
        decision_headers = (
            ensure_columns(
                decision_sheet,
                [
                    "fallback_used",
                    "fallback_depth",
                    "selected_candidate_rank",
                    "selected_candidate_celex",
                    "original_fallback_used",
                    "candidate_ladder_json",
                ],
            )
        )

        decision_position_col = (
            decision_headers[
                "position"
            ]
        )

        for row_number in range(
            2,
            decision_sheet.max_row + 1,
        ):
            position = int(
                decision_sheet.cell(
                    row=row_number,
                    column=
                        decision_position_col,
                ).value
            )
            result = (
                by_position[
                    position
                ].get(
                    "result"
                )
                or {}
            )

            values = {
                "fallback_used":
                    bool(
                        result.get(
                            "fallback_used"
                        )
                    ),
                "fallback_depth":
                    result.get(
                        "fallback_depth"
                    ),
                "selected_candidate_rank":
                    result.get(
                        "selected_candidate_rank"
                    ),
                "selected_candidate_celex":
                    result.get(
                        "selected_candidate_celex"
                    ),
                "original_fallback_used":
                    bool(
                        result.get(
                            "original_fallback_used"
                        )
                    ),
                "candidate_ladder_json":
                    json.dumps(
                        result.get(
                            "candidate_ladder"
                        )
                        or [],
                        ensure_ascii=False,
                        sort_keys=True,
                    ),
            }

            for name, value in (
                values.items()
            ):
                decision_sheet.cell(
                    row=row_number,
                    column=
                        decision_headers[
                            name
                        ],
                    value=value,
                )

            if (
                "base_substitution_used"
                in decision_headers
            ):
                decision_sheet.cell(
                    row=row_number,
                    column=
                        decision_headers[
                            "base_substitution_used"
                        ],
                    value=bool(
                        result.get(
                            "original_fallback_used"
                        )
                    ),
                )

        document_sheet = workbook[
            "Stage2_Documents"
        ]
        document_headers = (
            ensure_columns(
                document_sheet,
                [
                    "fallback_used",
                    "fallback_depth",
                    "selected_candidate_rank",
                    "selected_candidate_celex",
                    "original_fallback_used",
                ],
            )
        )
        document_position_col = (
            document_headers[
                "position"
            ]
        )

        for row_number in range(
            2,
            document_sheet.max_row + 1,
        ):
            position = int(
                document_sheet.cell(
                    row=row_number,
                    column=
                        document_position_col,
                ).value
            )
            result = (
                by_position[
                    position
                ].get(
                    "result"
                )
                or {}
            )
            values = {
                "fallback_used":
                    bool(
                        result.get(
                            "fallback_used"
                        )
                    ),
                "fallback_depth":
                    result.get(
                        "fallback_depth"
                    ),
                "selected_candidate_rank":
                    result.get(
                        "selected_candidate_rank"
                    ),
                "selected_candidate_celex":
                    result.get(
                        "selected_candidate_celex"
                    ),
                "original_fallback_used":
                    bool(
                        result.get(
                            "original_fallback_used"
                        )
                    ),
            }

            for name, value in values.items():
                document_sheet.cell(
                    row=row_number,
                    column=
                        document_headers[
                            name
                        ],
                    value=value,
                )

            if (
                "base_substitution_used"
                in document_headers
            ):
                document_sheet.cell(
                    row=row_number,
                    column=
                        document_headers[
                            "base_substitution_used"
                        ],
                    value=bool(
                        result.get(
                            "original_fallback_used"
                        )
                    ),
                )

        summary_sheet = workbook[
            "Run_Summary"
        ]
        summary_sheet.append([
            "version_fallback_policy",
            (
                "CONSOLIDATIONS_NEWEST_TO_OLDEST_"
                "THEN_ORIGINAL_REQUIRED_ENG_"
                "XML_PDF_HTML"
            ),
        ])
        summary_sheet.append([
            "technical_failure_policy",
            (
                "NO_VERSION_FALLBACK_ON_TRANSIENT_"
                "OR_TECHNICAL_FAILURE"
            ),
        ])

        definitions = workbook[
            "Audit_Definitions"
        ]

        definition_headers = headers(
            definitions
        )
        term_col = definition_headers.get(
            "term"
        )
        definition_col = (
            definition_headers.get(
                "definition"
            )
        )

        if term_col and definition_col:
            for row_number in range(
                2,
                definitions.max_row + 1,
            ):
                if (
                    str(
                        definitions.cell(
                            row=row_number,
                            column=term_col,
                        ).value
                        or ""
                    )
                    == "Substitution"
                ):
                    definitions.cell(
                        row=row_number,
                        column=definition_col,
                        value=(
                            "Unordered/arbitrary identity substitution is "
                            "forbidden. Ordered version fallback is allowed "
                            "only after a newer candidate is proven unable "
                            "to satisfy required ENG formats."
                        ),
                    )

            definitions.append([
                "Candidate ladder",
                (
                    "All eligible consolidations <= reference date ordered "
                    "newest-to-oldest, followed by original/base."
                ),
            ])
            definitions.append([
                "Version fallback",
                (
                    "Move to the next older legal version only after proven "
                    "required-format/language unavailability of the current "
                    "candidate."
                ),
            ])
            definitions.append([
                "Technical failure",
                (
                    "Transient/network/retrieval failure. It remains retryable "
                    "and must never cause fallback to an older legal version."
                ),
            ])

        evidence = workbook[
            "Evidence"
        ]
        evidence.append([
            "P2-05S2D-v2a",
            (
                "62964c7547fae5602817f18d9f0512dc3f11c0e7ad36be4e9c00ec274978bc97"
            ),
            (
                "Clean RED proving ordered version fallback and traceability "
                "were absent before the P2-05 patch."
            ),
        ])
        evidence.append([
            "P2-05S2E",
            (
                "9a9991a14dad05decde8bf48ce260edf8b54e48a3cb10fe079d22114d5b89dc8"
            ),
            (
                "Frozen P2-05 fallback, resume-v2 and audit contract."
            ),
        ])

        workbook.save(
            audit_path
        )

    finally:
        workbook.close()

    return audit_path

def _validate_downloaded_content(
    path: Path,
    manifest_type: str,
    response: requests.Response,
) -> None:
    # Validate streamed content before atomic publication.
    if (
        not path.is_file()
        or path.stat().st_size == 0
    ):
        raise ValueError(
            f"Réponse vide : {response.url}"
        )

    content_type = str(
        response.headers.get(
            "Content-Type",
            "",
        )
        or ""
    ).split(
        ";",
        1,
    )[0].strip().lower()

    with path.open(
        "rb"
    ) as handle:
        prefix = handle.read(
            4096
        )

    stripped = prefix.lstrip()
    lowered = stripped.lower()
    manifest_key = str(
        manifest_type
    ).strip().lower()

    # A real ZIP is detected from archive structure, not filename suffix.
    if zipfile.is_zipfile(
        path
    ):
        if manifest_key in {
            "fmx4",
            "fmx3",
            "fmx2",
        }:
            detail = (
                _validate_formex_package(
                    path
                )
            )
            if not detail.get(
                "valid"
            ):
                raise ValueError(
                    "Package FORMEX ZIP invalide "
                    f"pour {manifest_type}: "
                    f"{response.url}"
                )
        return

    # Bytes beginning with PK are not enough to prove a ZIP.
    if stripped.startswith(
        b"PK"
    ):
        raise ValueError(
            "Pseudo-ZIP invalide "
            f"pour {manifest_type}: "
            f"{response.url}"
        )

    html_like = (
        lowered.startswith(
            b"<!doctype html"
        )
        or lowered.startswith(
            b"<html"
        )
        or b"<html"
        in lowered[:1024]
    )

    if manifest_key in {
        "pdfa1a",
        "pdfa2a",
        "pdf",
    }:
        if (
            content_type
            in {
                "text/html",
                "application/xhtml+xml",
            }
            or html_like
        ):
            raise ValueError(
                "Contenu HTML reçu à la place "
                f"d'un PDF : {response.url}"
            )

        if not stripped.startswith(
            b"%PDF-"
        ):
            raise ValueError(
                f"Signature PDF invalide : {response.url}"
            )
        return

    if manifest_key in {
        "fmx4",
        "fmx3",
        "fmx2",
    }:
        if (
            content_type
            in {
                "text/html",
                "application/xhtml+xml",
            }
            or html_like
        ):
            raise ValueError(
                "Contenu HTML reçu à la place du "
                f"FORMEX/XML : {response.url}"
            )

        detail = (
            _validate_formex_package(
                path
            )
        )
        if not detail.get(
            "valid"
        ):
            raise ValueError(
                f"Contenu FORMEX/XML invalide : {response.url}"
            )
        return

    if manifest_key in {
        "xhtml",
        "html",
    }:
        if not html_like:
            raise ValueError(
                f"Contenu HTML/XHTML invalide : {response.url}"
            )


def _download_file(
    url: str,
    output_dir: Path,
    manifest_type: str,
    proxies: Optional[dict],
    extract_zips: bool,
    session: requests.Session,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = _safe_filename_from_url(url, f"{manifest_type}.bin")
    if f"{manifest_type}." in filename:
        filename = filename.split(f"{manifest_type}.", 1)[-1]

    filepath = output_dir / filename
    tmp_path = filepath.with_suffix(filepath.suffix + ".part")

    # P1-06O5/O6: reuse only a locally validated final PDF/FORMEX file.
    # Invalid, empty, or partial files must continue through the normal
    # download -> validation -> atomic replace path.
    manifest_key = str(manifest_type).strip().lower()
    if (
        manifest_key in {"pdfa1a", "pdfa2a", "fmx4"}
        and filepath.is_file()
    ):
        cached_response = requests.Response()
        cached_response.url = url
        cached_response.headers = {}

        try:
            _validate_downloaded_content(
                filepath,
                manifest_type,
                cached_response,
            )
        except (OSError, ValueError):
            pass
        else:
            return filepath

    response = session.get(
        url,
        stream=True,
        timeout=config.DOWNLOAD_TIMEOUT,
        headers={"Accept": "*/*"},
    )
    response.raise_for_status()

    with tmp_path.open("wb") as fh:
        for chunk in response.iter_content(chunk_size=64 * 1024):
            if chunk:
                fh.write(chunk)

    try:
        _validate_downloaded_content(
            tmp_path,
            manifest_type,
            response,
        )
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    tmp_path.replace(filepath)

    if extract_zips and filepath.suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(filepath, "r") as zip_ref:
                zip_ref.extractall(output_dir)
            filepath.unlink()
        except zipfile.BadZipFile:
            pass

    return filepath


def _download_manifestations(
    manifestations: Dict[Tuple[str, str], List[str]],
    doc_path: Path,
    proxies: Optional[dict],
    extract_zips: bool,
    session: requests.Session,
) -> dict[str, int]:
    stats = {"xml": 0, "pdf": 0, "html": 0}

    for (file_ext, manifest_type), urls in manifestations.items():
        target = doc_path / file_ext
        for url in urls:
            try:
                _download_file(
                    url,
                    target,
                    manifest_type,
                    proxies,
                    extract_zips,
                    session,
                )
                stats[file_ext] = stats.get(file_ext, 0) + 1
            except Exception as exc:
                print(f"[eli_scraper] Échec téléchargement {url} : {exc}")

    return stats


def _extract_celex_from_eli_page(soup: BeautifulSoup) -> Optional[str]:
    for tag in soup.find_all("meta", attrs={"property": "eli:id_local"}):
        value = tag.get("content") or tag.get("resource")
        if value:
            match = re.search(r"(3\d{4}[A-Z]\d+)", str(value), re.IGNORECASE)
            if match:
                return match.group(1).upper()
            return str(value).replace("CELEX:", "").strip().upper()

    text = soup.get_text(" ", strip=True)
    match = re.search(r"\b3\d{4}[A-Z]\d+\b", text)
    return match.group(0).upper() if match else None


def _fallback_direct_formats(
    celex_id: str,
    doc_path: Path,
    session: requests.Session,
    formats: Optional[set[str]] = None,
) -> dict[str, int]:
    """Direct EUR-Lex fallback, streamed to disk and strictly validated."""
    targets = {
        "pdf": (
            build_eurlex_pdf_url(
                celex_id
            ),
            "pdf",
            ".pdf",
        ),
        "html": (
            f"{config.EURLEX_BASE_URL}/legal-content/EN/TXT/HTML/"
            f"?uri=CELEX:{celex_id}",
            "html",
            ".html",
        ),
        "xml": (
            f"{config.EURLEX_BASE_URL}/legal-content/EN/TXT/XML/"
            f"?uri=CELEX:{celex_id}",
            "fmx4",
            ".xml",
        ),
    }

    requested_formats = (
        set(targets)
        if formats is None
        else {
            str(folder).strip().lower()
            for folder in formats
        }
    )

    stats = {
        folder: 0
        for folder in targets
    }

    for folder, (
        url,
        manifest_type,
        suffix,
    ) in targets.items():
        if folder not in requested_formats:
            continue

        target_dir = (
            doc_path
            / folder
        )
        target_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        streamed = (
            _stream_response_to_temp(
                session,
                url,
                target_dir,
                timeout=
                    config.DOWNLOAD_TIMEOUT,
                label=(
                    "EURLEX_DIRECT_"
                    f"{folder}"
                ),
            )
        )

        temp_path = (
            Path(
                streamed[
                    "temp_path"
                ]
            )
            if streamed.get(
                "temp_path"
            )
            else None
        )

        if (
            temp_path is None
            or not temp_path.is_file()
            or temp_path.stat().st_size
            == 0
        ):
            if streamed.get(
                "classification"
            ) not in {
                "HTTP_202",
                "HTTP_2XX_STREAMED_EMPTY",
            }:
                print(
                    "[eli_scraper] "
                    f"Fallback {folder} non disponible "
                    f"pour {celex_id}: "
                    f"{streamed.get('classification')}"
                )
            continue

        response_meta = (
            requests.Response()
        )
        response_meta.url = url
        response_meta.headers = {
            "Content-Type":
                streamed.get(
                    "content_type"
                )
                or ""
        }

        try:
            _validate_downloaded_content(
                temp_path,
                manifest_type,
                response_meta,
            )

            final_path = (
                target_dir
                / (
                    f"{celex_id}"
                    f"{suffix}"
                )
            )

            temp_path.replace(
                final_path
            )
            temp_path = None
            stats[folder] = 1

        except (
            OSError,
            ValueError,
        ) as exc:
            print(
                "[eli_scraper] "
                f"Fallback {folder} invalide "
                f"pour {celex_id}: {exc}"
            )

        finally:
            if (
                temp_path is not None
                and temp_path.exists()
            ):
                temp_path.unlink(
                    missing_ok=True
                )

    return stats



_RDF_XML_ROOT = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}RDF"


def _validate_rdf_notice_bytes(
    content: bytes,
    source_url: str,
) -> None:
    from xml.etree import ElementTree

    if not content:
        raise ValueError(
            f"Contenu RDF vide pour {source_url}"
        )

    try:
        root = ElementTree.fromstring(content)
    except ElementTree.ParseError as exc:
        raise ValueError(
            f"RDF/XML invalide pour {source_url}: {exc}"
        ) from exc

    if root.tag != _RDF_XML_ROOT:
        raise ValueError(
            f"Racine RDF/XML invalide pour {source_url}: {root.tag}"
        )


def _validate_rdf_notice_file(
    path: Path,
    source_url: str,
) -> None:
    _validate_rdf_notice_bytes(
        path.read_bytes(),
        source_url,
    )


def _download_rdf_notices(
    celex_id: str,
    doc_path: Path,
    session: requests.Session,
) -> dict[str, int]:
    # RDF is explicitly optional/best-effort for Stage 2.
    source_url = (
        "https://publications.europa.eu/resource/celex/"
        f"{celex_id}"
    )

    variants = {
        "object_full.rdf":
            "application/rdf+xml",
        "tree_full.rdf":
            "application/rdf+xml;notice=tree",
    }

    rdf_dir = (
        doc_path
        / "rdf"
    )
    rdf_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    stats = {
        "object_full.rdf": 0,
        "tree_full.rdf": 0,
    }

    for filename, accept in (
        variants.items()
    ):
        path = (
            rdf_dir
            / filename
        )
        tmp_path = (
            path.with_suffix(
                path.suffix
                + ".part"
            )
        )

        if path.is_file():
            try:
                _validate_rdf_notice_file(
                    path,
                    source_url,
                )
            except (
                OSError,
                ValueError,
            ):
                pass
            else:
                stats[
                    filename
                ] = 1
                continue

        response = None

        try:
            response = session.get(
                source_url,
                timeout=
                    config.DOWNLOAD_TIMEOUT,
                headers={
                    "Accept":
                        accept
                },
                stream=True,
            )
            response.raise_for_status()

            with tmp_path.open(
                "wb"
            ) as handle:
                for chunk in (
                    response.iter_content(
                        chunk_size=
                            64 * 1024
                    )
                ):
                    if chunk:
                        handle.write(
                            chunk
                        )

            _validate_rdf_notice_file(
                tmp_path,
                response.url
                or source_url,
            )

            tmp_path.replace(
                path
            )
            stats[
                filename
            ] = 1

        except Exception as exc:
            tmp_path.unlink(
                missing_ok=True
            )
            print(
                "[eli_scraper] "
                "RDF optionnel indisponible "
                f"{filename} pour {celex_id}: "
                f"{type(exc).__name__}: {exc}"
            )

        finally:
            if response is not None:
                response.close()

    return stats


def scrape_eli_content(
    eli_url: str,
    proxies: Optional[dict] = None,
    timeout=None,
    output_path: str | Path = ".",
    extract_zips: bool = True,
    session: Optional[requests.Session] = None,
) -> Optional[str]:
    own_session = session is None
    session = session or build_session(
        proxies
    )

    try:
        response = session.get(
            eli_url,
            timeout=(
                timeout
                or config.REQUEST_TIMEOUT
            ),
            headers={
                "Accept":
                    "text/html,application/xhtml+xml,*/*;q=0.8"
            },
        )
        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "lxml",
        )

        celex_id = (
            _extract_celex_from_eli_page(
                soup
            )
        )

        if not celex_id:
            raise ValueError(
                "Impossible d'identifier le CELEX "
                f"depuis {eli_url}"
            )

        doc_path = (
            Path(output_path)
            / celex_id
        )
        doc_path.mkdir(
            parents=True,
            exist_ok=True,
        )

        notice_url = (
            f"{config.EURLEX_BASE_URL}/legal-content/EN/TXT/XML/"
            f"?uri=CELEX:{celex_id}"
        )

        notice_response = session.get(
            notice_url,
            timeout=
                config.REQUEST_TIMEOUT,
            headers={
                "Accept":
                    "application/xml,text/xml,*/*;q=0.8"
            },
        )
        notice_response.raise_for_status()

        notice_soup = BeautifulSoup(
            notice_response.content,
            "lxml",
        )

        manifestations = (
            _parse_manifestations(
                notice_soup
            )
        )

        stats = {
            "xml": 0,
            "pdf": 0,
            "html": 0,
        }

        if manifestations:
            stats.update(
                _download_manifestations(
                    manifestations,
                    doc_path,
                    proxies,
                    extract_zips,
                    session,
                )
            )

        missing_formats = {
            folder
            for folder
            in (
                "pdf",
                "html",
                "xml",
            )
            if stats.get(
                folder,
                0,
            ) == 0
        }

        if missing_formats:
            fallback_stats = (
                _fallback_direct_formats(
                    celex_id,
                    doc_path,
                    session,
                    formats=
                        missing_formats,
                )
            )

            for folder, count in (
                fallback_stats.items()
            ):
                stats[folder] = (
                    stats.get(
                        folder,
                        0,
                    )
                    + count
                )

        missing_required = [
            folder
            for folder
            in (
                "xml",
                "pdf",
                "html",
            )
            if stats.get(
                folder,
                0,
            ) == 0
        ]

        if missing_required:
            raise ValueError(
                "Formats Stage-2 requis absents "
                f"pour {celex_id}: "
                + ", ".join(
                    missing_required
                )
            )

        # RDF is optional and must never turn a valid required-format
        # acquisition into a document failure.
        try:
            _download_rdf_notices(
                celex_id,
                doc_path,
                session,
            )
        except Exception as exc:
            print(
                "[eli_scraper] "
                "RDF optionnel ignoré "
                f"pour {celex_id}: "
                f"{type(exc).__name__}: {exc}"
            )

        (
            doc_path
            / "eli_url.txt"
        ).write_text(
            eli_url,
            encoding="utf-8",
        )

        print(
            "[eli_scraper] "
            f"Contenu enregistré dans : "
            f"{doc_path}"
        )

        return str(
            doc_path
        )

    except (
        requests.RequestException,
        ValueError,
    ) as exc:
        print(
            "[eli_scraper] "
            f"Échec pour {eli_url} : {exc}"
        )
        return None

    finally:
        if own_session:
            session.close()


def scrape_from_tuple(
    doc_tuple: tuple[str, int, int],
    proxies: Optional[dict] = None,
    output_path: str | Path = ".",
) -> bool:
    result = (
        _acquire_from_tuple_result(
            doc_tuple,
            proxies,
            output_path,
        )
    )

    return bool(
        result.get(
            "success"
        )
    )


def scrape_documents_parallel(
    df: pd.DataFrame,
    proxies: Optional[dict] = None,
    output_path: str | Path = ".",
    n_jobs: int = config.N_JOBS,
    verbose: int = config.JOBLIB_VERBOSE,
    limit: Optional[int] = None,
) -> List[bool]:
    results = (
        _acquire_documents_parallel_results(
            df,
            proxies=proxies,
            output_path=output_path,
            n_jobs=n_jobs,
            verbose=verbose,
            limit=limit,
        )
    )

    return [
        bool(
            result.get(
                "success"
            )
        )
        for result
        in results
    ]


def _related_documents(df_links: pd.DataFrame) -> pd.DataFrame:
    required = {
        "Related_to_Type",
        "Related_to_Year",
        "Related_to_Number",
    }
    if not required.issubset(df_links.columns):
        return pd.DataFrame(columns=["Type", "Year", "Number"])

    related = df_links[
        ["Related_to_Type", "Related_to_Year", "Related_to_Number"]
    ].dropna()

    if related.empty:
        return pd.DataFrame(columns=["Type", "Year", "Number"])

    related = related.rename(
        columns={
            "Related_to_Type": "Type",
            "Related_to_Year": "Year",
            "Related_to_Number": "Number",
        }
    )

    allowed_related_types = {
        "regulation",
        "directive",
    }
    related = related[
        related["Type"]
        .astype(str)
        .str.strip()
        .str.casefold()
        .isin(allowed_related_types)
    ]

    return related


def run(
    df_links: pd.DataFrame,
    proxies: Optional[dict] = None,
    limit: Optional[int] = None,
) -> List[bool]:
    # P2-04S2: bounded ELI acquisition + exact CELLAR recovery lane,
    # persistent v2 state, terminal availability classes, and run audit.
    import hashlib as _hashlib
    import json as _json

    config.ensure_directories()

    output_path = (
        config.DATA_PATH
        / config.INPUTS_FOLDER
    )

    main = (
        df_links[
            [
                "Type",
                "Year",
                "Number",
            ]
        ]
        .drop_duplicates()
    )

    related = (
        _related_documents(
            df_links
        )
    )

    all_docs = (
        pd.concat(
            [
                main,
                related,
            ],
            ignore_index=True,
        )
        .dropna()
        .drop_duplicates()
    )

    if limit is not None:
        all_docs = (
            all_docs.iloc[
                :limit
            ].copy()
        )

    total = len(
        all_docs
    )

    print(
        "[eli_scraper] "
        f"{total} document(s) unique(s) à traiter."
    )

    if total == 0:
        return []

    configured_attempts = getattr(
        config,
        "ELI_AUTO_RETRY_MAX_ATTEMPTS",
        3,
    )

    try:
        max_attempts = int(
            configured_attempts
        )
    except (
        TypeError,
        ValueError,
    ) as exc:
        raise ValueError(
            "ELI_AUTO_RETRY_MAX_ATTEMPTS "
            "must be a positive integer, "
            f"got {configured_attempts!r}"
        ) from exc

    if max_attempts < 1:
        raise ValueError(
            "ELI_AUTO_RETRY_MAX_ATTEMPTS "
            "must be >= 1, "
            f"got {max_attempts}"
        )

    configured_cellar_attempts = (
        getattr(
            config,
            "CELLAR_RECOVERY_MAX_ATTEMPTS",
            2,
        )
    )

    try:
        cellar_max_attempts = int(
            configured_cellar_attempts
        )
    except (
        TypeError,
        ValueError,
    ) as exc:
        raise ValueError(
            "CELLAR_RECOVERY_MAX_ATTEMPTS "
            "must be a positive integer, "
            f"got {configured_cellar_attempts!r}"
        ) from exc

    if cellar_max_attempts < 1:
        raise ValueError(
            "CELLAR_RECOVERY_MAX_ATTEMPTS "
            "must be >= 1, "
            f"got {cellar_max_attempts}"
        )

    scope = [
        {
            "type":
                str(
                    row["Type"]
                ),
            "year":
                int(
                    row["Year"]
                ),
            "number":
                int(
                    row["Number"]
                ),
        }
        for _, row
        in all_docs.iterrows()
    ]

    scope_bytes = (
        _json.dumps(
            scope,
            ensure_ascii=False,
            sort_keys=True,
            separators=(
                ",",
                ":",
            ),
        ).encode(
            "utf-8"
        )
    )

    scope_fingerprint = (
        _hashlib.sha256(
            scope_bytes
        ).hexdigest()
    )

    state_dir = (
        Path(output_path)
        / ".eli_stage2_resume"
    )
    state_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    state_path = (
        state_dir
        / (
            f"{scope_fingerprint}"
            ".json"
        )
    )

    def _persist_state(
        payload,
    ) -> None:
        tmp_path = (
            state_path.with_suffix(
                state_path.suffix
                + ".tmp"
            )
        )

        tmp_path.write_text(
            _json.dumps(
                payload,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )

        tmp_path.replace(
            state_path
        )

    if state_path.is_file():
        try:
            state = _json.loads(
                state_path.read_text(
                    encoding="utf-8",
                )
            )
        except (
            OSError,
            ValueError,
            TypeError,
        ) as exc:
            raise RuntimeError(
                "Stage-2 persistent resume state "
                "is unreadable: "
                f"{state_path}"
            ) from exc

        if (
            state.get(
                "scope_fingerprint"
            )
            != scope_fingerprint
            or state.get(
                "scope"
            )
            != scope
        ):
            raise RuntimeError(
                "Stage-2 persistent resume state "
                "does not match the current "
                "acquisition scope: "
                f"{state_path}"
            )

        if state.get(
            "version"
        ) == 1:
            state = (
                _stage2_migrate_resume_state_v2(
                    state,
                    max_attempts,
                )
            )
            _persist_state(
                state
            )
            print(
                "[eli_scraper] "
                "État Stage-2 v1 migré vers v2; "
                "historique ELI préservé et lane "
                "CELLAR ouverte pour les échecs épuisés."
            )

        elif state.get(
            "version"
        ) != 2:
            raise RuntimeError(
                "Stage-2 persistent resume state "
                "has unsupported version: "
                f"{state.get('version')!r}"
            )

        documents = (
            state.get(
                "documents"
            )
        )

        if (
            not isinstance(
                documents,
                list,
            )
            or len(
                documents
            )
            != total
        ):
            raise RuntimeError(
                "Stage-2 persistent resume state "
                "has an invalid document cardinality."
            )

        print(
            "[eli_scraper] "
            "État de reprise persistant détecté: "
            f"{state_path}"
        )

    else:
        state = {
            "version": 2,
            "scope_fingerprint":
                scope_fingerprint,
            "scope": scope,
            "documents": [
                {
                    "attempts": 0,
                    "legacy_attempts": 0,
                    "legacy_terminal_status":
                        None,
                    "cellar_attempts": 0,
                    "status":
                        "PENDING",
                    "retryable": True,
                    "final_classification":
                        None,
                    "decision_code": None,
                    "decision_reason": None,
                    "result": None,
                    "attempt_history": [],
                }
                for _
                in scope
            ],
        }

        _persist_state(
            state
        )

    documents = state[
        "documents"
    ]

    valid_statuses = {
        "PENDING",
        "IN_PROGRESS",
        "FAILED",
        "SUCCESS",
        "PENDING_CELLAR",
        "IN_PROGRESS_CELLAR",
        "TERMINAL_UNAVAILABLE",
    }

    for index, document in enumerate(
        documents
    ):
        attempts = document.get(
            "attempts"
        )
        cellar_attempts = (
            document.get(
                "cellar_attempts",
                0,
            )
        )
        status = document.get(
            "status"
        )

        if (
            not isinstance(
                attempts,
                int,
            )
            or attempts < 0
        ):
            raise RuntimeError(
                "Stage-2 persistent resume state "
                "has an invalid attempt counter "
                f"at position {index}: "
                f"{attempts!r}"
            )

        if (
            not isinstance(
                cellar_attempts,
                int,
            )
            or cellar_attempts < 0
        ):
            raise RuntimeError(
                "Stage-2 persistent resume state "
                "has an invalid CELLAR attempt "
                f"counter at position {index}: "
                f"{cellar_attempts!r}"
            )

        if status not in valid_statuses:
            raise RuntimeError(
                "Stage-2 persistent resume state "
                "has an invalid status "
                f"at position {index}: "
                f"{status!r}"
            )

    # Interrupted workers do not consume a retry budget.
    recovered = 0

    for document in documents:
        if (
            document.get(
                "status"
            )
            == "IN_PROGRESS"
        ):
            document[
                "attempts"
            ] = max(
                0,
                int(
                    document.get(
                        "attempts",
                        0,
                    )
                )
                - 1,
            )
            document[
                "status"
            ] = "PENDING"
            recovered += 1

        elif (
            document.get(
                "status"
            )
            == "IN_PROGRESS_CELLAR"
        ):
            document[
                "cellar_attempts"
            ] = max(
                0,
                int(
                    document.get(
                        "cellar_attempts",
                        0,
                    )
                )
                - 1,
            )
            document[
                "status"
            ] = "PENDING_CELLAR"
            recovered += 1

    if recovered:
        _persist_state(
            state
        )
        print(
            "[eli_scraper] "
            "Reprise après interruption: "
            f"{recovered} document(s) restauré(s) "
            "sans consommation de budget."
        )

    def _final_results() -> List[bool]:
        return [
            document.get(
                "status"
            )
            == "SUCCESS"
            for document
            in documents
        ]

    def _pending_positions() -> list[int]:
        rows = []

        for index, document in enumerate(
            documents
        ):
            status = document.get(
                "status"
            )

            if (
                status
                == "PENDING_CELLAR"
                and int(
                    document.get(
                        "cellar_attempts",
                        0,
                    )
                )
                < cellar_max_attempts
            ):
                rows.append(
                    index
                )
                continue

            if (
                status
                in {
                    "PENDING",
                    "FAILED",
                }
                and bool(
                    document.get(
                        "retryable",
                        True,
                    )
                )
                and int(
                    document.get(
                        "attempts",
                        0,
                    )
                )
                < max_attempts
            ):
                rows.append(
                    index
                )

        return rows

    pending_positions = (
        _pending_positions()
    )

    while pending_positions:
        pending_docs = (
            all_docs.iloc[
                pending_positions
            ].copy()
        )

        route_hints = []
        previous_states = []

        for position in (
            pending_positions
        ):
            document = (
                documents[
                    position
                ]
            )
            previous_states.append({
                "status":
                    document.get(
                        "status"
                    ),
                "attempts":
                    int(
                        document.get(
                            "attempts",
                            0,
                        )
                    ),
                "cellar_attempts":
                    int(
                        document.get(
                            "cellar_attempts",
                            0,
                        )
                    ),
            })

            if (
                document.get(
                    "status"
                )
                == "PENDING_CELLAR"
            ):
                document[
                    "cellar_attempts"
                ] = (
                    int(
                        document.get(
                            "cellar_attempts",
                            0,
                        )
                    )
                    + 1
                )
                document[
                    "status"
                ] = (
                    "IN_PROGRESS_CELLAR"
                )
                route_hints.append(
                    "CELLAR_ONLY"
                )
            else:
                document[
                    "attempts"
                ] = (
                    int(
                        document.get(
                            "attempts",
                            0,
                        )
                    )
                    + 1
                )
                document[
                    "status"
                ] = (
                    "IN_PROGRESS"
                )
                route_hints.append(
                    None
                )

        _persist_state(
            state
        )

        try:
            attempt_results = (
                _acquire_documents_parallel_results(
                    pending_docs,
                    proxies=proxies,
                    output_path=
                        output_path,
                    limit=None,
                    route_hints=
                        route_hints,
                )
            )

        except Exception:
            for position, previous in zip(
                pending_positions,
                previous_states,
            ):
                document = (
                    documents[
                        position
                    ]
                )
                document[
                    "status"
                ] = previous[
                    "status"
                ]
                document[
                    "attempts"
                ] = previous[
                    "attempts"
                ]
                document[
                    "cellar_attempts"
                ] = previous[
                    "cellar_attempts"
                ]

            _persist_state(
                state
            )

            _write_stage2_audit_workbook(
                state=state,
                scope=scope,
                output_path=Path(
                    output_path
                ),
                scope_fingerprint=
                    scope_fingerprint,
            )
            raise

        if len(
            attempt_results
        ) != len(
            pending_positions
        ):
            raise RuntimeError(
                "Stage-2 structured acquisition "
                "returned an unexpected result count: "
                f"expected {len(pending_positions)}, "
                f"got {len(attempt_results)}"
            )

        for position, route_hint, result in zip(
            pending_positions,
            route_hints,
            attempt_results,
        ):
            document = (
                documents[
                    position
                ]
            )

            history = (
                document.setdefault(
                    "attempt_history",
                    [],
                )
            )

            for attempt in (
                result.get(
                    "attempts"
                )
                or []
            ):
                record = dict(
                    attempt
                )
                record[
                    "lane"
                ] = (
                    "CELLAR_RECOVERY"
                    if route_hint
                    == "CELLAR_ONLY"
                    else "ELI_WITH_CELLAR_FALLBACK"
                )
                history.append(
                    record
                )

            document[
                "result"
            ] = result
            document[
                "final_classification"
            ] = result.get(
                "classification"
            )
            document[
                "decision_code"
            ] = result.get(
                "decision_code"
            )
            document[
                "decision_reason"
            ] = result.get(
                "decision_reason"
            )
            document[
                "retryable"
            ] = bool(
                result.get(
                    "retryable",
                    False,
                )
            )

            if bool(
                result.get(
                    "success"
                )
            ):
                document[
                    "status"
                ] = "SUCCESS"
                document[
                    "retryable"
                ] = False

            elif bool(
                result.get(
                    "terminal"
                )
            ):
                classification = str(
                    result.get(
                        "classification"
                    )
                    or ""
                )

                if (
                    classification
                    not in _STAGE2_TERMINAL_CLASSIFICATIONS
                ):
                    raise RuntimeError(
                        "Unexpected terminal Stage-2 "
                        "classification: "
                        f"{classification!r}"
                    )

                document[
                    "status"
                ] = (
                    "TERMINAL_UNAVAILABLE"
                )
                document[
                    "retryable"
                ] = False

            elif (
                route_hint
                == "CELLAR_ONLY"
            ):
                if (
                    bool(
                        result.get(
                            "retryable",
                            True,
                        )
                    )
                    and int(
                        document.get(
                            "cellar_attempts",
                            0,
                        )
                    )
                    < cellar_max_attempts
                ):
                    document[
                        "status"
                    ] = (
                        "PENDING_CELLAR"
                    )
                else:
                    document[
                        "status"
                    ] = "FAILED"
                    document[
                        "retryable"
                    ] = False

            else:
                document[
                    "status"
                ] = "FAILED"

                if not bool(
                    result.get(
                        "retryable",
                        True,
                    )
                ):
                    document[
                        "retryable"
                    ] = False

        _persist_state(
            state
        )

        pending_positions = (
            _pending_positions()
        )

    final_results = (
        _final_results()
    )

    terminal_positions = [
        index
        for index, document
        in enumerate(
            documents
        )
        if document.get(
            "status"
        )
        == "TERMINAL_UNAVAILABLE"
    ]

    failed_positions = [
        index
        for index, document
        in enumerate(
            documents
        )
        if document.get(
            "status"
        )
        == "FAILED"
    ]

    _persist_state(
        state
    )

    audit_path = (
        _write_stage2_audit_workbook(
            state=state,
            scope=scope,
            output_path=Path(
                output_path
            ),
            scope_fingerprint=
                scope_fingerprint,
        )
    )

    print(
        "[eli_scraper] "
        "Audit Stage-2: "
        f"{audit_path}"
    )

    if terminal_positions:
        counts = {}

        for position in (
            terminal_positions
        ):
            classification = str(
                documents[
                    position
                ].get(
                    "final_classification"
                )
                or "UNKNOWN"
            )
            counts[
                classification
            ] = (
                counts.get(
                    classification,
                    0,
                )
                + 1
            )

        print(
            "[eli_scraper] "
            "Indisponibilités terminales exactes "
            "(sans retry/substitution): "
            f"{counts}"
        )

    if failed_positions:
        print(
            "[eli_scraper] "
            f"{len(failed_positions)} document(s) "
            "restent en échec technique après "
            "les budgets ELI/CELLAR."
        )

    if all(
        final_results
    ):
        try:
            state_path.unlink()
        except FileNotFoundError:
            pass

        try:
            state_dir.rmdir()
        except OSError:
            pass

    return final_results

def finalize_campaign(
    df_links: pd.DataFrame,
    limit: Optional[int] = None,
) -> bool:
    # Finalize the exact Stage-2 campaign only after successful pipeline
    # completion. Version 1 and P2-04S2 version 2 states are accepted.
    import hashlib as _hashlib
    import json as _json

    config.ensure_directories()

    output_path = (
        config.DATA_PATH
        / config.INPUTS_FOLDER
    )

    main = (
        df_links[
            [
                "Type",
                "Year",
                "Number",
            ]
        ]
        .drop_duplicates()
    )

    related = (
        _related_documents(
            df_links
        )
    )

    all_docs = (
        pd.concat(
            [
                main,
                related,
            ],
            ignore_index=True,
        )
        .dropna()
        .drop_duplicates()
    )

    if limit is not None:
        all_docs = (
            all_docs.iloc[
                :limit
            ].copy()
        )

    if len(
        all_docs
    ) == 0:
        return False

    scope = [
        {
            "type":
                str(
                    row["Type"]
                ),
            "year":
                int(
                    row["Year"]
                ),
            "number":
                int(
                    row["Number"]
                ),
        }
        for _, row
        in all_docs.iterrows()
    ]

    scope_bytes = (
        _json.dumps(
            scope,
            ensure_ascii=False,
            sort_keys=True,
            separators=(
                ",",
                ":",
            ),
        ).encode(
            "utf-8"
        )
    )

    scope_fingerprint = (
        _hashlib.sha256(
            scope_bytes
        ).hexdigest()
    )

    state_dir = (
        Path(output_path)
        / ".eli_stage2_resume"
    )
    state_path = (
        state_dir
        / (
            f"{scope_fingerprint}"
            ".json"
        )
    )

    if not state_path.is_file():
        return False

    try:
        state = _json.loads(
            state_path.read_text(
                encoding="utf-8",
            )
        )
    except (
        OSError,
        ValueError,
        TypeError,
    ) as exc:
        raise RuntimeError(
            "Stage-2 campaign state cannot "
            "be finalized because it is unreadable: "
            f"{state_path}"
        ) from exc

    if (
        state.get(
            "version"
        )
        not in {
            1,
            2,
        }
        or state.get(
            "scope_fingerprint"
        )
        != scope_fingerprint
        or state.get(
            "scope"
        )
        != scope
    ):
        raise RuntimeError(
            "Stage-2 campaign state cannot "
            "be finalized because it does not "
            "match the current acquisition scope: "
            f"{state_path}"
        )

    documents = (
        state.get(
            "documents"
        )
    )

    if (
        not isinstance(
            documents,
            list,
        )
        or len(
            documents
        )
        != len(
            scope
        )
    ):
        raise RuntimeError(
            "Stage-2 campaign state cannot "
            "be finalized because its document "
            "cardinality is invalid."
        )

    state_path.unlink()

    try:
        state_dir.rmdir()
    except OSError:
        pass

    print(
        "[eli_scraper] "
        "Campagne Stage 2 clôturée après "
        "succès de la pipeline: "
        f"{scope_fingerprint}"
    )

    return True
