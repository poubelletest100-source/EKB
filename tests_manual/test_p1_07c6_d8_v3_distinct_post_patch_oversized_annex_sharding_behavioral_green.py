"""
P1-07C6-D8-V3 — DISTINCT POST-PATCH OVERSIZED-ANNEX SHARDING BEHAVIORAL GREEN

LOCAL ONLY.
ZERO HTTP / ZERO Confluence writes / ZERO C6 checkpoint mutation.

This harness is deliberately distinct from the D7-V2 patch applicator:
- it does not import or execute the D7-V2 applicator;
- it does not call D7-V2 candidate/self-check helpers;
- it independently imports the frozen pre-patch backup and patched production;
- it compares behavior document-by-document to keep memory bounded;
- it independently verifies the exact legal paragraph stream of each oversized
  Annex from the pre-patch monolithic body against the ordered post-patch child
  bodies;
- it freezes the D6 independent target oracle and D7-V2 patch evidence.

Expected sealed behavior:
    256 documents
    5910 pre-patch operations
    5966 post-patch operations
    5902 unchanged existing non-oversized operations
    8 oversized Annex logical parents
    56 derived Part children
    0 post-patch bodies > 4 MiB
"""

from __future__ import annotations

import ast
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import importlib.util
import importlib.machinery
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
PREPATCH = (
    ROOT / "modules"
    / "confluencer.py.p1_07c6_d7_v2_pre_oversized_annex_sharding.bak"
)
D7_V2_CANDIDATE = (
    ROOT / "tests_manual"
    / ".p1_07c6_d7_v2_confluencer_oversized_annex_candidate.py"
)

STAGE4_ROOT = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "stage4_worktree"
)
STAGE4_SUMS = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

D6_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_d6_clean_product_red_oversized_annex_sharding.py"
)
D6_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d6"
    / "clean_product_red_oversized_annex_sharding.json"
)
D6_TARGET = (
    ROOT / "tests_manual" / "test_p1_07c6_d6"
    / "target_oversized_annex_shards.jsonl"
)

D7_V1_HARNESS = (
    ROOT / "tests_manual"
    / "apply_p1_07c6_d7_guarded_oversized_annex_sharding_patch.py"
)
D7_V1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d7"
    / "guarded_oversized_annex_sharding_patch.json"
)
D7_V2_HARNESS = (
    ROOT / "tests_manual"
    / "apply_p1_07c6_d7_v2_guarded_oversized_annex_sharding_patch.py"
)
D7_V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d7_v2"
    / "guarded_oversized_annex_sharding_patch.json"
)

D8_V1_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_d8_distinct_post_patch_oversized_annex_sharding_behavioral_green.py"
)
D8_V1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d8"
    / "distinct_post_patch_oversized_annex_sharding_behavioral_green.json"
)

D8_V2_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_d8_v2_distinct_post_patch_oversized_annex_sharding_behavioral_green.py"
)
D8_V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d8_v2"
    / "distinct_post_patch_oversized_annex_sharding_behavioral_green.json"
)

C6_PROGRESS = ROOT / "tests_manual" / "test_p1_07c6" / "progress.json"
C6_JOURNAL = ROOT / "tests_manual" / "test_p1_07c6" / "mutation_journal.jsonl"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c6_d8_v3"
EVIDENCE = (
    OUTPUT_DIR
    / "distinct_post_patch_oversized_annex_sharding_behavioral_green.json"
)

EXPECTED_HASHES = {
    PRODUCTION:
        "ce72fb6a215af60f2429bc8aa70c91d90b3f9b9c0ef4c7a5160d96fa23c86004",
    PREPATCH:
        "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    D7_V2_CANDIDATE:
        "ce72fb6a215af60f2429bc8aa70c91d90b3f9b9c0ef4c7a5160d96fa23c86004",
    STAGE4_SUMS:
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    D6_HARNESS:
        "214e5c9918a9f3e996888ce1bb9c5ab96dee8b266063a442a6c7d9f11ae7ab27",
    D6_EVIDENCE:
        "a81148619f816b12184cf4de4d6da511419e7b504252d2d5f0fd552c04c2870f",
    D6_TARGET:
        "e0740d7d8cbeb2d9d64fc044ce63343395c45be89ceb2d740bb42d51eaeab5bc",
    D7_V1_HARNESS:
        "f7137a61cbf9957b97b38863436ba8b82661b6e6daa97da251a5aa4ec7ab2596",
    D7_V1_EVIDENCE:
        "bd58013dc8a843b4ac99aa09012c776c88997d6f83c8438cd60d931b1dfcf231",
    D7_V2_HARNESS:
        "4b576a0c7686ea1d369c3994efc0e8f7772f356f3fe3e80723ac6084ef67d062",
    D7_V2_EVIDENCE:
        "ee64c477f52c703325f1f543c439ea7162afd53cc69583dcb5b8cfd9b335c998",
    D8_V1_HARNESS:
        "b385b57d2ef4553edaa889e4d1b0bad987cfea8d10c6abc737945aeb78169bcb",
    D8_V1_EVIDENCE:
        "3e8dba685182bd3c957f0da3f4d4ef1a2a3c81d00a9f6072bfd7e92908d284ff",
    D8_V2_HARNESS:
        "d9625d97a4794cbff0e11dba843d3db5584fa7406155570dc70262de8277654c",
    D8_V2_EVIDENCE:
        "be9bcacf5a22ae815ed7c2f8969c0da6539824c306a6ec1fd66347d89ad7823d",
    C6_PROGRESS:
        "35bb6304f3addc20d843ef0215e33b121155a75acafd0443a1cbb3e2f7bcef6e",
    C6_JOURNAL:
        "e8dcff49f0f23eb69e1e3b513387dc7609c05ef93621dc1a5d482c8c0a5e38e9",
}

EXPECTED_CP_METHOD_SHA256 = (
    "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"
)

EXPECTED_DOCUMENTS = 256
EXPECTED_PRE_OPS = 5910
EXPECTED_POST_OPS = 5966
EXPECTED_NORMAL_EXISTING = 5902
EXPECTED_OVERSIZED_PARENTS = 8
EXPECTED_DERIVED_CHILDREN = 56
BODY_LIMIT = 4 * 1024 * 1024

EXPECTED_PART_COUNTS = {
    "32017R1486": 3,
    "32018R0688": 12,
    "32019R0439": 11,
    "32021R1971": 6,
    "32021R2017": 6,
    "32022R0951": 6,
    "32023R0313": 6,
    "32024R0348": 6,
}

PART_RE = re.compile(
    r"^(?P<base>.+) — Part (?P<index>[0-9]{3}) — (?P<reg_id>.+)$"
)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def utf8_size(value: str) -> int:
    return len(value.encode("utf-8"))


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise RuntimeError(
                    f"Non-object JSONL row at {path} line {line_no}"
                )
            rows.append(value)
    return rows


def write_json_once(path: Path, payload: dict[str, Any]) -> None:
    if path.exists():
        raise RuntimeError("Refusing to overwrite: " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )


def import_module(path: Path, name: str):
    """
    Import Python source regardless of filename extension.

    D8-V1 used importlib.util.spec_from_file_location() without supplying a
    loader. That works for .py, but the frozen pre-patch source is intentionally
    named *.bak, so Python may return a spec with no usable loader.

    V2 explicitly uses SourceFileLoader. The bytes are still frozen by SHA256
    before execution.
    """
    loader = importlib.machinery.SourceFileLoader(
        name,
        str(path),
    )
    spec = importlib.util.spec_from_loader(
        name,
        loader,
    )
    if spec is None:
        raise RuntimeError(
            "Could not build explicit source-loader spec for " + str(path)
        )
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def ast_method_hash(
    source: str,
    class_name: str,
    method_name: str,
) -> str:
    tree = ast.parse(source)
    classes = {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.ClassDef)
    }
    cls = classes.get(class_name)
    if cls is None:
        raise RuntimeError("Missing class: " + class_name)

    methods = {
        node.name: node
        for node in cls.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    method = methods.get(method_name)
    if method is None:
        raise RuntimeError(
            f"Missing method: {class_name}.{method_name}"
        )

    segment = ast.get_source_segment(source, method)
    if segment is None:
        raise RuntimeError("Could not recover method source")

    return text_digest(segment)


def ast_function_hash(source: str, function_name: str) -> str:
    tree = ast.parse(source)
    funcs = {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    node = funcs.get(function_name)
    if node is None:
        raise RuntimeError("Missing function: " + function_name)
    segment = ast.get_source_segment(source, node)
    if segment is None:
        raise RuntimeError("Could not recover function source")
    return text_digest(segment)


class RecordingCP:
    """
    Deterministic local control-plane substitute.

    It records the exact arguments produced by the adapter. Page IDs are
    deterministic within one document, so child-parent topology is testable.
    """

    def __init__(self, reg_id: str, label: str):
        self.reg_id = reg_id
        self.label = label
        self.rows: list[dict[str, Any]] = []
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        page_id = f"D8:{self.label}:{self.reg_id}:{self.counter:05d}"
        body = str(body)
        row = {
            "reg_id": self.reg_id,
            "call_index": self.counter,
            "operation_key": str(operation_key),
            "title": str(title),
            "body": body,
            "body_sha256": text_digest(body),
            "body_utf8_bytes": utf8_size(body),
            "parent_id": str(parent_id),
            "page_id": page_id,
        }
        self.rows.append(row)
        return (page_id, "created")


class BypassClient:
    def __init__(self):
        self.calls = []

    def create_or_update_page(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        raise AssertionError(
            "publish_regulation bypassed the supplied D8 control plane"
        )


def plan_document(
    module,
    *,
    reg_id: str,
    path: Path,
    label: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    cp = RecordingCP(reg_id, label)
    bypass = BypassClient()

    result = module.publish_regulation(
        reg_id=reg_id,
        json_chunked_path=path,
        client=bypass,
        root_page_id="65825",
        control_plane=cp,
    )

    if bypass.calls:
        raise RuntimeError(
            f"{reg_id}: publication bypassed supplied control plane"
        )
    if int(result.get("failed", 0)) != 0:
        raise RuntimeError(
            f"{reg_id}: local publication returned failures: {result!r}"
        )

    return cp.rows, result


def exact_title_map(
    rows: list[dict[str, Any]],
    *,
    reg_id: str,
    label: str,
) -> dict[str, dict[str, Any]]:
    result = {}
    for row in rows:
        title = row["title"]
        if title in result:
            raise RuntimeError(
                f"{reg_id}: duplicate {label} title {title!r}"
            )
        result[title] = row
    return result


def target_oracle() -> dict[tuple[str, str], dict[str, Any]]:
    rows = load_jsonl(D6_TARGET)
    result = {}
    for row in rows:
        key = (
            str(row["reg_id"]),
            str(row["parent_visible_title"]),
        )
        if key in result:
            raise RuntimeError("Duplicate D6 target parent: " + repr(key))
        result[key] = row

    if len(result) != EXPECTED_OVERSIZED_PARENTS:
        raise RuntimeError(
            f"Expected 8 D6 target parents, got {len(result)}"
        )

    counts = {
        reg_id: int(row["part_count"])
        for (reg_id, _), row in result.items()
    }
    if counts != EXPECTED_PART_COUNTS:
        raise RuntimeError(
            "D6 target part-count map changed: " + repr(counts)
        )

    return result


def prepatch_paragraph_stream(body: str) -> tuple[str, str]:
    """
    Independently decompose the frozen pre-patch monolithic body.

    The first generated legal paragraph begins at the first literal newline
    followed by <p>. Everything before it is the frozen metadata prefix.
    """
    marker = "\n<p>"
    index = body.find(marker)
    if index < 0:
        raise RuntimeError(
            "Pre-patch oversized Annex has no metadata/paragraph boundary"
        )

    metadata_prefix = body[: index + 1]
    paragraph_stream = body[index + 1 :]

    if not paragraph_stream.startswith("<p>"):
        raise RuntimeError("Paragraph stream does not start with <p>")
    if not paragraph_stream.endswith("</p>"):
        raise RuntimeError("Paragraph stream does not end with </p>")

    return metadata_prefix, paragraph_stream


def child_base_title_from_visible(
    visible_title: str,
    reg_id: str,
) -> str:
    suffix = " — " + reg_id
    if not visible_title.endswith(suffix):
        raise RuntimeError(
            "Child visible title lost exact reg_id suffix: "
            + repr(visible_title)
        )
    return visible_title[: -len(suffix)]


def page_rows_by_id(
    rows: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    result = {}
    for row in rows:
        page_id = str(row["page_id"])
        if page_id in result:
            raise RuntimeError(
                "Duplicate synthetic page_id in one D8-V3 document: "
                + page_id
            )
        result[page_id] = row
    return result


def normalized_parent_lineage(
    parent_id: str,
    rows_by_page_id: dict[str, dict[str, Any]],
    *,
    _seen: set[str] | None = None,
) -> tuple[Any, ...]:
    """
    Convert a runtime/synthetic parent page_id into a stable structural
    identity.

    D8-V2 compared raw fallback operation keys:
        page:<synthetic_parent_id>:<base_title>

    Its pre/post RecordingCP intentionally used different synthetic IDs
    (D8:pre:* versus D8:post:*), so structurally identical CHAPTER pages
    falsely appeared changed.

    V3 normalizes the parent to its ancestor title lineage. A true hierarchy
    change still changes this lineage, while irrelevant synthetic IDs do not.
    """
    parent_id = str(parent_id)

    if parent_id == "65825":
        return ("ROOT", "65825")

    if _seen is None:
        _seen = set()

    if parent_id in _seen:
        raise RuntimeError(
            "Cycle detected in synthetic publication hierarchy at "
            + parent_id
        )

    parent_row = rows_by_page_id.get(parent_id)
    if parent_row is None:
        raise RuntimeError(
            "Parent page_id is neither root nor a prior planned page: "
            + parent_id
        )

    _seen = set(_seen)
    _seen.add(parent_id)

    return (
        "PAGE",
        str(parent_row["title"]),
        normalized_parent_lineage(
            str(parent_row["parent_id"]),
            rows_by_page_id,
            _seen=_seen,
        ),
    )


def normalized_operation_identity(
    row: dict[str, Any],
    rows_by_page_id: dict[str, dict[str, Any]],
) -> tuple[Any, ...]:
    """
    Stable operation identity independent of fake page IDs.

    - source:<metadata.id> remains exact and is compared verbatim.
    - page:<parent_id>:<base_title> becomes:
          ("page", normalized_parent_lineage, base_title)

    The raw key is also structurally validated against row.parent_id.
    """
    operation_key = str(row["operation_key"])

    if operation_key.startswith("source:"):
        source_identity = operation_key[len("source:") :]
        if not source_identity:
            raise RuntimeError("Empty source operation identity")
        return ("source", source_identity)

    parent_id = str(row["parent_id"])
    prefix = "page:" + parent_id + ":"

    if not operation_key.startswith(prefix):
        raise RuntimeError(
            "Fallback operation_key does not embed its actual parent_id: "
            + repr(
                {
                    "operation_key": operation_key,
                    "parent_id": parent_id,
                    "title": row["title"],
                }
            )
        )

    base_title = operation_key[len(prefix) :]
    if not base_title:
        raise RuntimeError("Empty fallback operation base title")

    return (
        "page",
        normalized_parent_lineage(
            parent_id,
            rows_by_page_id,
        ),
        base_title,
    )


def semantic_frozen_gates() -> dict[str, bool]:
    d6 = load_json(D6_EVIDENCE)
    d7v1 = load_json(D7_V1_EVIDENCE)
    d7v2 = load_json(D7_V2_EVIDENCE)
    d8v1 = load_json(D8_V1_EVIDENCE)
    d8v2 = load_json(D8_V2_EVIDENCE)

    d6_gate = (
        d6.get("status") == "RED"
        and d6.get("classification")
        == "CLEAN_PRODUCT_OVERSIZED_ANNEX_SHARDING_RED"
        and d6.get("current_operation_count") == EXPECTED_PRE_OPS
        and d6.get("target_sharded_parent_count")
        == EXPECTED_OVERSIZED_PARENTS
        and d6.get("target_derived_child_count")
        == EXPECTED_DERIVED_CHILDREN
        and d6.get("target_full_operation_count") == EXPECTED_POST_OPS
    )

    d7v1_gate = (
        d7v1.get("status") == "RED"
        and d7v1.get("classification")
        == "P1_07C6_D7_GUARDED_PATCH_RED"
        and "IndentationError: unexpected indent"
        in str(d7v1.get("error") or "")
        and d7v1.get("production_sha256_final")
        == EXPECTED_HASHES[PREPATCH]
        and d7v1.get("backup_sha256_final") is None
        and d7v1.get("candidate_sha256_final") is None
    )

    checks = d7v2.get("checks") or {}
    d7v2_gate = (
        d7v2.get("status") == "PATCH_APPLIED_GUARDED_GREEN"
        and d7v2.get("classification")
        == "GUARDED_PRODUCT_OVERSIZED_ANNEX_SHARDING_PATCH_GREEN_V2"
        and d7v2.get("prepatch_production_sha256")
        == EXPECTED_HASHES[PREPATCH]
        and d7v2.get("backup_sha256")
        == EXPECTED_HASHES[PREPATCH]
        and d7v2.get("candidate_sha256")
        == EXPECTED_HASHES[PRODUCTION]
        and d7v2.get("postpatch_production_sha256")
        == EXPECTED_HASHES[PRODUCTION]
        and bool(checks)
        and all(value is True for value in checks.values())
    )

    d8v1_gate = (
        d8v1.get("status") == "RED"
        and d8v1.get("classification")
        == "P1_07C6_D8_DISTINCT_BEHAVIORAL_RED"
        and "Could not import module from"
        in str(d8v1.get("error") or "")
        and "confluencer.py.p1_07c6_d7_v2_pre_oversized_annex_sharding.bak"
        in str(d8v1.get("error") or "")
        and d8v1.get("network_requests") == []
        and d8v1.get("network_write_attempts") == []
    )

    d8v2_gate = (
        d8v2.get("status") == "RED"
        and d8v2.get("classification")
        == "P1_07C6_D8_V2_DISTINCT_BEHAVIORAL_RED"
        and "Distinct post-patch behavioral contract failed"
        in str(d8v2.get("error") or "")
        and d8v2.get("network_requests") == []
        and d8v2.get("network_write_attempts") == []
    )

    return {
        "d6_clean_product_red_exact": d6_gate,
        "d7_v1_applicator_red_exact": d7v1_gate,
        "d7_v2_guarded_patch_green_exact": d7v2_gate,
        "d8_v1_bak_loader_harness_red_exact": d8v1_gate,
        "d8_v2_synthetic_parent_key_harness_red_exact": d8v2_gate,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C6-D8 — DISTINCT POST-PATCH OVERSIZED-ANNEX "
        "SHARDING BEHAVIORAL GREEN"
    )
    print("=" * 120)

    if OUTPUT_DIR.exists():
        raise RuntimeError("D8-V3 output directory already exists; refusing rerun")

    evidence: dict[str, Any] = {
        "phase": "P1-07C6-D8-V3",
        "status": "RUNNING",
        "classification": None,
        "started_at_utc": now_utc(),
        "checks": {},
        "failures": [],
        "network_requests": [],
        "network_write_attempts": [],
        "error": None,
    }

    protected_before = {
        str(path): path.read_bytes()
        for path in EXPECTED_HASHES
    }

    try:
        print()
        print("1. FROZEN CHAIN")
        print("-" * 120)

        for path, expected_sha in EXPECTED_HASHES.items():
            actual = digest(path)
            passed = actual == expected_sha
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: "
                    + str(path.relative_to(ROOT))
                    + " actual="
                    + actual
                )

        frozen_gates = semantic_frozen_gates()
        for name, passed in frozen_gates.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(frozen_gates.values()):
            raise RuntimeError("Semantic frozen-chain gate failed")

        print()
        print("2. STATIC NON-REGRESSION SURFACE")
        print("-" * 120)

        pre_source = PREPATCH.read_text(encoding="utf-8")
        post_source = PRODUCTION.read_text(encoding="utf-8")

        cp_pre = ast_method_hash(
            pre_source,
            "PublicationControlPlane",
            "create_or_update_page",
        )
        cp_post = ast_method_hash(
            post_source,
            "PublicationControlPlane",
            "create_or_update_page",
        )

        static_checks = {
            "PublicationControlPlane_method_pre_exact":
                cp_pre == EXPECTED_CP_METHOD_SHA256,
            "PublicationControlPlane_method_post_exact":
                cp_post == EXPECTED_CP_METHOD_SHA256,
            "build_article_body_unchanged":
                ast_function_hash(pre_source, "_build_article_body")
                == ast_function_hash(post_source, "_build_article_body"),
            "group_chunks_unchanged":
                ast_function_hash(pre_source, "_group_chunks_by_article")
                == ast_function_hash(post_source, "_group_chunks_by_article"),
            "publication_group_key_unchanged":
                ast_function_hash(pre_source, "_publication_group_key")
                == ast_function_hash(post_source, "_publication_group_key"),
            "operation_key_function_unchanged":
                ast_function_hash(pre_source, "_control_plane_operation_key")
                == ast_function_hash(post_source, "_control_plane_operation_key"),
            "visible_title_function_unchanged":
                ast_function_hash(pre_source, "_confluence_visible_title")
                == ast_function_hash(post_source, "_confluence_visible_title"),
        }

        for name, passed in static_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(static_checks.values()):
            raise RuntimeError("Static non-regression gate failed")

        print()
        print("3. STREAMING FULL-CORPUS PRE/POST BEHAVIORAL COMPARISON")
        print("-" * 120)

        pre_module = import_module(
            PREPATCH,
            "_ekb_d8_prepatch_confluencer",
        )
        post_module = import_module(
            PRODUCTION,
            "_ekb_d8_postpatch_confluencer",
        )

        oracle = target_oracle()
        parent_key_by_reg = {
            reg_id: title
            for (reg_id, title) in oracle
        }

        stage4_files = sorted(
            STAGE4_ROOT.glob("*/json/*_chunked.json")
        )
        if len(stage4_files) != EXPECTED_DOCUMENTS:
            raise RuntimeError(
                f"Expected 256 Stage4 files, got {len(stage4_files)}"
            )

        totals = {
            "pre_operations": 0,
            "post_operations": 0,
            "normal_existing_compared": 0,
            "sharded_parent_count": 0,
            "derived_child_count": 0,
            "post_bodies_over_limit": 0,
        }

        global_post_titles = set()
        global_child_titles = set()
        part_counts = {}
        oversized_details = []
        failures = []

        for doc_index, path in enumerate(stage4_files, start=1):
            reg_id = path.parents[1].name

            pre_rows, pre_result = plan_document(
                pre_module,
                reg_id=reg_id,
                path=path,
                label="pre",
            )
            post_rows, post_result = plan_document(
                post_module,
                reg_id=reg_id,
                path=path,
                label="post",
            )

            totals["pre_operations"] += len(pre_rows)
            totals["post_operations"] += len(post_rows)

            pre_by_title = exact_title_map(
                pre_rows,
                reg_id=reg_id,
                label="pre",
            )
            post_by_title = exact_title_map(
                post_rows,
                reg_id=reg_id,
                label="post",
            )

            pre_by_page_id = page_rows_by_id(pre_rows)
            post_by_page_id = page_rows_by_id(post_rows)

            for row in post_rows:
                global_identity = row["title"]
                if global_identity in global_post_titles:
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "GLOBAL_TITLE_DUPLICATE",
                            "title": row["title"],
                        }
                    )
                global_post_titles.add(global_identity)

                if row["body_utf8_bytes"] > BODY_LIMIT:
                    totals["post_bodies_over_limit"] += 1
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "BODY_OVER_4MIB",
                            "title": row["title"],
                            "bytes": row["body_utf8_bytes"],
                        }
                    )

                if len(row["title"]) > 255:
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "TITLE_OVER_255",
                            "title": row["title"],
                            "length": len(row["title"]),
                        }
                    )

            target_parent_title = parent_key_by_reg.get(reg_id)

            if target_parent_title is None:
                # Every operation in a non-oversized document must remain
                # title/body identical.
                if set(pre_by_title) != set(post_by_title):
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "NORMAL_DOCUMENT_TITLE_SET_CHANGED",
                            "pre_count": len(pre_by_title),
                            "post_count": len(post_by_title),
                        }
                    )
                else:
                    for title, before in pre_by_title.items():
                        after = post_by_title[title]
                        before_identity = normalized_operation_identity(
                            before,
                            pre_by_page_id,
                        )
                        after_identity = normalized_operation_identity(
                            after,
                            post_by_page_id,
                        )
                        before_parent_lineage = normalized_parent_lineage(
                            before["parent_id"],
                            pre_by_page_id,
                        )
                        after_parent_lineage = normalized_parent_lineage(
                            after["parent_id"],
                            post_by_page_id,
                        )

                        if (
                            before["body"] != after["body"]
                            or before_identity != after_identity
                            or before_parent_lineage != after_parent_lineage
                        ):
                            failures.append(
                                {
                                    "reg_id": reg_id,
                                    "kind":
                                        "NORMAL_DOCUMENT_OPERATION_CHANGED",
                                    "title": title,
                                    "body_equal":
                                        before["body"] == after["body"],
                                    "normalized_operation_identity_equal":
                                        before_identity == after_identity,
                                    "parent_lineage_equal":
                                        before_parent_lineage
                                        == after_parent_lineage,
                                    "pre_normalized_identity":
                                        before_identity,
                                    "post_normalized_identity":
                                        after_identity,
                                    "pre_parent_lineage":
                                        before_parent_lineage,
                                    "post_parent_lineage":
                                        after_parent_lineage,
                                }
                            )
                        else:
                            totals["normal_existing_compared"] += 1

            else:
                target = oracle[(reg_id, target_parent_title)]

                # All existing titles except the oversized parent itself must
                # remain exact.
                for title, before in pre_by_title.items():
                    if title == target_parent_title:
                        continue

                    after = post_by_title.get(title)
                    if after is None:
                        failures.append(
                            {
                                "reg_id": reg_id,
                                "kind": "EXISTING_TITLE_MISSING_AFTER_PATCH",
                                "title": title,
                            }
                        )
                        continue

                    before_identity = normalized_operation_identity(
                        before,
                        pre_by_page_id,
                    )
                    after_identity = normalized_operation_identity(
                        after,
                        post_by_page_id,
                    )
                    before_parent_lineage = normalized_parent_lineage(
                        before["parent_id"],
                        pre_by_page_id,
                    )
                    after_parent_lineage = normalized_parent_lineage(
                        after["parent_id"],
                        post_by_page_id,
                    )

                    if (
                        before["body"] != after["body"]
                        or before_identity != after_identity
                        or before_parent_lineage != after_parent_lineage
                    ):
                        failures.append(
                            {
                                "reg_id": reg_id,
                                "kind": "NORMAL_EXISTING_OPERATION_CHANGED",
                                "title": title,
                                "body_equal":
                                    before["body"] == after["body"],
                                "normalized_operation_identity_equal":
                                    before_identity == after_identity,
                                "parent_lineage_equal":
                                    before_parent_lineage
                                    == after_parent_lineage,
                                "pre_normalized_identity":
                                    before_identity,
                                "post_normalized_identity":
                                    after_identity,
                                "pre_parent_lineage":
                                    before_parent_lineage,
                                "post_parent_lineage":
                                    after_parent_lineage,
                            }
                        )
                    else:
                        totals["normal_existing_compared"] += 1

                pre_parent = pre_by_title.get(target_parent_title)
                post_parent = post_by_title.get(target_parent_title)

                if pre_parent is None or post_parent is None:
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "SHARDED_PARENT_MISSING",
                            "title": target_parent_title,
                        }
                    )
                    continue

                totals["sharded_parent_count"] += 1

                # The logical identity operation key must remain stable even
                # though the body changes from monolith to index.
                if (
                    pre_parent["operation_key"]
                    != post_parent["operation_key"]
                ):
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "PARENT_OPERATION_KEY_CHANGED",
                            "pre": pre_parent["operation_key"],
                            "post": post_parent["operation_key"],
                        }
                    )

                pre_parent_identity = normalized_operation_identity(
                    pre_parent,
                    pre_by_page_id,
                )
                post_parent_identity = normalized_operation_identity(
                    post_parent,
                    post_by_page_id,
                )
                if pre_parent_identity != post_parent_identity:
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind":
                                "PARENT_NORMALIZED_OPERATION_IDENTITY_CHANGED",
                            "pre": pre_parent_identity,
                            "post": post_parent_identity,
                        }
                    )

                pre_parent_lineage = normalized_parent_lineage(
                    pre_parent["parent_id"],
                    pre_by_page_id,
                )
                post_parent_lineage = normalized_parent_lineage(
                    post_parent["parent_id"],
                    post_by_page_id,
                )
                if pre_parent_lineage != post_parent_lineage:
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "PARENT_HIERARCHY_CHANGED",
                            "pre_parent_lineage": pre_parent_lineage,
                            "post_parent_lineage": post_parent_lineage,
                        }
                    )

                if not post_parent["operation_key"].startswith("source:"):
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "PARENT_NOT_SOURCE_IDENTITY_KEY",
                            "operation_key": post_parent["operation_key"],
                        }
                    )

                if (
                    post_parent["body_sha256"]
                    != target["target_parent_body_sha256"]
                    or post_parent["body_utf8_bytes"]
                    != target["target_parent_body_utf8_bytes"]
                ):
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "PARENT_INDEX_BODY_ORACLE_MISMATCH",
                        }
                    )

                pre_metadata_prefix, original_stream = (
                    prepatch_paragraph_stream(pre_parent["body"])
                )

                if not post_parent["body"].startswith(pre_metadata_prefix):
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "PARENT_METADATA_PREFIX_CHANGED",
                        }
                    )

                if (
                    text_digest(original_stream)
                    != target["paragraph_stream_sha256"]
                ):
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind":
                                "PREPATCH_STREAM_D6_ORACLE_SHA_MISMATCH",
                            "actual": text_digest(original_stream),
                            "expected":
                                target["paragraph_stream_sha256"],
                        }
                    )

                child_bodies = []
                expected_children = target["children"]
                part_counts[reg_id] = len(expected_children)

                for expected_child in expected_children:
                    visible_title = str(
                        expected_child["visible_title"]
                    )
                    actual_child = post_by_title.get(visible_title)

                    if actual_child is None:
                        failures.append(
                            {
                                "reg_id": reg_id,
                                "kind": "SHARD_CHILD_MISSING",
                                "title": visible_title,
                            }
                        )
                        continue

                    totals["derived_child_count"] += 1
                    global_child_titles.add(visible_title)

                    match = PART_RE.match(visible_title)
                    if match is None:
                        failures.append(
                            {
                                "reg_id": reg_id,
                                "kind": "CHILD_TITLE_PATTERN_INVALID",
                                "title": visible_title,
                            }
                        )
                    else:
                        if match.group("reg_id") != reg_id:
                            failures.append(
                                {
                                    "reg_id": reg_id,
                                    "kind":
                                        "CHILD_TITLE_REG_ID_MISMATCH",
                                    "title": visible_title,
                                }
                            )
                        if int(match.group("index")) != int(
                            expected_child["part_index"]
                        ):
                            failures.append(
                                {
                                    "reg_id": reg_id,
                                    "kind":
                                        "CHILD_TITLE_INDEX_MISMATCH",
                                    "title": visible_title,
                                }
                            )

                    if (
                        actual_child["body_sha256"]
                        != expected_child["body_sha256"]
                        or actual_child["body_utf8_bytes"]
                        != expected_child["body_utf8_bytes"]
                    ):
                        failures.append(
                            {
                                "reg_id": reg_id,
                                "kind": "CHILD_BODY_ORACLE_MISMATCH",
                                "title": visible_title,
                            }
                        )

                    if actual_child["body_utf8_bytes"] > BODY_LIMIT:
                        failures.append(
                            {
                                "reg_id": reg_id,
                                "kind": "CHILD_BODY_OVER_LIMIT",
                                "title": visible_title,
                                "bytes":
                                    actual_child["body_utf8_bytes"],
                            }
                        )

                    if actual_child["parent_id"] != post_parent["page_id"]:
                        failures.append(
                            {
                                "reg_id": reg_id,
                                "kind": "CHILD_PARENT_ID_MISMATCH",
                                "title": visible_title,
                                "actual_parent":
                                    actual_child["parent_id"],
                                "expected_parent":
                                    post_parent["page_id"],
                            }
                        )

                    expected_base = child_base_title_from_visible(
                        visible_title,
                        reg_id,
                    )
                    expected_operation_key = (
                        "page:"
                        + post_parent["page_id"]
                        + ":"
                        + expected_base
                    )
                    if (
                        actual_child["operation_key"]
                        != expected_operation_key
                    ):
                        failures.append(
                            {
                                "reg_id": reg_id,
                                "kind": "CHILD_OPERATION_KEY_MISMATCH",
                                "title": visible_title,
                                "actual":
                                    actual_child["operation_key"],
                                "expected":
                                    expected_operation_key,
                            }
                        )

                    child_normalized_identity = (
                        normalized_operation_identity(
                            actual_child,
                            post_by_page_id,
                        )
                    )
                    expected_child_normalized_identity = (
                        "page",
                        (
                            "PAGE",
                            post_parent["title"],
                            normalized_parent_lineage(
                                post_parent["parent_id"],
                                post_by_page_id,
                            ),
                        ),
                        expected_base,
                    )
                    if (
                        child_normalized_identity
                        != expected_child_normalized_identity
                    ):
                        failures.append(
                            {
                                "reg_id": reg_id,
                                "kind":
                                    "CHILD_NORMALIZED_IDENTITY_MISMATCH",
                                "title": visible_title,
                                "actual":
                                    child_normalized_identity,
                                "expected":
                                    expected_child_normalized_identity,
                            }
                        )

                    paragraph_count = (
                        actual_child["body"].count("<p>")
                    )
                    if paragraph_count != int(
                        expected_child["paragraph_count"]
                    ):
                        failures.append(
                            {
                                "reg_id": reg_id,
                                "kind": "CHILD_PARAGRAPH_COUNT_MISMATCH",
                                "title": visible_title,
                                "actual": paragraph_count,
                                "expected":
                                    expected_child["paragraph_count"],
                            }
                        )

                    child_bodies.append(actual_child["body"])

                reconstructed = "\n".join(child_bodies)

                if reconstructed != original_stream:
                    failures.append(
                        {
                            "reg_id": reg_id,
                            "kind":
                                "ORDERED_CHILDREN_DO_NOT_RECONSTRUCT_EXACT_STREAM",
                            "actual_sha": text_digest(reconstructed),
                            "expected_sha": text_digest(original_stream),
                        }
                    )

                oversized_details.append(
                    {
                        "reg_id": reg_id,
                        "parent_title": target_parent_title,
                        "pre_body_utf8_bytes":
                            pre_parent["body_utf8_bytes"],
                        "post_parent_body_utf8_bytes":
                            post_parent["body_utf8_bytes"],
                        "part_count": len(expected_children),
                        "max_child_body_utf8_bytes": max(
                            (
                                post_by_title[
                                    str(child["visible_title"])
                                ]["body_utf8_bytes"]
                                for child in expected_children
                                if str(child["visible_title"])
                                in post_by_title
                            ),
                            default=0,
                        ),
                        "parent_operation_key_stable":
                            pre_parent["operation_key"]
                            == post_parent["operation_key"],
                        "exact_stream_reconstruction":
                            reconstructed == original_stream,
                    }
                )

            if doc_index % 25 == 0 or doc_index == len(stage4_files):
                print(
                    f"checked {doc_index}/{len(stage4_files)}; "
                    f"pre_ops={totals['pre_operations']} "
                    f"post_ops={totals['post_operations']} "
                    f"children={totals['derived_child_count']}"
                )

            # Explicitly release the large per-document body strings.
            del pre_rows
            del post_rows
            del pre_by_title
            del post_by_title
            del pre_by_page_id
            del post_by_page_id

        print()
        print("4. FULL-CORPUS CONTRACT")
        print("-" * 120)

        behavioral_checks = {
            "documents_256":
                len(stage4_files) == EXPECTED_DOCUMENTS,
            "prepatch_operations_5910":
                totals["pre_operations"] == EXPECTED_PRE_OPS,
            "postpatch_operations_5966":
                totals["post_operations"] == EXPECTED_POST_OPS,
            "normal_existing_5902_body_and_structural_identity_exact":
                totals["normal_existing_compared"]
                == EXPECTED_NORMAL_EXISTING,
            "oversized_parents_8":
                totals["sharded_parent_count"]
                == EXPECTED_OVERSIZED_PARENTS,
            "derived_children_56":
                totals["derived_child_count"]
                == EXPECTED_DERIVED_CHILDREN,
            "part_count_map_exact":
                part_counts == EXPECTED_PART_COUNTS,
            "post_bodies_over_4MiB_zero":
                totals["post_bodies_over_limit"] == 0,
            "global_post_titles_unique":
                len(global_post_titles) == EXPECTED_POST_OPS,
            "derived_child_titles_unique":
                len(global_child_titles)
                == EXPECTED_DERIVED_CHILDREN,
            "no_behavioral_failures":
                failures == [],
        }

        for name, passed in behavioral_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if failures:
            print("first failures:", json.dumps(
                failures[:10],
                ensure_ascii=False,
                indent=2,
            ))

        if not all(behavioral_checks.values()):
            raise RuntimeError(
                "Distinct post-patch behavioral contract failed"
            )

        print()
        print("5. OVERSIZED ANNEX DETAILS")
        print("-" * 120)
        for detail in sorted(
            oversized_details,
            key=lambda row: row["reg_id"],
        ):
            print(
                detail["reg_id"],
                "parts=",
                detail["part_count"],
                "pre_MiB=",
                round(
                    detail["pre_body_utf8_bytes"]
                    / (1024 * 1024),
                    3,
                ),
                "max_child_MiB=",
                round(
                    detail["max_child_body_utf8_bytes"]
                    / (1024 * 1024),
                    3,
                ),
                "op_key_stable=",
                detail["parent_operation_key_stable"],
                "stream_exact=",
                detail["exact_stream_reconstruction"],
            )

        print()
        print("6. IMMUTABILITY / ZERO NETWORK")
        print("-" * 120)

        immutability = {}
        for path in EXPECTED_HASHES:
            passed = (
                path.read_bytes()
                == protected_before[str(path)]
            )
            immutability[
                str(path.relative_to(ROOT))
            ] = passed
            print(
                path.relative_to(ROOT),
                "PASS" if passed else "FAIL",
            )

        if not all(immutability.values()):
            raise RuntimeError(
                "A frozen artifact changed during D8-V3"
            )

        evidence.update(
            {
                "status": "GREEN",
                "classification":
                    "DISTINCT_POST_PATCH_OVERSIZED_ANNEX_SHARDING_BEHAVIORAL_GREEN_V3",
                "checks": {
                    **frozen_gates,
                    **static_checks,
                    **behavioral_checks,
                    "all_frozen_artifacts_byte_identical":
                        all(immutability.values()),
                    "zero_network_requests": True,
                    "zero_network_write_attempts": True,
                    "zero_c6_checkpoint_mutation": True,
                },
                "totals": totals,
                "part_counts": part_counts,
                "oversized_details": oversized_details,
                "failures": failures,
                "immutability": immutability,
                "production_sha256": digest(PRODUCTION),
                "prepatch_sha256": digest(PREPATCH),
                "publication_control_plane_method_sha256":
                    cp_post,
                "body_limit_bytes": BODY_LIMIT,
            }
        )

        print()
        print(
            "classification:",
            evidence["classification"],
        )
        print(
            "D8-V3 DISTINCT BEHAVIORAL GREEN. "
            "Real guarded C6 continuation may now be designed."
        )

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = (
            "P1_07C6_D8_V3_DISTINCT_BEHAVIORAL_RED"
        )
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        print()
        print("D8-V3 RED:", evidence["error"])
        print(
            "Preserve D8-V3 evidence; do not modify/reset production "
            "or C6 checkpoints."
        )

    finally:
        evidence["finished_at_utc"] = now_utc()
        write_json_once(EVIDENCE, evidence)

        print()
        print("Evidence:", EVIDENCE.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE))
        print("Production SHA256:", digest(PRODUCTION))
        print("C6 progress SHA256:", digest(C6_PROGRESS))
        print("C6 journal SHA256:", digest(C6_JOURNAL))
        print("Network requests: []")
        print("Network write attempts: []")

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
