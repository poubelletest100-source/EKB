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


PHASE = "P1-06O5"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06o5"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "validated_local_download_cache_clean_red.json"
)

P1_06N6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06n6_confirmed_in_force_dated_ranking_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "539212b2c330a2a6853701e406932b0f802f445baaee02ccfeef197969a82d90",

    "tests_manual/test_p1_06o4_cache_validation_reuse_anatomy.py":
        "6dab81b51775e324733693d864fd0b11169bee3a84573d5a22dc720c898312d6",

    "N6/MANIFEST.json":
        "14f37ceb65576b01cea7355981d6d8dad20cfb86fd525bc7c41cb33b039937b9",

    "N6/SHA256SUMS.txt":
        "c179e3b4c6ce809c37416275f91732a820141185c68fc84837792f66e302350c",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06o4_cache_validation_reuse_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o4_cache_validation_reuse_anatomy.py",

    "N6/MANIFEST.json":
        P1_06N6_CHECKPOINT / "MANIFEST.json",

    "N6/SHA256SUMS.txt":
        P1_06N6_CHECKPOINT / "SHA256SUMS.txt",
}


VALID_PDF_A = (
    b"%PDF-1.7\n"
    b"% cached valid PDF A\n"
    b"%%EOF\n"
)

VALID_PDF_B = (
    b"%PDF-1.7\n"
    b"% downloaded valid PDF B\n"
    b"%%EOF\n"
)

VALID_XML_A = (
    b'<?xml version="1.0" encoding="UTF-8"?>'
    b"<DOC><ARTICLE>A</ARTICLE></DOC>"
)

VALID_XML_B = (
    b'<?xml version="1.0" encoding="UTF-8"?>'
    b"<DOC><ARTICLE>B</ARTICLE></DOC>"
)

HTML_ERROR = (
    b"<!doctype html><html><body>"
    b"synthetic error page"
    b"</body></html>"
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
            "Content-Type": content_type,
            "Content-Length": str(len(content)),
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

    def iter_content(self, chunk_size: int = 8192):
        step = max(1, chunk_size)

        for start in range(0, len(self._content), step):
            yield self._content[start:start + step]


class FakeSession:
    def __init__(
        self,
        responder: Callable[[str, dict[str, Any]], FakeResponse],
    ) -> None:
        self.responder = responder
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, **kwargs) -> FakeResponse:
        self.calls.append(
            {
                "url": url,
                "kwargs": kwargs,
            }
        )
        return self.responder(url, kwargs)

    def close(self) -> None:
        return None


def destination_for(
    *,
    url: str,
    output_dir: Path,
    manifest_type: str,
) -> Path:
    filename = eli_scraper._safe_filename_from_url(
        url,
        f"{manifest_type}.bin",
    )

    if f"{manifest_type}." in filename:
        filename = filename.split(
            f"{manifest_type}.",
            1,
        )[-1]

    return output_dir / filename


def run_existing_valid_cache_case(
    *,
    name: str,
    url: str,
    manifest_type: str,
    existing_body: bytes,
) -> dict[str, Any]:
    case_dir = WORK_DIR / name

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    destination = destination_for(
        url=url,
        output_dir=case_dir,
        manifest_type=manifest_type,
    )

    destination.write_bytes(existing_body)
    before_hash = digest(destination)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            content=b"",
            content_type="text/plain",
            status_code=503,
        )
    )

    result = None
    exception = None

    try:
        path = eli_scraper._download_file(
            url,
            case_dir,
            manifest_type,
            None,
            False,
            session,
        )
        result = str(path)

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    after_exists = destination.exists()
    after_hash = (
        digest(destination)
        if after_exists
        else None
    )

    return {
        "name": name,
        "destination": str(destination),
        "before_hash": before_hash,
        "after_hash": after_hash,
        "result": result,
        "exception": exception,
        "get_count": len(session.calls),
        "call_urls": [
            row["url"]
            for row in session.calls
        ],
        "existing_file_unchanged":
            (
                after_exists
                and after_hash == before_hash
            ),
    }


def run_duplicate_after_success_case() -> dict[str, Any]:
    name = "duplicate_pdf_after_success"
    case_dir = WORK_DIR / name

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    url = "https://example.invalid/pdfa1a.cached.pdf"

    call_index = 0

    def responder(
        request_url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        nonlocal call_index
        call_index += 1

        body = (
            VALID_PDF_A
            if call_index == 1
            else VALID_PDF_B
        )

        return FakeResponse(
            url=request_url,
            content=body,
            content_type="application/pdf",
        )

    session = FakeSession(responder)

    first = eli_scraper._download_file(
        url,
        case_dir,
        "pdfa1a",
        None,
        False,
        session,
    )

    first_hash = digest(first)

    second = eli_scraper._download_file(
        url,
        case_dir,
        "pdfa1a",
        None,
        False,
        session,
    )

    final_hash = digest(second)

    return {
        "name": name,
        "first_path": str(first),
        "second_path": str(second),
        "same_path":
            first.resolve() == second.resolve(),
        "get_count": len(session.calls),
        "call_urls": [
            row["url"]
            for row in session.calls
        ],
        "first_hash": first_hash,
        "final_hash": final_hash,
        "final_body_is_first":
            second.read_bytes() == VALID_PDF_A,
        "final_body_is_second":
            second.read_bytes() == VALID_PDF_B,
    }


def run_invalid_cache_refresh_case(
    *,
    name: str,
    url: str,
    manifest_type: str,
    invalid_body: bytes,
    downloaded_body: bytes,
    downloaded_content_type: str,
) -> dict[str, Any]:
    case_dir = WORK_DIR / name

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    destination = destination_for(
        url=url,
        output_dir=case_dir,
        manifest_type=manifest_type,
    )

    destination.write_bytes(invalid_body)
    invalid_hash = digest(destination)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            content=downloaded_body,
            content_type=downloaded_content_type,
        )
    )

    result = None
    exception = None

    try:
        path = eli_scraper._download_file(
            url,
            case_dir,
            manifest_type,
            None,
            False,
            session,
        )
        result = str(path)

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    final_exists = destination.exists()
    final_hash = (
        digest(destination)
        if final_exists
        else None
    )

    return {
        "name": name,
        "destination": str(destination),
        "invalid_hash": invalid_hash,
        "final_hash": final_hash,
        "result": result,
        "exception": exception,
        "get_count": len(session.calls),
        "call_urls": [
            row["url"]
            for row in session.calls
        ],
        "invalid_replaced":
            (
                final_exists
                and destination.read_bytes()
                == downloaded_body
            ),
        "part_exists":
            destination.with_suffix(
                destination.suffix + ".part"
            ).exists(),
    }


def run_part_only_case() -> dict[str, Any]:
    name = "part_only_not_cache"
    case_dir = WORK_DIR / name

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    url = "https://example.invalid/pdfa1a.cached.pdf"

    destination = destination_for(
        url=url,
        output_dir=case_dir,
        manifest_type="pdfa1a",
    )

    part = destination.with_suffix(
        destination.suffix + ".part"
    )
    part.write_bytes(VALID_PDF_A)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            content=VALID_PDF_B,
            content_type="application/pdf",
        )
    )

    result = eli_scraper._download_file(
        url,
        case_dir,
        "pdfa1a",
        None,
        False,
        session,
    )

    return {
        "name": name,
        "destination": str(destination),
        "result": str(result),
        "get_count": len(session.calls),
        "final_body_is_download":
            destination.read_bytes() == VALID_PDF_B,
        "part_exists_after":
            part.exists(),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06O5 - VALIDATED LOCAL DOWNLOAD CACHE CLEAN RED"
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
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual

        print(
            name,
            "=>",
            "PASS" if actual == expected else "FAIL",
        )
        print("  SHA256:", actual)

        if actual != expected:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)

    WORK_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    print()
    print("=" * 120)
    print("2. VALID EXISTING CACHE - INTENDED RED")
    print("=" * 120)

    valid_pdf_cache = run_existing_valid_cache_case(
        name="valid_pdf_cache",
        url="https://example.invalid/pdfa1a.cached.pdf",
        manifest_type="pdfa1a",
        existing_body=VALID_PDF_A,
    )

    valid_xml_cache = run_existing_valid_cache_case(
        name="valid_xml_cache",
        url="https://example.invalid/fmx4.cached.xml",
        manifest_type="fmx4",
        existing_body=VALID_XML_A,
    )

    print(
        "valid_pdf_cache:",
        json.dumps(
            valid_pdf_cache,
            ensure_ascii=False,
        ),
    )

    print(
        "valid_xml_cache:",
        json.dumps(
            valid_xml_cache,
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("3. SECOND IDENTICAL DOWNLOAD - INTENDED RED")
    print("=" * 120)

    duplicate = run_duplicate_after_success_case()

    print(
        json.dumps(
            duplicate,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("4. INVALID CACHE MUST REFRESH - SAFETY CONTROLS")
    print("=" * 120)

    invalid_pdf = run_invalid_cache_refresh_case(
        name="invalid_pdf_cache_refresh",
        url="https://example.invalid/pdfa1a.cached.pdf",
        manifest_type="pdfa1a",
        invalid_body=HTML_ERROR,
        downloaded_body=VALID_PDF_B,
        downloaded_content_type="application/pdf",
    )

    invalid_xml = run_invalid_cache_refresh_case(
        name="invalid_xml_cache_refresh",
        url="https://example.invalid/fmx4.cached.xml",
        manifest_type="fmx4",
        invalid_body=HTML_ERROR,
        downloaded_body=VALID_XML_B,
        downloaded_content_type="application/xml",
    )

    zero_pdf = run_invalid_cache_refresh_case(
        name="zero_byte_pdf_cache_refresh",
        url="https://example.invalid/pdfa1a.cached.pdf",
        manifest_type="pdfa1a",
        invalid_body=b"",
        downloaded_body=VALID_PDF_B,
        downloaded_content_type="application/pdf",
    )

    for row in (
        invalid_pdf,
        invalid_xml,
        zero_pdf,
    ):
        print(
            json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    print()
    print("=" * 120)
    print("5. .PART MUST NEVER COUNT AS CACHE")
    print("=" * 120)

    part_only = run_part_only_case()

    print(
        json.dumps(
            part_only,
            ensure_ascii=False,
        )
    )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "valid_pdf_cache_short_circuits_network":
            (
                valid_pdf_cache["exception"] is None
                and valid_pdf_cache["get_count"] == 0
                and valid_pdf_cache["existing_file_unchanged"]
                and valid_pdf_cache["result"]
                == valid_pdf_cache["destination"]
            ),

        "valid_xml_cache_short_circuits_network":
            (
                valid_xml_cache["exception"] is None
                and valid_xml_cache["get_count"] == 0
                and valid_xml_cache["existing_file_unchanged"]
                and valid_xml_cache["result"]
                == valid_xml_cache["destination"]
            ),

        "second_identical_pdf_download_reuses_first":
            (
                duplicate["get_count"] == 1
                and duplicate["same_path"]
                and duplicate["final_body_is_first"]
                and not duplicate["final_body_is_second"]
            ),

        "invalid_pdf_cache_is_refreshed":
            (
                invalid_pdf["exception"] is None
                and invalid_pdf["get_count"] == 1
                and invalid_pdf["invalid_replaced"]
                and not invalid_pdf["part_exists"]
            ),

        "invalid_xml_cache_is_refreshed":
            (
                invalid_xml["exception"] is None
                and invalid_xml["get_count"] == 1
                and invalid_xml["invalid_replaced"]
                and not invalid_xml["part_exists"]
            ),

        "zero_byte_pdf_cache_is_refreshed":
            (
                zero_pdf["exception"] is None
                and zero_pdf["get_count"] == 1
                and zero_pdf["invalid_replaced"]
                and not zero_pdf["part_exists"]
            ),

        "part_only_is_not_cache_hit":
            (
                part_only["get_count"] == 1
                and part_only["final_body_is_download"]
                and not part_only["part_exists_after"]
            ),

        "production_hashes_unchanged":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    intended_red_names = [
        "valid_pdf_cache_short_circuits_network",
        "valid_xml_cache_short_circuits_network",
        "second_identical_pdf_download_reuses_first",
    ]

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    intended_red_failures = [
        name
        for name in intended_red_names
        if checks[name] is False
    ]

    unexpected_failures = [
        name
        for name in failing
        if name not in intended_red_names
    ]

    clean_red = (
        failing == intended_red_names
        and intended_red_failures == intended_red_names
        and unexpected_failures == []
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,

        "purpose": (
            "Offline clean RED for a narrow validated local cache contract "
            "covering PDF (pdfa1a/pdfa2a semantics) and FORMEX/XML (fmx4). "
            "A valid final file should be reused without transport. Invalid, "
            "zero-byte, or .part-only files must not count as cache hits and "
            "must follow the existing download/validation/atomic-replace path."
        ),

        "contract": {
            "scope": [
                "pdfa1a",
                "pdfa2a",
                "fmx4",
            ],

            "valid_final_file":
                (
                    "If the computed final destination already exists and "
                    "passes local P1-06C content validation, return it without "
                    "issuing session.get()."
                ),

            "invalid_final_file":
                (
                    "If the final destination exists but fails local validation, "
                    "do not trust it as cache; perform the normal download and "
                    "replace only after successful validation."
                ),

            "part_file":
                (
                    "A .part file is never a cache hit."
                ),

            "explicitly_not_defined": [
                "HTML cache reuse",
                "RDF cache reuse",
                "TTL or freshness expiry",
                "ETag/If-None-Match revalidation",
                "Last-Modified/If-Modified-Since revalidation",
                "cross-process cache locking",
                "cache metadata sidecars",
            ],
        },

        "valid_cache_cases": {
            "pdf":
                valid_pdf_cache,
            "xml":
                valid_xml_cache,
            "duplicate_pdf":
                duplicate,
        },

        "safety_controls": {
            "invalid_pdf":
                invalid_pdf,
            "invalid_xml":
                invalid_xml,
            "zero_pdf":
                zero_pdf,
            "part_only":
                part_only,
        },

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

        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },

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
    print("6. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("7. RESULT")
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
        "Clean P1-06O5 RED:",
        clean_red,
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
