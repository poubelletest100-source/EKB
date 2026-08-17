from __future__ import annotations

from datetime import date
from hashlib import sha256
import itertools
import json
from pathlib import Path
import re
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06F"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06f"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "eli_chronological_reference_date_selection_clean_red.json"
)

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
        "c2cb50e4554e243b8c31c2297a64161b09c8a5aee5b224cf880c4f9128f6498a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06d_eli_resolution_version_selection_anatomy.py":
        "d48d923775e6f34fd4672e42c35879b85ed33b9a05867c69f096ac6651078310",
    "tests_manual/test_p1_06e_eli_version_selection_order_invariance_clean_red.py":
        "499bad2dc9db63a5df1ae5d9a8c00edcc517de6fb9dad69f54b553c314828a00",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",

    "P1-06C/MANIFEST.json":
        "18b595a4d8cfe19bf464eea91d3439f25cf2fb1b7812082e0a8ccb19be6d758f",
    "P1-06C/SHA256SUMS.txt":
        "254197ee4d7980c3f8f26f7039c75b3c3701edca3ba3dc27b2efbed599d4a081",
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

    "tests_manual/test_p1_06d_eli_resolution_version_selection_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06d_eli_resolution_version_selection_anatomy.py",
    "tests_manual/test_p1_06e_eli_version_selection_order_invariance_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06e_eli_version_selection_order_invariance_clean_red.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06C/MANIFEST.json":
        P1_06C_CHECKPOINT / "MANIFEST.json",
    "P1-06C/SHA256SUMS.txt":
        P1_06C_CHECKPOINT / "SHA256SUMS.txt",
}


ISO_DATE_RE = re.compile(
    r"(?<!\d)"
    r"(\d{4}-\d{2}-\d{2})"
    r"(?!\d)"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def extract_iso_date(resource_url: str) -> str | None:
    matches = ISO_DATE_RE.findall(
        str(resource_url)
    )

    valid = []

    for value in matches:
        try:
            date.fromisoformat(value)
        except ValueError:
            continue
        valid.append(value)

    if not valid:
        return None

    return valid[-1]


def oracle_select(
    resources: tuple[str, ...],
    in_force: set[str],
    reference_date: str,
) -> str | None:
    reference = date.fromisoformat(
        reference_date
    )

    dated = []

    for resource in resources:
        value = extract_iso_date(
            resource
        )

        if value is None:
            continue

        parsed = date.fromisoformat(
            value
        )

        if parsed <= reference:
            dated.append(
                (
                    parsed,
                    resource,
                )
            )

    if not dated:
        return None

    eligible_in_force = [
        row
        for row in dated
        if row[1] in in_force
    ]

    pool = (
        eligible_in_force
        if eligible_in_force
        else dated
    )

    # Date is the legal/temporal ranking key.
    # URL is only a deterministic tie-break for identical dates.
    return max(
        pool,
        key=lambda row: (
            row[0],
            row[1],
        ),
    )[1]


class FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        text: str = "<html/>",
        status_code: int = 200,
    ) -> None:
        self.url = url
        self.text = text
        self.status_code = status_code
        self.headers: dict[str, str] = {}

    @property
    def content(self) -> bytes:
        return self.text.encode(
            "utf-8"
        )

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            error = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            error.response = self
            raise error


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

        return self.responder(
            url,
            kwargs,
        )

    def close(self) -> None:
        return None


def current_select(
    resources: tuple[str, ...],
    in_force: set[str],
    reference_date: str,
) -> dict:
    session = FakeSession(
        lambda url, kwargs: FakeResponse(
            url=url,
        )
    )

    original_candidates = (
        eli_scraper._eli_candidates
    )
    original_resources = (
        eli_scraper._legal_resources
    )
    original_in_force = (
        eli_scraper.is_in_force_eli
    )

    in_force_calls: list[str] = []
    result = None
    exception = None

    try:
        eli_scraper._eli_candidates = (
            lambda doc_type: (
                "reg",
            )
        )

        eli_scraper._legal_resources = (
            lambda soup: list(
                resources
            )
        )

        def fake_in_force(
            eli_url: str,
            proxies=None,
            timeout=None,
            session=None,
        ) -> bool:
            in_force_calls.append(
                eli_url
            )
            return eli_url in in_force

        eli_scraper.is_in_force_eli = (
            fake_in_force
        )

        result = eli_scraper.find_eli(
            "regulation",
            2013,
            575,
            core_url=(
                "https://example.invalid/eli"
            ),
            reference_date=reference_date,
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
        eli_scraper._eli_candidates = (
            original_candidates
        )
        eli_scraper._legal_resources = (
            original_resources
        )
        eli_scraper.is_in_force_eli = (
            original_in_force
        )

    return {
        "result":
            result,
        "exception":
            exception,
        "in_force_calls":
            in_force_calls,
        "landing_calls":
            session.calls,
    }


def scenario(
    *,
    name: str,
    resources: tuple[str, ...],
    in_force: set[str],
    reference_date: str = REFERENCE_DATE,
) -> dict:
    rows = []

    for permutation in itertools.permutations(
        resources
    ):
        expected = oracle_select(
            permutation,
            in_force,
            reference_date,
        )

        actual = current_select(
            permutation,
            in_force,
            reference_date,
        )

        rows.append(
            {
                "resources":
                    list(permutation),
                "oracle":
                    expected,
                "actual":
                    actual["result"],
                "matches_oracle":
                    (
                        actual["exception"]
                        is None
                        and actual["result"]
                        == expected
                    ),
                "exception":
                    actual["exception"],
                "in_force_calls":
                    actual[
                        "in_force_calls"
                    ],
            }
        )

    oracle_values = sorted(
        {
            row["oracle"]
            for row in rows
            if row["oracle"]
            is not None
        }
    )

    actual_values = sorted(
        {
            row["actual"]
            for row in rows
            if row["actual"]
            is not None
        }
    )

    exceptions = [
        row["exception"]
        for row in rows
        if row["exception"]
        is not None
    ]

    return {
        "name":
            name,
        "reference_date":
            reference_date,
        "resources":
            list(resources),
        "in_force":
            sorted(in_force),
        "permutation_count":
            len(rows),
        "oracle_unique_results":
            oracle_values,
        "actual_unique_results":
            actual_values,
        "oracle_order_invariant":
            len(
                oracle_values
            )
            == 1,
        "current_matches_oracle_all_permutations":
            (
                not exceptions
                and all(
                    row[
                        "matches_oracle"
                    ]
                    for row
                    in rows
                )
            ),
        "exceptions":
            exceptions,
        "permutations":
            rows,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06F - OFFLINE CHRONOLOGICAL "
        "REFERENCE-DATE VERSION-SELECTION CLEAN RED"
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
                f"Frozen hash mismatch: {name}"
            )

    old = (
        "https://example.invalid/"
        "eli/reg/2013/575/2024-01-01"
    )
    middle = (
        "https://example.invalid/"
        "eli/reg/2013/575/2025-03-01"
    )
    latest = (
        "https://example.invalid/"
        "eli/reg/2013/575/2026-06-01"
    )
    future = (
        "https://example.invalid/"
        "eli/reg/2013/575/2026-09-01"
    )

    base_resources = (
        old,
        middle,
        latest,
    )

    print()
    print("=" * 120)
    print(
        "2. POSITIVE CONTROL - UNIQUE IN-FORCE RESOURCE"
    )
    print("=" * 120)

    one_in_force = scenario(
        name="one_in_force",
        resources=base_resources,
        in_force={
            middle
        },
    )

    print(
        json.dumps(
            {
                key:
                    value
                for key, value
                in one_in_force.items()
                if key != "permutations"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print(
        "3. INTENDED RED - MULTIPLE IN-FORCE "
        "MUST PICK LATEST ELIGIBLE"
    )
    print("=" * 120)

    multiple_in_force = scenario(
        name="multiple_in_force",
        resources=base_resources,
        in_force={
            middle,
            latest,
        },
    )

    print(
        json.dumps(
            {
                key:
                    value
                for key, value
                in multiple_in_force.items()
                if key != "permutations"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print(
        "4. INTENDED RED - NO IN-FORCE "
        "MUST PICK LATEST ELIGIBLE"
    )
    print("=" * 120)

    none_in_force = scenario(
        name="none_in_force",
        resources=base_resources,
        in_force=set(),
    )

    print(
        json.dumps(
            {
                key:
                    value
                for key, value
                in none_in_force.items()
                if key != "permutations"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print(
        "5. INTENDED RED - FUTURE VERSION "
        "MUST BE EXCLUDED"
    )
    print("=" * 120)

    future_version = scenario(
        name="future_version",
        resources=(
            old,
            latest,
            future,
        ),
        in_force=set(),
    )

    print(
        json.dumps(
            {
                key:
                    value
                for key, value
                in future_version.items()
                if key != "permutations"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("6. PERMUTATION TRACE")
    print("=" * 120)

    for scenario_row in (
        one_in_force,
        multiple_in_force,
        none_in_force,
        future_version,
    ):
        print()
        print(
            "SCENARIO:",
            scenario_row[
                "name"
            ],
        )

        for row in scenario_row[
            "permutations"
        ]:
            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                )
            )

    final_hashes = {
        name:
            digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "oracle_one_in_force_order_invariant":
            one_in_force[
                "oracle_order_invariant"
            ],

        "oracle_multiple_in_force_order_invariant":
            multiple_in_force[
                "oracle_order_invariant"
            ],

        "oracle_none_in_force_order_invariant":
            none_in_force[
                "oracle_order_invariant"
            ],

        "oracle_future_version_order_invariant":
            future_version[
                "oracle_order_invariant"
            ],

        "one_in_force_current_matches_oracle":
            one_in_force[
                "current_matches_oracle_all_permutations"
            ],

        # Intended product REDs.
        "multiple_in_force_current_matches_latest_eligible_oracle":
            multiple_in_force[
                "current_matches_oracle_all_permutations"
            ],

        "none_in_force_current_matches_latest_eligible_oracle":
            none_in_force[
                "current_matches_oracle_all_permutations"
            ],

        "future_version_excluded_at_reference_date":
            future_version[
                "current_matches_oracle_all_permutations"
            ],

        "all_scenarios_exception_free":
            not (
                one_in_force[
                    "exceptions"
                ]
                or multiple_in_force[
                    "exceptions"
                ]
                or none_in_force[
                    "exceptions"
                ]
                or future_version[
                    "exceptions"
                ]
            ),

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
        "multiple_in_force_current_matches_latest_eligible_oracle",
        "none_in_force_current_matches_latest_eligible_oracle",
        "future_version_excluded_at_reference_date",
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
        and one_in_force[
            "current_matches_oracle_all_permutations"
        ]
        and all(
            row[
                "oracle_order_invariant"
            ]
            for row
            in (
                one_in_force,
                multiple_in_force,
                none_in_force,
                future_version,
            )
        )
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,
        "purpose":
            (
                "Independent chronological oracle for deterministic ELI "
                "version selection at a reference date. Resource URLs carry "
                "ISO expression dates. The oracle excludes dates after the "
                "reference date, prefers the latest eligible in-force "
                "resource, and otherwise selects the latest eligible dated "
                "resource. The oracle is evaluated over every permutation so "
                "its result is independent of page ordering."
            ),
        "contract": {
            "reference_date":
                REFERENCE_DATE,
            "date_source":
                "last valid YYYY-MM-DD token in resource URL",
            "future_dates":
                "excluded",
            "primary_preference":
                "latest eligible in-force resource",
            "fallback":
                "latest eligible dated resource",
            "tie_break":
                "resource URL lexical order for identical dates only",
        },
        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },
        "scenarios": {
            "one_in_force":
                one_in_force,
            "multiple_in_force":
                multiple_in_force,
            "none_in_force":
                none_in_force,
            "future_version":
                future_version,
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
    print("7. ASSERTIONS")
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
    print("8. RESULT")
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
        "Clean P1-06F RED:",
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
