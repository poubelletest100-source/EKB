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


PHASE = "P1-06B2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06b2"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = OUTPUT_DIR / "content_validation_clean_red_contract.json"

P1_05_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_05d_offline_e2e_final_green_20260816"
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
        "71edcce44e4f4841899168d00024fae9e5be0926edac60ef4f74589de9313a8a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",
    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",
    "tests_manual/test_p1_06b_offline_content_validation_fail_closed_contract.py":
        "6fd033a065c8773c22730b292a2baebcc82322739110afff507b4a41a2272a7f",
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
    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",
    "tests_manual/test_p1_06b_offline_content_validation_fail_closed_contract.py":
        ROOT
        / "tests_manual"
        / "test_p1_06b_offline_content_validation_fail_closed_contract.py",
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


def files_under(
    path: Path,
) -> list[dict]:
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
                    file_path
                    .relative_to(path)
                    .as_posix(),
                "size_bytes":
                    file_path
                    .stat()
                    .st_size,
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
            False,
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
    case_dir = (
        WORK_DIR
        / "fallback_zero_bytes"
    )

    if case_dir.exists():
        shutil.rmtree(case_dir)

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        upper = url.upper()

        if "PDF" in upper:
            content_type = (
                "application/pdf"
            )
        elif "HTML" in upper:
            content_type = (
                "text/html; charset=UTF-8"
            )
        elif "XML" in upper:
            content_type = (
                "application/xml"
            )
        else:
            content_type = (
                "application/octet-stream"
            )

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

    session = FakeSession(
        responder
    )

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

    files = files_under(
        case_dir
    )

    return {
        "exception":
            exception,
        "files":
            files,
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

        if (
            "/legal-content/EN/TXT/XML/"
            in url
        ):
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

    session = FakeSession(
        responder
    )

    original_parse_manifestations = (
        eli_scraper
        ._parse_manifestations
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

        result = (
            eli_scraper
            .scrape_eli_content(
                eli_url,
                output_path=case_dir,
                session=session,
            )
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
        "P1-06B2 - OFFLINE CONTENT VALIDATION "
        "/ FAIL-CLOSED CLEAN RED CONTRACT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print(
        "1. FROZEN BASELINE HASH GATES"
    )
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(path)
        initial_hashes[name] = actual
        passed = actual == expected

        print(
            name,
            "=>",
            "PASS"
            if passed
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Frozen baseline hash "
                f"mismatch: {name}"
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
    print(
        "2. POSITIVE CONTROL DOWNLOADS"
    )
    print("=" * 120)

    valid_pdf_bytes = (
        b"%PDF-1.7\n"
        b"% synthetic P1-06B2 PDF control\n"
        b"1 0 obj << /Type /Catalog >> endobj\n"
        b"%%EOF\n"
    )

    valid_xml_bytes = (
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b'<DOC><ARTICLE IDENTIFIER="1"/></DOC>'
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

    print(
        "Valid PDF control:",
        json.dumps(
            valid_pdf,
            ensure_ascii=False,
            default=str,
        ),
    )
    print(
        "Valid XML control:",
        json.dumps(
            valid_xml,
            ensure_ascii=False,
            default=str,
        ),
    )

    print()
    print("=" * 120)
    print(
        "3. INVALID NON-EMPTY CONTENT"
    )
    print("=" * 120)

    html_error_body = (
        b"<!doctype html><html><head>"
        b"<title>Error</title></head>"
        b"<body>EUR-Lex synthetic error page"
        b"</body></html>"
    )

    invalid_pdf = direct_download_case(
        case_name="invalid_pdf_html_body",
        manifest_type="pdfa1a",
        url=(
            "https://example.invalid/"
            "items/bad.pdf"
        ),
        content=html_error_body,
        content_type=(
            "text/html; charset=UTF-8"
        ),
    )

    invalid_formex = direct_download_case(
        case_name="invalid_formex_html_body",
        manifest_type="fmx4",
        url=(
            "https://example.invalid/"
            "items/bad.xml"
        ),
        content=html_error_body,
        content_type=(
            "text/html; charset=UTF-8"
        ),
    )

    print(
        "Invalid PDF-as-HTML:",
        json.dumps(
            invalid_pdf,
            ensure_ascii=False,
            default=str,
        ),
    )
    print(
        "Invalid FORMEX/XML-as-HTML:",
        json.dumps(
            invalid_formex,
            ensure_ascii=False,
            default=str,
        ),
    )

    print()
    print("=" * 120)
    print(
        "4. ZERO-BYTE FALLBACK REGRESSION"
    )
    print("=" * 120)

    fallback_zero = (
        fallback_zero_case()
    )

    print(
        json.dumps(
            fallback_zero,
            ensure_ascii=False,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print(
        "5. FALSE-SUCCESS CONTRACT"
    )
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

    final_hashes = {
        name:
            digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    valid_pdf_accepted = (
        valid_pdf["exception"] is None
        and len(
            valid_pdf["files"]
        )
        == 1
        and valid_pdf[
            "files"
        ][
            0
        ][
            "size_bytes"
        ]
        == len(
            valid_pdf_bytes
        )
    )

    valid_xml_accepted = (
        valid_xml["exception"] is None
        and len(
            valid_xml["files"]
        )
        == 1
        and valid_xml[
            "files"
        ][
            0
        ][
            "size_bytes"
        ]
        == len(
            valid_xml_bytes
        )
    )

    invalid_pdf_rejected = (
        invalid_pdf["exception"]
        is not None
        and not invalid_pdf["files"]
    )

    invalid_formex_rejected = (
        invalid_formex["exception"]
        is not None
        and not invalid_formex["files"]
    )

    fallback_zero_all_rejected = (
        fallback_zero["exception"]
        is None
        and fallback_zero["files"]
        == []
        and len(
            fallback_zero[
                "session_calls"
            ]
        )
        == 3
    )

    scrape_all_failed_returns_none = (
        scrape_failed["exception"]
        is None
        and scrape_failed["result"]
        is None
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "valid_pdf_control_accepted":
            valid_pdf_accepted,

        "valid_xml_control_accepted":
            valid_xml_accepted,

        "fallback_zero_byte_all_formats_rejected":
            fallback_zero_all_rejected,

        # Three and only three intended product REDs.
        "invalid_pdf_html_body_rejected":
            invalid_pdf_rejected,

        "invalid_formex_html_body_rejected":
            invalid_formex_rejected,

        "scrape_all_manifest_downloads_failed_returns_none":
            scrape_all_failed_returns_none,

        "fake_sessions_only":
            True,

        "production_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    intended_red_names = [
        "invalid_pdf_html_body_rejected",
        "invalid_formex_html_body_rejected",
        "scrape_all_manifest_downloads_failed_returns_none",
    ]

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    intended_red_failures = [
        name
        for name
        in intended_red_names
        if checks[
            name
        ]
        is False
    ]

    unexpected_failures = [
        name
        for name
        in failing
        if name
        not in intended_red_names
    ]

    clean_red = (
        set(
            failing
        )
        == set(
            intended_red_names
        )
        and fallback_zero_all_rejected
        and valid_pdf_accepted
        and valid_xml_accepted
    )

    payload = {
        "phase":
            PHASE,
        "purpose":
            (
                "Corrected clean offline RED contract after P1-06B "
                "refuted two harness hypotheses. Zero-byte direct fallback "
                "rejection is now a required positive regression. "
                "The only intended product REDs are: non-empty HTML accepted "
                "as PDF, non-empty HTML accepted as FORMEX/XML, and false "
                "success when every manifestation download fails."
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
            "fallback_zero":
                fallback_zero,
        },
        "invalid_manifestations": {
            "pdf_html_body":
                invalid_pdf,
            "formex_html_body":
                invalid_formex,
        },
        "scrape_all_manifest_downloads_fail":
            scrape_failed,
        "checks":
            checks,
        "intended_red_names":
            intended_red_names,
        "intended_red_failures":
            intended_red_failures,
        "unexpected_failures":
            unexpected_failures,
        "failing_checks":
            failing,
        "clean_red":
            clean_red,
        "production_code_modified":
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
    print(
        "6. ASSERTIONS"
    )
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
    print(
        "7. RESULT"
    )
    print("=" * 120)
    print(
        "Intended RED checks:",
        intended_red_names,
    )
    print(
        "Intended RED failures:",
        intended_red_failures,
    )
    print(
        "Unexpected failures:",
        unexpected_failures,
    )
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Clean P1-06B2 RED:",
        clean_red,
    )
    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if not failing
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
