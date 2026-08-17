from __future__ import annotations

"""
P1-06X14B — PATCH INSERTION-POINT ANATOMY

Read-only diagnostic after the first X14 patch applicator aborted safely.
Prints the exact current source of find_eli() and scrape_from_tuple(), plus
the AST ancestry of every _legal_resources() call inside find_eli().

No network. No production write.
"""

import ast
from hashlib import sha256
import inspect
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


EXPECTED_ELI_HASH = (
    "095ceecbcbdbe7c76a1cf4c3ea8051444a8873f94a89d1b449f70573f2b5b135"
)

TARGET = ROOT / "modules" / "eli_scraper.py"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def parent_map(tree: ast.AST) -> dict[ast.AST, ast.AST]:
    result = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            result[child] = parent
    return result


def call_name(node: ast.Call) -> str | None:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


def source_segment(source: str, node: ast.AST) -> str:
    return ast.get_source_segment(source, node) or "<NO_SOURCE_SEGMENT>"


def main() -> int:
    print("=" * 120)
    print("P1-06X14B — PATCH INSERTION-POINT ANATOMY")
    print("=" * 120)

    actual = digest(TARGET)

    print()
    print("1. PRODUCTION HASH")
    print("-" * 120)
    print("expected:", EXPECTED_ELI_HASH)
    print("actual:  ", actual)
    print("unchanged after aborted patch:", actual == EXPECTED_ELI_HASH)

    if actual != EXPECTED_ELI_HASH:
        print("ABORT — eli_scraper.py changed; do not continue.")
        return 2

    find_source = inspect.getsource(
        eli_scraper.find_eli
    )
    scrape_source = inspect.getsource(
        eli_scraper.scrape_from_tuple
    )

    print()
    print("2. EXACT CURRENT find_eli() SOURCE")
    print("-" * 120)
    print(find_source)

    print()
    print("3. _legal_resources() AST ANATOMY")
    print("-" * 120)

    find_tree = ast.parse(find_source)
    parents = parent_map(find_tree)

    calls = [
        node
        for node in ast.walk(find_tree)
        if isinstance(node, ast.Call)
        and call_name(node) == "_legal_resources"
    ]

    print("call_count:", len(calls))

    for index, call in enumerate(calls, start=1):
        print()
        print(f"CALL {index}")
        print(" call_node_type:", type(call).__name__)
        print(" call_source:", source_segment(find_source, call))
        print(" lineno:", getattr(call, "lineno", None))
        print(" end_lineno:", getattr(call, "end_lineno", None))

        current = call
        for depth in range(1, 7):
            parent = parents.get(current)
            if parent is None:
                break

            print(
                f" parent[{depth}] type:",
                type(parent).__name__,
            )
            print(
                f" parent[{depth}] source:",
                source_segment(find_source, parent),
            )

            current = parent

            if isinstance(
                parent,
                (ast.Assign, ast.AnnAssign, ast.If, ast.For, ast.Return, ast.Expr),
            ):
                # Continue a little further only when useful.
                pass

    print()
    print("4. EXACT CURRENT scrape_from_tuple() SOURCE")
    print("-" * 120)
    print(scrape_source)

    print()
    print("5. STRUCTURAL SUMMARY")
    print("-" * 120)

    scrape_tree = ast.parse(scrape_source)

    not_eli_ifs = []
    for node in ast.walk(scrape_tree):
        if not isinstance(node, ast.If):
            continue
        test = node.test
        if (
            isinstance(test, ast.UnaryOp)
            and isinstance(test.op, ast.Not)
            and isinstance(test.operand, ast.Name)
            and test.operand.id == "eli_url"
        ):
            not_eli_ifs.append(node)

    print("_legal_resources calls in find_eli:", len(calls))
    print("if not eli_url blocks in scrape_from_tuple:", len(not_eli_ifs))
    print("Production file modified:", False)

    if len(calls) == 1 and len(not_eli_ifs) == 1:
        print(
            "P1-06X14B: GREEN DIAGNOSTIC — exact guarded patch points identified."
        )
        return 0

    print(
        "P1-06X14B: STRUCTURAL AMBIGUITY — do not patch yet."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
