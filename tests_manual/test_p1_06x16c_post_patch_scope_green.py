from __future__ import annotations

"""
P1-06X16C — POST-PATCH GREEN — RELATED DECISIONS EXCLUDED FROM ACQUISITION SCOPE

Distinct GREEN harness for X16B.

Frozen contract
---------------
Historical/runtime source:
- 19 MAIN = 13 Regulation + 6 Directive
- 240 RELATED pre-filter = 233 Regulation + 4 Directive + 3 Decision
- the 3 Decisions are related-only:
    32013D0797
    32014D0077
    32021D1753

Post-patch business scope:
- MAIN unchanged
- RELATED Regulation / Directive kept
- RELATED Decision excluded
- filtered RELATED = 237
- effective acquisition scope = 256
- effective distribution = 246 Regulation + 10 Directive
- effective Decision count = 0

Safety
------
- no network
- no acquisition
- no production corpus writes
- only modules/eli_scraper.py::_related_documents may differ from X16 backup
- find_eli(), _find_eli_once(), scrape_from_tuple(), run(),
  finalize_campaign() must be source-identical to X16 backup
"""

from collections import Counter
import ast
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
        "0cad94c76b90e2d09f93917fc304e4ae25c01e5c6ebb9a7e13c58712bf59c886",
    "modules/eli_scraper.py.p1_06x16_pre_patch.bak":
        "2cfc63b91095567579e623d4ab9a7c75528804774fab926d40990da4cc237a36",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",
    "tests_manual/test_p1_06x16a_exclude_related_decisions_scope_red.py":
        "518eda6c98d55cb21411edd0e7a0f785bd75845b681131fd885b901ddb56ad35",
    "tests_manual/apply_p1_06x16b_exclude_related_decisions_patch.py":
        "50b44b9b0a73a130f3df1a4cb6a98dfdc0b77b3ac77b1cad7b3636f8cd145b2f",
}

EVIDENCE_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x16c"
)

EVIDENCE = (
    EVIDENCE_DIR
    / "post_patch_scope_green.json"
)

EXPECTED_MAIN_COUNT = 19
EXPECTED_FILTERED_RELATED_COUNT = 237
EXPECTED_EFFECTIVE_COUNT = 256

EXPECTED_MAIN_TYPES = {
    "Directive": 6,
    "Regulation": 13,
}

EXPECTED_FILTERED_RELATED_TYPES = {
    "Directive": 4,
    "Regulation": 233,
}

EXPECTED_EFFECTIVE_TYPES = {
    "Directive": 10,
    "Regulation": 246,
}

EXPECTED_EXCLUDED_DECISIONS = [
    ("Decision", 2013, 797),
    ("Decision", 2014, 77),
    ("Decision", 2021, 1753),
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def source_function(
    source: str,
    name: str,
) -> str:
    tree = ast.parse(source)
    lines = source.splitlines(
        keepends=True
    )

    for node in tree.body:
        if (
            isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            )
            and node.name == name
        ):
            return "".join(
                lines[
                    node.lineno - 1:
                    node.end_lineno
                ]
            )

    raise RuntimeError(
        f"Function not found: {name}"
    )


def named_top_level_ast(
    source: str,
) -> dict[str, str]:
    tree = ast.parse(source)
    result: dict[str, str] = {}

    for node in tree.body:
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        ):
            key = (
                f"{type(node).__name__}:"
                f"{node.name}"
            )
            result[key] = ast.dump(
                node,
                include_attributes=False,
            )

    return result


def anonymous_top_level_ast(
    source: str,
) -> list[str]:
    tree = ast.parse(source)

    return [
        ast.dump(
            node,
            include_attributes=False,
        )
        for node in tree.body
        if not isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        )
    ]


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
    code = {
        "Regulation": "R",
        "Directive": "L",
        "Decision": "D",
    }

    result = []

    for doc_type, year, number in rows:
        result.append(
            {
                "type":
                    doc_type,
                "year":
                    year,
                "number":
                    number,
                "derived_celex":
                    (
                        "3"
                        + f"{year:04d}"
                        + code[doc_type]
                        + f"{number:04d}"
                    ),
            }
        )

    return result


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X16C — POST-PATCH GREEN — "
        "RELATED DECISIONS EXCLUDED FROM ACQUISITION SCOPE"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / EVIDENCE GATES")
    print("-" * 120)

    hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = (
            digest(path)
            if path.is_file()
            else None
        )
        passed = actual == expected
        hashes_green = (
            hashes_green
            and passed
        )

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print("  expected:", expected)
        print("  actual:  ", actual)

    if not hashes_green:
        print(
            "P1-06X16C: ABORT — frozen post-patch baseline not established."
        )
        return 2

    print()
    print("2. PATCH ISOLATION / X13-X14 PRESERVATION")
    print("-" * 120)

    current_source = (
        (ROOT / "modules" / "eli_scraper.py")
        .read_text(encoding="utf-8")
    )

    backup_source = (
        (
            ROOT
            / "modules"
            / "eli_scraper.py.p1_06x16_pre_patch.bak"
        )
        .read_text(encoding="utf-8")
    )

    current_named = named_top_level_ast(
        current_source
    )
    backup_named = named_top_level_ast(
        backup_source
    )

    current_anon = anonymous_top_level_ast(
        current_source
    )
    backup_anon = anonymous_top_level_ast(
        backup_source
    )

    changed_named = sorted(
        key
        for key in (
            set(current_named)
            | set(backup_named)
        )
        if current_named.get(key)
        != backup_named.get(key)
    )

    expected_changed = [
        "FunctionDef:_related_documents"
    ]

    patch_isolated = (
        changed_named
        == expected_changed
        and current_anon
        == backup_anon
    )

    print(
        "Only _related_documents changed:",
        changed_named
        == expected_changed,
    )
    print(
        "Anonymous top-level sequence unchanged:",
        current_anon
        == backup_anon,
    )
    print(
        "Changed named nodes:",
        changed_named,
    )

    protected_names = [
        "find_eli",
        "_find_eli_once",
        "scrape_from_tuple",
        "run",
        "finalize_campaign",
    ]

    protected_checks: dict[str, bool] = {}

    for name in protected_names:
        try:
            before = source_function(
                backup_source,
                name,
            )
            after = source_function(
                current_source,
                name,
            )
            unchanged = (
                before == after
            )
        except RuntimeError:
            unchanged = False

        protected_checks[
            name
        ] = unchanged

        print(
            f"{name} source unchanged:",
            unchanged,
        )

    protected_green = all(
        protected_checks.values()
    )

    print()
    print("3. TRUE RUNTIME SCOPE AFTER PATCH")
    print("-" * 120)

    runtime_input = (
        ROOT
        / "data"
        / "RTS_links.xlsx"
    )

    df_links = pd.read_excel(
        runtime_input
    )

    main_df = (
        df_links[
            [
                "Type",
                "Year",
                "Number",
            ]
        ]
        .dropna()
        .drop_duplicates()
        .reset_index(drop=True)
    )

    # Raw related scope, independently reconstructed before product filter.
    raw_related_df = (
        df_links[
            [
                "Related_to_Type",
                "Related_to_Year",
                "Related_to_Number",
            ]
        ]
        .dropna()
        .rename(
            columns={
                "Related_to_Type":
                    "Type",
                "Related_to_Year":
                    "Year",
                "Related_to_Number":
                    "Number",
            }
        )
        .drop_duplicates()
        .reset_index(drop=True)
    )

    product_related_df = (
        eli_scraper._related_documents(
            df_links
        )
        .drop_duplicates()
        .reset_index(drop=True)
    )

    effective_df = (
        pd.concat(
            [
                main_df,
                product_related_df,
            ],
            ignore_index=True,
        )
        .dropna()
        .drop_duplicates()
        .reset_index(drop=True)
    )

    main_rows = tuple_rows(
        main_df
    )
    raw_related_rows = tuple_rows(
        raw_related_df
    )
    filtered_related_rows = tuple_rows(
        product_related_df
    )
    effective_rows = tuple_rows(
        effective_df
    )

    main_types = type_counts(
        main_rows
    )
    raw_related_types = type_counts(
        raw_related_rows
    )
    filtered_related_types = type_counts(
        filtered_related_rows
    )
    effective_types = type_counts(
        effective_rows
    )

    main_set = set(
        main_rows
    )

    raw_related_only_decisions = sorted(
        row
        for row in raw_related_rows
        if (
            row[0] == "Decision"
            and row not in main_set
        )
    )

    filtered_decisions = sorted(
        row
        for row in filtered_related_rows
        if row[0] == "Decision"
    )

    effective_decisions = sorted(
        row
        for row in effective_rows
        if row[0] == "Decision"
    )

    print(
        "main:",
        len(main_rows),
        "| types:",
        main_types,
    )
    print(
        "raw related:",
        len(raw_related_rows),
        "| types:",
        raw_related_types,
    )
    print(
        "product related after filter:",
        len(filtered_related_rows),
        "| types:",
        filtered_related_types,
    )
    print(
        "effective:",
        len(effective_rows),
        "| types:",
        effective_types,
    )
    print(
        "raw related-only Decisions:",
        raw_related_only_decisions,
    )
    print(
        "filtered related Decisions:",
        filtered_decisions,
    )
    print(
        "effective Decisions:",
        effective_decisions,
    )

    main_exact = (
        len(main_rows)
        == EXPECTED_MAIN_COUNT
        and main_types
        == EXPECTED_MAIN_TYPES
    )

    excluded_decisions_exact = (
        raw_related_only_decisions
        == EXPECTED_EXCLUDED_DECISIONS
        and filtered_decisions
        == []
    )

    filtered_related_exact = (
        len(filtered_related_rows)
        == EXPECTED_FILTERED_RELATED_COUNT
        and filtered_related_types
        == EXPECTED_FILTERED_RELATED_TYPES
    )

    effective_exact = (
        len(effective_rows)
        == EXPECTED_EFFECTIVE_COUNT
        and effective_types
        == EXPECTED_EFFECTIVE_TYPES
        and effective_decisions
        == []
    )

    print()
    print(
        "MAIN exact and unchanged:",
        main_exact,
    )
    print(
        "Exactly the 3 related Decisions excluded:",
        excluded_decisions_exact,
    )
    print(
        "Filtered RELATED exact 237:",
        filtered_related_exact,
    )
    print(
        "Effective scope exact 256 / zero Decisions:",
        effective_exact,
    )

    print()
    print("4. ACTUAL run() DISPATCH CAPTURE — NO NETWORK")
    print("-" * 120)

    captured: dict[str, Any] = {}

    original_parallel = (
        eli_scraper.scrape_documents_parallel
    )
    original_ensure = (
        config.ensure_directories
    )

    def fake_parallel(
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
        captured["output_path"] = str(
            output_path
        )
        captured["limit"] = limit

        return [
            True
            for _ in range(
                len(df)
            )
        ]

    try:
        eli_scraper.scrape_documents_parallel = (
            fake_parallel
        )
        config.ensure_directories = (
            lambda: None
        )

        run_result = (
            eli_scraper.run(
                df_links,
                proxies=None,
                limit=None,
            )
        )

    finally:
        eli_scraper.scrape_documents_parallel = (
            original_parallel
        )
        config.ensure_directories = (
            original_ensure
        )

    dispatched_df = captured.get(
        "df"
    )

    if not isinstance(
        dispatched_df,
        pd.DataFrame,
    ):
        print(
            "P1-06X16C: HARNESS FAILURE — run() dispatch not captured."
        )
        return 2

    dispatched_rows = tuple_rows(
        dispatched_df
    )
    dispatched_types = type_counts(
        dispatched_rows
    )

    dispatched_decisions = sorted(
        row
        for row in dispatched_rows
        if row[0] == "Decision"
    )

    dispatch_exact = (
        len(dispatched_rows)
        == EXPECTED_EFFECTIVE_COUNT
        and dispatched_types
        == EXPECTED_EFFECTIVE_TYPES
        and dispatched_decisions
        == []
        and len(run_result)
        == EXPECTED_EFFECTIVE_COUNT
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
        "run() result length:",
        len(run_result),
    )
    print(
        "run() exact 256 scope:",
        dispatch_exact,
    )

    print()
    print("5. SYNTHETIC FILTER CONTRACT")
    print("-" * 120)

    synthetic = pd.DataFrame(
        [
            {
                "Related_to_Type":
                    "Regulation",
                "Related_to_Year":
                    2020,
                "Related_to_Number":
                    1,
            },
            {
                "Related_to_Type":
                    " directive ",
                "Related_to_Year":
                    2020,
                "Related_to_Number":
                    2,
            },
            {
                "Related_to_Type":
                    "DECISION",
                "Related_to_Year":
                    2020,
                "Related_to_Number":
                    3,
            },
        ]
    )

    synthetic_result = (
        eli_scraper._related_documents(
            synthetic
        )
        .reset_index(drop=True)
    )

    synthetic_rows = tuple_rows(
        synthetic_result
    )

    synthetic_normalized_types = {
        row[0].strip().casefold()
        for row in synthetic_rows
    }

    synthetic_green = (
        len(synthetic_rows) == 2
        and synthetic_normalized_types
        == {
            "regulation",
            "directive",
        }
        and all(
            row[2] != 3
            for row in synthetic_rows
        )
    )

    print(
        "synthetic returned rows:",
        synthetic_rows,
    )
    print(
        "case/whitespace tolerant Regulation+Directive keep:",
        synthetic_green,
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    checks = {
        "hashes_green":
            hashes_green,
        "patch_isolated":
            patch_isolated,
        "protected_x13_x14_sources_unchanged":
            protected_green,
        "main_scope_unchanged":
            main_exact,
        "exact_three_related_decisions_excluded":
            excluded_decisions_exact,
        "filtered_related_237_exact":
            filtered_related_exact,
        "effective_scope_256_exact":
            effective_exact,
        "run_dispatch_256_exact":
            dispatch_exact,
        "synthetic_filter_contract_green":
            synthetic_green,
    }

    failures = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    for name, passed in checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    EVIDENCE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            "P1-06X16C",
        "status":
            (
                "GREEN"
                if not failures
                else "RED"
            ),
        "checks":
            checks,
        "failures":
            failures,
        "main": {
            "count":
                len(main_rows),
            "type_distribution":
                main_types,
        },
        "raw_related": {
            "count":
                len(raw_related_rows),
            "type_distribution":
                raw_related_types,
            "related_only_decisions":
                serialize_tuples(
                    raw_related_only_decisions
                ),
        },
        "filtered_related": {
            "count":
                len(filtered_related_rows),
            "type_distribution":
                filtered_related_types,
            "decisions":
                serialize_tuples(
                    filtered_decisions
                ),
        },
        "effective": {
            "count":
                len(effective_rows),
            "type_distribution":
                effective_types,
            "decisions":
                serialize_tuples(
                    effective_decisions
                ),
        },
        "run_dispatch": {
            "count":
                len(dispatched_rows),
            "type_distribution":
                dispatched_types,
            "decisions":
                serialize_tuples(
                    dispatched_decisions
                ),
        },
        "changed_named_nodes":
            changed_named,
        "protected_source_checks":
            protected_checks,
        "production_code_modified_by_test":
            False,
        "production_corpus_modified_by_test":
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
        EVIDENCE.relative_to(
            ROOT
        ),
    )
    print(
        "Production code modified by GREEN:",
        False,
    )
    print(
        "Production corpus modified by GREEN:",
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

    if failures:
        print(
            "P1-06X16C POST-PATCH: RED — "
            "do not close X16."
        )
        return 1

    print(
        "P1-06X16C POST-PATCH: GREEN — "
        "related Decisions are excluded; EKB_rpc acquisition scope is "
        "exactly 256 Regulation/Directive documents with X13/X14 preserved."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
