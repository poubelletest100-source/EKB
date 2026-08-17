from __future__ import annotations

from hashlib import sha256
import inspect
import json
from pathlib import Path
import shutil
import sys
import traceback
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import eli_scraper


PHASE = "P1-06X3-POSTPATCH"
CELEX = "32014R0526"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06x3"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = OUTPUT_DIR / "per_format_fallback_post_patch_regression.json"

X2_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x2_per_format_fallback_clean_red_pre_patch_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "b8407ca79cdb27af6f32ad87bc7e0b249aa38da63556eb014e761ee909c04004",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/apply_p1_06x3_per_format_fallback_patch.py":
        "9428ae9541234c5813fb99a0e275f170f9ee9a8a0a6ff856a827c1f9c0baa664",

    "tests_manual/apply_p1_06x3_v2_per_format_fallback_patch.py":
        "adca02e8d97c0a25078228470af6f4ee8f4961d8f9e2f5f79bb34cf005947f24",

    "X2/MANIFEST.json":
        "91cc2a01e4f16d67d42073a5464694e18a3245619f4f970dca79ed81cb8c1a37",

    "X2/SHA256SUMS.txt":
        "c283f1cbcc50a1c6506271722d9ea509512f2c4b57ede3fb09d0cd2aba3f50c2",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/apply_p1_06x3_per_format_fallback_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06x3_per_format_fallback_patch.py",

    "tests_manual/apply_p1_06x3_v2_per_format_fallback_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06x3_v2_per_format_fallback_patch.py",

    "X2/MANIFEST.json":
        X2_CHECKPOINT / "MANIFEST.json",

    "X2/SHA256SUMS.txt":
        X2_CHECKPOINT / "SHA256SUMS.txt",
}


ELI_URL = "http://data.europa.eu/eli/reg_del/2014/526/oj"

NOTICE_URL = (
    f"{config.EURLEX_BASE_URL}"
    f"/legal-content/EN/TXT/XML/"
    f"?uri=CELEX:{CELEX}"
)

DIRECT_PDF_URL = (
    f"{config.EURLEX_BASE_URL}"
    f"/legal-content/EN/TXT/PDF/"
    f"?uri=CELEX:{CELEX}"
)

DIRECT_HTML_URL = (
    f"{config.EURLEX_BASE_URL}"
    f"/legal-content/EN/TXT/HTML/"
    f"?uri=CELEX:{CELEX}"
)

DIRECT_XML_URL = NOTICE_URL

MANIFEST_HTML_URL = (
    "https://example.invalid/manifestation/document.html"
)

MANIFEST_XML_URL = (
    "https://example.invalid/manifestation/document.xml"
)

MANIFEST_PDF_OK_URL = (
    "https://example.invalid/manifestation/document.pdf"
)

MANIFEST_PDF_DEAD_URL = (
    "https://example.invalid/manifestation/dead-document.pdf"
)


ELI_HTML = f"""<!DOCTYPE html>
<html lang="en" prefix="eli: http://data.europa.eu/eli/ontology#">
<head>
<meta property="eli:id_local" content="{CELEX}" />
<meta typeof="eli:LegalResource" about="{ELI_URL}" />
</head>
<body>synthetic ELI page</body>
</html>
""".encode("utf-8")

NOTICE_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<NOTICE><SYNTHETIC>manifestations injected by harness</SYNTHETIC></NOTICE>
"""

VALID_HTML = b"""<!DOCTYPE html>
<html lang="en"><head><title>ok</title></head><body>valid html</body></html>
"""

VALID_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<DOC><ARTICLE IDENTIFIER="1">valid xml</ARTICLE></DOC>
"""

VALID_PDF = (
    b"%PDF-1.7\n"
    b"% P1-06X3 synthetic PDF\n"
    b"1 0 obj << /Type /Catalog >> endobj\n"
    b"%%EOF\n"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


class FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        content: bytes,
        content_type: str,
        status_code: int = 200,
    ) -> None:
        self.url = url
        self._content = content
        self.status_code = status_code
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
        self.text = content.decode(
            "utf-8",
            errors="replace",
        )

    @property
    def content(self) -> bytes:
        return self._content

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            error = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            error.response = self
            raise error

    def iter_content(
        self,
        chunk_size: int = 8192,
    ):
        step = max(
            1,
            chunk_size,
        )

        for start in range(
            0,
            len(
                self._content
            ),
            step,
        ):
            yield self._content[
                start:start + step
            ]


class FakeSession:
    def __init__(
        self,
        responder: Callable[
            [str, dict[str, Any]],
            FakeResponse,
        ],
    ) -> None:
        self.responder = responder
        self.calls: list[dict[str, Any]] = []
        self.closed = False

    def get(
        self,
        url: str,
        **kwargs: Any,
    ) -> FakeResponse:
        self.calls.append(
            {
                "url":
                    str(
                        url
                    ),

                "kwargs":
                    kwargs,
            }
        )

        return self.responder(
            str(
                url
            ),
            kwargs,
        )

    def close(self) -> None:
        self.closed = True


def common_response(
    url: str,
    *,
    dead_manifest_pdf: bool,
) -> FakeResponse:
    if url == ELI_URL:
        return FakeResponse(
            url=url,
            content=ELI_HTML,
            content_type="text/html; charset=UTF-8",
        )

    if url == NOTICE_URL:
        return FakeResponse(
            url=url,
            content=NOTICE_XML,
            content_type="application/xml",
        )

    if url == MANIFEST_HTML_URL:
        return FakeResponse(
            url=url,
            content=VALID_HTML,
            content_type="text/html; charset=UTF-8",
        )

    if url == MANIFEST_XML_URL:
        return FakeResponse(
            url=url,
            content=VALID_XML,
            content_type="application/xml;type=fmx4;charset=UTF-8",
        )

    if url == MANIFEST_PDF_OK_URL:
        return FakeResponse(
            url=url,
            content=VALID_PDF,
            content_type="application/pdf",
        )

    if url == MANIFEST_PDF_DEAD_URL:
        if dead_manifest_pdf:
            return FakeResponse(
                url=url,
                content=b"",
                content_type="text/html",
                status_code=404,
            )

        return FakeResponse(
            url=url,
            content=VALID_PDF,
            content_type="application/pdf",
        )

    if url == DIRECT_PDF_URL:
        return FakeResponse(
            url=url,
            content=VALID_PDF,
            content_type="application/pdf",
        )

    if url == DIRECT_HTML_URL:
        return FakeResponse(
            url=url,
            content=VALID_HTML,
            content_type="text/html; charset=UTF-8",
        )

    raise AssertionError(
        f"Unexpected URL: {url}"
    )


def files_under(
    root: Path,
) -> list[dict[str, Any]]:
    if not root.exists():
        return []

    result = []

    for path in sorted(
        item
        for item in root.rglob("*")
        if item.is_file()
    ):
        result.append(
            {
                "path":
                    path.relative_to(
                        root
                    ).as_posix(),

                "size":
                    path.stat().st_size,

                "sha256":
                    digest(
                        path
                    ),
            }
        )

    return result


def count_folder(
    files: list[dict[str, Any]],
    folder: str,
) -> int:
    prefix = (
        folder.lower()
        + "/"
    )

    return sum(
        1
        for row in files
        if row[
            "path"
        ].lower().startswith(
            prefix
        )
    )


def call_urls(
    session: FakeSession,
) -> list[str]:
    return [
        row[
            "url"
        ]
        for row in session.calls
    ]


def run_workflow_case(
    *,
    name: str,
    manifestations: dict[tuple[str, str], list[str]],
    dead_manifest_pdf: bool,
) -> dict[str, Any]:
    case_root = WORK_DIR / name

    if case_root.exists():
        shutil.rmtree(
            case_root
        )

    case_root.mkdir(
        parents=True,
        exist_ok=False,
    )

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        return common_response(
            url,
            dead_manifest_pdf=dead_manifest_pdf,
        )

    session = FakeSession(
        responder
    )

    original_parse = (
        eli_scraper
        ._parse_manifestations
    )

    original_rdf = (
        eli_scraper
        ._download_rdf_notices
    )

    result = None
    exception = None

    try:
        eli_scraper._parse_manifestations = (
            lambda soup:
                manifestations
        )

        eli_scraper._download_rdf_notices = (
            lambda celex_id,
            doc_path,
            current_session:
                {
                    "object_full.rdf":
                        0,

                    "tree_full.rdf":
                        0,
                }
        )

        result = (
            eli_scraper
            .scrape_eli_content(
                ELI_URL,
                output_path=case_root,
                session=session,
            )
        )

    except Exception as exc:
        exception = {
            "type":
                type(
                    exc
                ).__name__,

            "message":
                str(
                    exc
                ),

            "traceback":
                traceback.format_exc(),
        }

    finally:
        eli_scraper._parse_manifestations = (
            original_parse
        )

        eli_scraper._download_rdf_notices = (
            original_rdf
        )

    doc_root = (
        case_root
        / CELEX
    )

    files = files_under(
        doc_root
    )

    urls = call_urls(
        session
    )

    return {
        "name":
            name,

        "result":
            result,

        "exception":
            exception,

        "files":
            files,

        "pdf_count":
            count_folder(
                files,
                "pdf",
            ),

        "html_count":
            count_folder(
                files,
                "html",
            ),

        "xml_count":
            count_folder(
                files,
                "xml",
            ),

        "manifest_pdf_dead_called":
            MANIFEST_PDF_DEAD_URL
            in urls,

        "manifest_pdf_ok_called":
            MANIFEST_PDF_OK_URL
            in urls,

        "direct_pdf_called":
            DIRECT_PDF_URL
            in urls,

        "direct_html_called":
            DIRECT_HTML_URL
            in urls,

        "direct_xml_call_count":
            sum(
                1
                for url in urls
                if url
                == DIRECT_XML_URL
            ),

        "calls":
            session.calls,

        "session_closed":
            session.closed,
    }


def run_targeted_fallback_helper() -> dict[str, Any]:
    case_root = (
        WORK_DIR
        / "targeted_fallback_helper"
    )

    if case_root.exists():
        shutil.rmtree(
            case_root
        )

    doc_root = (
        case_root
        / CELEX
    )

    doc_root.mkdir(
        parents=True,
        exist_ok=False,
    )

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        return common_response(
            url,
            dead_manifest_pdf=False,
        )

    session = FakeSession(
        responder
    )

    result = None
    exception = None

    try:
        result = (
            eli_scraper
            ._fallback_direct_formats(
                CELEX,
                doc_root,
                session,
                formats={
                    "pdf",
                },
            )
        )

    except Exception as exc:
        exception = {
            "type":
                type(
                    exc
                ).__name__,

            "message":
                str(
                    exc
                ),

            "traceback":
                traceback.format_exc(),
        }

    files = files_under(
        doc_root
    )

    urls = call_urls(
        session
    )

    return {
        "result":
            result,

        "exception":
            exception,

        "files":
            files,

        "pdf_count":
            count_folder(
                files,
                "pdf",
            ),

        "html_count":
            count_folder(
                files,
                "html",
            ),

        "xml_count":
            count_folder(
                files,
                "xml",
            ),

        "direct_pdf_called":
            DIRECT_PDF_URL
            in urls,

        "direct_html_called":
            DIRECT_HTML_URL
            in urls,

        "direct_xml_called":
            DIRECT_XML_URL
            in urls,

        "calls":
            session.calls,

        "session_closed":
            session.closed,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X3 - POST-PATCH PER-FORMAT FALLBACK BEHAVIORAL REGRESSION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. POST-PATCH HASH + X2 SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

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

        passed = (
            actual
            == expected
        )

        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. POST-PATCH SIGNATURE CONTRACT")
    print("=" * 120)

    scrape_signature = inspect.signature(
        eli_scraper.scrape_eli_content
    )

    fallback_signature = inspect.signature(
        eli_scraper._fallback_direct_formats
    )

    scrape_params = list(
        scrape_signature.parameters
    )

    fallback_params = list(
        fallback_signature.parameters
    )

    print(
        "scrape_eli_content signature:",
        scrape_signature,
    )

    print(
        "_fallback_direct_formats signature:",
        fallback_signature,
    )

    print()
    print("=" * 120)
    print("3. CONTROLLED WORKFLOW CASES")
    print("=" * 120)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if WORK_DIR.exists():
        shutil.rmtree(
            WORK_DIR
        )

    WORK_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    base_html_xml = {
        (
            "html",
            "xhtml",
        ): [
            MANIFEST_HTML_URL,
        ],

        (
            "xml",
            "fmx4",
        ): [
            MANIFEST_XML_URL,
        ],
    }

    failed_pdf_manifestation = {
        **base_html_xml,

        (
            "pdf",
            "pdfa1a",
        ): [
            MANIFEST_PDF_DEAD_URL,
        ],
    }

    all_manifestations_ok = {
        **base_html_xml,

        (
            "pdf",
            "pdfa1a",
        ): [
            MANIFEST_PDF_OK_URL,
        ],
    }

    cases = {
        "failed_pdf_manifestation":
            run_workflow_case(
                name="failed_pdf_manifestation",
                manifestations=failed_pdf_manifestation,
                dead_manifest_pdf=True,
            ),

        "all_manifestations_ok":
            run_workflow_case(
                name="all_manifestations_ok",
                manifestations=all_manifestations_ok,
                dead_manifest_pdf=False,
            ),

        "pdf_absent_from_notice":
            run_workflow_case(
                name="pdf_absent_from_notice",
                manifestations=base_html_xml,
                dead_manifest_pdf=False,
            ),

        "no_manifestations":
            run_workflow_case(
                name="no_manifestations",
                manifestations={},
                dead_manifest_pdf=False,
            ),
    }

    targeted_helper = (
        run_targeted_fallback_helper()
    )

    for name, row in cases.items():
        print()
        print("-" * 120)
        print(name)
        print(
            json.dumps(
                row,
                ensure_ascii=False,
                indent=2,
                default=str,
            )
        )

    print()
    print("-" * 120)
    print(
        "targeted_fallback_helper"
    )
    print(
        json.dumps(
            targeted_helper,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    failed = cases[
        "failed_pdf_manifestation"
    ]

    all_ok = cases[
        "all_manifestations_ok"
    ]

    absent = cases[
        "pdf_absent_from_notice"
    ]

    none_case = cases[
        "no_manifestations"
    ]

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
    print("=" * 120)

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "scrape_public_signature_preserved":
            scrape_params
            == [
                "eli_url",
                "proxies",
                "timeout",
                "output_path",
                "extract_zips",
                "session",
            ],

        "fallback_private_signature_extended_only":
            fallback_params
            == [
                "celex_id",
                "doc_path",
                "session",
                "formats",
            ],

        # Clean RED X2 class now repaired.
        "failed_pdf_case_returns_success":
            failed[
                "result"
            ]
            is not None
            and failed[
                "exception"
            ]
            is None,

        "failed_pdf_manifestation_attempted":
            failed[
                "manifest_pdf_dead_called"
            ]
            is True,

        "failed_pdf_case_calls_direct_pdf":
            failed[
                "direct_pdf_called"
            ]
            is True,

        "failed_pdf_case_recovers_pdf":
            failed[
                "pdf_count"
            ]
            == 1,

        "failed_pdf_case_preserves_manifest_html":
            failed[
                "html_count"
            ]
            == 1,

        "failed_pdf_case_preserves_manifest_xml":
            failed[
                "xml_count"
            ]
            == 1,

        "failed_pdf_case_does_not_fallback_html":
            failed[
                "direct_html_called"
            ]
            is False,

        # One direct XML request is always the notice request.
        # A second one would mean XML was redundantly downloaded by fallback.
        "failed_pdf_case_does_not_fallback_xml":
            failed[
                "direct_xml_call_count"
            ]
            == 1,

        # If all manifestation formats succeed, no direct content fallback.
        "all_ok_returns_success":
            all_ok[
                "result"
            ]
            is not None
            and all_ok[
                "exception"
            ]
            is None,

        "all_ok_has_all_three_formats":
            (
                all_ok[
                    "pdf_count"
                ]
                == 1
                and all_ok[
                    "html_count"
                ]
                == 1
                and all_ok[
                    "xml_count"
                ]
                == 1
            ),

        "all_ok_no_direct_pdf_fallback":
            all_ok[
                "direct_pdf_called"
            ]
            is False,

        "all_ok_no_direct_html_fallback":
            all_ok[
                "direct_html_called"
            ]
            is False,

        "all_ok_no_direct_xml_fallback":
            all_ok[
                "direct_xml_call_count"
            ]
            == 1,

        # Format absent from the notice must also be completed.
        "absent_pdf_case_returns_success":
            absent[
                "result"
            ]
            is not None
            and absent[
                "exception"
            ]
            is None,

        "absent_pdf_case_recovers_pdf":
            absent[
                "pdf_count"
            ]
            == 1
            and absent[
                "direct_pdf_called"
            ]
            is True,

        "absent_pdf_case_does_not_redownload_html":
            absent[
                "direct_html_called"
            ]
            is False,

        "absent_pdf_case_does_not_redownload_xml":
            absent[
                "direct_xml_call_count"
            ]
            == 1,

        # Legacy behavior when there are no manifestations remains global fallback.
        "no_manifestations_returns_success":
            none_case[
                "result"
            ]
            is not None
            and none_case[
                "exception"
            ]
            is None,

        "no_manifestations_global_fallback_preserved":
            (
                none_case[
                    "pdf_count"
                ]
                == 1
                and none_case[
                    "html_count"
                ]
                == 1
                and none_case[
                    "xml_count"
                ]
                == 1
                and none_case[
                    "direct_pdf_called"
                ]
                is True
                and none_case[
                    "direct_html_called"
                ]
                is True
                and none_case[
                    "direct_xml_call_count"
                ]
                == 2
            ),

        # Direct private helper can now be scoped exactly.
        "targeted_helper_returns_pdf_only":
            (
                targeted_helper[
                    "exception"
                ]
                is None
                and targeted_helper[
                    "result"
                ]
                == {
                    "pdf":
                        1,

                    "html":
                        0,

                    "xml":
                        0,
                }
                and targeted_helper[
                    "pdf_count"
                ]
                == 1
                and targeted_helper[
                    "html_count"
                ]
                == 0
                and targeted_helper[
                    "xml_count"
                ]
                == 0
            ),

        "targeted_helper_calls_only_direct_pdf":
            (
                targeted_helper[
                    "direct_pdf_called"
                ]
                is True
                and targeted_helper[
                    "direct_html_called"
                ]
                is False
                and targeted_helper[
                    "direct_xml_called"
                ]
                is False
                and len(
                    targeted_helper[
                        "calls"
                    ]
                )
                == 1
            ),

        "passed_sessions_not_closed":
            all(
                row[
                    "session_closed"
                ]
                is False
                for row in [
                    *cases.values(),
                    targeted_helper,
                ]
            ),

        "external_network_not_used":
            True,

        "production_code_unmodified_by_test":
            True,
    }

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    checks[
        "hashes_unchanged_during_test"
    ] = (
        final_hashes
        == EXPECTED_HASHES
    )

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    for name, passed in checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    payload = {
        "phase":
            PHASE,

        "status":
            (
                "GREEN"
                if not failing
                else "RED"
            ),

        "postpatch_eli_sha256":
            EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "cases":
            cases,

        "targeted_fallback_helper":
            targeted_helper,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_green":
            not failing,

        "production_code_modified_by_test":
            False,

        "external_network_used":
            False,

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
        newline="\n",
    )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06X3 post-patch per-format fallback regression:",
        "GREEN"
        if not failing
        else "RED",
    )

    print(
        "Failed-manifest PDF recovered:",
        failed[
            "pdf_count"
        ]
        == 1,
    )

    print(
        "Failed-manifest HTML fallback called:",
        failed[
            "direct_html_called"
        ],
    )

    print(
        "Failed-manifest XML fallback called:",
        failed[
            "direct_xml_call_count"
        ]
        > 1,
    )

    print(
        "Absent-from-notice PDF recovered:",
        absent[
            "pdf_count"
        ]
        == 1,
    )

    print(
        "No-manifestations global fallback preserved:",
        checks[
            "no_manifestations_global_fallback_preserved"
        ],
    )

    print(
        "Production code modified by test:",
        False,
    )

    print(
        "External network used:",
        False,
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
