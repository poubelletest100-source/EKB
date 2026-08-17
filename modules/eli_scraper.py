"""Étape 2 : résolution ELI et téléchargement des manifestations EUR-Lex."""
from __future__ import annotations

from enum import Enum
import re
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


def _validate_downloaded_content(
    path: Path,
    manifest_type: str,
    response: requests.Response,
) -> None:
    # Valide le contenu reçu avant de publier le fichier téléchargé.
    size = path.stat().st_size
    if size == 0:
        raise ValueError(f"Réponse vide : {response.url}")

    content_type = str(
        response.headers.get("Content-Type", "") or ""
    ).split(";", 1)[0].strip().lower()

    with path.open("rb") as fh:
        prefix = fh.read(4096)

    stripped = prefix.lstrip()
    lowered = stripped.lower()

    html_like = (
        lowered.startswith(b"<!doctype html")
        or lowered.startswith(b"<html")
        or b"<html" in lowered[:1024]
    )

    suffixes = {
        suffix.lower()
        for suffix in path.suffixes
    }
    manifest_key = str(manifest_type).strip().lower()

    if ".zip" in suffixes:
        if not stripped.startswith(b"PK"):
            raise ValueError(
                f"Contenu ZIP invalide pour {manifest_type} : {response.url}"
            )
        return

    if manifest_key in {"pdfa1a", "pdfa2a"}:
        if (
            content_type in {"text/html", "application/xhtml+xml"}
            or html_like
        ):
            raise ValueError(
                f"Contenu HTML reçu à la place d'un PDF : {response.url}"
            )

        if not stripped.startswith(b"%PDF-"):
            raise ValueError(
                f"Signature PDF invalide : {response.url}"
            )

        return

    if manifest_key == "fmx4":
        if (
            content_type in {"text/html", "application/xhtml+xml"}
            or html_like
        ):
            raise ValueError(
                f"Contenu HTML reçu à la place du FORMEX/XML : {response.url}"
            )

        if not stripped.startswith((b"<?xml", b"<")):
            raise ValueError(
                f"Contenu FORMEX/XML invalide : {response.url}"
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
    'Fallback direct EUR-Lex pour tous les formats, ou seulement ceux demandés.'
    targets = {
        "pdf": build_eurlex_pdf_url(celex_id),
        "html": (
            f"{config.EURLEX_BASE_URL}/legal-content/EN/TXT/HTML/"
            f"?uri=CELEX:{celex_id}"
        ),
        "xml": (
            f"{config.EURLEX_BASE_URL}/legal-content/EN/TXT/XML/"
            f"?uri=CELEX:{celex_id}"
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

    for folder, url in targets.items():
        if folder not in requested_formats:
            continue

        target_dir = doc_path / folder
        target_dir.mkdir(parents=True, exist_ok=True)

        suffix = {
            "pdf": ".pdf",
            "html": ".html",
            "xml": ".xml",
        }[folder]

        path = target_dir / f"{celex_id}{suffix}"

        try:
            response = session.get(
                url,
                timeout=config.DOWNLOAD_TIMEOUT,
            )
            response.raise_for_status()

            content = response.content
            if not content:
                continue

            if (
                folder == "pdf"
                and not content.startswith(b"%PDF-")
            ):
                continue

            path.write_bytes(content)
            stats[folder] = 1

        except requests.RequestException as exc:
            print(
                f"[eli_scraper] Fallback {folder} échoué "
                f"pour {celex_id}: {exc}"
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
    source_url = (
        "https://publications.europa.eu/resource/celex/"
        f"{celex_id}"
    )

    variants = {
        "object_full.rdf": "application/rdf+xml",
        "tree_full.rdf": "application/rdf+xml;notice=tree",
    }

    rdf_dir = doc_path / "rdf"
    rdf_dir.mkdir(parents=True, exist_ok=True)

    stats = {
        "object_full.rdf": 0,
        "tree_full.rdf": 0,
    }

    for filename, accept in variants.items():
        path = rdf_dir / filename
        tmp_path = path.with_suffix(
            path.suffix + ".part"
        )

        if path.is_file():
            try:
                _validate_rdf_notice_file(
                    path,
                    source_url,
                )
            except (OSError, ValueError):
                pass
            else:
                stats[filename] = 1
                continue

        try:
            response = session.get(
                source_url,
                timeout=config.DOWNLOAD_TIMEOUT,
                headers={"Accept": accept},
                stream=True,
            )
            response.raise_for_status()

            with tmp_path.open("wb") as handle:
                for chunk in response.iter_content(
                    chunk_size=64 * 1024
                ):
                    if chunk:
                        handle.write(chunk)

            _validate_rdf_notice_file(
                tmp_path,
                response.url or source_url,
            )

            tmp_path.replace(path)
            stats[filename] = 1

        except requests.RequestException:
            if tmp_path.exists():
                tmp_path.unlink()
            raise

        except (OSError, ValueError) as exc:
            if tmp_path.exists():
                tmp_path.unlink()
            raise ValueError(
                f"Échec RDF {filename} pour {celex_id}: {exc}"
            ) from exc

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
    session = session or build_session(proxies)

    try:
        response = session.get(
            eli_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "lxml")

        celex_id = _extract_celex_from_eli_page(soup)
        if not celex_id:
            raise ValueError(f"Impossible d'identifier le CELEX depuis {eli_url}")

        doc_path = Path(output_path) / celex_id
        doc_path.mkdir(parents=True, exist_ok=True)

        notice_url = (
            f"{config.EURLEX_BASE_URL}/legal-content/EN/TXT/XML/"
            f"?uri=CELEX:{celex_id}"
        )
        notice_response = session.get(
            notice_url,
            timeout=config.REQUEST_TIMEOUT,
            headers={"Accept": "application/xml,text/xml,*/*;q=0.8"},
        )
        notice_response.raise_for_status()

        notice_soup = BeautifulSoup(notice_response.content, "lxml")
        manifestations = _parse_manifestations(notice_soup)

        if manifestations:
            stats = _download_manifestations(
                manifestations,
                doc_path,
                proxies,
                extract_zips,
                session,
            )

            missing_formats = {
                folder
                for folder in (
                    "pdf",
                    "html",
                    "xml",
                )
                if stats.get(folder, 0) == 0
            }

            if missing_formats:
                fallback_stats = _fallback_direct_formats(
                    celex_id,
                    doc_path,
                    session,
                    formats=missing_formats,
                )

                for folder, count in fallback_stats.items():
                    stats[folder] = (
                        stats.get(folder, 0)
                        + count
                    )

            if sum(stats.values()) == 0:
                raise ValueError(
                    f"Aucune manifestation valide téléchargée pour {celex_id}"
                )
        else:
            _fallback_direct_formats(
                celex_id,
                doc_path,
                session,
            )

        _download_rdf_notices(
            celex_id,
            doc_path,
            session,
        )

        (doc_path / "eli_url.txt").write_text(eli_url, encoding="utf-8")
        print(f"[eli_scraper] Contenu enregistré dans : {doc_path}")
        return str(doc_path)

    except (requests.RequestException, ValueError) as exc:
        print(f"[eli_scraper] Échec pour {eli_url} : {exc}")
        return None
    finally:
        if own_session:
            session.close()


def scrape_from_tuple(
    doc_tuple: tuple[str, int, int],
    proxies: Optional[dict] = None,
    output_path: str | Path = ".",
) -> bool:
    doc_type, year, number = doc_tuple

    session = build_session(proxies)
    try:
        eli_url = find_eli(
            doc_type,
            int(year),
            int(number),
            proxies=proxies,
            session=session,
        )
        if not eli_url:
            print(f"[eli_scraper] ELI introuvable : {doc_type}/{year}/{number}")
            return False

        if not _eli_resource_matches_request(
            eli_url,
            doc_type,
            year,
            number,
        ):
            print(
                "[eli_scraper] ELI identity mismatch: "
                f"requested={doc_type}/{year}/{number} "
                f"selected={eli_url}"
            )
            return False

        return (
            scrape_eli_content(
                eli_url,
                proxies=proxies,
                output_path=output_path,
                session=session,
            )
            is not None
        )
    finally:
        session.close()


def scrape_documents_parallel(
    df: pd.DataFrame,
    proxies: Optional[dict] = None,
    output_path: str | Path = ".",
    n_jobs: int = config.N_JOBS,
    verbose: int = config.JOBLIB_VERBOSE,
    limit: Optional[int] = None,
) -> List[bool]:
    doc_tuples = [
        (str(row["Type"]), int(row["Year"]), int(row["Number"]))
        for _, row in df.iterrows()
    ]

    if limit is not None:
        doc_tuples = doc_tuples[:limit]

    if not doc_tuples:
        return []

    return Parallel(n_jobs=n_jobs, verbose=verbose)(
        delayed(scrape_from_tuple)(
            doc_tuple,
            proxies,
            output_path,
        )
        for doc_tuple in doc_tuples
    )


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
    # Bounded automatic Stage-2 recovery with persistent cross-process state.
    import hashlib as _hashlib
    import json as _json

    config.ensure_directories()
    output_path = config.DATA_PATH / config.INPUTS_FOLDER

    main = df_links[["Type", "Year", "Number"]].drop_duplicates()
    related = _related_documents(df_links)

    all_docs = (
        pd.concat([main, related], ignore_index=True)
        .dropna()
        .drop_duplicates()
    )

    if limit is not None:
        all_docs = all_docs.iloc[:limit].copy()

    total = len(all_docs)
    print(f"[eli_scraper] {total} document(s) unique(s) à traiter.")

    if total == 0:
        return []

    configured_attempts = getattr(
        config,
        "ELI_AUTO_RETRY_MAX_ATTEMPTS",
        3,
    )
    try:
        max_attempts = int(configured_attempts)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "ELI_AUTO_RETRY_MAX_ATTEMPTS must be a positive integer, "
            f"got {configured_attempts!r}"
        ) from exc

    if max_attempts < 1:
        raise ValueError(
            "ELI_AUTO_RETRY_MAX_ATTEMPTS must be >= 1, "
            f"got {max_attempts}"
        )

    scope = [
        {
            "type": str(row["Type"]),
            "year": int(row["Year"]),
            "number": int(row["Number"]),
        }
        for _, row in all_docs.iterrows()
    ]

    scope_bytes = _json.dumps(
        scope,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    scope_fingerprint = _hashlib.sha256(
        scope_bytes
    ).hexdigest()

    state_dir = Path(output_path) / ".eli_stage2_resume"
    state_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    state_path = state_dir / f"{scope_fingerprint}.json"

    def _persist_state(payload) -> None:
        tmp_path = state_path.with_suffix(
            state_path.suffix + ".tmp"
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
        tmp_path.replace(state_path)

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
                "Stage-2 persistent resume state is unreadable: "
                f"{state_path}"
            ) from exc

        if (
            state.get("version") != 1
            or state.get("scope_fingerprint") != scope_fingerprint
            or state.get("scope") != scope
        ):
            raise RuntimeError(
                "Stage-2 persistent resume state does not match "
                "the current acquisition scope: "
                f"{state_path}"
            )

        documents = state.get("documents")

        if (
            not isinstance(documents, list)
            or len(documents) != total
        ):
            raise RuntimeError(
                "Stage-2 persistent resume state has an invalid "
                "document cardinality."
            )

        print(
            "[eli_scraper] "
            "État de reprise persistant détecté: "
            f"{state_path}"
        )
    else:
        state = {
            "version": 1,
            "scope_fingerprint": scope_fingerprint,
            "scope": scope,
            "documents": [
                {
                    "attempts": 0,
                    "status": "PENDING",
                }
                for _ in scope
            ],
        }
        _persist_state(state)

    documents = state["documents"]

    for index, document in enumerate(documents):
        attempts = document.get("attempts")
        status = document.get("status")

        if (
            not isinstance(attempts, int)
            or attempts < 0
        ):
            raise RuntimeError(
                "Stage-2 persistent resume state has an invalid "
                f"attempt counter at position {index}: {attempts!r}"
            )

        if status not in {
            "PENDING",
            "IN_PROGRESS",
            "FAILED",
            "SUCCESS",
        }:
            raise RuntimeError(
                "Stage-2 persistent resume state has an invalid "
                f"status at position {index}: {status!r}"
            )

    def _final_results() -> List[bool]:
        return [
            document.get("status") == "SUCCESS"
            for document in documents
        ]

    def _pending_positions() -> list[int]:
        return [
            index
            for index, document in enumerate(documents)
            if (
                document.get("status") != "SUCCESS"
                and int(document.get("attempts", 0)) < max_attempts
            )
        ]

    pending_positions = _pending_positions()

    while pending_positions:
        pending_docs = all_docs.iloc[
            pending_positions
        ].copy()

        attempt_numbers = [
            int(documents[position]["attempts"]) + 1
            for position in pending_positions
        ]

        if any(
            attempt_number > 1
            for attempt_number in attempt_numbers
        ):
            print(
                "[eli_scraper] "
                "Reprise automatique persistante: "
                f"{len(pending_positions)} document(s) à retenter; "
                f"tentative(s) {min(attempt_numbers)}"
                f"..{max(attempt_numbers)}/{max_attempts}."
            )

        # Persist consumption BEFORE the call: a hard crash cannot reset it.
        for position in pending_positions:
            document = documents[position]
            document["attempts"] = int(
                document["attempts"]
            ) + 1
            document["status"] = "IN_PROGRESS"

        _persist_state(state)

        attempt_results = scrape_documents_parallel(
            pending_docs,
            proxies=proxies,
            output_path=output_path,
            limit=None,
        )

        if len(attempt_results) != len(pending_positions):
            raise RuntimeError(
                "Stage-2 acquisition returned an unexpected result count: "
                f"expected {len(pending_positions)}, "
                f"got {len(attempt_results)}"
            )

        for position, result in zip(
            pending_positions,
            attempt_results,
        ):
            documents[position]["status"] = (
                "SUCCESS"
                if bool(result)
                else "FAILED"
            )

        _persist_state(state)
        pending_positions = _pending_positions()

    final_results = _final_results()

    if all(final_results):
        try:
            state_path.unlink()
        except FileNotFoundError:
            pass

        try:
            state_dir.rmdir()
        except OSError:
            pass

        return final_results

    exhausted_positions = [
        index
        for index, document in enumerate(documents)
        if (
            document.get("status") != "SUCCESS"
            and int(document.get("attempts", 0)) >= max_attempts
        )
    ]

    if exhausted_positions:
        print(
            "[eli_scraper] "
            f"Budget de reprise persistant épuisé après "
            f"{max_attempts} tentative(s): "
            f"{len(exhausted_positions)} document(s) restent en échec. "
            "La pipeline continue avec les acquisitions disponibles."
        )

    # Keep terminal failure state on disk. X13C will define the explicit
    # pipeline-finalization/reset boundary for a later NEW campaign.
    _persist_state(state)

    return final_results

def finalize_campaign(
    df_links: pd.DataFrame,
    limit: Optional[int] = None,
) -> bool:
    # Finalize the exact Stage-2 campaign only after successful pipeline
    # completion. X13B state is deliberately retained on failure/restart.
    import hashlib as _hashlib
    import json as _json

    config.ensure_directories()
    output_path = config.DATA_PATH / config.INPUTS_FOLDER

    main = df_links[["Type", "Year", "Number"]].drop_duplicates()
    related = _related_documents(df_links)

    all_docs = (
        pd.concat([main, related], ignore_index=True)
        .dropna()
        .drop_duplicates()
    )

    if limit is not None:
        all_docs = all_docs.iloc[:limit].copy()

    if len(all_docs) == 0:
        return False

    scope = [
        {
            "type": str(row["Type"]),
            "year": int(row["Year"]),
            "number": int(row["Number"]),
        }
        for _, row in all_docs.iterrows()
    ]

    scope_bytes = _json.dumps(
        scope,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    scope_fingerprint = _hashlib.sha256(
        scope_bytes
    ).hexdigest()

    state_dir = Path(output_path) / ".eli_stage2_resume"
    state_path = state_dir / f"{scope_fingerprint}.json"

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
            "Stage-2 campaign state cannot be finalized because "
            f"it is unreadable: {state_path}"
        ) from exc

    if (
        state.get("version") != 1
        or state.get("scope_fingerprint") != scope_fingerprint
        or state.get("scope") != scope
    ):
        raise RuntimeError(
            "Stage-2 campaign state cannot be finalized because "
            "it does not match the current acquisition scope: "
            f"{state_path}"
        )

    documents = state.get("documents")

    if (
        not isinstance(documents, list)
        or len(documents) != len(scope)
    ):
        raise RuntimeError(
            "Stage-2 campaign state cannot be finalized because "
            "its document cardinality is invalid."
        )

    state_path.unlink()

    try:
        state_dir.rmdir()
    except OSError:
        pass

    print(
        "[eli_scraper] "
        "Campagne Stage 2 clôturée après succès de la pipeline: "
        f"{scope_fingerprint}"
    )

    return True
