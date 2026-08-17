"""
P1-07C4F-D9-D3-V2 — GUARDED CONFLUENCE <=255 VISIBLE-TITLE CAP PATCH

Authorized change:
    modules.confluencer._confluence_visible_title()

Target:
- normalize CR/LF exactly as today;
- keep " — <reg_id>" suffix exact;
- preserve all titles already <=255 byte-for-byte;
- for overlength titles, truncate only the human base and insert "…" before
  the unchanged full suffix;
- max visible title length = 255.

Guardrails:
- exact frozen D9-D1 / D9-D2 / historical D9 hashes;
- exact production pre-patch SHA;
- exact current helper AST-source SHA;
- PublicationControlPlane.create_or_update_page SHA unchanged;
- no HTTP;
- full 256-doc / 5910-op current-vs-candidate audit before write;
- exactly 80 title changes and 5830 unchanged;
- operation keys / parents / bodies / per-document results unchanged;\n- current and candidate use the SAME synthetic root_page_id oracle;
- zero exact and NFC+casefold candidate collisions;
- atomic write with exact prepatch backup;
- no automatic rollback after a post-write failure.

This applicator is NOT the independent post-patch behavioral GREEN.
"""

from __future__ import annotations

import ast
from collections import defaultdict
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from typing import Any
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
BACKUP = ROOT / "modules" / "confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak"
CANDIDATE = ROOT / "tests_manual" / ".p1_07c4f_d9_d3_v2_confluencer_candidate.py"

C4F_STATE = ROOT / "tests_manual" / "test_p1_07c4f" / "real_publication_state.json"
C4F_STATE_D9_BACKUP = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json.p1_07c4f_d9_pre_recovery.bak"
)

STAGE4_ROOT = ROOT / "tests_manual" / "test_p1_07c1c" / "stage4_worktree"
STAGE4_SUMS = ROOT / "tests_manual" / "test_p1_07c1c" / "STAGE4_CHUNKED_SHA256SUMS.txt"

D9_D1_HARNESS = (
    ROOT / "tests_manual" / "test_p1_07c4f_d9_d1_local_title_length_root_cause_and_255_cap_strategy_audit.py"
)
D9_D1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c4f_d9_d1" / "local_title_length_root_cause_and_255_cap_strategy_audit.json"
)
D9_D2_HARNESS = (
    ROOT / "tests_manual" / "test_p1_07c4f_d9_d2_distinct_clean_product_confluence_255_title_contract_red.py"
)
D9_D2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c4f_d9_d2" / "distinct_clean_product_confluence_255_title_contract_red.json"
)

D9_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9"
    / "runs"
    / "20260817T014745.255280Z_guarded_real_partial_c4f_recovery.json"
)
D9_JOURNAL = ROOT / "tests_manual" / "test_p1_07c4f_d9" / "real_recovery_journal.json"

D9_D3_V1_HARNESS = (
    ROOT / "tests_manual" / "apply_p1_07c4f_d9_d3_guarded_confluence_255_visible_title_cap_patch.py"
)
D9_D3_V1_CANDIDATE = (
    ROOT / "tests_manual" / ".p1_07c4f_d9_d3_confluencer_candidate.py"
)
D9_D3_V1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c4f_d9_d3" / "guarded_confluence_255_title_cap_patch_evidence.json"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c4f_d9_d3_v2"
EVIDENCE_JSON = OUTPUT_DIR / "guarded_confluence_255_title_cap_patch_v2_evidence.json"

EXPECTED_PREPATCH_SHA256 = "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952"
EXPECTED_POSTPATCH_SHA256 = "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821"
EXPECTED_CURRENT_HELPER_SHA256 = "3b8027484dd19af6d60a0a2a74ae4ce621a9390418e091b068d31460c732362c"
EXPECTED_CANDIDATE_HELPER_SHA256 = "85eb6b19b009656893bb585c475fa68a38ea66752fa7fde255fa5fd24aff7184"
EXPECTED_CP_METHOD_SHA256 = "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"

EXPECTED_HASHES = {
    D9_D1_HARNESS: "f5810993ee601c501b552b26c3d89dbb1d7407e543fbcb2baa45135c44ea45ac",
    D9_D1_EVIDENCE: "516a7cabe72b7570baeed01b936cd031074e1a0b4dbbc34cd37ccc987a0f7f83",
    D9_D2_HARNESS: "5819fcd03e79159d47b213f35308a32635cb7e3dfd9c20e02d1ff28d77acfd4f",
    D9_D2_EVIDENCE: "27907d641c1d654b5a27ff5fd1ede54fa7d017d63ebc3e9c62b3afae4f93b597",
    D9_EVIDENCE: "d77b0994aa01cf1dc0365d9c2f468521a467be2b4bfe0e65293430aa2a3d958b",
    D9_JOURNAL: "3393e3c1c1e66a992ef425b101c6291b6bcba4c4d252c56c1fd14158dc017437",
    D9_D3_V1_HARNESS: "4f1f2f718c37ef0c5e6e0f125caf426b5fb2059a8a8b90106618caad999e02a9",
    D9_D3_V1_CANDIDATE: "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    D9_D3_V1_EVIDENCE: "a246a48973125f3d3b4bd992f8777d9ae5736956da015faebffd6048b8363ee6",
    C4F_STATE: "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    C4F_STATE_D9_BACKUP: "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    STAGE4_SUMS: "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_DOCS = 256
EXPECTED_OPS = 5910
EXPECTED_CHANGED = 80
EXPECTED_UNCHANGED = 5830
EXPECTED_CURRENT_MAX = 262
MAX_TITLE = 255

NEW_HELPER = """def _confluence_visible_title(
    title,
    reg_id,
):
    # Return the space-unique human-visible Confluence page title.
    base_title = (
        str(title)
        .replace("\\r\\n", " ")
        .replace("\\r", " ")
        .replace("\\n", " ")
    )
    reg_id = str(reg_id)

    if not reg_id:
        raise ValueError(
            "reg_id must not be empty when rendering a Confluence page title"
        )

    suffix = " — " + reg_id
    visible_title = base_title + suffix

    if len(visible_title) <= 255:
        return visible_title

    room = 255 - len(suffix) - 1

    if room <= 0:
        raise ValueError(
            "reg_id is too long to render a bounded Confluence page title"
        )

    return base_title[:room].rstrip() + "…" + suffix"""


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    if path.exists():
        raise RuntimeError("Refusing to overwrite immutable D9-D3-V2 evidence")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )


def atomic_write(path: Path, data: bytes) -> None:
    fd, temp_name = tempfile.mkstemp(
        prefix=path.name + ".",
        suffix=".tmp",
        dir=str(path.parent),
    )
    temp = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def top_functions(tree):
    return {
        n.name: n
        for n in tree.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def top_classes(tree):
    return {
        n.name: n
        for n in tree.body
        if isinstance(n, ast.ClassDef)
    }


def class_methods(node):
    return {
        n.name: n
        for n in node.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def node_source(source: str, node) -> str:
    value = ast.get_source_segment(source, node)
    if value is None:
        raise RuntimeError("Could not recover AST source segment")
    return value


def node_hash(source: str, node) -> str:
    return text_digest(node_source(source, node))


def helper_node(source: str):
    node = top_functions(ast.parse(source)).get("_confluence_visible_title")
    if node is None:
        raise RuntimeError("_confluence_visible_title missing")
    return node


def helper_hash(source: str) -> str:
    return node_hash(source, helper_node(source))


def cp_method_hash(source: str) -> str:
    cls = top_classes(ast.parse(source)).get("PublicationControlPlane")
    if cls is None:
        raise RuntimeError("PublicationControlPlane missing")
    method = class_methods(cls).get("create_or_update_page")
    if method is None:
        raise RuntimeError("PublicationControlPlane.create_or_update_page missing")
    return node_hash(source, method)


def protected_node_hashes(source: str) -> dict[str, str]:
    tree = ast.parse(source)
    functions = top_functions(tree)
    classes = top_classes(tree)
    result = {}

    for name in [
        "_control_plane_operation_key",
        "publish_regulation",
        "_group_chunks_by_article",
        "_build_article_body",
    ]:
        node = functions.get(name)
        if node is not None:
            result["function:" + name] = node_hash(source, node)

    for class_name in [
        "PublicationControlPlane",
        "_ConfluenceVisibleTitleClientAdapter",
        "_ControlPlaneClientAdapter",
        "ConfluenceClient",
    ]:
        cls = classes.get(class_name)
        if cls is None:
            continue
        for method_name, method in class_methods(cls).items():
            result[f"class:{class_name}:{method_name}"] = node_hash(source, method)

    return result


def build_candidate(source: str) -> str:
    old_helper = node_source(source, helper_node(source))

    if text_digest(old_helper) != EXPECTED_CURRENT_HELPER_SHA256:
        raise RuntimeError("Current helper source hash mismatch")

    if source.count(old_helper) != 1:
        raise RuntimeError("Current helper must occur exactly once")

    updated = source.replace(old_helper, NEW_HELPER, 1)
    compile(updated, str(PRODUCTION), "exec")

    if helper_hash(updated) != EXPECTED_CANDIDATE_HELPER_SHA256:
        raise RuntimeError("Candidate helper hash mismatch")

    reverse = updated.replace(NEW_HELPER, old_helper, 1)
    if reverse != source:
        raise RuntimeError("Candidate changed text outside helper")

    if cp_method_hash(updated) != cp_method_hash(source):
        raise RuntimeError("Control-plane write method changed")

    if protected_node_hashes(updated) != protected_node_hashes(source):
        raise RuntimeError("Protected non-helper node changed")

    return updated


def import_module_from_path(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not create import spec")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RecordingCP:
    def __init__(self, reg_id: str, rows: list[dict[str, Any]]):
        self.reg_id = str(reg_id)
        self.rows = rows
        self.calls = []
        self.counter = 0

    def create_or_update_page(self, operation_key, title, body, parent_id):
        self.counter += 1
        body_text = str(body)
        page_id = f"d9d3-{self.reg_id}-{self.counter}"
        row = {
            "reg_id": self.reg_id,
            "call_index": self.counter,
            "operation_key": str(operation_key),
            "title": str(title),
            "parent_id": str(parent_id),
            "body_sha256": text_digest(body_text),
            "body_nonempty": bool(body_text),
            "page_id": page_id,
        }
        self.calls.append(row)
        self.rows.append(row)
        return (page_id, "created")


class BypassSentinel:
    def __init__(self):
        self.calls = []

    def create_or_update_page(self, *args, **kwargs):
        self.calls.append(
            {
                "args": [repr(x) for x in args],
                "kwargs": {str(k): repr(v) for k, v in kwargs.items()},
            }
        )
        raise AssertionError("publish_regulation bypassed recording control plane")


def plan_module(module, label: str) -> dict[str, Any]:
    publish = getattr(module, "publish_regulation", None)
    if not callable(publish):
        raise RuntimeError(label + ": publish_regulation missing")

    files = sorted(STAGE4_ROOT.glob("*/json/*_chunked.json"))
    reg_ids = [p.parents[1].name for p in files]

    if len(files) != EXPECTED_DOCS or len(set(reg_ids)) != EXPECTED_DOCS:
        raise RuntimeError(label + ": Stage4 discovery mismatch")

    rows = []
    docs = []
    failed = []
    bypass_rows = []

    for index, path in enumerate(files, start=1):
        reg_id = path.parents[1].name
        cp = RecordingCP(reg_id, rows)
        bypass = BypassSentinel()

        try:
            result = publish(
                reg_id=reg_id,
                json_chunked_path=path,
                client=bypass,
                root_page_id="d9d3v2-shared-root:" + reg_id,
                control_plane=cp,
            )
        except Exception as exc:
            failed.append(
                {
                    "reg_id": reg_id,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            continue

        bypass_rows.extend(bypass.calls)
        docs.append(
            {
                "reg_id": reg_id,
                "call_count": len(cp.calls),
                "result": result,
            }
        )

        if index % 50 == 0 or index == len(files):
            print(f"{label} {index}/{len(files)}; page operations={len(rows)}")

    checks = {
        "all_256_documents": failed == [] and len(docs) == EXPECTED_DOCS,
        "exact_5910_operations": len(rows) == EXPECTED_OPS,
        "bypass_zero": bypass_rows == [],
        "all_bodies_nonempty": all(row["body_nonempty"] for row in rows),
    }

    if not all(checks.values()):
        raise RuntimeError(label + ": planning checks failed: " + repr(checks))

    return {
        "rows": rows,
        "document_results": docs,
        "failed_documents": failed,
        "checks": checks,
    }


def nfc_casefold(value: str) -> str:
    return unicodedata.normalize("NFC", str(value)).casefold()


def expected_candidate_title(current_title: str, reg_id: str) -> str:
    suffix = " — " + reg_id

    if not current_title.endswith(suffix):
        raise RuntimeError("Current title missing exact suffix")

    if len(current_title) <= MAX_TITLE:
        return current_title

    base = current_title[:-len(suffix)]
    room = MAX_TITLE - len(suffix) - 1
    return base[:room].rstrip() + "…" + suffix


def compare_plans(current: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
    a = current["rows"]
    b = candidate["rows"]

    if len(a) != len(b):
        raise RuntimeError("Plan row counts differ")

    changed = []
    unchanged = []
    non_title_diffs = []

    for idx, (before, after) in enumerate(zip(a, b), start=1):
        non_title_same = (
            before["reg_id"] == after["reg_id"]
            and before["call_index"] == after["call_index"]
            and before["operation_key"] == after["operation_key"]
            and before["parent_id"] == after["parent_id"]
            and before["body_sha256"] == after["body_sha256"]
            and before["body_nonempty"] == after["body_nonempty"]
        )

        if not non_title_same:
            non_title_diffs.append(idx)

        row = {
            "index": idx,
            "reg_id": before["reg_id"],
            "operation_key": before["operation_key"],
            "current_length": len(before["title"]),
            "candidate_length": len(after["title"]),
            "current_title": before["title"],
            "candidate_title": after["title"],
        }

        if before["title"] == after["title"]:
            unchanged.append(row)
        else:
            changed.append(row)

    exact_groups = defaultdict(list)
    fold_groups = defaultdict(list)

    for row in b:
        exact_groups[row["title"]].append(row)
        fold_groups[nfc_casefold(row["title"])].append(row)

    exact_collisions = {k: v for k, v in exact_groups.items() if len(v) > 1}
    fold_collisions = {k: v for k, v in fold_groups.items() if len(v) > 1}

    current_overlength_keys = {
        (row["reg_id"], row["operation_key"])
        for row in a
        if len(row["title"]) > MAX_TITLE
    }
    changed_keys = {
        (row["reg_id"], row["operation_key"])
        for row in changed
    }

    formula_green = all(
        row["candidate_title"]
        == expected_candidate_title(
            row["current_title"],
            row["reg_id"],
        )
        for row in changed + unchanged
    )

    checks = {
        "current_exact_5910": len(a) == EXPECTED_OPS,
        "candidate_exact_5910": len(b) == EXPECTED_OPS,
        "per_document_results_exact": current["document_results"] == candidate["document_results"],
        "zero_non_title_diffs": non_title_diffs == [],
        "changed_titles_exact_80": len(changed) == EXPECTED_CHANGED,
        "unchanged_titles_exact_5830": len(unchanged) == EXPECTED_UNCHANGED,
        "changed_keys_exactly_current_overlength": changed_keys == current_overlength_keys,
        "current_max_exact_262": max(len(row["title"]) for row in a) == EXPECTED_CURRENT_MAX,
        "candidate_all_255_or_less": all(len(row["title"]) <= MAX_TITLE for row in b),
        "candidate_max_exact_255": max(len(row["title"]) for row in b) == MAX_TITLE,
        "candidate_all_crlf_free": all("\r" not in row["title"] and "\n" not in row["title"] for row in b),
        "candidate_all_keep_full_reg_id_suffix": all(
            row["title"].endswith(" — " + row["reg_id"])
            for row in b
        ),
        "changed_all_use_visible_ellipsis": all(
            ("… — " + row["reg_id"]) in row["candidate_title"]
            for row in changed
        ),
        "zero_exact_space_wide_collisions": exact_collisions == {},
        "zero_nfc_casefold_space_wide_collisions": fold_collisions == {},
        "candidate_titles_match_independent_formula": formula_green,
    }

    return {
        "checks": checks,
        "changed_count": len(changed),
        "unchanged_count": len(unchanged),
        "current_max_title_length": max(len(row["title"]) for row in a),
        "candidate_max_title_length": max(len(row["title"]) for row in b),
        "exact_collision_group_count": len(exact_collisions),
        "nfc_casefold_collision_group_count": len(fold_collisions),
        "non_title_diff_count": len(non_title_diffs),
        "changed_rows": changed,
    }


def semantic_gate() -> dict[str, bool]:
    d1 = load_json(D9_D1_EVIDENCE)
    d2 = load_json(D9_D2_EVIDENCE)
    d9 = load_json(D9_EVIDENCE)
    journal = load_json(D9_JOURNAL)
    d3_v1 = load_json(D9_D3_V1_EVIDENCE)

    d2_current = d2.get("full_current_audit") or {}
    d2_title = d2_current.get("title_checks") or {}
    d2_target = d2.get("target_oracle") or {}
    d2_target_checks = d2_target.get("checks") or {}

    return {
        "D9_D1_GREEN": (
            d1.get("status") == "GREEN"
            and d1.get("classification")
            == "CURRENT_262_TITLE_PRODUCT_RED_AND_255_ELLIPSIS_CAP_STRATEGY_GREEN"
            and (d1.get("current_title_length_audit") or {}).get("over_255_count") == EXPECTED_CHANGED
        ),
        "D9_D2_CLEAN_PRODUCT_RED": (
            d2.get("status") == "RED"
            and d2.get("classification") == "CLEAN_PRODUCT_CONFLUENCE_255_TITLE_CONTRACT_RED"
            and d2_title.get("exact_80_overlength") is True
            and d2_title.get("max_exact_262") is True
            and d2_title.get("TARGET_all_titles_255_or_less") is False
            and all(value is True for value in d2_target_checks.values())
        ),
        "D9_historical_RED_preserved": (
            d9.get("status") == "RED"
            and d9.get("classification") == "GUARDED_REAL_PARTIAL_C4F_RECOVERY_RED"
            and d9.get("c4f_state_sha256_final") == EXPECTED_HASHES[C4F_STATE]
        ),
        "D9_no_checkpoint_migration_reached": all(
            row.get("phase")
            not in {
                "REAL_CHECKPOINT_MIGRATED",
                "ARTICLE_RESUME_GREEN",
                "D9_GREEN_COMPLETE",
            }
            for row in (journal.get("history") or [])
            if isinstance(row, dict)
        ),
        "D9_D3_V1_HARNESS_RED_CONFIRMED": (
            d3_v1.get("status") == "PATCH_APPLICATOR_RED"
            and d3_v1.get("classification") == "D9_D3_GUARDED_PATCH_APPLICATOR_RED"
            and d3_v1.get("candidate_write_reached") is True
            and d3_v1.get("backup_write_reached") is False
            and d3_v1.get("production_write_reached") is False
            and d3_v1.get("production_sha256_final") == EXPECTED_PREPATCH_SHA256
            and d3_v1.get("candidate_sha256_final") == EXPECTED_POSTPATCH_SHA256
            and d3_v1.get("c4f_state_sha256_final") == EXPECTED_HASHES[C4F_STATE]
            and d3_v1.get("stage4_sums_sha256_final") == EXPECTED_HASHES[STAGE4_SUMS]
            and d3_v1.get("network_attempts") == []
        ),
    }


def validate_helper_examples(module) -> dict[str, bool]:
    fn = getattr(module, "_confluence_visible_title", None)

    checks = {
        "helper_exists": callable(fn),
    }

    if not callable(fn):
        return checks

    checks["short_title_exact"] = fn("Article 1", "REG") == "Article 1 — REG"
    checks["newline_normalization_exact"] = fn("A\r\nB\nC\rD", "REG") == "A B C D — REG"

    long_result = fn(
        "X" * 400,
        "02011L0061-20260416",
    )

    checks["long_title_exact_255"] = len(long_result) == 255
    checks["long_title_full_suffix"] = long_result.endswith(" — 02011L0061-20260416")
    checks["long_title_visible_ellipsis"] = "… — 02011L0061-20260416" in long_result

    try:
        fn("X", "")
    except ValueError:
        checks["empty_reg_id_rejected"] = True
    else:
        checks["empty_reg_id_rejected"] = False

    return checks


def main() -> int:
    print("=" * 120)
    print("P1-07C4F-D9-D3-V2 — GUARDED CONFLUENCE <=255 VISIBLE-TITLE CAP PATCH")
    print("=" * 120)

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D9-D3-V2",
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "network_attempts": [],
        "error": None,
    }

    candidate_written = False
    backup_written = False
    production_written = False

    import requests

    original_request = requests.sessions.Session.request
    network_attempts = []

    def block_http(session, method, url, *args, **kwargs):
        network_attempts.append(
            {
                "method": str(method).upper(),
                "url": str(url).split("?", 1)[0],
            }
        )
        raise AssertionError("HTTP IS FORBIDDEN IN D9-D3")

    requests.sessions.Session.request = block_http

    try:
        print()
        print("1. FROZEN PRE-PATCH / CLEAN RED GATES")
        print("-" * 120)

        if digest(PRODUCTION) != EXPECTED_PREPATCH_SHA256:
            raise RuntimeError("Production pre-patch SHA256 mismatch")

        if BACKUP.exists() or CANDIDATE.exists() or EVIDENCE_JSON.exists():
            raise RuntimeError(
                "D9-D3-V2 backup/candidate/evidence already exists; refusing immutable rerun"
            )

        for path, expected in EXPECTED_HASHES.items():
            actual = digest(path) if path.is_file() else None
            passed = actual == expected
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: " + str(path.relative_to(ROOT))
                )

        gates = semantic_gate()
        for name, passed in gates.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(gates.values()):
            raise RuntimeError("Semantic D9-D1/D9-D2/D9 gate failed")

        pre_bytes = PRODUCTION.read_bytes()
        pre_source = pre_bytes.decode("utf-8")

        state_before = C4F_STATE.read_bytes()
        state_backup_before = C4F_STATE_D9_BACKUP.read_bytes()
        stage4_before = STAGE4_SUMS.read_bytes()
        d9_evidence_before = D9_EVIDENCE.read_bytes()
        d9_journal_before = D9_JOURNAL.read_bytes()
        d1_evidence_before = D9_D1_EVIDENCE.read_bytes()
        d2_evidence_before = D9_D2_EVIDENCE.read_bytes()

        pre_helper_hash = helper_hash(pre_source)
        pre_cp_hash = cp_method_hash(pre_source)
        pre_protected = protected_node_hashes(pre_source)

        print("pre-patch SHA256:", digest(PRODUCTION))
        print("current helper SHA256:", pre_helper_hash)
        print("control-plane method SHA256:", pre_cp_hash)

        if pre_helper_hash != EXPECTED_CURRENT_HELPER_SHA256:
            raise RuntimeError("Certified helper hash changed")

        if pre_cp_hash != EXPECTED_CP_METHOD_SHA256:
            raise RuntimeError("Certified control-plane method hash changed")

        print()
        print("2. BUILD / COMPILE CANDIDATE")
        print("-" * 120)

        candidate_source = build_candidate(pre_source)
        candidate_bytes = candidate_source.encode("utf-8")
        candidate_sha = sha256(candidate_bytes).hexdigest()

        if candidate_sha != EXPECTED_POSTPATCH_SHA256:
            raise RuntimeError(
                "Validated candidate full-file SHA256 mismatch"
            )

        CANDIDATE.parent.mkdir(parents=True, exist_ok=True)
        CANDIDATE.write_bytes(candidate_bytes)
        candidate_written = True

        candidate_module = import_module_from_path(
            CANDIDATE,
            "p1_07c4f_d9_d3_candidate",
        )

        helper_checks = validate_helper_examples(candidate_module)

        print("candidate SHA256:", candidate_sha)
        print("candidate helper SHA256:", helper_hash(candidate_source))
        print(
            "control-plane method unchanged:",
            cp_method_hash(candidate_source) == pre_cp_hash,
        )

        for name, passed in helper_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(helper_checks.values()):
            raise RuntimeError("Candidate helper example contract failed")

        print()
        print("3. FULL PRE-WRITE CURRENT vs CANDIDATE AUDIT — 256 / 5910")
        print("-" * 120)

        current_module = import_module_from_path(
            PRODUCTION,
            "p1_07c4f_d9_d3_current",
        )

        current_plan = plan_module(
            current_module,
            "current",
        )
        candidate_plan = plan_module(
            candidate_module,
            "candidate",
        )

        comparison = compare_plans(
            current_plan,
            candidate_plan,
        )

        for name, passed in comparison["checks"].items():
            print(name + ":", "PASS" if passed else "FAIL")

        print("changed titles:", comparison["changed_count"])
        print("unchanged titles:", comparison["unchanged_count"])
        print("candidate max title length:", comparison["candidate_max_title_length"])
        print("candidate exact collision groups:", comparison["exact_collision_group_count"])
        print(
            "candidate NFC+casefold collision groups:",
            comparison["nfc_casefold_collision_group_count"],
        )

        if not all(comparison["checks"].values()):
            raise RuntimeError("Full current/candidate pre-write audit failed")

        prewrite_checks = {
            "production_exact_prepatch": digest(PRODUCTION) == EXPECTED_PREPATCH_SHA256,
            "candidate_file_exact": digest(CANDIDATE) == candidate_sha,
            "candidate_differs_from_prepatch": candidate_sha != EXPECTED_PREPATCH_SHA256,
            "candidate_full_sha_exact": candidate_sha == EXPECTED_POSTPATCH_SHA256,
            "candidate_helper_hash_exact": helper_hash(candidate_source) == EXPECTED_CANDIDATE_HELPER_SHA256,
            "control_plane_hash_unchanged": cp_method_hash(candidate_source) == EXPECTED_CP_METHOD_SHA256,
            "protected_nodes_unchanged": protected_node_hashes(candidate_source) == pre_protected,
            "checkpoint_exact": digest(C4F_STATE) == EXPECTED_HASHES[C4F_STATE],
            "d9_state_backup_exact": digest(C4F_STATE_D9_BACKUP) == EXPECTED_HASHES[C4F_STATE_D9_BACKUP],
            "stage4_exact": digest(STAGE4_SUMS) == EXPECTED_HASHES[STAGE4_SUMS],
            "d9_evidence_exact": digest(D9_EVIDENCE) == EXPECTED_HASHES[D9_EVIDENCE],
            "d9_journal_exact": digest(D9_JOURNAL) == EXPECTED_HASHES[D9_JOURNAL],
            "zero_http_attempts_prewrite": network_attempts == [],
        }

        for name, passed in prewrite_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(prewrite_checks.values()):
            raise RuntimeError("Pre-write immutability gate failed")

        print()
        print("4. BACKUP / GUARDED PRODUCTION WRITE")
        print("-" * 120)

        shutil.copyfile(PRODUCTION, BACKUP)
        backup_written = True

        if digest(BACKUP) != EXPECTED_PREPATCH_SHA256:
            raise RuntimeError("Backup hash mismatch; production write aborted")

        print("backup SHA256:", digest(BACKUP))

        atomic_write(PRODUCTION, candidate_bytes)
        production_written = True

        post_sha = digest(PRODUCTION)
        print("post-patch SHA256:", post_sha)

        if post_sha != candidate_sha:
            raise RuntimeError("Production does not equal validated candidate")

        print()
        print("5. POST-WRITE SEAL / SMOKE")
        print("-" * 120)

        post_source = PRODUCTION.read_bytes().decode("utf-8")
        post_module = import_module_from_path(
            PRODUCTION,
            "p1_07c4f_d9_d3_post",
        )
        post_helper_checks = validate_helper_examples(post_module)

        post_checks = {
            "production_matches_candidate": post_sha == candidate_sha,
            "production_full_sha_exact": post_sha == EXPECTED_POSTPATCH_SHA256,
            "backup_exact_prepatch": digest(BACKUP) == EXPECTED_PREPATCH_SHA256,
            "helper_hash_exact_candidate": helper_hash(post_source) == EXPECTED_CANDIDATE_HELPER_SHA256,
            "control_plane_method_unchanged": cp_method_hash(post_source) == EXPECTED_CP_METHOD_SHA256,
            "protected_nodes_unchanged": protected_node_hashes(post_source) == pre_protected,
            "checkpoint_byte_identical": C4F_STATE.read_bytes() == state_before,
            "d9_state_backup_byte_identical": C4F_STATE_D9_BACKUP.read_bytes() == state_backup_before,
            "stage4_byte_identical": STAGE4_SUMS.read_bytes() == stage4_before,
            "d9_evidence_byte_identical": D9_EVIDENCE.read_bytes() == d9_evidence_before,
            "d9_journal_byte_identical": D9_JOURNAL.read_bytes() == d9_journal_before,
            "d9_d1_evidence_byte_identical": D9_D1_EVIDENCE.read_bytes() == d1_evidence_before,
            "d9_d2_evidence_byte_identical": D9_D2_EVIDENCE.read_bytes() == d2_evidence_before,
            "post_helper_examples_green": all(post_helper_checks.values()),
            "zero_http_attempts": network_attempts == [],
        }

        for name, passed in post_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(post_checks.values()):
            raise RuntimeError("Post-write seal failed")

        evidence.update(
            {
                "status": "PATCH_APPLIED_GUARDED_GREEN",
                "classification": "GUARDED_CONFLUENCE_255_VISIBLE_TITLE_CAP_PATCH_V2_GREEN",
                "pre_patch_sha256": EXPECTED_PREPATCH_SHA256,
                "post_patch_sha256": post_sha,
                "candidate_sha256": candidate_sha,
                "backup_sha256": digest(BACKUP),
                "current_helper_sha256": pre_helper_hash,
                "candidate_helper_sha256": helper_hash(post_source),
                "control_plane_method_sha256": cp_method_hash(post_source),
                "semantic_gates": gates,
                "helper_checks_prewrite": helper_checks,
                "helper_checks_postwrite": post_helper_checks,
                "prewrite_checks": prewrite_checks,
                "postwrite_checks": post_checks,
                "full_prewrite_comparison": comparison,
                "current_plan_summary": {
                    "checks": current_plan["checks"],
                    "document_results": current_plan["document_results"],
                },
                "candidate_plan_summary": {
                    "checks": candidate_plan["checks"],
                    "document_results": candidate_plan["document_results"],
                },
            }
        )

        print("classification:", evidence["classification"])

    except Exception as exc:
        evidence["status"] = "PATCH_APPLICATOR_RED"
        evidence["classification"] = "D9_D3_V2_GUARDED_PATCH_APPLICATOR_RED"
        evidence["error"] = f"{type(exc).__name__}: {exc}"

        print()
        print("P1-07C4F-D9-D3 RED:", evidence["error"])
        print("Candidate write reached:", candidate_written)
        print("Backup write reached:", backup_written)
        print("Production write reached:", production_written)

        if production_written:
            print(
                "IMPORTANT: preserve production/backup/candidate/evidence exactly; "
                "do NOT silently restore and do NOT rerun."
            )

    finally:
        requests.sessions.Session.request = original_request

        evidence["candidate_write_reached"] = candidate_written
        evidence["backup_write_reached"] = backup_written
        evidence["production_write_reached"] = production_written
        evidence["network_attempts"] = network_attempts
        evidence["production_sha256_final"] = digest(PRODUCTION) if PRODUCTION.is_file() else None
        evidence["candidate_sha256_final"] = digest(CANDIDATE) if CANDIDATE.is_file() else None
        evidence["backup_sha256_final"] = digest(BACKUP) if BACKUP.is_file() else None
        evidence["c4f_state_sha256_final"] = digest(C4F_STATE) if C4F_STATE.is_file() else None
        evidence["d9_state_backup_sha256_final"] = (
            digest(C4F_STATE_D9_BACKUP)
            if C4F_STATE_D9_BACKUP.is_file()
            else None
        )
        evidence["stage4_sums_sha256_final"] = digest(STAGE4_SUMS) if STAGE4_SUMS.is_file() else None

        if not EVIDENCE_JSON.exists():
            write_json(EVIDENCE_JSON, evidence)
            print("Evidence:", EVIDENCE_JSON.relative_to(ROOT))
            print("Evidence SHA256:", digest(EVIDENCE_JSON))
        else:
            print("Evidence exists; not overwritten:", EVIDENCE_JSON.relative_to(ROOT))

        print("Production SHA256:", evidence["production_sha256_final"])
        print("Candidate SHA256:", evidence["candidate_sha256_final"])
        print("Backup SHA256:", evidence["backup_sha256_final"])
        print("C4F state SHA256:", evidence["c4f_state_sha256_final"])
        print("Stage4 sums SHA256:", evidence["stage4_sums_sha256_final"])
        print("Network attempts:", network_attempts)

    if evidence["status"] == "PATCH_APPLIED_GUARDED_GREEN":
        print(
            "P1-07C4F-D9-D3-V2: GUARDED PATCH GREEN — "
            "independent distinct post-patch behavioral certification is still required."
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
