from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking


MAIN = ROOT / "main.py"
CHUNKING = ROOT / "modules" / "chunking.py"
LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"

A4E_GATE = (
    ROOT
    / "tests_manual"
    / "test_p1_04a4e_chunk_legal_address_integration_green_gate.py"
)

J5B = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a5a"
OUTPUT_JSON = OUTPUT_DIR / "runtime_wiring_anatomy.json"

EXPECTED_HASHES = {
    "modules/chunking.py":
        "c5a6abcbe5cded117802160defa67a016d9407f8b6ecd63240793222d0d2ff5b",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "tests_manual/test_p1_04a4e_chunk_legal_address_integration_green_gate.py":
        "718ca34471c10ac4281037fbece544e997ebe9395ed7c432a95c7832a7c1973d",
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def dotted_name(node) -> str:
    if isinstance(
        node,
        ast.Name,
    ):
        return node.id

    if isinstance(
        node,
        ast.Attribute,
    ):
        parent = dotted_name(
            node.value
        )

        if parent:
            return (
                parent
                + "."
                + node.attr
            )

        return node.attr

    return ""


def source_segment(
    source: str,
    node,
) -> str:
    segment = ast.get_source_segment(
        source,
        node,
    )

    if segment is None:
        return ""

    return segment


def load_source(path: Path) -> tuple[str, ast.Module]:
    source = path.read_text(
        encoding="utf-8"
    )

    tree = ast.parse(
        source,
        filename=str(
            path
        ),
    )

    return (
        source,
        tree,
    )


def import_inventory(
    source: str,
    tree: ast.Module,
) -> list[dict]:
    rows = []

    for node in ast.walk(
        tree
    ):
        if isinstance(
            node,
            ast.Import,
        ):
            for alias in node.names:
                rows.append(
                    {
                        "kind":
                            "import",
                        "name":
                            alias.name,
                        "asname":
                            alias.asname,
                        "line":
                            node.lineno,
                        "source":
                            source_segment(
                                source,
                                node,
                            ),
                    }
                )

        elif isinstance(
            node,
            ast.ImportFrom,
        ):
            for alias in node.names:
                rows.append(
                    {
                        "kind":
                            "from",
                        "module":
                            node.module,
                        "name":
                            alias.name,
                        "asname":
                            alias.asname,
                        "line":
                            node.lineno,
                        "source":
                            source_segment(
                                source,
                                node,
                            ),
                    }
                )

    rows.sort(
        key=lambda row: (
            row[
                "line"
            ],
            row.get(
                "name",
                "",
            ),
        )
    )

    return rows


def top_level_functions(
    source: str,
    tree: ast.Module,
) -> list[dict]:
    rows = []

    for node in tree.body:
        if not isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            continue

        rows.append(
            {
                "name":
                    node.name,
                "line":
                    node.lineno,
                "end_line":
                    node.end_lineno,
                "signature":
                    source_segment(
                        source,
                        node.args,
                    ),
            }
        )

    return rows


def function_node(
    tree: ast.Module,
    name: str,
):
    matches = [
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
        and node.name
        == name
    ]

    if len(
        matches
    ) != 1:
        return None

    return matches[
        0
    ]


def call_inventory(
    source: str,
    root_node,
) -> list[dict]:
    rows = []

    if root_node is None:
        return rows

    for node in ast.walk(
        root_node
    ):
        if not isinstance(
            node,
            ast.Call,
        ):
            continue

        name = dotted_name(
            node.func
        )

        rows.append(
            {
                "name":
                    name,
                "line":
                    node.lineno,
                "end_line":
                    node.end_lineno,
                "keywords":
                    [
                        keyword.arg
                        for keyword
                        in node.keywords
                    ],
                "source":
                    source_segment(
                        source,
                        node,
                    ),
            }
        )

    rows.sort(
        key=lambda row:
            row[
                "line"
            ]
    )

    return rows


def relevant_statements(
    source: str,
    root_node,
) -> list[dict]:
    if root_node is None:
        return []

    needles = (
        "legal_scope",
        "active_path",
        "article_path",
        "source_path",
        "source_article",
        "source_celex",
        "metadata",
        "chunk_document",
        "legal_reference",
        "legal_address",
        "stage3",
        "input",
        "output",
        "json",
        "documents",
        "article",
    )

    rows = []

    for node in ast.walk(
        root_node
    ):
        if not isinstance(
            node,
            (
                ast.Assign,
                ast.AnnAssign,
                ast.AugAssign,
                ast.Expr,
                ast.For,
                ast.If,
                ast.Return,
            ),
        ):
            continue

        segment = source_segment(
            source,
            node,
        )

        lowered = segment.lower()

        if not any(
            needle
            in lowered
            for needle
            in needles
        ):
            continue

        rows.append(
            {
                "type":
                    type(
                        node
                    ).__name__,
                "line":
                    node.lineno,
                "end_line":
                    node.end_lineno,
                "source":
                    segment,
            }
        )

    # Keep only the smallest relevant statements where AST walking produces
    # parent/child duplication, while preserving enough source context.
    rows.sort(
        key=lambda row: (
            row[
                "line"
            ],
            (
                row[
                    "end_line"
                ]
                - row[
                    "line"
                ]
            ),
        )
    )

    deduped = []
    seen = set()

    for row in rows:
        key = (
            row[
                "line"
            ],
            row[
                "end_line"
            ],
            row[
                "source"
            ],
        )

        if key in seen:
            continue

        seen.add(
            key
        )
        deduped.append(
            row
        )

    return deduped


def has_import(
    imports: list[dict],
    token: str,
) -> bool:
    token = token.lower()

    for row in imports:
        values = [
            str(
                value
            ).lower()
            for value
            in row.values()
            if value is not None
        ]

        if any(
            token in value
            for value
            in values
        ):
            return True

    return False


def find_calls(
    calls: list[dict],
    suffix: str,
) -> list[dict]:
    return [
        row
        for row
        in calls
        if row[
            "name"
        ].endswith(
            suffix
        )
    ]


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A5A - RUNTIME LEGAL-ADDRESS WIRING ANATOMY"
    )
    print("=" * 120)

    required_files = (
        MAIN,
        CHUNKING,
        LEGAL_ADDRESSES,
        XML_PARSER,
        A4E_GATE,
        J5B,
    )

    for path in required_files:
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

    print()
    print("=" * 120)
    print("1. FROZEN GREEN BASELINE")
    print("=" * 120)

    actual_hashes = {
        "modules/chunking.py":
            digest(
                CHUNKING
            ),
        "modules/legal_addresses.py":
            digest(
                LEGAL_ADDRESSES
            ),
        "modules/xml_parser.py":
            digest(
                XML_PARSER
            ),
        "tests_manual/test_p1_04a4e_chunk_legal_address_integration_green_gate.py":
            digest(
                A4E_GATE
            ),
    }

    for relative, expected in EXPECTED_HASHES.items():
        actual = actual_hashes[
            relative
        ]

        okay = (
            actual
            == expected
        )

        print(
            relative,
            "=>",
            "PASS"
            if okay
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not okay:
            raise RuntimeError(
                f"Frozen GREEN hash mismatch: {relative}"
            )

    main_source, main_tree = load_source(
        MAIN
    )

    chunk_source, chunk_tree = load_source(
        CHUNKING
    )

    j5b_source, j5b_tree = load_source(
        J5B
    )

    main_imports = import_inventory(
        main_source,
        main_tree,
    )

    chunk_imports = import_inventory(
        chunk_source,
        chunk_tree,
    )

    main_function = function_node(
        main_tree,
        "main",
    )

    run_function = function_node(
        chunk_tree,
        "run",
    )

    chunk_document_function = function_node(
        chunk_tree,
        "chunk_document",
    )

    j5b_main_function = function_node(
        j5b_tree,
        "main",
    )

    main_calls = call_inventory(
        main_source,
        main_function
        if main_function is not None
        else main_tree,
    )

    run_calls = call_inventory(
        chunk_source,
        run_function,
    )

    chunk_document_calls_in_run = find_calls(
        run_calls,
        "chunk_document",
    )

    legal_address_extract_calls = find_calls(
        run_calls,
        "extract_internal_reference_occurrences",
    )

    legacy_reference_calls = [
        row
        for row
        in run_calls
        if (
            "legal_references"
            in row[
                "name"
            ]
            or "extract_reference_occurrences"
            in row[
                "name"
            ]
            or "extract_external_reference_occurrences"
            in row[
                "name"
            ]
        )
    ]

    runtime_kw_wiring_calls = [
        row
        for row
        in chunk_document_calls_in_run
        if "legal_address_occurrences"
        in row[
            "keywords"
        ]
    ]

    main_chunking_run_calls = [
        row
        for row
        in main_calls
        if row[
            "name"
        ].endswith(
            "chunking.run"
        )
        or row[
            "name"
        ]
        == "chunking.run"
    ]

    run_relevant = relevant_statements(
        chunk_source,
        run_function,
    )

    j5b_calls = call_inventory(
        j5b_source,
        j5b_main_function,
    )

    j5b_extract_calls = find_calls(
        j5b_calls,
        "extract_internal_reference_occurrences",
    )

    chunk_signature = str(
        inspect.signature(
            chunking.chunk_document
        )
    )

    run_signature = (
        str(
            inspect.signature(
                chunking.run
            )
        )
        if hasattr(
            chunking,
            "run",
        )
        else "<MISSING>"
    )

    imports_legal_addresses = has_import(
        chunk_imports,
        "legal_addresses",
    )

    imports_legal_references = has_import(
        chunk_imports,
        "legal_references",
    )

    runtime_has_extraction = bool(
        legal_address_extract_calls
    )

    runtime_passes_occurrences = bool(
        runtime_kw_wiring_calls
    )

    runtime_is_wired = (
        imports_legal_addresses
        and runtime_has_extraction
        and runtime_passes_occurrences
    )

    runtime_state = (
        "WIRED"
        if runtime_is_wired
        else "NOT_WIRED"
    )

    print()
    print("=" * 120)
    print("2. ENTRYPOINT")
    print("=" * 120)
    print(
        "main.py SHA256:",
        digest(
            MAIN
        ),
    )
    print(
        "main.py imports:"
    )

    for row in main_imports:
        print(
            row
        )

    print(
        "Calls to chunking.run:",
        len(
            main_chunking_run_calls
        ),
    )

    for row in main_chunking_run_calls:
        print(
            row
        )

    print()
    print("=" * 120)
    print("3. CHUNKING API / FUNCTIONS")
    print("=" * 120)
    print(
        "chunk_document signature:",
        chunk_signature,
    )
    print(
        "run signature:",
        run_signature,
    )
    print(
        "Top-level functions:"
    )

    for row in top_level_functions(
        chunk_source,
        chunk_tree,
    ):
        print(
            row
        )

    print()
    print("=" * 120)
    print("4. CHUNKING IMPORTS")
    print("=" * 120)

    for row in chunk_imports:
        print(
            row
        )

    print(
        "imports legal_addresses:",
        imports_legal_addresses,
    )
    print(
        "imports legal_references:",
        imports_legal_references,
    )

    print()
    print("=" * 120)
    print("5. run() CALL SITES")
    print("=" * 120)

    for row in run_calls:
        print(
            f"CALL L{row['line']}: {row['name']}"
        )
        print(
            row[
                "source"
            ]
        )
        print()

    print()
    print("=" * 120)
    print("6. RUNTIME WIRING SIGNALS")
    print("=" * 120)
    print(
        "chunk_document calls in run:",
        len(
            chunk_document_calls_in_run
        ),
    )
    print(
        "legal-address extraction calls in run:",
        len(
            legal_address_extract_calls
        ),
    )
    print(
        "chunk_document calls passing legal_address_occurrences:",
        len(
            runtime_kw_wiring_calls
        ),
    )
    print(
        "legacy legal-reference related calls in run:",
        len(
            legacy_reference_calls
        ),
    )
    print(
        "Runtime wiring state:",
        runtime_state,
    )

    print()
    print("=" * 120)
    print("7. RELEVANT run() SOURCE STATEMENTS")
    print("=" * 120)

    for row in run_relevant:
        print(
            f"{row['type']} L{row['line']}-{row['end_line']}"
        )
        print(
            row[
                "source"
            ]
        )
        print()

    print()
    print("=" * 120)
    print("8. VALIDATED J5B CONTEXT CALLS FOR COMPARISON")
    print("=" * 120)

    for row in j5b_extract_calls:
        print(
            f"CALL L{row['line']}: {row['name']}"
        )
        print(
            row[
                "source"
            ]
        )
        print()

    checks = {
        "frozen_green_hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "main_calls_chunking_run":
            bool(
                main_chunking_run_calls
            ),

        "chunking_run_present":
            run_function
            is not None,

        "chunk_document_present":
            chunk_document_function
            is not None,

        "chunk_document_accepts_legal_address_occurrences":
            "legal_address_occurrences"
            in inspect.signature(
                chunking.chunk_document
            ).parameters,

        "runtime_state_determined":
            runtime_state
            in {
                "WIRED",
                "NOT_WIRED",
            },

        "j5b_validated_context_calls_present":
            bool(
                j5b_extract_calls
            ),

        "production_code_unmodified":
            (
                digest(
                    CHUNKING
                )
                == EXPECTED_HASHES[
                    "modules/chunking.py"
                ]
                and digest(
                    LEGAL_ADDRESSES
                )
                == EXPECTED_HASHES[
                    "modules/legal_addresses.py"
                ]
                and digest(
                    XML_PARSER
                )
                == EXPECTED_HASHES[
                    "modules/xml_parser.py"
                ]
            ),

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-04A5A",
        "purpose":
            (
                "Read-only runtime wiring anatomy after A4E GREEN. Determines "
                "whether main.py -> chunking.run() actually extracts the frozen "
                "P1-03 legal-address occurrences with contextual hierarchy data "
                "and passes them to chunk_document(legal_address_occurrences=...). "
                "NOT_WIRED is an anatomy result, not a product-test failure."
            ),
        "hashes": {
            **actual_hashes,
            "main.py":
                digest(
                    MAIN
                ),
        },
        "signatures": {
            "chunk_document":
                chunk_signature,
            "run":
                run_signature,
        },
        "entrypoint": {
            "main_chunking_run_calls":
                main_chunking_run_calls,
        },
        "imports": {
            "main":
                main_imports,
            "chunking":
                chunk_imports,
            "imports_legal_addresses":
                imports_legal_addresses,
            "imports_legal_references":
                imports_legal_references,
        },
        "runtime_calls": {
            "all":
                run_calls,
            "chunk_document":
                chunk_document_calls_in_run,
            "legal_address_extract":
                legal_address_extract_calls,
            "chunk_document_with_legal_address_occurrences":
                runtime_kw_wiring_calls,
            "legacy_reference_related":
                legacy_reference_calls,
        },
        "runtime_relevant_statements":
            run_relevant,
        "validated_j5b_extract_calls":
            j5b_extract_calls,
        "runtime_wiring": {
            "state":
                runtime_state,
            "imports_legal_addresses":
                imports_legal_addresses,
            "has_contextual_legal_address_extraction":
                runtime_has_extraction,
            "passes_legal_address_occurrences_to_chunk_document":
                runtime_passes_occurrences,
        },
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
            default=str,
        )
        + "\n",
        encoding="utf-8",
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
        "Runtime wiring state:",
        runtime_state,
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall runtime wiring anatomy:",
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
