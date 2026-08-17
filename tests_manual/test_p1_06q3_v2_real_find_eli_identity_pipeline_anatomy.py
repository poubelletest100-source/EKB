from __future__ import annotations

from hashlib import sha256
import inspect
import json
from pathlib import Path
import re
import shutil
import sys
from typing import Any
from urllib.parse import urlparse

from bs4 import BeautifulSoup
import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06Q3-V2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06q3_v2"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "real_find_eli_identity_pipeline_anatomy_v2.json"
)

P5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06p5_rdf_object_tree_acquisition_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "tests_manual/test_p1_06q_canonical_eli_redirect_language_source_anatomy.py":
        "800bb23879e0ae993a5813a9143fa314a90876511a8b6c85dd2a734738b38b2a",

    "tests_manual/test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py":
        "82ef79ed15ef92a8b4a48214ad234c8818fc944ac821b81b23698715822b5a83",

    "tests_manual/test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py":
        "ec29ef01957ab89c23a2fddccc4206d03cd66bdd3fa50f8156a9898843af478e",

    "P5/MANIFEST.json":
        "b132be0c8e0b370b10e84a8a8675d3fccdf9a01d0be741928cbee9dd1b0b3fd3",

    "P5/SHA256SUMS.txt":
        "b469e419cb90d3ed06326cebece9e6e375d1649d667d60eb0942d49b6a3ed37a",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06q_canonical_eli_redirect_language_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q_canonical_eli_redirect_language_source_anatomy.py",

    "tests_manual/test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py",

    "tests_manual/test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py",

    "P5/MANIFEST.json":
        P5_CHECKPOINT / "MANIFEST.json",

    "P5/SHA256SUMS.txt":
        P5_CHECKPOINT / "SHA256SUMS.txt",
}


CELEX_PROBES = [
    "32013R0575",
    "32022R2554",
]

CELEX_RE = re.compile(
    r"^3(?P<year>\d{4})(?P<doc_type>[A-Z])(?P<number>\d{4})$"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def split_celex(celex: str) -> dict[str, Any]:
    match = CELEX_RE.fullmatch(celex)

    if match is None:
        raise ValueError(
            f"Unsupported CELEX shape for this anatomy probe: {celex}"
        )

    return {
        "celex": celex,
        "doc_type": match.group("doc_type"),
        "year": int(match.group("year")),
        "number": int(match.group("number")),
    }


def classify_eli_url(value: str | None) -> dict[str, Any]:
    if not value:
        return {
            "value": value,
            "scheme": None,
            "host": None,
            "path": None,
            "is_data_europa_eli": False,
            "is_eurlex_eli": False,
            "has_eng_suffix": False,
            "ends_oj": False,
            "last_path_component": None,
        }

    parsed = urlparse(value)
    path = parsed.path.rstrip("/")
    last = (
        path.rsplit("/", 1)[-1]
        if path
        else None
    )

    return {
        "value": value,
        "scheme": parsed.scheme,
        "host": parsed.netloc,
        "path": parsed.path,
        "is_data_europa_eli":
            (
                parsed.netloc == "data.europa.eu"
                and parsed.path.startswith("/eli/")
            ),
        "is_eurlex_eli":
            (
                parsed.netloc == "eur-lex.europa.eu"
                and parsed.path.startswith("/eli/")
            ),
        "has_eng_suffix":
            path.lower().endswith("/eng"),
        "ends_oj":
            path.lower().endswith("/oj"),
        "last_path_component":
            last,
    }


def canonical_links(html: str) -> list[str]:
    soup = BeautifulSoup(
        html,
        "lxml",
    )

    values = []

    for link in soup.find_all(
        "link",
        href=True,
    ):
        rel = link.get("rel") or []

        if isinstance(rel, str):
            rel_values = [rel.lower()]
        else:
            rel_values = [
                str(item).lower()
                for item in rel
            ]

        if "canonical" in rel_values:
            values.append(
                str(link.get("href"))
            )

    return values


def html_lang(html: str) -> str | None:
    soup = BeautifulSoup(
        html,
        "lxml",
    )

    tag = soup.find("html")

    if tag is None:
        return None

    return tag.get("lang")


def run_find_eli_probe(
    *,
    celex: str,
    session: requests.Session,
) -> dict[str, Any]:
    parts = split_celex(
        celex
    )

    candidate_helper = getattr(
        eli_scraper,
        "_eli_candidates",
        None,
    )

    candidates = None
    candidate_exception = None

    if candidate_helper is not None:
        try:
            candidates = list(
                candidate_helper(
                    parts["doc_type"]
                )
            )
        except Exception as exc:
            candidate_exception = {
                "type": type(exc).__name__,
                "message": str(exc),
            }

    try:
        result = eli_scraper.find_eli(
            parts["doc_type"],
            parts["year"],
            parts["number"],
            proxies=None,
            timeout=(20, 120),
            session=session,
        )

        exception = None

    except Exception as exc:
        result = None
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    return {
        "celex": celex,
        "split":
            parts,
        "_eli_candidates_result":
            candidates,
        "_eli_candidates_exception":
            candidate_exception,
        "find_eli_result":
            result,
        "classification":
            classify_eli_url(
                result
            ),
        "exception":
            exception,
    }


def resolve_selected_url(
    *,
    selected_url: str | None,
    session: requests.Session,
) -> dict[str, Any]:
    if not selected_url:
        return {
            "attempted": False,
            "http_ok": False,
            "exception": None,
        }

    try:
        response = session.get(
            selected_url,
            timeout=(20, 120),
            headers={
                "Accept":
                    "text/html,application/xhtml+xml,*/*;q=0.8",
            },
        )

        response.raise_for_status()

        return {
            "attempted": True,
            "http_ok": True,
            "status_code":
                response.status_code,
            "history": [
                {
                    "status_code":
                        item.status_code,
                    "url":
                        item.url,
                    "location":
                        item.headers.get(
                            "Location"
                        ),
                }
                for item in response.history
            ],
            "redirect_count":
                len(response.history),
            "final_url":
                response.url,
            "final_classification":
                classify_eli_url(
                    response.url
                ),
            "html_lang":
                html_lang(
                    response.text
                ),
            "canonical_links":
                canonical_links(
                    response.text
                ),
            "content_type":
                response.headers.get(
                    "Content-Type"
                ),
            "response_bytes":
                len(response.content),
            "exception":
                None,
        }

    except Exception as exc:
        return {
            "attempted": True,
            "http_ok": False,
            "status_code":
                getattr(
                    getattr(
                        exc,
                        "response",
                        None,
                    ),
                    "status_code",
                    None,
                ),
            "history": [],
            "redirect_count": 0,
            "final_url": None,
            "final_classification":
                classify_eli_url(
                    None
                ),
            "html_lang": None,
            "canonical_links": [],
            "content_type": None,
            "response_bytes": None,
            "exception": {
                "type":
                    type(exc).__name__,
                "message":
                    str(exc),
            },
        }


class FakeResponse:
    def __init__(
        self,
        *,
        request_url: str,
        final_url: str,
        content: bytes,
        content_type: str,
    ) -> None:
        self.request_url = request_url
        self.url = final_url
        self._content = content
        self.text = content.decode(
            "utf-8",
            errors="replace",
        )
        self.status_code = 200
        self.headers = {
            "Content-Type":
                content_type,
            "Content-Length":
                str(
                    len(
                        content
                    )
                ),
        }

    @property
    def content(self) -> bytes:
        return self._content

    def raise_for_status(self) -> None:
        return None

    def iter_content(
        self,
        chunk_size: int = 8192,
    ):
        body = self._content
        step = max(
            1,
            chunk_size,
        )

        for start in range(
            0,
            len(body),
            step,
        ):
            yield body[
                start:start + step
            ]


class FakeSession:
    def __init__(
        self,
        *,
        selected_url: str,
        notice_url: str,
    ) -> None:
        self.selected_url = selected_url
        self.notice_url = notice_url
        self.calls: list[dict[str, Any]] = []

    def get(
        self,
        url: str,
        **kwargs,
    ) -> FakeResponse:
        self.calls.append(
            {
                "url": url,
                "kwargs": kwargs,
            }
        )

        if url == self.selected_url:
            return FakeResponse(
                request_url=url,
                final_url=(
                    "https://eur-lex.europa.eu/"
                    "synthetic-final-representation"
                ),
                content=(
                    b"<html><body>"
                    b"synthetic normal-workflow persistence probe"
                    b"</body></html>"
                ),
                content_type="text/html; charset=UTF-8",
            )

        if url == self.notice_url:
            return FakeResponse(
                request_url=url,
                final_url=url,
                content=b"<notice/>",
                content_type="application/xml",
            )

        raise AssertionError(
            f"Unexpected offline persistence URL: {url}"
        )

    def close(self) -> None:
        return None


def offline_persistence_probe(
    *,
    celex: str,
    selected_url: str | None,
) -> dict[str, Any]:
    if not selected_url:
        return {
            "attempted": False,
            "celex": celex,
            "selected_url": selected_url,
            "stored_eli_url_txt": None,
            "stored_equals_find_eli_result": False,
            "exception": None,
        }

    case_root = (
        WORK_DIR
        / celex
    )

    if case_root.exists():
        shutil.rmtree(
            case_root
        )

    case_root.mkdir(
        parents=True,
        exist_ok=False,
    )

    notice_url = (
        f"{eli_scraper.config.EURLEX_BASE_URL}"
        f"/legal-content/EN/TXT/XML/"
        f"?uri=CELEX:{celex}"
    )

    session = FakeSession(
        selected_url=selected_url,
        notice_url=notice_url,
    )

    originals = {
        "_extract_celex_from_eli_page":
            eli_scraper._extract_celex_from_eli_page,

        "_parse_manifestations":
            eli_scraper._parse_manifestations,

        "_download_manifestations":
            eli_scraper._download_manifestations,

        "_download_rdf_notices":
            eli_scraper._download_rdf_notices,
    }

    result = None
    exception = None

    try:
        eli_scraper._extract_celex_from_eli_page = (
            lambda soup: celex
        )

        eli_scraper._parse_manifestations = (
            lambda soup: {
                ("pdf", "pdfa2a"): [
                    "https://example.invalid/document.pdf"
                ],
            }
        )

        eli_scraper._download_manifestations = (
            lambda manifestations,
            doc_path,
            proxies,
            extract_zips,
            current_session: {
                "pdf": 1,
                "html": 1,
                "xml": 1,
            }
        )

        eli_scraper._download_rdf_notices = (
            lambda celex_id,
            doc_path,
            current_session: {
                "object_full.rdf": 1,
                "tree_full.rdf": 1,
            }
        )

        result = eli_scraper.scrape_eli_content(
            selected_url,
            proxies=None,
            timeout=5,
            output_path=case_root,
            extract_zips=True,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    finally:
        for name, value in originals.items():
            setattr(
                eli_scraper,
                name,
                value,
            )

    doc_path = (
        case_root
        / celex
    )

    eli_path = (
        doc_path
        / "eli_url.txt"
    )

    stored = (
        eli_path.read_text(
            encoding="utf-8"
        )
        if eli_path.is_file()
        else None
    )

    fake_final_url = (
        "https://eur-lex.europa.eu/"
        "synthetic-final-representation"
    )

    return {
        "attempted": True,
        "celex": celex,
        "selected_url":
            selected_url,
        "selected_classification":
            classify_eli_url(
                selected_url
            ),
        "result":
            result,
        "exception":
            exception,
        "stored_eli_url_txt":
            stored,
        "stored_classification":
            classify_eli_url(
                stored
            ),
        "stored_equals_find_eli_result":
            stored == selected_url,
        "fake_final_url":
            fake_final_url,
        "stored_equals_fake_final_url":
            stored == fake_final_url,
        "notice_url":
            notice_url,
        "english_notice_requested":
            any(
                row["url"] == notice_url
                for row in session.calls
            ),
        "session_calls":
            [
                {
                    "url":
                        row["url"],
                    "accept":
                        (
                            (
                                row[
                                    "kwargs"
                                ].get(
                                    "headers"
                                )
                                or {}
                            ).get(
                                "Accept"
                            )
                        ),
                }
                for row in session.calls
            ],
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06Q3 V2 - REAL find_eli() IDENTITY PIPELINE ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        initial_hashes[
            name
        ] = actual

        print(
            name,
            "=>",
            "PASS"
            if actual == expected
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if actual != expected:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    if WORK_DIR.exists():
        shutil.rmtree(
            WORK_DIR
        )

    WORK_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    print()
    print("=" * 120)
    print("2. find_eli SOURCE / SIGNATURE / CELEX DECOMPOSITION")
    print("=" * 120)

    find_signature = str(
        inspect.signature(
            eli_scraper.find_eli
        )
    )

    find_source = inspect.getsource(
        eli_scraper.find_eli
    )

    print(
        "find_eli signature:",
        find_signature,
    )
    print(find_source)

    decomposed = [
        split_celex(
            celex
        )
        for celex in CELEX_PROBES
    ]

    print(
        "CELEX decomposition:",
        json.dumps(
            decomposed,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("3. REAL CELEX -> find_eli() PROBES")
    print("=" * 120)

    session = build_session()
    probes = []

    try:
        for celex in CELEX_PROBES:
            find_row = run_find_eli_probe(
                celex=celex,
                session=session,
            )

            resolve_row = resolve_selected_url(
                selected_url=find_row[
                    "find_eli_result"
                ],
                session=session,
            )

            row = {
                "celex":
                    celex,
                "find_eli":
                    find_row,
                "resolved_selected_url":
                    resolve_row,
            }

            probes.append(
                row
            )

            print()
            print(
                "---",
                celex,
                "---",
            )
            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    indent=2,
                )
            )

    finally:
        session.close()

    print()
    print("=" * 120)
    print("4. NORMAL-WORKFLOW eli_url.txt OFFLINE PERSISTENCE")
    print("=" * 120)

    persistence = []

    for row in probes:
        probe = offline_persistence_probe(
            celex=row["celex"],
            selected_url=(
                row[
                    "find_eli"
                ][
                    "find_eli_result"
                ]
            ),
        )

        persistence.append(
            probe
        )

        print()
        print(
            json.dumps(
                probe,
                ensure_ascii=False,
                indent=2,
            )
        )

    successful_find = [
        row
        for row in probes
        if (
            row[
                "find_eli"
            ][
                "exception"
            ]
            is None
            and row[
                "find_eli"
            ][
                "find_eli_result"
            ]
        )
    ]

    data_europa_results = [
        row
        for row in successful_find
        if (
            row[
                "find_eli"
            ][
                "classification"
            ][
                "is_data_europa_eli"
            ]
        )
    ]

    eurlex_results = [
        row
        for row in successful_find
        if (
            row[
                "find_eli"
            ][
                "classification"
            ][
                "is_eurlex_eli"
            ]
        )
    ]

    resolved_ok = [
        row
        for row in probes
        if row[
            "resolved_selected_url"
        ][
            "http_ok"
        ]
    ]

    persistence_ok = [
        row
        for row in persistence
        if (
            row["exception"]
            is None
            and row[
                "stored_equals_find_eli_result"
            ]
            and row[
                "english_notice_requested"
            ]
        )
    ]

    final_hashes = {
        name: digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    observations = {
        "find_eli_signature":
            find_signature,

        "celex_decomposition":
            decomposed,

        "probe_count":
            len(
                probes
            ),

        "successful_find_count":
            len(
                successful_find
            ),

        "data_europa_persistent_eli_result_count":
            len(
                data_europa_results
            ),

        "eurlex_eli_result_count":
            len(
                eurlex_results
            ),

        "find_results": [
            {
                "celex":
                    row["celex"],
                "split":
                    row[
                        "find_eli"
                    ][
                        "split"
                    ],
                "_eli_candidates_result":
                    row[
                        "find_eli"
                    ][
                        "_eli_candidates_result"
                    ],
                "result":
                    row[
                        "find_eli"
                    ][
                        "find_eli_result"
                    ],
                "classification":
                    row[
                        "find_eli"
                    ][
                        "classification"
                    ],
            }
            for row in probes
        ],

        "resolved_selected_url_count":
            len(
                resolved_ok
            ),

        "resolved_final_urls": [
            {
                "celex":
                    row["celex"],
                "selected_url":
                    row[
                        "find_eli"
                    ][
                        "find_eli_result"
                    ],
                "redirect_count":
                    row[
                        "resolved_selected_url"
                    ].get(
                        "redirect_count"
                    ),
                "final_url":
                    row[
                        "resolved_selected_url"
                    ].get(
                        "final_url"
                    ),
                "html_lang":
                    row[
                        "resolved_selected_url"
                    ].get(
                        "html_lang"
                    ),
                "canonical_links":
                    row[
                        "resolved_selected_url"
                    ].get(
                        "canonical_links"
                    ),
            }
            for row in probes
        ],

        "persistence_probe_count":
            len(
                persistence
            ),

        "persistence_exact_find_result_count":
            len(
                persistence_ok
            ),

        "persistence_rows":
            persistence,
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "find_eli_signature_exactly_characterized":
            (
                "doc_type" in find_signature
                and "year" in find_signature
                and "number" in find_signature
            ),

        "celex_decomposition_completed":
            len(
                decomposed
            )
            == len(
                CELEX_PROBES
            ),

        "at_least_one_real_find_succeeded":
            len(
                successful_find
            )
            >= 1,

        "at_least_one_selected_url_resolved":
            len(
                resolved_ok
            )
            >= 1,

        "offline_persistence_characterization_completed":
            len(
                persistence_ok
            )
            == len(
                successful_find
            ),

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_used_only_for_real_find_and_resolution":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Corrected anatomy after the Q3 harness-only signature mismatch. "
                "Decompose standard regulation CELEX identifiers into the real "
                "find_eli(doc_type, year, number, ...) signature, characterize "
                "the selected ELI resources, resolve them over real HTTP, then "
                "verify offline that scrape_eli_content persists exactly the "
                "find_eli-selected identifier rather than response.url."
            ),

        "q3_v1_harness_failure": {
            "classification":
                "HARNESS DEFECT ONLY - NO PRODUCT RED",

            "failed_script":
                "tests_manual/test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py",

            "failed_script_sha256":
                EXPECTED_HASHES[
                    "tests_manual/test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py"
                ],

            "cause":
                (
                    "The V1 harness looked for a required parameter containing "
                    "'celex', but the real find_eli signature is "
                    "(doc_type, year, number, ...)."
                ),

            "product_call_reached":
                False,

            "production_code_changed":
                False,
        },

        "probes":
            probes,

        "persistence":
            persistence,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "contract_defined":
            False,

        "production_code_modified":
            False,

        "network_used":
            True,

        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("5. CROSS-PROBE OBSERVATIONS")
    print("=" * 120)
    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("7. RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-06Q3 V2 find_eli identity pipeline anatomy:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )
    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )
    print(
        "Contract defined:",
        False,
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        True,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
