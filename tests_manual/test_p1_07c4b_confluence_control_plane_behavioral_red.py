"""
P1-07C4B — CONFLUENCE CONTROL-PLANE BEHAVIORAL RED CONTRACT

Purpose
-------
Freeze the PRODUCT OPERATIONAL READINESS RED from C4A and convert its exact
seven missing capabilities into an executable behavioral contract BEFORE any
production patch.

This harness is intentionally expected to be RED against the frozen current
modules/confluencer.py.

NO NETWORK.
NO CONFLUENCE MUTATION.
NO PRODUCTION MODIFICATION.
NO STAGE4 INVOCATION.

Frozen C4A missing capabilities
-------------------------------
1. bounded_batching_control
2. persistent_checkpoint_resume
3. bounded_retry_policy
4. explicit_429_rate_limit_handling
5. persistent_source_to_page_manifest
6. dry_run_or_plan_mode
7. restart_without_replaying_completed_work

Already-GREEN production capabilities that must be preserved
------------------------------------------------------------
- create/update idempotence primitive;
- no implicit rollback;
- publication result/stats surface;
- all C2/C3 identity and real-Confluence behavior.

Minimal target API frozen by this RED
-------------------------------------
Production module modules.confluencer must gain:

    class PublicationBatchLimitReached(RuntimeError):
        ...

    class PublicationControlPlane:
        def __init__(
            self,
            client,
            state_path,
            max_pages,
            max_retries=2,
            dry_run=False,
            sleep_fn=None,
        ):
            ...

        def create_or_update_page(
            self,
            operation_key,
            title,
            body,
            parent_id,
        ):
            ...

        def summary(self):
            ...

And existing production function:

    publish_regulation(
        reg_id,
        json_chunked_path,
        client,
        root_page_id,
        control_plane=None,
    )

When control_plane is supplied, ALL page create/update activity from
publish_regulation must route through control_plane.create_or_update_page(...).
The legacy path with control_plane=None must remain behaviorally compatible.

Persistent state contract
-------------------------
JSON file:
    {
      "schema_version": 1,
      "operations": {
        "<operation_key>": {
          "operation_key": "...",
          "title": "...",
          "parent_id": "...",
          "status": "SUCCESS|FAILED|EXHAUSTED",
          "attempts": <int>,
          "page_id": "<id or null>",
          "last_http_status": <int or null>,
          "last_error": "<string or null>"
        }
      }
    }

operation_key is the durable publication identity used by the caller. For legal
Article pages the integration layer must use a key derived from the reconciled
logical page/source identity, not Article_number alone.

Behavioral contract
-------------------
A. DRY RUN
   - zero client create/update calls;
   - deterministic synthetic returned page id usable as a parent by later
     planned operations;
   - no persistent state file written;
   - summary reports planned operations.

B. PAGE BATCH LIMIT
   - max_pages=N permits at most N eligible non-resumed operations;
   - operation N+1 raises PublicationBatchLimitReached BEFORE client call;
   - no hidden fourth/extra write.

C. PERSISTENT SUCCESS + RESTART
   - every SUCCESS is durably written immediately;
   - new PublicationControlPlane using same state file returns stored page_id;
   - SUCCESS operation is not replayed against client.

D. BOUNDED RETRIES
   - total attempts = 1 + max_retries;
   - transient failure followed by success persists attempts correctly;
   - permanently failing operation becomes EXHAUSTED;
   - no attempt beyond ceiling.

E. 429 / Retry-After
   - HTTP 429 is retried within the same bounded ceiling;
   - Retry-After numeric header is honored through injected sleep_fn;
   - no real sleeping is needed in tests.

F. EXHAUSTED PERSISTS
   - EXHAUSTED remains EXHAUSTED across a new process/controller instance;
   - restart does not silently replay it.

G. MANIFEST
   - SUCCESS operation stores operation_key -> page_id durably;
   - state remains valid JSON after partial failure;
   - already successful sibling operation remains SUCCESS.

H. NO ROLLBACK
   - partial failure never triggers delete/rollback.

I. PUBLISH_REGULATION INTEGRATION
   - optional control_plane hook exists;
   - when supplied, direct client create/update path is not used;
   - existing hierarchy/page identity logic remains the source of planned calls.

This RED is immutable evidence. Do NOT rerun it after patch to prove GREEN.
A distinct C4D behavioral GREEN must certify the patched product.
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

CURRENT_CONFLUENCER = ROOT / "modules" / "confluencer.py"

C4A_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4a_confluence_publisher_operational_readiness_audit_v2.py"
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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4b"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "confluence_control_plane_behavioral_red.json"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c4a_confluence_publisher_operational_readiness_audit_v2.py":
        "57f353f78d3f71c5e21ce8cc8706203246cc39fa1ada92274d0d91086cea9965",
    "tests_manual/test_p1_07c4a/confluence_publisher_operational_readiness_audit.json":
        "e68bf33be880191edd223829533dda77d6a54f509cc5dcce9dcd874b25216459",
    "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json":
        "37d89b6e35cc5a88b9c1866fdb984dc53671a8543400dd43731a7292599d95b9",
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


def c4a_gate() -> dict[str, Any]:
    if not C4A_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C4A evidence missing",
        }

    actual_sha = digest(C4A_EVIDENCE)
    payload = load_json(C4A_EVIDENCE)

    green = (
        actual_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4a/confluence_publisher_operational_readiness_audit.json"
        ]
        and payload.get("phase") == "P1-07C4A"
        and payload.get("status") == "RED"
        and payload.get("classification")
        == "PRODUCT_OPERATIONAL_READINESS_RED"
        and payload.get("missing_required_capabilities")
        == EXPECTED_C4A_MISSING
        and payload.get("network_used") is False
        and payload.get("confluence_mutation_invoked") is False
        and payload.get("production_code_modified") is False
        and payload.get("stage4_invoked") is False
    )

    return {
        "green": green,
        "sha256": actual_sha,
        "status": payload.get("status"),
        "classification": payload.get("classification"),
        "missing": payload.get("missing_required_capabilities"),
    }


def c3b2_v2_gate() -> dict[str, Any]:
    if not C3B2_V2_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C3B2 V2 evidence missing",
        }

    actual_sha = digest(C3B2_V2_EVIDENCE)
    payload = load_json(C3B2_V2_EVIDENCE)
    checks = payload.get("checks") or {}

    green = (
        actual_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json"
        ]
        and payload.get("phase") == "P1-07C3B2-V2"
        and payload.get("status") == "GREEN"
        and bool(checks)
        and all(value is True for value in checks.values())
        and payload.get("failures") == []
    )

    return {
        "green": green,
        "sha256": actual_sha,
        "status": payload.get("status"),
    }


def exact_params(callable_obj) -> list[str]:
    return list(
        inspect.signature(callable_obj).parameters
    )


def make_http_error(
    status_code: int,
    retry_after: str | None = None,
):
    """
    Create requests.HTTPError lazily so this harness stays local/no-network.
    """
    import requests

    response = requests.Response()
    response.status_code = status_code
    response.url = "https://local.invalid/fake"

    if retry_after is not None:
        response.headers["Retry-After"] = retry_after

    error = requests.HTTPError(
        f"fake HTTP {status_code}",
        response=response,
    )

    return error


@dataclass
class Outcome:
    kind: str
    value: Any = None


class FakeClient:
    """
    Deterministic local fake for PublicationControlPlane unit behavior.
    """

    def __init__(self, outcomes: list[Outcome] | None = None):
        self.outcomes = list(outcomes or [])
        self.calls: list[dict[str, Any]] = []
        self.delete_calls: list[Any] = []
        self._counter = 0

    def create_or_update_page(
        self,
        title: str,
        body: str,
        parent_id: str,
    ):
        self.calls.append(
            {
                "title": title,
                "body": body,
                "parent_id": parent_id,
            }
        )

        self._counter += 1

        if self.outcomes:
            outcome = self.outcomes.pop(0)

            if outcome.kind == "raise":
                raise outcome.value

            if outcome.kind == "return":
                return outcome.value

        return f"page-{self._counter}"

    def delete_page(self, *args, **kwargs):
        self.delete_calls.append(
            {
                "args": args,
                "kwargs": kwargs,
            }
        )

        raise AssertionError(
            "Rollback/delete must never be called."
        )


class DirectWriteFailClient:
    """
    Used for publish_regulation integration: direct writes are forbidden when
    a control_plane hook is supplied.
    """

    def __init__(self):
        self.direct_write_calls = []

    def create_or_update_page(self, *args, **kwargs):
        self.direct_write_calls.append(
            {
                "args": args,
                "kwargs": kwargs,
            }
        )
        raise AssertionError(
            "publish_regulation bypassed control_plane."
        )


class RecordingControlPlane:
    """
    Minimal integration recorder. It returns deterministic synthetic page IDs so
    hierarchy construction can continue with no network.
    """

    def __init__(self):
        self.calls = []
        self._counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self._counter += 1

        page_id = f"planned-{self._counter}"

        self.calls.append(
            {
                "operation_key": str(operation_key),
                "title": str(title),
                "body": str(body),
                "parent_id": str(parent_id),
                "returned_page_id": page_id,
            }
        )

        return page_id


def read_state(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def operation_row(
    state: dict[str, Any],
    key: str,
) -> dict[str, Any]:
    operations = (
        state.get("operations")
        or {}
    )

    row = operations.get(key)

    if not isinstance(row, dict):
        raise AssertionError(
            f"Missing state operation {key!r}."
        )

    return row


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4B — CONFLUENCE CONTROL-PLANE BEHAVIORAL RED CONTRACT"
    )
    print("=" * 120)

    # ---------------------------------------------------------------------------------------------
    # 1. Frozen pre-patch baseline
    # ---------------------------------------------------------------------------------------------

    print()
    print("1. FROZEN PRE-PATCH / C4A PRODUCT-RED BASELINE")
    print("-" * 120)

    hashes_green = True
    hash_rows = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(path) if path.is_file() else None
        passed = actual == expected

        hashes_green = (
            hashes_green
            and passed
        )

        hash_rows[relative] = {
            "expected": expected,
            "actual": actual,
            "pass": passed,
        }

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print("  expected:", expected)
        print("  actual:  ", actual)

    c4a = c4a_gate()
    c3b2 = c3b2_v2_gate()

    print("C4A RED gate:", c4a)
    print("C3B2 V2 final GREEN gate:", c3b2)

    if not (
        hashes_green
        and c4a["green"]
        and c3b2["green"]
    ):
        print(
            "P1-07C4B: ABORT — frozen pre-patch evidence changed."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 2. Import frozen product and discover target API
    # ---------------------------------------------------------------------------------------------

    print()
    print("2. TARGET CONTROL-PLANE API DISCOVERY")
    print("-" * 120)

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

    api_checks = {
        "PublicationControlPlane_exists":
            inspect.isclass(control_cls),
        "PublicationBatchLimitReached_exists":
            inspect.isclass(batch_exc),
        "publish_regulation_exists":
            callable(publish_regulation),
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

    observed_signatures = {}

    if inspect.isclass(control_cls):
        observed_signatures[
            "PublicationControlPlane.__init__"
        ] = exact_params(
            control_cls.__init__
        )

        api_checks[
            "control_plane_init_signature_exact"
        ] = (
            observed_signatures[
                "PublicationControlPlane.__init__"
            ]
            == TARGET_INIT_PARAMS
        )

        method = getattr(
            control_cls,
            "create_or_update_page",
            None,
        )

        api_checks[
            "control_plane_write_method_exists"
        ] = callable(method)

        if callable(method):
            observed_signatures[
                "PublicationControlPlane.create_or_update_page"
            ] = exact_params(method)

            api_checks[
                "control_plane_write_signature_exact"
            ] = (
                observed_signatures[
                    "PublicationControlPlane.create_or_update_page"
                ]
                == TARGET_WRITE_PARAMS
            )

        summary_method = getattr(
            control_cls,
            "summary",
            None,
        )

        api_checks[
            "control_plane_summary_exists"
        ] = callable(summary_method)

    if callable(publish_regulation):
        observed_signatures[
            "publish_regulation"
        ] = exact_params(
            publish_regulation
        )

        api_checks[
            "publish_regulation_control_plane_hook"
        ] = (
            "control_plane"
            in observed_signatures[
                "publish_regulation"
            ]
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

    api_green = all(
        api_checks.values()
    )

    # ---------------------------------------------------------------------------------------------
    # 3. Behavioral scenarios
    # ---------------------------------------------------------------------------------------------

    print()
    print("3. BEHAVIORAL CONTRACT SCENARIOS")
    print("-" * 120)

    scenario_results: dict[str, dict[str, Any]] = {}

    def record(
        name: str,
        passed: bool,
        details: Any,
    ) -> None:
        scenario_results[name] = {
            "pass": passed,
            "details": details,
        }

        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  details:",
            details,
        )

    if not api_green:
        reason = {
            "reason":
                "TARGET_API_MISSING_OR_SIGNATURE_MISMATCH",
            "api_checks":
                api_checks,
        }

        for scenario_name in [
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
        ]:
            record(
                scenario_name,
                False,
                reason,
            )

    else:
        # -----------------------------------------------------------------------------------------
        # Scenario A — dry run
        # -----------------------------------------------------------------------------------------

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4b_dryrun_"
        ) as td:
            state_path = Path(td) / "state.json"
            fake = FakeClient()

            cp = control_cls(
                client=fake,
                state_path=state_path,
                max_pages=2,
                max_retries=2,
                dry_run=True,
                sleep_fn=lambda seconds: None,
            )

            first = cp.create_or_update_page(
                operation_key="op:A",
                title="A",
                body="<p>A</p>",
                parent_id="root",
            )

            second = cp.create_or_update_page(
                operation_key="op:B",
                title="B",
                body="<p>B</p>",
                parent_id=first,
            )

            summary = cp.summary()

            passed = (
                fake.calls == []
                and not state_path.exists()
                and isinstance(first, str)
                and bool(first)
                and isinstance(second, str)
                and bool(second)
                and first != second
                and isinstance(summary, dict)
                and int(
                    summary.get("planned", -1)
                ) == 2
            )

            record(
                "dry_run_zero_writes",
                passed,
                {
                    "client_calls":
                        fake.calls,
                    "state_exists":
                        state_path.exists(),
                    "returned_ids":
                        [first, second],
                    "summary":
                        summary,
                },
            )

        # -----------------------------------------------------------------------------------------
        # Scenario B — bounded max_pages
        # -----------------------------------------------------------------------------------------

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4b_limit_"
        ) as td:
            state_path = Path(td) / "state.json"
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
                limit_error = repr(exc)

            state = read_state(state_path)

            passed = (
                limit_raised
                and len(fake.calls) == 2
                and first
                and second
                and operation_row(
                    state,
                    "op:1",
                ).get("status") == "SUCCESS"
                and operation_row(
                    state,
                    "op:2",
                ).get("status") == "SUCCESS"
                and "op:3"
                not in (
                    state.get("operations")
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
                        len(fake.calls),
                    "state":
                        state,
                },
            )

        # -----------------------------------------------------------------------------------------
        # Scenario C — restart skips SUCCESS
        # -----------------------------------------------------------------------------------------

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4b_resume_"
        ) as td:
            state_path = Path(td) / "state.json"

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
                max_pages=10,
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

            second_fake = FakeClient()

            cp2 = control_cls(
                client=second_fake,
                state_path=state_path,
                max_pages=10,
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

            state = read_state(state_path)

            passed = (
                first_result == "real-page-101"
                and resumed_result == "real-page-101"
                and len(first_fake.calls) == 1
                and len(second_fake.calls) == 0
                and operation_row(
                    state,
                    "article:source-A",
                ).get("status") == "SUCCESS"
                and operation_row(
                    state,
                    "article:source-A",
                ).get("page_id") == "real-page-101"
                and int(
                    operation_row(
                        state,
                        "article:source-A",
                    ).get(
                        "attempts",
                        -1,
                    )
                ) == 1
            )

            record(
                "persistent_success_restart_skip",
                passed,
                {
                    "first_result":
                        first_result,
                    "resumed_result":
                        resumed_result,
                    "first_client_calls":
                        len(first_fake.calls),
                    "restart_client_calls":
                        len(second_fake.calls),
                    "state":
                        state,
                },
            )

        # -----------------------------------------------------------------------------------------
        # Scenario D — transient then SUCCESS under bounded retry
        # -----------------------------------------------------------------------------------------

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4b_retry_"
        ) as td:
            state_path = Path(td) / "state.json"

            transient = make_http_error(
                503
            )

            fake = FakeClient(
                [
                    Outcome(
                        "raise",
                        transient,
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
                max_pages=10,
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

            state = read_state(state_path)
            row = operation_row(
                state,
                "op:retry",
            )

            passed = (
                result == "page-after-retry"
                and len(fake.calls) == 2
                and row.get("status") == "SUCCESS"
                and int(
                    row.get(
                        "attempts",
                        -1,
                    )
                ) == 2
                and row.get("page_id")
                == "page-after-retry"
            )

            record(
                "bounded_retry_success_after_transient",
                passed,
                {
                    "result":
                        result,
                    "client_call_count":
                        len(fake.calls),
                    "sleeps":
                        sleeps,
                    "state_row":
                        row,
                },
            )

        # -----------------------------------------------------------------------------------------
        # Scenario E — HTTP 429 + Retry-After
        # -----------------------------------------------------------------------------------------

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4b_429_"
        ) as td:
            state_path = Path(td) / "state.json"

            rate_error = make_http_error(
                429,
                retry_after="2",
            )

            fake = FakeClient(
                [
                    Outcome(
                        "raise",
                        rate_error,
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
                max_pages=10,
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

            state = read_state(state_path)
            row = operation_row(
                state,
                "op:429",
            )

            retry_after_honored = (
                len(sleeps) == 1
                and float(
                    sleeps[0]
                ) == 2.0
            )

            passed = (
                result == "page-after-429"
                and len(fake.calls) == 2
                and retry_after_honored
                and row.get("status") == "SUCCESS"
                and int(
                    row.get(
                        "attempts",
                        -1,
                    )
                ) == 2
                and int(
                    row.get(
                        "last_http_status",
                        0,
                    )
                    or 0
                ) in {
                    0,
                    200,
                    429,
                }
            )

            record(
                "429_retry_after_honored",
                passed,
                {
                    "result":
                        result,
                    "client_call_count":
                        len(fake.calls),
                    "sleeps":
                        sleeps,
                    "state_row":
                        row,
                },
            )

        # -----------------------------------------------------------------------------------------
        # Scenario F — exhausted persists and restart does not replay
        # -----------------------------------------------------------------------------------------

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4b_exhausted_"
        ) as td:
            state_path = Path(td) / "state.json"

            fake1 = FakeClient(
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
                max_pages=10,
                max_retries=1,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            first_error = None

            try:
                cp1.create_or_update_page(
                    "op:dead",
                    "Dead",
                    "<p>dead</p>",
                    "root",
                )
            except Exception as exc:
                first_error = repr(exc)

            first_state = read_state(
                state_path
            )

            row1 = operation_row(
                first_state,
                "op:dead",
            )

            fake2 = FakeClient()

            cp2 = control_cls(
                client=fake2,
                state_path=state_path,
                max_pages=10,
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
                restart_error = repr(exc)

            second_state = read_state(
                state_path
            )

            row2 = operation_row(
                second_state,
                "op:dead",
            )

            passed = (
                first_error is not None
                and len(fake1.calls) == 2
                and row1.get("status")
                == "EXHAUSTED"
                and int(
                    row1.get(
                        "attempts",
                        -1,
                    )
                ) == 2
                and len(fake2.calls) == 0
                and row2.get("status")
                == "EXHAUSTED"
                and int(
                    row2.get(
                        "attempts",
                        -1,
                    )
                ) == 2
            )

            record(
                "exhausted_persists_no_restart_replay",
                passed,
                {
                    "first_error":
                        first_error,
                    "restart_error":
                        restart_error,
                    "initial_calls":
                        len(fake1.calls),
                    "restart_calls":
                        len(fake2.calls),
                    "state_before_restart":
                        row1,
                    "state_after_restart":
                        row2,
                },
            )

        # -----------------------------------------------------------------------------------------
        # Scenario G/H — manifest + partial failure preservation + no rollback
        # -----------------------------------------------------------------------------------------

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4b_partial_"
        ) as td:
            state_path = Path(td) / "state.json"

            fake = FakeClient(
                [
                    Outcome(
                        "return",
                        "page-good",
                    ),
                    Outcome(
                        "raise",
                        make_http_error(503),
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
                bad_error = repr(exc)

            state = read_state(
                state_path
            )

            good_row = operation_row(
                state,
                "article:GOOD",
            )

            bad_row = operation_row(
                state,
                "article:BAD",
            )

            manifest_passed = (
                int(
                    state.get(
                        "schema_version",
                        -1,
                    )
                ) == 1
                and good_row.get("operation_key")
                == "article:GOOD"
                and good_row.get("status")
                == "SUCCESS"
                and good_row.get("page_id")
                == "page-good"
            )

            partial_passed = (
                good == "page-good"
                and bad_error is not None
                and good_row.get("status")
                == "SUCCESS"
                and bad_row.get("status")
                in {
                    "FAILED",
                    "EXHAUSTED",
                }
                and state_path.is_file()
            )

            rollback_passed = (
                fake.delete_calls == []
            )

            record(
                "persistent_manifest_operation_to_page",
                manifest_passed,
                {
                    "state":
                        state,
                },
            )

            record(
                "partial_failure_preserves_success",
                partial_passed,
                {
                    "bad_error":
                        bad_error,
                    "state":
                        state,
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

        # -----------------------------------------------------------------------------------------
        # Scenario I — publish_regulation integration hook
        # -----------------------------------------------------------------------------------------

        direct_client = DirectWriteFailClient()
        recording_cp = RecordingControlPlane()

        integration_passed = False
        integration_error = None
        integration_details = {}

        try:
            # Use a tiny synthetic Stage4-like payload sufficient for the current
            # publisher's normal grouping path. The target patch must preserve
            # existing content/hierarchy behavior; this scenario only certifies
            # routing through the supplied control plane.
            with tempfile.TemporaryDirectory(
                prefix="p1_07c4b_integration_"
            ) as td:
                chunked_path = Path(td) / "synthetic_chunked.json"

                payload = [
                    {
                        "text":
                            "## Article 1 : Synthetic\nLegal text.",
                        "metadata": {
                            "id":
                                "synthetic.xml > SYN > Article 1 > 001",
                            "content_type":
                                "article",
                            "Article_number":
                                "001",
                            "Article_Title":
                                "Article 1 : Synthetic",
                            "level1":
                                "TITLE I SYNTHETIC",
                            "celex":
                                "SYN",
                            "chunk_index":
                                0,
                            "chunk_total":
                                1,
                        },
                    }
                ]

                chunked_path.write_text(
                    json.dumps(
                        payload,
                        ensure_ascii=False,
                        indent=2,
                    ),
                    encoding="utf-8",
                )

                result = publish_regulation(
                    reg_id="SYN",
                    json_chunked_path=chunked_path,
                    client=direct_client,
                    root_page_id="root",
                    control_plane=recording_cp,
                )

                operation_keys = [
                    row["operation_key"]
                    for row in recording_cp.calls
                ]

                integration_passed = (
                    len(recording_cp.calls) >= 3
                    and direct_client.direct_write_calls == []
                    and all(
                        key
                        for key in operation_keys
                    )
                    and len(
                        set(operation_keys)
                    ) == len(operation_keys)
                    and any(
                        "synthetic.xml > SYN > Article 1 > 001"
                        in key
                        for key in operation_keys
                    )
                )

                integration_details = {
                    "result":
                        result,
                    "control_plane_calls":
                        recording_cp.calls,
                    "direct_client_calls":
                        direct_client.direct_write_calls,
                    "operation_keys":
                        operation_keys,
                }

        except Exception as exc:
            integration_error = repr(exc)
            integration_details = {
                "error":
                    integration_error,
                "control_plane_calls":
                    recording_cp.calls,
                "direct_client_calls":
                    direct_client.direct_write_calls,
            }

        record(
            "publish_regulation_routes_through_control_plane",
            integration_passed,
            integration_details,
        )

    # ---------------------------------------------------------------------------------------------
    # 4. Result classification
    # ---------------------------------------------------------------------------------------------

    print()
    print("4. RESULT")
    print("-" * 120)

    scenario_green = all(
        row["pass"]
        for row in scenario_results.values()
    )

    target_contract_green = (
        api_green
        and scenario_green
    )

    # Against the frozen pre-patch product this MUST be RED. If it unexpectedly
    # passes, the frozen product no longer matches the C4A premise.
    expected_product_red = (
        not target_contract_green
    )

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c4a_product_red_exact":
            c4a["green"],
        "c3b2_v2_final_green_exact":
            c3b2["green"],
        "target_api_complete":
            api_green,
        "behavioral_scenarios_complete":
            scenario_green,
        "current_product_fails_new_control_plane_contract":
            expected_product_red,
        "network_used":
            False,
        "confluence_mutation_invoked":
            False,
        "production_code_modified":
            False,
        "stage4_invoked":
            False,
    }

    for name, passed in checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    product_gap_scenarios = [
        name
        for name, row in scenario_results.items()
        if not row["pass"]
    ]

    payload = {
        "phase":
            "P1-07C4B",
        "status":
            "RED"
            if expected_product_red
            else "UNEXPECTED_GREEN",
        "classification":
            "PRODUCT_CONTROL_PLANE_BEHAVIORAL_RED"
            if expected_product_red
            else "HARNESS_ASSUMPTION_INVALID_CURRENT_PRODUCT_ALREADY_GREEN",
        "checks":
            checks,
        "frozen_hashes":
            hash_rows,
        "c4a_gate":
            c4a,
        "c3b2_v2_gate":
            c3b2,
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

    if expected_product_red:
        print(
            "P1-07C4B: PRODUCT CONTROL-PLANE BEHAVIORAL RED — the frozen "
            "current publisher does not satisfy the new operational control-plane "
            "contract. Preserve this RED immutable. The next production patch "
            "must add only the frozen PublicationControlPlane contract and the "
            "publish_regulation control_plane hook while preserving all previously "
            "GREEN identity/content/Confluence behavior. Do not rerun C4B after "
            "patch; use a distinct behavioral GREEN harness."
        )
        return 1

    print(
        "P1-07C4B: UNEXPECTED GREEN — the frozen product already satisfies "
        "the target control-plane behavior, contradicting C4A. Treat as a "
        "HARNESS/FORENSIC inconsistency and do not patch."
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
