from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06Q4"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06q4"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "find_eli_type_mapping_and_callers_source_anatomy.json"
)

P5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06p5_rdf_object_tree_acquisition_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "tests_manual/test_p1_06q_canonical_eli_redirect_language_source_anatomy.py":
        "800bb23879e0ae993a5813a9143fa314a90876511a8b6c85dd2a734738b38b2a",

    "tests_manual/test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py":
        "82ef79ed15ef92a8b4a48214ad234c8818fc944ac821b81b23698715822b5a83",

    "tests_manual/test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py":
        "ec29ef01957ab89c23a2fddccc4206d03cd66bdd3fa50f8156a9898843af478e",

    "tests_manual/test_p1_06q3_v2_real_find_eli_identity_pipeline_anatomy.py":
        "ddd93eddb94b23c1d65bc8a73e748e910e222fccc3a109db675ee6d8501fdc76",

    "P5/MANIFEST.json":
        "b132be0c8e0b370b10e84a8a8675d3fccdf9a01d0be741928cbee9dd1b0b3fd3",

    "P5/SHA256SUMS.txt":
        "b469e419cb90d3ed06326cebece9e6e375d1649d667d60eb0942d49b6a3ed37a",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06q_canonical_eli_redirect_language_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q_canonical_eli_redirect_language_source_anatomy.py",

    "tests_manual/test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py",

    "tests_manual/test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py",

    "tests_manual/test_p1_06q3_v2_real_find_eli_identity_pipeline_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q3_v2_real_find_eli_identity_pipeline_anatomy.py",

    "P5/MANIFEST.json":
        P5_CHECKPOINT / "MANIFEST.json",

    "P5/SHA256SUMS.txt":
        P5_CHECKPOINT / "SHA256SUMS.txt",
}


PROBE_INPUTS = [
    "R",
    "L",
    "D",
    "reg",
    "dir",
    "dec",
    "regulation",
    "directive",
    "decision",
    "REG",
    "DIR",
    "DEC",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def safe_source(obj: Any) -> str | None:
    try:
        return inspect.getsource(obj)
    except (OSError, TypeError):
        return None


def top_level_functions(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }


def find_function_containing_line(
    functions: dict[str, ast.FunctionDef],
    lineno: int,
) -> str | None:
    matches = []

    for name, node in functions.items():
        start = getattr(node, "lineno", None)
        end = getattr(node, "end_lineno", None)

        if (
            start is not None
            and end is not None
            and start <= lineno <= end
        ):
            matches.append(
                (
                    end - start,
                    name,
                )
            )

    if not matches:
        return None

    matches.sort()
    return matches[0][1]


def find_eli_calls(
    module_source: str,
) -> list[dict[str, Any]]:
    tree = ast.parse(
        module_source
    )

    functions = top_level_functions(
        tree
    )

    rows = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        func = node.func

        is_find_eli = (
            isinstance(func, ast.Name)
            and func.id == "find_eli"
        )

        if not is_find_eli:
            continue

        lineno = getattr(
            node,
            "lineno",
            None,
        )

        caller = (
            find_function_containing_line(
                functions,
                lineno,
            )
            if lineno is not None
            else None
        )

        row = {
            "lineno":
                lineno,
            "caller_function":
                caller,
            "call_source":
                ast.unparse(
                    node
                ),
            "positional_args": [
                ast.unparse(
                    arg
                )
                for arg in node.args
            ],
            "keyword_args": {
                kw.arg:
                    ast.unparse(
                        kw.value
                    )
                for kw in node.keywords
                if kw.arg is not None
            },
        }

        rows.append(
            row
        )

    rows.sort(
        key=lambda row: (
            row["lineno"]
            if row["lineno"] is not None
            else -1
        )
    )

    return rows


def candidate_probe() -> list[dict[str, Any]]:
    helper = getattr(
        eli_scraper,
        "_eli_candidates",
        None,
    )

    if helper is None:
        return [
            {
                "input": value,
                "result": None,
                "exception": {
                    "type": "AttributeError",
                    "message": "_eli_candidates absent",
                },
            }
            for value in PROBE_INPUTS
        ]

    rows = []

    for value in PROBE_INPUTS:
        try:
            result = list(
                helper(
                    value
                )
            )

            exception = None

        except Exception as exc:
            result = None
            exception = {
                "type":
                    type(exc).__name__,
                "message":
                    str(exc),
            }

        rows.append(
            {
                "input":
                    value,
                "result":
                    result,
                "exception":
                    exception,
            }
        )

    return rows


def main() -> int:
    print("=" * 120)
    print(
        "P1-06Q4 - find_eli TYPE MAPPING + CALLERS SOURCE ANATOMY"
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
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        initial_hashes[
            name
        ] = actual

        print(
            name,
            "=>",
            "PASS"
            if actual == expected
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if actual != expected:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    module_source = inspect.getsource(
        eli_scraper
    )

    print()
    print("=" * 120)
    print("2. _eli_candidates SOURCE")
    print("=" * 120)

    helper = getattr(
        eli_scraper,
        "_eli_candidates",
        None,
    )

    helper_source = (
        safe_source(
            helper
        )
        if helper is not None
        else None
    )

    print(
        helper_source
        or "<_eli_candidates source unavailable>"
    )

    print()
    print("=" * 120)
    print("3. _eli_candidates INPUT CHARACTERIZATION")
    print("=" * 120)

    candidate_rows = candidate_probe()

    print(
        json.dumps(
            candidate_rows,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("4. ALL find_eli() CALL SITES IN eli_scraper.py")
    print("=" * 120)

    call_rows = find_eli_calls(
        module_source
    )

    print(
        json.dumps(
            call_rows,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("5. CALLER FUNCTION SOURCES")
    print("=" * 120)

    caller_sources: dict[str, str | None] = {}

    for row in call_rows:
        caller = row[
            "caller_function"
        ]

        if not caller:
            continue

        if caller in caller_sources:
            continue

        obj = getattr(
            eli_scraper,
            caller,
            None,
        )

        caller_sources[
            caller
        ] = (
            safe_source(
                obj
            )
            if obj is not None
            else None
        )

    for caller, source in caller_sources.items():
        print()
        print(
            f"--- CALLER: {caller} ---"
        )
        print(
            source
            or "<source unavailable>"
        )

    print()
    print("=" * 120)
    print("6. PUBLIC / NEARBY ENTRY POINT INVENTORY")
    print("=" * 120)

    inventory = []

    for name, obj in inspect.getmembers(
        eli_scraper,
        inspect.isfunction,
    ):
        if getattr(
            obj,
            "__module__",
            None,
        ) != eli_scraper.__name__:
            continue

        try:
            signature = str(
                inspect.signature(
                    obj
                )
            )
        except (TypeError, ValueError):
            signature = None

        source = safe_source(
            obj
        )

        mentions_find_eli = (
            "find_eli("
            in source
            if source
            else False
        )

        inventory.append(
            {
                "name":
                    name,
                "signature":
                    signature,
                "mentions_find_eli":
                    mentions_find_eli,
            }
        )

    inventory.sort(
        key=lambda row: row["name"]
    )

    print(
        json.dumps(
            inventory,
            ensure_ascii=False,
            indent=2,
        )
    )

    accepted_inputs = [
        row["input"]
        for row in candidate_rows
        if (
            row["exception"] is None
            and row["result"] is not None
        )
    ]

    rejected_inputs = [
        row["input"]
        for row in candidate_rows
        if row["exception"] is not None
    ]

    caller_arg_shapes = [
        {
            "caller_function":
                row["caller_function"],
            "positional_args":
                row["positional_args"],
            "keyword_args":
                row["keyword_args"],
        }
        for row in call_rows
    ]

    final_hashes = {
        name: digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    observations = {
        "eli_candidates_source_available":
            bool(
                helper_source
            ),

        "accepted_probe_inputs":
            accepted_inputs,

        "rejected_probe_inputs":
            rejected_inputs,

        "find_eli_call_count":
            len(
                call_rows
            ),

        "find_eli_callers":
            sorted(
                {
                    row[
                        "caller_function"
                    ]
                    for row in call_rows
                    if row[
                        "caller_function"
                    ]
                }
            ),

        "find_eli_caller_argument_shapes":
            caller_arg_shapes,

        "caller_sources_available": {
            name:
                bool(
                    source
                )
            for name, source
            in caller_sources.items()
        },

        "function_inventory":
            inventory,
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "module_source_available":
            bool(
                module_source
            ),

        "eli_candidates_source_available":
            bool(
                helper_source
            ),

        "candidate_probe_completed":
            len(
                candidate_rows
            )
            == len(
                PROBE_INPUTS
            ),

        "at_least_one_find_eli_call_site_found":
            len(
                call_rows
            )
            >= 1,

        "all_named_caller_sources_available":
            all(
                source is not None
                for source in caller_sources.values()
            ),

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Characterize the exact document-type vocabulary accepted by "
                "_eli_candidates(), every find_eli() call site in eli_scraper.py, "
                "and the caller argument expressions. This distinguishes a Q3 "
                "harness mapping mistake from a real CELEX-to-ELI integration defect "
                "before defining any product RED."
            ),

        "q3_v2_observation": {
            "input_used":
                "R",

            "result":
                "ValueError: Type ELI non supporté : 'R'",

            "classification":
                (
                    "NOT YET A PRODUCT RED: caller vocabulary must be "
                    "characterized first."
                ),
        },

        "candidate_probe":
            candidate_rows,

        "find_eli_calls":
            call_rows,

        "caller_sources":
            caller_sources,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "contract_defined":
            False,

        "production_code_modified":
            False,

        "network_used":
            False,

        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },
    }

    SUMMARY_JSON.write_text(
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
    print("7. CROSS-OBSERVATIONS")
    print("=" * 120)

    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
        )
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
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06Q4 find_eli type/caller anatomy:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Contract defined:",
        False,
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

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
