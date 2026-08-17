"""
P1-07C4C V3 — GUARDED CONFLUENCE CONTROL-PLANE PRODUCTION PATCH

This applicator performs the minimal production change frozen by C4A/C4B V2.

It supersedes C4C V2, which aborted safely before candidate/backup/write because
its textual regex assumed an exact publish_regulation signature layout. V3 uses
AST-gated token-aware signature replacement instead.

Allowed changes:
- add PublicationBatchLimitReached;
- add PublicationControlPlane;
- add private control-plane operation-key/client adapter helpers;
- add optional control_plane=None to publish_regulation;
- route publish_regulation's existing local client through the adapter only
  when control_plane is supplied.

Forbidden:
- no changes to grouping/identity/body/metadata functions;
- no changes to existing ConfluenceClient methods;
- no network;
- no Stage4 invocation;
- no automatic restore after a post-write failure.

The applicator is not behavioral GREEN evidence. A distinct C4D harness is
required after patch.
"""

from __future__ import annotations

import ast
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import tokenize
import shutil
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PRODUCTION = ROOT / "modules" / "confluencer.py"
BACKUP = ROOT / "modules" / "confluencer.py.p1_07c4c_v3_pre_patch.bak"

CANDIDATE = (
    ROOT
    / "tests_manual"
    / ".p1_07c4c_v3_confluencer_candidate.py"
)

EVIDENCE_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4c_v3"
    / "guarded_control_plane_patch_evidence.json"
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

EXPECTED_PRE_PATCH_SHA256 = (
    "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        EXPECTED_PRE_PATCH_SHA256,
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json":
        "37d89b6e35cc5a88b9c1866fdb984dc53671a8543400dd43731a7292599d95b9",
    "tests_manual/test_p1_07c4a/confluence_publisher_operational_readiness_audit.json":
        "e68bf33be880191edd223829533dda77d6a54f509cc5dcce9dcd874b25216459",
    "tests_manual/test_p1_07c4b_confluence_control_plane_behavioral_red.py":
        "293c3925ccbcf273433585497369e92ed7ecbdaec1fefc12e8f36001a124a1c7",
    "tests_manual/test_p1_07c4b/confluence_control_plane_behavioral_red.json":
        "c5be443c61d8e02aed57db5def9c40bc8acd9f91af0be1e1cb9ead0d75667746",
    "tests_manual/test_p1_07c4b_v2_clean_confluence_control_plane_behavioral_red.py":
        "6c6cde46b63c8bbce983e8067e5b4ca283f8ed4c0c945e4bce75260af98e5293",
    "tests_manual/test_p1_07c4b_v2/clean_confluence_control_plane_behavioral_red.json":
        "52de8d7e2ae6ca5de096f3393a9af495b700df7fdf3916d99c5f6d82cc94c5d4",
    "tests_manual/apply_p1_07c4c_v2_guarded_confluence_control_plane_patch.py":
        "f56d3e3dd66b3ca62b6d254ffc46456417b5ffff3f4366ce9eb338a0988bd949",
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

CRITICAL_TOP_LEVEL_FUNCTIONS = [
    "_publication_group_key",
    "_page_metadata_rows",
    "_build_article_body",
    "_group_chunks_by_article",
]

CRITICAL_CLIENT_METHODS = [
    "get_page_by_title",
    "create_page",
    "update_page",
    "create_or_update_page",
    "get_root_page_id",
]

CONTROL_PLANE_BLOCK = '\n# =================================================================================================\n# P1-07C4 — bounded / resumable Confluence publication control plane\n# =================================================================================================\n\nimport json as _c4_json\nimport os as _c4_os\nimport tempfile as _c4_tempfile\nfrom hashlib import sha256 as _c4_sha256\nfrom pathlib import Path as _C4Path\n\n\nclass PublicationBatchLimitReached(RuntimeError):\n    """Raised before a new page operation would exceed the configured batch limit."""\n\n\nclass PublicationControlPlane:\n    """Durable control plane around the existing Confluence create/update primitive."""\n\n    _SCHEMA_VERSION = 1\n\n    def __init__(\n        self,\n        client,\n        state_path,\n        max_pages,\n        max_retries=2,\n        dry_run=False,\n        sleep_fn=None,\n    ):\n        import time as _time\n\n        self.client = client\n        self.state_path = _C4Path(state_path)\n        self.max_pages = max_pages\n        self.max_retries = int(max_retries)\n        self.dry_run = bool(dry_run)\n        self.sleep_fn = sleep_fn if sleep_fn is not None else _time.sleep\n\n        if self.max_pages is not None:\n            self.max_pages = int(self.max_pages)\n            if self.max_pages < 0:\n                raise ValueError("max_pages must be >= 0 or None")\n\n        if self.max_retries < 0:\n            raise ValueError("max_retries must be >= 0")\n\n        self._eligible_this_run = 0\n        self._planned = 0\n\n        if self.dry_run:\n            self._state = self._empty_state()\n        else:\n            self._state = self._load_state()\n\n    def _empty_state(self):\n        return {\n            "schema_version": self._SCHEMA_VERSION,\n            "operations": {},\n        }\n\n    def _load_state(self):\n        if not self.state_path.exists():\n            return self._empty_state()\n\n        payload = _c4_json.loads(\n            self.state_path.read_text(encoding="utf-8")\n        )\n\n        if not isinstance(payload, dict):\n            raise ValueError("Publication state must be a JSON object")\n\n        if payload.get("schema_version") != self._SCHEMA_VERSION:\n            raise ValueError(\n                "Unsupported publication state schema_version: "\n                f"{payload.get(\'schema_version\')!r}"\n            )\n\n        operations = payload.get("operations")\n\n        if not isinstance(operations, dict):\n            raise ValueError("Publication state operations must be a JSON object")\n\n        return payload\n\n    def _persist_state(self):\n        if self.dry_run:\n            return\n\n        self.state_path.parent.mkdir(\n            parents=True,\n            exist_ok=True,\n        )\n\n        encoded = (\n            _c4_json.dumps(\n                self._state,\n                ensure_ascii=False,\n                indent=2,\n                sort_keys=True,\n            )\n            + "\\n"\n        ).encode("utf-8")\n\n        fd, temp_name = _c4_tempfile.mkstemp(\n            prefix=self.state_path.name + ".",\n            suffix=".tmp",\n            dir=str(self.state_path.parent),\n        )\n\n        temp_path = _C4Path(temp_name)\n\n        try:\n            with _c4_os.fdopen(fd, "wb") as handle:\n                handle.write(encoded)\n                handle.flush()\n                _c4_os.fsync(handle.fileno())\n\n            _c4_os.replace(\n                temp_path,\n                self.state_path,\n            )\n\n        finally:\n            if temp_path.exists():\n                temp_path.unlink()\n\n    def _synthetic_page_id(self, operation_key):\n        return (\n            "dryrun-"\n            + _c4_sha256(\n                str(operation_key).encode("utf-8")\n            ).hexdigest()[:16]\n        )\n\n    def _http_status(self, exc):\n        response = getattr(\n            exc,\n            "response",\n            None,\n        )\n\n        status = getattr(\n            response,\n            "status_code",\n            None,\n        )\n\n        try:\n            return int(status) if status is not None else None\n        except (TypeError, ValueError):\n            return None\n\n    def _is_retryable(self, exc):\n        status = self._http_status(exc)\n\n        if status is None:\n            return True\n\n        return (\n            status == 429\n            or status >= 500\n        )\n\n    def _retry_delay(self, exc, attempt_number):\n        response = getattr(\n            exc,\n            "response",\n            None,\n        )\n\n        status = self._http_status(exc)\n\n        if status == 429 and response is not None:\n            header = response.headers.get(\n                "Retry-After"\n            )\n\n            if header is not None:\n                try:\n                    delay = float(header)\n                    if delay >= 0:\n                        return delay\n                except (TypeError, ValueError):\n                    pass\n\n        return float(\n            2 ** max(\n                0,\n                int(attempt_number) - 1,\n            )\n        )\n\n    def _reserve_operation(self):\n        if (\n            self.max_pages is not None\n            and self._eligible_this_run >= self.max_pages\n        ):\n            raise PublicationBatchLimitReached(\n                "Configured max_pages batch limit reached "\n                f"({self.max_pages})."\n            )\n\n        self._eligible_this_run += 1\n\n    def create_or_update_page(\n        self,\n        operation_key,\n        title,\n        body,\n        parent_id,\n    ):\n        operation_key = str(operation_key)\n        title = str(title)\n        body = str(body)\n        parent_id = str(parent_id)\n\n        if not operation_key:\n            raise ValueError("operation_key must not be empty")\n\n        if self.dry_run:\n            self._reserve_operation()\n            self._planned += 1\n            return self._synthetic_page_id(\n                operation_key\n            )\n\n        operations = self._state["operations"]\n        existing = operations.get(\n            operation_key\n        )\n\n        if isinstance(existing, dict):\n            status = existing.get("status")\n\n            if status == "SUCCESS":\n                page_id = existing.get(\n                    "page_id"\n                )\n\n                if page_id is None:\n                    raise ValueError(\n                        "SUCCESS publication state is missing page_id "\n                        f"for {operation_key!r}"\n                    )\n\n                return str(page_id)\n\n            if status == "EXHAUSTED":\n                raise RuntimeError(\n                    "Publication operation is already EXHAUSTED and "\n                    f"will not be replayed automatically: {operation_key}"\n                )\n\n        self._reserve_operation()\n\n        if isinstance(existing, dict):\n            row = dict(existing)\n        else:\n            row = {\n                "operation_key": operation_key,\n                "title": title,\n                "parent_id": parent_id,\n                "status": "FAILED",\n                "attempts": 0,\n                "page_id": None,\n                "last_http_status": None,\n                "last_error": None,\n            }\n\n        row["operation_key"] = operation_key\n        row["title"] = title\n        row["parent_id"] = parent_id\n\n        try:\n            attempts_done = int(\n                row.get(\n                    "attempts",\n                    0,\n                )\n                or 0\n            )\n        except (TypeError, ValueError):\n            attempts_done = 0\n\n        max_total_attempts = (\n            1\n            + self.max_retries\n        )\n\n        if attempts_done >= max_total_attempts:\n            row["status"] = "EXHAUSTED"\n            operations[operation_key] = row\n            self._persist_state()\n\n            raise RuntimeError(\n                "Publication operation retry ceiling already exhausted: "\n                f"{operation_key}"\n            )\n\n        while attempts_done < max_total_attempts:\n            attempts_done += 1\n            row["attempts"] = attempts_done\n\n            try:\n                page_id = self.client.create_or_update_page(\n                    title,\n                    body,\n                    parent_id,\n                )\n\n            except Exception as exc:\n                row["status"] = "FAILED"\n                row["page_id"] = None\n                row["last_http_status"] = self._http_status(\n                    exc\n                )\n                row["last_error"] = (\n                    f"{type(exc).__name__}: {exc}"\n                )\n\n                retryable = self._is_retryable(\n                    exc\n                )\n\n                if (\n                    not retryable\n                    or attempts_done >= max_total_attempts\n                ):\n                    row["status"] = "EXHAUSTED"\n\n                operations[operation_key] = row\n                self._persist_state()\n\n                if row["status"] == "EXHAUSTED":\n                    raise\n\n                delay = self._retry_delay(\n                    exc,\n                    attempts_done,\n                )\n\n                self.sleep_fn(\n                    delay\n                )\n\n                continue\n\n            row["status"] = "SUCCESS"\n            row["page_id"] = str(page_id)\n            row["last_error"] = None\n\n            operations[operation_key] = row\n            self._persist_state()\n\n            return str(page_id)\n\n        raise RuntimeError(\n            "Unreachable publication retry state"\n        )\n\n    def summary(self):\n        counts = {\n            "planned": self._planned,\n            "success": 0,\n            "failed": 0,\n            "exhausted": 0,\n            "operations": 0,\n            "eligible_this_run": self._eligible_this_run,\n        }\n\n        operations = (\n            self._state.get("operations")\n            or {}\n        )\n\n        counts["operations"] = len(\n            operations\n        )\n\n        for row in operations.values():\n            if not isinstance(row, dict):\n                continue\n\n            status = row.get("status")\n\n            if status == "SUCCESS":\n                counts["success"] += 1\n            elif status == "FAILED":\n                counts["failed"] += 1\n            elif status == "EXHAUSTED":\n                counts["exhausted"] += 1\n\n        return counts\n\n\ndef _control_plane_operation_key(title, body, parent_id):\n    import html as _html\n    import re as _re\n\n    body_text = str(body)\n\n    match = _re.search(\n        r"<tr>\\s*<th>\\s*id\\s*</th>\\s*<td>(.*?)</td>\\s*</tr>",\n        body_text,\n        flags=_re.IGNORECASE | _re.DOTALL,\n    )\n\n    if match is not None:\n        cell = match.group(1)\n\n        cell = _re.sub(\n            r"<br\\s*/?>",\n            "\\n",\n            cell,\n            flags=_re.IGNORECASE,\n        )\n\n        cell = _re.sub(\n            r"<[^>]+>",\n            "",\n            cell,\n        )\n\n        source_identity = _html.unescape(\n            cell\n        ).strip()\n\n        if source_identity:\n            return (\n                "source:"\n                + source_identity\n            )\n\n    return (\n        "page:"\n        + str(parent_id)\n        + ":"\n        + str(title)\n    )\n\n\nclass _ControlPlaneClientAdapter:\n    def __init__(\n        self,\n        delegate,\n        control_plane,\n    ):\n        self._delegate = delegate\n        self._control_plane = control_plane\n\n    def create_or_update_page(\n        self,\n        title,\n        body,\n        parent_id,\n    ):\n        operation_key = _control_plane_operation_key(\n            title,\n            body,\n            parent_id,\n        )\n\n        return self._control_plane.create_or_update_page(\n            operation_key,\n            title,\n            body,\n            parent_id,\n        )\n\n    def __getattr__(\n        self,\n        name,\n    ):\n        return getattr(\n            self._delegate,\n            name,\n        )\n'


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )


def top_functions(tree: ast.Module):
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def top_classes(tree: ast.Module):
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.ClassDef)
    }


def methods(node: ast.ClassDef):
    return {
        child.name: child
        for child in node.body
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def node_source(source: str, node: ast.AST) -> str:
    return ast.get_source_segment(source, node) or ""


def node_hash(source: str, node: ast.AST) -> str:
    return sha256(node_source(source, node).encode("utf-8")).hexdigest()


def param_names(node) -> list[str]:
    out = [a.arg for a in node.args.posonlyargs]
    out.extend(a.arg for a in node.args.args)
    out.extend(a.arg for a in node.args.kwonlyargs)

    if node.args.vararg is not None:
        out.append("*" + node.args.vararg.arg)

    if node.args.kwarg is not None:
        out.append("**" + node.args.kwarg.arg)

    return out


def critical_hashes(source: str) -> dict[str, str]:
    tree = ast.parse(source)
    functions = top_functions(tree)
    classes = top_classes(tree)

    client = classes.get("ConfluenceClient")

    if client is None:
        raise RuntimeError("ConfluenceClient class not found")

    client_methods = methods(client)
    result = {}

    for name in CRITICAL_TOP_LEVEL_FUNCTIONS:
        node = functions.get(name)

        if node is None:
            raise RuntimeError(f"Critical function missing: {name}")

        result["function:" + name] = node_hash(source, node)

    for name in CRITICAL_CLIENT_METHODS:
        node = client_methods.get(name)

        if node is None:
            raise RuntimeError(
                f"Critical ConfluenceClient method missing: {name}"
            )

        result["ConfluenceClient:" + name] = node_hash(source, node)

    return result


def gate_c3b2_v2() -> bool:
    payload = load_json(C3B2_V2_EVIDENCE)
    checks = payload.get("checks") or {}

    return (
        digest(C3B2_V2_EVIDENCE)
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json"
        ]
        and payload.get("phase") == "P1-07C3B2-V2"
        and payload.get("status") == "GREEN"
        and bool(checks)
        and all(value is True for value in checks.values())
        and payload.get("failures") == []
    )


def gate_c4a() -> bool:
    payload = load_json(C4A_EVIDENCE)

    return (
        digest(C4A_EVIDENCE)
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4a/confluence_publisher_operational_readiness_audit.json"
        ]
        and payload.get("phase") == "P1-07C4A"
        and payload.get("status") == "RED"
        and payload.get("classification")
        == "PRODUCT_OPERATIONAL_READINESS_RED"
        and payload.get("missing_required_capabilities")
        == EXPECTED_C4A_MISSING
    )


def gate_c4b_v1() -> bool:
    payload = load_json(C4B_V1_EVIDENCE)

    return (
        digest(C4B_V1_EVIDENCE)
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4b/confluence_control_plane_behavioral_red.json"
        ]
        and payload.get("phase") == "P1-07C4B"
        and payload.get("status") == "RED"
        and payload.get("classification")
        == "PRODUCT_CONTROL_PLANE_BEHAVIORAL_RED"
    )


def gate_c4b_v2() -> bool:
    payload = load_json(C4B_V2_EVIDENCE)
    support = payload.get("clean_red_support_checks") or {}
    target = payload.get("target_contract_checks") or {}

    return (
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
        and target.get("target_api_complete") is False
        and target.get("behavioral_scenarios_complete") is False
        and target.get(
            "current_product_fails_new_control_plane_contract"
        )
        is True
        and payload.get("product_gap_scenarios")
        == EXPECTED_C4B_SCENARIOS
        and payload.get("network_used") is False
        and payload.get("confluence_mutation_invoked") is False
        and payload.get("production_code_modified") is False
        and payload.get("stage4_invoked") is False
    )


def replace_publish_signature(source: str) -> str:
    """
    Replace only the lexical function signature of top-level
    publish_regulation, regardless of whether the production signature is
    single-line, multi-line, annotated, or formatted with trailing commas.

    The pre-patch AST contract is still checked separately before this helper
    runs, so this is not a broad textual search-and-replace.
    """
    tree = ast.parse(source)
    functions = top_functions(tree)

    publish = functions.get("publish_regulation")

    if publish is None:
        raise RuntimeError("publish_regulation missing")

    if param_names(publish) != [
        "reg_id",
        "json_chunked_path",
        "client",
        "root_page_id",
    ]:
        raise RuntimeError(
            "Unexpected pre-patch publish_regulation signature: "
            f"{param_names(publish)!r}"
        )

    def absolute_offset(position):
        line_no, column = position
        lines = source.splitlines(keepends=True)

        if not (1 <= line_no <= len(lines)):
            raise RuntimeError(
                f"Invalid token source position: {position!r}"
            )

        return (
            sum(len(line) for line in lines[: line_no - 1])
            + column
        )

    tokens = list(
        tokenize.generate_tokens(
            io.StringIO(source).readline
        )
    )

    def_index = None

    for index, token in enumerate(tokens):
        if (
            token.type == tokenize.NAME
            and token.string == "def"
            and token.start
            == (
                publish.lineno,
                publish.col_offset,
            )
        ):
            def_index = index
            break

    if def_index is None:
        raise RuntimeError(
            "Could not locate lexical def token for publish_regulation"
        )

    name_index = None

    for index in range(
        def_index + 1,
        min(
            def_index + 8,
            len(tokens),
        ),
    ):
        token = tokens[index]

        if (
            token.type == tokenize.NAME
            and token.string == "publish_regulation"
        ):
            name_index = index
            break

    if name_index is None:
        raise RuntimeError(
            "Could not locate publish_regulation function-name token"
        )

    paren_depth = 0
    colon_token = None

    for token in tokens[
        name_index + 1 :
    ]:
        if token.type != tokenize.OP:
            continue

        if token.string in (
            "(",
            "[",
            "{",
        ):
            paren_depth += 1
            continue

        if token.string in (
            ")",
            "]",
            "}",
        ):
            paren_depth -= 1

            if paren_depth < 0:
                raise RuntimeError(
                    "Unbalanced tokens while locating publish_regulation signature"
                )

            continue

        if (
            token.string == ":"
            and paren_depth == 0
        ):
            colon_token = token
            break

    if colon_token is None:
        raise RuntimeError(
            "Could not locate lexical colon ending publish_regulation signature"
        )

    def_token = tokens[
        def_index
    ]

    replace_start = absolute_offset(
        def_token.start
    )

    replace_end = absolute_offset(
        colon_token.end
    )

    indentation = (
        " " * publish.col_offset
    )

    replacement = (
        indentation
        + "def publish_regulation("
        + "reg_id, "
        + "json_chunked_path, "
        + "client, "
        + "root_page_id, "
        + "control_plane=None"
        + "):"
    )

    updated = (
        source[:replace_start]
        + replacement
        + source[replace_end:]
    )

    updated_tree = ast.parse(
        updated
    )

    updated_publish = top_functions(
        updated_tree
    ).get(
        "publish_regulation"
    )

    if updated_publish is None:
        raise RuntimeError(
            "publish_regulation missing after token-aware signature rewrite"
        )

    if param_names(updated_publish) != [
        "reg_id",
        "json_chunked_path",
        "client",
        "root_page_id",
        "control_plane",
    ]:
        raise RuntimeError(
            "Token-aware signature rewrite produced unexpected parameters: "
            f"{param_names(updated_publish)!r}"
        )

    return updated


def insert_control_block(source: str) -> str:
    tree = ast.parse(source)
    classes = top_classes(tree)

    client = classes.get("ConfluenceClient")

    if client is None:
        raise RuntimeError("ConfluenceClient class not found")

    lines = source.splitlines(keepends=True)
    insert_index = client.lineno - 1

    lines.insert(
        insert_index,
        CONTROL_PLANE_BLOCK.strip("\n") + "\n\n\n",
    )

    return "".join(lines)


def insert_publish_hook(source: str) -> str:
    tree = ast.parse(source)
    functions = top_functions(tree)

    publish = functions.get("publish_regulation")

    if publish is None:
        raise RuntimeError("publish_regulation missing")

    if param_names(publish) != [
        "reg_id",
        "json_chunked_path",
        "client",
        "root_page_id",
        "control_plane",
    ]:
        raise RuntimeError(
            "Unexpected patched publish_regulation signature: "
            f"{param_names(publish)!r}"
        )

    body = list(publish.body)

    if not body:
        raise RuntimeError("publish_regulation body is empty")

    insert_before = body[0]

    if (
        isinstance(insert_before, ast.Expr)
        and isinstance(insert_before.value, ast.Constant)
        and isinstance(insert_before.value.value, str)
    ):
        if len(body) < 2:
            raise RuntimeError("publish_regulation has only a docstring")

        insert_before = body[1]

    lines = source.splitlines(keepends=True)
    insert_index = insert_before.lineno - 1

    hook = (
        "    if control_plane is not None:\n"
        "        client = _ControlPlaneClientAdapter(\n"
        "            client,\n"
        "            control_plane,\n"
        "        )\n"
        "\n"
    )

    lines.insert(
        insert_index,
        hook,
    )

    return "".join(lines)


def build_candidate(source: str) -> str:
    tree = ast.parse(source)
    functions = top_functions(tree)
    classes = top_classes(tree)

    if "PublicationControlPlane" in classes:
        raise RuntimeError(
            "Pre-patch source already contains PublicationControlPlane"
        )

    if "PublicationBatchLimitReached" in classes:
        raise RuntimeError(
            "Pre-patch source already contains PublicationBatchLimitReached"
        )

    publish = functions.get("publish_regulation")

    if publish is None:
        raise RuntimeError("publish_regulation missing")

    if param_names(publish) != [
        "reg_id",
        "json_chunked_path",
        "client",
        "root_page_id",
    ]:
        raise RuntimeError(
            "Unexpected pre-patch publish_regulation signature: "
            f"{param_names(publish)!r}"
        )

    updated = replace_publish_signature(source)
    updated = insert_control_block(updated)
    updated = insert_publish_hook(updated)

    return updated


def validate_candidate(source: str) -> dict[str, Any]:
    compile(source, str(PRODUCTION), "exec")

    tree = ast.parse(source)
    functions = top_functions(tree)
    classes = top_classes(tree)

    control = classes.get("PublicationControlPlane")
    batch_exc = classes.get("PublicationBatchLimitReached")
    publish = functions.get("publish_regulation")

    checks = {
        "PublicationControlPlane_exists":
            control is not None,
        "PublicationBatchLimitReached_exists":
            batch_exc is not None,
        "init_signature_exact":
            False,
        "write_signature_exact":
            False,
        "summary_exists":
            False,
        "publish_regulation_hook_signature_exact":
            False,
        "publish_hook_present":
            False,
    }

    if control is not None:
        control_methods = methods(control)
        init_node = control_methods.get("__init__")
        write_node = control_methods.get("create_or_update_page")
        summary_node = control_methods.get("summary")

        checks["init_signature_exact"] = (
            init_node is not None
            and param_names(init_node)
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

        checks["write_signature_exact"] = (
            write_node is not None
            and param_names(write_node)
            == [
                "self",
                "operation_key",
                "title",
                "body",
                "parent_id",
            ]
        )

        checks["summary_exists"] = summary_node is not None

    if publish is not None:
        checks["publish_regulation_hook_signature_exact"] = (
            param_names(publish)
            == [
                "reg_id",
                "json_chunked_path",
                "client",
                "root_page_id",
                "control_plane",
            ]
        )

        checks["publish_hook_present"] = (
            "_ControlPlaneClientAdapter"
            in node_source(source, publish)
        )

    return {
        "checks":
            checks,
        "green":
            all(checks.values()),
    }


def atomic_write(path: Path, data: bytes) -> None:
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


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4C V3 — GUARDED CONFLUENCE CONTROL-PLANE PRODUCTION PATCH"
    )
    print("=" * 120)

    print()
    print("1. FROZEN PRE-PATCH / EVIDENCE GATES")
    print("-" * 120)

    hash_rows = {}
    hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(path) if path.is_file() else None
        passed = actual == expected

        hashes_green = hashes_green and passed

        hash_rows[relative] = {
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
        print("  expected:", expected)
        print("  actual:  ", actual)

    gates = {
        "C3B2_V2_final_GREEN":
            gate_c3b2_v2(),
        "C4A_product_RED":
            gate_c4a(),
        "C4B_V1_historical_RED":
            gate_c4b_v1(),
        "C4B_V2_clean_product_RED":
            gate_c4b_v2(),
        "C4C_V2_historical_harness_applicator_frozen":
            (
                digest(
                    ROOT
                    / "tests_manual"
                    / "apply_p1_07c4c_v2_guarded_confluence_control_plane_patch.py"
                )
                == EXPECTED_HASHES[
                    "tests_manual/apply_p1_07c4c_v2_guarded_confluence_control_plane_patch.py"
                ]
            ),
    }

    for name, passed in gates.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    if not (
        hashes_green
        and all(gates.values())
    ):
        print(
            "P1-07C4C V3: ABORT — frozen baseline/evidence gate failed. "
            "Production not modified."
        )
        return 2

    print()
    print("2. PRE-PATCH CRITICAL GREEN-SURFACE SEAL")
    print("-" * 120)

    source = PRODUCTION.read_text(encoding="utf-8")
    pre_sha = digest(PRODUCTION)

    if pre_sha != EXPECTED_PRE_PATCH_SHA256:
        print(
            "P1-07C4C V3: ABORT — production SHA changed."
        )
        return 2

    pre_critical = critical_hashes(source)

    print(
        "pre-patch critical hashes:",
        pre_critical,
    )

    print()
    print("3. BUILD / COMPILE / VALIDATE CANDIDATE BEFORE WRITE")
    print("-" * 120)

    candidate_source = build_candidate(source)
    candidate_bytes = candidate_source.encode("utf-8")
    candidate_sha = sha256(candidate_bytes).hexdigest()

    candidate_contract = validate_candidate(
        candidate_source
    )

    candidate_critical = critical_hashes(
        candidate_source
    )

    critical_unchanged = (
        candidate_critical
        == pre_critical
    )

    print(
        "candidate SHA256:",
        candidate_sha,
    )
    print(
        "candidate contract:",
        candidate_contract,
    )
    print(
        "critical GREEN-surface unchanged:",
        critical_unchanged,
    )

    if not (
        candidate_contract["green"]
        and critical_unchanged
    ):
        print(
            "P1-07C4C V3: ABORT — candidate validation failed. "
            "Production not modified."
        )
        return 2

    CANDIDATE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    CANDIDATE.write_bytes(
        candidate_bytes
    )

    candidate_file_sha = digest(
        CANDIDATE
    )

    if candidate_file_sha != candidate_sha:
        print(
            "P1-07C4C V3: ABORT — candidate file hash mismatch."
        )
        return 2

    print(
        "candidate:",
        CANDIDATE.relative_to(ROOT),
    )

    print()
    print("4. GUARDED BACKUP")
    print("-" * 120)

    if BACKUP.exists():
        backup_sha = digest(BACKUP)

        if backup_sha != EXPECTED_PRE_PATCH_SHA256:
            print(
                "P1-07C4C V3: ABORT — existing backup has unexpected SHA256:",
                backup_sha,
            )
            return 2

        print(
            "existing backup reused:",
            BACKUP.relative_to(ROOT),
        )

    else:
        shutil.copy2(
            PRODUCTION,
            BACKUP,
        )

        backup_sha = digest(
            BACKUP
        )

        if backup_sha != EXPECTED_PRE_PATCH_SHA256:
            print(
                "P1-07C4C V3: ABORT — backup verification failed."
            )
            return 2

        print(
            "backup created:",
            BACKUP.relative_to(ROOT),
        )

    print(
        "backup SHA256:",
        backup_sha,
    )

    print()
    print("5. FINAL PRE-WRITE RECHECK")
    print("-" * 120)

    final_prewrite_sha = digest(
        PRODUCTION
    )

    print(
        "production SHA256 immediately before write:",
        final_prewrite_sha,
    )

    if final_prewrite_sha != EXPECTED_PRE_PATCH_SHA256:
        print(
            "P1-07C4C V3: ABORT — production changed before write."
        )
        return 2

    if not gate_c4b_v2():
        print(
            "P1-07C4C V3: ABORT — C4B V2 clean RED evidence changed."
        )
        return 2

    print()
    print("6. ATOMIC PRODUCTION WRITE")
    print("-" * 120)

    atomic_write(
        PRODUCTION,
        candidate_bytes,
    )

    actual_post_sha = digest(
        PRODUCTION
    )

    print(
        "candidate SHA256:",
        candidate_sha,
    )
    print(
        "production SHA256:",
        actual_post_sha,
    )

    post_hash_exact = (
        actual_post_sha
        == candidate_sha
    )

    print(
        "post-write hash exact:",
        post_hash_exact,
    )

    if not post_hash_exact:
        print(
            "P1-07C4C V3: POSTWRITE RED — production differs from candidate. "
            "NO AUTOMATIC RESTORE attempted."
        )
        return 3

    print()
    print("7. POST-WRITE STATIC SELF-CHECK")
    print("-" * 120)

    production_after = PRODUCTION.read_text(
        encoding="utf-8"
    )

    try:
        post_contract = validate_candidate(
            production_after
        )

        post_critical = critical_hashes(
            production_after
        )

    except Exception as exc:
        print(
            "P1-07C4C V3: POSTWRITE RED — self-check exception:",
            repr(exc),
        )
        print(
            "NO AUTOMATIC RESTORE attempted."
        )
        return 3

    post_critical_unchanged = (
        post_critical
        == pre_critical
    )

    print(
        "post-write contract:",
        post_contract,
    )
    print(
        "post-write critical GREEN-surface unchanged:",
        post_critical_unchanged,
    )

    post_green = (
        post_contract["green"]
        and post_critical_unchanged
    )

    evidence = {
        "phase":
            "P1-07C4C-V3",
        "status":
            (
                "PATCH_APPLIED_GUARDED_GREEN"
                if post_green
                else "POSTWRITE_RED"
            ),
        "classification":
            "GUARDED_CONTROL_PLANE_PRODUCTION_PATCH",
        "pre_patch_sha256":
            EXPECTED_PRE_PATCH_SHA256,
        "candidate_sha256":
            candidate_sha,
        "post_patch_sha256":
            actual_post_sha,
        "backup_path":
            BACKUP.relative_to(ROOT).as_posix(),
        "backup_sha256":
            backup_sha,
        "candidate_path":
            CANDIDATE.relative_to(ROOT).as_posix(),
        "candidate_file_sha256":
            candidate_file_sha,
        "frozen_hash_gates":
            hash_rows,
        "evidence_gates":
            gates,
        "pre_critical_hashes":
            pre_critical,
        "candidate_critical_hashes":
            candidate_critical,
        "post_critical_hashes":
            post_critical,
        "candidate_contract":
            candidate_contract,
        "post_contract":
            post_contract,
        "checks": {
            "candidate_compiles":
                True,
            "candidate_contract_green":
                candidate_contract["green"],
            "candidate_critical_green_surface_unchanged":
                critical_unchanged,
            "backup_exact":
                backup_sha
                == EXPECTED_PRE_PATCH_SHA256,
            "final_prewrite_hash_exact":
                final_prewrite_sha
                == EXPECTED_PRE_PATCH_SHA256,
            "post_write_hash_exact":
                post_hash_exact,
            "post_write_contract_green":
                post_contract["green"],
            "post_write_critical_green_surface_unchanged":
                post_critical_unchanged,
            "network_not_used":
                True,
            "no_confluence_mutation":
                True,
            "stage4_not_invoked":
                True,
            "automatic_restore_not_attempted":
                True,
        },
        "network_used":
            False,
        "confluence_mutation_invoked":
            False,
        "stage4_invoked":
            False,
        "automatic_restore_attempted":
            False,
    }

    write_json(
        EVIDENCE_JSON,
        evidence,
    )

    print(
        "Evidence:",
        EVIDENCE_JSON.relative_to(ROOT),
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
        "Stage4 invoked:",
        False,
    )
    print(
        "Automatic restore attempted:",
        False,
    )

    if not post_green:
        print(
            "P1-07C4C V3: POSTWRITE RED — patch written but post-write guards "
            "failed. Preserve state; NO AUTOMATIC RESTORE."
        )
        return 3

    print(
        "P1-07C4C V3: PATCH APPLIED / GUARDED GREEN — the minimal C4 control "
        "plane is now present in production, while the previously certified "
        "grouping/body/identity functions and existing ConfluenceClient methods "
        "are byte-for-byte source-equivalent. This is not behavioral GREEN. "
        "Freeze the new production/evidence hashes, then use a distinct C4D "
        "behavioral GREEN harness. Do not rerun C4B V1/V2."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
