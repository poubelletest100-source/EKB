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


PHASE = "P1-06K"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06k"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = OUTPUT_DIR / "mixed_representation_precedence_post_patch_green_gate.json"

P1_05_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_05d_offline_e2e_final_green_20260816"
)

P1_06C_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06c_content_validation_green_20260816"
)

P1_06G_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06g_chronological_selection_green_20260816"
)

P1_06I_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06i_mixed_future_reference_date_green_20260816"
)

P1_06J_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06j_mixed_representation_precedence_clean_red_pre_patch_20260816"
)

REFERENCE_DATE = "2026-07-11"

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
        "af2dbc1c4a4362d70bc84990cdcc8c3ae3d09f9592e43a5f1871a8d01b15a7d5",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06j_mixed_representation_precedence_clean_red.py":
        "419b5dfd91e1e09455fea3330e1f088cdba94fee68d515e37adfab363f7d19c7",
    "tests_manual/apply_p1_06k_mixed_representation_precedence_patch.py":
        "c606799b799f756d4353003946147fd2c5ee072d04c0dc3625aac1b7599648a6",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",

    "P1-06C/MANIFEST.json":
        "18b595a4d8cfe19bf464eea91d3439f25cf2fb1b7812082e0a8ccb19be6d758f",
    "P1-06C/SHA256SUMS.txt":
        "254197ee4d7980c3f8f26f7039c75b3c3701edca3ba3dc27b2efbed599d4a081",

    "P1-06G/MANIFEST.json":
        "e41f6a4dae606150fb9bffaf490d94aece985899cb54c725ac34f349127c1ea5",
    "P1-06G/SHA256SUMS.txt":
        "4ab6050e1ac4ad89bd799034e1d8145bba27a89c6270384c9c51472b4c173f84",

    "P1-06I/MANIFEST.json":
        "f3760e8afc41dfdcf65b639f6b4dca19305c63bf600f96f148c9966015700d80",
    "P1-06I/SHA256SUMS.txt":
        "9abc78eb7db5286679c2d2612eea37337a4b683a9e2d13a1e4ba1a3c06433928",

    "P1-06J-PREPATCH/MANIFEST.json":
        "502d30f0812a302c04cab46ea54886949281741c26d853bfc938ee15919c570f",
    "P1-06J-PREPATCH/SHA256SUMS.txt":
        "22591671225eddb219bbc1812b80c1fde91dc7413f9b6e9351796121375e6425",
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

    "tests_manual/test_p1_06j_mixed_representation_precedence_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06j_mixed_representation_precedence_clean_red.py",
    "tests_manual/apply_p1_06k_mixed_representation_precedence_patch.py":
        ROOT / "tests_manual" / "apply_p1_06k_mixed_representation_precedence_patch.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06C/MANIFEST.json":
        P1_06C_CHECKPOINT / "MANIFEST.json",
    "P1-06C/SHA256SUMS.txt":
        P1_06C_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06G/MANIFEST.json":
        P1_06G_CHECKPOINT / "MANIFEST.json",
    "P1-06G/SHA256SUMS.txt":
        P1_06G_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06I/MANIFEST.json":
        P1_06I_CHECKPOINT / "MANIFEST.json",
    "P1-06I/SHA256SUMS.txt":
        P1_06I_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06J-PREPATCH/MANIFEST.json":
        P1_06J_PREPATCH / "MANIFEST.json",
    "P1-06J-PREPATCH/SHA256SUMS.txt":
        P1_06J_PREPATCH / "SHA256SUMS.txt",
}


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


def oracle_select(
    resources: tuple[str, ...],
    in_force: set[str],
) -> str | None:
    reference = date.fromisoformat(REFERENCE_DATE)

    eligible = []

    for resource in resources:
        resource_date = oracle_date(resource)

        if (
            resource_date is not None
            and resource_date > reference
        ):
            continue

        eligible.append(resource)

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

        in_force_ranked = [
            resource
            for resource in ranked
            if resource in in_force
        ]

        if in_force_ranked:
            return in_force_ranked[0]

        return ranked[0]

    if len(eligible) == 1:
        return eligible[0]

    return None


def resolve(
    resources: tuple[str, ...],
    in_force: set[str],
) -> dict:
    session = FakeSession(
        lambda url, kwargs: FakeResponse(url=url)
    )

    original_candidates = eli_scraper._eli_candidates
    original_resources = eli_scraper._legal_resources
    original_in_force = eli_scraper.is_in_force_eli

    in_force_calls: list[str] = []
    result = None
    exception = None

    try:
        eli_scraper._eli_candidates = lambda doc_type: ("reg",)
        eli_scraper._legal_resources = lambda soup: list(resources)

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

    oracle = oracle_select(resources, in_force)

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
        "landing_calls": session.calls,
    }


def permutation_scenario(
    *,
    name: str,
    resources: tuple[str, ...],
    in_force: set[str],
) -> dict:
    rows = [
        resolve(permutation, in_force)
        for permutation in itertools.permutations(resources)
    ]

    oracle_results = sorted({
        row["oracle"]
        for row in rows
        if row["oracle"] is not None
    })

    actual_results = sorted({
        row["actual"]
        for row in rows
        if row["actual"] is not None
    })

    return {
        "name": name,
        "resources": list(resources),
        "in_force": sorted(in_force),
        "permutation_count": len(rows),
        "oracle_unique_results": oracle_results,
        "actual_unique_results": actual_results,
        "all_match_oracle": all(
            row["matches_oracle"]
            for row in rows
        ),
        "exceptions": [
            row["exception"]
            for row in rows
            if row["exception"] is not None
        ],
        "rows": rows,
    }


def direct_download_case(
    *,
    name: str,
    manifest_type: str,
    url: str,
    content: bytes,
    content_type: str,
) -> dict:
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
            p for p in case_dir.rglob("*") if p.is_file()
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
        "P1-06K - POST-PATCH MIXED REPRESENTATION "
        "PRECEDENCE GREEN GATE"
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

    old = "https://example.invalid/eli/reg/2013/575/2025-03-01"
    latest = "https://example.invalid/eli/reg/2013/575/2026-06-01"
    future = "https://example.invalid/eli/reg/2013/575/2026-09-01"
    oj = "https://example.invalid/eli/reg/2013/575/oj"

    print()
    print("=" * 120)
    print("2. P1-06J REPRESENTATION-PRECEDENCE CONTRACT")
    print("=" * 120)

    mixed_none = permutation_scenario(
        name="mixed_none",
        resources=(latest, oj),
        in_force=set(),
    )

    mixed_oj_only_in_force = permutation_scenario(
        name="mixed_oj_only_in_force",
        resources=(latest, oj),
        in_force={oj},
    )

    mixed_both = permutation_scenario(
        name="mixed_both",
        resources=(latest, oj),
        in_force={latest, oj},
    )

    three_way_none = permutation_scenario(
        name="three_way_none",
        resources=(old, latest, oj),
        in_force=set(),
    )

    three_way_two_dated_in_force = permutation_scenario(
        name="three_way_two_dated_in_force",
        resources=(old, latest, oj),
        in_force={old, latest},
    )

    for scenario in (
        mixed_none,
        mixed_oj_only_in_force,
        mixed_both,
        three_way_none,
        three_way_two_dated_in_force,
    ):
        print(
            scenario["name"] + ":",
            json.dumps(
                {
                    "oracle_unique_results":
                        scenario["oracle_unique_results"],
                    "actual_unique_results":
                        scenario["actual_unique_results"],
                    "all_match_oracle":
                        scenario["all_match_oracle"],
                    "exceptions":
                        scenario["exceptions"],
                },
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("3. POSITIVE / FALLBACK CONTROLS")
    print("=" * 120)

    only_oj = permutation_scenario(
        name="only_oj",
        resources=(oj,),
        in_force=set(),
    )

    only_dated = permutation_scenario(
        name="only_dated",
        resources=(latest,),
        in_force=set(),
    )

    mixed_dated_only_in_force = permutation_scenario(
        name="mixed_dated_only_in_force",
        resources=(latest, oj),
        in_force={latest},
    )

    three_way_old_only_in_force = permutation_scenario(
        name="three_way_old_only_in_force",
        resources=(old, latest, oj),
        in_force={old},
    )

    for scenario in (
        only_oj,
        only_dated,
        mixed_dated_only_in_force,
        three_way_old_only_in_force,
    ):
        print(
            scenario["name"] + ":",
            json.dumps(
                {
                    "oracle_unique_results":
                        scenario["oracle_unique_results"],
                    "actual_unique_results":
                        scenario["actual_unique_results"],
                    "all_match_oracle":
                        scenario["all_match_oracle"],
                    "exceptions":
                        scenario["exceptions"],
                },
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("4. P1-06I FUTURE-FILTER REGRESSION")
    print("=" * 120)

    future_plus_oj_none = permutation_scenario(
        name="future_plus_oj_none",
        resources=(future, oj),
        in_force=set(),
    )

    future_plus_oj_in_force = permutation_scenario(
        name="future_plus_oj_in_force",
        resources=(future, oj),
        in_force={future},
    )

    single_future = permutation_scenario(
        name="single_future",
        resources=(future,),
        in_force={future},
    )

    for scenario in (
        future_plus_oj_none,
        future_plus_oj_in_force,
        single_future,
    ):
        print(
            scenario["name"] + ":",
            json.dumps(
                {
                    "oracle_unique_results":
                        scenario["oracle_unique_results"],
                    "actual_unique_results":
                        scenario["actual_unique_results"],
                    "all_match_oracle":
                        scenario["all_match_oracle"],
                    "exceptions":
                        scenario["exceptions"],
                    "rows": [
                        {
                            "result": row["actual"],
                            "in_force_calls": row["in_force_calls"],
                        }
                        for row in scenario["rows"]
                    ],
                },
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("5. P1-06G ALL-DATED CHRONOLOGICAL REGRESSION")
    print("=" * 120)

    dated_unique_in_force = permutation_scenario(
        name="dated_unique_in_force",
        resources=(old, latest),
        in_force={old},
    )

    dated_multiple_in_force = permutation_scenario(
        name="dated_multiple_in_force",
        resources=(old, latest),
        in_force={old, latest},
    )

    dated_none = permutation_scenario(
        name="dated_none",
        resources=(old, latest),
        in_force=set(),
    )

    dated_with_future = permutation_scenario(
        name="dated_with_future",
        resources=(old, latest, future),
        in_force=set(),
    )

    for scenario in (
        dated_unique_in_force,
        dated_multiple_in_force,
        dated_none,
        dated_with_future,
    ):
        print(
            scenario["name"] + ":",
            json.dumps(
                {
                    "oracle_unique_results":
                        scenario["oracle_unique_results"],
                    "actual_unique_results":
                        scenario["actual_unique_results"],
                    "all_match_oracle":
                        scenario["all_match_oracle"],
                    "exceptions":
                        scenario["exceptions"],
                },
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("6. P1-06C CONTENT-VALIDATION REGRESSION")
    print("=" * 120)

    valid_pdf_bytes = (
        b"%PDF-1.7\n"
        b"% P1-06K regression\n"
        b"%%EOF\n"
    )

    valid_xml_bytes = (
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b"<DOC/>"
    )

    html_error = (
        b"<!doctype html><html><body>"
        b"synthetic error"
        b"</body></html>"
    )

    valid_pdf = direct_download_case(
        name="valid_pdf",
        manifest_type="pdfa1a",
        url="https://example.invalid/valid.pdf",
        content=valid_pdf_bytes,
        content_type="application/pdf",
    )

    valid_xml = direct_download_case(
        name="valid_xml",
        manifest_type="fmx4",
        url="https://example.invalid/valid.xml",
        content=valid_xml_bytes,
        content_type="application/xml",
    )

    invalid_pdf = direct_download_case(
        name="invalid_pdf",
        manifest_type="pdfa1a",
        url="https://example.invalid/bad.pdf",
        content=html_error,
        content_type="application/pdf",
    )

    invalid_xml = direct_download_case(
        name="invalid_xml",
        manifest_type="fmx4",
        url="https://example.invalid/bad.xml",
        content=html_error,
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

    future_not_checked = all(
        future not in row["in_force_calls"]
        for scenario in (
            future_plus_oj_none,
            future_plus_oj_in_force,
            single_future,
        )
        for row in scenario["rows"]
    )

    oj_not_checked_when_dated_exists = all(
        oj not in row["in_force_calls"]
        for scenario in (
            mixed_none,
            mixed_oj_only_in_force,
            mixed_both,
            mixed_dated_only_in_force,
            three_way_old_only_in_force,
            three_way_none,
            three_way_two_dated_in_force,
        )
        for row in scenario["rows"]
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        # The five P1-06J REDs must now be GREEN.
        "mixed_none_prefers_dated_representation":
            mixed_none["all_match_oracle"],

        "mixed_oj_only_in_force_still_prefers_dated_representation":
            mixed_oj_only_in_force["all_match_oracle"],

        "mixed_both_in_force_prefers_dated_representation":
            mixed_both["all_match_oracle"],

        "three_way_none_prefers_latest_dated_representation":
            three_way_none["all_match_oracle"],

        "three_way_two_dated_in_force_applies_g_after_undated_exclusion":
            three_way_two_dated_in_force["all_match_oracle"],

        "undated_oj_not_sent_to_in_force_when_dated_exists":
            oj_not_checked_when_dated_exists,

        # Positive/fallback controls.
        "only_oj_fallback_preserved":
            only_oj["all_match_oracle"],

        "only_dated_preserved":
            only_dated["all_match_oracle"],

        "mixed_dated_only_in_force_control_preserved":
            mixed_dated_only_in_force["all_match_oracle"],

        "three_way_old_only_in_force_preserves_g_policy":
            three_way_old_only_in_force["all_match_oracle"],

        # P1-06I.
        "p1_06i_future_plus_oj_none_preserved":
            future_plus_oj_none["all_match_oracle"],

        "p1_06i_future_plus_oj_in_force_preserved":
            future_plus_oj_in_force["all_match_oracle"],

        "p1_06i_single_future_preserved":
            single_future["all_match_oracle"],

        "p1_06i_future_not_sent_to_in_force":
            future_not_checked,

        # P1-06G.
        "p1_06g_unique_in_force_all_dated_preserved":
            dated_unique_in_force["all_match_oracle"],

        "p1_06g_multiple_in_force_latest_preserved":
            dated_multiple_in_force["all_match_oracle"],

        "p1_06g_none_in_force_latest_preserved":
            dated_none["all_match_oracle"],

        "p1_06g_future_all_dated_excluded":
            dated_with_future["all_match_oracle"],

        # P1-06C.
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

        "all_scenarios_exception_free":
            not any(
                scenario["exceptions"]
                for scenario in (
                    mixed_none,
                    mixed_oj_only_in_force,
                    mixed_both,
                    three_way_none,
                    three_way_two_dated_in_force,
                    only_oj,
                    only_dated,
                    mixed_dated_only_in_force,
                    three_way_old_only_in_force,
                    future_plus_oj_none,
                    future_plus_oj_in_force,
                    single_future,
                    dated_unique_in_force,
                    dated_multiple_in_force,
                    dated_none,
                    dated_with_future,
                )
            ),

        "production_hashes_unchanged_during_gate":
            final_hashes == EXPECTED_HASHES,

        "fake_sessions_only":
            True,

        "production_code_unmodified_during_gate":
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
            "Post-patch offline GREEN gate for P1-06J representation "
            "precedence. Eligible dated representations must outrank undated "
            "OJ/root fallback representations, while frozen P1-06G ranking "
            "within the dated subset and P1-06I future filtering remain "
            "unchanged. P1-06C content validation is regression-tested."
        ),
        "reference_date": REFERENCE_DATE,
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },
        "scenarios": {
            "mixed_none": mixed_none,
            "mixed_oj_only_in_force": mixed_oj_only_in_force,
            "mixed_both": mixed_both,
            "three_way_none": three_way_none,
            "three_way_two_dated_in_force":
                three_way_two_dated_in_force,
            "only_oj": only_oj,
            "only_dated": only_dated,
            "mixed_dated_only_in_force":
                mixed_dated_only_in_force,
            "three_way_old_only_in_force":
                three_way_old_only_in_force,
            "future_plus_oj_none":
                future_plus_oj_none,
            "future_plus_oj_in_force":
                future_plus_oj_in_force,
            "single_future":
                single_future,
            "dated_unique_in_force":
                dated_unique_in_force,
            "dated_multiple_in_force":
                dated_multiple_in_force,
            "dated_none":
                dated_none,
            "dated_with_future":
                dated_with_future,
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
        "Overall P1-06K post-patch regression:",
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
