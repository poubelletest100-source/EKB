from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06N4"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06n4"
SUMMARY_JSON = OUTPUT_DIR / "ranking_source_anatomy.json"

N3_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06n3_unknown_oj_status_clean_red_pre_patch_20260816"
)

P1_06M_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06m_consolidated_missing_status_oj_fallback_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "e533d38e9705eb8341d93b9f73e8551a75b8484c0260bd4fc0df9c4bef9ef5ba",

    "tests_manual/test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py":
        "1dae10cce35bcc22ff6ae345f0ba90441daf3a7a733892181fef4646b641aa5c",

    "N3-PREPATCH/MANIFEST.json":
        "c5a997fd8186138e987995fc3ad743e413257382593b6aa5db9284288974e41b",

    "N3-PREPATCH/SHA256SUMS.txt":
        "b4fbbaa94d1cc7aef920564d9e05ecc44b1063822a9caa277686132a68d17684",

    "P1-06M/MANIFEST.json":
        "ff4cc2bdc0153143d157cb16cdcce8bb64c9011b638a7fee030bb484019ec811",

    "P1-06M/SHA256SUMS.txt":
        "e36bba49e6ecdaabf9d3c3a117133dc8227a168fc77f6ec3123dfdc2778bb555",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py",

    "N3-PREPATCH/MANIFEST.json":
        N3_PREPATCH / "MANIFEST.json",

    "N3-PREPATCH/SHA256SUMS.txt":
        N3_PREPATCH / "SHA256SUMS.txt",

    "P1-06M/MANIFEST.json":
        P1_06M_CHECKPOINT / "MANIFEST.json",

    "P1-06M/SHA256SUMS.txt":
        P1_06M_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def source_with_line_numbers(obj) -> dict:
    lines, start = inspect.getsourcelines(obj)

    numbered = [
        f"{start + offset:04d}: {line.rstrip()}"
        for offset, line in enumerate(lines)
    ]

    return {
        "start_line": start,
        "end_line": start + len(lines) - 1,
        "text": "".join(lines),
        "numbered": numbered,
    }


def call_name(node: ast.Call) -> str | None:
    func = node.func

    if isinstance(func, ast.Name):
        return func.id

    if isinstance(func, ast.Attribute):
        return func.attr

    return None


def ast_calls(source: str) -> list[dict]:
    tree = ast.parse(source)

    rows = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        name = call_name(node)

        if name != "is_in_force_eli":
            continue

        rows.append(
            {
                "lineno": node.lineno,
                "col_offset": node.col_offset,
                "end_lineno": getattr(node, "end_lineno", None),
                "end_col_offset": getattr(node, "end_col_offset", None),
                "source_segment": ast.get_source_segment(source, node),
            }
        )

    return sorted(
        rows,
        key=lambda row: (
            row["lineno"],
            row["col_offset"],
        ),
    )


def function_ast_summary(source: str, function_name: str) -> dict:
    tree = ast.parse(source)

    target = None

    for node in tree.body:
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == function_name
        ):
            target = node
            break

    if target is None:
        raise RuntimeError(
            f"Function not found in AST: {function_name}"
        )

    names_called = []

    for node in ast.walk(target):
        if isinstance(node, ast.Call):
            name = call_name(node)
            if name:
                names_called.append(name)

    returns = []

    for node in ast.walk(target):
        if isinstance(node, ast.Return):
            returns.append(
                {
                    "lineno": node.lineno,
                    "value": ast.get_source_segment(source, node.value)
                    if node.value is not None
                    else None,
                }
            )

    return {
        "lineno": target.lineno,
        "end_lineno": getattr(target, "end_lineno", None),
        "called_names": sorted(set(names_called)),
        "returns": sorted(
            returns,
            key=lambda row: row["lineno"],
        ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06N4 - FIND_ELI / IS_IN_FORCE_ELI "
        "RANKING SOURCE ANATOMY"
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
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual

        print(
            name,
            "=>",
            "PASS" if actual == expected else "FAIL",
        )
        print("  SHA256:", actual)

        if actual != expected:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    module_path = ROOT / "modules" / "eli_scraper.py"
    module_source = module_path.read_text(
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("2. FIND_ELI SOURCE")
    print("=" * 120)

    find_eli_source = source_with_line_numbers(
        eli_scraper.find_eli
    )

    for line in find_eli_source["numbered"]:
        print(line)

    print()
    print("=" * 120)
    print("3. IS_IN_FORCE_ELI SOURCE")
    print("=" * 120)

    in_force_source = source_with_line_numbers(
        eli_scraper.is_in_force_eli
    )

    for line in in_force_source["numbered"]:
        print(line)

    print()
    print("=" * 120)
    print("4. AST CALL SITES TO is_in_force_eli")
    print("=" * 120)

    calls = ast_calls(module_source)

    for index, row in enumerate(calls):
        print(
            f"CALL {index}: "
            + json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    print()
    print("=" * 120)
    print("5. FUNCTION AST SUMMARIES")
    print("=" * 120)

    find_eli_ast = function_ast_summary(
        module_source,
        "find_eli",
    )

    in_force_ast = function_ast_summary(
        module_source,
        "is_in_force_eli",
    )

    print(
        "find_eli:",
        json.dumps(
            find_eli_ast,
            ensure_ascii=False,
            indent=2,
        ),
    )

    print(
        "is_in_force_eli:",
        json.dumps(
            in_force_ast,
            ensure_ascii=False,
            indent=2,
        ),
    )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "find_eli_source_obtained":
            bool(find_eli_source["text"].strip()),

        "is_in_force_eli_source_obtained":
            bool(in_force_source["text"].strip()),

        "at_least_one_is_in_force_call_site":
            len(calls) >= 1,

        "find_eli_calls_is_in_force_eli":
            "is_in_force_eli"
            in find_eli_ast["called_names"],

        "production_hashes_unchanged":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,
        "purpose": (
            "Read-only source anatomy before the N4 patch. "
            "Locate the exact current find_eli call-site(s) that consume "
            "is_in_force_eli so N3 can be fixed at ranking level while "
            "preserving P1-06M direct-call fallback behavior."
        ),
        "find_eli_source": find_eli_source,
        "is_in_force_eli_source": in_force_source,
        "is_in_force_call_sites": calls,
        "find_eli_ast": find_eli_ast,
        "is_in_force_eli_ast": in_force_ast,
        "checks": checks,
        "failing_checks": failing,
        "overall_anatomy_green": not failing,
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },
        "production_code_modified": False,
        "network_used": False,
        "contract_modified": False,
    }

    SUMMARY_JSON.write_text(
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
    print("6. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("7. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06N4 source anatomy:",
        "GREEN" if not failing else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
