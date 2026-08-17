from __future__ import annotations

"""
P1-06X13A — RED — bounded automatic Stage-2 recovery.

Goal
----
Prove that ELI Stage 2 automatically retries ONLY failed documents,
with a strict bounded budget, then lets the pipeline continue even if
some documents are still failing.

Target production contract
--------------------------
- Maximum attempts per document: 3 TOTAL (initial + at most 2 retries).
- SUCCESS documents are never retried inside the same Stage-2 run.
- Failed worklist shrinks between attempts.
- No infinite loop / no fourth attempt.
- If failures remain after attempt 3, Stage 2 returns their final False
  state and main.run_pipeline continues to XML parsing/chunking.
- This RED harness must not modify production code.

Expected pre-patch state
------------------------
Current eli_scraper.run() invokes scrape_documents_parallel() only once,
so the bounded automatic retry scenarios must be RED before the patch.
"""

from hashlib import sha256
from pathlib import Path
import sys
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
import main
from modules import eli_scraper


PHASE = "P1-06X13A"

EXPECTED_PRE_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "modules/eli_scraper.py":
        "12b8942c82e98beff029f2e2789120300fea8a9ed3990bcd9bf8dc33b8dd67a0",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def doc_key(row: pd.Series) -> tuple[str, int, int]:
    return (
        str(row["Type"]),
        int(row["Year"]),
        int(row["Number"]),
    )


def frame_keys(df: pd.DataFrame) -> list[tuple[str, int, int]]:
    return [
        doc_key(row)
        for _, row in df.iterrows()
    ]


def synthetic_scope() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"Type": "Regulation", "Year": 2099, "Number": 1001},
            {"Type": "Regulation", "Year": 2099, "Number": 1002},
            {"Type": "Regulation", "Year": 2099, "Number": 1003},
        ]
    )


def run_retry_scenario(
    *,
    name: str,
    responses: list[list[bool]],
    expected_worklists: list[list[tuple[str, int, int]]],
    expected_final: list[bool],
) -> dict[str, Any]:
    original_parallel = eli_scraper.scrape_documents_parallel
    original_ensure = config.ensure_directories

    calls: list[list[tuple[str, int, int]]] = []
    remaining_responses = list(responses)

    def fake_parallel(
        df: pd.DataFrame,
        proxies=None,
        output_path=".",
        n_jobs=None,
        verbose=None,
        limit=None,
    ) -> list[bool]:
        del proxies, output_path, n_jobs, verbose

        work = df.copy()
        if limit is not None:
            work = work.iloc[:limit]

        keys = frame_keys(work)
        calls.append(keys)

        if not remaining_responses:
            raise AssertionError(
                f"{name}: unexpected extra retry call #{len(calls)}"
            )

        response = remaining_responses.pop(0)

        if len(response) != len(keys):
            raise AssertionError(
                f"{name}: fake response length={len(response)} "
                f"but worklist length={len(keys)}"
            )

        return response

    eli_scraper.scrape_documents_parallel = fake_parallel
    config.ensure_directories = lambda: None

    try:
        result = eli_scraper.run(
            synthetic_scope(),
            proxies=None,
            limit=None,
        )
    finally:
        eli_scraper.scrape_documents_parallel = original_parallel
        config.ensure_directories = original_ensure

    passed = (
        calls == expected_worklists
        and result == expected_final
        and not remaining_responses
    )

    return {
        "name": name,
        "calls": calls,
        "result": result,
        "expected_worklists": expected_worklists,
        "expected_final": expected_final,
        "unused_fake_responses": remaining_responses,
        "passed": passed,
    }


def run_main_continuation_baseline() -> dict[str, Any]:
    """
    Lock the user's required downstream behavior:
    residual Stage-2 failures MUST NOT block Stage 3/4 after retry exhaustion.
    """
    originals = {
        "validate_config": config.validate_config,
        "ensure_directories": config.ensure_directories,
        "load_step1": main._load_step1_result,
        "eli_run": main.eli_scraper.run,
        "xml_run": main.xml_parser.run,
        "chunk_run": main.chunking.run,
    }

    calls: list[str] = []

    config.validate_config = lambda require_excel=False: []
    config.ensure_directories = lambda: None
    main._load_step1_result = synthetic_scope

    def fake_eli_run(*args, **kwargs):
        del args, kwargs
        calls.append("eli")
        # Synthetic final state AFTER retry budget exhaustion:
        # one document still fails.
        return [True, False, True]

    def fake_xml_run():
        calls.append("xml")
        return None

    def fake_chunk_run():
        calls.append("chunk")
        return None

    main.eli_scraper.run = fake_eli_run
    main.xml_parser.run = fake_xml_run
    main.chunking.run = fake_chunk_run

    try:
        result = main.run_pipeline(
            from_step=2,
            max_documents=None,
            with_confluence=False,
        )
    finally:
        config.validate_config = originals["validate_config"]
        config.ensure_directories = originals["ensure_directories"]
        main._load_step1_result = originals["load_step1"]
        main.eli_scraper.run = originals["eli_run"]
        main.xml_parser.run = originals["xml_run"]
        main.chunking.run = originals["chunk_run"]

    expected_calls = ["eli", "xml", "chunk"]

    return {
        "result": result,
        "calls": calls,
        "expected_calls": expected_calls,
        "passed": result is True and calls == expected_calls,
    }


def print_scenario(result: dict[str, Any]) -> None:
    print("-" * 120)
    print(result["name"])
    print("-" * 120)
    print("actual worklists:")
    for index, worklist in enumerate(result["calls"], start=1):
        print(f"  attempt {index}: {worklist}")
    print("expected worklists:")
    for index, worklist in enumerate(
        result["expected_worklists"],
        start=1,
    ):
        print(f"  attempt {index}: {worklist}")
    print("actual final:", result["result"])
    print("expected final:", result["expected_final"])
    print("unused fake responses:", result["unused_fake_responses"])
    print("RESULT:", "PASS" if result["passed"] else "RED")
    print()


def main_test() -> int:
    print("=" * 120)
    print("P1-06X13A — RED — BOUNDED AUTOMATIC STAGE-2 RECOVERY")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. PRE-PATCH HASH GATES")
    print("=" * 120)

    hashes_ok = True
    for relative, expected in EXPECTED_PRE_HASHES.items():
        path = ROOT / relative
        actual = digest(path)
        passed = actual == expected
        hashes_ok = hashes_ok and passed
        print(
            f"{relative} => {'PASS' if passed else 'FAIL'}\n"
            f"  expected: {expected}\n"
            f"  actual:   {actual}"
        )

    if not hashes_ok:
        print()
        print("ABORT: production baseline differs from frozen X12 final hashes.")
        return 2

    a = ("Regulation", 2099, 1001)
    b = ("Regulation", 2099, 1002)
    c = ("Regulation", 2099, 1003)

    print()
    print("=" * 120)
    print("2. BOUNDED RETRY SCENARIOS")
    print("=" * 120)
    print()

    scenarios = [
        run_retry_scenario(
            name="A — one failure recovers on attempt 2",
            responses=[
                [True, False, True],
                [True],
            ],
            expected_worklists=[
                [a, b, c],
                [b],
            ],
            expected_final=[
                True,
                True,
                True,
            ],
        ),
        run_retry_scenario(
            name="B — persistent failure stops after attempt 3",
            responses=[
                [True, False, True],
                [False],
                [False],
            ],
            expected_worklists=[
                [a, b, c],
                [b],
                [b],
            ],
            expected_final=[
                True,
                False,
                True,
            ],
        ),
        run_retry_scenario(
            name="C — failed worklist shrinks across attempts",
            responses=[
                [False, False, True],
                [True, False],
                [True],
            ],
            expected_worklists=[
                [a, b, c],
                [a, b],
                [b],
            ],
            expected_final=[
                True,
                True,
                True,
            ],
        ),
    ]

    for result in scenarios:
        print_scenario(result)

    print("=" * 120)
    print("3. DOWNSTREAM CONTINUATION BASELINE")
    print("=" * 120)

    continuation = run_main_continuation_baseline()
    print("run_pipeline:", continuation["result"])
    print("calls:", continuation["calls"])
    print("expected:", continuation["expected_calls"])
    print(
        "CONTINUE AFTER RESIDUAL FAILURE:",
        "PASS" if continuation["passed"] else "FAIL",
    )

    retry_green = all(
        item["passed"]
        for item in scenarios
    )
    continuation_green = continuation["passed"]

    print()
    print("=" * 120)
    print("4. RESULT")
    print("=" * 120)
    print("Production hashes frozen:", hashes_ok)
    print("Automatic bounded retry contract:", retry_green)
    print("Pipeline continues after retry exhaustion:", continuation_green)
    print("Maximum attempts required by contract: 3 TOTAL")
    print("Infinite retry allowed: NO")

    if retry_green and continuation_green:
        print("P1-06X13A: GREEN")
        return 0

    if not retry_green and continuation_green:
        print(
            "P1-06X13A: EXPECTED CLEAN RED — "
            "current Stage 2 has no bounded automatic retry yet."
        )
        return 1

    print(
        "P1-06X13A: RED WITH BASELINE REGRESSION — "
        "diagnose before any production patch."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main_test()
    )
