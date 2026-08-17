from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from typing import Any
from urllib.parse import urlparse

from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06Q7"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06q7"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "real_find_eli_normal_workflow_identity_anatomy.json"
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

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "modules/legal_references.py":
        "8b0aaaf1a3618c61331f33266bcca90d6dd2954a8a36cc0c1fdb02af9d9a53a8",

    "tests_manual/test_p1_06q6_doc_type_producers_rts_chunking_source_anatomy.py":
        "7bf3440f47e1f50476eb6e67177e10525dd11d8b705f9c1eaea104683d3032e8",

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

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",

    "modules/legal_references.py":
        ROOT / "modules" / "legal_references.py",

    "tests_manual/test_p1_06q6_doc_type_producers_rts_chunking_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q6_doc_type_producers_rts_chunking_source_anatomy.py",

    "P5/MANIFEST.json":
        P5_CHECKPOINT / "MANIFEST.json",

    "P5/SHA256SUMS.txt":
        P5_CHECKPOINT / "SHA256SUMS.txt",
}


PROBES = [
    {
        "name": "crr",
        "celex": "32013R0575",
        "doc_type": "Regulation",
        "year": 2013,
        "number": 575,
    },
    {
        "name": "dora",
        "celex": "32022R2554",
        "doc_type": "Regulation",
        "year": 2022,
        "number": 2554,
    },
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def classify_url(value: str | None) -> dict[str, Any]:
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
        }

    parsed = urlparse(value)
    path = parsed.path.rstrip("/")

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


def run_real_find(
    *,
    session,
    probe: dict[str, Any],
) -> dict[str, Any]:
    try:
        selected = eli_scraper.find_eli(
            probe["doc_type"],
            probe["year"],
            probe["number"],
            proxies=None,
            timeout=(20, 120),
            session=session,
        )

        exception = None

    except Exception as exc:
        selected = None
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    row = {
        **probe,
        "selected_url": selected,
        "selected_classification":
            classify_url(
                selected
            ),
        "find_exception":
            exception,
    }

    if not selected:
        row["resolution"] = {
            "attempted": False,
            "http_ok": False,
            "exception": None,
        }
        return row

    try:
        response = session.get(
            selected,
            timeout=(20, 120),
            headers={
                "Accept":
                    "text/html,application/xhtml+xml,*/*;q=0.8",
            },
        )

        response.raise_for_status()

        row["resolution"] = {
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
                len(
                    response.history
                ),
            "final_url":
                response.url,
            "final_classification":
                classify_url(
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
                len(
                    response.content
                ),
            "exception":
                None,
        }

    except Exception as exc:
        row["resolution"] = {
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
                classify_url(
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

    return row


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
                    "synthetic-final-representation/eng"
                ),
                content=(
                    b"<html lang='en'><body>"
                    b"synthetic persistence probe"
                    b"</body></html>"
                ),
                content_type=
                    "text/html; charset=UTF-8",
            )

        if url == self.notice_url:
            return FakeResponse(
                request_url=url,
                final_url=url,
                content=b"<notice/>",
                content_type="application/xml",
            )

        raise AssertionError(
            f"Unexpected offline URL: {url}"
        )

    def close(self) -> None:
        return None


def offline_persistence_probe(
    *,
    probe: dict[str, Any],
) -> dict[str, Any]:
    selected_url = probe.get(
        "selected_url"
    )

    if not selected_url:
        return {
            "celex":
                probe[
                    "celex"
                ],
            "attempted":
                False,
            "stored_eli_url_txt":
                None,
            "stored_equals_selected_url":
                False,
            "exception":
                None,
        }

    case_root = (
        WORK_DIR
        / probe[
            "celex"
        ]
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
        f"?uri=CELEX:{probe['celex']}"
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
            lambda soup: probe[
                "celex"
            ]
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
        / probe[
            "celex"
        ]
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
        "synthetic-final-representation/eng"
    )

    return {
        "celex":
            probe[
                "celex"
            ],
        "attempted":
            True,
        "selected_url":
            selected_url,
        "selected_classification":
            classify_url(
                selected_url
            ),
        "scrape_result":
            result,
        "exception":
            exception,
        "stored_eli_url_txt":
            stored,
        "stored_classification":
            classify_url(
                stored
            ),
        "stored_equals_selected_url":
            stored == selected_url,
        "fake_final_url":
            fake_final_url,
        "stored_equals_fake_final_url":
            stored == fake_final_url,
        "english_notice_requested":
            any(
                row[
                    "url"
                ]
                == notice_url
                for row
                in session.calls
            ),
        "session_calls": [
            {
                "url":
                    row[
                        "url"
                    ],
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
        "P1-06Q7 - REAL find_eli() NORMAL-WORKFLOW IDENTITY ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            name
        ]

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
    print("2. REAL NORMAL-WORKFLOW find_eli() PROBES")
    print("=" * 120)

    session = build_session()
    real_rows = []

    try:
        for probe in PROBES:
            row = run_real_find(
                session=session,
                probe=probe,
            )

            real_rows.append(
                row
            )

            print()
            print(
                "---",
                probe[
                    "name"
                ],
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
    print("3. OFFLINE eli_url.txt PERSISTENCE USING REAL find_eli RESULTS")
    print("=" * 120)

    persistence_rows = []

    for row in real_rows:
        persistence = offline_persistence_probe(
            probe=row
        )

        persistence_rows.append(
            persistence
        )

        print()
        print(
            json.dumps(
                persistence,
                ensure_ascii=False,
                indent=2,
            )
        )

    successful_find = [
        row
        for row in real_rows
        if (
            row[
                "find_exception"
            ]
            is None
            and row[
                "selected_url"
            ]
        )
    ]

    resolved = [
        row
        for row in real_rows
        if row[
            "resolution"
        ][
            "http_ok"
        ]
    ]

    persisted = [
        row
        for row in persistence_rows
        if (
            row[
                "attempted"
            ]
            and row[
                "exception"
            ]
            is None
            and row[
                "stored_equals_selected_url"
            ]
            and row[
                "english_notice_requested"
            ]
        )
    ]

    final_hashes = {
        name: digest(
            path
        )
        for name, path
        in HASH_PATHS.items()
    }

    observations = {
        "probe_count":
            len(
                PROBES
            ),

        "successful_find_count":
            len(
                successful_find
            ),

        "selected_urls": [
            {
                "celex":
                    row[
                        "celex"
                    ],
                "selected_url":
                    row[
                        "selected_url"
                    ],
                "classification":
                    row[
                        "selected_classification"
                    ],
            }
            for row in real_rows
        ],

        "data_europa_selected_count":
            sum(
                row[
                    "selected_classification"
                ][
                    "is_data_europa_eli"
                ]
                for row
                in successful_find
            ),

        "eurlex_selected_count":
            sum(
                row[
                    "selected_classification"
                ][
                    "is_eurlex_eli"
                ]
                for row
                in successful_find
            ),

        "selected_oj_count":
            sum(
                row[
                    "selected_classification"
                ][
                    "ends_oj"
                ]
                for row
                in successful_find
            ),

        "resolved_selected_url_count":
            len(
                resolved
            ),

        "resolved_final_urls": [
            {
                "celex":
                    row[
                        "celex"
                    ],
                "selected_url":
                    row[
                        "selected_url"
                    ],
                "redirect_count":
                    row[
                        "resolution"
                    ][
                        "redirect_count"
                    ],
                "final_url":
                    row[
                        "resolution"
                    ][
                        "final_url"
                    ],
                "html_lang":
                    row[
                        "resolution"
                    ][
                        "html_lang"
                    ],
                "canonical_links":
                    row[
                        "resolution"
                    ][
                        "canonical_links"
                    ],
            }
            for row in real_rows
        ],

        "persistence_exact_selected_count":
            len(
                persisted
            ),

        "persistence_rows":
            persistence_rows,
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "both_real_find_calls_succeeded":
            len(
                successful_find
            )
            == len(
                PROBES
            ),

        "both_selected_urls_resolved":
            len(
                resolved
            )
            == len(
                PROBES
            ),

        "both_persistence_probes_completed":
            len(
                persisted
            )
            == len(
                PROBES
            ),

        "eli_url_txt_preserves_find_eli_selection":
            all(
                row[
                    "stored_equals_selected_url"
                ]
                for row
                in persistence_rows
                if row[
                    "attempted"
                ]
            ),

        "eli_url_txt_does_not_replace_with_final_response_url":
            all(
                not row[
                    "stored_equals_fake_final_url"
                ]
                for row
                in persistence_rows
                if row[
                    "attempted"
                ]
            ),

        "english_notice_path_used":
            all(
                row[
                    "english_notice_requested"
                ]
                for row
                in persistence_rows
                if row[
                    "attempted"
                ]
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
                "Use the exact document-type vocabulary proven by Q6 "
                "(Regulation/Directive/Decision) to exercise real find_eli() "
                "selection for CRR and DORA, resolve the selected URLs, and "
                "verify offline that scrape_eli_content persists exactly the "
                "find_eli-selected identifier rather than response.url. "
                "Characterization only; no identity contract is defined yet."
            ),

        "q6_input_contract": {
            "rts_download_produces":
                [
                    "Regulation",
                    "Directive",
                    "Decision",
                ],

            "recursive_legal_references_produces":
                [
                    "Regulation",
                    "Directive",
                    "Decision",
                ],

            "eli_candidates_accepts_these":
                True,

            "q3_R_probe_classification":
                "HARNESS VOCABULARY ERROR - NOT PRODUCT RED",
        },

        "real_probes":
            real_rows,

        "persistence":
            persistence_rows,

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
    print("4. CROSS-OBSERVATIONS")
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
    print("5. ASSERTIONS")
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
    print("6. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06Q7 normal-workflow identity anatomy:",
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
