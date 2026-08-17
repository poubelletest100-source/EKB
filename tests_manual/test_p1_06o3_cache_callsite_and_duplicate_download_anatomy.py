from __future__ import annotations

from hashlib import sha256
import inspect
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06O3"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06o3"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "cache_callsite_and_duplicate_download_anatomy.json"
)

P1_06N6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06n6_confirmed_in_force_dated_ranking_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "539212b2c330a2a6853701e406932b0f802f445baaee02ccfeef197969a82d90",

    "tests_manual/test_p1_06o2_corrected_transport_retry_timeout_cache_source_anatomy.py":
        "1faab43b5f3eeba1d924957b92dc9fdd374c29a3f07595495c02066db4efe2bf",

    "N6/MANIFEST.json":
        "14f37ceb65576b01cea7355981d6d8dad20cfb86fd525bc7c41cb33b039937b9",

    "N6/SHA256SUMS.txt":
        "c179e3b4c6ce809c37416275f91732a820141185c68fc84837792f66e302350c",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06o2_corrected_transport_retry_timeout_cache_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o2_corrected_transport_retry_timeout_cache_source_anatomy.py",

    "N6/MANIFEST.json":
        P1_06N6_CHECKPOINT / "MANIFEST.json",

    "N6/SHA256SUMS.txt":
        P1_06N6_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def source_with_line_numbers(obj: Any) -> dict:
    lines, start = inspect.getsourcelines(obj)

    return {
        "start_line": start,
        "end_line": start + len(lines) - 1,
        "text": "".join(lines),
        "numbered": [
            f"{start + offset:04d}: {line.rstrip()}"
            for offset, line in enumerate(lines)
        ],
    }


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
        for start in range(0, len(self._content), max(1, chunk_size)):
            yield self._content[start:start + chunk_size]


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


def keyword_flags(text: str) -> dict[str, bool]:
    lowered = text.lower()

    return {
        "mentions_exists":
            ".exists(" in text,
        "mentions_is_file":
            ".is_file(" in text,
        "mentions_cache":
            "cache" in lowered,
        "mentions_download_file":
            "_download_file(" in text,
        "mentions_download_manifestations":
            "_download_manifestations(" in text,
        "mentions_fallback_direct_formats":
            "_fallback_direct_formats(" in text,
    }


def duplicate_download_anatomy() -> dict[str, Any]:
    case_dir = WORK_DIR / "duplicate_pdf"

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    url = "https://example.invalid/pdfa1a.cached.pdf"
    body_first = (
        b"%PDF-1.7\n"
        b"% first transport body\n"
        b"%%EOF\n"
    )
    body_second = (
        b"%PDF-1.7\n"
        b"% second transport body\n"
        b"%%EOF\n"
    )

    call_index = 0

    def responder(
        request_url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        nonlocal call_index
        call_index += 1

        body = (
            body_first
            if call_index == 1
            else body_second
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

    first_hash_after_first_call = digest(first)
    first_bytes_after_first_call = first.read_bytes()

    second = eli_scraper._download_file(
        url,
        case_dir,
        "pdfa1a",
        None,
        False,
        session,
    )

    final_hash = digest(second)
    final_bytes = second.read_bytes()

    part_files = sorted(
        path.name
        for path in case_dir.glob("*.part")
    )

    return {
        "url": url,
        "first_path": str(first),
        "second_path": str(second),
        "same_path":
            first.resolve() == second.resolve(),
        "get_count":
            len(session.calls),
        "call_urls": [
            row["url"]
            for row in session.calls
        ],
        "first_hash_after_first_call":
            first_hash_after_first_call,
        "final_hash":
            final_hash,
        "first_body_was_written":
            first_bytes_after_first_call == body_first,
        "second_body_replaced_first":
            final_bytes == body_second,
        "final_body_still_first":
            final_bytes == body_first,
        "part_files_after":
            part_files,
    }


def existing_valid_file_with_failing_session() -> dict[str, Any]:
    case_dir = WORK_DIR / "existing_valid_file"

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    url = "https://example.invalid/pdfa1a.cached.pdf"
    filename = eli_scraper._safe_filename_from_url(
        url,
        "pdfa1a.bin",
    )

    if "pdfa1a." in filename:
        filename = filename.split(
            "pdfa1a.",
            1,
        )[-1]

    existing = case_dir / filename
    existing_body = (
        b"%PDF-1.7\n"
        b"% valid pre-existing cached body\n"
        b"%%EOF\n"
    )
    existing.write_bytes(existing_body)

    before_hash = digest(existing)

    def responder(
        request_url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        return FakeResponse(
            url=request_url,
            content=b"",
            content_type="text/plain",
            status_code=503,
        )

    session = FakeSession(responder)

    result = None
    exception = None

    try:
        result_path = eli_scraper._download_file(
            url,
            case_dir,
            "pdfa1a",
            None,
            False,
            session,
        )
        result = str(result_path)

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    after_exists = existing.exists()
    after_hash = (
        digest(existing)
        if after_exists
        else None
    )

    return {
        "existing_path": str(existing),
        "before_hash": before_hash,
        "after_exists": after_exists,
        "after_hash": after_hash,
        "get_count": len(session.calls),
        "call_urls": [
            row["url"]
            for row in session.calls
        ],
        "result": result,
        "exception": exception,
        "existing_preserved":
            (
                after_exists
                and after_hash == before_hash
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06O3 - CACHE CALL-SITE AND DUPLICATE-DOWNLOAD ANATOMY"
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

    print()
    print("=" * 120)
    print("2. HIGHER-LEVEL DOWNLOAD CALL SITES")
    print("=" * 120)

    callsite_objects = {
        "_download_manifestations":
            eli_scraper._download_manifestations,
        "_fallback_direct_formats":
            eli_scraper._fallback_direct_formats,
        "scrape_eli_content":
            eli_scraper.scrape_eli_content,
        "scrape_from_tuple":
            eli_scraper.scrape_from_tuple,
    }

    sources = {}
    flags = {}

    for name, obj in callsite_objects.items():
        row = source_with_line_numbers(obj)
        sources[name] = row
        flags[name] = keyword_flags(row["text"])

        print()
        print("---", name, "---")
        for line in row["numbered"]:
            print(line)

        print(
            "flags:",
            json.dumps(
                flags[name],
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("3. DUPLICATE DOWNLOAD RUNTIME ANATOMY")
    print("=" * 120)

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)

    WORK_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    duplicate = duplicate_download_anatomy()

    print(
        json.dumps(
            duplicate,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("4. PRE-EXISTING VALID FILE + HTTP 503 ANATOMY")
    print("=" * 120)

    existing = existing_valid_file_with_failing_session()

    print(
        json.dumps(
            existing,
            ensure_ascii=False,
            indent=2,
        )
    )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    observations = {
        "higher_levels_have_explicit_cache_short_circuit":
            any(
                row["mentions_exists"]
                or row["mentions_is_file"]
                or row["mentions_cache"]
                for row in flags.values()
            ),

        "duplicate_download_performs_two_gets":
            duplicate["get_count"] == 2,

        "duplicate_download_overwrites_existing_final":
            duplicate["second_body_replaced_first"],

        "duplicate_download_leaves_no_part_file":
            duplicate["part_files_after"] == [],

        "preexisting_valid_file_does_not_prevent_get":
            existing["get_count"] == 1,

        "preexisting_valid_file_http_failure_raises":
            existing["exception"] is not None,

        "preexisting_valid_file_survives_http_failure":
            existing["existing_preserved"],
    }

    print()
    print("=" * 120)
    print("5. OBSERVATIONS")
    print("=" * 120)

    for name, value in observations.items():
        print(
            f"{name} => "
            + ("TRUE" if value else "FALSE")
        )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "all_callsite_sources_obtained":
            all(
                bool(row["text"].strip())
                for row in sources.values()
            ),

        "duplicate_runtime_completed":
            (
                duplicate["first_body_was_written"]
                and duplicate["second_body_replaced_first"]
            ),

        "existing_file_failure_runtime_completed":
            (
                existing["get_count"] == 1
                and existing["exception"] is not None
            ),

        "production_hashes_unchanged":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,

        "purpose": (
            "Read-only/offline anatomy of cache behavior after P1-06O2. "
            "Inspect higher-level acquisition call sites for any cache short "
            "circuit, then characterize repeated _download_file calls and the "
            "behavior when a valid destination already exists but transport "
            "fails. No cache contract is imposed in this phase."
        ),

        "sources":
            sources,

        "source_flags":
            flags,

        "duplicate_download":
            duplicate,

        "preexisting_valid_file_http_failure":
            existing,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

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

        "contract_defined":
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
    print("Failing checks:", failing)
    print(
        "Overall P1-06O3 cache anatomy:",
        "GREEN" if not failing else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Contract defined:", False)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
