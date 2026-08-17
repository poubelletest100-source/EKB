"""
P1-07C4A — CONFLUENCE PUBLISHER OPERATIONAL READINESS AUDIT

Purpose
-------
After the first bounded real Confluence write pilot has been independently
closed GREEN, audit the CURRENT production publisher locally before any larger
real publication.

This harness performs NO NETWORK REQUEST and NO PRODUCTION WRITE.

It freezes the final C3B2 V2 seal and inspects modules/confluencer.py as source
code/AST to answer whether the existing publisher already exposes the minimum
operational controls needed for a safe staged rollout:

1. bounded batching / page or document limit;
2. persistent checkpoint/resume state;
3. bounded retry policy;
4. explicit 429/rate-limit handling;
5. persistent manifest mapping source identity to Confluence page identity;
6. create-vs-update idempotence primitive;
7. partial-failure preservation / no implicit rollback;
8. dry-run or non-writing planning mode;
9. explicit publication result/summary surface;
10. ability to resume after process restart without replaying completed work.

This is an AUDIT, not a patch applicator. Missing capabilities are classified
as PRODUCT OPERATIONAL READINESS gaps, not extraction/chunking/content defects.

A RED result is expected to be preserved immutable and should become the
starting point for the C4 patch design. Do not patch production from inside this
harness.
"""

from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

CONFLUENCER = ROOT / "modules" / "confluencer.py"

FINAL_GREEN_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b2_v2"
    / "reconciled_independent_real_post_write_green.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "confluence_publisher_operational_readiness_audit.json"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c3b2_v2_reconciled_independent_real_post_write_green.py":
        "b8be317c3c5e576971b23974f521707e0c32b4257e81d14d57cf985cfe34249b",
    "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json":
        "37d89b6e35cc5a88b9c1866fdb984dc53671a8543400dd43731a7292599d95b9",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}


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


def node_source(source: str, node: ast.AST) -> str:
    return ast.get_source_segment(source, node) or ""


def parameter_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    args = node.args
    names = [a.arg for a in args.posonlyargs]
    names += [a.arg for a in args.args]
    names += [a.arg for a in args.kwonlyargs]
    if args.vararg:
        names.append("*" + args.vararg.arg)
    if args.kwarg:
        names.append("**" + args.kwarg.arg)
    return names


def class_function_nodes(
    tree: ast.Module,
) -> dict[str, dict[str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    out: dict[str, dict[str, ast.FunctionDef | ast.AsyncFunctionDef]] = {}

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            methods = {}
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    methods[child.name] = child
            out[node.name] = methods

    return out


def string_literals(tree: ast.AST) -> list[str]:
    values = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            values.append(node.value)

    return values


def assigned_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
            names.add(node.attr)

    return names


def detect_file_write_calls(tree: ast.AST) -> list[str]:
    hits = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        if isinstance(node.func, ast.Attribute):
            if node.func.attr in {
                "write_text",
                "write_bytes",
                "dump",
            }:
                hits.append(node.func.attr)

        elif isinstance(node.func, ast.Name):
            if node.func.id == "open":
                modes = []

                for arg in node.args[1:2]:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        modes.append(arg.value)

                for kw in node.keywords:
                    if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
                        if isinstance(kw.value.value, str):
                            modes.append(kw.value.value)

                if not modes or any(
                    any(flag in mode for flag in ("w", "a", "x", "+"))
                    for mode in modes
                ):
                    hits.append("open")

    return hits


def source_regex_hits(source: str, patterns: dict[str, str]) -> dict[str, list[str]]:
    result = {}

    for name, pattern in patterns.items():
        matches = re.findall(
            pattern,
            source,
            flags=re.IGNORECASE | re.MULTILINE,
        )
        result[name] = [
            match if isinstance(match, str) else repr(match)
            for match in matches
        ]

    return result


def function_info(
    source: str,
    node: ast.FunctionDef | ast.AsyncFunctionDef | None,
) -> dict[str, Any]:
    if node is None:
        return {
            "present": False,
            "parameters": [],
            "source_sha256": None,
        }

    segment = node_source(source, node)

    return {
        "present":
            True,
        "parameters":
            parameter_names(node),
        "source_sha256":
            sha256(segment.encode("utf-8")).hexdigest(),
    }


def final_green_gate() -> dict[str, Any]:
    if not FINAL_GREEN_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "final C3B2 V2 evidence missing",
        }

    actual_sha = digest(FINAL_GREEN_EVIDENCE)
    payload = load_json(FINAL_GREEN_EVIDENCE)
    checks = payload.get("checks") or {}

    green = (
        actual_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json"
        ]
        and payload.get("phase") == "P1-07C3B2-V2"
        and payload.get("status") == "GREEN"
        and payload.get("classification")
        == "RECONCILED_INDEPENDENT_REAL_POST_WRITE_CONFLUENCE_CERTIFICATION"
        and bool(checks)
        and all(value is True for value in checks.values())
        and payload.get("failures") == []
        and payload.get("confluence_mutation_invoked") is False
        and payload.get("automatic_cleanup_attempted") is False
        and payload.get("production_code_modified") is False
        and payload.get("stage4_invoked") is False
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


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4A — CONFLUENCE PUBLISHER OPERATIONAL READINESS AUDIT"
    )
    print("=" * 120)

    print()
    print("1. FROZEN FINAL-GREEN / PRODUCT BASELINE")
    print("-" * 120)

    hashes_green = True
    hash_rows = {}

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

    final_gate = final_green_gate()

    print(
        "C3B2 V2 final independent GREEN gate:",
        final_gate,
    )

    if not (
        hashes_green
        and final_gate["green"]
    ):
        print(
            "P1-07C4A: ABORT — final certified baseline changed."
        )
        return 2

    print()
    print("2. STATIC PRODUCTION SOURCE INVENTORY")
    print("-" * 120)

    source = CONFLUENCER.read_text(
        encoding="utf-8"
    )

    tree = ast.parse(
        source,
        filename=str(CONFLUENCER),
    )

    classes = class_function_nodes(tree)

    client_methods = classes.get(
        "ConfluenceClient",
        {},
    )

    top_level_functions = {
        node.name:
            node
        for node in tree.body
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        )
    }

    interesting_functions = [
        "publish_regulation",
        "publish_all",
        "run",
    ]

    interesting_client_methods = [
        "get_page_by_title",
        "create_page",
        "update_page",
        "create_or_update_page",
        "get_root_page_id",
    ]

    function_inventory = {
        name:
            function_info(
                source,
                top_level_functions.get(name),
            )
        for name in interesting_functions
    }

    client_inventory = {
        name:
            function_info(
                source,
                client_methods.get(name),
            )
        for name in interesting_client_methods
    }

    print(
        "top-level publisher functions:",
        function_inventory,
    )
    print(
        "ConfluenceClient methods:",
        client_inventory,
    )

    assigned = assigned_names(tree)
    file_write_calls = detect_file_write_calls(tree)

    print()
    print("3. OPERATIONAL CAPABILITY EVIDENCE")
    print("-" * 120)

    public_parameter_pool = set()

    for info in function_inventory.values():
        for param in info["parameters"]:
            public_parameter_pool.add(
                param.lstrip("*").casefold()
            )

    batching_parameter_names = {
        "batch_size",
        "limit",
        "max_pages",
        "max_documents",
        "page_limit",
        "document_limit",
        "max_items",
    }

    resume_parameter_names = {
        "resume",
        "checkpoint",
        "checkpoint_path",
        "state_path",
        "manifest_path",
        "resume_from",
    }

    retry_parameter_names = {
        "retries",
        "retry",
        "max_retries",
        "retry_count",
        "retry_delay",
        "backoff",
    }

    dry_run_parameter_names = {
        "dry_run",
        "dryrun",
        "plan_only",
        "preview",
        "no_write",
    }

    source_hits = source_regex_hits(
        source,
        {
            "checkpoint_terms":
                r"\b(checkpoint|resume|restart|state[_ -]?file)\b",
            "manifest_terms":
                r"\b(manifest|page[_ -]?map|identity[_ -]?map)\b",
            "retry_terms":
                r"\b(retr(?:y|ies)|backoff|max[_ -]?attempts?)\b",
            "rate_limit_terms":
                r"\b(429|rate[_ -]?limit|retry-after)\b",
            "batch_terms":
                r"\b(batch[_ -]?size|max[_ -]?pages?|max[_ -]?documents?|page[_ -]?limit|document[_ -]?limit)\b",
            "dry_run_terms":
                r"\b(dry[_ -]?run|preview|plan[_ -]?only|no[_ -]?write)\b",
            "rollback_terms":
                r"\b(rollback|cleanup|delete[_ -]?on[_ -]?error)\b",
            "result_terms":
                r"\b(result|summary|report|stats|statistics)\b",
        },
    )

    persistent_state_names = {
        name.casefold()
        for name in assigned
        if any(
            token in name.casefold()
            for token in (
                "checkpoint",
                "manifest",
                "resume",
                "state",
                "progress",
            )
        )
    }

    create_update_idempotence = (
        client_inventory[
            "create_or_update_page"
        ]["present"]
        and client_inventory[
            "get_page_by_title"
        ]["present"]
        and client_inventory[
            "create_page"
        ]["present"]
        and client_inventory[
            "update_page"
        ]["present"]
    )

    batching_control = (
        bool(
            public_parameter_pool
            & batching_parameter_names
        )
        or bool(
            source_hits[
                "batch_terms"
            ]
        )
    )

    persistent_checkpoint_resume = (
        (
            bool(
                public_parameter_pool
                & resume_parameter_names
            )
            or bool(
                source_hits[
                    "checkpoint_terms"
                ]
            )
            or bool(
                persistent_state_names
            )
        )
        and bool(file_write_calls)
    )

    bounded_retry_policy = (
        bool(
            public_parameter_pool
            & retry_parameter_names
        )
        or bool(
            source_hits[
                "retry_terms"
            ]
        )
    )

    explicit_rate_limit_handling = bool(
        source_hits[
            "rate_limit_terms"
        ]
    )

    persistent_identity_manifest = (
        bool(
            source_hits[
                "manifest_terms"
            ]
        )
        and bool(file_write_calls)
    )

    dry_run_or_plan_mode = (
        bool(
            public_parameter_pool
            & dry_run_parameter_names
        )
        or bool(
            source_hits[
                "dry_run_terms"
            ]
        )
    )

    no_implicit_rollback = not bool(
        source_hits[
            "rollback_terms"
        ]
    )

    explicit_result_surface = bool(
        source_hits[
            "result_terms"
        ]
    )

    restart_without_replay = (
        persistent_checkpoint_resume
        and persistent_identity_manifest
    )

    capabilities = {
        "bounded_batching_control":
            batching_control,
        "persistent_checkpoint_resume":
            persistent_checkpoint_resume,
        "bounded_retry_policy":
            bounded_retry_policy,
        "explicit_429_rate_limit_handling":
            explicit_rate_limit_handling,
        "persistent_source_to_page_manifest":
            persistent_identity_manifest,
        "create_update_idempotence_primitive":
            create_update_idempotence,
        "no_implicit_rollback_detected":
            no_implicit_rollback,
        "dry_run_or_plan_mode":
            dry_run_or_plan_mode,
        "explicit_publication_result_surface":
            explicit_result_surface,
        "restart_without_replaying_completed_work":
            restart_without_replay,
    }

    for name, value in capabilities.items():
        print(
            f"{name}:",
            value,
        )

    print(
        "public publisher parameters:",
        sorted(public_parameter_pool),
    )
    print(
        "persistent-state-like assigned names:",
        sorted(persistent_state_names),
    )
    print(
        "file-write-related calls detected:",
        file_write_calls,
    )
    print(
        "source evidence hits:",
        source_hits,
    )

    print()
    print("4. C4 SAFE-ROLLOUT READINESS CONTRACT")
    print("-" * 120)

    required = dict(capabilities)

    missing = [
        name
        for name, passed in required.items()
        if not passed
    ]

    for name, passed in required.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'MISSING'}"
        )

    readiness_green = not missing

    classification = (
        "GREEN_OPERATIONAL_READINESS"
        if readiness_green
        else "PRODUCT_OPERATIONAL_READINESS_RED"
    )

    print(
        "missing required capabilities:",
        missing,
    )
    print(
        "classification:",
        classification,
    )

    print()
    print("5. POST-RUN IMMUTABILITY")
    print("-" * 120)

    post_hash_rows = {}
    post_hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(path) if path.is_file() else None
        passed = actual == expected

        post_hashes_green = (
            post_hashes_green
            and passed
        )

        post_hash_rows[
            relative
        ] = {
            "expected": expected,
            "actual": actual,
            "pass": passed,
        }

    print(
        "post-run frozen hashes GREEN:",
        post_hashes_green,
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    payload = {
        "phase":
            "P1-07C4A",
        "status":
            "GREEN"
            if readiness_green
            else "RED",
        "classification":
            classification,
        "frozen_hashes_pre":
            hash_rows,
        "frozen_hashes_post":
            post_hash_rows,
        "final_c3b2_v2_gate":
            final_gate,
        "function_inventory":
            function_inventory,
        "client_inventory":
            client_inventory,
        "public_parameter_pool":
            sorted(public_parameter_pool),
        "persistent_state_names":
            sorted(persistent_state_names),
        "file_write_calls":
            file_write_calls,
        "source_hits":
            source_hits,
        "capabilities":
            capabilities,
        "required_contract":
            required,
        "missing_required_capabilities":
            missing,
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

    if readiness_green:
        print(
            "P1-07C4A: GREEN — the current publisher already exposes every "
            "required safe-rollout capability. Preserve this evidence and "
            "perform a separate bounded behavioral certification before any "
            "larger real write."
        )
        return 0

    print(
        "P1-07C4A: PRODUCT OPERATIONAL READINESS RED — the current publisher "
        "is functionally proven for bounded real page creation, but it does not "
        "yet expose the complete operational control plane required for safe "
        "staged publication. Preserve this RED immutable. Do not bulk-publish. "
        "Use the exact missing-capability list as the contract for the next "
        "guarded production patch."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
