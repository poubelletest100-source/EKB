"""
P1-07C4D1 — CONFLUENCE CREATE/UPDATE RETURN-CONTRACT INTEGRATION ANATOMY

Purpose
-------
Diagnose the integration RED observed by P1-07C4D V1 without modifying
production.

C4D V1 proved that the isolated control-plane behaviors are GREEN, but its
publish_regulation integration fake returned a bare string. The real
publish_regulation code attempted to unpack two return values and both the
legacy and control-plane paths failed before reaching the legal Article pages.

This diagnostic separates two questions:

HARNESS QUESTION
    What is the actual historical return contract of
    ConfluenceClient.create_or_update_page(), and does publish_regulation work
    when a local fake respects that contract?

PRODUCT QUESTION
    Does the patched PublicationControlPlane preserve that exact return
    contract, including across persistent SUCCESS/restart?

Expected likely outcome
-----------------------
If the historical contract is (page_id, action) and the current control plane
stringifies the delegate result, this diagnostic should classify:

    PRODUCT_RETURN_CONTRACT_RED_CONFIRMED

That classification means:
- C4D V1's immediate legacy failure was caused by a non-conforming fake;
- the same test nevertheless exposed a genuine product integration gap:
  PublicationControlPlane does not preserve the established tuple contract.

NO NETWORK.
NO REAL CONFLUENCE MUTATION.
NO PRODUCTION MODIFICATION.
NO STAGE4 INVOCATION.
NO AUTOMATIC RESTORE.
"""

from __future__ import annotations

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

C4C_V3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4c_v3"
    / "guarded_control_plane_patch_evidence.json"
)

C4D_V1_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4d_distinct_post_patch_control_plane_behavioral_green.py"
)

C4D_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4d"
    / "post_patch_control_plane_behavioral_green.json"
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
    / "test_p1_07c4d1"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "create_update_return_contract_integration_anatomy.json"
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
    "tests_manual/test_p1_07c4c_v3/guarded_control_plane_patch_evidence.json":
        "c58ace22c1ee0bff4b71acd29f86f57e22424a3b39f88b7b0345f89378cae226",
    "tests_manual/test_p1_07c4d_distinct_post_patch_control_plane_behavioral_green.py":
        "65c178144ad485ae21ee990a530f4dc9a204fb168dea95f2e9781ee53a66f98f",
    "tests_manual/test_p1_07c4d/post_patch_control_plane_behavioral_green.json":
        "7177bfcc32c984586c2091a41f8b4e573d7919fcc2625c81b3b6c950295fe3e5",
    "tests_manual/test_p1_07c4b_v2/clean_confluence_control_plane_behavioral_red.json":
        "52de8d7e2ae6ca5de096f3393a9af495b700df7fdf3916d99c5f6d82cc94c5d4",
    "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json":
        "37d89b6e35cc5a88b9c1866fdb984dc53671a8543400dd43731a7292599d95b9",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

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


def state_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def c4c_gate() -> dict[str, Any]:
    payload = load_json(
        C4C_V3_EVIDENCE
    )

    checks = (
        payload.get("checks")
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
    )

    return {
        "green":
            green,
        "sha256":
            digest(
                C4C_V3_EVIDENCE
            ),
    }


def c4d_v1_gate() -> dict[str, Any]:
    payload = load_json(
        C4D_V1_EVIDENCE
    )

    checks = (
        payload.get("checks")
        or {}
    )

    scenarios = (
        payload.get(
            "scenario_results"
        )
        or {}
    )

    expected_false_checks = [
        "all_10_frozen_c4b_scenarios_green",
        "legacy_vs_control_plane_publish_surface_exact",
        "strengthening_scenarios_green",
    ]

    false_checks = sorted(
        name
        for name, value in checks.items()
        if value is False
    )

    core_green_names = [
        "dry_run_zero_writes",
        "bounded_page_limit",
        "persistent_success_restart_skip",
        "bounded_retry_success_after_transient",
        "429_retry_after_honored",
        "exhausted_persists_no_restart_replay",
        "persistent_manifest_operation_to_page",
        "partial_failure_preserves_success",
        "no_rollback_on_failure",
        "failed_checkpoint_restart_uses_remaining_attempts_only",
    ]

    core_green = all(
        (
            scenarios.get(name)
            or {}
        ).get("pass")
        is True
        for name in core_green_names
    )

    integration_red = (
        (
            scenarios.get(
                "publish_regulation_routes_through_control_plane"
            )
            or {}
        ).get(
            "pass"
        )
        is False
        and (
            scenarios.get(
                "legacy_vs_control_plane_publish_surface_exact"
            )
            or {}
        ).get(
            "pass"
        )
        is False
    )

    green = (
        digest(
            C4D_V1_EVIDENCE
        )
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4d/post_patch_control_plane_behavioral_green.json"
        ]
        and payload.get("phase")
        == "P1-07C4D"
        and payload.get("status")
        == "RED"
        and payload.get("classification")
        == "POST_PATCH_CONTROL_PLANE_BEHAVIORAL_RED"
        and false_checks
        == expected_false_checks
        and core_green
        and integration_red
        and payload.get(
            "network_used"
        )
        is False
        and payload.get(
            "real_confluence_mutation_invoked"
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
            digest(
                C4D_V1_EVIDENCE
            ),
        "false_checks":
            false_checks,
        "core_green":
            core_green,
        "integration_red":
            integration_red,
    }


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

    observed = []

    for expected in EXPECTED_ARTICLES:
        rows = [
            chunk
            for chunk in selected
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
            == expected[
                "metadata_id"
            ]
        ]

        rows.sort(
            key=lambda chunk: int(
                (
                    chunk.get("metadata")
                    or {}
                ).get(
                    "chunk_index",
                    0,
                )
            )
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
                "AIFMD source oracle changed"
            )

        observed.append(
            {
                "metadata_id":
                    expected[
                        "metadata_id"
                    ],
                "chunk_indexes":
                    indexes,
                "title":
                    expected[
                        "title"
                    ],
            }
        )

    if len(
        selected
    ) != 5:
        raise AssertionError(
            f"Expected 5 selected chunks, got {len(selected)}"
        )

    return selected, {
        "selected_chunk_count":
            len(
                selected
            ),
        "observed":
            observed,
    }


class TupleDelegate:
    """
    Exact tuple-returning delegate used by the control plane.
    """

    def __init__(
        self,
        actions: list[str] | None = None,
    ):
        self.calls = []
        self.actions = list(
            actions
            or []
        )
        self.counter = 0

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.counter += 1

        action = (
            self.actions.pop(0)
            if self.actions
            else "created"
        )

        page_id = (
            "tuple-page-"
            + str(
                self.counter
            )
        )

        result = (
            page_id,
            action,
        )

        self.calls.append(
            {
                "title":
                    str(
                        title
                    ),
                "body":
                    str(
                        body
                    ),
                "parent_id":
                    str(
                        parent_id
                    ),
                "result":
                    result,
            }
        )

        return result


class TuplePublishClient:
    """
    Legacy publish_regulation fake respecting the discovered two-value contract.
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
            "publish-page-"
            + str(
                self.counter
            )
        )

        result = (
            page_id,
            "created",
        )

        self.calls.append(
            {
                "title":
                    str(
                        title
                    ),
                "body":
                    str(
                        body
                    ),
                "parent_id":
                    str(
                        parent_id
                    ),
                "result":
                    result,
            }
        )

        return result


class DirectClientSentinel:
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
            "publish_regulation bypassed the supplied control plane"
        )


def main() -> int:
    print(
        "=" * 120
    )
    print(
        "P1-07C4D1 — CONFLUENCE CREATE/UPDATE RETURN-CONTRACT INTEGRATION ANATOMY"
    )
    print(
        "=" * 120
    )

    # ---------------------------------------------------------------------------------------------
    # 1. Frozen chain
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "1. FROZEN C4D V1 / PATCHED PRODUCT CHAIN"
    )
    print(
        "-" * 120
    )

    hash_rows_pre = {}
    hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative

        actual = (
            digest(
                path
            )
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

    c4c = c4c_gate()
    c4d_v1 = c4d_v1_gate()

    print(
        "C4C V3 guarded patch gate:",
        c4c,
    )
    print(
        "C4D V1 immutable RED gate:",
        c4d_v1,
    )

    frozen_green = (
        hashes_green
        and c4c[
            "green"
        ]
        and c4d_v1[
            "green"
        ]
    )

    if not frozen_green:
        print(
            "P1-07C4D1: ABORT — frozen chain changed."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 2. Import patched production
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "2. CURRENT PRODUCTION API / SOURCE CONTRACT"
    )
    print(
        "-" * 120
    )

    module = importlib.import_module(
        "modules.confluencer"
    )

    client_cls = getattr(
        module,
        "ConfluenceClient",
    )

    control_cls = getattr(
        module,
        "PublicationControlPlane",
    )

    publish_regulation = getattr(
        module,
        "publish_regulation",
    )

    client_create_or_update = getattr(
        client_cls,
        "create_or_update_page",
    )

    print(
        "ConfluenceClient.create_or_update_page signature:",
        list(
            inspect.signature(
                client_create_or_update
            ).parameters
        ),
    )

    print(
        "PublicationControlPlane.create_or_update_page signature:",
        list(
            inspect.signature(
                control_cls.create_or_update_page
            ).parameters
        ),
    )

    print(
        "publish_regulation signature:",
        list(
            inspect.signature(
                publish_regulation
            ).parameters
        ),
    )

    # ---------------------------------------------------------------------------------------------
    # 3. Discover historical real method return contract locally
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "3. HISTORICAL ConfluenceClient RETURN CONTRACT — NO NETWORK"
    )
    print(
        "-" * 120
    )

    local_client = object.__new__(
        client_cls
    )

    local_calls = []

    local_client.get_page_by_title = (
        lambda title, ancestor_id=None: None
    )

    def fake_create_page(
        title,
        body,
        parent_id,
    ):
        local_calls.append(
            {
                "title":
                    title,
                "body":
                    body,
                "parent_id":
                    parent_id,
            }
        )
        return "historical-page-1"

    local_client.create_page = (
        fake_create_page
    )

    historical_result = (
        local_client.create_or_update_page(
            "Historical contract",
            "<p>body</p>",
            "root",
        )
    )

    historical_tuple_contract = (
        isinstance(
            historical_result,
            tuple,
        )
        and len(
            historical_result
        )
        == 2
        and historical_result[
            0
        ]
        == "historical-page-1"
        and isinstance(
            historical_result[
                1
            ],
            str,
        )
        and bool(
            historical_result[
                1
            ]
        )
    )

    discovered_action = (
        historical_result[
            1
        ]
        if historical_tuple_contract
        else None
    )

    print(
        "historical result:",
        historical_result,
    )
    print(
        "historical two-value tuple contract:",
        historical_tuple_contract,
    )
    print(
        "discovered action:",
        discovered_action,
    )

    # ---------------------------------------------------------------------------------------------
    # 4. Legacy publish_regulation with a conforming tuple fake
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "4. LEGACY publish_regulation WITH CONFORMING TUPLE FAKE"
    )
    print(
        "-" * 120
    )

    subset, source_oracle = (
        sealed_aifmd_subset()
    )

    with tempfile.TemporaryDirectory(
        prefix="p1_07c4d1_legacy_publish_"
    ) as td:
        chunk_path = (
            Path(
                td
            )
            / "aifmd_069A_subset_chunked.json"
        )

        chunk_path.write_text(
            json.dumps(
                subset,
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        legacy_client = (
            TuplePublishClient()
        )

        legacy_error = None
        legacy_result = None

        try:
            legacy_result = publish_regulation(
                reg_id="AIFMD_069A_C4D1",
                json_chunked_path=chunk_path,
                client=legacy_client,
                root_page_id="root",
            )

        except Exception as exc:
            legacy_error = repr(
                exc
            )

        legacy_titles = [
            row[
                "title"
            ]
            for row in legacy_client.calls
        ]

        expected_article_titles = {
            row[
                "title"
            ]
            for row in EXPECTED_ARTICLES
        }

        observed_article_titles = (
            set(
                legacy_titles
            )
            & expected_article_titles
        )

        legacy_publish_green = (
            legacy_error is None
            and isinstance(
                legacy_result,
                dict,
            )
            and legacy_result.get(
                "failed"
            )
            == 0
            and len(
                legacy_client.calls
            )
            >= 4
            and observed_article_titles
            == expected_article_titles
        )

        print(
            "legacy error:",
            legacy_error,
        )
        print(
            "legacy result:",
            legacy_result,
        )
        print(
            "legacy call count:",
            len(
                legacy_client.calls
            ),
        )
        print(
            "legacy reached both Article titles:",
            observed_article_titles
            == expected_article_titles,
        )
        print(
            "legacy tuple-fake contract GREEN:",
            legacy_publish_green,
        )

        # -----------------------------------------------------------------------------------------
        # 5. Direct control-plane tuple preservation
        # -----------------------------------------------------------------------------------------

        print()
        print(
            "5. DIRECT PublicationControlPlane TUPLE-PRESERVATION ANATOMY"
        )
        print(
            "-" * 120
        )

        cp_state_path = (
            Path(
                td
            )
            / "cp_state.json"
        )

        tuple_delegate = (
            TupleDelegate(
                actions=[
                    discovered_action
                    or "created"
                ]
            )
        )

        cp = control_cls(
            client=tuple_delegate,
            state_path=cp_state_path,
            max_pages=5,
            max_retries=0,
            dry_run=False,
            sleep_fn=lambda seconds: None,
        )

        direct_cp_result = (
            cp.create_or_update_page(
                "op:tuple-contract",
                "Tuple contract",
                "<p>tuple</p>",
                "root",
            )
        )

        cp_state = state_json(
            cp_state_path
        )

        cp_row = (
            cp_state.get(
                "operations",
                {}
            ).get(
                "op:tuple-contract",
                {}
            )
        )

        delegate_result = (
            tuple_delegate.calls[
                0
            ][
                "result"
            ]
            if tuple_delegate.calls
            else None
        )

        direct_preserves_exact_return = (
            direct_cp_result
            == delegate_result
        )

        state_preserves_page_id = (
            isinstance(
                delegate_result,
                tuple,
            )
            and cp_row.get(
                "page_id"
            )
            == delegate_result[
                0
            ]
        )

        state_preserves_action = (
            isinstance(
                delegate_result,
                tuple,
            )
            and cp_row.get(
                "action"
            )
            == delegate_result[
                1
            ]
        )

        print(
            "delegate result:",
            delegate_result,
        )
        print(
            "control-plane returned:",
            direct_cp_result,
        )
        print(
            "state row:",
            cp_row,
        )
        print(
            "control plane preserves exact tuple:",
            direct_preserves_exact_return,
        )
        print(
            "state preserves page_id component:",
            state_preserves_page_id,
        )
        print(
            "state preserves action component:",
            state_preserves_action,
        )

        # -----------------------------------------------------------------------------------------
        # 6. Restart return-contract preservation
        # -----------------------------------------------------------------------------------------

        print()
        print(
            "6. SUCCESS RESTART RETURN-CONTRACT ANATOMY"
        )
        print(
            "-" * 120
        )

        restart_delegate = (
            TupleDelegate()
        )

        cp_restart = control_cls(
            client=restart_delegate,
            state_path=cp_state_path,
            max_pages=0,
            max_retries=0,
            dry_run=False,
            sleep_fn=lambda seconds: None,
        )

        restart_error = None
        restart_result = None

        try:
            restart_result = (
                cp_restart.create_or_update_page(
                    "op:tuple-contract",
                    "Tuple contract",
                    "<p>tuple</p>",
                    "root",
                )
            )

        except Exception as exc:
            restart_error = repr(
                exc
            )

        restart_preserves_exact_return = (
            restart_error is None
            and restart_result
            == delegate_result
            and restart_delegate.calls
            == []
        )

        print(
            "restart error:",
            restart_error,
        )
        print(
            "restart returned:",
            restart_result,
        )
        print(
            "restart delegate calls:",
            restart_delegate.calls,
        )
        print(
            "restart preserves exact historical return:",
            restart_preserves_exact_return,
        )

        # -----------------------------------------------------------------------------------------
        # 7. publish_regulation through REAL patched control plane with tuple delegate
        # -----------------------------------------------------------------------------------------

        print()
        print(
            "7. publish_regulation + PublicationControlPlane TUPLE CONTRACT"
        )
        print(
            "-" * 120
        )

        integration_state = (
            Path(
                td
            )
            / "integration_state.json"
        )

        integration_delegate = (
            TupleDelegate()
        )

        integration_cp = control_cls(
            client=integration_delegate,
            state_path=integration_state,
            max_pages=20,
            max_retries=0,
            dry_run=False,
            sleep_fn=lambda seconds: None,
        )

        direct_sentinel = (
            DirectClientSentinel()
        )

        integration_error = None
        integration_result = None

        try:
            integration_result = publish_regulation(
                reg_id="AIFMD_069A_C4D1_CP",
                json_chunked_path=chunk_path,
                client=direct_sentinel,
                root_page_id="root",
                control_plane=integration_cp,
            )

        except Exception as exc:
            integration_error = repr(
                exc
            )

        integration_state_payload = (
            state_json(
                integration_state
            )
            if integration_state.exists()
            else None
        )

        integration_reached_articles = (
            any(
                expected[
                    "title"
                ]
                in [
                    row[
                        "title"
                    ]
                    for row in integration_delegate.calls
                ]
                for expected in EXPECTED_ARTICLES
            )
        )

        integration_green = (
            integration_error is None
            and isinstance(
                integration_result,
                dict,
            )
            and integration_result.get(
                "failed"
            )
            == 0
            and direct_sentinel.calls
            == []
            and integration_reached_articles
        )

        print(
            "integration error:",
            integration_error,
        )
        print(
            "integration result:",
            integration_result,
        )
        print(
            "tuple delegate call count:",
            len(
                integration_delegate.calls
            ),
        )
        print(
            "direct sentinel calls:",
            direct_sentinel.calls,
        )
        print(
            "integration reached Article pages:",
            integration_reached_articles,
        )
        print(
            "integration state:",
            integration_state_payload,
        )
        print(
            "publish_regulation control-plane tuple contract GREEN:",
            integration_green,
        )

    # ---------------------------------------------------------------------------------------------
    # 8. Classification
    # ---------------------------------------------------------------------------------------------

    print()
    print(
        "8. DIAGNOSTIC CLASSIFICATION"
    )
    print(
        "-" * 120
    )

    harness_fake_error_confirmed = (
        historical_tuple_contract
        and legacy_publish_green
    )

    product_return_contract_red = (
        historical_tuple_contract
        and legacy_publish_green
        and (
            not direct_preserves_exact_return
            or not state_preserves_page_id
            or not state_preserves_action
            or not restart_preserves_exact_return
            or not integration_green
        )
    )

    if (
        harness_fake_error_confirmed
        and product_return_contract_red
    ):
        classification = (
            "PRODUCT_RETURN_CONTRACT_RED_CONFIRMED"
        )
        status = (
            "RED_DIAGNOSTIC"
        )

    elif (
        harness_fake_error_confirmed
        and direct_preserves_exact_return
        and state_preserves_page_id
        and state_preserves_action
        and restart_preserves_exact_return
        and integration_green
    ):
        classification = (
            "HARNESS_ONLY_RETURN_CONTRACT_FALSE_NEGATIVE"
        )
        status = (
            "GREEN_DIAGNOSTIC"
        )

    else:
        classification = (
            "HARNESS_OR_CONTRACT_ANATOMY_INCONCLUSIVE"
        )
        status = (
            "HARNESS_RED"
        )

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c4c_v3_patch_gate_green":
            c4c[
                "green"
            ],
        "c4d_v1_immutable_red_gate_green":
            c4d_v1[
                "green"
            ],
        "historical_two_value_tuple_contract_discovered":
            historical_tuple_contract,
        "legacy_publish_with_conforming_tuple_fake_green":
            legacy_publish_green,
        "c4d_v1_immediate_fake_contract_error_confirmed":
            harness_fake_error_confirmed,
        "product_return_contract_red_confirmed":
            product_return_contract_red,
        "network_not_used":
            True,
        "no_real_confluence_mutation":
            True,
        "production_not_modified":
            True,
        "stage4_not_invoked":
            True,
        "automatic_restore_not_attempted":
            True,
    }

    for name, passed in checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print(
        "classification:",
        classification,
    )

    # ---------------------------------------------------------------------------------------------
    # 9. Post-run immutability
    # ---------------------------------------------------------------------------------------------

    hash_rows_post = {}
    post_hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative

        actual = (
            digest(
                path
            )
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

    sealed_aifmd_unchanged = (
        digest(
            AIFMD_STAGE4
        )
        == EXPECTED_AIFMD_SHA256
    )

    print(
        "post-run frozen hashes GREEN:",
        post_hashes_green,
    )
    print(
        "sealed AIFMD Stage4 unchanged:",
        sealed_aifmd_unchanged,
    )

    payload = {
        "phase":
            "P1-07C4D1",
        "status":
            status,
        "classification":
            classification,
        "checks":
            checks,
        "frozen_hashes_pre":
            hash_rows_pre,
        "frozen_hashes_post":
            hash_rows_post,
        "c4c_v3_gate":
            c4c,
        "c4d_v1_gate":
            c4d_v1,
        "historical_return_contract": {
            "result":
                historical_result,
            "two_value_tuple":
                historical_tuple_contract,
            "page_id":
                (
                    historical_result[
                        0
                    ]
                    if historical_tuple_contract
                    else None
                ),
            "action":
                discovered_action,
            "local_create_calls":
                local_calls,
        },
        "legacy_publish_tuple_fake": {
            "green":
                legacy_publish_green,
            "error":
                legacy_error,
            "result":
                legacy_result,
            "call_count":
                len(
                    legacy_client.calls
                ),
            "calls":
                legacy_client.calls,
            "source_oracle":
                source_oracle,
        },
        "direct_control_plane_tuple_anatomy": {
            "delegate_result":
                delegate_result,
            "returned_result":
                direct_cp_result,
            "exact_return_preserved":
                direct_preserves_exact_return,
            "state_row":
                cp_row,
            "state_preserves_page_id":
                state_preserves_page_id,
            "state_preserves_action":
                state_preserves_action,
        },
        "restart_tuple_anatomy": {
            "error":
                restart_error,
            "returned_result":
                restart_result,
            "delegate_calls":
                restart_delegate.calls,
            "exact_return_preserved_without_replay":
                restart_preserves_exact_return,
        },
        "publish_regulation_control_plane_integration": {
            "green":
                integration_green,
            "error":
                integration_error,
            "result":
                integration_result,
            "tuple_delegate_calls":
                integration_delegate.calls,
            "direct_sentinel_calls":
                direct_sentinel.calls,
            "reached_articles":
                integration_reached_articles,
            "state":
                integration_state_payload,
        },
        "diagnostic": {
            "c4d_v1_immediate_failure_was_nonconforming_fake":
                harness_fake_error_confirmed,
            "current_control_plane_product_return_contract_red":
                product_return_contract_red,
        },
        "post_run_hashes_green":
            post_hashes_green,
        "sealed_aifmd_stage4_unchanged":
            sealed_aifmd_unchanged,
        "network_used":
            False,
        "real_confluence_mutation_invoked":
            False,
        "production_code_modified":
            False,
        "stage4_invoked":
            False,
        "automatic_restore_attempted":
            False,
    }

    write_evidence(
        payload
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

    if classification == "PRODUCT_RETURN_CONTRACT_RED_CONFIRMED":
        print(
            "P1-07C4D1: PRODUCT RETURN-CONTRACT RED CONFIRMED — the historical "
            "ConfluenceClient contract is a two-value (page_id, action) return "
            "and a conforming legacy fake makes publish_regulation progress "
            "correctly. The current PublicationControlPlane does not preserve "
            "that contract and/or its persistent restart representation. "
            "Preserve production and this diagnostic evidence exactly; do not "
            "restore or patch automatically. The next patch must be narrowly "
            "limited to preserving page_id/action through direct execution and "
            "SUCCESS restart."
        )
        return 1

    if classification == "HARNESS_ONLY_RETURN_CONTRACT_FALSE_NEGATIVE":
        print(
            "P1-07C4D1: GREEN DIAGNOSTIC — C4D V1 integration RED was only a "
            "non-conforming fake-client contract. No product patch justified."
        )
        return 0

    print(
        "P1-07C4D1: HARNESS/CONTRACT ANATOMY INCONCLUSIVE — do not modify "
        "production until the return contract is resolved."
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
