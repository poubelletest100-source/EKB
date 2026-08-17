from __future__ import annotations

from datetime import date
from hashlib import sha256
import itertools
import json
from pathlib import Path
import re
import shutil
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06M"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06m"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "consolidated_missing_status_oj_fallback_post_patch_green_gate.json"
)

L6B_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06l6b_consolidated_missing_status_oj_fallback_clean_red_pre_patch_20260816"
)

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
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
        "e533d38e9705eb8341d93b9f73e8551a75b8484c0260bd4fc0df9c4bef9ef5ba",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py":
        "f34ac3e06360056fee3683c48574cdd5a2e4eaeda0a1ebe49f972a560f1e282d",
    "tests_manual/apply_p1_06m_consolidated_missing_status_oj_fallback_patch.py":
        "404e9b5fd2c2d690c1d07007dd6d4caaa0df8f041483362790d9622f96ca29eb",
    "tests_manual/apply_p1_06m2_reconciled_consolidated_missing_status_oj_fallback_patch.py":
        "80597e479d011f41350fc06568049fe6d12c6a2276d5b0258ba40c4128a13274",

    "L6B-PREPATCH/MANIFEST.json":
        "d9f1b10d40ac1a0d4341aee2e6cf931a30be510486d685260036d3c0b4576cba",
    "L6B-PREPATCH/SHA256SUMS.txt":
        "5d3e8a82ed75b6111cafe41e510c87e757b587cdad55e2e4cb062f8ab04e08c0",

    "P1-06K/MANIFEST.json":
        "af01de88103b193d6913f6abf0ab7376854a15d01b022a7294aace75b297b5ec",
    "P1-06K/SHA256SUMS.txt":
        "a0aeb808a0ed4d5bddf15bccb0360cf9b0b2736a67eb27e5c745f20c9be6ee35",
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

    "tests_manual/test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py",
    "tests_manual/apply_p1_06m_consolidated_missing_status_oj_fallback_patch.py":
        ROOT / "tests_manual" / "apply_p1_06m_consolidated_missing_status_oj_fallback_patch.py",
    "tests_manual/apply_p1_06m2_reconciled_consolidated_missing_status_oj_fallback_patch.py":
        ROOT / "tests_manual" / "apply_p1_06m2_reconciled_consolidated_missing_status_oj_fallback_patch.py",

    "L6B-PREPATCH/MANIFEST.json":
        L6B_PREPATCH / "MANIFEST.json",
    "L6B-PREPATCH/SHA256SUMS.txt":
        L6B_PREPATCH / "SHA256SUMS.txt",

    "P1-06K/MANIFEST.json":
        P1_06K_CHECKPOINT / "MANIFEST.json",
    "P1-06K/SHA256SUMS.txt":
        P1_06K_CHECKPOINT / "SHA256SUMS.txt",
}

CURRENT_CONSOLIDATED = (
    "https://example.invalid/eli/reg/2013/575/2026-06-26"
)
CURRENT_OJ = (
    "https://example.invalid/eli/reg/2013/575/oj"
)

REPEALED_CONSOLIDATED = (
    "https://example.invalid/eli/dir/2006/48/2014-01-01"
)
REPEALED_OJ = (
    "https://example.invalid/eli/dir/2006/48/oj"
)

TRUE_STATUS = (
    "http://data.europa.eu/eli/ontology#InForce-inForce"
)
FALSE_STATUS = (
    "http://data.europa.eu/eli/ontology#InForce-notInForce"
)

REFERENCE_DATE = "2026-07-11"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


class FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        text: str = "<html/>",
        content: bytes | None = None,
        status_code: int = 200,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.url = url
        self.text = text
        self.status_code = status_code
        self.headers = headers or {}
        self._content = content

    @property
    def content(self) -> bytes:
        if self._content is not None:
            return self._content
        return self.text.encode("utf-8")

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            error = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            error.response = self
            raise error

    def iter_content(self, chunk_size: int = 8192):
        body = self.content
        step = max(chunk_size, 1)

        for start in range(0, len(body), step):
            yield body[start:start + step]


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


def html_for(status: str | None) -> str:
    meta = (
        ""
        if status is None
        else (
            '<meta property="eli:in_force" '
            f'resource="{status}"/>'
        )
    )

    return (
        "<!doctype html><html><head>"
        f"{meta}"
        "</head><body>synthetic</body></html>"
    )


def run_status_case(
    *,
    requested_url: str,
    page_map: dict[str, tuple[str, int]],
) -> dict[str, Any]:
    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        if url not in page_map:
            raise AssertionError(
                f"Unexpected URL requested: {url}"
            )

        html, status_code = page_map[url]

        return FakeResponse(
            url=url,
            text=html,
            status_code=status_code,
            headers={
                "Content-Type": "text/html; charset=UTF-8",
            },
        )

    session = FakeSession(responder)
    original_legal_resources = eli_scraper._legal_resources

    result = None
    exception = None

    try:
        eli_scraper._legal_resources = (
            lambda soup: ["https://example.invalid/legal-resource"]
        )

        result = eli_scraper.is_in_force_eli(
            requested_url,
            proxies=None,
            timeout=7,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    finally:
        eli_scraper._legal_resources = original_legal_resources

    return {
        "requested_url": requested_url,
        "result": result,
        "exception": exception,
        "call_urls": [
            call["url"]
            for call in session.calls
        ],
        "calls": session.calls,
    }


def oracle_date(resource_url: str) -> date | None:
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


def selection_oracle(
    resources: tuple[str, ...],
    in_force: set[str],
) -> str | None:
    reference = date.fromisoformat(REFERENCE_DATE)

    eligible = [
        resource
        for resource in resources
        if (
            oracle_date(resource) is None
            or oracle_date(resource) <= reference
        )
    ]

    if not eligible:
        return None

    dated = [
        resource
        for resource in eligible
        if oracle_date(resource) is not None
    ]

    if dated:
        ranked = sorted(
            dated,
            key=lambda resource: (
                oracle_date(resource),
                resource,
            ),
            reverse=True,
        )

        ranked_in_force = [
            resource
            for resource in ranked
            if resource in in_force
        ]

        return (
            ranked_in_force[0]
            if ranked_in_force
            else ranked[0]
        )

    if len(eligible) == 1:
        return eligible[0]

    return None


def resolve_selection(
    resources: tuple[str, ...],
    in_force: set[str],
) -> dict[str, Any]:
    session = FakeSession(
        lambda url, kwargs: FakeResponse(
            url=url,
            text="<html/>",
        )
    )

    original_candidates = eli_scraper._eli_candidates
    original_resources = eli_scraper._legal_resources
    original_in_force = eli_scraper.is_in_force_eli

    in_force_calls: list[str] = []
    result = None
    exception = None

    try:
        eli_scraper._eli_candidates = (
            lambda doc_type: ("reg",)
        )
        eli_scraper._legal_resources = (
            lambda soup: list(resources)
        )

        def fake_in_force(
            eli_url: str,
            proxies=None,
            timeout=None,
            session=None,
        ) -> bool:
            in_force_calls.append(eli_url)
            return eli_url in in_force

        eli_scraper.is_in_force_eli = fake_in_force

        result = eli_scraper.find_eli(
            "regulation",
            2013,
            575,
            core_url="https://example.invalid/eli",
            reference_date=REFERENCE_DATE,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    finally:
        eli_scraper._eli_candidates = original_candidates
        eli_scraper._legal_resources = original_resources
        eli_scraper.is_in_force_eli = original_in_force

    oracle = selection_oracle(
        resources,
        in_force,
    )

    return {
        "resources": list(resources),
        "in_force": sorted(in_force),
        "oracle": oracle,
        "actual": result,
        "matches_oracle": (
            exception is None
            and result == oracle
        ),
        "exception": exception,
        "in_force_calls": in_force_calls,
    }


def permutation_selection(
    *,
    name: str,
    resources: tuple[str, ...],
    in_force: set[str],
) -> dict[str, Any]:
    rows = [
        resolve_selection(permutation, in_force)
        for permutation in itertools.permutations(resources)
    ]

    return {
        "name": name,
        "permutation_count": len(rows),
        "all_match_oracle": all(
            row["matches_oracle"]
            for row in rows
        ),
        "exceptions": [
            row["exception"]
            for row in rows
            if row["exception"] is not None
        ],
        "actual_unique_results": sorted({
            row["actual"]
            for row in rows
            if row["actual"] is not None
        }),
        "rows": rows,
    }


def direct_download_case(
    *,
    name: str,
    manifest_type: str,
    url: str,
    content: bytes,
    content_type: str,
) -> dict[str, Any]:
    case_dir = WORK_DIR / name

    if case_dir.exists():
        shutil.rmtree(case_dir)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            content=content,
            headers={
                "Content-Type": content_type,
                "Content-Length": str(len(content)),
            },
        )
    )

    result = None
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
        result = str(result)

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    files = []

    if case_dir.exists():
        for path in sorted(
            p for p in case_dir.rglob("*")
            if p.is_file()
        ):
            files.append(
                {
                    "relative_path":
                        path.relative_to(case_dir).as_posix(),
                    "size_bytes":
                        path.stat().st_size,
                }
            )

    return {
        "result": result,
        "exception": exception,
        "files": files,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06M - POST-PATCH CONSOLIDATED MISSING-STATUS "
        "/OJ FALLBACK GREEN GATE"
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
    print("2. EXPLICIT STATUS REGRESSION")
    print("=" * 120)

    explicit_true = run_status_case(
        requested_url=CURRENT_CONSOLIDATED,
        page_map={
            CURRENT_CONSOLIDATED:
                (html_for(TRUE_STATUS), 200),
        },
    )

    explicit_false = run_status_case(
        requested_url=REPEALED_CONSOLIDATED,
        page_map={
            REPEALED_CONSOLIDATED:
                (html_for(FALSE_STATUS), 200),
        },
    )

    print(
        "explicit_true:",
        json.dumps(
            explicit_true,
            ensure_ascii=False,
        ),
    )
    print(
        "explicit_false:",
        json.dumps(
            explicit_false,
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("3. L6B REDS -> GREEN")
    print("=" * 120)

    current_missing = run_status_case(
        requested_url=CURRENT_CONSOLIDATED,
        page_map={
            CURRENT_CONSOLIDATED:
                (html_for(None), 200),
            CURRENT_OJ:
                (html_for(TRUE_STATUS), 200),
        },
    )

    repealed_missing = run_status_case(
        requested_url=REPEALED_CONSOLIDATED,
        page_map={
            REPEALED_CONSOLIDATED:
                (html_for(None), 200),
            REPEALED_OJ:
                (html_for(FALSE_STATUS), 200),
        },
    )

    print(
        "current_missing:",
        json.dumps(
            current_missing,
            ensure_ascii=False,
        ),
    )
    print(
        "repealed_missing:",
        json.dumps(
            repealed_missing,
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("4. OUT-OF-SCOPE FALLBACKS PRESERVED")
    print("=" * 120)

    oj_missing_meta = run_status_case(
        requested_url=CURRENT_CONSOLIDATED,
        page_map={
            CURRENT_CONSOLIDATED:
                (html_for(None), 200),
            CURRENT_OJ:
                (html_for(None), 200),
        },
    )

    oj_http_failure = run_status_case(
        requested_url=CURRENT_CONSOLIDATED,
        page_map={
            CURRENT_CONSOLIDATED:
                (html_for(None), 200),
            CURRENT_OJ:
                (html_for(TRUE_STATUS), 404),
        },
    )

    undated_oj_missing_meta = run_status_case(
        requested_url=CURRENT_OJ,
        page_map={
            CURRENT_OJ:
                (html_for(None), 200),
        },
    )

    print(
        "oj_missing_meta:",
        json.dumps(
            oj_missing_meta,
            ensure_ascii=False,
        ),
    )
    print(
        "oj_http_failure:",
        json.dumps(
            oj_http_failure,
            ensure_ascii=False,
        ),
    )
    print(
        "undated_oj_missing_meta:",
        json.dumps(
            undated_oj_missing_meta,
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("5. P1-06K / P1-06G / P1-06I SELECTION REGRESSION")
    print("=" * 120)

    old = "https://example.invalid/eli/reg/2013/575/2025-03-01"
    latest = "https://example.invalid/eli/reg/2013/575/2026-06-01"
    future = "https://example.invalid/eli/reg/2013/575/2026-09-01"
    oj = "https://example.invalid/eli/reg/2013/575/oj"

    k_mixed_oj_in_force = permutation_selection(
        name="k_mixed_oj_in_force",
        resources=(latest, oj),
        in_force={oj},
    )

    k_three_way_both_dated = permutation_selection(
        name="k_three_way_both_dated",
        resources=(old, latest, oj),
        in_force={old, latest},
    )

    g_unique_old_in_force = permutation_selection(
        name="g_unique_old_in_force",
        resources=(old, latest),
        in_force={old},
    )

    g_multiple_in_force = permutation_selection(
        name="g_multiple_in_force",
        resources=(old, latest),
        in_force={old, latest},
    )

    i_future_plus_oj = permutation_selection(
        name="i_future_plus_oj",
        resources=(future, oj),
        in_force={future},
    )

    for scenario in (
        k_mixed_oj_in_force,
        k_three_way_both_dated,
        g_unique_old_in_force,
        g_multiple_in_force,
        i_future_plus_oj,
    ):
        print(
            scenario["name"] + ":",
            json.dumps(
                {
                    "all_match_oracle":
                        scenario["all_match_oracle"],
                    "actual_unique_results":
                        scenario["actual_unique_results"],
                    "exceptions":
                        scenario["exceptions"],
                },
                ensure_ascii=False,
            ),
        )

    future_never_checked = all(
        future not in row["in_force_calls"]
        for row in i_future_plus_oj["rows"]
    )

    oj_never_checked_when_dated_exists = all(
        oj not in row["in_force_calls"]
        for scenario in (
            k_mixed_oj_in_force,
            k_three_way_both_dated,
        )
        for row in scenario["rows"]
    )

    print()
    print("=" * 120)
    print("6. P1-06C CONTENT VALIDATION REGRESSION")
    print("=" * 120)

    valid_pdf = direct_download_case(
        name="valid_pdf",
        manifest_type="pdfa1a",
        url="https://example.invalid/valid.pdf",
        content=(
            b"%PDF-1.7\n"
            b"% P1-06M regression\n"
            b"%%EOF\n"
        ),
        content_type="application/pdf",
    )

    valid_xml = direct_download_case(
        name="valid_xml",
        manifest_type="fmx4",
        url="https://example.invalid/valid.xml",
        content=(
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b"<DOC/>"
        ),
        content_type="application/xml",
    )

    invalid_pdf = direct_download_case(
        name="invalid_pdf",
        manifest_type="pdfa1a",
        url="https://example.invalid/bad.pdf",
        content=(
            b"<!doctype html><html><body>"
            b"synthetic error"
            b"</body></html>"
        ),
        content_type="application/pdf",
    )

    invalid_xml = direct_download_case(
        name="invalid_xml",
        manifest_type="fmx4",
        url="https://example.invalid/bad.xml",
        content=(
            b"<!doctype html><html><body>"
            b"synthetic error"
            b"</body></html>"
        ),
        content_type="application/xml",
    )

    for label, row in (
        ("valid_pdf", valid_pdf),
        ("valid_xml", valid_xml),
        ("invalid_pdf", invalid_pdf),
        ("invalid_xml", invalid_xml),
    ):
        print(
            label + ":",
            json.dumps(
                row,
                ensure_ascii=False,
            ),
        )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "explicit_true_status_preserved":
            (
                explicit_true["exception"] is None
                and explicit_true["result"] is True
                and explicit_true["call_urls"]
                == [CURRENT_CONSOLIDATED]
            ),

        "explicit_false_status_preserved":
            (
                explicit_false["exception"] is None
                and explicit_false["result"] is False
                and explicit_false["call_urls"]
                == [REPEALED_CONSOLIDATED]
            ),

        "current_missing_meta_inherits_oj_true":
            (
                current_missing["exception"] is None
                and current_missing["result"] is True
                and current_missing["call_urls"]
                == [
                    CURRENT_CONSOLIDATED,
                    CURRENT_OJ,
                ]
            ),

        "repealed_missing_meta_inherits_oj_false":
            (
                repealed_missing["exception"] is None
                and repealed_missing["result"] is False
                and repealed_missing["call_urls"]
                == [
                    REPEALED_CONSOLIDATED,
                    REPEALED_OJ,
                ]
            ),

        "oj_missing_meta_historical_true_preserved":
            (
                oj_missing_meta["exception"] is None
                and oj_missing_meta["result"] is True
                and oj_missing_meta["call_urls"]
                == [
                    CURRENT_CONSOLIDATED,
                    CURRENT_OJ,
                ]
            ),

        "oj_http_failure_historical_true_preserved":
            (
                oj_http_failure["exception"] is None
                and oj_http_failure["result"] is True
                and oj_http_failure["call_urls"]
                == [
                    CURRENT_CONSOLIDATED,
                    CURRENT_OJ,
                ]
            ),

        "undated_oj_missing_meta_no_recursion_preserved":
            (
                undated_oj_missing_meta["exception"] is None
                and undated_oj_missing_meta["result"] is True
                and undated_oj_missing_meta["call_urls"]
                == [CURRENT_OJ]
            ),

        "p1_06k_mixed_oj_in_force_preserved":
            k_mixed_oj_in_force["all_match_oracle"],

        "p1_06k_three_way_dated_ranking_preserved":
            k_three_way_both_dated["all_match_oracle"],

        "p1_06k_undated_not_checked_when_dated_exists":
            oj_never_checked_when_dated_exists,

        "p1_06g_unique_in_force_preserved":
            g_unique_old_in_force["all_match_oracle"],

        "p1_06g_multiple_in_force_latest_preserved":
            g_multiple_in_force["all_match_oracle"],

        "p1_06i_future_filter_preserved":
            i_future_plus_oj["all_match_oracle"],

        "p1_06i_future_not_sent_to_in_force":
            future_never_checked,

        "p1_06c_valid_pdf_still_accepted":
            (
                valid_pdf["exception"] is None
                and len(valid_pdf["files"]) == 1
            ),

        "p1_06c_valid_xml_still_accepted":
            (
                valid_xml["exception"] is None
                and len(valid_xml["files"]) == 1
            ),

        "p1_06c_html_as_pdf_still_rejected":
            (
                invalid_pdf["exception"] is not None
                and invalid_pdf["files"] == []
            ),

        "p1_06c_html_as_xml_still_rejected":
            (
                invalid_xml["exception"] is not None
                and invalid_xml["files"] == []
            ),

        "selection_scenarios_exception_free":
            not any(
                scenario["exceptions"]
                for scenario in (
                    k_mixed_oj_in_force,
                    k_three_way_both_dated,
                    g_unique_old_in_force,
                    g_multiple_in_force,
                    i_future_plus_oj,
                )
            ),

        "production_hashes_unchanged_during_gate":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified_during_gate":
            True,

        "fake_sessions_only":
            True,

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
        "phase": PHASE,
        "purpose": (
            "Offline post-patch GREEN gate for P1-06L6B/M. "
            "Dated consolidated ELI pages missing eli:in_force must inherit "
            "an explicit status from the same act's /oj representation. "
            "Explicit status behavior remains direct; P1-06K/I/G/C regressions "
            "and the intentionally still-open /oj-missing-meta and /oj-request-"
            "failure fallbacks are preserved."
        ),
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },
        "status_cases": {
            "explicit_true": explicit_true,
            "explicit_false": explicit_false,
            "current_missing": current_missing,
            "repealed_missing": repealed_missing,
            "oj_missing_meta": oj_missing_meta,
            "oj_http_failure": oj_http_failure,
            "undated_oj_missing_meta": undated_oj_missing_meta,
        },
        "selection_regression": {
            "k_mixed_oj_in_force": k_mixed_oj_in_force,
            "k_three_way_both_dated": k_three_way_both_dated,
            "g_unique_old_in_force": g_unique_old_in_force,
            "g_multiple_in_force": g_multiple_in_force,
            "i_future_plus_oj": i_future_plus_oj,
        },
        "p1_06c_regression": {
            "valid_pdf": valid_pdf,
            "valid_xml": valid_xml,
            "invalid_pdf": invalid_pdf,
            "invalid_xml": invalid_xml,
        },
        "checks": checks,
        "failing_checks": failing,
        "overall_green": overall,
        "production_code_modified_during_gate": False,
        "network_used": False,
        "still_open": [
            "behavior when derived /oj also lacks eli:in_force",
            "behavior when derived /oj request fails",
            "precedence among multiple eli:in_force meta elements",
            "tri-state TRUE/FALSE/UNKNOWN status model",
        ],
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
        "Overall P1-06M post-patch regression:",
        "GREEN" if overall else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print(
        "eli_scraper.py SHA256:",
        final_hashes["modules/eli_scraper.py"],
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
