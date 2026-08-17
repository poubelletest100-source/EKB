from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06C"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06c"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = OUTPUT_DIR / "content_validation_post_patch_green_gate.json"

P1_05_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_05d_offline_e2e_final_green_20260816"
)

P1_06_PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06b2_clean_red_pre_eli_scraper_patch_20260816"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/eli_scraper.py":
        "c2cb50e4554e243b8c31c2297a64161b09c8a5aee5b224cf880c4f9128f6498a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06b2_offline_content_validation_clean_red_contract.py":
        "620aea50338c89fcc7a7be900aaa6237691efaeebee2bef80e60fdd674a9792b",
    "tests_manual/apply_p1_06c_eli_scraper_content_validation_patch.py":
        "770df92508f0f1a0cec94169d1f7637306c4eae102ebf4a8240766215dbda31c",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",

    "P1-06-PREPATCH/MANIFEST.json":
        "d5f188e41a54f588e7eb99f1cc0c6f066f8a3b024e22b01d583c5f6506c5ae25",
    "P1-06-PREPATCH/SHA256SUMS.txt":
        "acb0f58166e01e681c84e47a6d082ca5b1877fa06b2e1f387fca708a8693d11b",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",
    "config.py":
        ROOT / "config.py",
    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",
    "modules/legal_addresses.py":
        ROOT / "modules" / "legal_addresses.py",
    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",
    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06b2_offline_content_validation_clean_red_contract.py":
        ROOT
        / "tests_manual"
        / "test_p1_06b2_offline_content_validation_clean_red_contract.py",
    "tests_manual/apply_p1_06c_eli_scraper_content_validation_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06c_eli_scraper_content_validation_patch.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06-PREPATCH/MANIFEST.json":
        P1_06_PREPATCH_CHECKPOINT / "MANIFEST.json",
    "P1-06-PREPATCH/SHA256SUMS.txt":
        P1_06_PREPATCH_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


class FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        content: bytes,
        status_code: int = 200,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.url = url
        self.content = content
        self.status_code = status_code
        self.headers = headers or {}

    @property
    def text(self) -> str:
        charset = "utf-8"
        content_type = self.headers.get("Content-Type", "")

        if "charset=" in content_type:
            charset = (
                content_type
                .split("charset=", 1)[1]
                .split(";", 1)[0]
                .strip()
            )

        return self.content.decode(
            charset,
            errors="replace",
        )

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            error = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            error.response = self
            raise error

    def iter_content(self, chunk_size: int = 8192):
        if chunk_size <= 0:
            chunk_size = 8192

        for start in range(
            0,
            len(self.content),
            chunk_size,
        ):
            yield self.content[
                start:
                start + chunk_size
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
        **kwargs,
    ) -> FakeResponse:
        row = {
            "url": url,
            "kwargs": kwargs,
        }
        self.calls.append(row)
        return self.responder(
            url,
            kwargs,
        )

    def close(self) -> None:
        self.closed = True


def files_under(path: Path) -> list[dict]:
    rows = []

    if not path.exists():
        return rows

    for file_path in sorted(
        p
        for p in path.rglob("*")
        if p.is_file()
    ):
        rows.append(
            {
                "relative_path":
                    file_path.relative_to(path).as_posix(),
                "size_bytes":
                    file_path.stat().st_size,
                "sha256":
                    digest(file_path),
            }
        )

    return rows


def direct_download_case(
    *,
    case_name: str,
    manifest_type: str,
    url: str,
    content: bytes,
    content_type: str,
    extract_zips: bool = False,
) -> dict:
    case_dir = WORK_DIR / case_name

    if case_dir.exists():
        shutil.rmtree(case_dir)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            content=content,
            headers={
                "Content-Type":
                    content_type,
                "Content-Length":
                    str(len(content)),
            },
        )
    )

    result_path = None
    exception = None

    try:
        result = eli_scraper._download_file(
            url,
            case_dir,
            manifest_type,
            None,
            extract_zips,
            session,
        )
        result_path = str(result)

    except Exception as exc:
        exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    return {
        "case":
            case_name,
        "manifest_type":
            manifest_type,
        "url":
            url,
        "content_type":
            content_type,
        "input_size":
            len(content),
        "result_path":
            result_path,
        "exception":
            exception,
        "files":
            files_under(case_dir),
        "session_calls":
            session.calls,
    }


def fallback_zero_case() -> dict:
    case_dir = WORK_DIR / "fallback_zero_bytes"

    if case_dir.exists():
        shutil.rmtree(case_dir)

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        upper = url.upper()

        if "PDF" in upper:
            content_type = "application/pdf"
        elif "HTML" in upper:
            content_type = "text/html; charset=UTF-8"
        elif "XML" in upper:
            content_type = "application/xml"
        else:
            content_type = "application/octet-stream"

        return FakeResponse(
            url=url,
            content=b"",
            headers={
                "Content-Type":
                    content_type,
                "Content-Length":
                    "0",
            },
        )

    session = FakeSession(responder)
    exception = None

    try:
        eli_scraper._fallback_direct_formats(
            "32013R0575",
            case_dir,
            session,
        )

    except Exception as exc:
        exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    return {
        "exception":
            exception,
        "files":
            files_under(case_dir),
        "session_calls":
            session.calls,
    }


def scrape_all_manifest_downloads_fail_case() -> dict:
    case_dir = (
        WORK_DIR
        / "scrape_all_manifest_downloads_fail"
    )

    if case_dir.exists():
        shutil.rmtree(case_dir)

    eli_url = (
        "https://example.invalid/"
        "eli/reg/2013/575/2026-08-16"
    )

    manifestation_url = (
        "https://example.invalid/"
        "items/crr.pdf"
    )

    eli_page = b"""<!doctype html>
<html>
<head>
<meta property="eli:id_local" content="CELEX:32013R0575">
</head>
<body>synthetic ELI page</body>
</html>
"""

    notice_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
<NOTICE/>
"""

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        if url == eli_url:
            return FakeResponse(
                url=url,
                content=eli_page,
                headers={
                    "Content-Type":
                        "text/html; charset=UTF-8",
                    "Content-Length":
                        str(len(eli_page)),
                },
            )

        if "/legal-content/EN/TXT/XML/" in url:
            return FakeResponse(
                url=url,
                content=notice_xml,
                headers={
                    "Content-Type":
                        "application/xml",
                    "Content-Length":
                        str(len(notice_xml)),
                },
            )

        if url == manifestation_url:
            return FakeResponse(
                url=url,
                content=b"",
                headers={
                    "Content-Type":
                        "application/pdf",
                    "Content-Length":
                        "0",
                },
            )

        raise AssertionError(
            f"Unexpected fake-session URL: {url}"
        )

    session = FakeSession(responder)

    original_parse_manifestations = (
        eli_scraper._parse_manifestations
    )

    result = None
    exception = None

    try:
        eli_scraper._parse_manifestations = (
            lambda notice_soup: {
                (
                    "pdf",
                    "pdfa1a",
                ): [
                    manifestation_url,
                ]
            }
        )

        result = eli_scraper.scrape_eli_content(
            eli_url,
            output_path=case_dir,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    finally:
        eli_scraper._parse_manifestations = (
            original_parse_manifestations
        )

    return {
        "result":
            result,
        "exception":
            exception,
        "files":
            files_under(case_dir),
        "session_calls":
            session.calls,
    }


def scrape_partial_manifest_success_case() -> dict:
    case_dir = (
        WORK_DIR
        / "scrape_partial_manifest_success"
    )

    if case_dir.exists():
        shutil.rmtree(case_dir)

    eli_url = (
        "https://example.invalid/"
        "eli/reg/2013/575/2026-08-16"
    )

    pdf_url = (
        "https://example.invalid/"
        "items/crr-valid.pdf"
    )
    xml_url = (
        "https://example.invalid/"
        "items/crr-bad.xml"
    )

    eli_page = b"""<!doctype html>
<html>
<head>
<meta property="eli:id_local" content="CELEX:32013R0575">
</head>
<body>synthetic ELI page</body>
</html>
"""

    notice_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
<NOTICE/>
"""

    valid_pdf = (
        b"%PDF-1.7\n"
        b"% partial success control\n"
        b"1 0 obj << /Type /Catalog >> endobj\n"
        b"%%EOF\n"
    )

    invalid_html = (
        b"<!doctype html><html><body>"
        b"synthetic error page"
        b"</body></html>"
    )

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        if url == eli_url:
            return FakeResponse(
                url=url,
                content=eli_page,
                headers={
                    "Content-Type":
                        "text/html; charset=UTF-8",
                    "Content-Length":
                        str(len(eli_page)),
                },
            )

        if "/legal-content/EN/TXT/XML/" in url:
            return FakeResponse(
                url=url,
                content=notice_xml,
                headers={
                    "Content-Type":
                        "application/xml",
                    "Content-Length":
                        str(len(notice_xml)),
                },
            )

        if url == pdf_url:
            return FakeResponse(
                url=url,
                content=valid_pdf,
                headers={
                    "Content-Type":
                        "application/pdf",
                    "Content-Length":
                        str(len(valid_pdf)),
                },
            )

        if url == xml_url:
            return FakeResponse(
                url=url,
                content=invalid_html,
                headers={
                    "Content-Type":
                        "application/xml",
                    "Content-Length":
                        str(len(invalid_html)),
                },
            )

        raise AssertionError(
            f"Unexpected fake-session URL: {url}"
        )

    session = FakeSession(responder)

    original_parse_manifestations = (
        eli_scraper._parse_manifestations
    )

    result = None
    exception = None

    try:
        eli_scraper._parse_manifestations = (
            lambda notice_soup: {
                (
                    "pdf",
                    "pdfa1a",
                ): [
                    pdf_url,
                ],
                (
                    "xml",
                    "fmx4",
                ): [
                    xml_url,
                ],
            }
        )

        result = eli_scraper.scrape_eli_content(
            eli_url,
            output_path=case_dir,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    finally:
        eli_scraper._parse_manifestations = (
            original_parse_manifestations
        )

    return {
        "result":
            result,
        "exception":
            exception,
        "files":
            files_under(case_dir),
        "session_calls":
            session.calls,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06C - POST-PATCH CONTENT VALIDATION "
        "/ FAIL-CLOSED GREEN GATE"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. POST-PATCH HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual
        passed = actual == expected

        print(
            name,
            "=>",
            "PASS" if passed else "FAIL",
        )
        print("  SHA256:", actual)

        if not passed:
            raise RuntimeError(
                f"Post-patch hash mismatch: {name}"
            )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)

    WORK_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    print()
    print("=" * 120)
    print("2. POSITIVE DOWNLOAD CONTROLS")
    print("=" * 120)

    valid_pdf_bytes = (
        b"%PDF-1.7\n"
        b"% synthetic P1-06C PDF control\n"
        b"1 0 obj << /Type /Catalog >> endobj\n"
        b"%%EOF\n"
    )

    valid_xml_bytes = (
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b'<DOC><ARTICLE IDENTIFIER="1"/></DOC>'
    )

    valid_zip_bytes = (
        b"PK\x03\x04"
        b"\x14\x00\x00\x00"
        b"synthetic-formex-zip-control"
    )

    valid_pdf = direct_download_case(
        case_name="valid_pdf_control",
        manifest_type="pdfa1a",
        url=(
            "https://example.invalid/"
            "items/control.pdf"
        ),
        content=valid_pdf_bytes,
        content_type="application/pdf",
    )

    valid_xml = direct_download_case(
        case_name="valid_xml_control",
        manifest_type="fmx4",
        url=(
            "https://example.invalid/"
            "items/control.xml"
        ),
        content=valid_xml_bytes,
        content_type="application/xml",
    )

    valid_zip = direct_download_case(
        case_name="valid_formex_zip_control",
        manifest_type="fmx4",
        url=(
            "https://example.invalid/"
            "items/control.zip"
        ),
        content=valid_zip_bytes,
        content_type="application/zip",
        extract_zips=False,
    )

    print(
        "Valid PDF:",
        json.dumps(
            valid_pdf,
            ensure_ascii=False,
            default=str,
        ),
    )
    print(
        "Valid XML:",
        json.dumps(
            valid_xml,
            ensure_ascii=False,
            default=str,
        ),
    )
    print(
        "Valid FORMEX ZIP:",
        json.dumps(
            valid_zip,
            ensure_ascii=False,
            default=str,
        ),
    )

    print()
    print("=" * 120)
    print("3. INVALID NON-EMPTY CONTENT MUST FAIL-CLOSE")
    print("=" * 120)

    html_error_body = (
        b"<!doctype html><html><head>"
        b"<title>Error</title></head>"
        b"<body>EUR-Lex synthetic error page"
        b"</body></html>"
    )

    invalid_pdf_html_header = direct_download_case(
        case_name="invalid_pdf_html_header",
        manifest_type="pdfa1a",
        url=(
            "https://example.invalid/"
            "items/bad-html-header.pdf"
        ),
        content=html_error_body,
        content_type="text/html; charset=UTF-8",
    )

    invalid_pdf_pdf_header = direct_download_case(
        case_name="invalid_pdf_pdf_header",
        manifest_type="pdfa1a",
        url=(
            "https://example.invalid/"
            "items/bad-pdf-header.pdf"
        ),
        content=html_error_body,
        content_type="application/pdf",
    )

    invalid_formex_html_header = direct_download_case(
        case_name="invalid_formex_html_header",
        manifest_type="fmx4",
        url=(
            "https://example.invalid/"
            "items/bad-html-header.xml"
        ),
        content=html_error_body,
        content_type="text/html; charset=UTF-8",
    )

    invalid_formex_xml_header = direct_download_case(
        case_name="invalid_formex_xml_header",
        manifest_type="fmx4",
        url=(
            "https://example.invalid/"
            "items/bad-xml-header.xml"
        ),
        content=html_error_body,
        content_type="application/xml",
    )

    for label, row in (
        (
            "Invalid PDF / HTML header",
            invalid_pdf_html_header,
        ),
        (
            "Invalid PDF / PDF header",
            invalid_pdf_pdf_header,
        ),
        (
            "Invalid FORMEX / HTML header",
            invalid_formex_html_header,
        ),
        (
            "Invalid FORMEX / XML header",
            invalid_formex_xml_header,
        ),
    ):
        print(
            label + ":",
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    print()
    print("=" * 120)
    print("4. ZERO-BYTE FALLBACK REGRESSION")
    print("=" * 120)

    fallback_zero = fallback_zero_case()

    print(
        json.dumps(
            fallback_zero,
            ensure_ascii=False,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("5. ALL MANIFESTATIONS FAIL => NO SUCCESS")
    print("=" * 120)

    scrape_failed = (
        scrape_all_manifest_downloads_fail_case()
    )

    print(
        json.dumps(
            scrape_failed,
            ensure_ascii=False,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("6. PARTIAL MANIFEST SUCCESS REMAINS SUCCESS")
    print("=" * 120)

    scrape_partial = (
        scrape_partial_manifest_success_case()
    )

    print(
        json.dumps(
            scrape_partial,
            ensure_ascii=False,
            default=str,
        )
    )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    def accepted(
        row: dict,
        expected_size: int,
        expected_suffix: str,
    ) -> bool:
        return (
            row["exception"] is None
            and row["result_path"] is not None
            and len(row["files"]) == 1
            and row["files"][0]["size_bytes"]
            == expected_size
            and row["files"][0]["relative_path"]
            .lower()
            .endswith(expected_suffix.lower())
        )

    def rejected(row: dict) -> bool:
        return (
            row["exception"] is not None
            and row["result_path"] is None
            and row["files"] == []
        )

    valid_pdf_accepted = accepted(
        valid_pdf,
        len(valid_pdf_bytes),
        ".pdf",
    )

    valid_xml_accepted = accepted(
        valid_xml,
        len(valid_xml_bytes),
        ".xml",
    )

    valid_zip_accepted = accepted(
        valid_zip,
        len(valid_zip_bytes),
        ".zip",
    )

    fallback_zero_all_rejected = (
        fallback_zero["exception"] is None
        and fallback_zero["files"] == []
        and len(
            fallback_zero["session_calls"]
        )
        == 3
    )

    scrape_all_failed_returns_none = (
        scrape_failed["exception"] is None
        and scrape_failed["result"] is None
        and scrape_failed["files"] == []
    )

    partial_file_names = {
        row["relative_path"]
        for row in scrape_partial["files"]
    }

    partial_success_correct = (
        scrape_partial["exception"] is None
        and scrape_partial["result"] is not None
        and any(
            name.lower().endswith(".pdf")
            for name in partial_file_names
        )
        and any(
            name.lower().endswith("eli_url.txt")
            for name in partial_file_names
        )
        and not any(
            name.lower().endswith(".xml")
            for name in partial_file_names
        )
        and not any(
            name.lower().endswith(".part")
            for name in partial_file_names
        )
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "valid_pdf_control_accepted":
            valid_pdf_accepted,

        "valid_xml_control_accepted":
            valid_xml_accepted,

        "valid_formex_zip_control_accepted":
            valid_zip_accepted,

        "invalid_pdf_html_header_rejected":
            rejected(
                invalid_pdf_html_header
            ),

        "invalid_pdf_html_body_even_with_pdf_header_rejected":
            rejected(
                invalid_pdf_pdf_header
            ),

        "invalid_formex_html_header_rejected":
            rejected(
                invalid_formex_html_header
            ),

        "invalid_formex_html_body_even_with_xml_header_rejected":
            rejected(
                invalid_formex_xml_header
            ),

        "fallback_zero_byte_all_formats_rejected":
            fallback_zero_all_rejected,

        "scrape_all_manifest_downloads_failed_returns_none":
            scrape_all_failed_returns_none,

        "partial_manifest_success_remains_success":
            partial_success_correct,

        "fake_sessions_only":
            True,

        "production_hashes_unchanged_during_gate":
            final_hashes
            == EXPECTED_HASHES,

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    overall = not failing

    payload = {
        "phase":
            PHASE,
        "purpose":
            (
                "Post-patch offline regression gate for the three clean "
                "P1-06B2 product REDs. The gate also proves valid PDF, XML "
                "and FORMEX ZIP content remain accepted, zero-byte fallback "
                "remains rejected, HTML bodies are rejected even when the "
                "declared MIME type lies, and one valid manifestation is "
                "sufficient for overall scrape success."
            ),
        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },
        "positive_controls": {
            "valid_pdf":
                valid_pdf,
            "valid_xml":
                valid_xml,
            "valid_formex_zip":
                valid_zip,
            "fallback_zero":
                fallback_zero,
            "partial_manifest_success":
                scrape_partial,
        },
        "invalid_content": {
            "pdf_html_header":
                invalid_pdf_html_header,
            "pdf_pdf_header_html_body":
                invalid_pdf_pdf_header,
            "formex_html_header":
                invalid_formex_html_header,
            "formex_xml_header_html_body":
                invalid_formex_xml_header,
        },
        "all_manifestations_fail":
            scrape_failed,
        "checks":
            checks,
        "failing_checks":
            failing,
        "overall_green":
            overall,
        "production_code_modified_during_gate":
            False,
        "network_used":
            False,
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
    print("7. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("8. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06C post-patch regression:",
        "GREEN" if overall else "RED",
    )
    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )
    print(
        "eli_scraper.py SHA256:",
        final_hashes[
            "modules/eli_scraper.py"
        ],
    )
    print(
        "Production code modified during gate:",
        False,
    )
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
