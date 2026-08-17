from __future__ import annotations

"""
P1-06X13B — POST-PATCH GREEN — persistent automatic resume across process restart.

This test is deliberately synthetic: no EUR-Lex network call is made.

Production contract under test
------------------------------
1. A normal Stage-2 launch persists enough state to recover after a hard
   process interruption.
2. A later NORMAL launch (no --resume flag, no human action) automatically:
   - skips documents already recorded SUCCESS;
   - retries only unfinished/retryable documents;
   - reconstructs final results in original scope order.
3. The 3-total-attempt budget introduced by X13A is persistent across
   process restarts:
   - a document that already exhausted 3 attempts is NOT retried on the
     next launch;
   - repeated restarts therefore cannot create an infinite retry loop.
4. Persistence must survive a real interpreter/process boundary, not merely
   a module reload or an in-memory cache.

Expected post-patch state
-------------------------
X13B persistent cross-process state is present. Both scenarios below
must be GREEN without any manual --resume flag.
"""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "f510e47f2a4cd71c3654c0eee11d65f908c05acc67b99183e1cd3c1adef8b3ed",
}


A = ("Regulation", 2099, 1001)
B = ("Regulation", 2099, 1002)
C = ("Regulation", 2099, 1003)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def synthetic_scope() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"Type": A[0], "Year": A[1], "Number": A[2]},
            {"Type": B[0], "Year": B[1], "Number": B[2]},
            {"Type": C[0], "Year": C[1], "Number": C[2]},
        ]
    )


def frame_keys(df: pd.DataFrame) -> list[tuple[str, int, int]]:
    return [
        (
            str(row["Type"]),
            int(row["Year"]),
            int(row["Number"]),
        )
        for _, row in df.iterrows()
    ]


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )


def worker(
    *,
    scenario: str,
    phase: str,
    state_root: Path,
) -> int:
    # Import production only inside the worker process.
    sys.path.insert(0, str(ROOT))

    import config
    from modules import eli_scraper

    input_root = state_root / "input"
    input_root.mkdir(parents=True, exist_ok=True)

    # Keep ALL persistence inside the temporary scenario root.
    config.DATA_PATH = state_root
    config.INPUTS_FOLDER = "input"
    config.ELI_AUTO_RETRY_MAX_ATTEMPTS = 3
    config.ensure_directories = lambda: input_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    calls: list[list[tuple[str, int, int]]] = []
    call_index = 0

    def fake_parallel(
        df: pd.DataFrame,
        proxies=None,
        output_path=".",
        n_jobs=None,
        verbose=None,
        limit=None,
    ) -> list[bool]:
        nonlocal call_index

        del proxies, output_path, n_jobs, verbose

        work = df.copy()
        if limit is not None:
            work = work.iloc[:limit]

        keys = frame_keys(work)
        calls.append(keys)
        call_index += 1

        # Persist harness-side evidence BEFORE a synthetic hard exit.
        write_json(
            state_root / f"harness_calls_{scenario}_{phase}.json",
            {
                "calls": calls,
                "call_index": call_index,
            },
        )

        if scenario == "crash_resume":
            if phase == "crash":
                if call_index == 1:
                    if keys != [A, B, C]:
                        raise AssertionError(
                            f"first crash phase worklist={keys!r}"
                        )
                    # A and C succeed; B remains retryable.
                    return [True, False, True]

                if call_index == 2:
                    if keys != [B]:
                        raise AssertionError(
                            f"second crash phase worklist={keys!r}"
                        )
                    # Simulate abrupt interpreter loss during B retry.
                    os._exit(77)

                raise AssertionError(
                    f"unexpected crash phase call #{call_index}: {keys!r}"
                )

            if phase == "resume":
                # Correct persistent resume MUST call only B.
                if call_index == 1 and keys == [B]:
                    return [True]

                # Current pre-X13B behavior is allowed to complete so the
                # parent can diagnose the incorrect all-document replay.
                return [True] * len(keys)

        if scenario == "budget":
            if phase == "exhaust":
                if call_index == 1:
                    return [True, False, True]
                if call_index == 2:
                    return [False]
                if call_index == 3:
                    return [False]

                raise AssertionError(
                    "attempt budget exceeded inside one process: "
                    f"call #{call_index}, worklist={keys!r}"
                )

            if phase == "restart":
                # Correct behavior: this function must never be called.
                # If current production calls it, return success only so
                # the parent can inspect and mark the scenario RED.
                return [True] * len(keys)

        raise AssertionError(
            f"unknown worker scenario/phase: {scenario}/{phase}"
        )

    eli_scraper.scrape_documents_parallel = fake_parallel

    result = eli_scraper.run(
        synthetic_scope(),
        proxies=None,
        limit=None,
    )

    write_json(
        state_root / f"worker_result_{scenario}_{phase}.json",
        {
            "scenario": scenario,
            "phase": phase,
            "calls": calls,
            "result": result,
        },
    )

    return 0


def run_child(
    *,
    scenario: str,
    phase: str,
    state_root: Path,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(Path(__file__).resolve()),
            "--worker",
            "--scenario",
            scenario,
            "--phase",
            phase,
            "--state-root",
            str(state_root),
        ],
        cwd=str(ROOT),
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def load_result(
    root: Path,
    scenario: str,
    phase: str,
) -> dict[str, Any] | None:
    path = root / f"worker_result_{scenario}_{phase}.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_calls(
    root: Path,
    scenario: str,
    phase: str,
) -> list[list[list[Any]]]:
    result = load_result(root, scenario, phase)
    if result is not None:
        return result.get("calls", [])

    path = root / f"harness_calls_{scenario}_{phase}.json"
    if not path.is_file():
        return []

    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload.get("calls", [])


def scenario_crash_resume(base: Path) -> dict[str, Any]:
    root = base / "crash_resume"
    root.mkdir(parents=True, exist_ok=True)

    first = run_child(
        scenario="crash_resume",
        phase="crash",
        state_root=root,
    )

    first_calls = load_calls(
        root,
        "crash_resume",
        "crash",
    )

    second = run_child(
        scenario="crash_resume",
        phase="resume",
        state_root=root,
    )

    second_result = load_result(
        root,
        "crash_resume",
        "resume",
    )

    expected_first_calls = [
        [list(A), list(B), list(C)],
        [list(B)],
    ]
    expected_second_calls = [
        [list(B)],
    ]
    expected_final = [
        True,
        True,
        True,
    ]

    passed = (
        first.returncode == 77
        and first_calls == expected_first_calls
        and second.returncode == 0
        and second_result is not None
        and second_result.get("calls") == expected_second_calls
        and second_result.get("result") == expected_final
    )

    return {
        "name": "A — hard crash then normal automatic resume",
        "first_returncode": first.returncode,
        "first_calls": first_calls,
        "expected_first_calls": expected_first_calls,
        "second_returncode": second.returncode,
        "second_calls": (
            second_result.get("calls")
            if second_result is not None
            else None
        ),
        "expected_second_calls": expected_second_calls,
        "second_final": (
            second_result.get("result")
            if second_result is not None
            else None
        ),
        "expected_final": expected_final,
        "passed": passed,
        "first_stderr": first.stderr[-2000:],
        "second_stderr": second.stderr[-2000:],
    }


def scenario_budget_persists(base: Path) -> dict[str, Any]:
    root = base / "budget"
    root.mkdir(parents=True, exist_ok=True)

    first = run_child(
        scenario="budget",
        phase="exhaust",
        state_root=root,
    )

    first_result = load_result(
        root,
        "budget",
        "exhaust",
    )

    second = run_child(
        scenario="budget",
        phase="restart",
        state_root=root,
    )

    second_result = load_result(
        root,
        "budget",
        "restart",
    )

    expected_first_calls = [
        [list(A), list(B), list(C)],
        [list(B)],
        [list(B)],
    ]
    expected_first_final = [
        True,
        False,
        True,
    ]

    # After 3 total B attempts, a fresh process must NOT restart the budget.
    expected_second_calls: list[Any] = []
    expected_second_final = [
        True,
        False,
        True,
    ]

    passed = (
        first.returncode == 0
        and first_result is not None
        and first_result.get("calls") == expected_first_calls
        and first_result.get("result") == expected_first_final
        and second.returncode == 0
        and second_result is not None
        and second_result.get("calls") == expected_second_calls
        and second_result.get("result") == expected_second_final
    )

    return {
        "name": "B — retry budget survives process restart",
        "first_returncode": first.returncode,
        "first_calls": (
            first_result.get("calls")
            if first_result is not None
            else None
        ),
        "expected_first_calls": expected_first_calls,
        "first_final": (
            first_result.get("result")
            if first_result is not None
            else None
        ),
        "expected_first_final": expected_first_final,
        "second_returncode": second.returncode,
        "second_calls": (
            second_result.get("calls")
            if second_result is not None
            else None
        ),
        "expected_second_calls": expected_second_calls,
        "second_final": (
            second_result.get("result")
            if second_result is not None
            else None
        ),
        "expected_second_final": expected_second_final,
        "passed": passed,
        "first_stderr": first.stderr[-2000:],
        "second_stderr": second.stderr[-2000:],
    }


def print_result(result: dict[str, Any]) -> None:
    print("-" * 120)
    print(result["name"])
    print("-" * 120)

    for key, value in result.items():
        if key in {
            "name",
            "passed",
            "first_stderr",
            "second_stderr",
        }:
            continue
        print(f"{key}: {value}")

    if result.get("first_stderr"):
        print("first stderr tail:")
        print(result["first_stderr"])

    if result.get("second_stderr"):
        print("second stderr tail:")
        print(result["second_stderr"])

    print("RESULT:", "PASS" if result["passed"] else "RED")
    print()


def parent() -> int:
    print("=" * 120)
    print("P1-06X13B — POST-PATCH GREEN — PERSISTENT AUTO-RESUME ACROSS PROCESS RESTART")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN X13B POST-PATCH HASH GATES")
    print("=" * 120)

    hashes_ok = True

    for relative, expected in EXPECTED_HASHES.items():
        actual = digest(ROOT / relative)
        passed = actual == expected
        hashes_ok = hashes_ok and passed

        print(
            f"{relative} => {'PASS' if passed else 'FAIL'}\n"
            f"  expected: {expected}\n"
            f"  actual:   {actual}"
        )

    if not hashes_ok:
        print()
        print(
            "ABORT: production baseline differs from the frozen "
            "X13A-GREEN state."
        )
        return 2

    print()
    print("=" * 120)
    print("2. CROSS-PROCESS RECOVERY SCENARIOS")
    print("=" * 120)

    with tempfile.TemporaryDirectory(
        prefix="p1_06x13b_",
    ) as tmp:
        base = Path(tmp)

        results = [
            scenario_crash_resume(base),
            scenario_budget_persists(base),
        ]

        for result in results:
            print_result(result)

    all_green = all(
        result["passed"]
        for result in results
    )

    print("=" * 120)
    print("3. RESULT")
    print("=" * 120)
    print("Frozen X13B post-patch baseline:", hashes_ok)
    print("Cross-process persistent auto-resume:", all_green)
    print("Manual --resume required by target contract: NO")
    print("Retry budget resets after restart: NO")
    print("Maximum attempts per document: 3 TOTAL")
    print("Infinite restart/retry loop allowed: NO")

    if all_green:
        print("P1-06X13B POST-PATCH: GREEN")
        return 0

    print(
        "P1-06X13B POST-PATCH: RED — "
        "persistent cross-process resume contract is not satisfied."
    )
    return 1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--worker",
        action="store_true",
    )
    parser.add_argument(
        "--scenario",
        choices=["crash_resume", "budget"],
    )
    parser.add_argument(
        "--phase",
        choices=["crash", "resume", "exhaust", "restart"],
    )
    parser.add_argument(
        "--state-root",
        type=Path,
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.worker:
        if (
            args.scenario is None
            or args.phase is None
            or args.state_root is None
        ):
            raise RuntimeError(
                "worker mode requires --scenario, --phase and --state-root"
            )

        return worker(
            scenario=args.scenario,
            phase=args.phase,
            state_root=args.state_root,
        )

    return parent()


if __name__ == "__main__":
    raise SystemExit(main())
