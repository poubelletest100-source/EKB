from __future__ import annotations

"""
P1-06X13C — CLEAN RED — campaign finalization / future retry-cycle reset.

Purpose
-------
X13B intentionally keeps exhausted Stage-2 retry state across process
restarts. That prevents attempt #4 after a crash/restart, but without a
campaign-finalization boundary the same exhausted state would also block
every genuinely new future pipeline run forever.

Target contract
---------------
A. Successful pipeline completion:
   1. Stage 2 has an exhausted persistent state, e.g. [True, False, True].
   2. A normal run_pipeline() resumes that state and continues Stage 3/4.
   3. Only AFTER the enabled downstream pipeline finishes successfully,
      the Stage-2 persistent state for that exact worklist is finalized.
   4. A later normal Stage-2 run is a NEW campaign and receives a fresh
      retry budget (attempt numbering starts again at 1).

B. Failed/interrupted downstream pipeline:
   1. Stage 2 has an exhausted persistent state.
   2. Stage 3/4 raises and run_pipeline() returns False.
   3. The Stage-2 state MUST remain.
   4. A restart must NOT create attempt #4 or reset the exhausted budget.

No EUR-Lex network access is used.
"""

from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
import main
from modules import eli_scraper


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


def state_files(input_root: Path) -> list[Path]:
    root = input_root / ".eli_stage2_resume"
    if not root.is_dir():
        return []
    return sorted(
        path
        for path in root.glob("*.json")
        if path.is_file()
    )


class PatchedEnvironment:
    def __init__(
        self,
        *,
        root: Path,
    ) -> None:
        self.root = root
        self.input_root = root / "input"

        self.originals: dict[str, Any] = {}

    def __enter__(self):
        self.originals = {
            "data_path": config.DATA_PATH,
            "inputs_folder": config.INPUTS_FOLDER,
            "ensure_directories": config.ensure_directories,
            "validate_config": config.validate_config,
            "load_step1": main._load_step1_result,
            "parallel": eli_scraper.scrape_documents_parallel,
            "xml_run": main.xml_parser.run,
            "chunk_run": main.chunking.run,
        }

        config.DATA_PATH = self.root
        config.INPUTS_FOLDER = "input"
        config.ELI_AUTO_RETRY_MAX_ATTEMPTS = 3

        def ensure() -> None:
            self.input_root.mkdir(
                parents=True,
                exist_ok=True,
            )

        config.ensure_directories = ensure
        config.validate_config = lambda require_excel=False: []
        main._load_step1_result = synthetic_scope

        ensure()
        return self

    def __exit__(
        self,
        exc_type,
        exc,
        tb,
    ) -> None:
        config.DATA_PATH = self.originals["data_path"]
        config.INPUTS_FOLDER = self.originals["inputs_folder"]
        config.ensure_directories = self.originals["ensure_directories"]
        config.validate_config = self.originals["validate_config"]
        main._load_step1_result = self.originals["load_step1"]
        eli_scraper.scrape_documents_parallel = self.originals["parallel"]
        main.xml_parser.run = self.originals["xml_run"]
        main.chunking.run = self.originals["chunk_run"]


def seed_exhausted_state(
    env: PatchedEnvironment,
) -> dict[str, Any]:
    calls: list[list[tuple[str, int, int]]] = []
    responses = [
        [True, False, True],
        [False],
        [False],
    ]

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

        if not responses:
            raise AssertionError(
                f"unexpected extra seed acquisition call: {keys!r}"
            )

        result = responses.pop(0)

        if len(result) != len(keys):
            raise AssertionError(
                "seed fake result/worklist length mismatch: "
                f"{len(result)} != {len(keys)}"
            )

        return result

    eli_scraper.scrape_documents_parallel = fake_parallel

    final = eli_scraper.run(
        synthetic_scope(),
        proxies=None,
        limit=None,
    )

    files = state_files(
        env.input_root
    )

    state_payload = None

    if len(files) == 1:
        state_payload = json.loads(
            files[0].read_text(
                encoding="utf-8",
            )
        )

    expected_calls = [
        [A, B, C],
        [B],
        [B],
    ]
    expected_final = [
        True,
        False,
        True,
    ]

    passed = (
        calls == expected_calls
        and final == expected_final
        and len(files) == 1
        and state_payload is not None
        and [
            item.get("attempts")
            for item in state_payload.get(
                "documents",
                [],
            )
        ]
        == [1, 3, 1]
        and [
            item.get("status")
            for item in state_payload.get(
                "documents",
                [],
            )
        ]
        == [
            "SUCCESS",
            "FAILED",
            "SUCCESS",
        ]
    )

    return {
        "calls": calls,
        "expected_calls": expected_calls,
        "final": final,
        "expected_final": expected_final,
        "state_files": [
            str(path)
            for path in files
        ],
        "attempts": (
            [
                item.get("attempts")
                for item in state_payload.get(
                    "documents",
                    [],
                )
            ]
            if state_payload
            else None
        ),
        "statuses": (
            [
                item.get("status")
                for item in state_payload.get(
                    "documents",
                    [],
                )
            ]
            if state_payload
            else None
        ),
        "passed": passed,
    }


def scenario_success_finalizes(
    base: Path,
) -> dict[str, Any]:
    root = base / "success_finalizes"

    with PatchedEnvironment(
        root=root,
    ) as env:
        seed = seed_exhausted_state(
            env
        )

        pipeline_acquisition_calls: list[
            list[tuple[str, int, int]]
        ] = []

        def should_not_acquire(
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
            pipeline_acquisition_calls.append(
                keys
            )
            return [True] * len(keys)

        eli_scraper.scrape_documents_parallel = (
            should_not_acquire
        )

        downstream_calls: list[str] = []

        def fake_xml():
            downstream_calls.append(
                "xml"
            )

        def fake_chunk():
            downstream_calls.append(
                "chunk"
            )

        main.xml_parser.run = fake_xml
        main.chunking.run = fake_chunk

        pipeline_result = main.run_pipeline(
            from_step=2,
            max_documents=None,
            with_confluence=False,
        )

        files_after_pipeline = state_files(
            env.input_root
        )

        # A later normal Stage-2 launch is a genuinely NEW campaign.
        future_calls: list[
            list[tuple[str, int, int]]
        ] = []

        def future_parallel(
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
            future_calls.append(
                keys
            )
            return [True] * len(keys)

        eli_scraper.scrape_documents_parallel = (
            future_parallel
        )

        future_result = eli_scraper.run(
            synthetic_scope(),
            proxies=None,
            limit=None,
        )

        expected_future_calls = [
            [A, B, C],
        ]
        expected_future_result = [
            True,
            True,
            True,
        ]

        passed = (
            seed["passed"]
            and pipeline_result is True
            and pipeline_acquisition_calls == []
            and downstream_calls
            == ["xml", "chunk"]
            and files_after_pipeline == []
            and future_calls
            == expected_future_calls
            and future_result
            == expected_future_result
        )

        return {
            "name":
                "A — successful pipeline finalizes exhausted campaign",
            "seed":
                seed,
            "pipeline_result":
                pipeline_result,
            "pipeline_acquisition_calls":
                pipeline_acquisition_calls,
            "downstream_calls":
                downstream_calls,
            "state_files_after_pipeline":
                [
                    str(path)
                    for path in files_after_pipeline
                ],
            "expected_state_files_after_pipeline":
                [],
            "future_calls":
                future_calls,
            "expected_future_calls":
                expected_future_calls,
            "future_result":
                future_result,
            "expected_future_result":
                expected_future_result,
            "passed":
                passed,
        }


def scenario_failure_preserves(
    base: Path,
) -> dict[str, Any]:
    root = base / "failure_preserves"

    with PatchedEnvironment(
        root=root,
    ) as env:
        seed = seed_exhausted_state(
            env
        )

        pipeline_acquisition_calls: list[
            list[tuple[str, int, int]]
        ] = []

        def should_not_acquire(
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
            pipeline_acquisition_calls.append(
                keys
            )
            return [True] * len(keys)

        eli_scraper.scrape_documents_parallel = (
            should_not_acquire
        )

        downstream_calls: list[str] = []

        def failing_xml():
            downstream_calls.append(
                "xml"
            )
            raise RuntimeError(
                "SYNTHETIC_STAGE3_FAILURE_X13C"
            )

        def fake_chunk():
            downstream_calls.append(
                "chunk"
            )

        main.xml_parser.run = failing_xml
        main.chunking.run = fake_chunk

        pipeline_result = main.run_pipeline(
            from_step=2,
            max_documents=None,
            with_confluence=False,
        )

        files_after_failure = state_files(
            env.input_root
        )

        restart_calls: list[
            list[tuple[str, int, int]]
        ] = []

        def restart_parallel(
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
            restart_calls.append(
                keys
            )
            return [True] * len(keys)

        eli_scraper.scrape_documents_parallel = (
            restart_parallel
        )

        restart_result = eli_scraper.run(
            synthetic_scope(),
            proxies=None,
            limit=None,
        )

        expected_restart_calls: list[Any] = []
        expected_restart_result = [
            True,
            False,
            True,
        ]

        passed = (
            seed["passed"]
            and pipeline_result is False
            and pipeline_acquisition_calls == []
            and downstream_calls == ["xml"]
            and len(files_after_failure) == 1
            and restart_calls
            == expected_restart_calls
            and restart_result
            == expected_restart_result
        )

        return {
            "name":
                "B — downstream failure preserves exhausted campaign",
            "seed":
                seed,
            "pipeline_result":
                pipeline_result,
            "pipeline_acquisition_calls":
                pipeline_acquisition_calls,
            "downstream_calls":
                downstream_calls,
            "state_files_after_failure":
                [
                    str(path)
                    for path in files_after_failure
                ],
            "expected_state_file_count_after_failure":
                1,
            "restart_calls":
                restart_calls,
            "expected_restart_calls":
                expected_restart_calls,
            "restart_result":
                restart_result,
            "expected_restart_result":
                expected_restart_result,
            "passed":
                passed,
        }


def print_result(
    result: dict[str, Any],
) -> None:
    print("-" * 120)
    print(
        result["name"]
    )
    print("-" * 120)

    for key, value in result.items():
        if key in {
            "name",
            "passed",
        }:
            continue

        if key == "seed":
            print(
                "seed_passed:",
                value["passed"],
            )
            print(
                "seed_calls:",
                value["calls"],
            )
            print(
                "seed_final:",
                value["final"],
            )
            print(
                "seed_attempts:",
                value["attempts"],
            )
            print(
                "seed_statuses:",
                value["statuses"],
            )
            continue

        print(
            f"{key}: {value}"
        )

    print(
        "RESULT:",
        (
            "PASS"
            if result["passed"]
            else "RED"
        ),
    )
    print()


def main_test() -> int:
    print("=" * 120)
    print(
        "P1-06X13C — CLEAN RED — CAMPAIGN FINALIZATION / FUTURE RETRY RESET"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print(
        "1. FROZEN X13B-GREEN HASH GATES"
    )
    print("=" * 120)

    hashes_ok = True

    for relative, expected in EXPECTED_HASHES.items():
        actual = digest(
            ROOT / relative
        )
        passed = actual == expected
        hashes_ok = (
            hashes_ok
            and passed
        )

        print(
            f"{relative} => "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  expected:",
            expected,
        )
        print(
            "  actual:  ",
            actual,
        )

    if not hashes_ok:
        print()
        print(
            "ABORT: production baseline differs from "
            "the frozen X13B-GREEN state."
        )
        return 2

    print()
    print("=" * 120)
    print(
        "2. CAMPAIGN FINALIZATION SCENARIOS"
    )
    print("=" * 120)

    with tempfile.TemporaryDirectory(
        prefix="p1_06x13c_",
    ) as tmp:
        base = Path(
            tmp
        )

        results = [
            scenario_success_finalizes(
                base
            ),
            scenario_failure_preserves(
                base
            ),
        ]

        for result in results:
            print_result(
                result
            )

    success_contract = (
        results[0]["passed"]
    )
    failure_safety = (
        results[1]["passed"]
    )

    print("=" * 120)
    print(
        "3. RESULT"
    )
    print("=" * 120)
    print(
        "Frozen X13B production baseline:",
        hashes_ok,
    )
    print(
        "Successful pipeline finalizes campaign:",
        success_contract,
    )
    print(
        "Failed pipeline preserves resume state:",
        failure_safety,
    )
    print(
        "Future genuine campaign gets fresh budget:",
        success_contract,
    )
    print(
        "Crash/failure can reset retry budget:",
        "NO"
        if failure_safety
        else "UNPROVEN",
    )
    print(
        "Infinite retry/restart loop allowed:",
        "NO",
    )

    if (
        success_contract
        and failure_safety
    ):
        print(
            "P1-06X13C: GREEN"
        )
        return 0

    if (
        not success_contract
        and failure_safety
    ):
        print(
            "P1-06X13C: EXPECTED CLEAN RED — "
            "successful pipeline completion does not yet finalize "
            "the persistent Stage-2 campaign state."
        )
        return 1

    print(
        "P1-06X13C: RED WITH SAFETY REGRESSION — "
        "diagnose before any production patch."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main_test()
    )
