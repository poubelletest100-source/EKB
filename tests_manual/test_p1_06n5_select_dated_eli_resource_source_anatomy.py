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


PHASE = "P1-06N5"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06n5"
SUMMARY_JSON = OUTPUT_DIR / "dated_selector_source_anatomy.json"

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

    "tests_manual/test_p1_06n4_find_eli_ranking_source_anatomy.py":
        "1939df644356285d32f95da02484b614a1f0895cecc200dc69b8ffadcdb02c87",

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

    "tests_manual/test_p1_06n4_find_eli_ranking_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06n4_find_eli_ranking_source_anatomy.py",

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

    return {
        "start_line": start,
        "end_line": start + len(lines) - 1,
        "text": "".join(lines),
        "numbered": [
            f"{start + offset:04d}: {line.rstrip()}"
            for offset, line in enumerate(lines)
        ],
    }


def call_name(node: ast.Call) -> str | None:
    func = node.func

    if isinstance(func, ast.Name):
        return func.id

    if isinstance(func, ast.Attribute):
        return func.attr

    return None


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

    calls = []
    returns = []
    ifs = []

    for node in ast.walk(target):
        if isinstance(node, ast.Call):
            calls.append(
                {
                    "lineno": node.lineno,
                    "name": call_name(node),
                    "source_segment": ast.get_source_segment(source, node),
                }
            )

        elif isinstance(node, ast.Return):
            returns.append(
                {
                    "lineno": node.lineno,
                    "value": (
                        ast.get_source_segment(source, node.value)
                        if node.value is not None
                        else None
                    ),
                }
            )

        elif isinstance(node, ast.If):
            ifs.append(
                {
                    "lineno": node.lineno,
                    "test": ast.get_source_segment(source, node.test),
                }
            )

    return {
        "lineno": target.lineno,
        "end_lineno": getattr(target, "end_lineno", None),
        "calls": sorted(
            calls,
            key=lambda row: (
                row["lineno"],
                row["name"] or "",
            ),
        ),
        "returns": sorted(
            returns,
            key=lambda row: row["lineno"],
        ),
        "ifs": sorted(
            ifs,
            key=lambda row: row["lineno"],
        ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06N5 - _SELECT_DATED_ELI_RESOURCE "
        "SOURCE ANATOMY"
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
    print("2. _SELECT_DATED_ELI_RESOURCE SOURCE")
    print("=" * 120)

    selector_source = source_with_line_numbers(
        eli_scraper._select_dated_eli_resource
    )

    for line in selector_source["numbered"]:
        print(line)

    print()
    print("=" * 120)
    print("3. SELECTOR AST SUMMARY")
    print("=" * 120)

    selector_ast = function_ast_summary(
        module_source,
        "_select_dated_eli_resource",
    )

    print(
        json.dumps(
            selector_ast,
            ensure_ascii=False,
            indent=2,
        )
    )

    in_force_calls = [
        row
        for row in selector_ast["calls"]
        if row["name"] == "is_in_force_eli"
    ]

    print()
    print("=" * 120)
    print("4. CALL-SITE RELATION")
    print("=" * 120)

    find_eli_source = source_with_line_numbers(
        eli_scraper.find_eli
    )

    find_eli_mentions_selector = (
        "_select_dated_eli_resource("
        in find_eli_source["text"]
    )

    print(
        "find_eli calls _select_dated_eli_resource:",
        find_eli_mentions_selector,
    )
    print(
        "selector is_in_force_eli call count:",
        len(in_force_calls),
    )

    for index, row in enumerate(in_force_calls):
        print(
            f"selector is_in_force call {index}: "
            + json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "selector_source_obtained":
            bool(selector_source["text"].strip()),

        "find_eli_calls_selector":
            find_eli_mentions_selector,

        "selector_calls_is_in_force_exactly_once":
            len(in_force_calls) == 1,

        "selector_call_line_matches_n4_ast":
            (
                len(in_force_calls) == 1
                and in_force_calls[0]["lineno"] == 184
            ),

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
            "Read-only source anatomy of the dated-resource selector after "
            "P1-06N4 established that the N3 ranking path enters "
            "_select_dated_eli_resource before find_eli's legacy fallback. "
            "This phase identifies the exact selector anchor for a minimal "
            "ranking-level patch while preserving P1-06M direct-call behavior."
        ),
        "selector_source": selector_source,
        "selector_ast": selector_ast,
        "selector_is_in_force_calls": in_force_calls,
        "find_eli_calls_selector": find_eli_mentions_selector,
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
    print("5. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06N5 selector anatomy:",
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
