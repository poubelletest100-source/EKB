from __future__ import annotations

"""
P1-06X13 — FINAL NON-REGRESSION / CLOSURE AUDIT

Purpose
-------
Prove that the final X13C patch did not alter the already-GREEN X13A/X13B
Stage-2 run() implementation, and that main.py changed from the X13C backup
only by the expected campaign-finalization call.

No network access. No production write.
"""

import ast
from hashlib import sha256
from pathlib import Path
import difflib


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


def normalized(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def top_function(source: str, name: str) -> str:
    tree = ast.parse(source)
    matches = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == name
    ]
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one top-level {name}(), got {len(matches)}"
        )
    node = matches[0]
    if node.end_lineno is None:
        raise RuntimeError(f"No end_lineno for {name}()")
    lines = source.splitlines()
    return "\n".join(lines[node.lineno - 1:node.end_lineno])


def main() -> int:
    print("=" * 120)
    print("P1-06X13 — FINAL NON-REGRESSION / CLOSURE AUDIT")
    print("=" * 120)

    required = [
        CURRENT_MAIN,
        CURRENT_ELI,
        BACKUP_MAIN,
        BACKUP_ELI,
    ]

    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        print("MISSING FILES:")
        for path in missing:
            print(" ", path)
        return 2

    print()
    print("1. FINAL HASH GATES")
    print("-" * 120)

    hash_ok = True

    current_pairs = [
        ("main.py", CURRENT_MAIN),
        ("modules/eli_scraper.py", CURRENT_ELI),
    ]
    backup_pairs = [
        ("main.py.p1_06x13c_pre_patch.bak", BACKUP_MAIN),
        ("modules/eli_scraper.py.p1_06x13c_pre_patch.bak", BACKUP_ELI),
    ]

    for name, path in current_pairs:
        expected = EXPECTED_CURRENT[name]
        actual = digest(path)
        passed = actual == expected
        hash_ok = hash_ok and passed
        print(f"{name}: {'PASS' if passed else 'FAIL'}")
        print(f"  expected: {expected}")
        print(f"  actual:   {actual}")

    for name, path in backup_pairs:
        expected = EXPECTED_BACKUP[name]
        actual = digest(path)
        passed = actual == expected
        hash_ok = hash_ok and passed
        print(f"{name}: {'PASS' if passed else 'FAIL'}")
        print(f"  expected: {expected}")
        print(f"  actual:   {actual}")

    if not hash_ok:
        print()
        print("P1-06X13 CLOSURE AUDIT: ABORT — hash baseline mismatch.")
        return 2

    current_main = normalized(CURRENT_MAIN)
    backup_main = normalized(BACKUP_MAIN)
    current_eli = normalized(CURRENT_ELI)
    backup_eli = normalized(BACKUP_ELI)

    print()
    print("2. X13A/X13B NON-REGRESSION")
    print("-" * 120)

    current_run = top_function(current_eli, "run")
    backup_run = top_function(backup_eli, "run")

    run_unchanged = current_run == backup_run

    print(
        "eli_scraper.run() byte-normalized source unchanged by X13C:",
        run_unchanged,
    )

    if not run_unchanged:
        print("Unexpected run() diff:")
        for line in difflib.unified_diff(
            backup_run.splitlines(),
            current_run.splitlines(),
            fromfile="X13B run()",
            tofile="X13C run()",
            lineterm="",
        ):
            print(line)

    print()
    print("3. X13C ADDITION IN ELI SCRAPER")
    print("-" * 120)

    current_finalize = top_function(
        current_eli,
        "finalize_campaign",
    )

    finalize_present = all(
        fragment in current_finalize
        for fragment in (
            ".eli_stage2_resume",
            "state_path.unlink()",
            "state_dir.rmdir()",
            'state.get("scope") != scope',
            "return True",
        )
    )

    backup_tree = ast.parse(backup_eli)
    backup_has_finalize = any(
        isinstance(node, ast.FunctionDef)
        and node.name == "finalize_campaign"
        for node in backup_tree.body
    )

    print("backup had finalize_campaign():", backup_has_finalize)
    print("current finalize_campaign() structurally valid:", finalize_present)

    print()
    print("4. MAIN PIPELINE CHANGE")
    print("-" * 120)

    backup_pipeline = top_function(
        backup_main,
        "run_pipeline",
    )
    current_pipeline = top_function(
        current_main,
        "run_pipeline",
    )

    expected_block = """        if from_step <= 2:
            eli_scraper.finalize_campaign(
                df_links,
                limit=max_documents,
            )"""

    finalization_present = expected_block in current_pipeline
    finalization_absent_before = (
        "eli_scraper.finalize_campaign(" not in backup_pipeline
    )

    current_finalize_pos = current_pipeline.find(
        "eli_scraper.finalize_campaign("
    )
    current_except_pos = current_pipeline.find(
        "except Exception:"
    )

    finalization_inside_success_path = (
        current_finalize_pos >= 0
        and current_except_pos >= 0
        and current_finalize_pos < current_except_pos
    )

    print("finalization absent in X13B backup:", finalization_absent_before)
    print("expected finalization block present now:", finalization_present)
    print(
        "finalization remains before exception handler:",
        finalization_inside_success_path,
    )

    # Remove the exact new block and compare run_pipeline() to the backup.
    stripped_current = current_pipeline.replace(
        "\n" + expected_block + "\n",
        "\n",
        1,
    )

    main_only_expected_change = (
        stripped_current == backup_pipeline
    )

    print(
        "run_pipeline() differs from X13B only by expected block:",
        main_only_expected_change,
    )

    print()
    print("5. RESULT")
    print("-" * 120)

    green = all(
        (
            hash_ok,
            run_unchanged,
            not backup_has_finalize,
            finalize_present,
            finalization_absent_before,
            finalization_present,
            finalization_inside_success_path,
            main_only_expected_change,
        )
    )

    print("X13A Stage-2 retry implementation preserved:", run_unchanged)
    print("X13B persistent resume implementation preserved:", run_unchanged)
    print("X13C finalization addition isolated:", main_only_expected_change)
    print("Final production hashes frozen:", hash_ok)

    if green:
        print("P1-06X13 FINAL CLOSURE AUDIT: GREEN")
        return 0

    print("P1-06X13 FINAL CLOSURE AUDIT: RED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
