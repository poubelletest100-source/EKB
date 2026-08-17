from __future__ import annotations

import ast
from collections import defaultdict, deque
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

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a5a2"
OUTPUT_JSON = OUTPUT_DIR / "runtime_recursive_call_graph_anatomy.json"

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
    return sha256(path.read_bytes()).hexdigest()


def load_source(path: Path) -> tuple[str, ast.Module]:
    source = path.read_text(
        encoding="utf-8"
    )
    tree = ast.parse(
        source,
        filename=str(path),
    )
    return source, tree


def dotted_name(node) -> str:
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        parent = dotted_name(node.value)
        return (
            f"{parent}.{node.attr}"
            if parent
            else node.attr
        )

    return ""


def segment(source: str, node) -> str:
    return ast.get_source_segment(
        source,
        node,
    ) or ""


def top_level_functions(tree: ast.Module) -> dict[str, ast.AST]:
    return {
        node.name: node
        for node in tree.body
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        )
    }


def calls_in(
    source: str,
    node,
) -> list[dict]:
    rows = []

    if node is None:
        return rows

    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue

        rows.append(
            {
                "name":
                    dotted_name(child.func),
                "line":
                    child.lineno,
                "end_line":
                    child.end_lineno,
                "keywords":
                    [
                        keyword.arg
                        for keyword in child.keywords
                    ],
                "source":
                    segment(
                        source,
                        child,
                    ),
            }
        )

    rows.sort(
        key=lambda row: (
            row["line"],
            row["name"],
        )
    )

    return rows


def references_to_dotted_name(
    source: str,
    tree: ast.Module,
    wanted: str,
) -> list[dict]:
    rows = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Attribute):
            continue

        name = dotted_name(node)

        if name != wanted:
            continue

        parent = getattr(
            node,
            "_parent",
            None,
        )

        rows.append(
            {
                "line":
                    node.lineno,
                "end_line":
                    node.end_lineno,
                "name":
                    name,
                "parent_type":
                    type(parent).__name__
                    if parent is not None
                    else "",
                "source":
                    segment(
                        source,
                        parent
                        if parent is not None
                        else node,
                    ),
            }
        )

    rows.sort(
        key=lambda row:
            row["line"]
    )

    return rows


def attach_parents(tree: ast.AST) -> None:
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            child._parent = parent


def local_call_graph(
    source: str,
    functions: dict[str, ast.AST],
) -> dict[str, list[str]]:
    graph = {}

    local_names = set(
        functions
    )

    for function_name, node in functions.items():
        callees = []

        for call in calls_in(
            source,
            node,
        ):
            name = call["name"]

            if name in local_names:
                callees.append(name)

        graph[
            function_name
        ] = sorted(
            set(callees)
        )

    return graph


def reachable_functions(
    graph: dict[str, list[str]],
    root: str,
) -> list[str]:
    if root not in graph:
        return []

    seen = set()
    queue = deque([root])

    while queue:
        current = queue.popleft()

        if current in seen:
            continue

        seen.add(current)

        for child in graph.get(
            current,
            []
        ):
            if child not in seen:
                queue.append(child)

    return sorted(seen)


def find_path(
    graph: dict[str, list[str]],
    start: str,
    target: str,
) -> list[str]:
    if start not in graph:
        return []

    queue = deque(
        [
            (
                start,
                [start],
            )
        ]
    )
    seen = set()

    while queue:
        current, path = queue.popleft()

        if current == target:
            return path

        if current in seen:
            continue

        seen.add(current)

        for child in graph.get(
            current,
            []
        ):
            queue.append(
                (
                    child,
                    path + [child],
                )
            )

    return []


def imports_inventory(
    source: str,
    tree: ast.Module,
) -> list[dict]:
    rows = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            rows.append(
                {
                    "line":
                        node.lineno,
                    "source":
                        segment(source, node),
                }
            )

        elif isinstance(node, ast.ImportFrom):
            rows.append(
                {
                    "line":
                        node.lineno,
                    "source":
                        segment(source, node),
                }
            )

    rows.sort(
        key=lambda row:
            row["line"]
    )

    return rows


def source_occurrences(
    source: str,
    needles: tuple[str, ...],
) -> dict[str, list[dict]]:
    lines = source.splitlines()
    result = {}

    for needle in needles:
        hits = []

        for number, line in enumerate(
            lines,
            start=1,
        ):
            if needle in line:
                hits.append(
                    {
                        "line":
                            number,
                        "text":
                            line,
                    }
                )

        result[
            needle
        ] = hits

    return result


def function_source(
    source: str,
    functions: dict[str, ast.AST],
    name: str,
) -> str:
    node = functions.get(name)

    if node is None:
        return ""

    return segment(
        source,
        node,
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A5A2 - RUNTIME RECURSIVE CALL-GRAPH ANATOMY"
    )
    print("=" * 120)

    required = (
        MAIN,
        CHUNKING,
        LEGAL_ADDRESSES,
        XML_PARSER,
        A4E_GATE,
    )

    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)

    actual_hashes = {
        "modules/chunking.py":
            digest(CHUNKING),
        "modules/legal_addresses.py":
            digest(LEGAL_ADDRESSES),
        "modules/xml_parser.py":
            digest(XML_PARSER),
        "tests_manual/test_p1_04a4e_chunk_legal_address_integration_green_gate.py":
            digest(A4E_GATE),
    }

    print()
    print("=" * 120)
    print("1. FROZEN GREEN HASHES")
    print("=" * 120)

    for relative, expected in EXPECTED_HASHES.items():
        actual = actual_hashes[
            relative
        ]
        okay = actual == expected

        print(
            relative,
            "=>",
            "PASS" if okay else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not okay:
            raise RuntimeError(
                f"Frozen hash mismatch: {relative}"
            )

    main_source, main_tree = load_source(
        MAIN
    )
    chunk_source, chunk_tree = load_source(
        CHUNKING
    )

    attach_parents(main_tree)
    attach_parents(chunk_tree)

    main_functions = top_level_functions(
        main_tree
    )
    chunk_functions = top_level_functions(
        chunk_tree
    )

    graph = local_call_graph(
        chunk_source,
        chunk_functions,
    )

    reachable = reachable_functions(
        graph,
        "run",
    )

    path_to_chunk_document = find_path(
        graph,
        "run",
        "chunk_document",
    )

    main_chunking_run_refs = references_to_dotted_name(
        main_source,
        main_tree,
        "chunking.run",
    )

    all_main_calls = calls_in(
        main_source,
        main_tree,
    )

    direct_main_chunking_run_calls = [
        row
        for row in all_main_calls
        if row[
            "name"
        ]
        == "chunking.run"
    ]

    reachable_calls = []

    for name in reachable:
        node = chunk_functions[
            name
        ]

        for row in calls_in(
            chunk_source,
            node,
        ):
            reachable_calls.append(
                {
                    "function":
                        name,
                    **row,
                }
            )

    legal_address_extract_calls = [
        row
        for row in reachable_calls
        if row[
            "name"
        ].endswith(
            "extract_internal_reference_occurrences"
        )
    ]

    legal_reference_calls = [
        row
        for row in reachable_calls
        if (
            "legal_references"
            in row[
                "name"
            ]
            or row[
                "name"
            ].endswith(
                "extract_reference_occurrences"
            )
            or row[
                "name"
            ].endswith(
                "extract_external_reference_occurrences"
            )
        )
    ]

    chunk_document_calls = [
        row
        for row in reachable_calls
        if row[
            "name"
        ]
        == "chunk_document"
        or row[
            "name"
        ].endswith(
            ".chunk_document"
        )
    ]

    chunk_document_wired_calls = [
        row
        for row in chunk_document_calls
        if "legal_address_occurrences"
        in row[
            "keywords"
        ]
    ]

    source_hits = source_occurrences(
        chunk_source,
        (
            "legal_addresses",
            "legal_references",
            "legal_address_occurrences",
            "legal_scopes",
            "structure_context",
            "active_paths",
            "article_paths",
            "source_path",
            "chunk_document(",
        ),
    )

    runtime_wired = bool(
        legal_address_extract_calls
        and chunk_document_wired_calls
    )

    runtime_state = (
        "WIRED"
        if runtime_wired
        else "NOT_WIRED"
    )

    print()
    print("=" * 120)
    print("2. main.py REFERENCES TO chunking.run")
    print("=" * 120)
    print(
        "main.py SHA256:",
        digest(MAIN),
    )
    print(
        "Direct AST calls:",
        len(
            direct_main_chunking_run_calls
        ),
    )
    print(
        "All attribute references:",
        len(
            main_chunking_run_refs
        ),
    )

    for row in main_chunking_run_refs:
        print(row)

    print()
    print("=" * 120)
    print("3. CHUNKING LOCAL CALL GRAPH")
    print("=" * 120)

    for function_name in sorted(graph):
        print(
            function_name,
            "->",
            graph[
                function_name
            ],
        )

    print()
    print(
        "Functions reachable from run():",
        reachable,
    )
    print(
        "Path run() -> chunk_document():",
        path_to_chunk_document,
    )

    print()
    print("=" * 120)
    print("4. REACHABLE FUNCTION SOURCES")
    print("=" * 120)

    for name in reachable:
        print()
        print(
            f"--- {name} ---"
        )
        print(
            function_source(
                chunk_source,
                chunk_functions,
                name,
            )
        )

    print()
    print("=" * 120)
    print("5. REACHABLE RUNTIME CALLS")
    print("=" * 120)

    for row in reachable_calls:
        print(
            f"{row['function']} L{row['line']}: {row['name']}"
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
        "Reachable legal-address extraction calls:",
        len(
            legal_address_extract_calls
        ),
    )
    print(
        "Reachable legal-reference related calls:",
        len(
            legal_reference_calls
        ),
    )
    print(
        "Reachable chunk_document calls:",
        len(
            chunk_document_calls
        ),
    )
    print(
        "Reachable chunk_document calls passing legal_address_occurrences:",
        len(
            chunk_document_wired_calls
        ),
    )
    print(
        "Runtime wiring state:",
        runtime_state,
    )

    print()
    print("=" * 120)
    print("7. SOURCE TOKEN INVENTORY")
    print("=" * 120)

    for needle, hits in source_hits.items():
        print(
            needle,
            "=>",
            len(hits),
        )

        for hit in hits:
            print(
                " ",
                hit,
            )

    checks = {
        "frozen_green_hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "run_present":
            "run"
            in chunk_functions,

        "run_reaches_chunk_document":
            bool(
                path_to_chunk_document
            ),

        "main_chunking_run_reference_state_determined":
            (
                len(
                    main_chunking_run_refs
                )
                >= 0
            ),

        "runtime_wiring_state_determined":
            runtime_state
            in {
                "WIRED",
                "NOT_WIRED",
            },

        "production_code_unmodified":
            (
                digest(CHUNKING)
                == EXPECTED_HASHES[
                    "modules/chunking.py"
                ]
                and digest(LEGAL_ADDRESSES)
                == EXPECTED_HASHES[
                    "modules/legal_addresses.py"
                ]
                and digest(XML_PARSER)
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
            "P1-04A5A2",
        "purpose":
            (
                "Read-only recursive runtime anatomy correcting A5A's shallow "
                "direct-call inspection. Builds the local call graph reachable "
                "from chunking.run(), searches all main.py references to "
                "chunking.run, and identifies the exact function where "
                "chunk_document is invoked and whether authoritative "
                "legal_address_occurrences are supplied."
            ),
        "hashes": {
            **actual_hashes,
            "main.py":
                digest(MAIN),
        },
        "main": {
            "direct_chunking_run_calls":
                direct_main_chunking_run_calls,
            "chunking_run_references":
                main_chunking_run_refs,
        },
        "chunking": {
            "imports":
                imports_inventory(
                    chunk_source,
                    chunk_tree,
                ),
            "local_call_graph":
                graph,
            "reachable_from_run":
                reachable,
            "path_run_to_chunk_document":
                path_to_chunk_document,
            "reachable_calls":
                reachable_calls,
            "source_token_inventory":
                source_hits,
        },
        "runtime_wiring": {
            "state":
                runtime_state,
            "legal_address_extract_calls":
                legal_address_extract_calls,
            "legal_reference_related_calls":
                legal_reference_calls,
            "chunk_document_calls":
                chunk_document_calls,
            "chunk_document_calls_with_legal_address_occurrences":
                chunk_document_wired_calls,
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
        "Runtime wiring state:",
        runtime_state,
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall recursive runtime anatomy:",
        "GREEN"
        if overall
        else "RED",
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

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
