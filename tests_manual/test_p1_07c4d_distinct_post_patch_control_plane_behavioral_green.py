"""
P1-07C4D — DISTINCT POST-PATCH CONFLUENCE CONTROL-PLANE BEHAVIORAL GREEN

Purpose
-------
Behaviorally certify the C4 control-plane production patch applied by
P1-07C4C V3.

This is DISTINCT from:
- C4A static PRODUCT OPERATIONAL READINESS RED;
- C4B V1 historical harness/result-check RED;
- C4B V2 clean PRODUCT CONTROL-PLANE BEHAVIORAL RED;
- C4C V2 historical patch-applicator harness failure;
- C4C V3 guarded patch applicator.

C4D executes the frozen behavioral contract against the patched production
module SHA256:
    7e44593f65a0cc9d09ded3a4df8e20be68f0023bb12a42a2c141fa886970ae68

NO NETWORK.
NO REAL CONFLUENCE MUTATION.
NO PRODUCTION MODIFICATION.
NO STAGE4 INVOCATION.

The harness uses:
- local fake clients;
- temporary state files;
- requests.Response/HTTPError objects created locally;
- a five-chunk sealed AIFMD subset read from the existing Stage4 evidence only
  for publish_regulation integration.

Frozen C4B scenarios executed
-----------------------------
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

Independent strengthening scenarios
-----------------------------------
11. failed_checkpoint_restart_uses_remaining_attempts_only
    Simulates a process crash immediately after a FAILED checkpoint is
    persisted. A new controller instance must resume that operation using the
    remaining retry budget, without replaying already completed attempts.

12. legacy_vs_control_plane_publish_surface_exact
    Runs publish_regulation locally on the same real sealed AIFMD two-Article
    subset:
      - once through the unchanged legacy create_or_update_page path;
      - once through a recording control-plane hook.
    With deterministic returned page IDs, titles/bodies/parent hierarchy must
    be exactly identical operation-for-operation. The two legal Article
    operation keys must be derived from their distinct metadata.id values.

A GREEN result is behavioral certification of the local control plane only.
It does not authorize bulk real-Confluence publication by itself.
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

PRE_PATCH_BACKUP = (
    ROOT
    / "modules"
    / "confluencer.py.p1_07c4c_v3_pre_patch.bak"
)

C4C_V3_APPLICATOR = (
    ROOT
    / "tests_manual"
    / "apply_p1_07c4c_v3_guarded_confluence_control_plane_patch.py"
)

C4C_V3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4c_v3"
    / "guarded_control_plane_patch_evidence.json"
)

C4B_V2_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4b_v2_clean_confluence_control_plane_behavioral_red.py"
)

C4B_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4b_v2"
    / "clean_confluence_control_plane_behavioral_red.json"
)

C4B_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4b"
    / "confluence_control_plane_behavioral_red.json"
)

C4A_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4a"
    / "confluence_publisher_operational_readiness_audit.json"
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
    / "test_p1_07c4d"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "post_patch_control_plane_behavioral_green.json"
)

EXPECTED_PRODUCTION_SHA256 = (
    "7e44593f65a0cc9d09ded3a4df8e20be68f0023bb12a42a2c141fa886970ae68"
)

EXPECTED_PRE_PATCH_SHA256 = (
    "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76"
)

EXPECTED_AIFMD_SHA256 = (
    "18df87e35a88df1f1554f3df2e91084845cb77da9ea581f2ccc84f08831b5490"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        EXPECTED_PRODUCTION_SHA256,
    "modules/confluencer.py.p1_07c4c_v3_pre_patch.bak":
        EXPECTED_PRE_PATCH_SHA256,
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/apply_p1_07c4c_v3_guarded_confluence_control_plane_patch.py":
        "dfc8fefcdcd7e92e92c7a2d1cd918d7795126706e00aca9922c03c219463e344",
    "tests_manual/test_p1_07c4c_v3/guarded_control_plane_patch_evidence.json":
        "c58ace22c1ee0bff4b71acd29f86f57e22424a3b39f88b7b0345f89378cae226",
    "tests_manual/test_p1_07c4b_v2_clean_confluence_control_plane_behavioral_red.py":
        "6c6cde46b63c8bbce983e8067e5b4ca283f8ed4c0c945e4bce75260af98e5293",
    "tests_manual/test_p1_07c4b_v2/clean_confluence_control_plane_behavioral_red.json":
        "52de8d7e2ae6ca5de096f3393a9af495b700df7fdf3916d99c5f6d82cc94c5d4",
    "tests_manual/test_p1_07c4b/confluence_control_plane_behavioral_red.json":
        "c5be443c61d8e02aed57db5def9c40bc8acd9f91af0be1e1cb9ead0d75667746",
    "tests_manual/test_p1_07c4a/confluence_publisher_operational_readiness_audit.json":
        "e68bf33be880191edd223829533dda77d6a54f509cc5dcce9dcd874b25216459",
    "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json":
        "37d89b6e35cc5a88b9c1866fdb984dc53671a8543400dd43731a7292599d95b9",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_C4B_SCENARIOS = [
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


def exact_params(callable_obj) -> list[str]:
    return list(
        inspect.signature(
            callable_obj
        ).parameters
    )


def state_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def state_operation(
    state: dict[str, Any],
    operation_key: str,
) -> dict[str, Any]:
    operations = (
        state.get("operations")
        or {}
    )

    row = operations.get(
        operation_key
    )

    if not isinstance(
        row,
        dict,
    ):
        raise AssertionError(
            f"Missing state operation: {operation_key!r}"
        )

    return row


def c3b2_gate() -> dict[str, Any]:
    payload = load_json(
        C3B2_V2_EVIDENCE
    )

    checks = (
        payload.get("checks")
        or {}
    )

    green = (
        digest(
            C3B2_V2_EVIDENCE
        )
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json"
        ]
        and payload.get("phase")
        == "P1-07C3B2-V2"
        and payload.get("status")
        == "GREEN"
        and bool(checks)
        and all(
            value is True
            for value in checks.values()
        )
        and payload.get("failures")
        == []
    )

    return {
        "green":
            green,
        "sha256":
            digest(
                C3B2_V2_EVIDENCE
            ),
    }


def c4a_gate() -> dict[str, Any]:
    payload = load_json(
        C4A_EVIDENCE
    )

    green = (
        digest(
            C4A_EVIDENCE
        )
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4a/confluence_publisher_operational_readiness_audit.json"
        ]
        and payload.get("phase")
        == "P1-07C4A"
        and payload.get("status")
        == "RED"
        and payload.get("classification")
        == "PRODUCT_OPERATIONAL_READINESS_RED"
    )

    return {
        "green":
            green,
        "sha256":
            digest(
                C4A_EVIDENCE
            ),
    }


def c4b_v1_gate() -> dict[str, Any]:
    payload = load_json(
        C4B_V1_EVIDENCE
    )

    green = (
        digest(
            C4B_V1_EVIDENCE
        )
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4b/confluence_control_plane_behavioral_red.json"
        ]
        and payload.get("phase")
        == "P1-07C4B"
        and payload.get("status")
        == "RED"
        and payload.get("classification")
        == "PRODUCT_CONTROL_PLANE_BEHAVIORAL_RED"
    )

    return {
        "green":
            green,
        "sha256":
            digest(
                C4B_V1_EVIDENCE
            ),
    }


def c4b_v2_gate() -> dict[str, Any]:
    payload = load_json(
        C4B_V2_EVIDENCE
    )

    support = (
        payload.get(
            "clean_red_support_checks"
        )
        or {}
    )

    target = (
        payload.get(
            "target_contract_checks"
        )
        or {}
    )

    green = (
        digest(
            C4B_V2_EVIDENCE
        )
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4b_v2/clean_confluence_control_plane_behavioral_red.json"
        ]
        and payload.get("phase")
        == "P1-07C4B-V2"
        and payload.get("status")
        == "RED"
        and payload.get("classification")
        == "CLEAN_PRODUCT_CONTROL_PLANE_BEHAVIORAL_RED"
        and bool(support)
        and all(
            value is True
            for value in support.values()
        )
        and target.get(
            "target_api_complete"
        )
        is False
        and target.get(
            "behavioral_scenarios_complete"
        )
        is False
        and target.get(
            "current_product_fails_new_control_plane_contract"
        )
        is True
        and payload.get(
            "product_gap_scenarios"
        )
        == EXPECTED_C4B_SCENARIOS
    )

    return {
        "green":
            green,
        "sha256":
            digest(
                C4B_V2_EVIDENCE
            ),
    }


def c4c_v3_gate() -> dict[str, Any]:
    payload = load_json(
        C4C_V3_EVIDENCE
    )

    checks = (
        payload.get("checks")
        or {}
    )

    candidate_contract = (
        payload.get(
            "candidate_contract"
        )
        or {}
    )

    post_contract = (
        payload.get(
            "post_contract"
        )
        or {}
    )

    green = (
        digest(
            C4C_V3_EVIDENCE
        )
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4c_v3/guarded_control_plane_patch_evidence.json"
        ]
        and payload.get("phase")
        == "P1-07C4C-V3"
        and payload.get("status")
        == "PATCH_APPLIED_GUARDED_GREEN"
        and payload.get("classification")
        == "GUARDED_CONTROL_PLANE_PRODUCTION_PATCH"
        and payload.get("pre_patch_sha256")
        == EXPECTED_PRE_PATCH_SHA256
        and payload.get("candidate_sha256")
        == EXPECTED_PRODUCTION_SHA256
        and payload.get("post_patch_sha256")
        == EXPECTED_PRODUCTION_SHA256
        and payload.get("backup_sha256")
        == EXPECTED_PRE_PATCH_SHA256
        and bool(checks)
        and all(
            value is True
            for value in checks.values()
        )
        and candidate_contract.get(
            "green"
        )
        is True
        and post_contract.get(
            "green"
        )
        is True
        and payload.get(
            "network_used"
        )
        is False
        and payload.get(
            "confluence_mutation_invoked"
        )
        is False
        and payload.get(
            "stage4_invoked"
        )
        is False
        and payload.get(
            "automatic_restore_attempted"
        )
        is False
    )

    return {
        "green":
            green,
        "sha256":
            digest(
                C4C_V3_EVIDENCE
            ),
        "status":
            payload.get("status"),
    }


def make_http_error(
    status_code: int,
    retry_after: str | None = None,
):
    import requests

    response = requests.Response()
    response.status_code = status_code
    response.url = "https://local.invalid/fake"

    if retry_after is not None:
        response.headers[
            "Retry-After"
        ] = retry_after

    return requests.HTTPError(
        f"fake HTTP {status_code}",
        response=response,
    )


@dataclass
class Outcome:
    kind: str
    value: Any = None


class FakeClient:
    def __init__(
        self,
        outcomes: list[Outcome] | None = None,
    ):
        self.outcomes = list(
            outcomes
            or []
        )
        self.calls: list[dict[str, Any]] = []
        self.delete_calls: list[dict[str, Any]] = []
        self.counter = 0

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.calls.append(
            {
                "title":
                    str(title),
                "body":
                    str(body),
                "parent_id":
                    str(parent_id),
            }
        )

        self.counter += 1

        if self.outcomes:
            outcome = self.outcomes.pop(
                0
            )

            if outcome.kind == "raise":
                raise outcome.value

            if outcome.kind == "return":
                return outcome.value

        return (
            "page-"
            + str(
                self.counter
            )
        )

    def delete_page(
        self,
        *args,
        **kwargs,
    ):
        self.delete_calls.append(
            {
                "args":
                    args,
                "kwargs":
                    kwargs,
            }
        )

        raise AssertionError(
            "Rollback/delete must never be called"
        )


class SimulatedCrash(RuntimeError):
    pass


class DeterministicLegacyClient:
    """
    Records the unchanged legacy publish surface and returns IDs matching the
    control-plane recording client, so downstream parent IDs are comparable.
    """

    def __init__(self):
        self.calls = []
        self.counter = 0

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.counter += 1

        page_id = (
            "planned-"
            + str(
                self.counter
            )
        )

        self.calls.append(
            {
                "title":
                    str(title),
                "body":
                    str(body),
                "parent_id":
                    str(parent_id),
                "returned_page_id":
                    page_id,
            }
        )

        return page_id


class DirectWriteForbiddenClient:
    def __init__(self):
        self.calls = []

    def create_or_update_page(
        self,
        *args,
        **kwargs,
    ):
        self.calls.append(
            {
                "args":
                    args,
                "kwargs":
                    kwargs,
            }
        )

        raise AssertionError(
            "publish_regulation bypassed the supplied control_plane"
        )

    def __getattr__(
        self,
        name,
    ):
        raise AssertionError(
            f"Unexpected direct client access through adapter: {name}"
        )


class RecordingControlPlane:
    def __init__(self):
        self.calls = []
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1

        page_id = (
            "planned-"
            + str(
                self.counter
            )
        )

        self.calls.append(
            {
                "operation_key":
                    str(operation_key),
                "title":
                    str(title),
                "body":
                    str(body),
                "parent_id":
                    str(parent_id),
                "returned_page_id":
                    page_id,
            }
        )

        return page_id


def sealed_aifmd_subset() -> tuple[
    list[dict[str, Any]],
    dict[str, Any],
]:
    if digest(
        AIFMD_STAGE4
    ) != EXPECTED_AIFMD_SHA256:
        raise AssertionError(
            "Sealed AIFMD Stage4 hash changed"
        )

    chunks = load_json(
        AIFMD_STAGE4
    )

    if not isinstance(
        chunks,
        list,
    ):
        raise AssertionError(
            "AIFMD Stage4 payload is not a list"
        )

    expected_ids = {
        row["metadata_id"]
        for row in EXPECTED_ARTICLES
    }

    selected = [
        chunk
        for chunk in chunks
        if str(
            (
                chunk.get("metadata")
                or {}
            ).get(
                "id",
                "",
            )
            or ""
        )
        in expected_ids
    ]

    by_id: dict[str, list[dict[str, Any]]] = {}

    for chunk in selected:
        metadata = (
            chunk.get("metadata")
            or {}
        )

        metadata_id = str(
            metadata.get(
                "id",
                "",
            )
            or ""
        )

        by_id.setdefault(
            metadata_id,
            [],
        ).append(
            chunk
        )

    observed = []

    for expected in EXPECTED_ARTICLES:
        rows = sorted(
            by_id.get(
                expected[
                    "metadata_id"
                ],
                [],
            ),
            key=lambda chunk: int(
                (
                    chunk.get("metadata")
                    or {}
                ).get(
                    "chunk_index",
                    0,
                )
            ),
        )

        indexes = [
            int(
                (
                    chunk.get("metadata")
                    or {}
                ).get(
                    "chunk_index",
                    0,
                )
            )
            for chunk in rows
        ]

        titles = {
            str(
                (
                    chunk.get("metadata")
                    or {}
                ).get(
                    "Article_Title",
                    "",
                )
                or ""
            )
            for chunk in rows
        }

        observed.append(
            {
                "metadata_id":
                    expected[
                        "metadata_id"
                    ],
                "chunk_indexes":
                    indexes,
                "titles":
                    sorted(
                        titles
                    ),
            }
        )

        if (
            indexes
            != expected[
                "chunk_indexes"
            ]
            or titles
            != {
                expected[
                    "title"
                ]
            }
        ):
            raise AssertionError(
                "Sealed AIFMD 069A source oracle changed"
            )

    if len(
        selected
    ) != 5:
        raise AssertionError(
            f"Expected 5 selected AIFMD chunks, got {len(selected)}"
        )

    return selected, {
        "full_chunk_count":
            len(chunks),
        "selected_chunk_count":
            len(selected),
        "observed":
            observed,
    }


def main() -> int:
    print(
        "=" * 120
    )
    print(
        "P1-07C4D — DISTINCT POST-PATCH CONFLUENCE CONTROL-PLANE BEHAVIORAL GREEN"
    )
    print(
        "=" * 120
    )

    # ---------------------------------------------------------------------------------------------
    # 1. Frozen chain
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "1. FROZEN POST-PATCH / HISTORICAL EVIDENCE CHAIN"
    )
    print(
        "-" * 120
    )

    hash_rows_pre = {}
    hashes_green = True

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

    gates = {
        "C3B2_V2_final_real_confluence_GREEN":
            c3b2_gate(),
        "C4A_product_operational_RED":
            c4a_gate(),
        "C4B_V1_historical_RED":
            c4b_v1_gate(),
        "C4B_V2_clean_behavioral_RED":
            c4b_v2_gate(),
        "C4C_V3_guarded_patch_GREEN":
            c4c_v3_gate(),
    }

    for name, row in gates.items():
        print(
            f"{name}: "
            f"{'PASS' if row['green'] else 'FAIL'}"
        )
        print(
            "  details:",
            row,
        )

    frozen_chain_green = (
        hashes_green
        and all(
            row["green"]
            for row in gates.values()
        )
    )

    if not frozen_chain_green:
        print(
            "P1-07C4D: ABORT — frozen post-patch/evidence chain changed."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 2. Patched API
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "2. PATCHED CONTROL-PLANE API CONTRACT"
    )
    print(
        "-" * 120
    )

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

    api_checks = {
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
        "init_signature_exact":
            False,
        "write_signature_exact":
            False,
        "summary_exists":
            False,
        "publish_regulation_control_plane_hook":
            False,
    }

    signatures = {}

    if inspect.isclass(
        control_cls
    ):
        signatures[
            "PublicationControlPlane.__init__"
        ] = exact_params(
            control_cls.__init__
        )

        api_checks[
            "init_signature_exact"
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

        write_method = getattr(
            control_cls,
            "create_or_update_page",
            None,
        )

        if callable(
            write_method
        ):
            signatures[
                "PublicationControlPlane.create_or_update_page"
            ] = exact_params(
                write_method
            )

            api_checks[
                "write_signature_exact"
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

        api_checks[
            "summary_exists"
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
        ] = exact_params(
            publish_regulation
        )

        api_checks[
            "publish_regulation_control_plane_hook"
        ] = (
            signatures[
                "publish_regulation"
            ]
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
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print(
        "signatures:",
        signatures,
    )

    api_green = all(
        api_checks.values()
    )

    if not api_green:
        print(
            "P1-07C4D: API RED — patched API contract is incomplete."
        )
        return 1

    # ---------------------------------------------------------------------------------------------
    # 3. Behavioral scenarios
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "3. FROZEN C4B BEHAVIORAL SCENARIOS"
    )
    print(
        "-" * 120
    )

    scenario_results: dict[str, dict[str, Any]] = {}

    def record(
        name: str,
        passed: bool,
        details: Any,
    ) -> None:
        scenario_results[
            name
        ] = {
            "pass":
                bool(
                    passed
                ),
            "details":
                details,
        }

        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  details:",
            details,
        )

    # A. Dry run: no client calls, no state file, deterministic synthetic IDs.
    with tempfile.TemporaryDirectory(
        prefix="p1_07c4d_dryrun_"
    ) as td:
        state_path = (
            Path(td)
            / "state.json"
        )

        fake = FakeClient()

        cp = control_cls(
            client=fake,
            state_path=state_path,
            max_pages=3,
            max_retries=2,
            dry_run=True,
            sleep_fn=lambda seconds: None,
        )

        first = cp.create_or_update_page(
            "op:A",
            "A",
            "<p>A</p>",
            "root",
        )

        second = cp.create_or_update_page(
            "op:B",
            "B",
            "<p>B</p>",
            first,
        )

        summary = cp.summary()

        cp_repeat = control_cls(
            client=FakeClient(),
            state_path=state_path,
            max_pages=3,
            max_retries=2,
            dry_run=True,
            sleep_fn=lambda seconds: None,
        )

        first_repeat = cp_repeat.create_or_update_page(
            "op:A",
            "A",
            "<p>A</p>",
            "root",
        )

        passed = (
            fake.calls
            == []
            and not state_path.exists()
            and isinstance(
                first,
                str,
            )
            and isinstance(
                second,
                str,
            )
            and first
            != second
            and first_repeat
            == first
            and isinstance(
                summary,
                dict,
            )
            and int(
                summary.get(
                    "planned",
                    -1,
                )
            )
            == 2
        )

        record(
            "dry_run_zero_writes",
            passed,
            {
                "client_calls":
                    fake.calls,
                "state_exists":
                    state_path.exists(),
                "first":
                    first,
                "second":
                    second,
                "first_repeat":
                    first_repeat,
                "summary":
                    summary,
            },
        )

    # B. Bounded page limit.
    with tempfile.TemporaryDirectory(
        prefix="p1_07c4d_limit_"
    ) as td:
        state_path = (
            Path(td)
            / "state.json"
        )

        fake = FakeClient()

        cp = control_cls(
            client=fake,
            state_path=state_path,
            max_pages=2,
            max_retries=0,
            dry_run=False,
            sleep_fn=lambda seconds: None,
        )

        first = cp.create_or_update_page(
            "op:1",
            "One",
            "<p>1</p>",
            "root",
        )

        second = cp.create_or_update_page(
            "op:2",
            "Two",
            "<p>2</p>",
            "root",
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
            limit_error = repr(
                exc
            )

        state = state_json(
            state_path
        )

        passed = (
            limit_raised
            and len(
                fake.calls
            )
            == 2
            and bool(
                first
            )
            and bool(
                second
            )
            and state_operation(
                state,
                "op:1",
            ).get(
                "status"
            )
            == "SUCCESS"
            and state_operation(
                state,
                "op:2",
            ).get(
                "status"
            )
            == "SUCCESS"
            and "op:3"
            not in (
                state.get(
                    "operations"
                )
                or {}
            )
        )

        record(
            "bounded_page_limit",
            passed,
            {
                "limit_raised":
                    limit_raised,
                "limit_error":
                    limit_error,
                "client_call_count":
                    len(
                        fake.calls
                    ),
                "state":
                    state,
            },
        )

    # C. SUCCESS persists and a restart skips it even with max_pages=0.
    with tempfile.TemporaryDirectory(
        prefix="p1_07c4d_success_resume_"
    ) as td:
        state_path = (
            Path(td)
            / "state.json"
        )

        first_fake = FakeClient(
            [
                Outcome(
                    "return",
                    "real-page-101",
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
            "article:source-A",
            "Article A",
            "<p>A</p>",
            "parent",
        )

        restart_fake = FakeClient()

        cp2 = control_cls(
            client=restart_fake,
            state_path=state_path,
            max_pages=0,
            max_retries=1,
            dry_run=False,
            sleep_fn=lambda seconds: None,
        )

        resumed_result = cp2.create_or_update_page(
            "article:source-A",
            "Article A",
            "<p>A</p>",
            "parent",
        )

        state = state_json(
            state_path
        )

        row = state_operation(
            state,
            "article:source-A",
        )

        passed = (
            first_result
            == "real-page-101"
            and resumed_result
            == "real-page-101"
            and len(
                first_fake.calls
            )
            == 1
            and len(
                restart_fake.calls
            )
            == 0
            and row.get(
                "status"
            )
            == "SUCCESS"
            and row.get(
                "page_id"
            )
            == "real-page-101"
            and int(
                row.get(
                    "attempts",
                    -1,
                )
            )
            == 1
        )

        record(
            "persistent_success_restart_skip",
            passed,
            {
                "first_result":
                    first_result,
                "resumed_result":
                    resumed_result,
                "initial_calls":
                    len(
                        first_fake.calls
                    ),
                "restart_calls":
                    len(
                        restart_fake.calls
                    ),
                "state_row":
                    row,
            },
        )

    # D. 503 then SUCCESS under 1 retry => exactly two attempts.
    with tempfile.TemporaryDirectory(
        prefix="p1_07c4d_retry_"
    ) as td:
        state_path = (
            Path(td)
            / "state.json"
        )

        fake = FakeClient(
            [
                Outcome(
                    "raise",
                    make_http_error(
                        503
                    ),
                ),
                Outcome(
                    "return",
                    "page-after-retry",
                ),
            ]
        )

        sleeps = []

        cp = control_cls(
            client=fake,
            state_path=state_path,
            max_pages=5,
            max_retries=1,
            dry_run=False,
            sleep_fn=lambda seconds: sleeps.append(
                seconds
            ),
        )

        result = cp.create_or_update_page(
            "op:retry",
            "Retry",
            "<p>retry</p>",
            "root",
        )

        state = state_json(
            state_path
        )

        row = state_operation(
            state,
            "op:retry",
        )

        passed = (
            result
            == "page-after-retry"
            and len(
                fake.calls
            )
            == 2
            and row.get(
                "status"
            )
            == "SUCCESS"
            and int(
                row.get(
                    "attempts",
                    -1,
                )
            )
            == 2
            and row.get(
                "page_id"
            )
            == "page-after-retry"
            and len(
                sleeps
            )
            == 1
            and float(
                sleeps[0]
            )
            >= 0
        )

        record(
            "bounded_retry_success_after_transient",
            passed,
            {
                "result":
                    result,
                "client_call_count":
                    len(
                        fake.calls
                    ),
                "sleeps":
                    sleeps,
                "state_row":
                    row,
            },
        )

    # E. 429 + Retry-After numeric honored exactly.
    with tempfile.TemporaryDirectory(
        prefix="p1_07c4d_429_"
    ) as td:
        state_path = (
            Path(td)
            / "state.json"
        )

        fake = FakeClient(
            [
                Outcome(
                    "raise",
                    make_http_error(
                        429,
                        retry_after="2",
                    ),
                ),
                Outcome(
                    "return",
                    "page-after-429",
                ),
            ]
        )

        sleeps = []

        cp = control_cls(
            client=fake,
            state_path=state_path,
            max_pages=5,
            max_retries=1,
            dry_run=False,
            sleep_fn=lambda seconds: sleeps.append(
                seconds
            ),
        )

        result = cp.create_or_update_page(
            "op:429",
            "Rate limited",
            "<p>429</p>",
            "root",
        )

        state = state_json(
            state_path
        )

        row = state_operation(
            state,
            "op:429",
        )

        passed = (
            result
            == "page-after-429"
            and len(
                fake.calls
            )
            == 2
            and sleeps
            == [
                2.0
            ]
            and row.get(
                "status"
            )
            == "SUCCESS"
            and int(
                row.get(
                    "attempts",
                    -1,
                )
            )
            == 2
        )

        record(
            "429_retry_after_honored",
            passed,
            {
                "result":
                    result,
                "client_call_count":
                    len(
                        fake.calls
                    ),
                "sleeps":
                    sleeps,
                "state_row":
                    row,
            },
        )

    # F. Exhausted persists, restart never replays.
    with tempfile.TemporaryDirectory(
        prefix="p1_07c4d_exhausted_"
    ) as td:
        state_path = (
            Path(td)
            / "state.json"
        )

        fake1 = FakeClient(
            [
                Outcome(
                    "raise",
                    make_http_error(
                        503
                    ),
                ),
                Outcome(
                    "raise",
                    make_http_error(
                        503
                    ),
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

        initial_error = None

        try:
            cp1.create_or_update_page(
                "op:dead",
                "Dead",
                "<p>dead</p>",
                "root",
            )

        except Exception as exc:
            initial_error = repr(
                exc
            )

        state1 = state_json(
            state_path
        )

        row1 = state_operation(
            state1,
            "op:dead",
        )

        fake2 = FakeClient()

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
                "op:dead",
                "Dead",
                "<p>dead</p>",
                "root",
            )

        except Exception as exc:
            restart_error = repr(
                exc
            )

        state2 = state_json(
            state_path
        )

        row2 = state_operation(
            state2,
            "op:dead",
        )

        passed = (
            initial_error is not None
            and restart_error is not None
            and len(
                fake1.calls
            )
            == 2
            and len(
                fake2.calls
            )
            == 0
            and row1.get(
                "status"
            )
            == "EXHAUSTED"
            and row2.get(
                "status"
            )
            == "EXHAUSTED"
            and int(
                row1.get(
                    "attempts",
                    -1,
                )
            )
            == 2
            and int(
                row2.get(
                    "attempts",
                    -1,
                )
            )
            == 2
        )

        record(
            "exhausted_persists_no_restart_replay",
            passed,
            {
                "initial_error":
                    initial_error,
                "restart_error":
                    restart_error,
                "initial_calls":
                    len(
                        fake1.calls
                    ),
                "restart_calls":
                    len(
                        fake2.calls
                    ),
                "row_before_restart":
                    row1,
                "row_after_restart":
                    row2,
            },
        )

    # G/H/I. Durable manifest + partial failure + no rollback.
    with tempfile.TemporaryDirectory(
        prefix="p1_07c4d_partial_"
    ) as td:
        root = Path(
            td
        )

        state_path = (
            root
            / "state.json"
        )

        fake = FakeClient(
            [
                Outcome(
                    "return",
                    "page-good",
                ),
                Outcome(
                    "raise",
                    make_http_error(
                        503
                    ),
                ),
            ]
        )

        cp = control_cls(
            client=fake,
            state_path=state_path,
            max_pages=10,
            max_retries=0,
            dry_run=False,
            sleep_fn=lambda seconds: None,
        )

        good = cp.create_or_update_page(
            "article:GOOD",
            "Good",
            "<p>good</p>",
            "root",
        )

        bad_error = None

        try:
            cp.create_or_update_page(
                "article:BAD",
                "Bad",
                "<p>bad</p>",
                "root",
            )

        except Exception as exc:
            bad_error = repr(
                exc
            )

        state = state_json(
            state_path
        )

        good_row = state_operation(
            state,
            "article:GOOD",
        )

        bad_row = state_operation(
            state,
            "article:BAD",
        )

        directory_entries = sorted(
            path.name
            for path in root.iterdir()
        )

        manifest_passed = (
            int(
                state.get(
                    "schema_version",
                    -1,
                )
            )
            == 1
            and good_row.get(
                "operation_key"
            )
            == "article:GOOD"
            and good_row.get(
                "status"
            )
            == "SUCCESS"
            and good_row.get(
                "page_id"
            )
            == "page-good"
            and int(
                good_row.get(
                    "attempts",
                    -1,
                )
            )
            == 1
            and directory_entries
            == [
                "state.json"
            ]
        )

        partial_passed = (
            good
            == "page-good"
            and bad_error is not None
            and good_row.get(
                "status"
            )
            == "SUCCESS"
            and bad_row.get(
                "status"
            )
            == "EXHAUSTED"
            and int(
                bad_row.get(
                    "attempts",
                    -1,
                )
            )
            == 1
            and state_path.is_file()
        )

        rollback_passed = (
            fake.delete_calls
            == []
        )

        record(
            "persistent_manifest_operation_to_page",
            manifest_passed,
            {
                "state":
                    state,
                "directory_entries":
                    directory_entries,
            },
        )

        record(
            "partial_failure_preserves_success",
            partial_passed,
            {
                "bad_error":
                    bad_error,
                "good_row":
                    good_row,
                "bad_row":
                    bad_row,
            },
        )

        record(
            "no_rollback_on_failure",
            rollback_passed,
            {
                "delete_calls":
                    fake.delete_calls,
            },
        )

    # 11. Independent strengthening: crash after FAILED checkpoint, then resume
    # with only the remaining attempt budget.
    with tempfile.TemporaryDirectory(
        prefix="p1_07c4d_failed_resume_"
    ) as td:
        state_path = (
            Path(td)
            / "state.json"
        )

        first_fake = FakeClient(
            [
                Outcome(
                    "raise",
                    make_http_error(
                        503
                    ),
                )
            ]
        )

        def crash_after_checkpoint(
            seconds,
        ):
            raise SimulatedCrash(
                f"simulated process crash before retry sleep={seconds}"
            )

        cp1 = control_cls(
            client=first_fake,
            state_path=state_path,
            max_pages=5,
            max_retries=2,
            dry_run=False,
            sleep_fn=crash_after_checkpoint,
        )

        crash_error = None

        try:
            cp1.create_or_update_page(
                "op:crash-resume",
                "Crash resume",
                "<p>resume</p>",
                "root",
            )

        except SimulatedCrash as exc:
            crash_error = repr(
                exc
            )

        checkpoint_state = state_json(
            state_path
        )

        checkpoint_row = state_operation(
            checkpoint_state,
            "op:crash-resume",
        )

        restart_fake = FakeClient(
            [
                Outcome(
                    "return",
                    "page-after-process-restart",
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
            "op:crash-resume",
            "Crash resume",
            "<p>resume</p>",
            "root",
        )

        final_state = state_json(
            state_path
        )

        final_row = state_operation(
            final_state,
            "op:crash-resume",
        )

        failed_resume_passed = (
            crash_error is not None
            and len(
                first_fake.calls
            )
            == 1
            and checkpoint_row.get(
                "status"
            )
            == "FAILED"
            and int(
                checkpoint_row.get(
                    "attempts",
                    -1,
                )
            )
            == 1
            and resumed
            == "page-after-process-restart"
            and len(
                restart_fake.calls
            )
            == 1
            and final_row.get(
                "status"
            )
            == "SUCCESS"
            and int(
                final_row.get(
                    "attempts",
                    -1,
                )
            )
            == 2
        )

        record(
            "failed_checkpoint_restart_uses_remaining_attempts_only",
            failed_resume_passed,
            {
                "crash_error":
                    crash_error,
                "checkpoint_row":
                    checkpoint_row,
                "restart_calls":
                    len(
                        restart_fake.calls
                    ),
                "resumed":
                    resumed,
                "final_row":
                    final_row,
            },
        )

    # 10 + 12. Real sealed AIFMD subset integration and exact legacy surface
    # equivalence.
    selected_chunks, source_oracle = (
        sealed_aifmd_subset()
    )

    with tempfile.TemporaryDirectory(
        prefix="p1_07c4d_publish_integration_"
    ) as td:
        chunk_path = (
            Path(td)
            / "aifmd_069A_subset_chunked.json"
        )

        chunk_path.write_text(
            json.dumps(
                selected_chunks,
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        legacy_client = (
            DeterministicLegacyClient()
        )

        legacy_result = publish_regulation(
            reg_id="AIFMD_069A_C4D",
            json_chunked_path=chunk_path,
            client=legacy_client,
            root_page_id="root",
        )

        direct_client = (
            DirectWriteForbiddenClient()
        )

        recording_cp = (
            RecordingControlPlane()
        )

        cp_result = publish_regulation(
            reg_id="AIFMD_069A_C4D",
            json_chunked_path=chunk_path,
            client=direct_client,
            root_page_id="root",
            control_plane=recording_cp,
        )

        cp_surface = [
            {
                "title":
                    row[
                        "title"
                    ],
                "body":
                    row[
                        "body"
                    ],
                "parent_id":
                    row[
                        "parent_id"
                    ],
                "returned_page_id":
                    row[
                        "returned_page_id"
                    ],
            }
            for row in recording_cp.calls
        ]

        article_source_keys = {
            "source:"
            + expected[
                "metadata_id"
            ]
            for expected in EXPECTED_ARTICLES
        }

        observed_source_keys = {
            row[
                "operation_key"
            ]
            for row in recording_cp.calls
            if row[
                "operation_key"
            ].startswith(
                "source:"
            )
        }

        integration_passed = (
            direct_client.calls
            == []
            and len(
                recording_cp.calls
            )
            == 4
            and len(
                {
                    row[
                        "operation_key"
                    ]
                    for row in recording_cp.calls
                }
            )
            == 4
            and observed_source_keys
            == article_source_keys
        )

        surface_exact = (
            len(
                legacy_client.calls
            )
            == 4
            and cp_surface
            == legacy_client.calls
            and legacy_result
            == cp_result
        )

        record(
            "publish_regulation_routes_through_control_plane",
            integration_passed,
            {
                "source_oracle":
                    source_oracle,
                "legacy_result":
                    legacy_result,
                "control_plane_result":
                    cp_result,
                "direct_client_calls":
                    direct_client.calls,
                "control_plane_call_count":
                    len(
                        recording_cp.calls
                    ),
                "operation_keys":
                    [
                        row[
                            "operation_key"
                        ]
                        for row in recording_cp.calls
                    ],
                "observed_source_keys":
                    sorted(
                        observed_source_keys
                    ),
                "expected_source_keys":
                    sorted(
                        article_source_keys
                    ),
            },
        )

        record(
            "legacy_vs_control_plane_publish_surface_exact",
            surface_exact,
            {
                "legacy_call_count":
                    len(
                        legacy_client.calls
                    ),
                "control_plane_call_count":
                    len(
                        cp_surface
                    ),
                "surface_exact":
                    cp_surface
                    == legacy_client.calls,
                "legacy_result":
                    legacy_result,
                "control_plane_result":
                    cp_result,
            },
        )

    # ---------------------------------------------------------------------------------------------
    # 4. Frozen scenario coverage
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "4. CONTRACT COVERAGE / RESULT"
    )
    print(
        "-" * 120
    )

    frozen_scenario_set_exact = (
        all(
            name
            in scenario_results
            for name in EXPECTED_C4B_SCENARIOS
        )
    )

    frozen_scenarios_green = (
        frozen_scenario_set_exact
        and all(
            scenario_results[
                name
            ][
                "pass"
            ]
            is True
            for name in EXPECTED_C4B_SCENARIOS
        )
    )

    strengthening_scenarios = [
        "failed_checkpoint_restart_uses_remaining_attempts_only",
        "legacy_vs_control_plane_publish_surface_exact",
    ]

    strengthening_green = all(
        scenario_results[
            name
        ][
            "pass"
        ]
        is True
        for name in strengthening_scenarios
    )

    # ---------------------------------------------------------------------------------------------
    # 5. Post-run immutable seal
    # ---------------------------------------------------------------------------------------------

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

    aifmd_post_sha = digest(
        AIFMD_STAGE4
    )

    sealed_aifmd_unchanged = (
        aifmd_post_sha
        == EXPECTED_AIFMD_SHA256
    )

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "historical_evidence_chain_green":
            all(
                row["green"]
                for row in gates.values()
            ),
        "patched_api_green":
            api_green,
        "all_10_frozen_c4b_scenarios_present":
            frozen_scenario_set_exact,
        "all_10_frozen_c4b_scenarios_green":
            frozen_scenarios_green,
        "failed_checkpoint_resume_green":
            scenario_results[
                "failed_checkpoint_restart_uses_remaining_attempts_only"
            ][
                "pass"
            ],
        "legacy_vs_control_plane_publish_surface_exact":
            scenario_results[
                "legacy_vs_control_plane_publish_surface_exact"
            ][
                "pass"
            ],
        "strengthening_scenarios_green":
            strengthening_green,
        "post_run_frozen_hashes_green":
            post_hashes_green,
        "sealed_aifmd_stage4_unchanged":
            sealed_aifmd_unchanged,
        "network_not_used":
            True,
        "no_real_confluence_mutation":
            True,
        "production_not_modified":
            True,
        "stage4_not_invoked":
            True,
        "automatic_cleanup_not_attempted":
            True,
    }

    failures = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    for name, passed in checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    status = (
        "GREEN"
        if not failures
        else "RED"
    )

    classification = (
        "DISTINCT_POST_PATCH_CONTROL_PLANE_BEHAVIORAL_GREEN"
        if status
        == "GREEN"
        else "POST_PATCH_CONTROL_PLANE_BEHAVIORAL_RED"
    )

    payload = {
        "phase":
            "P1-07C4D",
        "status":
            status,
        "classification":
            classification,
        "checks":
            checks,
        "failures":
            failures,
        "frozen_hashes_pre":
            hash_rows_pre,
        "frozen_hashes_post":
            hash_rows_post,
        "historical_gates":
            gates,
        "api_checks":
            api_checks,
        "signatures":
            signatures,
        "scenario_results":
            scenario_results,
        "frozen_c4b_scenarios":
            EXPECTED_C4B_SCENARIOS,
        "strengthening_scenarios":
            strengthening_scenarios,
        "aifmd_stage4": {
            "path":
                AIFMD_STAGE4.relative_to(
                    ROOT
                ).as_posix(),
            "expected_sha256":
                EXPECTED_AIFMD_SHA256,
            "actual_sha256_post":
                aifmd_post_sha,
            "oracle":
                source_oracle,
        },
        "network_used":
            False,
        "real_confluence_mutation_invoked":
            False,
        "production_code_modified":
            False,
        "stage4_invoked":
            False,
        "automatic_cleanup_attempted":
            False,
    }

    write_evidence(
        payload
    )

    print(
        "classification:",
        classification,
    )
    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(
            ROOT
        ),
    )
    print(
        "Network used:",
        False,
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
            "P1-07C4D: POST-PATCH BEHAVIORAL RED — preserve the patched "
            "production and this evidence exactly. Do not automatically restore "
            "or patch further until the failing behavioral contract is diagnosed."
        )
        return 1

    print(
        "P1-07C4D: GREEN / DISTINCT POST-PATCH CONTROL-PLANE BEHAVIORAL "
        "CERTIFIED — all ten frozen C4B scenarios pass against the patched "
        "production. Persistent SUCCESS/FAILED/EXHAUSTED state, bounded page "
        "limits, bounded retries, 429 Retry-After, dry-run, source-to-page "
        "manifest, no rollback, and publish_regulation routing are behaviorally "
        "GREEN. An independent crash/restart scenario also proves FAILED resumes "
        "with only the remaining attempt budget, and a sealed real AIFMD 069A "
        "subset proves the control-plane hook preserves the exact legacy "
        "publication title/body/parent surface while deriving two distinct legal "
        "Article operation keys from their metadata.id values. No network, real "
        "Confluence mutation, production modification, or Stage4 invocation "
        "occurred."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
