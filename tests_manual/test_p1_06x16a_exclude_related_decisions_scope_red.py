from __future__ import annotations

"""
P1-06X16A — CLEAN RED — EXCLUDE RELATED DECISIONS FROM ACQUISITION SCOPE

Business scope frozen after X15C:
- keep the 19 MAIN documents exactly as provided by RTS_links.xlsx;
- MAIN currently contains only Regulation / Directive;
- keep RELATED Regulation / Directive;
- exclude RELATED Decision documents from acquisition;
- expected effective acquisition scope: 256 documents;
- expected type distribution: 246 Regulation / 10 Directive / 0 Decision.

This test proves the current product still sends 259 documents, including the
3 related-only Decisions, to scrape_documents_parallel().

No network. No acquisition. No production code writes.
Only JSON evidence is written under tests_manual/test_p1_06x16a/.
"""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import eli_scraper


EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "2cfc63b91095567579e623d4ab9a7c75528804774fab926d40990da4cc237a36",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",
    "tests_manual/test_p1_06x15c_decision_eli_namespace_disambiguation.py":
        "8d9df26dd7f7e15abc8e43a70329a914c1cd37a74664d70f4932bd4152398fd9",
}

EVIDENCE_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x16a"
)

EVIDENCE = (
    EVIDENCE_DIR
    / "related_decision_exclusion_scope_red.json"
)

EXPECTED_MAIN_COUNT = 19
EXPECTED_RELATED_UNIQUE_COUNT = 240
EXPECTED_CURRENT_EFFECTIVE_COUNT = 259
EXPECTED_DESIRED_EFFECTIVE_COUNT = 256

EXPECTED_MAIN_TYPES = {
    "Regulation": 13,
    "Directive": 6,
}

EXPECTED_RELATED_TYPES = {
    "Regulation": 233,
    "Directive": 4,
    "Decision": 3,
}

EXPECTED_CURRENT_TYPES = {
    "Regulation": 246,
    "Directive": 10,
    "Decision": 3,
}

EXPECTED_DESIRED_TYPES = {
    "Regulation": 246,
    "Directive": 10,
}

EXPECTED_RELATED_DECISIONS = [
    ("Decision", 2013, 797),
    ("Decision", 2014, 77),
    ("Decision", 2021, 1753),
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def canonical_tuple(
    row: pd.Series,
) -> tuple[str, int, int]:
    return (
        str(row["Type"]).strip(),
        int(row["Year"]),
        int(row["Number"]),
    )


def tuple_rows(
    df: pd.DataFrame,
) -> list[tuple[str, int, int]]:
    return [
        canonical_tuple(row)
        for _, row in df.iterrows()
    ]


def type_counts(
    rows: list[tuple[str, int, int]],
) -> dict[str, int]:
    return dict(
        sorted(
            Counter(
                doc_type
                for doc_type, _, _ in rows
            ).items()
        )
    )


def serialize_tuples(
    rows: list[tuple[str, int, int]],
) -> list[dict[str, Any]]:
    return [
        {
            "type": doc_type,
            "year": year,
            "number": number,
            "derived_celex": (
                "3"
                + f"{year:04d}"
                + {
                    "Regulation": "R",
                    "Directive": "L",
                    "Decision": "D",
                }[doc_type]
                + f"{number:04d}"
            ),
        }
        for doc_type, year, number in rows
    ]


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X16A — CLEAN RED — "
        "EXCLUDE RELATED DECISIONS FROM ACQUISITION SCOPE"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH GATES")
    print("-" * 120)

    hashes_ok = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(path) if path.is_file() else None
        passed = actual == expected
        hashes_ok = hashes_ok and passed

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print("  expected:", expected)
        print("  actual:  ", actual)

    if not hashes_ok:
        print(
            "P1-06X16A: ABORT — frozen production/runtime baseline changed."
        )
        return 2

    runtime_input = ROOT / "data" / "RTS_links.xlsx"

    print()
    print("2. EXACT RUNTIME INPUT")
    print("-" * 120)
    print("runtime input:", runtime_input)

    df_links = pd.read_excel(
        runtime_input
    )

    print("rows:", len(df_links))
    print("columns:", list(df_links.columns))

    required = {
        "Type",
        "Year",
        "Number",
        "Related_to_Type",
        "Related_to_Year",
        "Related_to_Number",
    }

    missing = sorted(
        required
        - set(df_links.columns)
    )

    print("missing required columns:", missing)

    if missing:
        print(
            "P1-06X16A: ABORT — runtime input schema changed."
        )
        return 2

    print()
    print("3. REPRODUCE CURRENT eli_scraper.run() SCOPE")
    print("-" * 120)

    main_df = (
        df_links[
            ["Type", "Year", "Number"]
        ]
        .dropna()
        .drop_duplicates()
        .reset_index(drop=True)
    )

    related_df = (
        eli_scraper._related_documents(
            df_links
        )
        .drop_duplicates()
        .reset_index(drop=True)
    )

    current_df = (
        pd.concat(
            [main_df, related_df],
            ignore_index=True,
        )
        .dropna()
        .drop_duplicates()
        .reset_index(drop=True)
    )

    main_rows = tuple_rows(main_df)
    related_rows = tuple_rows(related_df)
    current_rows = tuple_rows(current_df)

    main_types = type_counts(
        main_rows
    )
    related_types = type_counts(
        related_rows
    )
    current_types = type_counts(
        current_rows
    )

    main_set = set(main_rows)
    related_set = set(related_rows)

    related_only = sorted(
        related_set
        - main_set
    )

    overlap = sorted(
        main_set
        & related_set
    )

    related_decisions = sorted(
        row
        for row in related_only
        if row[0] == "Decision"
    )

    print(
        "main unique:",
        len(main_rows),
        "| types:",
        main_types,
    )
    print(
        "related unique:",
        len(related_rows),
        "| types:",
        related_types,
    )
    print(
        "main/related overlap:",
        len(overlap),
    )
    print(
        "current effective unique:",
        len(current_rows),
        "| types:",
        current_types,
    )
    print(
        "related-only Decisions:",
        related_decisions,
    )

    baseline_exact = (
        len(main_rows)
        == EXPECTED_MAIN_COUNT
        and len(related_rows)
        == EXPECTED_RELATED_UNIQUE_COUNT
        and len(current_rows)
        == EXPECTED_CURRENT_EFFECTIVE_COUNT
        and main_types
        == dict(sorted(EXPECTED_MAIN_TYPES.items()))
        and related_types
        == dict(sorted(EXPECTED_RELATED_TYPES.items()))
        and current_types
        == dict(sorted(EXPECTED_CURRENT_TYPES.items()))
        and overlap == []
        and related_decisions
        == EXPECTED_RELATED_DECISIONS
    )

    print(
        "historical/runtime scope baseline exact:",
        baseline_exact,
    )

    if not baseline_exact:
        print(
            "P1-06X16A: ABORT — observed scope differs from frozen 259-document baseline."
        )
        return 2

    print()
    print("4. DESIRED BUSINESS SCOPE")
    print("-" * 120)

    desired_related_df = (
        related_df[
            related_df["Type"].isin(
                [
                    "Regulation",
                    "Directive",
                ]
            )
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    desired_df = (
        pd.concat(
            [main_df, desired_related_df],
            ignore_index=True,
        )
        .dropna()
        .drop_duplicates()
        .reset_index(drop=True)
    )

    desired_rows = tuple_rows(
        desired_df
    )
    desired_types = type_counts(
        desired_rows
    )

    desired_decisions = [
        row
        for row in desired_rows
        if row[0] == "Decision"
    ]

    desired_exact = (
        len(desired_rows)
        == EXPECTED_DESIRED_EFFECTIVE_COUNT
        and desired_types
        == dict(sorted(EXPECTED_DESIRED_TYPES.items()))
        and desired_decisions == []
    )

    print(
        "desired effective unique:",
        len(desired_rows),
    )
    print(
        "desired types:",
        desired_types,
    )
    print(
        "desired Decisions:",
        desired_decisions,
    )
    print(
        "desired scope exact:",
        desired_exact,
    )

    if not desired_exact:
        print(
            "P1-06X16A: HARNESS RED — desired scope calculation is not exact."
        )
        return 2

    print()
    print("5. CAPTURE ACTUAL run() DISPATCH SCOPE WITHOUT NETWORK")
    print("-" * 120)

    captured: dict[str, Any] = {}

    original_scrape_parallel = (
        eli_scraper.scrape_documents_parallel
    )
    original_ensure_directories = (
        config.ensure_directories
    )

    def fake_scrape_documents_parallel(
        df: pd.DataFrame,
        proxies=None,
        output_path=".",
        n_jobs=None,
        verbose=None,
        limit=None,
    ):
        captured["df"] = (
            df.copy()
            .reset_index(drop=True)
        )
        captured["output_path"] = str(output_path)
        captured["limit"] = limit

        return [
            True
            for _ in range(len(df))
        ]

    try:
        eli_scraper.scrape_documents_parallel = (
            fake_scrape_documents_parallel
        )
        config.ensure_directories = (
            lambda: None
        )

        result = eli_scraper.run(
            df_links,
            proxies=None,
            limit=None,
        )

    finally:
        eli_scraper.scrape_documents_parallel = (
            original_scrape_parallel
        )
        config.ensure_directories = (
            original_ensure_directories
        )

    captured_df = captured.get(
        "df"
    )

    if not isinstance(
        captured_df,
        pd.DataFrame,
    ):
        print(
            "P1-06X16A: HARNESS FAILURE — run() dispatch was not captured."
        )
        return 2

    dispatched_rows = tuple_rows(
        captured_df
    )
    dispatched_types = type_counts(
        dispatched_rows
    )
    dispatched_decisions = sorted(
        row
        for row in dispatched_rows
        if row[0] == "Decision"
    )

    run_matches_current = (
        len(dispatched_rows)
        == EXPECTED_CURRENT_EFFECTIVE_COUNT
        and dispatched_types
        == dict(sorted(EXPECTED_CURRENT_TYPES.items()))
        and dispatched_decisions
        == EXPECTED_RELATED_DECISIONS
        and len(result)
        == EXPECTED_CURRENT_EFFECTIVE_COUNT
    )

    run_matches_desired = (
        len(dispatched_rows)
        == EXPECTED_DESIRED_EFFECTIVE_COUNT
        and dispatched_types
        == dict(sorted(EXPECTED_DESIRED_TYPES.items()))
        and dispatched_decisions == []
    )

    print(
        "run() dispatched:",
        len(dispatched_rows),
    )
    print(
        "run() dispatched types:",
        dispatched_types,
    )
    print(
        "run() dispatched Decisions:",
        dispatched_decisions,
    )
    print(
        "run() reproduces current 259 scope:",
        run_matches_current,
    )
    print(
        "run() satisfies desired 256 scope:",
        run_matches_desired,
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    checks = {
        "main_scope_is_regulation_directive_only":
            (
                len(main_rows)
                == 19
                and main_types
                == {
                    "Directive": 6,
                    "Regulation": 13,
                }
            ),
        "three_decisions_are_related_only":
            (
                related_decisions
                == EXPECTED_RELATED_DECISIONS
            ),
        "desired_scope_is_256_without_decisions":
            desired_exact,
        "current_run_still_dispatches_259":
            run_matches_current,
        "current_run_excludes_related_decisions":
            run_matches_desired,
    }

    for name, passed in checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'RED'}"
        )

    EVIDENCE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            "P1-06X16A",
        "status":
            (
                "GREEN"
                if checks[
                    "current_run_excludes_related_decisions"
                ]
                else "EXPECTED_CLEAN_RED"
            ),
        "runtime_input":
            str(runtime_input),
        "runtime_input_sha256":
            digest(runtime_input),
        "main": {
            "count":
                len(main_rows),
            "type_distribution":
                main_types,
            "documents":
                serialize_tuples(
                    sorted(main_rows)
                ),
        },
        "related": {
            "unique_count":
                len(related_rows),
            "type_distribution":
                related_types,
            "related_only_decisions":
                serialize_tuples(
                    related_decisions
                ),
        },
        "current_effective": {
            "count":
                len(current_rows),
            "type_distribution":
                current_types,
        },
        "desired_effective": {
            "count":
                len(desired_rows),
            "type_distribution":
                desired_types,
            "decisions":
                serialize_tuples(
                    desired_decisions
                ),
        },
        "actual_run_dispatch": {
            "count":
                len(dispatched_rows),
            "type_distribution":
                dispatched_types,
            "decisions":
                serialize_tuples(
                    dispatched_decisions
                ),
        },
        "checks":
            checks,
        "production_code_modified_by_test":
            False,
        "external_network_used":
            False,
        "acquisition_invoked":
            False,
    }

    EVIDENCE.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print(
        "Evidence:",
        EVIDENCE.relative_to(ROOT),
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
        "Acquisition invoked:",
        False,
    )

    if not checks[
        "current_run_excludes_related_decisions"
    ]:
        print(
            "P1-06X16A: EXPECTED CLEAN RED — "
            "eli_scraper.run() still includes the 3 related-only Decisions; "
            "business scope requires 256 Regulation/Directive documents."
        )
        return 1

    print(
        "P1-06X16A: GREEN — related Decisions already excluded."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
