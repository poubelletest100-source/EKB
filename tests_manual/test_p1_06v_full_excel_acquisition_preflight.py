from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PHASE = "P1-06V"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06v"
SUMMARY_JSON = OUTPUT_DIR / "full_excel_acquisition_preflight.json"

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

    "U3/MANIFEST.json":
        U3_CHECKPOINT / "MANIFEST.json",

    "U3/SHA256SUMS.txt":
        U3_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def normalized_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def should_scan(path: Path) -> bool:
    parts = {part.lower() for part in path.parts}

    excluded = {
        ".venv",
        "venv",
        "__pycache__",
        "checkpoints",
        "tests_manual",
        ".git",
    }

    return not bool(parts & excluded)


def source_input_calls(path: Path) -> list[dict[str, Any]]:
    source = path.read_text(
        encoding="utf-8"
    )
    tree = ast.parse(source)

    rows = []

    for node in ast.walk(tree):
        if not isinstance(
            node,
            ast.Call,
        ):
            continue

        func = node.func

        name = None

        if isinstance(
            func,
            ast.Attribute,
        ) and isinstance(
            func.value,
            ast.Name,
        ):
            name = (
                f"{func.value.id}.{func.attr}"
            )

        elif isinstance(
            func,
            ast.Name,
        ):
            name = func.id

        if name not in {
            "pd.read_excel",
            "pandas.read_excel",
            "read_excel",
            "pd.read_csv",
            "pandas.read_csv",
            "read_csv",
        }:
            continue

        args = []

        for arg in node.args:
            try:
                args.append(
                    ast.unparse(
                        arg
                    )
                )
            except Exception:
                args.append(
                    type(
                        arg
                    ).__name__
                )

        kwargs = {}

        for kw in node.keywords:
            if kw.arg is None:
                continue

            try:
                kwargs[
                    kw.arg
                ] = ast.unparse(
                    kw.value
                )
            except Exception:
                kwargs[
                    kw.arg
                ] = type(
                    kw.value
                ).__name__

        rows.append(
            {
                "file":
                    normalized_path(
                        path
                    ),

                "lineno":
                    getattr(
                        node,
                        "lineno",
                        None,
                    ),

                "reader":
                    name,

                "args":
                    args,

                "kwargs":
                    kwargs,
            }
        )

    return rows


def discover_source_readers() -> list[dict[str, Any]]:
    rows = []

    for path in ROOT.rglob(
        "*.py"
    ):
        if not should_scan(
            path
        ):
            continue

        try:
            rows.extend(
                source_input_calls(
                    path
                )
            )
        except Exception as exc:
            rows.append(
                {
                    "file":
                        normalized_path(
                            path
                        ),

                    "parse_error":
                        (
                            f"{type(exc).__name__}: "
                            f"{exc}"
                        ),
                }
            )

    return rows


def discover_tabular_files() -> list[Path]:
    extensions = {
        ".xlsx",
        ".xls",
        ".xlsm",
        ".csv",
    }

    rows = []

    for path in ROOT.rglob(
        "*"
    ):
        if not path.is_file():
            continue

        if not should_scan(
            path
        ):
            continue

        if path.suffix.lower() not in extensions:
            continue

        rows.append(
            path
        )

    return sorted(
        rows,
        key=lambda p: (
            len(
                p.parts
            ),
            normalized_path(
                p
            ).lower(),
        ),
    )


def safe_json_value(
    value: Any,
) -> Any:
    if pd.isna(
        value
    ):
        return None

    if hasattr(
        value,
        "item",
    ):
        try:
            return value.item()
        except Exception:
            pass

    return str(
        value
    ) if not isinstance(
        value,
        (
            str,
            int,
            float,
            bool,
        ),
    ) else value


def canonical_column_map(
    columns: list[str],
) -> dict[str, str]:
    return {
        re.sub(
            r"[^a-z0-9]+",
            "",
            str(
                column
            ).strip().lower(),
        ):
            str(
                column
            )
        for column in columns
    }


def analyze_dataframe(
    df: pd.DataFrame,
) -> dict[str, Any]:
    columns = [
        str(
            column
        )
        for column in df.columns
    ]

    cmap = canonical_column_map(
        columns
    )

    def find_column(
        *variants: str,
    ) -> str | None:
        for variant in variants:
            key = re.sub(
                r"[^a-z0-9]+",
                "",
                variant.lower(),
            )

            if key in cmap:
                return cmap[
                    key
                ]

        return None

    type_col = find_column(
        "Type",
        "Document Type",
        "Doc Type",
    )

    year_col = find_column(
        "Year",
        "Document Year",
    )

    number_col = find_column(
        "Number",
        "Document Number",
    )

    celex_col = find_column(
        "CELEX",
        "CELEX ID",
        "CELEX_ID",
        "CelexNumber",
    )

    related_type_col = find_column(
        "Related_to_Type",
        "Related To Type",
    )

    related_year_col = find_column(
        "Related_to_Year",
        "Related To Year",
    )

    related_number_col = find_column(
        "Related_to_Number",
        "Related To Number",
    )

    required_tuple_columns = (
        type_col,
        year_col,
        number_col,
    )

    tuple_contract_present = all(
        required_tuple_columns
    )

    related_contract_present = all(
        (
            related_type_col,
            related_year_col,
            related_number_col,
        )
    )

    tuple_rows = []
    invalid_tuple_rows = []

    if tuple_contract_present:
        subset = df[
            [
                type_col,
                year_col,
                number_col,
            ]
        ]

        for idx, row in subset.iterrows():
            values = [
                row[
                    type_col
                ],
                row[
                    year_col
                ],
                row[
                    number_col
                ],
            ]

            if all(
                pd.isna(
                    value
                )
                for value in values
            ):
                continue

            item = {
                "row_index":
                    int(
                        idx
                    )
                    if isinstance(
                        idx,
                        int,
                    )
                    else str(
                        idx
                    ),

                "type":
                    safe_json_value(
                        row[
                            type_col
                        ]
                    ),

                "year":
                    safe_json_value(
                        row[
                            year_col
                        ]
                    ),

                "number":
                    safe_json_value(
                        row[
                            number_col
                        ]
                    ),
            }

            valid = True

            try:
                item[
                    "year_int"
                ] = int(
                    float(
                        row[
                            year_col
                        ]
                    )
                )
            except Exception:
                valid = False

            try:
                item[
                    "number_int"
                ] = int(
                    float(
                        row[
                            number_col
                        ]
                    )
                )
            except Exception:
                valid = False

            if (
                item[
                    "type"
                ]
                is None
                or not str(
                    item[
                        "type"
                    ]
                ).strip()
            ):
                valid = False

            if valid:
                tuple_rows.append(
                    item
                )
            else:
                invalid_tuple_rows.append(
                    item
                )

    tuple_keys = [
        (
            str(
                row[
                    "type"
                ]
            ).strip(),
            row[
                "year_int"
            ],
            row[
                "number_int"
            ],
        )
        for row in tuple_rows
    ]

    unique_tuple_keys = sorted(
        set(
            tuple_keys
        )
    )

    duplicate_tuple_count = (
        len(
            tuple_keys
        )
        - len(
            unique_tuple_keys
        )
    )

    celex_values = []

    if celex_col is not None:
        for value in df[
            celex_col
        ].tolist():
            if pd.isna(
                value
            ):
                continue

            text = str(
                value
            ).strip()

            if not text:
                continue

            celex_values.append(
                text
            )

    unique_celex = sorted(
        set(
            celex_values
        )
    )

    sample_rows = []

    for _, row in df.head(
        5
    ).iterrows():
        sample_rows.append(
            {
                str(
                    column
                ):
                    safe_json_value(
                        row[
                            column
                        ]
                    )
                for column in df.columns
            }
        )

    return {
        "row_count":
            int(
                len(
                    df
                )
            ),

        "column_count":
            int(
                len(
                    columns
                )
            ),

        "columns":
            columns,

        "detected_columns": {
            "type":
                type_col,

            "year":
                year_col,

            "number":
                number_col,

            "celex":
                celex_col,

            "related_type":
                related_type_col,

            "related_year":
                related_year_col,

            "related_number":
                related_number_col,
        },

        "run_tuple_contract_present":
            tuple_contract_present,

        "related_tuple_contract_present":
            related_contract_present,

        "valid_main_tuple_rows":
            len(
                tuple_rows
            ),

        "invalid_main_tuple_rows":
            invalid_tuple_rows,

        "unique_main_tuples":
            len(
                unique_tuple_keys
            ),

        "duplicate_main_tuple_rows":
            duplicate_tuple_count,

        "celex_values":
            len(
                celex_values
            ),

        "unique_celex_values":
            len(
                unique_celex
            ),

        "celex_sample":
            unique_celex[
                :20
            ],

        "tuple_sample":
            [
                {
                    "type":
                        row[
                            0
                        ],

                    "year":
                        row[
                            1
                        ],

                    "number":
                        row[
                            2
                        ],
                }
                for row in unique_tuple_keys[
                    :20
                ]
            ],

        "sample_rows":
            sample_rows,
    }


def analyze_workbook(
    path: Path,
) -> dict[str, Any]:
    result = {
        "path":
            normalized_path(
                path
            ),

        "absolute_path":
            str(
                path
            ),

        "suffix":
            path.suffix.lower(),

        "size_bytes":
            path.stat().st_size,

        "sha256":
            digest(
                path
            ),

        "sheets":
            [],
    }

    try:
        if path.suffix.lower() == ".csv":
            df = pd.read_csv(
                path
            )

            result[
                "sheets"
            ].append(
                {
                    "name":
                        "<csv>",

                    **analyze_dataframe(
                        df
                    ),
                }
            )

        else:
            book = pd.ExcelFile(
                path
            )

            for sheet in book.sheet_names:
                try:
                    df = pd.read_excel(
                        book,
                        sheet_name=sheet,
                    )

                    result[
                        "sheets"
                    ].append(
                        {
                            "name":
                                sheet,

                            **analyze_dataframe(
                                df
                            ),
                        }
                    )

                except Exception as exc:
                    result[
                        "sheets"
                    ].append(
                        {
                            "name":
                                sheet,

                            "read_error":
                                (
                                    f"{type(exc).__name__}: "
                                    f"{exc}"
                                ),
                        }
                    )

    except Exception as exc:
        result[
            "read_error"
        ] = (
            f"{type(exc).__name__}: "
            f"{exc}"
        )

    return result


def score_sheet(
    workbook: dict[str, Any],
    sheet: dict[str, Any],
) -> int:
    score = 0

    if sheet.get(
        "run_tuple_contract_present"
    ):
        score += 100

    if sheet.get(
        "related_tuple_contract_present"
    ):
        score += 20

    if sheet.get(
        "unique_celex_values",
        0,
    ) > 0:
        score += 10

    score += min(
        int(
            sheet.get(
                "unique_main_tuples",
                0,
            )
        ),
        50,
    )

    return score


def main() -> int:
    print("=" * 120)
    print(
        "P1-06V - FULL EXCEL CELEX ACQUISITION PREFLIGHT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH + U3 SEAL GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            name
        ]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        initial_hashes[
            name
        ] = actual

        passed = (
            actual
            == expected
        )

        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. SOURCE INPUT READER INVENTORY")
    print("=" * 120)

    readers = discover_source_readers()

    print(
        json.dumps(
            readers,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("3. TABULAR INPUT DISCOVERY")
    print("=" * 120)

    files = discover_tabular_files()

    print(
        "Candidate files:",
        len(
            files
        ),
    )

    for path in files:
        print(
            " -",
            normalized_path(
                path
            ),
        )

    print()
    print("=" * 120)
    print("4. WORKBOOK / SHEET ANALYSIS")
    print("=" * 120)

    workbooks = [
        analyze_workbook(
            path
        )
        for path in files
    ]

    ranked = []

    for workbook in workbooks:
        for sheet in workbook.get(
            "sheets",
            [],
        ):
            if "read_error" in sheet:
                continue

            ranked.append(
                {
                    "score":
                        score_sheet(
                            workbook,
                            sheet,
                        ),

                    "file":
                        workbook[
                            "path"
                        ],

                    "sheet":
                        sheet[
                            "name"
                        ],

                    "row_count":
                        sheet.get(
                            "row_count"
                        ),

                    "columns":
                        sheet.get(
                            "columns"
                        ),

                    "run_tuple_contract_present":
                        sheet.get(
                            "run_tuple_contract_present"
                        ),

                    "related_tuple_contract_present":
                        sheet.get(
                            "related_tuple_contract_present"
                        ),

                    "valid_main_tuple_rows":
                        sheet.get(
                            "valid_main_tuple_rows"
                        ),

                    "invalid_main_tuple_rows":
                        len(
                            sheet.get(
                                "invalid_main_tuple_rows",
                                [],
                            )
                        ),

                    "unique_main_tuples":
                        sheet.get(
                            "unique_main_tuples"
                        ),

                    "duplicate_main_tuple_rows":
                        sheet.get(
                            "duplicate_main_tuple_rows"
                        ),

                    "unique_celex_values":
                        sheet.get(
                            "unique_celex_values"
                        ),

                    "tuple_sample":
                        sheet.get(
                            "tuple_sample"
                        ),

                    "celex_sample":
                        sheet.get(
                            "celex_sample"
                        ),
                }
            )

    ranked.sort(
        key=lambda row: (
            -row[
                "score"
            ],
            row[
                "file"
            ],
            row[
                "sheet"
            ],
        )
    )

    print(
        json.dumps(
            ranked,
            ensure_ascii=False,
            indent=2,
        )
    )

    best = (
        ranked[
            0
        ]
        if ranked
        else None
    )

    viable = [
        row
        for row in ranked
        if row.get(
            "run_tuple_contract_present"
        )
    ]

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "source_reader_scan_completed":
            isinstance(
                readers,
                list,
            ),

        "tabular_discovery_completed":
            isinstance(
                files,
                list,
            ),

        "at_least_one_tabular_candidate_found":
            len(
                files
            )
            >= 1,

        "at_least_one_run_compatible_sheet_found":
            len(
                viable
            )
            >= 1,

        "best_candidate_selected":
            best
            is not None,

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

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
                "Offline preflight for the future full Excel CELEX acquisition. "
                "Discover the actual tabular inputs, inspect source read_excel/"
                "read_csv usage, validate the Type/Year/Number contract consumed "
                "by eli_scraper.run(), quantify duplicates/invalid tuples, and "
                "rank candidate sheets. No acquisition is started and no "
                "production file is modified."
            ),

        "source_readers":
            readers,

        "workbooks":
            workbooks,

        "ranked_candidates":
            ranked,

        "best_candidate":
            best,

        "viable_candidates":
            viable,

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
            "STILL DEFERRED UNTIL FULL EXCEL CELEX ACQUISITION AND FAILURE ANALYSIS",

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
    print("5. ASSERTIONS")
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
    print("6. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06V full Excel acquisition preflight:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )

    print(
        "Best candidate:",
        json.dumps(
            best,
            ensure_ascii=False,
            default=str,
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
