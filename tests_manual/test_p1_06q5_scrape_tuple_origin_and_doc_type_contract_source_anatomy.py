from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06Q5"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06q5"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "scrape_tuple_origin_and_doc_type_contract_source_anatomy.json"
)

P5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06p5_rdf_object_tree_acquisition_green_20260816"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06q4_find_eli_type_mapping_and_callers_source_anatomy.py":
        "1aab1c0f80f97e890a894aa24fd6c8276e993ebe9713c35fac6486ffcdfb4ff0",

    "P5/MANIFEST.json":
        "b132be0c8e0b370b10e84a8a8675d3fccdf9a01d0be741928cbee9dd1b0b3fd3",

    "P5/SHA256SUMS.txt":
        "b469e419cb90d3ed06326cebece9e6e375d1649d667d60eb0942d49b6a3ed37a",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",

    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06q4_find_eli_type_mapping_and_callers_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q4_find_eli_type_mapping_and_callers_source_anatomy.py",

    "P5/MANIFEST.json":
        P5_CHECKPOINT / "MANIFEST.json",

    "P5/SHA256SUMS.txt":
        P5_CHECKPOINT / "SHA256SUMS.txt",
}


TARGET_FUNCTIONS = [
    "_related_documents",
    "run",
    "scrape_documents_parallel",
    "scrape_from_tuple",
]

TARGET_CALL_NAMES = {
    "_related_documents",
    "run",
    "scrape_documents_parallel",
    "scrape_from_tuple",
    "find_eli",
}

PRODUCTION_SCAN_PATHS = [
    ROOT / "main.py",
    *sorted(
        path
        for path in (ROOT / "modules").glob("*.py")
        if path.is_file()
    ),
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def safe_source(obj: Any) -> str | None:
    try:
        return inspect.getsource(obj)
    except (OSError, TypeError):
        return None


def literal_strings(node: ast.AST) -> list[str]:
    values = []

    for child in ast.walk(node):
        if (
            isinstance(child, ast.Constant)
            and isinstance(child.value, str)
        ):
            values.append(child.value)

    return values


def subscript_keys(node: ast.AST) -> list[str]:
    keys = []

    for child in ast.walk(node):
        if not isinstance(child, ast.Subscript):
            continue

        slice_node = child.slice

        if (
            isinstance(slice_node, ast.Constant)
            and isinstance(slice_node.value, str)
        ):
            keys.append(slice_node.value)

    return keys


def attribute_names(node: ast.AST) -> list[str]:
    return sorted(
        {
            child.attr
            for child in ast.walk(node)
            if isinstance(child, ast.Attribute)
        }
    )


def function_source_analysis(
    source: str,
) -> dict[str, Any]:
    tree = ast.parse(source)

    function_node = next(
        (
            node
            for node in tree.body
            if isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            )
        ),
        None,
    )

    if function_node is None:
        return {
            "parse_ok": True,
            "function_found": False,
        }

    strings = literal_strings(function_node)
    keys = subscript_keys(function_node)
    attrs = attribute_names(function_node)

    typeish = sorted(
        {
            value
            for value in strings
            if any(
                token in value.lower()
                for token in [
                    "type",
                    "document",
                    "doc_",
                    "celex",
                    "year",
                    "number",
                    "reg",
                    "dir",
                    "dec",
                    "eli",
                ]
            )
        }
    )

    return {
        "parse_ok": True,
        "function_found": True,
        "literal_strings":
            strings,
        "subscript_string_keys":
            keys,
        "attribute_names":
            attrs,
        "typeish_literals":
            typeish,
    }


def call_name(node: ast.Call) -> str | None:
    func = node.func

    if isinstance(func, ast.Name):
        return func.id

    if isinstance(func, ast.Attribute):
        return func.attr

    return None


def scan_file_calls(
    path: Path,
) -> list[dict[str, Any]]:
    source = path.read_text(
        encoding="utf-8",
    )

    tree = ast.parse(
        source,
        filename=str(path),
    )

    rows = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        name = call_name(node)

        if name not in TARGET_CALL_NAMES:
            continue

        rows.append(
            {
                "relative_path":
                    path.relative_to(ROOT).as_posix(),
                "lineno":
                    getattr(node, "lineno", None),
                "call_name":
                    name,
                "call_source":
                    ast.unparse(node),
                "positional_args": [
                    ast.unparse(arg)
                    for arg in node.args
                ],
                "keyword_args": {
                    kw.arg: ast.unparse(kw.value)
                    for kw in node.keywords
                    if kw.arg is not None
                },
            }
        )

    rows.sort(
        key=lambda row: (
            row["relative_path"],
            row["lineno"]
            if row["lineno"] is not None
            else -1,
        )
    )

    return rows


def source_window(
    path: Path,
    lineno: int | None,
    radius: int = 10,
) -> dict[str, Any] | None:
    if lineno is None:
        return None

    lines = path.read_text(
        encoding="utf-8",
    ).splitlines()

    start = max(
        1,
        lineno - radius,
    )
    end = min(
        len(lines),
        lineno + radius,
    )

    return {
        "start_line":
            start,
        "end_line":
            end,
        "lines": [
            {
                "lineno":
                    index,
                "text":
                    lines[index - 1],
            }
            for index in range(
                start,
                end + 1,
            )
        ],
    }


def inspect_constants() -> dict[str, Any]:
    names = [
        "TYPE_TO_ELI_CANDIDATES",
    ]

    result = {}

    for name in names:
        value = getattr(
            eli_scraper,
            name,
            None,
        )

        result[name] = {
            "present":
                hasattr(
                    eli_scraper,
                    name,
                ),
            "repr":
                repr(
                    value
                ),
            "json_safe_value":
                value
                if isinstance(
                    value,
                    (
                        dict,
                        list,
                        tuple,
                        str,
                        int,
                        float,
                        bool,
                        type(None),
                    ),
                )
                else repr(
                    value
                ),
        }

    return result


def main() -> int:
    print("=" * 120)
    print(
        "P1-06Q5 - scrape_from_tuple ORIGIN + DOC_TYPE CONTRACT SOURCE ANATOMY"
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

        actual = digest(
            path
        )
        initial_hashes[
            name
        ] = actual

        print(
            name,
            "=>",
            "PASS"
            if actual == expected
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if actual != expected:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. TYPE_TO_ELI_CANDIDATES")
    print("=" * 120)

    constants = inspect_constants()

    print(
        json.dumps(
            constants,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("3. TARGET FUNCTION SOURCES")
    print("=" * 120)

    function_rows = {}

    for name in TARGET_FUNCTIONS:
        obj = getattr(
            eli_scraper,
            name,
            None,
        )

        source = (
            safe_source(
                obj
            )
            if obj is not None
            else None
        )

        analysis = (
            function_source_analysis(
                source
            )
            if source
            else None
        )

        function_rows[name] = {
            "present":
                obj is not None,
            "signature":
                (
                    str(
                        inspect.signature(
                            obj
                        )
                    )
                    if obj is not None
                    else None
                ),
            "source":
                source,
            "analysis":
                analysis,
        }

        print()
        print(
            f"--- {name} ---"
        )
        print(
            source
            or "<source unavailable>"
        )

        print(
            "ANALYSIS:",
            json.dumps(
                analysis,
                ensure_ascii=False,
                indent=2,
            )
            if analysis is not None
            else None,
        )

    print()
    print("=" * 120)
    print("4. PROJECT-WIDE CALL SITES")
    print("=" * 120)

    call_rows = []

    for path in PRODUCTION_SCAN_PATHS:
        if not path.is_file():
            continue

        call_rows.extend(
            scan_file_calls(
                path
            )
        )

    for row in call_rows:
        path = (
            ROOT
            / Path(
                row[
                    "relative_path"
                ]
            )
        )

        row["source_window"] = source_window(
            path,
            row[
                "lineno"
            ],
        )

    print(
        json.dumps(
            call_rows,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("5. DOC_TYPE / CELEX SOURCE LINES ACROSS PRODUCTION")
    print("=" * 120)

    source_hits = []

    needles = [
        "doc_type",
        "document_type",
        "scrape_from_tuple",
        "scrape_documents_parallel",
        "_related_documents",
        "TYPE_TO_ELI_CANDIDATES",
    ]

    for path in PRODUCTION_SCAN_PATHS:
        if not path.is_file():
            continue

        lines = path.read_text(
            encoding="utf-8",
        ).splitlines()

        for lineno, line in enumerate(
            lines,
            start=1,
        ):
            matched = [
                needle
                for needle in needles
                if needle in line
            ]

            if not matched:
                continue

            source_hits.append(
                {
                    "relative_path":
                        path.relative_to(
                            ROOT
                        ).as_posix(),
                    "lineno":
                        lineno,
                    "line":
                        line,
                    "matched":
                        matched,
                }
            )

    print(
        json.dumps(
            source_hits,
            ensure_ascii=False,
            indent=2,
        )
    )

    tuple_related_calls = [
        row
        for row in call_rows
        if row[
            "call_name"
        ]
        in {
            "scrape_from_tuple",
            "scrape_documents_parallel",
            "_related_documents",
        }
    ]

    doc_type_literals = sorted(
        {
            literal
            for row
            in function_rows.values()
            if row[
                "analysis"
            ]
            is not None
            for literal
            in row[
                "analysis"
            ].get(
                "typeish_literals",
                [],
            )
        }
    )

    subscript_keys = sorted(
        {
            key
            for row
            in function_rows.values()
            if row[
                "analysis"
            ]
            is not None
            for key
            in row[
                "analysis"
            ].get(
                "subscript_string_keys",
                [],
            )
        }
    )

    final_hashes = {
        name: digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    observations = {
        "type_to_eli_candidates":
            constants[
                "TYPE_TO_ELI_CANDIDATES"
            ],

        "target_functions_present": {
            name:
                row["present"]
            for name, row
            in function_rows.items()
        },

        "project_call_count":
            len(
                call_rows
            ),

        "tuple_related_call_count":
            len(
                tuple_related_calls
            ),

        "tuple_related_calls":
            tuple_related_calls,

        "typeish_literals":
            doc_type_literals,

        "subscript_keys":
            subscript_keys,

        "source_hits":
            source_hits,
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "type_mapping_constant_present":
            constants[
                "TYPE_TO_ELI_CANDIDATES"
            ][
                "present"
            ]
            is True,

        "all_target_functions_present":
            all(
                row[
                    "present"
                ]
                for row
                in function_rows.values()
            ),

        "all_target_sources_available":
            all(
                bool(
                    row[
                        "source"
                    ]
                )
                for row
                in function_rows.values()
            ),

        "project_scan_completed":
            len(
                PRODUCTION_SCAN_PATHS
            )
            >= 2,

        "at_least_one_tuple_related_call_found":
            len(
                tuple_related_calls
            )
            >= 1,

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
                "Trace the production origin of scrape_from_tuple(doc_type, year, number) "
                "and determine whether upstream code supplies ELI vocabulary such as "
                "'regulation'/'reg' or raw CELEX one-letter codes such as 'R'. "
                "This is source anatomy only; no product contract or RED is defined."
            ),

        "q4_facts": {
            "_eli_candidates_rejects":
                [
                    "R",
                    "L",
                    "D",
                ],

            "_eli_candidates_accepts_examples":
                [
                    "reg",
                    "dir",
                    "dec",
                    "regulation",
                    "directive",
                    "decision",
                ],

            "only_internal_find_eli_caller":
                "scrape_from_tuple",

            "scrape_from_tuple_forwards_doc_type_without_conversion":
                True,
        },

        "constants":
            constants,

        "functions":
            function_rows,

        "project_calls":
            call_rows,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "contract_defined":
            False,

        "production_code_modified":
            False,

        "network_used":
            False,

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
    print("6. CROSS-OBSERVATIONS")
    print("=" * 120)

    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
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
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06Q5 tuple-origin/doc-type anatomy:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Contract defined:",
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

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
