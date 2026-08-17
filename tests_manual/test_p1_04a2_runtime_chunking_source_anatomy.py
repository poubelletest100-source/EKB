from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]

RUNTIME_CHUNKING = ROOT / "modules" / "chunking.py"
SNAPSHOT_CHUNKING = ROOT / "chunking_P1_01B_FINAL.py"
PREVIOUS_CHUNKING = ROOT / "chunking_before_p1_01b.py"
MAIN = ROOT / "main.py"

LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"
FINAL_CHECKPOINT_MANIFEST = (
    ROOT
    / "checkpoints"
    / "p1_03j7_final_green_20260816"
    / "checkpoint_manifest.json"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a2"
OUTPUT_JSON = OUTPUT_DIR / "runtime_chunking_source_anatomy.json"

EXPECTED_HASHES = {
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "checkpoints/p1_03j7_final_green_20260816/checkpoint_manifest.json":
        "ee7776b5542de9f5efb84a15cede9329c1383e790c67168dd75285e4d1431031",
}

SPAN_FIELD_NAMES = {
    "char_start",
    "char_end",
    "start_char",
    "end_char",
    "start_index",
    "end_index",
    "source_start",
    "source_end",
    "offset_start",
    "offset_end",
    "text_start",
    "text_end",
}

REFERENCE_TOKENS = (
    "legal_references",
    "legal_addresses",
    "extract_reference_occurrences",
    "extract_internal_reference_occurrences",
    "extract_external_reference_occurrences",
)

INTERESTING_FUNCTION_HINTS = (
    "chunk",
    "reference",
    "run",
    "json",
    "enrich",
    "discover",
    "relation",
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def parse(path: Path) -> ast.Module:
    return ast.parse(
        path.read_text(
            encoding="utf-8",
            errors="replace",
        ),
        filename=str(path),
    )


def top_level_functions(tree: ast.Module) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    return [
        node
        for node
        in tree.body
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        )
    ]


def imports_inventory(tree: ast.Module) -> list[dict]:
    rows = []

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                rows.append(
                    {
                        "type": "import",
                        "module": alias.name,
                        "name": "",
                        "asname": alias.asname or "",
                        "line": node.lineno,
                    }
                )

        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                rows.append(
                    {
                        "type": "from",
                        "module": node.module or "",
                        "name": alias.name,
                        "asname": alias.asname or "",
                        "line": node.lineno,
                    }
                )

    return rows


def source_segment(source: str, node: ast.AST) -> str:
    segment = ast.get_source_segment(
        source,
        node,
    )
    return segment or ""


def literal_string_keys(node: ast.AST) -> list[str]:
    keys = set()

    for child in ast.walk(node):
        if isinstance(child, ast.Dict):
            for key in child.keys:
                if (
                    isinstance(key, ast.Constant)
                    and isinstance(key.value, str)
                ):
                    keys.add(key.value)

        if isinstance(child, ast.Subscript):
            slice_node = child.slice

            if (
                isinstance(slice_node, ast.Constant)
                and isinstance(slice_node.value, str)
            ):
                keys.add(slice_node.value)

        if isinstance(child, ast.Call):
            for keyword in child.keywords:
                if keyword.arg:
                    keys.add(keyword.arg)

    return sorted(keys)


def attribute_calls(node: ast.AST) -> list[str]:
    calls = []

    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue

        func = child.func

        if isinstance(func, ast.Name):
            calls.append(func.id)

        elif isinstance(func, ast.Attribute):
            parts = []
            current = func

            while isinstance(current, ast.Attribute):
                parts.append(current.attr)
                current = current.value

            if isinstance(current, ast.Name):
                parts.append(current.id)

            calls.append(
                ".".join(
                    reversed(parts)
                )
            )

    return sorted(
        calls
    )


def string_literals(node: ast.AST) -> list[str]:
    values = []

    for child in ast.walk(node):
        if (
            isinstance(child, ast.Constant)
            and isinstance(child.value, str)
        ):
            values.append(child.value)

    return values


def main_imports_runtime_chunking(main_tree: ast.Module) -> dict:
    imports_modules_chunking = False
    imports_direct_chunking = False
    calls_chunking_run = False

    for node in ast.walk(main_tree):
        if isinstance(node, ast.ImportFrom):
            if node.module == "modules":
                if any(
                    alias.name == "chunking"
                    for alias
                    in node.names
                ):
                    imports_modules_chunking = True

        elif isinstance(node, ast.Import):
            if any(
                alias.name == "modules.chunking"
                for alias
                in node.names
            ):
                imports_direct_chunking = True

        elif isinstance(node, ast.Call):
            func = node.func

            if (
                isinstance(func, ast.Attribute)
                and func.attr == "run"
                and isinstance(
                    func.value,
                    ast.Name,
                )
                and func.value.id == "chunking"
            ):
                calls_chunking_run = True

    return {
        "imports_from_modules_chunking":
            imports_modules_chunking,
        "imports_modules_dot_chunking":
            imports_direct_chunking,
        "calls_chunking_run":
            calls_chunking_run,
    }


def function_record(
    source: str,
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> dict:
    keys = literal_string_keys(
        node
    )

    calls = attribute_calls(
        node
    )

    literals = string_literals(
        node
    )

    reference_calls = [
        call
        for call
        in calls
        if any(
            token in call
            for token
            in REFERENCE_TOKENS
        )
    ]

    splitter_calls = [
        call
        for call
        in calls
        if (
            "split" in call.casefold()
            or "RecursiveCharacterTextSplitter"
            in call
        )
    ]

    span_keys = sorted(
        set(
            key
            for key
            in keys
            if key
            in SPAN_FIELD_NAMES
        )
    )

    return {
        "name":
            node.name,
        "line":
            node.lineno,
        "end_line":
            getattr(
                node,
                "end_lineno",
                node.lineno,
            ),
        "args":
            [
                arg.arg
                for arg
                in (
                    list(
                        node.args.posonlyargs
                    )
                    + list(
                        node.args.args
                    )
                    + list(
                        node.args.kwonlyargs
                    )
                )
            ],
        "literal_keys":
            keys,
        "span_keys":
            span_keys,
        "calls":
            calls,
        "reference_calls":
            reference_calls,
        "splitter_calls":
            splitter_calls,
        "path_like_literals":
            sorted(
                set(
                    value
                    for value
                    in literals
                    if (
                        "/" in value
                        or "\\" in value
                        or value.endswith(
                            (
                                ".json",
                                ".jsonl",
                            )
                        )
                    )
                )
            ),
        "source":
            source_segment(
                source,
                node,
            ),
    }


def relevant_function(name: str) -> bool:
    folded = name.casefold()

    return any(
        hint in folded
        for hint
        in INTERESTING_FUNCTION_HINTS
    )


def textual_token_hits(
    source: str,
    token: str,
) -> list[dict]:
    rows = []

    for lineno, line in enumerate(
        source.splitlines(),
        start=1,
    ):
        if token in line:
            rows.append(
                {
                    "line":
                        lineno,
                    "text":
                        line.rstrip(),
                }
            )

    return rows


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A2 - RUNTIME CHUNKING SOURCE ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN P1-03 FINAL BASELINE")
    print("=" * 120)

    frozen = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative

        if not path.exists():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        ok = actual == expected

        frozen[
            relative
        ] = {
            "expected_sha256":
                expected,
            "actual_sha256":
                actual,
            "match":
                ok,
        }

        print(
            relative,
            "=>",
            "PASS"
            if ok
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not ok:
            raise RuntimeError(
                f"Frozen P1-03 baseline mismatch: {relative}"
            )

    for required in (
        RUNTIME_CHUNKING,
        MAIN,
    ):
        if not required.exists():
            raise FileNotFoundError(
                required
            )

    runtime_source = RUNTIME_CHUNKING.read_text(
        encoding="utf-8",
        errors="replace",
    )
    runtime_tree = parse(
        RUNTIME_CHUNKING
    )

    main_tree = parse(
        MAIN
    )

    runtime_proof = main_imports_runtime_chunking(
        main_tree
    )

    print()
    print("=" * 120)
    print("2. RUNTIME MODULE PROOF")
    print("=" * 120)
    print(
        "main.py runtime proof:",
        runtime_proof,
    )
    print(
        "Runtime chunking module:",
        RUNTIME_CHUNKING.relative_to(
            ROOT
        ),
    )
    print(
        "Runtime chunking SHA256:",
        digest(
            RUNTIME_CHUNKING
        ),
    )

    snapshot_info = {
        "present":
            SNAPSHOT_CHUNKING.exists(),
    }

    if SNAPSHOT_CHUNKING.exists():
        snapshot_info.update(
            {
                "sha256":
                    digest(
                        SNAPSHOT_CHUNKING
                    ),
                "exact_bytes_equal_runtime":
                    (
                        SNAPSHOT_CHUNKING.read_bytes()
                        == RUNTIME_CHUNKING.read_bytes()
                    ),
            }
        )

    previous_info = {
        "present":
            PREVIOUS_CHUNKING.exists(),
    }

    if PREVIOUS_CHUNKING.exists():
        previous_info.update(
            {
                "sha256":
                    digest(
                        PREVIOUS_CHUNKING
                    ),
                "exact_bytes_equal_runtime":
                    (
                        PREVIOUS_CHUNKING.read_bytes()
                        == RUNTIME_CHUNKING.read_bytes()
                    ),
            }
        )

    print(
        "chunking_P1_01B_FINAL.py:",
        snapshot_info,
    )
    print(
        "chunking_before_p1_01b.py:",
        previous_info,
    )

    imports = imports_inventory(
        runtime_tree
    )

    functions = [
        function_record(
            runtime_source,
            node,
        )
        for node
        in top_level_functions(
            runtime_tree
        )
    ]

    relevant = [
        record
        for record
        in functions
        if relevant_function(
            record[
                "name"
            ]
        )
    ]

    print()
    print("=" * 120)
    print("3. RUNTIME IMPORTS")
    print("=" * 120)

    for row in imports:
        print(
            row
        )

    legal_references_imported = any(
        (
            row[
                "module"
            ]
            == "modules"
            and row[
                "name"
            ]
            == "legal_references"
        )
        or row[
            "module"
        ]
        == "modules.legal_references"
        or row[
            "module"
        ]
        == "legal_references"
        for row
        in imports
    )

    legal_addresses_imported = any(
        (
            row[
                "module"
            ]
            == "modules"
            and row[
                "name"
            ]
            == "legal_addresses"
        )
        or row[
            "module"
        ]
        == "modules.legal_addresses"
        or row[
            "module"
        ]
        == "legal_addresses"
        for row
        in imports
    )

    print()
    print(
        "legal_references imported:",
        legal_references_imported,
    )
    print(
        "legal_addresses imported:",
        legal_addresses_imported,
    )

    print()
    print("=" * 120)
    print("4. RELEVANT FUNCTION INVENTORY")
    print("=" * 120)

    for record in relevant:
        print()
        print(
            {
                "name":
                    record[
                        "name"
                    ],
                "line":
                    record[
                        "line"
                    ],
                "end_line":
                    record[
                        "end_line"
                    ],
                "args":
                    record[
                        "args"
                    ],
                "literal_keys":
                    record[
                        "literal_keys"
                    ],
                "span_keys":
                    record[
                        "span_keys"
                    ],
                "reference_calls":
                    record[
                        "reference_calls"
                    ],
                "splitter_calls":
                    record[
                        "splitter_calls"
                    ],
                "path_like_literals":
                    record[
                        "path_like_literals"
                    ],
            }
        )

    chunk_document = next(
        (
            record
            for record
            in functions
            if record[
                "name"
            ]
            == "chunk_document"
        ),
        None,
    )

    print()
    print("=" * 120)
    print("5. chunk_document SOURCE")
    print("=" * 120)
    print(
        (
            chunk_document[
                "source"
            ]
            if chunk_document
            else "<NOT FOUND>"
        )
    )

    reference_functions = [
        record
        for record
        in relevant
        if (
            record[
                "reference_calls"
            ]
            or "reference"
            in record[
                "name"
            ].casefold()
        )
    ]

    print()
    print("=" * 120)
    print("6. REFERENCE / ENRICHMENT SOURCES")
    print("=" * 120)

    for record in reference_functions:
        print()
        print("-" * 120)
        print(
            record[
                "name"
            ],
            f"lines {record['line']}-{record['end_line']}",
        )
        print("-" * 120)
        print(
            record[
                "source"
            ]
        )

    run_record = next(
        (
            record
            for record
            in functions
            if record[
                "name"
            ]
            == "run"
        ),
        None,
    )

    print()
    print("=" * 120)
    print("7. run SOURCE")
    print("=" * 120)
    print(
        (
            run_record[
                "source"
            ]
            if run_record
            else "<NOT FOUND>"
        )
    )

    runtime_reference_hits = {
        token:
            textual_token_hits(
                runtime_source,
                token,
            )
        for token
        in REFERENCE_TOKENS
    }

    has_any_source_span_key = bool(
        chunk_document
        and chunk_document[
            "span_keys"
        ]
    )

    chunk_document_uses_split_text = bool(
        chunk_document
        and any(
            call.endswith(
                ".split_text"
            )
            or call
            == "split_text"
            for call
            in chunk_document[
                "calls"
            ]
        )
    )

    chunk_document_uses_start_index_api = bool(
        chunk_document
        and (
            "start_index"
            in chunk_document[
                "literal_keys"
            ]
            or any(
                "add_start_index"
                in literal
                for literal
                in string_literals(
                    next(
                        node
                        for node
                        in top_level_functions(
                            runtime_tree
                        )
                        if node.name
                        == "chunk_document"
                    )
                )
            )
        )
    )

    checks = {
        "p1_03_final_baseline_exact":
            all(
                item[
                    "match"
                ]
                for item
                in frozen.values()
            ),

        "main_imports_runtime_modules_chunking":
            (
                runtime_proof[
                    "imports_from_modules_chunking"
                ]
                or runtime_proof[
                    "imports_modules_dot_chunking"
                ]
            ),

        "main_calls_chunking_run":
            runtime_proof[
                "calls_chunking_run"
            ],

        "runtime_chunk_document_found":
            chunk_document
            is not None,

        "runtime_run_found":
            run_record
            is not None,

        "legal_references_currently_imported":
            legal_references_imported,

        "legal_addresses_not_yet_imported":
            not legal_addresses_imported,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    architectural_facts = {
        "runtime_module":
            "modules/chunking.py",

        "snapshot_exact_equal_runtime":
            snapshot_info.get(
                "exact_bytes_equal_runtime"
            ),

        "legacy_snapshot_exact_equal_runtime":
            previous_info.get(
                "exact_bytes_equal_runtime"
            ),

        "legal_references_imported":
            legal_references_imported,

        "legal_addresses_imported":
            legal_addresses_imported,

        "chunk_document_uses_split_text":
            chunk_document_uses_split_text,

        "chunk_document_has_source_span_metadata":
            has_any_source_span_key,

        "chunk_document_span_keys":
            (
                chunk_document[
                    "span_keys"
                ]
                if chunk_document
                else []
            ),

        "chunk_document_uses_start_index_api":
            chunk_document_uses_start_index_api,
    }

    payload = {
        "phase":
            "P1-04A2",

        "purpose":
            (
                "Read-only anatomy of the actual runtime chunking module. "
                "Distinguishes snapshots from production, inventories imports, "
                "chunk metadata and source-offset support, and shows the existing "
                "legal_references enrichment before legal_addresses integration."
            ),

        "frozen_p1_03":
            frozen,

        "runtime_proof":
            runtime_proof,

        "runtime_chunking": {
            "path":
                "modules/chunking.py",
            "sha256":
                digest(
                    RUNTIME_CHUNKING
                ),
            "imports":
                imports,
            "functions":
                functions,
        },

        "snapshot_chunking":
            snapshot_info,

        "previous_chunking":
            previous_info,

        "reference_token_hits":
            runtime_reference_hits,

        "architectural_facts":
            architectural_facts,

        "checks":
            checks,

        "overall_anatomy_green":
            overall,

        "production_code_modified":
            False,

        "network_used":
            False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("8. ARCHITECTURAL FACTS")
    print("=" * 120)

    for key, value in architectural_facts.items():
        print(
            f"{key}:",
            value,
        )

    print()
    print("=" * 120)
    print("9. ASSERTIONS")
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
    print("10. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall runtime chunking anatomy:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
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
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
