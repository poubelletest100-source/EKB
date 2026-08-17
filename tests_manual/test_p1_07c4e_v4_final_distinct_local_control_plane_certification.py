"""
P1-07C4E V4 — FINAL DISTINCT LOCAL CONFLUENCE CONTROL-PLANE CERTIFICATION

P1-07C4E V4 evidence-history note
---------------------------------
C4E V1 was originally sealed at SHA256
c441e3b3010c39e2b5b8d365791007ac9c7aa2019b039e4d4cc56dd8cb1a0036.

C4E V2 achieved behavioral GREEN but wrote its evidence to the V1 directory
because of a harness destination bug. The original V1 evidence bytes were
therefore overwritten. The V2 GREEN payload was then preserved byte-for-byte
under test_p1_07c4e_v2 at SHA256
6a53dfbc288328fdf1729e1cdc9e8b0a90be803fc5228285ea264a723f29aeb4.

C4E V3 attempted to protect against another overwrite, but its generated
OUTPUT_DIR still pointed to test_p1_07c4e while its guard required
test_p1_07c4e_v3. The guard aborted immediately, before behavioral execution
or evidence writing. V4 freezes that V3 harness and verifies the contradiction
statically.

V4 defines OUTPUT_DIR directly as tests_manual/test_p1_07c4e_v4, checks that
exact destination before execution, independently reruns the complete local
control-plane certification, and writes only to the V4 directory.

Goal
----
Provide a distinct final local behavioral certification after:
- C4B V2 clean product RED;
- C4C V3 guarded control-plane patch;
- C4D V1 post-patch integration RED;
- C4D1 return-contract product RED confirmation;
- C4D2 V3 guarded return-contract preservation patch.

Frozen production SHA256
------------------------
b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7

This harness certifies, without any network or real Confluence mutation:
1. dry_run_zero_writes
2. bounded_page_limit
3. persistent_success_restart_skip
4. bounded_retry_success_after_transient
5. 429_retry_after_honored
6. exhausted_persists_no_restart_replay
7. persistent_manifest_operation_to_page
8. partial_failure_preserves_success
9. no_rollback_on_failure
10. publish_regulation_routes_through_control_plane

Additional final certification:
11. failed_checkpoint_restart_uses_remaining_attempts_only
12. bare_page_id_direct_and_restart_preserved
13. historical_tuple_contract_still_two_values
14. tuple_page_id_action_direct_and_restart_preserved
15. legacy_vs_control_plane_publish_surface_exact
16. aifmd_069a_two_distinct_source_operation_keys
17. publish_regulation_restart_replays_zero_delegate_calls
18. publish_regulation_restart_result_exact
19. operation_state_manifest_exact_for_aifmd_subset

Network safety
--------------
requests.Session.request is replaced with a guard that raises immediately.
Any accidental real HTTP attempt therefore makes the harness RED.

Source data
-----------
The only real corpus input used is the already-sealed five-chunk AIFMD 069A
subset selected from:
tests_manual/test_p1_07c1c/stage4_worktree/
02011L0061-20260416/json/02011L0061-20260416_chunked.json

The Stage4 file is read-only and must remain at its frozen SHA256.

A GREEN result closes the LOCAL control-plane behavioral contract. It does not
by itself authorize an unbounded real-Confluence publication; the next
operational step should be a separately bounded real batch with read-back.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import importlib
import inspect
import json
from pathlib import Path
import sys
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"

C4D2_V3_BACKUP = (
    ROOT
    / "modules"
    / "confluencer.py.p1_07c4d2_v3_pre_patch.bak"
)

C4D2_V3_APPLICATOR = (
    ROOT
    / "tests_manual"
    / "apply_p1_07c4d2_v3_guarded_return_contract_preservation_patch.py"
)

C4D2_V3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4d2_v3"
    / "guarded_return_contract_patch_evidence.json"
)

C4E_V1_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4e_final_distinct_local_control_plane_certification.py"
)

C4E_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4e"
    / "final_distinct_local_control_plane_certification.json"
)

C4E_V2_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4e_v2_final_distinct_local_control_plane_certification.py"
)

C4E_V2_RECOVERED_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4e_v2"
    / "final_distinct_local_control_plane_certification.json"
)

C4E_V3_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4e_v3_final_distinct_local_control_plane_certification.py"
)

C4D1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4d1"
    / "create_update_return_contract_integration_anatomy.json"
)

C4D_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4d"
    / "post_patch_control_plane_behavioral_green.json"
)

C4C_V3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4c_v3"
    / "guarded_control_plane_patch_evidence.json"
)

C4B_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4b_v2"
    / "clean_confluence_control_plane_behavioral_red.json"
)

C3B2_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b2_v2"
    / "reconciled_independent_real_post_write_green.json"
)

STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

AIFMD_STAGE4 = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "stage4_worktree"
    / "02011L0061-20260416"
    / "json"
    / "02011L0061-20260416_chunked.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4e_v4"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "final_distinct_local_control_plane_certification.json"
)

EXPECTED_PRODUCTION_SHA256 = (
    "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7"
)

EXPECTED_C4D2_PRE_PATCH_SHA256 = (
    "7e44593f65a0cc9d09ded3a4df8e20be68f0023bb12a42a2c141fa886970ae68"
)

EXPECTED_AIFMD_SHA256 = (
    "18df87e35a88df1f1554f3df2e91084845cb77da9ea581f2ccc84f08831b5490"
)

HISTORICAL_C4E_V1_EVIDENCE_SHA256 = (
    "c441e3b3010c39e2b5b8d365791007ac9c7aa2019b039e4d4cc56dd8cb1a0036"
)

RECOVERED_C4E_V2_EVIDENCE_SHA256 = (
    "6a53dfbc288328fdf1729e1cdc9e8b0a90be803fc5228285ea264a723f29aeb4"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        EXPECTED_PRODUCTION_SHA256,
    "modules/confluencer.py.p1_07c4d2_v3_pre_patch.bak":
        EXPECTED_C4D2_PRE_PATCH_SHA256,
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/apply_p1_07c4d2_v3_guarded_return_contract_preservation_patch.py":
        "233230c97cd582362c61a4dc12eed3a552d21973b7faedf18bb4e52c9cfc7bd7",
    "tests_manual/test_p1_07c4d2_v3/guarded_return_contract_patch_evidence.json":
        "2addfc56f209af7611ae16f183d973fc531aabac6cee64de94f27a762ee9fbd7",
    "tests_manual/test_p1_07c4e_final_distinct_local_control_plane_certification.py":
        "a01c04cc0814519996f07bfd7166ef52374fd5c17281aab0bf5a072f9dffae97",
    "tests_manual/test_p1_07c4e_v2_final_distinct_local_control_plane_certification.py":
        "117f2abc36b549cb4fc770fa32bb03791674fe73b89b8012739c3af9836d56e6",
    "tests_manual/test_p1_07c4e/final_distinct_local_control_plane_certification.json":
        "6a53dfbc288328fdf1729e1cdc9e8b0a90be803fc5228285ea264a723f29aeb4",
    "tests_manual/test_p1_07c4e_v2/final_distinct_local_control_plane_certification.json":
        "6a53dfbc288328fdf1729e1cdc9e8b0a90be803fc5228285ea264a723f29aeb4",
    "tests_manual/test_p1_07c4e_v3_final_distinct_local_control_plane_certification.py":
        "1f9113bf5ed796898de1fa88d5b32923a96a46b1516fe0283eb560dece2ff87a",
    "tests_manual/test_p1_07c4d1/create_update_return_contract_integration_anatomy.json":
        "0f88603842d182d1d5c16c3e3b985a21300073bd89e6e9edd6139e7bff0b4132",
    "tests_manual/test_p1_07c4d/post_patch_control_plane_behavioral_green.json":
        "7177bfcc32c984586c2091a41f8b4e573d7919fcc2625c81b3b6c950295fe3e5",
    "tests_manual/test_p1_07c4c_v3/guarded_control_plane_patch_evidence.json":
        "c58ace22c1ee0bff4b71acd29f86f57e22424a3b39f88b7b0345f89378cae226",
    "tests_manual/test_p1_07c4b_v2/clean_confluence_control_plane_behavioral_red.json":
        "52de8d7e2ae6ca5de096f3393a9af495b700df7fdf3916d99c5f6d82cc94c5d4",
    "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json":
        "37d89b6e35cc5a88b9c1866fdb984dc53671a8543400dd43731a7292599d95b9",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

FROZEN_C4_SCENARIOS = [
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

EXPECTED_ARTICLES = [
    {
        "title":
            "Article 69a : Assessment of the passport regime",
        "metadata_id":
            "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
            "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69a > 069A",
        "chunk_indexes":
            [0],
    },
    {
        "title":
            "Article 69-a : Other review",
        "metadata_id":
            "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
            "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69-a > 069A",
        "chunk_indexes":
            [0, 1, 2, 3],
    },
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_evidence(payload: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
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


def state_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def state_row(
    state: dict[str, Any],
    operation_key: str,
) -> dict[str, Any]:
    row = (
        state.get("operations", {})
        .get(operation_key)
    )
    if not isinstance(row, dict):
        raise AssertionError(
            f"Missing state row for {operation_key!r}"
        )
    return row


def make_http_error(
    status_code: int,
    retry_after: str | None = None,
):
    import requests

    response = requests.Response()
    response.status_code = status_code
    response.url = "https://network-blocked.invalid/"

    if retry_after is not None:
        response.headers["Retry-After"] = retry_after

    return requests.HTTPError(
        f"fake HTTP {status_code}",
        response=response,
    )


def gate_c4e_v3_preexecution_harness_red() -> dict[str, Any]:
    """
    Freeze and diagnose the historical C4E V3 pre-execution RED.

    V3 intentionally had a destination guard, and that guard aborted before
    behavioral execution because the generated script still defined:

        OUTPUT_DIR -> tests_manual/test_p1_07c4e

    while main() required:

        tests_manual/test_p1_07c4e_v3

    This is a harness-generation defect only. No V3 evidence was written and
    production was not touched by that aborted run.
    """
    source = C4E_V3_HARNESS.read_text(
        encoding="utf-8"
    )

    wrong_output_block = (
        'OUTPUT_DIR = (\n'
        '    ROOT\n'
        '    / "tests_manual"\n'
        '    / "test_p1_07c4e"\n'
        ')\n'
    )

    expected_guard_block = (
        'expected_output_dir = (\n'
        '        ROOT\n'
        '        / "tests_manual"\n'
        '        / "test_p1_07c4e_v3"\n'
        '    )'
    )

    guard_message_present = (
        "C4E V3 output directory contract violated:"
        in source
    )

    green = (
        digest(C4E_V3_HARNESS)
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4e_v3_final_distinct_local_control_plane_certification.py"
        ]
        and wrong_output_block in source
        and expected_guard_block in source
        and guard_message_present
    )

    return {
        "green":
            green,
        "harness_sha256":
            digest(C4E_V3_HARNESS),
        "historical_classification":
            "HARNESS_PRE_EXECUTION_OUTPUT_DESTINATION_RED",
        "wrong_output_dir_detected":
            wrong_output_block in source,
        "expected_v3_guard_detected":
            expected_guard_block in source,
        "guard_message_detected":
            guard_message_present,
        "behavioral_scenarios_executed":
            False,
        "production_write_possible_from_harness":
            False,
        "evidence_write_reached":
            False,
    }


def gate_c4e_artifact_history() -> dict[str, Any]:
    """
    Reconcile the C4E V1/V2 evidence history without fabricating the lost V1
    bytes.

    Historical fact:
      - C4E V1 evidence was sealed at HISTORICAL_C4E_V1_EVIDENCE_SHA256.
      - C4E V2 later wrote its GREEN payload to the V1 destination by harness
        mistake, so the original V1 bytes are no longer present.
      - The overwritten file was copied byte-for-byte to the proper V2
        recovery directory and both copies are now frozen at
        RECOVERED_C4E_V2_EVIDENCE_SHA256.

    This gate proves the current filesystem state and the recovered V2 payload.
    It deliberately does NOT claim to verify the lost historical V1 bytes.
    """
    current_overwritten_payload = load_json(
        C4E_V1_EVIDENCE
    )
    recovered_v2_payload = load_json(
        C4E_V2_RECOVERED_EVIDENCE
    )

    current_overwritten_sha = digest(
        C4E_V1_EVIDENCE
    )
    recovered_v2_sha = digest(
        C4E_V2_RECOVERED_EVIDENCE
    )

    byte_identical = (
        C4E_V1_EVIDENCE.read_bytes()
        == C4E_V2_RECOVERED_EVIDENCE.read_bytes()
    )

    v2_checks = (
        recovered_v2_payload.get("checks")
        or {}
    )

    recovered_v2_green = (
        recovered_v2_payload.get("phase")
        == "P1-07C4E-V2"
        and recovered_v2_payload.get("status")
        == "GREEN"
        and recovered_v2_payload.get("classification")
        == "FINAL_DISTINCT_LOCAL_CONTROL_PLANE_CERTIFICATION_GREEN_V2"
        and bool(v2_checks)
        and all(
            value is True
            for value in v2_checks.values()
        )
        and recovered_v2_payload.get(
            "network_attempts"
        )
        == []
        and recovered_v2_payload.get(
            "network_used"
        )
        is False
        and recovered_v2_payload.get(
            "real_confluence_mutation_invoked"
        )
        is False
        and recovered_v2_payload.get(
            "production_code_modified"
        )
        is False
        and recovered_v2_payload.get(
            "stage4_invoked"
        )
        is False
    )

    green = (
        digest(C4E_V1_HARNESS)
        == "a01c04cc0814519996f07bfd7166ef52374fd5c17281aab0bf5a072f9dffae97"
        and digest(C4E_V2_HARNESS)
        == "117f2abc36b549cb4fc770fa32bb03791674fe73b89b8012739c3af9836d56e6"
        and current_overwritten_sha
        == RECOVERED_C4E_V2_EVIDENCE_SHA256
        and recovered_v2_sha
        == RECOVERED_C4E_V2_EVIDENCE_SHA256
        and byte_identical
        and current_overwritten_payload
        == recovered_v2_payload
        and recovered_v2_green
    )

    return {
        "green":
            green,
        "historical_v1_evidence_sha256":
            HISTORICAL_C4E_V1_EVIDENCE_SHA256,
        "historical_v1_original_bytes_available":
            False,
        "historical_v1_loss_reason":
            "C4E V2 harness wrote its GREEN evidence to the V1 evidence path.",
        "current_overwritten_v1_path_sha256":
            current_overwritten_sha,
        "recovered_v2_evidence_sha256":
            recovered_v2_sha,
        "recovered_v2_expected_sha256":
            RECOVERED_C4E_V2_EVIDENCE_SHA256,
        "current_and_recovered_byte_identical":
            byte_identical,
        "recovered_v2_payload_green":
            recovered_v2_green,
        "v1_harness_sha256":
            digest(C4E_V1_HARNESS),
        "v2_harness_sha256":
            digest(C4E_V2_HARNESS),
    }


def gate_c4d2_v3() -> dict[str, Any]:
    payload = load_json(C4D2_V3_EVIDENCE)
    checks = payload.get("checks") or {}
    candidate_contract = payload.get("candidate_contract") or {}
    post_contract = payload.get("post_contract") or {}

    green = (
        digest(C4D2_V3_EVIDENCE)
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4d2_v3/guarded_return_contract_patch_evidence.json"
        ]
        and payload.get("phase") == "P1-07C4D2-V3"
        and payload.get("status") == "PATCH_APPLIED_GUARDED_GREEN"
        and payload.get("classification")
        == "GUARDED_RETURN_CONTRACT_PRESERVATION_PATCH"
        and payload.get("pre_patch_sha256")
        == EXPECTED_C4D2_PRE_PATCH_SHA256
        and payload.get("candidate_sha256")
        == EXPECTED_PRODUCTION_SHA256
        and payload.get("post_patch_sha256")
        == EXPECTED_PRODUCTION_SHA256
        and payload.get("backup_sha256")
        == EXPECTED_C4D2_PRE_PATCH_SHA256
        and bool(checks)
        and all(value is True for value in checks.values())
        and candidate_contract.get("green") is True
        and post_contract.get("green") is True
        and payload.get("network_used") is False
        and payload.get("real_confluence_mutation_invoked") is False
        and payload.get("stage4_invoked") is False
        and payload.get("automatic_restore_attempted") is False
    )

    return {
        "green": green,
        "sha256": digest(C4D2_V3_EVIDENCE),
        "status": payload.get("status"),
    }


def gate_c4d1() -> dict[str, Any]:
    payload = load_json(C4D1_EVIDENCE)
    checks = payload.get("checks") or {}

    green = (
        digest(C4D1_EVIDENCE)
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4d1/create_update_return_contract_integration_anatomy.json"
        ]
        and payload.get("phase") == "P1-07C4D1"
        and payload.get("status") == "RED_DIAGNOSTIC"
        and payload.get("classification")
        == "PRODUCT_RETURN_CONTRACT_RED_CONFIRMED"
        and bool(checks)
        and all(value is True for value in checks.values())
    )

    return {
        "green": green,
        "sha256": digest(C4D1_EVIDENCE),
    }


def gate_c4d_v1() -> dict[str, Any]:
    payload = load_json(C4D_V1_EVIDENCE)

    return {
        "green": (
            digest(C4D_V1_EVIDENCE)
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4d/post_patch_control_plane_behavioral_green.json"
            ]
            and payload.get("phase") == "P1-07C4D"
            and payload.get("status") == "RED"
            and payload.get("classification")
            == "POST_PATCH_CONTROL_PLANE_BEHAVIORAL_RED"
        ),
        "sha256": digest(C4D_V1_EVIDENCE),
    }


def gate_c4c_v3() -> dict[str, Any]:
    payload = load_json(C4C_V3_EVIDENCE)

    return {
        "green": (
            digest(C4C_V3_EVIDENCE)
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4c_v3/guarded_control_plane_patch_evidence.json"
            ]
            and payload.get("phase") == "P1-07C4C-V3"
            and payload.get("status") == "PATCH_APPLIED_GUARDED_GREEN"
        ),
        "sha256": digest(C4C_V3_EVIDENCE),
    }


def gate_c4b_v2() -> dict[str, Any]:
    payload = load_json(C4B_V2_EVIDENCE)
    support = payload.get("clean_red_support_checks") or {}

    return {
        "green": (
            digest(C4B_V2_EVIDENCE)
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4b_v2/clean_confluence_control_plane_behavioral_red.json"
            ]
            and payload.get("phase") == "P1-07C4B-V2"
            and payload.get("status") == "RED"
            and payload.get("classification")
            == "CLEAN_PRODUCT_CONTROL_PLANE_BEHAVIORAL_RED"
            and bool(support)
            and all(value is True for value in support.values())
        ),
        "sha256": digest(C4B_V2_EVIDENCE),
    }


@dataclass
class Outcome:
    kind: str
    value: Any = None


class BareFakeClient:
    def __init__(
        self,
        outcomes: list[Outcome] | None = None,
    ):
        self.outcomes = list(outcomes or [])
        self.calls: list[dict[str, Any]] = []
        self.delete_calls: list[Any] = []
        self.counter = 0

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        self.calls.append(
            {
                "title": str(title),
                "body": str(body),
                "parent_id": str(parent_id),
            }
        )

        if self.outcomes:
            outcome = self.outcomes.pop(0)

            if outcome.kind == "raise":
                raise outcome.value

            if outcome.kind == "return":
                return outcome.value

        return f"bare-page-{self.counter}"

    def delete_page(self, *args, **kwargs):
        self.delete_calls.append(
            {
                "args": args,
                "kwargs": kwargs,
            }
        )
        raise AssertionError(
            "Rollback/delete must never be invoked"
        )


class TupleDeterministicClient:
    """
    Tuple-compatible fake matching the established ConfluenceClient return
    contract. IDs/actions are deterministic so legacy and control-plane
    publication surfaces can be compared exactly.
    """

    def __init__(self):
        self.calls: list[dict[str, Any]] = []
        self.counter = 0

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        page_id = f"publish-page-{self.counter}"
        result = (page_id, "created")

        self.calls.append(
            {
                "title": str(title),
                "body": str(body),
                "parent_id": str(parent_id),
                "returned": result,
            }
        )

        return result


class DirectSentinelClient:
    def __init__(self):
        self.calls = []

    def create_or_update_page(self, *args, **kwargs):
        self.calls.append(
            {
                "args": args,
                "kwargs": kwargs,
            }
        )
        raise AssertionError(
            "publish_regulation bypassed supplied control plane"
        )


class SimulatedCrash(RuntimeError):
    pass


def sealed_aifmd_subset() -> tuple[
    list[dict[str, Any]],
    dict[str, Any],
]:
    if digest(AIFMD_STAGE4) != EXPECTED_AIFMD_SHA256:
        raise AssertionError(
            "Sealed AIFMD Stage4 hash changed"
        )

    chunks = load_json(AIFMD_STAGE4)

    if not isinstance(chunks, list):
        raise AssertionError(
            "AIFMD Stage4 JSON is not a list"
        )

    expected_ids = {
        item["metadata_id"]
        for item in EXPECTED_ARTICLES
    }

    selected = [
        chunk
        for chunk in chunks
        if str(
            (chunk.get("metadata") or {}).get("id", "")
            or ""
        )
        in expected_ids
    ]

    observed = []

    for expected in EXPECTED_ARTICLES:
        rows = [
            chunk
            for chunk in selected
            if str(
                (chunk.get("metadata") or {}).get("id", "")
                or ""
            )
            == expected["metadata_id"]
        ]

        rows.sort(
            key=lambda chunk: int(
                (chunk.get("metadata") or {})
                .get("chunk_index", 0)
            )
        )

        indexes = [
            int(
                (chunk.get("metadata") or {})
                .get("chunk_index", 0)
            )
            for chunk in rows
        ]

        titles = {
            str(
                (chunk.get("metadata") or {})
                .get("Article_Title", "")
                or ""
            )
            for chunk in rows
        }

        if (
            indexes != expected["chunk_indexes"]
            or titles != {expected["title"]}
        ):
            raise AssertionError(
                "Sealed AIFMD 069A oracle changed"
            )

        observed.append(
            {
                "metadata_id": expected["metadata_id"],
                "title": expected["title"],
                "chunk_indexes": indexes,
            }
        )

    if len(selected) != 5:
        raise AssertionError(
            f"Expected 5 AIFMD chunks, got {len(selected)}"
        )

    return selected, {
        "full_chunk_count": len(chunks),
        "selected_chunk_count": len(selected),
        "observed": observed,
    }


def main() -> int:
    expected_output_dir = (
        ROOT
        / "tests_manual"
        / "test_p1_07c4e_v4"
    )

    if OUTPUT_DIR != expected_output_dir:
        raise RuntimeError(
            "C4E V4 output directory contract violated: "
            f"{OUTPUT_DIR!s}"
        )

    if OUTPUT_JSON.parent != expected_output_dir:
        raise RuntimeError(
            "C4E V4 evidence destination contract violated: "
            f"{OUTPUT_JSON!s}"
        )

    if OUTPUT_JSON in {
        C4E_V1_EVIDENCE,
        C4E_V2_RECOVERED_EVIDENCE,
    }:
        raise RuntimeError(
            "C4E V4 evidence path aliases historical evidence."
        )

    print("=" * 120)
    print(
        "P1-07C4E V4 — FINAL DISTINCT LOCAL CONFLUENCE CONTROL-PLANE CERTIFICATION"
    )
    print("=" * 120)

    # -----------------------------------------------------------------------------------------
    # 1. Frozen chain
    # -----------------------------------------------------------------------------------------

    print()
    print("1. FROZEN POST-PATCH / HISTORICAL EVIDENCE CHAIN")
    print("-" * 120)

    pre_hash_rows = {}
    frozen_hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(path) if path.is_file() else None
        passed = actual == expected
        frozen_hashes_green = (
            frozen_hashes_green and passed
        )
        pre_hash_rows[relative] = {
            "expected": expected,
            "actual": actual,
            "pass": passed,
        }
        print(
            f"{relative}: {'PASS' if passed else 'FAIL'}"
        )
        print("  expected:", expected)
        print("  actual:  ", actual)

    gates = {
        "C4B_V2_clean_product_RED":
            gate_c4b_v2(),
        "C4C_V3_guarded_control_plane_patch_GREEN":
            gate_c4c_v3(),
        "C4D_V1_historical_post_patch_RED":
            gate_c4d_v1(),
        "C4D1_return_contract_RED_confirmed":
            gate_c4d1(),
        "C4D2_V3_guarded_return_contract_patch_GREEN":
            gate_c4d2_v3(),
        "C4E_V1_V2_artifact_history_reconciled":
            gate_c4e_artifact_history(),
        "C4E_V3_preexecution_output_destination_harness_RED":
            gate_c4e_v3_preexecution_harness_red(),
    }

    for name, row in gates.items():
        print(
            f"{name}: "
            f"{'PASS' if row['green'] else 'FAIL'}"
        )
        print("  details:", row)

    frozen_chain_green = (
        frozen_hashes_green
        and all(
            row["green"]
            for row in gates.values()
        )
    )

    if not frozen_chain_green:
        print(
            "P1-07C4E V4: ABORT — frozen evidence chain changed."
        )
        return 2

    # -----------------------------------------------------------------------------------------
    # 2. Install hard network guard, then import production
    # -----------------------------------------------------------------------------------------

    print()
    print("2. HARD NETWORK GUARD / PATCHED API")
    print("-" * 120)

    import requests

    network_attempts = []

    original_request = requests.sessions.Session.request

    def blocked_request(self, method, url, *args, **kwargs):
        network_attempts.append(
            {
                "method": method,
                "url": url,
            }
        )
        raise AssertionError(
            f"NETWORK ATTEMPT BLOCKED: {method} {url}"
        )

    requests.sessions.Session.request = blocked_request

    try:
        module = importlib.import_module(
            "modules.confluencer"
        )

        control_cls = getattr(
            module,
            "PublicationControlPlane",
            None,
        )
        batch_exc = getattr(
            module,
            "PublicationBatchLimitReached",
            None,
        )
        publish_regulation = getattr(
            module,
            "publish_regulation",
            None,
        )
        confluence_client_cls = getattr(
            module,
            "ConfluenceClient",
            None,
        )

        api_checks = {
            "PublicationControlPlane_exists":
                inspect.isclass(control_cls),
            "PublicationBatchLimitReached_exists":
                inspect.isclass(batch_exc),
            "publish_regulation_exists":
                callable(publish_regulation),
            "ConfluenceClient_exists":
                inspect.isclass(confluence_client_cls),
            "control_plane_init_signature_exact":
                False,
            "control_plane_write_signature_exact":
                False,
            "publish_regulation_signature_exact":
                False,
        }

        signatures = {}

        if inspect.isclass(control_cls):
            signatures[
                "PublicationControlPlane.__init__"
            ] = list(
                inspect.signature(
                    control_cls.__init__
                ).parameters
            )

            signatures[
                "PublicationControlPlane.create_or_update_page"
            ] = list(
                inspect.signature(
                    control_cls.create_or_update_page
                ).parameters
            )

            api_checks[
                "control_plane_init_signature_exact"
            ] = (
                signatures[
                    "PublicationControlPlane.__init__"
                ]
                == [
                    "self",
                    "client",
                    "state_path",
                    "max_pages",
                    "max_retries",
                    "dry_run",
                    "sleep_fn",
                ]
            )

            api_checks[
                "control_plane_write_signature_exact"
            ] = (
                signatures[
                    "PublicationControlPlane.create_or_update_page"
                ]
                == [
                    "self",
                    "operation_key",
                    "title",
                    "body",
                    "parent_id",
                ]
            )

        if callable(publish_regulation):
            signatures["publish_regulation"] = list(
                inspect.signature(
                    publish_regulation
                ).parameters
            )

            api_checks[
                "publish_regulation_signature_exact"
            ] = (
                signatures["publish_regulation"]
                == [
                    "reg_id",
                    "json_chunked_path",
                    "client",
                    "root_page_id",
                    "control_plane",
                ]
            )

        for name, passed in api_checks.items():
            print(
                f"{name}: {'PASS' if passed else 'FAIL'}"
            )

        print("signatures:", signatures)

        if not all(api_checks.values()):
            print(
                "P1-07C4E V4: RED — patched API contract incomplete."
            )
            return 1

        # -------------------------------------------------------------------------------------
        # 3. Historical real return contract still intact, no network
        # -------------------------------------------------------------------------------------

        print()
        print(
            "3. HISTORICAL ConfluenceClient TWO-VALUE CONTRACT"
        )
        print("-" * 120)

        local_client = object.__new__(
            confluence_client_cls
        )

        local_client.get_page_by_title = (
            lambda title, ancestor_id=None: None
        )

        create_calls = []

        def local_create(
            title,
            body,
            parent_id,
        ):
            create_calls.append(
                {
                    "title": title,
                    "body": body,
                    "parent_id": parent_id,
                }
            )
            return "historical-page"

        local_client.create_page = local_create

        historical_result = (
            local_client.create_or_update_page(
                "Historical",
                "<p>body</p>",
                "root",
            )
        )

        historical_tuple_green = (
            historical_result
            == (
                "historical-page",
                "created",
            )
            and len(create_calls) == 1
        )

        print(
            "historical result:",
            historical_result,
        )
        print(
            "historical tuple contract:",
            historical_tuple_green,
        )

        # -------------------------------------------------------------------------------------
        # 4. Scenario runner
        # -------------------------------------------------------------------------------------

        print()
        print("4. CONTROL-PLANE BEHAVIORAL SCENARIOS")
        print("-" * 120)

        scenarios: dict[str, dict[str, Any]] = {}

        def record(
            name: str,
            passed: bool,
            details: Any,
        ) -> None:
            scenarios[name] = {
                "pass": bool(passed),
                "details": details,
            }
            print(
                f"{name}: {'PASS' if passed else 'FAIL'}"
            )
            print("  details:", details)

        # 1. dry_run_zero_writes
        with tempfile.TemporaryDirectory(
            prefix="p1_07c4e_dryrun_"
        ) as td:
            state_path = Path(td) / "state.json"
            fake = BareFakeClient()

            cp = control_cls(
                client=fake,
                state_path=state_path,
                max_pages=2,
                max_retries=2,
                dry_run=True,
                sleep_fn=lambda seconds: None,
            )

            result_a = cp.create_or_update_page(
                "op:A",
                "A",
                "<p>A</p>",
                "root",
            )
            result_b = cp.create_or_update_page(
                "op:B",
                "B",
                "<p>B</p>",
                result_a,
            )

            repeat_cp = control_cls(
                client=BareFakeClient(),
                state_path=state_path,
                max_pages=2,
                max_retries=2,
                dry_run=True,
                sleep_fn=lambda seconds: None,
            )
            repeat_a = repeat_cp.create_or_update_page(
                "op:A",
                "A",
                "<p>A</p>",
                "root",
            )

            dry_summary = cp.summary()

            record(
                "dry_run_zero_writes",
                (
                    fake.calls == []
                    and not state_path.exists()
                    and result_a.startswith("dryrun-")
                    and result_b.startswith("dryrun-")
                    and result_a != result_b
                    and repeat_a == result_a
                    and dry_summary.get("planned") == 2
                ),
                {
                    "client_calls": fake.calls,
                    "state_exists": state_path.exists(),
                    "result_a": result_a,
                    "result_b": result_b,
                    "repeat_a": repeat_a,
                    "summary": dry_summary,
                },
            )

        # 2. bounded_page_limit
        with tempfile.TemporaryDirectory(
            prefix="p1_07c4e_limit_"
        ) as td:
            state_path = Path(td) / "state.json"
            fake = BareFakeClient()

            cp = control_cls(
                client=fake,
                state_path=state_path,
                max_pages=2,
                max_retries=0,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            cp.create_or_update_page(
                "op:1", "One", "<p>1</p>", "root"
            )
            cp.create_or_update_page(
                "op:2", "Two", "<p>2</p>", "root"
            )

            limit_raised = False
            limit_error = None

            try:
                cp.create_or_update_page(
                    "op:3",
                    "Three",
                    "<p>3</p>",
                    "root",
                )
            except batch_exc as exc:
                limit_raised = True
                limit_error = repr(exc)

            limit_state = state_json(state_path)

            record(
                "bounded_page_limit",
                (
                    limit_raised
                    and len(fake.calls) == 2
                    and "op:3"
                    not in limit_state.get(
                        "operations", {}
                    )
                ),
                {
                    "limit_raised": limit_raised,
                    "limit_error": limit_error,
                    "client_call_count": len(fake.calls),
                    "state": limit_state,
                },
            )

        # 3 + 12. bare direct and restart
        with tempfile.TemporaryDirectory(
            prefix="p1_07c4e_bare_resume_"
        ) as td:
            state_path = Path(td) / "state.json"

            first_fake = BareFakeClient(
                [
                    Outcome(
                        "return",
                        "bare-success-101",
                    )
                ]
            )

            cp1 = control_cls(
                client=first_fake,
                state_path=state_path,
                max_pages=1,
                max_retries=1,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            first_result = cp1.create_or_update_page(
                "op:bare-success",
                "Bare Success",
                "<p>bare</p>",
                "root",
            )

            first_state = state_json(state_path)
            first_row = state_row(
                first_state,
                "op:bare-success",
            )

            restart_fake = BareFakeClient()

            cp2 = control_cls(
                client=restart_fake,
                state_path=state_path,
                max_pages=0,
                max_retries=1,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            restart_result = cp2.create_or_update_page(
                "op:bare-success",
                "Bare Success",
                "<p>bare</p>",
                "root",
            )

            bare_green = (
                first_result == "bare-success-101"
                and restart_result == "bare-success-101"
                and len(first_fake.calls) == 1
                and restart_fake.calls == []
                and first_row.get("status") == "SUCCESS"
                and first_row.get("page_id")
                == "bare-success-101"
                and first_row.get("action") is None
                and first_row.get("attempts") == 1
            )

            record(
                "persistent_success_restart_skip",
                bare_green,
                {
                    "first_result": first_result,
                    "restart_result": restart_result,
                    "initial_calls": len(first_fake.calls),
                    "restart_calls": len(restart_fake.calls),
                    "state_row": first_row,
                },
            )

            record(
                "bare_page_id_direct_and_restart_preserved",
                bare_green,
                {
                    "direct_type":
                        type(first_result).__name__,
                    "restart_type":
                        type(restart_result).__name__,
                    "action":
                        first_row.get("action"),
                },
            )

        # 4. retry success after transient
        with tempfile.TemporaryDirectory(
            prefix="p1_07c4e_retry_"
        ) as td:
            state_path = Path(td) / "state.json"
            sleeps = []

            fake = BareFakeClient(
                [
                    Outcome(
                        "raise",
                        make_http_error(503),
                    ),
                    Outcome(
                        "return",
                        "bare-after-retry",
                    ),
                ]
            )

            cp = control_cls(
                client=fake,
                state_path=state_path,
                max_pages=2,
                max_retries=1,
                dry_run=False,
                sleep_fn=lambda seconds:
                    sleeps.append(seconds),
            )

            result = cp.create_or_update_page(
                "op:retry",
                "Retry",
                "<p>retry</p>",
                "root",
            )

            row = state_row(
                state_json(state_path),
                "op:retry",
            )

            record(
                "bounded_retry_success_after_transient",
                (
                    result == "bare-after-retry"
                    and len(fake.calls) == 2
                    and row.get("status") == "SUCCESS"
                    and row.get("attempts") == 2
                    and sleeps == [1.0]
                ),
                {
                    "result": result,
                    "client_call_count": len(fake.calls),
                    "sleeps": sleeps,
                    "state_row": row,
                },
            )

        # 5. 429 Retry-After
        with tempfile.TemporaryDirectory(
            prefix="p1_07c4e_429_"
        ) as td:
            state_path = Path(td) / "state.json"
            sleeps = []

            fake = BareFakeClient(
                [
                    Outcome(
                        "raise",
                        make_http_error(
                            429,
                            retry_after="3",
                        ),
                    ),
                    Outcome(
                        "return",
                        "bare-after-429",
                    ),
                ]
            )

            cp = control_cls(
                client=fake,
                state_path=state_path,
                max_pages=2,
                max_retries=1,
                dry_run=False,
                sleep_fn=lambda seconds:
                    sleeps.append(seconds),
            )

            result = cp.create_or_update_page(
                "op:429",
                "429",
                "<p>429</p>",
                "root",
            )

            row = state_row(
                state_json(state_path),
                "op:429",
            )

            record(
                "429_retry_after_honored",
                (
                    result == "bare-after-429"
                    and len(fake.calls) == 2
                    and sleeps == [3.0]
                    and row.get("attempts") == 2
                    and row.get("status") == "SUCCESS"
                ),
                {
                    "result": result,
                    "sleeps": sleeps,
                    "state_row": row,
                },
            )

        # 6. EXHAUSTED persistence / no replay
        with tempfile.TemporaryDirectory(
            prefix="p1_07c4e_exhausted_"
        ) as td:
            state_path = Path(td) / "state.json"

            fake1 = BareFakeClient(
                [
                    Outcome(
                        "raise",
                        make_http_error(503),
                    ),
                    Outcome(
                        "raise",
                        make_http_error(503),
                    ),
                ]
            )

            cp1 = control_cls(
                client=fake1,
                state_path=state_path,
                max_pages=5,
                max_retries=1,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            first_error = None
            try:
                cp1.create_or_update_page(
                    "op:exhausted",
                    "Exhausted",
                    "<p>x</p>",
                    "root",
                )
            except Exception as exc:
                first_error = repr(exc)

            row1 = state_row(
                state_json(state_path),
                "op:exhausted",
            )

            fake2 = BareFakeClient()
            cp2 = control_cls(
                client=fake2,
                state_path=state_path,
                max_pages=0,
                max_retries=1,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            restart_error = None
            try:
                cp2.create_or_update_page(
                    "op:exhausted",
                    "Exhausted",
                    "<p>x</p>",
                    "root",
                )
            except Exception as exc:
                restart_error = repr(exc)

            row2 = state_row(
                state_json(state_path),
                "op:exhausted",
            )

            record(
                "exhausted_persists_no_restart_replay",
                (
                    first_error is not None
                    and restart_error is not None
                    and len(fake1.calls) == 2
                    and fake2.calls == []
                    and row1.get("status") == "EXHAUSTED"
                    and row2.get("status") == "EXHAUSTED"
                    and row2.get("attempts") == 2
                ),
                {
                    "first_error": first_error,
                    "restart_error": restart_error,
                    "initial_calls": len(fake1.calls),
                    "restart_calls": len(fake2.calls),
                    "row": row2,
                },
            )

        # 7 + 8 + 9. Manifest / partial failure / no rollback
        with tempfile.TemporaryDirectory(
            prefix="p1_07c4e_partial_"
        ) as td:
            root = Path(td)
            state_path = root / "state.json"

            fake = BareFakeClient(
                [
                    Outcome("return", "good-page"),
                    Outcome(
                        "raise",
                        make_http_error(503),
                    ),
                ]
            )

            cp = control_cls(
                client=fake,
                state_path=state_path,
                max_pages=5,
                max_retries=0,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            good = cp.create_or_update_page(
                "source:GOOD",
                "Good",
                "<p>good</p>",
                "root",
            )

            bad_error = None
            try:
                cp.create_or_update_page(
                    "source:BAD",
                    "Bad",
                    "<p>bad</p>",
                    "root",
                )
            except Exception as exc:
                bad_error = repr(exc)

            state = state_json(state_path)
            good_row = state_row(
                state,
                "source:GOOD",
            )
            bad_row = state_row(
                state,
                "source:BAD",
            )

            directory_entries = sorted(
                path.name
                for path in root.iterdir()
            )

            record(
                "persistent_manifest_operation_to_page",
                (
                    state.get("schema_version") == 1
                    and good_row.get("operation_key")
                    == "source:GOOD"
                    and good_row.get("page_id")
                    == "good-page"
                    and good_row.get("action") is None
                    and directory_entries == ["state.json"]
                ),
                {
                    "state": state,
                    "directory_entries": directory_entries,
                },
            )

            record(
                "partial_failure_preserves_success",
                (
                    good == "good-page"
                    and bad_error is not None
                    and good_row.get("status") == "SUCCESS"
                    and bad_row.get("status") == "EXHAUSTED"
                    and good_row.get("page_id")
                    == "good-page"
                ),
                {
                    "bad_error": bad_error,
                    "good_row": good_row,
                    "bad_row": bad_row,
                },
            )

            record(
                "no_rollback_on_failure",
                fake.delete_calls == [],
                {
                    "delete_calls": fake.delete_calls,
                },
            )

        # 11. FAILED crash/restart remaining attempt budget
        with tempfile.TemporaryDirectory(
            prefix="p1_07c4e_crash_"
        ) as td:
            state_path = Path(td) / "state.json"

            first_fake = BareFakeClient(
                [
                    Outcome(
                        "raise",
                        make_http_error(503),
                    )
                ]
            )

            def crash_on_sleep(seconds):
                raise SimulatedCrash(
                    f"crash-before-retry sleep={seconds}"
                )

            cp1 = control_cls(
                client=first_fake,
                state_path=state_path,
                max_pages=5,
                max_retries=2,
                dry_run=False,
                sleep_fn=crash_on_sleep,
            )

            crash_error = None
            try:
                cp1.create_or_update_page(
                    "op:crash",
                    "Crash",
                    "<p>crash</p>",
                    "root",
                )
            except SimulatedCrash as exc:
                crash_error = repr(exc)

            checkpoint = state_row(
                state_json(state_path),
                "op:crash",
            )

            restart_fake = BareFakeClient(
                [
                    Outcome(
                        "return",
                        "after-crash",
                    )
                ]
            )

            cp2 = control_cls(
                client=restart_fake,
                state_path=state_path,
                max_pages=5,
                max_retries=2,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            resumed = cp2.create_or_update_page(
                "op:crash",
                "Crash",
                "<p>crash</p>",
                "root",
            )

            final_row = state_row(
                state_json(state_path),
                "op:crash",
            )

            record(
                "failed_checkpoint_restart_uses_remaining_attempts_only",
                (
                    crash_error is not None
                    and checkpoint.get("status") == "FAILED"
                    and checkpoint.get("attempts") == 1
                    and resumed == "after-crash"
                    and len(restart_fake.calls) == 1
                    and final_row.get("status") == "SUCCESS"
                    and final_row.get("attempts") == 2
                ),
                {
                    "crash_error": crash_error,
                    "checkpoint_row": checkpoint,
                    "restart_calls": len(restart_fake.calls),
                    "resumed": resumed,
                    "final_row": final_row,
                },
            )

        # 13 + 14. Historical tuple direct and restart
        with tempfile.TemporaryDirectory(
            prefix="p1_07c4e_tuple_"
        ) as td:
            state_path = Path(td) / "state.json"

            tuple_fake = TupleDeterministicClient()

            cp1 = control_cls(
                client=tuple_fake,
                state_path=state_path,
                max_pages=1,
                max_retries=0,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            tuple_direct = cp1.create_or_update_page(
                "op:tuple",
                "Tuple",
                "<p>tuple</p>",
                "root",
            )

            tuple_row = state_row(
                state_json(state_path),
                "op:tuple",
            )

            tuple_restart_fake = (
                TupleDeterministicClient()
            )

            cp2 = control_cls(
                client=tuple_restart_fake,
                state_path=state_path,
                max_pages=0,
                max_retries=0,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            tuple_restart = cp2.create_or_update_page(
                "op:tuple",
                "Tuple",
                "<p>tuple</p>",
                "root",
            )

            tuple_green = (
                tuple_direct
                == ("publish-page-1", "created")
                and tuple_restart == tuple_direct
                and len(tuple_fake.calls) == 1
                and tuple_restart_fake.calls == []
                and tuple_row.get("page_id")
                == "publish-page-1"
                and tuple_row.get("action") == "created"
                and tuple_row.get("status") == "SUCCESS"
            )

            record(
                "historical_tuple_contract_still_two_values",
                historical_tuple_green,
                {
                    "historical_result":
                        historical_result,
                },
            )

            record(
                "tuple_page_id_action_direct_and_restart_preserved",
                tuple_green,
                {
                    "direct": tuple_direct,
                    "restart": tuple_restart,
                    "initial_calls": len(tuple_fake.calls),
                    "restart_calls":
                        len(tuple_restart_fake.calls),
                    "state_row": tuple_row,
                },
            )

        # -------------------------------------------------------------------------------------
        # 5. Real sealed AIFMD integration
        # -------------------------------------------------------------------------------------

        print()
        print(
            "5. SEALED AIFMD 069A publish_regulation INTEGRATION"
        )
        print("-" * 120)

        selected_chunks, source_oracle = (
            sealed_aifmd_subset()
        )

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4e_publish_"
        ) as td:
            root = Path(td)
            chunk_path = (
                root
                / "aifmd_069A_subset_chunked.json"
            )
            state_path = (
                root
                / "publication_state.json"
            )

            chunk_path.write_text(
                json.dumps(
                    selected_chunks,
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            legacy_client = TupleDeterministicClient()

            legacy_result = publish_regulation(
                reg_id="AIFMD_069A_C4E",
                json_chunked_path=chunk_path,
                client=legacy_client,
                root_page_id="root",
            )

            cp_delegate = TupleDeterministicClient()
            direct_sentinel = DirectSentinelClient()

            cp = control_cls(
                client=cp_delegate,
                state_path=state_path,
                max_pages=10,
                max_retries=0,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            cp_result = publish_regulation(
                reg_id="AIFMD_069A_C4E",
                json_chunked_path=chunk_path,
                client=direct_sentinel,
                root_page_id="root",
                control_plane=cp,
            )

            state = state_json(state_path)
            operations = state.get("operations") or {}

            expected_source_keys = {
                "source:" + row["metadata_id"]
                for row in EXPECTED_ARTICLES
            }

            actual_source_keys = {
                key
                for key in operations
                if key.startswith("source:")
            }

            legacy_surface = [
                {
                    "title": row["title"],
                    "body": row["body"],
                    "parent_id": row["parent_id"],
                    "returned": row["returned"],
                }
                for row in legacy_client.calls
            ]

            cp_surface = [
                {
                    "title": row["title"],
                    "body": row["body"],
                    "parent_id": row["parent_id"],
                    "returned": row["returned"],
                }
                for row in cp_delegate.calls
            ]

            publish_route_green = (
                direct_sentinel.calls == []
                and legacy_result
                == {
                    "created": 4,
                    "updated": 0,
                    "failed": 0,
                }
                and cp_result == legacy_result
                and len(cp_delegate.calls) == 4
                and len(operations) == 4
            )

            record(
                "publish_regulation_routes_through_control_plane",
                publish_route_green,
                {
                    "legacy_result": legacy_result,
                    "control_plane_result": cp_result,
                    "direct_sentinel_calls":
                        direct_sentinel.calls,
                    "delegate_call_count":
                        len(cp_delegate.calls),
                    "operation_count":
                        len(operations),
                },
            )

            surface_exact = (
                legacy_surface == cp_surface
            )

            record(
                "legacy_vs_control_plane_publish_surface_exact",
                surface_exact,
                {
                    "legacy_call_count":
                        len(legacy_surface),
                    "control_plane_call_count":
                        len(cp_surface),
                    "exact": surface_exact,
                },
            )

            source_keys_green = (
                actual_source_keys
                == expected_source_keys
                and len(actual_source_keys) == 2
            )

            record(
                "aifmd_069a_two_distinct_source_operation_keys",
                source_keys_green,
                {
                    "actual_source_keys":
                        sorted(actual_source_keys),
                    "expected_source_keys":
                        sorted(expected_source_keys),
                    "source_oracle":
                        source_oracle,
                },
            )

            article_metadata_by_title = {
                row["title"]:
                    row["metadata_id"]
                for row in EXPECTED_ARTICLES
            }

            expected_manifest = {}

            for call in cp_delegate.calls:
                title = call["title"]
                parent_id = call["parent_id"]
                page_id, action = call["returned"]

                if title in article_metadata_by_title:
                    operation_key = (
                        "source:"
                        + article_metadata_by_title[
                            title
                        ]
                    )
                else:
                    operation_key = (
                        "page:"
                        + parent_id
                        + ":"
                        + title
                    )

                expected_manifest[
                    operation_key
                ] = {
                    "operation_key":
                        operation_key,
                    "title":
                        title,
                    "parent_id":
                        parent_id,
                    "status":
                        "SUCCESS",
                    "attempts":
                        1,
                    "page_id":
                        page_id,
                    "action":
                        action,
                    "last_http_status":
                        None,
                    "last_error":
                        None,
                }

            observed_manifest = {
                key: {
                    field:
                        row.get(field)
                    for field in [
                        "operation_key",
                        "title",
                        "parent_id",
                        "status",
                        "attempts",
                        "page_id",
                        "action",
                        "last_http_status",
                        "last_error",
                    ]
                }
                for key, row in operations.items()
            }

            manifest_exact = (
                state.get("schema_version") == 1
                and len(operations) == 4
                and observed_manifest
                == expected_manifest
            )

            record(
                "operation_state_manifest_exact_for_aifmd_subset",
                manifest_exact,
                {
                    "state":
                        state,
                    "expected_manifest":
                        expected_manifest,
                    "observed_manifest":
                        observed_manifest,
                    "comparison_order_independent":
                        True,
                },
            )

            # Restart the WHOLE publish with max_pages=0. Every operation must
            # come from persisted SUCCESS, and the delegate must receive zero
            # calls. Persisted "action" must make publish_regulation stats
            # identical to the initial run.
            restart_delegate = TupleDeterministicClient()
            restart_sentinel = DirectSentinelClient()

            restart_cp = control_cls(
                client=restart_delegate,
                state_path=state_path,
                max_pages=0,
                max_retries=0,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            restart_result = publish_regulation(
                reg_id="AIFMD_069A_C4E",
                json_chunked_path=chunk_path,
                client=restart_sentinel,
                root_page_id="root",
                control_plane=restart_cp,
            )

            record(
                "publish_regulation_restart_replays_zero_delegate_calls",
                (
                    restart_delegate.calls == []
                    and restart_sentinel.calls == []
                ),
                {
                    "restart_delegate_calls":
                        restart_delegate.calls,
                    "restart_direct_sentinel_calls":
                        restart_sentinel.calls,
                },
            )

            record(
                "publish_regulation_restart_result_exact",
                restart_result == cp_result,
                {
                    "initial_result": cp_result,
                    "restart_result": restart_result,
                },
            )

            post_restart_state = state_json(
                state_path
            )

            restart_state_unchanged = (
                post_restart_state == state
            )

            record(
                "publish_regulation_restart_state_unchanged",
                restart_state_unchanged,
                {
                    "unchanged":
                        restart_state_unchanged,
                },
            )

        # -------------------------------------------------------------------------------------
        # 6. Final checks and post-run seals
        # -------------------------------------------------------------------------------------

        print()
        print("6. FINAL CONTRACT / IMMUTABILITY SEAL")
        print("-" * 120)

        frozen_10_present = all(
            name in scenarios
            for name in FROZEN_C4_SCENARIOS
        )

        frozen_10_green = (
            frozen_10_present
            and all(
                scenarios[name]["pass"] is True
                for name in FROZEN_C4_SCENARIOS
            )
        )

        final_extra_names = [
            "failed_checkpoint_restart_uses_remaining_attempts_only",
            "bare_page_id_direct_and_restart_preserved",
            "historical_tuple_contract_still_two_values",
            "tuple_page_id_action_direct_and_restart_preserved",
            "legacy_vs_control_plane_publish_surface_exact",
            "aifmd_069a_two_distinct_source_operation_keys",
            "publish_regulation_restart_replays_zero_delegate_calls",
            "publish_regulation_restart_result_exact",
            "operation_state_manifest_exact_for_aifmd_subset",
            "publish_regulation_restart_state_unchanged",
        ]

        extras_green = all(
            scenarios[name]["pass"] is True
            for name in final_extra_names
        )

        post_hash_rows = {}
        post_hashes_green = True

        for relative, expected in EXPECTED_HASHES.items():
            path = ROOT / relative
            actual = digest(path) if path.is_file() else None
            passed = actual == expected
            post_hashes_green = (
                post_hashes_green and passed
            )
            post_hash_rows[relative] = {
                "expected": expected,
                "actual": actual,
                "pass": passed,
            }

        aifmd_post_sha = digest(AIFMD_STAGE4)
        aifmd_unchanged = (
            aifmd_post_sha == EXPECTED_AIFMD_SHA256
        )

        network_not_used = (
            network_attempts == []
        )

        checks = {
            "frozen_hashes_green":
                frozen_hashes_green,
            "historical_evidence_chain_green":
                all(
                    row["green"]
                    for row in gates.values()
                ),
            "patched_api_green":
                all(api_checks.values()),
            "historical_tuple_contract_green":
                historical_tuple_green,
            "all_10_frozen_c4_scenarios_present":
                frozen_10_present,
            "all_10_frozen_c4_scenarios_green":
                frozen_10_green,
            "all_final_strengthening_scenarios_green":
                extras_green,
            "c4e_v1_v2_artifact_history_reconciled":
                gates[
                    "C4E_V1_V2_artifact_history_reconciled"
                ][
                    "green"
                ],
            "post_run_frozen_hashes_green":
                post_hashes_green,
            "sealed_aifmd_stage4_unchanged":
                aifmd_unchanged,
            "network_guard_observed_zero_attempts":
                network_not_used,
            "no_real_confluence_mutation":
                True,
            "production_not_modified":
                True,
            "stage4_not_invoked":
                True,
            "automatic_cleanup_not_attempted":
                True,
            "v4_evidence_destination_is_distinct":
                (
                    OUTPUT_DIR
                    == ROOT
                    / "tests_manual"
                    / "test_p1_07c4e_v4"
                    and OUTPUT_JSON.parent
                    == OUTPUT_DIR
                    and OUTPUT_JSON
                    not in {
                        C4E_V1_EVIDENCE,
                        C4E_V2_RECOVERED_EVIDENCE,
                    }
                ),
            "c4e_v3_preexecution_harness_red_reconciled":
                gates[
                    "C4E_V3_preexecution_output_destination_harness_RED"
                ][
                    "green"
                ],
        }

        failures = [
            name
            for name, passed in checks.items()
            if not passed
        ]

        for name, passed in checks.items():
            print(
                f"{name}: {'PASS' if passed else 'FAIL'}"
            )

        status = (
            "GREEN"
            if not failures
            else "RED"
        )

        classification = (
            "FINAL_DISTINCT_LOCAL_CONTROL_PLANE_CERTIFICATION_GREEN_V4"
            if status == "GREEN"
            else "FINAL_DISTINCT_LOCAL_CONTROL_PLANE_CERTIFICATION_RED_V4"
        )

        payload = {
            "phase":
                "P1-07C4E-V4",
            "status":
                status,
            "classification":
                classification,
            "checks":
                checks,
            "failures":
                failures,
            "frozen_hashes_pre":
                pre_hash_rows,
            "frozen_hashes_post":
                post_hash_rows,
            "historical_gates":
                gates,
            "api_checks":
                api_checks,
            "signatures":
                signatures,
            "historical_return_contract": {
                "result":
                    historical_result,
                "green":
                    historical_tuple_green,
            },
            "frozen_c4_scenarios":
                FROZEN_C4_SCENARIOS,
            "final_strengthening_scenarios":
                final_extra_names,
            "scenario_results":
                scenarios,
            "aifmd_stage4": {
                "path":
                    AIFMD_STAGE4.relative_to(
                        ROOT
                    ).as_posix(),
                "expected_sha256":
                    EXPECTED_AIFMD_SHA256,
                "actual_sha256_post":
                    aifmd_post_sha,
                "source_oracle":
                    source_oracle,
            },
            "network_attempts":
                network_attempts,
            "network_used":
                not network_not_used,
            "real_confluence_mutation_invoked":
                False,
            "production_code_modified":
                False,
            "stage4_invoked":
                False,
            "automatic_cleanup_attempted":
                False,
        }

        write_evidence(payload)

        print("classification:", classification)
        print(
            "Evidence:",
            OUTPUT_JSON.relative_to(ROOT),
        )
        print(
            "Network attempts observed:",
            network_attempts,
        )
        print(
            "Real Confluence mutation invoked:",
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

        if failures:
            print(
                "P1-07C4E V4: FINAL LOCAL BEHAVIORAL RED — preserve the "
                "current production and evidence exactly. Do not restore or "
                "patch automatically; diagnose the failing scenario first."
            )
            return 1

        print(
            "P1-07C4E V4: GREEN / FINAL DISTINCT LOCAL CONTROL-PLANE "
            "CERTIFICATION — all ten frozen C4 scenarios pass against the "
            "post-C4D2 production. Bare page-id and historical "
            "(page_id, action) returns are preserved directly and across "
            "SUCCESS restart; FAILED crash/restart uses only the remaining "
            "attempt budget; bounded retry/429/EXHAUSTED/partial-state/no-"
            "rollback contracts pass; and the sealed real AIFMD 069A subset "
            "proves exact legacy-vs-control-plane publication surface, two "
            "distinct metadata.id-derived Article operation keys, persistent "
            "page_id/action manifest, and whole-publication restart with zero "
            "delegate replay and identical stats. The hard network guard "
            "observed zero HTTP attempts. Production and Stage4 hashes stayed "
            "unchanged."
        )

        return 0

    finally:
        requests.sessions.Session.request = original_request


if __name__ == "__main__":
    raise SystemExit(main())
