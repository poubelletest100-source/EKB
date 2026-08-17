from __future__ import annotations

"""
P1-06X13 — FINAL CLOSURE AUDIT V2

Corrects the previous audit's false RED caused by a whitespace-only
comparison after removing the X13C block. This V2 compares the AST structure:
after removing exactly the expected finalize_campaign statement from the
current run_pipeline() try-body, the AST must be identical to the X13B backup.

No network access. No production write.
"""

import ast
import copy
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

CURRENT_MAIN = ROOT / "main.py"
CURRENT_ELI = ROOT / "modules" / "eli_scraper.py"

BACKUP_MAIN = ROOT / "main.py.p1_06x13c_pre_patch.bak"
BACKUP_ELI = ROOT / "modules" / "eli_scraper.py.p1_06x13c_pre_patch.bak"

EXPECTED_CURRENT = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "modules/eli_scraper.py":
        "095ceecbcbdbe7c76a1cf4c3ea8051444a8873f94a89d1b449f70573f2b5b135",
}

EXPECTED_BACKUP = {
    "main.py.p1_06x13c_pre_patch.bak":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "modules/eli_scraper.py.p1_06x13c_pre_patch.bak":
        "f510e47f2a4cd71c3654c0eee11d65f908c05acc67b99183e1cd3c1adef8b3ed",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def source(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def top_function_node(text: str, name: str) -> ast.FunctionDef:
    tree = ast.parse(text)
    matches = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == name
    ]
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one top-level {name}(), got {len(matches)}"
        )
    return matches[0]


def top_function_source(text: str, name: str) -> str:
    node = top_function_node(text, name)
    if node.end_lineno is None:
        raise RuntimeError(f"No end_lineno for {name}()")
    lines = text.splitlines()
    return "\n".join(lines[node.lineno - 1:node.end_lineno])


def is_from_step_le_2(test: ast.AST) -> bool:
    return (
        isinstance(test, ast.Compare)
        and isinstance(test.left, ast.Name)
        and test.left.id == "from_step"
        and len(test.ops) == 1
        and isinstance(test.ops[0], ast.LtE)
        and len(test.comparators) == 1
        and isinstance(test.comparators[0], ast.Constant)
        and test.comparators[0].value == 2
    )


def is_finalize_call_stmt(stmt: ast.stmt) -> bool:
    if not isinstance(stmt, ast.If):
        return False
    if not is_from_step_le_2(stmt.test):
        return False
    if stmt.orelse:
        return False
    if len(stmt.body) != 1:
        return False

    expr = stmt.body[0]
    if not isinstance(expr, ast.Expr):
        return False

    call = expr.value
    if not isinstance(call, ast.Call):
        return False

    func = call.func
    if not (
        isinstance(func, ast.Attribute)
        and func.attr == "finalize_campaign"
        and isinstance(func.value, ast.Name)
        and func.value.id == "eli_scraper"
    ):
        return False

    if len(call.args) != 1:
        return False
    if not (
        isinstance(call.args[0], ast.Name)
        and call.args[0].id == "df_links"
    ):
        return False

    if len(call.keywords) != 1:
        return False
    kw = call.keywords[0]
    if kw.arg != "limit":
        return False
    if not (
        isinstance(kw.value, ast.Name)
        and kw.value.id == "max_documents"
    ):
        return False

    return True


def get_single_try(fn: ast.FunctionDef) -> ast.Try:
    tries = [
        stmt
        for stmt in fn.body
        if isinstance(stmt, ast.Try)
    ]
    if len(tries) != 1:
        raise RuntimeError(
            f"Expected exactly one top-level try in run_pipeline(), got {len(tries)}"
        )
    return tries[0]


def ast_without_locations(node: ast.AST) -> str:
    return ast.dump(
        node,
        annotate_fields=True,
        include_attributes=False,
    )


def main() -> int:
    print("=" * 120)
    print("P1-06X13 — FINAL NON-REGRESSION / CLOSURE AUDIT V2")
    print("=" * 120)

    paths = [
        CURRENT_MAIN,
        CURRENT_ELI,
        BACKUP_MAIN,
        BACKUP_ELI,
    ]
    missing = [
        str(path)
        for path in paths
        if not path.is_file()
    ]
    if missing:
        print("MISSING FILES:")
        for item in missing:
            print(" ", item)
        return 2

    print()
    print("1. FINAL HASH GATES")
    print("-" * 120)

    hash_ok = True

    for name, path, expected in (
        (
            "main.py",
            CURRENT_MAIN,
            EXPECTED_CURRENT["main.py"],
        ),
        (
            "modules/eli_scraper.py",
            CURRENT_ELI,
            EXPECTED_CURRENT["modules/eli_scraper.py"],
        ),
        (
            "main.py.p1_06x13c_pre_patch.bak",
            BACKUP_MAIN,
            EXPECTED_BACKUP["main.py.p1_06x13c_pre_patch.bak"],
        ),
        (
            "modules/eli_scraper.py.p1_06x13c_pre_patch.bak",
            BACKUP_ELI,
            EXPECTED_BACKUP["modules/eli_scraper.py.p1_06x13c_pre_patch.bak"],
        ),
    ):
        actual = digest(path)
        passed = actual == expected
        hash_ok = hash_ok and passed
        print(f"{name}: {'PASS' if passed else 'FAIL'}")
        print(f"  expected: {expected}")
        print(f"  actual:   {actual}")

    if not hash_ok:
        print()
        print("P1-06X13 CLOSURE AUDIT V2: ABORT — hash mismatch.")
        return 2

    current_main = source(CURRENT_MAIN)
    backup_main = source(BACKUP_MAIN)
    current_eli = source(CURRENT_ELI)
    backup_eli = source(BACKUP_ELI)

    print()
    print("2. X13A/X13B NON-REGRESSION")
    print("-" * 120)

    current_run = top_function_source(
        current_eli,
        "run",
    )
    backup_run = top_function_source(
        backup_eli,
        "run",
    )

    run_unchanged = current_run == backup_run

    print(
        "eli_scraper.run() byte-normalized source unchanged by X13C:",
        run_unchanged,
    )

    print()
    print("3. X13C ADDITION IN ELI SCRAPER")
    print("-" * 120)

    backup_eli_tree = ast.parse(backup_eli)
    backup_has_finalize = any(
        isinstance(node, ast.FunctionDef)
        and node.name == "finalize_campaign"
        for node in backup_eli_tree.body
    )

    finalize_source = top_function_source(
        current_eli,
        "finalize_campaign",
    )

    finalize_valid = all(
        fragment in finalize_source
        for fragment in (
            ".eli_stage2_resume",
            "state_path.unlink()",
            "state_dir.rmdir()",
            'state.get("scope") != scope',
            "return True",
        )
    )

    print("backup had finalize_campaign():", backup_has_finalize)
    print(
        "current finalize_campaign() structurally valid:",
        finalize_valid,
    )

    print()
    print("4. MAIN PIPELINE AST ISOLATION")
    print("-" * 120)

    backup_fn = top_function_node(
        backup_main,
        "run_pipeline",
    )
    current_fn = top_function_node(
        current_main,
        "run_pipeline",
    )

    backup_try = get_single_try(
        backup_fn
    )
    current_try = get_single_try(
        current_fn
    )

    finalize_matches = [
        index
        for index, stmt in enumerate(
            current_try.body
        )
        if is_finalize_call_stmt(stmt)
    ]

    exactly_one_finalize = (
        len(finalize_matches) == 1
    )

    finalize_is_last_try_stmt = (
        exactly_one_finalize
        and finalize_matches[0]
        == len(current_try.body) - 1
    )

    backup_has_finalize_stmt = any(
        is_finalize_call_stmt(stmt)
        for stmt in backup_try.body
    )

    current_without_finalize = copy.deepcopy(
        current_fn
    )
    stripped_try = get_single_try(
        current_without_finalize
    )

    if exactly_one_finalize:
        del stripped_try.body[
            finalize_matches[0]
        ]

    ast_equivalent_after_removal = (
        exactly_one_finalize
        and ast_without_locations(
            current_without_finalize
        )
        == ast_without_locations(
            backup_fn
        )
    )

    print(
        "finalization absent in X13B backup:",
        not backup_has_finalize_stmt,
    )
    print(
        "exactly one expected finalize statement present:",
        exactly_one_finalize,
    )
    print(
        "finalize statement is last successful try-body statement:",
        finalize_is_last_try_stmt,
    )
    print(
        "run_pipeline() AST equals X13B after removing only finalize statement:",
        ast_equivalent_after_removal,
    )

    print()
    print("5. RESULT")
    print("-" * 120)

    green = all(
        (
            hash_ok,
            run_unchanged,
            not backup_has_finalize,
            finalize_valid,
            not backup_has_finalize_stmt,
            exactly_one_finalize,
            finalize_is_last_try_stmt,
            ast_equivalent_after_removal,
        )
    )

    print(
        "X13A Stage-2 retry implementation preserved:",
        run_unchanged,
    )
    print(
        "X13B persistent resume implementation preserved:",
        run_unchanged,
    )
    print(
        "X13C finalization addition isolated structurally:",
        ast_equivalent_after_removal,
    )
    print(
        "Final production hashes frozen:",
        hash_ok,
    )

    if green:
        print("P1-06X13 FINAL CLOSURE AUDIT V2: GREEN")
        return 0

    print("P1-06X13 FINAL CLOSURE AUDIT V2: RED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
