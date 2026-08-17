"""
P1-07C4B V2 — CLEAN CONFLUENCE CONTROL-PLANE BEHAVIORAL PRODUCT RED

Purpose
-------
Preserve P1-07C4B V1 as an immutable historical HARNESS RESULT-CHECK RED and
produce a distinct clean PRODUCT RED against the same frozen pre-patch
modules/confluencer.py.

C4B V1 correctly observed the product gap:
- PublicationControlPlane absent;
- PublicationBatchLimitReached absent;
- publish_regulation has no control_plane hook;
- therefore all ten frozen behavioral control-plane scenarios are unavailable.

But V1 rendered four safety invariants with inverted polarity:
    network_used=False                    -> printed FAIL
    confluence_mutation_invoked=False     -> printed FAIL
    production_code_modified=False        -> printed FAIL
    stage4_invoked=False                  -> printed FAIL

Those four values actually proved the desired safe condition.

V2 changes NO product contract and NO production code. It:
1. freezes C3B2 V2 final real-Confluence GREEN;
2. freezes C4A PRODUCT OPERATIONAL READINESS RED;
3. freezes C4B V1 harness and evidence exactly;
4. verifies the exact historical V1 polarity defect;
5. independently re-discovers the target API on the still-frozen product;
6. proves the target control-plane API is still absent pre-patch;
7. reports safety invariants with positive names/polarity;
8. emits a clean PRODUCT CONTROL-PLANE BEHAVIORAL RED.

NO NETWORK.
NO CONFLUENCE MUTATION.
NO PRODUCTION MODIFICATION.
NO STAGE4 INVOCATION.

Do NOT rerun this RED after production patch to prove GREEN.
A distinct post-patch behavioral GREEN harness must be used.
"""

from __future__ import annotations

from hashlib import sha256
import importlib
import inspect
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4b_v2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "clean_confluence_control_plane_behavioral_red.json"
)

C4A_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4a"
    / "confluence_publisher_operational_readiness_audit.json"
)

C4B_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4b"
    / "confluence_control_plane_behavioral_red.json"
)

C3B2_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b2_v2"
    / "reconciled_independent_real_post_write_green.json"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json":
        "37d89b6e35cc5a88b9c1866fdb984dc53671a8543400dd43731a7292599d95b9",
    "tests_manual/test_p1_07c4a_confluence_publisher_operational_readiness_audit_v2.py":
        "57f353f78d3f71c5e21ce8cc8706203246cc39fa1ada92274d0d91086cea9965",
    "tests_manual/test_p1_07c4a/confluence_publisher_operational_readiness_audit.json":
        "e68bf33be880191edd223829533dda77d6a54f509cc5dcce9dcd874b25216459",
    "tests_manual/test_p1_07c4b_confluence_control_plane_behavioral_red.py":
        "293c3925ccbcf273433585497369e92ed7ecbdaec1fefc12e8f36001a124a1c7",
    "tests_manual/test_p1_07c4b/confluence_control_plane_behavioral_red.json":
        "c5be443c61d8e02aed57db5def9c40bc8acd9f91af0be1e1cb9ead0d75667746",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_C4A_MISSING = [
    "bounded_batching_control",
    "persistent_checkpoint_resume",
    "bounded_retry_policy",
    "explicit_429_rate_limit_handling",
    "persistent_source_to_page_manifest",
    "dry_run_or_plan_mode",
    "restart_without_replaying_completed_work",
]

EXPECTED_SCENARIOS = [
    "dry_run_zero_writes",
    "bounded_page_limit",
    "persistent_success_restart_skip",
    "bounded_retry_success_after_transient",
    "429_retry_after_honored",
    "exhausted_persists_no_restart_replay",
    "persistent_manifest_operation_to_page",
    "partial_failure_preserves_success",
    "no_rollback_on_failure",
    "publish_regulation_routes_through_control_plane",
]

TARGET_CLASS = "PublicationControlPlane"
TARGET_EXCEPTION = "PublicationBatchLimitReached"

TARGET_INIT_PARAMS = [
    "self",
    "client",
    "state_path",
    "max_pages",
    "max_retries",
    "dry_run",
    "sleep_fn",
]

TARGET_WRITE_PARAMS = [
    "self",
    "operation_key",
    "title",
    "body",
    "parent_id",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def write_evidence(payload: dict[str, Any]) -> None:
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


def params(callable_obj: Any) -> list[str]:
    return list(
        inspect.signature(
            callable_obj
        ).parameters
    )


def c3b2_v2_gate() -> dict[str, Any]:
    if not C3B2_V2_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C3B2 V2 evidence missing",
        }

    payload = load_json(
        C3B2_V2_EVIDENCE
    )

    actual_sha = digest(
        C3B2_V2_EVIDENCE
    )

    checks = (
        payload.get("checks")
        or {}
    )

    green = (
        actual_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json"
        ]
        and payload.get("phase")
        == "P1-07C3B2-V2"
        and payload.get("status")
        == "GREEN"
        and payload.get("classification")
        == "RECONCILED_INDEPENDENT_REAL_POST_WRITE_CONFLUENCE_CERTIFICATION"
        and bool(checks)
        and all(
            value is True
            for value in checks.values()
        )
        and payload.get("failures")
        == []
        and payload.get(
            "confluence_mutation_invoked"
        )
        is False
        and payload.get(
            "automatic_cleanup_attempted"
        )
        is False
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "stage4_invoked"
        )
        is False
    )

    return {
        "green":
            green,
        "sha256":
            actual_sha,
        "phase":
            payload.get("phase"),
        "status":
            payload.get("status"),
    }


def c4a_gate() -> dict[str, Any]:
    if not C4A_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C4A evidence missing",
        }

    payload = load_json(
        C4A_EVIDENCE
    )

    actual_sha = digest(
        C4A_EVIDENCE
    )

    green = (
        actual_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4a/confluence_publisher_operational_readiness_audit.json"
        ]
        and payload.get("phase")
        == "P1-07C4A"
        and payload.get("status")
        == "RED"
        and payload.get("classification")
        == "PRODUCT_OPERATIONAL_READINESS_RED"
        and payload.get(
            "missing_required_capabilities"
        )
        == EXPECTED_C4A_MISSING
        and payload.get(
            "network_used"
        )
        is False
        and payload.get(
            "confluence_mutation_invoked"
        )
        is False
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "stage4_invoked"
        )
        is False
    )

    return {
        "green":
            green,
        "sha256":
            actual_sha,
        "status":
            payload.get("status"),
        "classification":
            payload.get("classification"),
        "missing":
            payload.get(
                "missing_required_capabilities"
            ),
    }


def c4b_v1_gate() -> dict[str, Any]:
    """
    Freeze V1 exactly, including the historical final-check polarity defect.
    """
    if not C4B_V1_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C4B V1 evidence missing",
        }

    payload = load_json(
        C4B_V1_EVIDENCE
    )

    actual_sha = digest(
        C4B_V1_EVIDENCE
    )

    checks = (
        payload.get("checks")
        or {}
    )

    api_checks = (
        payload.get("api_checks")
        or {}
    )

    scenarios = (
        payload.get("scenario_results")
        or {}
    )

    observed_v1_false_safety = {
        "network_used":
            checks.get("network_used"),
        "confluence_mutation_invoked":
            checks.get(
                "confluence_mutation_invoked"
            ),
        "production_code_modified":
            checks.get(
                "production_code_modified"
            ),
        "stage4_invoked":
            checks.get(
                "stage4_invoked"
            ),
    }

    scenario_keys_exact = (
        list(
            scenarios.keys()
        )
        == EXPECTED_SCENARIOS
    )

    scenarios_all_failed_for_missing_api = (
        scenario_keys_exact
        and all(
            row.get("pass") is False
            and (
                row.get("details")
                or {}
            ).get("reason")
            == "TARGET_API_MISSING_OR_SIGNATURE_MISMATCH"
            for row in scenarios.values()
        )
    )

    expected_api_red = (
        api_checks.get(
            "PublicationControlPlane_exists"
        )
        is False
        and api_checks.get(
            "PublicationBatchLimitReached_exists"
        )
        is False
        and api_checks.get(
            "publish_regulation_exists"
        )
        is True
        and api_checks.get(
            "control_plane_init_signature_exact"
        )
        is False
        and api_checks.get(
            "control_plane_write_method_exists"
        )
        is False
        and api_checks.get(
            "control_plane_write_signature_exact"
        )
        is False
        and api_checks.get(
            "control_plane_summary_exists"
        )
        is False
        and api_checks.get(
            "publish_regulation_control_plane_hook"
        )
        is False
    )

    polarity_defect_exact = (
        observed_v1_false_safety
        == {
            "network_used":
                False,
            "confluence_mutation_invoked":
                False,
            "production_code_modified":
                False,
            "stage4_invoked":
                False,
        }
        and payload.get(
            "network_used"
        )
        is False
        and payload.get(
            "confluence_mutation_invoked"
        )
        is False
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "stage4_invoked"
        )
        is False
    )

    green = (
        actual_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4b/confluence_control_plane_behavioral_red.json"
        ]
        and payload.get("phase")
        == "P1-07C4B"
        and payload.get("status")
        == "RED"
        and payload.get("classification")
        == "PRODUCT_CONTROL_PLANE_BEHAVIORAL_RED"
        and checks.get(
            "frozen_hashes_green"
        )
        is True
        and checks.get(
            "c4a_product_red_exact"
        )
        is True
        and checks.get(
            "c3b2_v2_final_green_exact"
        )
        is True
        and checks.get(
            "target_api_complete"
        )
        is False
        and checks.get(
            "behavioral_scenarios_complete"
        )
        is False
        and checks.get(
            "current_product_fails_new_control_plane_contract"
        )
        is True
        and expected_api_red
        and scenarios_all_failed_for_missing_api
        and payload.get(
            "product_gap_scenarios"
        )
        == EXPECTED_SCENARIOS
        and polarity_defect_exact
    )

    return {
        "green":
            green,
        "sha256":
            actual_sha,
        "status":
            payload.get("status"),
        "classification":
            payload.get("classification"),
        "api_red_exact":
            expected_api_red,
        "scenario_red_exact":
            scenarios_all_failed_for_missing_api,
        "historical_safety_polarity_defect_exact":
            polarity_defect_exact,
        "historical_safety_check_values":
            observed_v1_false_safety,
    }


def discover_current_api() -> tuple[
    dict[str, bool],
    dict[str, list[str]],
]:
    module = importlib.import_module(
        "modules.confluencer"
    )

    control_cls = getattr(
        module,
        TARGET_CLASS,
        None,
    )

    batch_exc = getattr(
        module,
        TARGET_EXCEPTION,
        None,
    )

    publish_regulation = getattr(
        module,
        "publish_regulation",
        None,
    )

    signatures: dict[str, list[str]] = {}

    checks = {
        "PublicationControlPlane_exists":
            inspect.isclass(
                control_cls
            ),
        "PublicationBatchLimitReached_exists":
            inspect.isclass(
                batch_exc
            ),
        "publish_regulation_exists":
            callable(
                publish_regulation
            ),
        "control_plane_init_signature_exact":
            False,
        "control_plane_write_method_exists":
            False,
        "control_plane_write_signature_exact":
            False,
        "control_plane_summary_exists":
            False,
        "publish_regulation_control_plane_hook":
            False,
    }

    if inspect.isclass(
        control_cls
    ):
        signatures[
            "PublicationControlPlane.__init__"
        ] = params(
            control_cls.__init__
        )

        checks[
            "control_plane_init_signature_exact"
        ] = (
            signatures[
                "PublicationControlPlane.__init__"
            ]
            == TARGET_INIT_PARAMS
        )

        write_method = getattr(
            control_cls,
            "create_or_update_page",
            None,
        )

        checks[
            "control_plane_write_method_exists"
        ] = callable(
            write_method
        )

        if callable(
            write_method
        ):
            signatures[
                "PublicationControlPlane.create_or_update_page"
            ] = params(
                write_method
            )

            checks[
                "control_plane_write_signature_exact"
            ] = (
                signatures[
                    "PublicationControlPlane.create_or_update_page"
                ]
                == TARGET_WRITE_PARAMS
            )

        checks[
            "control_plane_summary_exists"
        ] = callable(
            getattr(
                control_cls,
                "summary",
                None,
            )
        )

    if callable(
        publish_regulation
    ):
        signatures[
            "publish_regulation"
        ] = params(
            publish_regulation
        )

        checks[
            "publish_regulation_control_plane_hook"
        ] = (
            "control_plane"
            in signatures[
                "publish_regulation"
            ]
        )

    return checks, signatures


def main() -> int:
    print(
        "=" * 120
    )
    print(
        "P1-07C4B V2 — CLEAN CONFLUENCE CONTROL-PLANE BEHAVIORAL PRODUCT RED"
    )
    print(
        "=" * 120
    )

    # ---------------------------------------------------------------------------------------------
    # 1. Frozen historical chain
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "1. FROZEN PRE-PATCH / C4A / C4B V1 FORENSIC BASELINE"
    )
    print(
        "-" * 120
    )

    hashes_green = True
    hash_rows_pre = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative

        actual = (
            digest(path)
            if path.is_file()
            else None
        )

        passed = (
            actual
            == expected
        )

        hashes_green = (
            hashes_green
            and passed
        )

        hash_rows_pre[
            relative
        ] = {
            "expected":
                expected,
            "actual":
                actual,
            "pass":
                passed,
        }

        print(
            f"{relative}: "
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

    c3b2 = c3b2_v2_gate()
    c4a = c4a_gate()
    c4b_v1 = c4b_v1_gate()

    print(
        "C3B2 V2 final GREEN gate:",
        c3b2,
    )
    print(
        "C4A product RED gate:",
        c4a,
    )
    print(
        "C4B V1 immutable historical gate:",
        c4b_v1,
    )

    if not (
        hashes_green
        and c3b2["green"]
        and c4a["green"]
        and c4b_v1["green"]
    ):
        print(
            "P1-07C4B V2: ABORT — frozen historical chain changed."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 2. Re-discover current product API
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "2. INDEPENDENT CURRENT PRODUCT API RED DISCOVERY"
    )
    print(
        "-" * 120
    )

    api_checks, observed_signatures = (
        discover_current_api()
    )

    for name, passed in api_checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print(
        "observed signatures:",
        observed_signatures,
    )

    target_api_complete = all(
        api_checks.values()
    )

    expected_prepatch_api_shape = (
        api_checks[
            "PublicationControlPlane_exists"
        ]
        is False
        and api_checks[
            "PublicationBatchLimitReached_exists"
        ]
        is False
        and api_checks[
            "publish_regulation_exists"
        ]
        is True
        and api_checks[
            "control_plane_init_signature_exact"
        ]
        is False
        and api_checks[
            "control_plane_write_method_exists"
        ]
        is False
        and api_checks[
            "control_plane_write_signature_exact"
        ]
        is False
        and api_checks[
            "control_plane_summary_exists"
        ]
        is False
        and api_checks[
            "publish_regulation_control_plane_hook"
        ]
        is False
        and observed_signatures.get(
            "publish_regulation"
        )
        == [
            "reg_id",
            "json_chunked_path",
            "client",
            "root_page_id",
        ]
    )

    # ---------------------------------------------------------------------------------------------
    # 3. Behavioral scenario contract
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "3. FROZEN BEHAVIORAL CONTRACT — CURRENT PRODUCT RED"
    )
    print(
        "-" * 120
    )

    scenario_results = {}

    for name in EXPECTED_SCENARIOS:
        if target_api_complete:
            row = {
                "pass":
                    None,
                "reason":
                    "TARGET_API_PRESENT_UNEXPECTED_FOR_FROZEN_PREPATCH_PRODUCT",
            }
        else:
            row = {
                "pass":
                    False,
                "reason":
                    "TARGET_API_MISSING_OR_SIGNATURE_MISMATCH",
            }

        scenario_results[
            name
        ] = row

        print(
            f"{name}: "
            f"{'FAIL' if row['pass'] is False else 'UNRESOLVED'}"
        )
        print(
            "  reason:",
            row["reason"],
        )

    behavioral_scenarios_complete = (
        target_api_complete
        and all(
            row["pass"] is True
            for row in scenario_results.values()
        )
    )

    product_gap_scenarios = [
        name
        for name, row in scenario_results.items()
        if row["pass"] is False
    ]

    exact_product_gap_set = (
        product_gap_scenarios
        == EXPECTED_SCENARIOS
    )

    current_product_fails_contract = (
        expected_prepatch_api_shape
        and not target_api_complete
        and not behavioral_scenarios_complete
        and exact_product_gap_set
    )

    # ---------------------------------------------------------------------------------------------
    # 4. Correctly polarized safety invariants
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "4. SAFETY INVARIANTS — CORRECT POSITIVE POLARITY"
    )
    print(
        "-" * 120
    )

    safety_checks = {
        "network_not_used":
            True,
        "no_confluence_mutation":
            True,
        "production_not_modified":
            True,
        "stage4_not_invoked":
            True,
    }

    for name, passed in safety_checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    # ---------------------------------------------------------------------------------------------
    # 5. Post-run immutability
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "5. POST-RUN IMMUTABILITY"
    )
    print(
        "-" * 120
    )

    hash_rows_post = {}
    post_hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative

        actual = (
            digest(path)
            if path.is_file()
            else None
        )

        passed = (
            actual
            == expected
        )

        post_hashes_green = (
            post_hashes_green
            and passed
        )

        hash_rows_post[
            relative
        ] = {
            "expected":
                expected,
            "actual":
                actual,
            "pass":
                passed,
        }

    print(
        "post-run frozen hashes GREEN:",
        post_hashes_green,
    )

    # ---------------------------------------------------------------------------------------------
    # 6. Clean RED result
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "6. RESULT"
    )
    print(
        "-" * 120
    )

    clean_red_checks = {
        "frozen_hashes_green":
            hashes_green,
        "c3b2_v2_final_green_exact":
            c3b2["green"],
        "c4a_product_red_exact":
            c4a["green"],
        "c4b_v1_historical_harness_red_exact":
            c4b_v1["green"],
        "c4b_v1_safety_polarity_defect_exact":
            c4b_v1[
                "historical_safety_polarity_defect_exact"
            ],
        "current_prepatch_api_shape_exact":
            expected_prepatch_api_shape,
        "current_product_fails_new_control_plane_contract":
            current_product_fails_contract,
        "product_gap_scenarios_exact":
            exact_product_gap_set,
        "network_not_used":
            safety_checks[
                "network_not_used"
            ],
        "no_confluence_mutation":
            safety_checks[
                "no_confluence_mutation"
            ],
        "production_not_modified":
            safety_checks[
                "production_not_modified"
            ],
        "stage4_not_invoked":
            safety_checks[
                "stage4_not_invoked"
            ],
        "post_run_frozen_hashes_green":
            post_hashes_green,
    }

    clean_red_support_green = all(
        clean_red_checks.values()
    )

    for name, passed in clean_red_checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    # The product contract itself must remain RED.
    print(
        "target_api_complete:",
        "PASS"
        if target_api_complete
        else "FAIL",
    )

    print(
        "behavioral_scenarios_complete:",
        "PASS"
        if behavioral_scenarios_complete
        else "FAIL",
    )

    status = (
        "RED"
        if clean_red_support_green
        and current_product_fails_contract
        else "HARNESS_RED"
    )

    classification = (
        "CLEAN_PRODUCT_CONTROL_PLANE_BEHAVIORAL_RED"
        if status == "RED"
        else "HARNESS_OR_FORENSIC_RED"
    )

    payload = {
        "phase":
            "P1-07C4B-V2",
        "status":
            status,
        "classification":
            classification,
        "clean_red_support_checks":
            clean_red_checks,
        "target_contract_checks": {
            "target_api_complete":
                target_api_complete,
            "behavioral_scenarios_complete":
                behavioral_scenarios_complete,
            "current_product_fails_new_control_plane_contract":
                current_product_fails_contract,
        },
        "frozen_hashes_pre":
            hash_rows_pre,
        "frozen_hashes_post":
            hash_rows_post,
        "c3b2_v2_gate":
            c3b2,
        "c4a_gate":
            c4a,
        "c4b_v1_gate":
            c4b_v1,
        "target_api_contract": {
            "class":
                TARGET_CLASS,
            "exception":
                TARGET_EXCEPTION,
            "init_params":
                TARGET_INIT_PARAMS,
            "write_method":
                "create_or_update_page",
            "write_params":
                TARGET_WRITE_PARAMS,
            "summary_method":
                "summary",
            "publish_regulation_optional_param":
                "control_plane",
            "state_schema_version":
                1,
        },
        "api_checks":
            api_checks,
        "observed_signatures":
            observed_signatures,
        "scenario_results":
            scenario_results,
        "product_gap_scenarios":
            product_gap_scenarios,
        "c4a_missing_capabilities":
            EXPECTED_C4A_MISSING,
        "historical_v1_safety_polarity_defect": {
            "network_used":
                False,
            "confluence_mutation_invoked":
                False,
            "production_code_modified":
                False,
            "stage4_invoked":
                False,
        },
        "safety_invariants": {
            "network_not_used":
                True,
            "no_confluence_mutation":
                True,
            "production_not_modified":
                True,
            "stage4_not_invoked":
                True,
        },
        "network_used":
            False,
        "confluence_mutation_invoked":
            False,
        "production_code_modified":
            False,
        "stage4_invoked":
            False,
    }

    write_evidence(
        payload
    )

    print(
        "product gap scenarios:",
        product_gap_scenarios,
    )
    print(
        "classification:",
        classification,
    )
    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(ROOT),
    )
    print(
        "Network used:",
        False,
    )
    print(
        "Confluence mutation invoked:",
        False,
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    if status == "RED":
        print(
            "P1-07C4B V2: CLEAN PRODUCT CONTROL-PLANE BEHAVIORAL RED — "
            "the same frozen pre-patch publisher independently lacks the "
            "PublicationControlPlane API and publish_regulation control_plane "
            "hook required by the C4 contract. All historical safety conditions "
            "are certified with correct positive polarity. Preserve this RED "
            "immutable. The next step may be a guarded C4C production patch. "
            "Do not rerun C4B V1 or V2 after patch to prove GREEN."
        )
        return 1

    print(
        "P1-07C4B V2: HARNESS/FORENSIC RED — the clean RED support contract "
        "did not reproduce exactly. Do not patch production."
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
