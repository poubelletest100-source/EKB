from __future__ import annotations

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


PHASE = "P1-06V2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06v2"
SUMMARY_JSON = OUTPUT_DIR / "full_excel_effective_run_scope_preflight.json"

U3_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06u3_eli_acquisition_source_audit_green_20260816"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "tests_manual/test_p1_06u3_eli_acquisition_source_responsibility_audit.py":
        "2fa2eddd11e45a9867838b42b3d8f0c5795e18a5969d87a75317048684e1286a",

    "tests_manual/checkpoint_p1_06u3_eli_acquisition_source_audit_green.py":
        "486c7d066c8a75044a6e0c808e81fa02128bd3125c22e3a92efa0f31a7d9202b",

    "tests_manual/test_p1_06v_full_excel_acquisition_preflight.py":
        "541a7b4d506821e47cb7e01bacbf9cd7330bacb1ba2f8ea846111339799fac1d",

    "U3/MANIFEST.json":
        "174b68940c51908c316bb620db7703e17fa26cd0d8b384e657933c828391e849",

    "U3/SHA256SUMS.txt":
        "fd155eb0baf5d57149ecbaf79bf73ea2094e0273cd762233b44d3f1e75a58c79",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",

    "config.py":
        ROOT / "config.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",

    "tests_manual/test_p1_06u3_eli_acquisition_source_responsibility_audit.py":
        ROOT
        / "tests_manual"
        / "test_p1_06u3_eli_acquisition_source_responsibility_audit.py",

    "tests_manual/checkpoint_p1_06u3_eli_acquisition_source_audit_green.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06u3_eli_acquisition_source_audit_green.py",

    "tests_manual/test_p1_06v_full_excel_acquisition_preflight.py":
        ROOT
        / "tests_manual"
        / "test_p1_06v_full_excel_acquisition_preflight.py",

    "U3/MANIFEST.json":
        U3_CHECKPOINT / "MANIFEST.json",

    "U3/SHA256SUMS.txt":
        U3_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def resolve_configured_path(value: Any) -> Path:
    path = Path(value)

    if path.is_absolute():
        return path.resolve()

    return (ROOT / path).resolve()


def normalized_value(value: Any) -> Any:
    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        try:
            value = value.item()
        except Exception:
            pass

    if isinstance(value, float) and value.is_integer():
        return int(value)

    return value


def normalize_type(value: Any) -> str | None:
    if pd.isna(value):
        return None

    text = str(value).strip()

    return text or None


def normalize_int(value: Any) -> int | None:
    if pd.isna(value):
        return None

    try:
        return int(float(value))
    except Exception:
        return None


def tuple_from_values(
    doc_type: Any,
    year: Any,
    number: Any,
) -> tuple[str, int, int] | None:
    normalized_type = normalize_type(doc_type)
    normalized_year = normalize_int(year)
    normalized_number = normalize_int(number)

    if (
        normalized_type is None
        or normalized_year is None
        or normalized_number is None
    ):
        return None

    return (
        normalized_type,
        normalized_year,
        normalized_number,
    )


def celex_from_tuple(
    doc_type: str,
    year: int,
    number: int,
) -> str | None:
    key = doc_type.strip().lower()

    type_code = {
        "regulation": "R",
        "directive": "L",
        "decision": "D",
        "reg": "R",
        "dir": "L",
        "dec": "D",
    }.get(key)

    if type_code is None:
        return None

    return f"3{year:04d}{type_code}{number:04d}"


def validate_explicit_celex(
    df: pd.DataFrame,
    *,
    type_col: str,
    year_col: str,
    number_col: str,
    celex_col: str,
) -> dict[str, Any]:
    checked = 0
    exact = 0
    unsupported_type = []
    mismatches = []
    invalid_tuple = []

    for idx, row in df.iterrows():
        celex_raw = row.get(celex_col)

        if pd.isna(celex_raw) or not str(celex_raw).strip():
            continue

        tup = tuple_from_values(
            row.get(type_col),
            row.get(year_col),
            row.get(number_col),
        )

        if tup is None:
            invalid_tuple.append(
                {
                    "row_index": str(idx),
                    "celex": str(celex_raw).strip(),
                    "type": normalized_value(row.get(type_col)),
                    "year": normalized_value(row.get(year_col)),
                    "number": normalized_value(row.get(number_col)),
                }
            )
            continue

        checked += 1

        expected = celex_from_tuple(*tup)

        if expected is None:
            unsupported_type.append(
                {
                    "row_index": str(idx),
                    "tuple": list(tup),
                    "celex": str(celex_raw).strip(),
                }
            )
            continue

        actual = str(celex_raw).strip().upper()

        if actual == expected:
            exact += 1
        else:
            mismatches.append(
                {
                    "row_index": str(idx),
                    "tuple": list(tup),
                    "expected_celex": expected,
                    "actual_celex": actual,
                }
            )

    return {
        "checked": checked,
        "exact_matches": exact,
        "mismatches": mismatches,
        "unsupported_types": unsupported_type,
        "invalid_tuple_rows": invalid_tuple,
    }


def df_tuple_set(
    df: pd.DataFrame,
    columns: tuple[str, str, str],
) -> tuple[set[tuple[str, int, int]], list[dict[str, Any]]]:
    type_col, year_col, number_col = columns

    tuples: set[tuple[str, int, int]] = set()
    invalid = []

    for idx, row in df.iterrows():
        values = (
            row.get(type_col),
            row.get(year_col),
            row.get(number_col),
        )

        if all(pd.isna(value) for value in values):
            continue

        tup = tuple_from_values(*values)

        if tup is None:
            invalid.append(
                {
                    "row_index": str(idx),
                    "type": normalized_value(values[0]),
                    "year": normalized_value(values[1]),
                    "number": normalized_value(values[2]),
                }
            )
            continue

        tuples.add(tup)

    return tuples, invalid


def tuple_rows(
    tuples: set[tuple[str, int, int]],
) -> list[dict[str, Any]]:
    return [
        {
            "type": doc_type,
            "year": year,
            "number": number,
            "derived_celex": celex_from_tuple(
                doc_type,
                year,
                number,
            ),
        }
        for doc_type, year, number in sorted(
            tuples,
            key=lambda row: (
                row[0].lower(),
                row[1],
                row[2],
            ),
        )
    ]


def type_distribution(
    tuples: set[tuple[str, int, int]],
) -> dict[str, int]:
    counts = Counter(
        doc_type
        for doc_type, _, _ in tuples
    )

    return dict(
        sorted(
            counts.items(),
            key=lambda row: row[0].lower(),
        )
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06V2 - FULL EXCEL EFFECTIVE RUN SCOPE PREFLIGHT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH + U3 SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual

        passed = actual == expected

        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )
        print("  SHA256:", actual)

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. RESOLVE EXACT RUNTIME INPUT")
    print("=" * 120)

    configured_raw = config.RTS_LINKS_FILE
    configured_path = resolve_configured_path(
        configured_raw
    )

    print(
        "config.RTS_LINKS_FILE raw:",
        repr(configured_raw),
    )
    print(
        "Resolved runtime input:",
        configured_path,
    )
    print(
        "Exists:",
        configured_path.is_file(),
    )

    if not configured_path.is_file():
        raise FileNotFoundError(
            configured_path
        )

    if configured_path.name.startswith("~$"):
        raise RuntimeError(
            "Configured runtime input is an Excel lock/temp file."
        )

    print(
        "Runtime input SHA256:",
        digest(configured_path),
    )
    print(
        "Runtime input size:",
        configured_path.stat().st_size,
    )

    print()
    print("=" * 120)
    print("3. READ EXACTLY AS main.py DOES")
    print("=" * 120)

    df = pd.read_excel(
        configured_path,
        engine="openpyxl",
    )

    print(
        "Rows:",
        len(df),
    )
    print(
        "Columns:",
        list(df.columns),
    )

    required_main = {
        "Type",
        "Year",
        "Number",
    }

    required_related = {
        "Related_to_Type",
        "Related_to_Year",
        "Related_to_Number",
    }

    missing_main = sorted(
        required_main
        - set(df.columns)
    )

    missing_related = sorted(
        required_related
        - set(df.columns)
    )

    print(
        "Missing main columns:",
        missing_main,
    )
    print(
        "Missing related columns:",
        missing_related,
    )

    if missing_main:
        raise RuntimeError(
            f"Missing main columns: {missing_main}"
        )

    print()
    print("=" * 120)
    print("4. REPRODUCE eli_scraper.run() EFFECTIVE SCOPE")
    print("=" * 120)

    main_df = (
        df[
            [
                "Type",
                "Year",
                "Number",
            ]
        ]
        .drop_duplicates()
    )

    related_df = eli_scraper._related_documents(
        df
    )

    all_docs_df = (
        pd.concat(
            [
                main_df,
                related_df,
            ],
            ignore_index=True,
        )
        .drop_duplicates()
    )

    main_tuples, main_invalid = df_tuple_set(
        main_df,
        (
            "Type",
            "Year",
            "Number",
        ),
    )

    related_tuples, related_invalid = df_tuple_set(
        related_df,
        (
            "Type",
            "Year",
            "Number",
        ),
    )

    effective_tuples, effective_invalid = df_tuple_set(
        all_docs_df,
        (
            "Type",
            "Year",
            "Number",
        ),
    )

    related_only = (
        related_tuples
        - main_tuples
    )

    overlap = (
        related_tuples
        & main_tuples
    )

    print(
        "Main unique tuples:",
        len(main_tuples),
    )
    print(
        "Related unique tuples:",
        len(related_tuples),
    )
    print(
        "Related-only tuples:",
        len(related_only),
    )
    print(
        "Main/related overlap:",
        len(overlap),
    )
    print(
        "EFFECTIVE UNIQUE DOCUMENTS:",
        len(effective_tuples),
    )
    print(
        "Main invalid tuples:",
        len(main_invalid),
    )
    print(
        "Related invalid tuples:",
        len(related_invalid),
    )
    print(
        "Effective invalid tuples:",
        len(effective_invalid),
    )
    print(
        "Effective type distribution:",
        type_distribution(
            effective_tuples
        ),
    )

    print()
    print("MAIN TUPLES:")
    print(
        json.dumps(
            tuple_rows(main_tuples),
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("RELATED-ONLY TUPLES:")
    print(
        json.dumps(
            tuple_rows(related_only),
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("5. EXPLICIT CELEX ↔ TUPLE CONSISTENCY")
    print("=" * 120)

    main_celex_validation = None

    if "CELEX" in df.columns:
        main_celex_validation = validate_explicit_celex(
            df,
            type_col="Type",
            year_col="Year",
            number_col="Number",
            celex_col="CELEX",
        )

    related_celex_validation = None

    if (
        not missing_related
        and "Related_to_CELEX" in df.columns
    ):
        related_celex_validation = validate_explicit_celex(
            df,
            type_col="Related_to_Type",
            year_col="Related_to_Year",
            number_col="Related_to_Number",
            celex_col="Related_to_CELEX",
        )

    print(
        "Main CELEX validation:"
    )
    print(
        json.dumps(
            main_celex_validation,
            ensure_ascii=False,
            indent=2,
        )
    )

    print(
        "Related CELEX validation:"
    )
    print(
        json.dumps(
            related_celex_validation,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("6. COMPARE OPTIONAL ROOT SOURCE WORKBOOK")
    print("=" * 120)

    root_source = (
        ROOT
        / "TEXTS_EURLEX.xlsx"
    )

    source_comparison = {
        "present":
            root_source.is_file(),
    }

    if root_source.is_file():
        source_df = pd.read_excel(
            root_source,
            sheet_name="SOURCE",
            engine="openpyxl",
        )

        source_tuples, source_invalid = df_tuple_set(
            source_df,
            (
                "Type",
                "Year",
                "Number",
            ),
        )

        source_celex_validation = None

        if "CELEX" in source_df.columns:
            source_celex_validation = validate_explicit_celex(
                source_df,
                type_col="Type",
                year_col="Year",
                number_col="Number",
                celex_col="CELEX",
            )

        source_comparison.update(
            {
                "sha256":
                    digest(
                        root_source
                    ),

                "rows":
                    len(
                        source_df
                    ),

                "unique_tuples":
                    len(
                        source_tuples
                    ),

                "invalid_tuples":
                    source_invalid,

                "celex_validation":
                    source_celex_validation,

                "tuple_only_in_source":
                    tuple_rows(
                        source_tuples
                        - main_tuples
                    ),

                "tuple_only_in_runtime_main":
                    tuple_rows(
                        main_tuples
                        - source_tuples
                    ),
            }
        )

    print(
        json.dumps(
            source_comparison,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("7. INPUT TEMP/LOCK FILES")
    print("=" * 120)

    lock_files = sorted(
        [
            path
            for path in ROOT.rglob("~$*.xlsx")
            if path.is_file()
        ],
        key=lambda path: str(path).lower(),
    )

    print(
        json.dumps(
            [
                str(
                    path.relative_to(ROOT)
                )
                for path in lock_files
            ],
            ensure_ascii=False,
            indent=2,
        )
    )

    final_hashes = {
        name:
            digest(path)
        for name, path in HASH_PATHS.items()
    }

    main_mismatches = (
        []
        if main_celex_validation is None
        else main_celex_validation[
            "mismatches"
        ]
    )

    related_mismatches = (
        []
        if related_celex_validation is None
        else related_celex_validation[
            "mismatches"
        ]
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "configured_runtime_input_exists":
            configured_path.is_file(),

        "configured_runtime_input_not_lockfile":
            not configured_path.name.startswith("~$"),

        "main_contract_present":
            not missing_main,

        "related_contract_present":
            not missing_related,

        "effective_scope_nonempty":
            len(effective_tuples) > 0,

        "main_invalid_tuples_0":
            main_invalid == [],

        "related_invalid_tuples_0":
            related_invalid == [],

        "effective_invalid_tuples_0":
            effective_invalid == [],

        "main_celex_tuple_mismatches_0":
            main_mismatches == [],

        "related_celex_tuple_mismatches_0":
            related_mismatches == [],

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "acquisition_not_started":
            True,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Resolve the exact config.RTS_LINKS_FILE used by main.py, "
                "reproduce eli_scraper.run() scope exactly as main + "
                "_related_documents + concat/drop_duplicates, quantify the "
                "effective unique documents, and validate explicit CELEX "
                "against Type/Year/Number before any network acquisition."
            ),

        "runtime_input": {
            "configured_raw":
                str(
                    configured_raw
                ),

            "resolved_path":
                str(
                    configured_path
                ),

            "sha256":
                digest(
                    configured_path
                ),

            "rows":
                len(
                    df
                ),

            "columns":
                list(
                    df.columns
                ),
        },

        "effective_scope": {
            "main_unique_tuples":
                len(
                    main_tuples
                ),

            "related_unique_tuples":
                len(
                    related_tuples
                ),

            "related_only_tuples":
                len(
                    related_only
                ),

            "main_related_overlap":
                len(
                    overlap
                ),

            "effective_unique_documents":
                len(
                    effective_tuples
                ),

            "type_distribution":
                type_distribution(
                    effective_tuples
                ),

            "main_tuples":
                tuple_rows(
                    main_tuples
                ),

            "related_only":
                tuple_rows(
                    related_only
                ),
        },

        "invalid_tuples": {
            "main":
                main_invalid,

            "related":
                related_invalid,

            "effective":
                effective_invalid,
        },

        "celex_consistency": {
            "main":
                main_celex_validation,

            "related":
                related_celex_validation,
        },

        "root_source_comparison":
            source_comparison,

        "lock_files":
            [
                str(
                    path.relative_to(ROOT)
                )
                for path in lock_files
            ],

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_preflight_green":
            not failing,

        "acquisition_started":
            False,

        "production_code_modified":
            False,

        "network_used":
            False,

        "closure_decision":
            (
                "STILL DEFERRED UNTIL FULL EXCEL CELEX "
                "ACQUISITION AND FAILURE ANALYSIS"
            ),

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
    )

    print()
    print("=" * 120)
    print("8. ASSERTIONS")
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
    print("9. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06V2 effective full-run preflight:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )

    print(
        "Runtime input:",
        configured_path,
    )

    print(
        "Effective unique documents:",
        len(
            effective_tuples
        ),
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Acquisition started:",
        False,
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
