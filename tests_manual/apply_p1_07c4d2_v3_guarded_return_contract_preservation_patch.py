"""
P1-07C4D2 V3 — GUARDED RETURN-CONTRACT PRESERVATION PATCH

Supersedes C4D2 V2, which aborted safely before backup/write because the
candidate replacement duplicated the class indentation on the method's first
line, producing an IndentationError. V3 changes only that applicator mechanics:
the source prefix already retains method.col_offset spaces, so V3 removes those
spaces from the replacement's first line while preserving body indentation.

The product contract and allowed production change remain exactly the same:
ONLY PublicationControlPlane.create_or_update_page may change.
"""


from __future__ import annotations

import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PRODUCTION = ROOT / "modules" / "confluencer.py"
BACKUP = ROOT / "modules" / "confluencer.py.p1_07c4d2_v3_pre_patch.bak"
CANDIDATE = ROOT / "tests_manual" / ".p1_07c4d2_v3_confluencer_candidate.py"
EVIDENCE_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4d2_v3"
    / "guarded_return_contract_patch_evidence.json"
)

C4C_V3_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c4c_v3"
    / "guarded_control_plane_patch_evidence.json"
)
C4D_V1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c4d"
    / "post_patch_control_plane_behavioral_green.json"
)
C4D1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c4d1"
    / "create_update_return_contract_integration_anatomy.json"
)

EXPECTED_PRE_PATCH_SHA256 = (
    "7e44593f65a0cc9d09ded3a4df8e20be68f0023bb12a42a2c141fa886970ae68"
)
EXPECTED_ORIGINAL_PRE_C4_SHA256 = (
    "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        EXPECTED_PRE_PATCH_SHA256,
    "modules/confluencer.py.p1_07c4c_v3_pre_patch.bak":
        EXPECTED_ORIGINAL_PRE_C4_SHA256,
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c4c_v3/guarded_control_plane_patch_evidence.json":
        "c58ace22c1ee0bff4b71acd29f86f57e22424a3b39f88b7b0345f89378cae226",
    "tests_manual/test_p1_07c4d/post_patch_control_plane_behavioral_green.json":
        "7177bfcc32c984586c2091a41f8b4e573d7919fcc2625c81b3b6c950295fe3e5",
    "tests_manual/test_p1_07c4d1_create_update_return_contract_integration_anatomy.py":
        "6ef00a93aeb2071eb11e375898180afe71e0acb92923871a454418ab32739566",
    "tests_manual/test_p1_07c4d1/create_update_return_contract_integration_anatomy.json":
        "0f88603842d182d1d5c16c3e3b985a21300073bd89e6e9edd6139e7bff0b4132",
    "tests_manual/apply_p1_07c4d2_guarded_return_contract_preservation_patch.py":
        "fc1af8b0e512ec0bbefce873898edaa6eca2a18da0190a0a350dfdaca399ced9",
    "tests_manual/test_p1_07c4b_v2/clean_confluence_control_plane_behavioral_red.json":
        "52de8d7e2ae6ca5de096f3393a9af495b700df7fdf3916d99c5f6d82cc94c5d4",
    "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json":
        "37d89b6e35cc5a88b9c1866fdb984dc53671a8543400dd43731a7292599d95b9",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

TARGET_CLASS = "PublicationControlPlane"
TARGET_METHOD = "create_or_update_page"

TARGET_METHOD_SOURCE = r'''    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        operation_key = str(operation_key)
        title = str(title)
        body = str(body)
        parent_id = str(parent_id)

        if not operation_key:
            raise ValueError("operation_key must not be empty")

        if self.dry_run:
            self._reserve_operation()
            self._planned += 1
            return self._synthetic_page_id(
                operation_key
            )

        operations = self._state["operations"]
        existing = operations.get(
            operation_key
        )

        if isinstance(existing, dict):
            status = existing.get("status")

            if status == "SUCCESS":
                page_id = existing.get(
                    "page_id"
                )

                if page_id is None:
                    raise ValueError(
                        "SUCCESS publication state is missing page_id "
                        f"for {operation_key!r}"
                    )

                action = existing.get(
                    "action"
                )

                if action is not None:
                    return (
                        str(page_id),
                        action,
                    )

                return str(page_id)

            if status == "EXHAUSTED":
                raise RuntimeError(
                    "Publication operation is already EXHAUSTED and "
                    f"will not be replayed automatically: {operation_key}"
                )

        self._reserve_operation()

        if isinstance(existing, dict):
            row = dict(existing)
        else:
            row = {
                "operation_key": operation_key,
                "title": title,
                "parent_id": parent_id,
                "status": "FAILED",
                "attempts": 0,
                "page_id": None,
                "action": None,
                "last_http_status": None,
                "last_error": None,
            }

        row["operation_key"] = operation_key
        row["title"] = title
        row["parent_id"] = parent_id

        try:
            attempts_done = int(
                row.get(
                    "attempts",
                    0,
                )
                or 0
            )
        except (TypeError, ValueError):
            attempts_done = 0

        max_total_attempts = (
            1
            + self.max_retries
        )

        if attempts_done >= max_total_attempts:
            row["status"] = "EXHAUSTED"
            operations[operation_key] = row
            self._persist_state()

            raise RuntimeError(
                "Publication operation retry ceiling already exhausted: "
                f"{operation_key}"
            )

        while attempts_done < max_total_attempts:
            attempts_done += 1
            row["attempts"] = attempts_done

            try:
                result = self.client.create_or_update_page(
                    title,
                    body,
                    parent_id,
                )

                if (
                    isinstance(
                        result,
                        tuple,
                    )
                    and len(
                        result
                    )
                    == 2
                ):
                    page_id, action = result
                else:
                    page_id = result
                    action = None

            except Exception as exc:
                row["status"] = "FAILED"
                row["page_id"] = None
                row["action"] = None
                row["last_http_status"] = self._http_status(
                    exc
                )
                row["last_error"] = (
                    f"{type(exc).__name__}: {exc}"
                )

                retryable = self._is_retryable(
                    exc
                )

                if (
                    not retryable
                    or attempts_done >= max_total_attempts
                ):
                    row["status"] = "EXHAUSTED"

                operations[operation_key] = row
                self._persist_state()

                if row["status"] == "EXHAUSTED":
                    raise

                delay = self._retry_delay(
                    exc,
                    attempts_done,
                )

                self.sleep_fn(
                    delay
                )

                continue

            row["status"] = "SUCCESS"
            row["page_id"] = str(page_id)
            row["action"] = action
            row["last_error"] = None

            operations[operation_key] = row
            self._persist_state()

            if action is not None:
                return (
                    str(page_id),
                    action,
                )

            return str(page_id)

        raise RuntimeError(
            "Unreachable publication retry state"
        )
'''


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


def top_functions(tree):
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def top_classes(tree):
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.ClassDef)
    }


def class_methods(node):
    return {
        child.name: child
        for child in node.body
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def node_source(source, node):
    return ast.get_source_segment(source, node) or ""


def node_hash(source, node):
    return sha256(node_source(source, node).encode("utf-8")).hexdigest()


def param_names(node):
    result = [arg.arg for arg in node.args.posonlyargs]
    result.extend(arg.arg for arg in node.args.args)
    result.extend(arg.arg for arg in node.args.kwonlyargs)
    if node.args.vararg is not None:
        result.append("*" + node.args.vararg.arg)
    if node.args.kwarg is not None:
        result.append("**" + node.args.kwarg.arg)
    return result


def target_method_node(source):
    tree = ast.parse(source)
    control = top_classes(tree).get(TARGET_CLASS)
    if control is None:
        raise RuntimeError("PublicationControlPlane class missing")
    method = class_methods(control).get(TARGET_METHOD)
    if method is None:
        raise RuntimeError(
            "PublicationControlPlane.create_or_update_page missing"
        )
    return method


def protected_surface_hashes(source):
    tree = ast.parse(source)
    result = {}

    for name, node in top_functions(tree).items():
        result["function:" + name] = node_hash(source, node)

    for class_name, class_node in top_classes(tree).items():
        for method_name, method_node in class_methods(class_node).items():
            if (
                class_name == TARGET_CLASS
                and method_name == TARGET_METHOD
            ):
                continue
            result[
                class_name + ":" + method_name
            ] = node_hash(source, method_node)

    return result


def absolute_offset(source, line, column):
    lines = source.splitlines(keepends=True)
    return (
        sum(len(item) for item in lines[: line - 1])
        + column
    )


def build_candidate(source):
    method = target_method_node(source)

    if param_names(method) != [
        "self",
        "operation_key",
        "title",
        "body",
        "parent_id",
    ]:
        raise RuntimeError(
            "Unexpected pre-patch target signature: "
            f"{param_names(method)!r}"
        )

    if method.end_lineno is None or method.end_col_offset is None:
        raise RuntimeError("AST end positions unavailable")

    start = absolute_offset(
        source,
        method.lineno,
        method.col_offset,
    )
    end = absolute_offset(
        source,
        method.end_lineno,
        method.end_col_offset,
    )

    required_prefix = " " * method.col_offset

    if not TARGET_METHOD_SOURCE.startswith(
        required_prefix + "def "
    ):
        raise RuntimeError(
            "TARGET_METHOD_SOURCE does not begin with the expected "
            f"{method.col_offset}-space method indentation"
        )

    # source[:start] already retains the class indentation before the lexical
    # `def` token. Remove exactly that indentation from the replacement's
    # FIRST line; the body-line indentation remains unchanged.
    replacement = TARGET_METHOD_SOURCE[
        method.col_offset:
    ]

    updated = (
        source[:start]
        + replacement
        + source[end:]
    )

    compile(
        updated,
        str(PRODUCTION),
        "exec",
    )

    return updated


def validate_candidate(source):
    compile(source, str(PRODUCTION), "exec")
    method = target_method_node(source)
    text = node_source(source, method)

    checks = {
        "signature_exact":
            param_names(method)
            == [
                "self",
                "operation_key",
                "title",
                "body",
                "parent_id",
            ],
        "schema_version_still_1":
            "_SCHEMA_VERSION = 1" in source,
        "tuple_detection_present":
            "tuple" in text and "len(" in text,
        "action_persisted":
            'row["action"] = action' in text,
        "success_restart_action_read":
            '"action"' in text and "existing.get" in text,
        "tuple_return_present":
            "return (" in text
            and "str(page_id)" in text
            and "action" in text,
        "bare_return_preserved":
            "return str(page_id)" in text,
        "failure_clears_action":
            'row["action"] = None' in text,
    }

    return {
        "green": all(checks.values()),
        "checks": checks,
        "target_method_sha256": node_hash(source, method),
    }


def gate_c4c_v3():
    payload = load_json(C4C_V3_EVIDENCE)
    checks = payload.get("checks") or {}
    return (
        digest(C4C_V3_EVIDENCE)
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4c_v3/guarded_control_plane_patch_evidence.json"
        ]
        and payload.get("phase") == "P1-07C4C-V3"
        and payload.get("status") == "PATCH_APPLIED_GUARDED_GREEN"
        and payload.get("post_patch_sha256") == EXPECTED_PRE_PATCH_SHA256
        and bool(checks)
        and all(value is True for value in checks.values())
    )


def gate_c4d_v1():
    payload = load_json(C4D_V1_EVIDENCE)
    scenarios = payload.get("scenario_results") or {}
    return (
        digest(C4D_V1_EVIDENCE)
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4d/post_patch_control_plane_behavioral_green.json"
        ]
        and payload.get("phase") == "P1-07C4D"
        and payload.get("status") == "RED"
        and payload.get("classification")
        == "POST_PATCH_CONTROL_PLANE_BEHAVIORAL_RED"
        and (
            scenarios.get(
                "publish_regulation_routes_through_control_plane"
            ) or {}
        ).get("pass") is False
        and (
            scenarios.get(
                "legacy_vs_control_plane_publish_surface_exact"
            ) or {}
        ).get("pass") is False
    )


def gate_c4d1():
    payload = load_json(C4D1_EVIDENCE)
    checks = payload.get("checks") or {}
    historical = payload.get("historical_return_contract") or {}
    legacy = payload.get("legacy_publish_tuple_fake") or {}
    direct = payload.get("direct_control_plane_tuple_anatomy") or {}
    restart = payload.get("restart_tuple_anatomy") or {}
    integration = (
        payload.get("publish_regulation_control_plane_integration")
        or {}
    )

    return (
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
        and historical.get("two_value_tuple") is True
        and legacy.get("green") is True
        and direct.get("exact_return_preserved") is False
        and direct.get("state_preserves_page_id") is False
        and direct.get("state_preserves_action") is False
        and restart.get(
            "exact_return_preserved_without_replay"
        ) is False
        and integration.get("green") is False
    )


def atomic_write(path, data):
    fd, temp_name = tempfile.mkstemp(
        prefix=path.name + ".",
        suffix=".tmp",
        dir=str(path.parent),
    )
    temp_path = Path(temp_name)

    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def main():
    print("=" * 120)
    print("P1-07C4D2 V3 — GUARDED RETURN-CONTRACT PRESERVATION PATCH")
    print("=" * 120)

    print()
    print("1. FROZEN PRE-PATCH / DIAGNOSTIC EVIDENCE GATES")
    print("-" * 120)

    hash_rows = {}
    hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(path) if path.is_file() else None
        passed = actual == expected
        hashes_green = hashes_green and passed
        hash_rows[relative] = {
            "expected": expected,
            "actual": actual,
            "pass": passed,
        }
        print(f"{relative}: {'PASS' if passed else 'FAIL'}")
        print("  expected:", expected)
        print("  actual:  ", actual)

    gates = {
        "C4C_V3_guarded_patch_GREEN": gate_c4c_v3(),
        "C4D_V1_post_patch_behavioral_RED": gate_c4d_v1(),
        "C4D1_product_return_contract_RED": gate_c4d1(),
        "C4D2_V2_historical_patch_applicator_frozen": (
            digest(
                ROOT
                / "tests_manual"
                / "apply_p1_07c4d2_guarded_return_contract_preservation_patch.py"
            )
            == EXPECTED_HASHES[
                "tests_manual/apply_p1_07c4d2_guarded_return_contract_preservation_patch.py"
            ]
        ),
    }

    for name, passed in gates.items():
        print(f"{name}: {'PASS' if passed else 'FAIL'}")

    if not (hashes_green and all(gates.values())):
        print(
            "P1-07C4D2 V3: ABORT — frozen evidence/baseline gate failed. "
            "Production not modified."
        )
        return 2

    print()
    print("2. PRE-PATCH SINGLE-METHOD CHANGE BOUNDARY")
    print("-" * 120)

    source = PRODUCTION.read_text(encoding="utf-8")
    pre_sha = digest(PRODUCTION)

    if pre_sha != EXPECTED_PRE_PATCH_SHA256:
        print("P1-07C4D2 V3: ABORT — production SHA changed.")
        return 2

    pre_protected = protected_surface_hashes(source)
    pre_target = target_method_node(source)
    pre_target_sha = node_hash(source, pre_target)

    print("pre-patch target method SHA256:", pre_target_sha)
    print("protected surface node count:", len(pre_protected))

    print()
    print("3. BUILD / COMPILE / VALIDATE CANDIDATE BEFORE WRITE")
    print("-" * 120)

    candidate_source = build_candidate(source)
    candidate_bytes = candidate_source.encode("utf-8")
    candidate_sha = sha256(candidate_bytes).hexdigest()
    candidate_contract = validate_candidate(candidate_source)

    candidate_protected = protected_surface_hashes(
        candidate_source
    )
    protected_unchanged = (
        candidate_protected == pre_protected
    )

    candidate_target = target_method_node(candidate_source)
    candidate_target_sha = node_hash(
        candidate_source,
        candidate_target,
    )
    target_changed = candidate_target_sha != pre_target_sha

    print("candidate SHA256:", candidate_sha)
    print(
        "candidate target method SHA256:",
        candidate_target_sha,
    )
    print("target method changed:", target_changed)
    print("candidate contract:", candidate_contract)
    print(
        "all protected functions/methods unchanged:",
        protected_unchanged,
    )

    if not (
        candidate_contract["green"]
        and target_changed
        and protected_unchanged
    ):
        print(
            "P1-07C4D2 V3: ABORT — candidate validation failed. "
            "Production not modified."
        )
        return 2

    CANDIDATE.parent.mkdir(parents=True, exist_ok=True)
    CANDIDATE.write_bytes(candidate_bytes)
    candidate_file_sha = digest(CANDIDATE)

    if candidate_file_sha != candidate_sha:
        print(
            "P1-07C4D2 V3: ABORT — candidate file hash mismatch."
        )
        return 2

    print()
    print("4. GUARDED BACKUP")
    print("-" * 120)

    if BACKUP.exists():
        backup_sha = digest(BACKUP)
        if backup_sha != EXPECTED_PRE_PATCH_SHA256:
            print(
                "P1-07C4D2 V3: ABORT — existing backup has unexpected SHA256:",
                backup_sha,
            )
            return 2
        print(
            "existing backup reused:",
            BACKUP.relative_to(ROOT),
        )
    else:
        shutil.copy2(PRODUCTION, BACKUP)
        backup_sha = digest(BACKUP)
        if backup_sha != EXPECTED_PRE_PATCH_SHA256:
            print(
                "P1-07C4D2 V3: ABORT — backup verification failed."
            )
            return 2
        print(
            "backup created:",
            BACKUP.relative_to(ROOT),
        )

    print("backup SHA256:", backup_sha)

    print()
    print("5. FINAL PRE-WRITE RECHECK")
    print("-" * 120)

    final_prewrite_sha = digest(PRODUCTION)
    print(
        "production SHA256 immediately before write:",
        final_prewrite_sha,
    )

    if final_prewrite_sha != EXPECTED_PRE_PATCH_SHA256:
        print(
            "P1-07C4D2 V3: ABORT — production changed before write."
        )
        return 2

    if not gate_c4d1():
        print(
            "P1-07C4D2 V3: ABORT — C4D1 diagnostic evidence changed "
            "before write."
        )
        return 2

    print()
    print("6. ATOMIC PRODUCTION WRITE")
    print("-" * 120)

    atomic_write(PRODUCTION, candidate_bytes)
    post_sha = digest(PRODUCTION)
    post_hash_exact = post_sha == candidate_sha

    print("candidate SHA256:", candidate_sha)
    print("production SHA256:", post_sha)
    print("post-write hash exact:", post_hash_exact)

    if not post_hash_exact:
        print(
            "P1-07C4D2 V3: POSTWRITE RED — production differs from "
            "validated candidate. NO AUTOMATIC RESTORE attempted."
        )
        return 3

    print()
    print("7. POST-WRITE STATIC / SINGLE-METHOD SELF-CHECK")
    print("-" * 120)

    production_after = PRODUCTION.read_text(encoding="utf-8")

    try:
        post_contract = validate_candidate(production_after)
        post_protected = protected_surface_hashes(
            production_after
        )
        post_target = target_method_node(production_after)
        post_target_sha = node_hash(
            production_after,
            post_target,
        )
    except Exception as exc:
        print(
            "P1-07C4D2 V3: POSTWRITE RED — post-write static check "
            "failed:",
            repr(exc),
        )
        print("NO AUTOMATIC RESTORE attempted.")
        return 3

    post_protected_unchanged = (
        post_protected == pre_protected
    )
    post_target_exact = (
        post_target_sha == candidate_target_sha
    )

    post_green = (
        post_contract["green"]
        and post_protected_unchanged
        and post_target_exact
    )

    print("post-write contract:", post_contract)
    print(
        "protected surface unchanged:",
        post_protected_unchanged,
    )
    print(
        "target method exact candidate:",
        post_target_exact,
    )

    evidence = {
        "phase": "P1-07C4D2-V3",
        "status": (
            "PATCH_APPLIED_GUARDED_GREEN"
            if post_green
            else "POSTWRITE_RED"
        ),
        "classification":
            "GUARDED_RETURN_CONTRACT_PRESERVATION_PATCH",
        "pre_patch_sha256": EXPECTED_PRE_PATCH_SHA256,
        "candidate_sha256": candidate_sha,
        "post_patch_sha256": post_sha,
        "backup_path":
            BACKUP.relative_to(ROOT).as_posix(),
        "backup_sha256": backup_sha,
        "candidate_path":
            CANDIDATE.relative_to(ROOT).as_posix(),
        "candidate_file_sha256": candidate_file_sha,
        "frozen_hash_gates": hash_rows,
        "evidence_gates": gates,
        "allowed_change":
            "PublicationControlPlane.create_or_update_page",
        "pre_target_method_sha256": pre_target_sha,
        "candidate_target_method_sha256":
            candidate_target_sha,
        "post_target_method_sha256": post_target_sha,
        "candidate_contract": candidate_contract,
        "post_contract": post_contract,
        "checks": {
            "candidate_compiles": True,
            "candidate_contract_green":
                candidate_contract["green"],
            "target_method_changed": target_changed,
            "candidate_protected_surface_unchanged":
                protected_unchanged,
            "backup_exact":
                backup_sha == EXPECTED_PRE_PATCH_SHA256,
            "final_prewrite_hash_exact":
                final_prewrite_sha
                == EXPECTED_PRE_PATCH_SHA256,
            "post_write_hash_exact": post_hash_exact,
            "post_write_contract_green":
                post_contract["green"],
            "post_write_protected_surface_unchanged":
                post_protected_unchanged,
            "post_write_target_exact_candidate":
                post_target_exact,
            "network_not_used": True,
            "no_real_confluence_mutation": True,
            "stage4_not_invoked": True,
            "automatic_restore_not_attempted": True,
        },
        "network_used": False,
        "real_confluence_mutation_invoked": False,
        "stage4_invoked": False,
        "automatic_restore_attempted": False,
    }

    write_json(EVIDENCE_JSON, evidence)

    print(
        "Evidence:",
        EVIDENCE_JSON.relative_to(ROOT),
    )
    print("Network used:", False)
    print("Real Confluence mutation invoked:", False)
    print("Stage4 invoked:", False)
    print("Automatic restore attempted:", False)

    if not post_green:
        print(
            "P1-07C4D2 V3: POSTWRITE RED — preserve current "
            "production/evidence; NO AUTOMATIC RESTORE."
        )
        return 3

    print(
        "P1-07C4D2 V3: PATCH APPLIED / GUARDED GREEN — exactly "
        "PublicationControlPlane.create_or_update_page changed. "
        "Bare page_id returns remain bare; historical "
        "(page_id, action) returns are preserved and action is "
        "persisted as an optional schema-v1 field for SUCCESS "
        "restart. Every other top-level function/class method "
        "source hash is unchanged. This is not final behavioral "
        "GREEN; freeze the new production/evidence hashes and run "
        "a distinct post-patch certification."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
