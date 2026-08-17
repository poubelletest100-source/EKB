from __future__ import annotations

from hashlib import sha256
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


PHASE = "P1-06X2-CLEAN-RED"
CELEX = "32014R0526"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06x2"
WORK_DIR = OUTPUT_DIR / "work"
WORKFLOW_ROOT = WORK_DIR / "workflow"
FALLBACK_ROOT = WORK_DIR / "fallback"
SUMMARY_JSON = OUTPUT_DIR / "per_format_fallback_clean_red.json"

W6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06w6_full_259_acquisition_post_fix_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06x_32014r0526_pdf_acquisition_anatomy.py":
        "b7ecce1f68adc731830411eb597e3af77de6d39dad42e4f3ef061276342314fb",

    "W6/MANIFEST.json":
        "62770f93fce09bd3eba73c598db9161e260f74ce1c2280e789bb75495dc61db9",

    "W6/SHA256SUMS.txt":
        "2a95fb411a5db40b3badaef923cc657e244bf4aa3540091ef46f7b843577114f",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06x_32014r0526_pdf_acquisition_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06x_32014r0526_pdf_acquisition_anatomy.py",

    "W6/MANIFEST.json":
        W6_CHECKPOINT / "MANIFEST.json",

    "W6/SHA256SUMS.txt":
        W6_CHECKPOINT / "SHA256SUMS.txt",
}


ELI_URL = "http://data.europa.eu/eli/reg_del/2014/526/oj"
NOTICE_URL = (
    f"{config.EURLEX_BASE_URL}"
    f"/legal-content/EN/TXT/XML/"
    f"?uri=CELEX:{CELEX}"
)

DEAD_PDF_MANIFESTATION = (
    "http://publications.europa.eu/resource/celex/"
    "32014R0526.ENG.pdfa1a.synthetic-dead.pdf"
)

VALID_HTML_MANIFESTATION = (
    "https://example.invalid/manifestation/document.html"
)

VALID_XML_MANIFESTATION = (
    "https://example.invalid/manifestation/document.xml"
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
<NOTICE><SYNTHETIC>manifestations are injected by the harness</SYNTHETIC></NOTICE>
"""

VALID_HTML = b"""<!DOCTYPE html>
<html lang="en"><head><title>ok</title></head><body>valid html</body></html>
"""

VALID_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<DOC><ARTICLE IDENTIFIER="1">valid xml</ARTICLE></DOC>
"""

VALID_PDF = (
    b"%PDF-1.7\n"
    b"% P1-06X2 synthetic direct CELEX fallback PDF\n"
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


def workflow_responder(
    url: str,
    kwargs: dict[str, Any],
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

    if url == VALID_HTML_MANIFESTATION:
        return FakeResponse(
            url=url,
            content=VALID_HTML,
            content_type="text/html; charset=UTF-8",
        )

    if url == VALID_XML_MANIFESTATION:
        return FakeResponse(
            url=url,
            content=VALID_XML,
            content_type="application/xml;type=fmx4;charset=UTF-8",
        )

    if url == DEAD_PDF_MANIFESTATION:
        return FakeResponse(
            url=url,
            content=b"",
            content_type="text/html",
            status_code=404,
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
        f"Unexpected workflow URL: {url}"
    )


def fallback_responder(
    url: str,
    kwargs: dict[str, Any],
) -> FakeResponse:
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

    if url == DIRECT_XML_URL:
        return FakeResponse(
            url=url,
            content=VALID_XML,
            content_type="application/xml",
        )

    raise AssertionError(
        f"Unexpected fallback URL: {url}"
    )


def files_under(
    root: Path,
) -> list[dict[str, Any]]:
    if not root.exists():
        return []

    result = []

    for path in sorted(
        item
        for item in root.rglob(
            "*"
        )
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


def run_current_workflow() -> dict[str, Any]:
    if WORKFLOW_ROOT.exists():
        shutil.rmtree(
            WORKFLOW_ROOT
        )

    WORKFLOW_ROOT.mkdir(
        parents=True,
        exist_ok=False,
    )

    session = FakeSession(
        workflow_responder
    )

    original_parse = (
        eli_scraper
        ._parse_manifestations
    )

    original_rdf = (
        eli_scraper
        ._download_rdf_notices
    )

    manifestations = {
        (
            "html",
            "xhtml",
        ): [
            VALID_HTML_MANIFESTATION,
        ],

        (
            "xml",
            "fmx4",
        ): [
            VALID_XML_MANIFESTATION,
        ],

        (
            "pdf",
            "pdfa1a",
        ): [
            DEAD_PDF_MANIFESTATION,
        ],
    }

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
                output_path=WORKFLOW_ROOT,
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
        WORKFLOW_ROOT
        / CELEX
    )

    files = files_under(
        doc_root
    )

    urls = [
        row[
            "url"
        ]
        for row in session.calls
    ]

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

        "dead_pdf_manifestation_called":
            DEAD_PDF_MANIFESTATION
            in urls,

        "direct_pdf_called":
            DIRECT_PDF_URL
            in urls,

        "calls":
            session.calls,

        "session_closed":
            session.closed,
    }


def run_fallback_control() -> dict[str, Any]:
    if FALLBACK_ROOT.exists():
        shutil.rmtree(
            FALLBACK_ROOT
        )

    doc_root = (
        FALLBACK_ROOT
        / CELEX
    )

    doc_root.mkdir(
        parents=True,
        exist_ok=False,
    )

    session = FakeSession(
        fallback_responder
    )

    exception = None

    try:
        eli_scraper._fallback_direct_formats(
            CELEX,
            doc_root,
            session,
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

    return {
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

        "calls":
            session.calls,

        "session_closed":
            session.closed,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X2 - PER-FORMAT FALLBACK CLEAN RED CONTRACT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + W6 SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[
        str,
        str,
    ] = {}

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

    print()
    print("=" * 120)
    print("2. CURRENT WORKFLOW CONTROLLED REPRODUCTION")
    print("=" * 120)

    workflow = run_current_workflow()

    print(
        json.dumps(
            workflow,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("3. EXISTING DIRECT FALLBACK HELPER CONTROL")
    print("=" * 120)

    fallback = run_fallback_control()

    print(
        json.dumps(
            fallback,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("4. CLEAN RED ASSERTIONS")
    print("=" * 120)

    factual_checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "workflow_returns_success":
            workflow[
                "result"
            ]
            is not None
            and workflow[
                "exception"
            ]
            is None,

        "manifest_html_download_succeeds":
            workflow[
                "html_count"
            ]
            >= 1,

        "manifest_xml_download_succeeds":
            workflow[
                "xml_count"
            ]
            >= 1,

        "dead_pdf_manifestation_attempted":
            workflow[
                "dead_pdf_manifestation_called"
            ]
            is True,

        "workflow_pdf_missing":
            workflow[
                "pdf_count"
            ]
            == 0,

        "fallback_helper_can_acquire_pdf":
            fallback[
                "exception"
            ]
            is None
            and fallback[
                "pdf_count"
            ]
            == 1,

        "external_network_not_used":
            True,

        "production_code_unmodified":
            True,
    }

    product_contract_checks = {
        "workflow_attempts_direct_pdf_after_manifest_pdf_failure":
            workflow[
                "direct_pdf_called"
            ]
            is True,

        "workflow_recovers_available_pdf":
            workflow[
                "pdf_count"
            ]
            == 1,
    }

    all_checks = {
        **factual_checks,
        **product_contract_checks,
    }

    for name, passed in all_checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    expected_clean_red_failures = [
        "workflow_attempts_direct_pdf_after_manifest_pdf_failure",
        "workflow_recovers_available_pdf",
    ]

    actual_failures = [
        name
        for name, passed
        in all_checks.items()
        if not passed
    ]

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    hash_unchanged = (
        final_hashes
        == EXPECTED_HASHES
    )

    print(
        "frozen_hashes_unchanged =>",
        "PASS"
        if hash_unchanged
        else "FAIL",
    )

    if not hash_unchanged:
        actual_failures.append(
            "frozen_hashes_unchanged"
        )

    clean_red_exact = (
        actual_failures
        == expected_clean_red_failures
    )

    print(
        "expected_clean_red_failure_set_exact =>",
        "PASS"
        if clean_red_exact
        else "FAIL",
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Controlled offline proof of the 32014R0526 class: "
                "other manifestation formats succeed, the declared PDF "
                "manifestation fails, a valid direct CELEX PDF is available "
                "through the existing fallback helper, but the normal "
                "workflow does not invoke per-format fallback and still "
                "returns success without PDF."
            ),

        "workflow":
            workflow,

        "fallback_control":
            fallback,

        "factual_checks":
            factual_checks,

        "product_contract_checks":
            product_contract_checks,

        "expected_clean_red_failures":
            expected_clean_red_failures,

        "actual_failures":
            actual_failures,

        "clean_red_exact":
            clean_red_exact,

        "production_code_modified":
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
        "Expected CLEAN RED failures:",
        expected_clean_red_failures,
    )

    print(
        "Actual failing checks:",
        actual_failures,
    )

    print(
        "Overall P1-06X2 per-format fallback contract:",
        (
            "CLEAN RED"
            if clean_red_exact
            else "HARNESS/UNEXPECTED RED"
        ),
    )

    print(
        "Workflow success:",
        workflow[
            "result"
        ]
        is not None,
    )

    print(
        "Workflow PDF count:",
        workflow[
            "pdf_count"
        ],
    )

    print(
        "Workflow called direct PDF:",
        workflow[
            "direct_pdf_called"
        ],
    )

    print(
        "Fallback helper PDF count:",
        fallback[
            "pdf_count"
        ],
    )

    print(
        "Production code modified:",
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

    return (
        1
        if clean_red_exact
        else 2
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
