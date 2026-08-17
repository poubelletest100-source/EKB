# P1-07C6-D7-V2 — GUARDED GENERIC OVERSIZED-ANNEX SHARDING PRODUCT PATCH
#
# LOCAL PRODUCT PATCH ONLY.
# NO Confluence HTTP calls.
# NO C6 checkpoint mutation.
#
# Authorized by D4-V2, D5 and D6.
# Current production must be SHA256:
# 499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821
#
# Target:
# - <=4 MiB current pages byte-identical;
# - 8 oversized Annex parent/index pages;
# - 56 deterministic Part children;
# - 5966 total operations;
# - all bodies <=4 MiB.
#
# Patch applicator GREEN is not the distinct D8 behavioral GREEN.

from __future__ import annotations

import ast
import importlib.util
import json
import os
from pathlib import Path
from hashlib import sha256
import shutil
import sys
import tempfile
import textwrap
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
BACKUP = (
    ROOT / "modules"
    / "confluencer.py.p1_07c6_d7_v2_pre_oversized_annex_sharding.bak"
)
CANDIDATE = (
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
D5_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d5"
    / "full_corpus_confluence_body_size_audit.json"
)

C6_PROGRESS = ROOT / "tests_manual" / "test_p1_07c6" / "progress.json"
C6_JOURNAL = ROOT / "tests_manual" / "test_p1_07c6" / "mutation_journal.jsonl"

D7_V1_HARNESS = (
    ROOT / "tests_manual"
    / "apply_p1_07c6_d7_guarded_oversized_annex_sharding_patch.py"
)
D7_V1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d7"
    / "guarded_oversized_annex_sharding_patch.json"
)
D7_V1_BACKUP = (
    ROOT / "modules"
    / "confluencer.py.p1_07c6_d7_pre_oversized_annex_sharding.bak"
)
D7_V1_CANDIDATE = (
    ROOT / "tests_manual"
    / ".p1_07c6_d7_confluencer_oversized_annex_candidate.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c6_d7_v2"
EVIDENCE = OUTPUT_DIR / "guarded_oversized_annex_sharding_patch.json"

EXPECTED = {
    PRODUCTION:
        "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    STAGE4_SUMS:
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    D6_HARNESS:
        "214e5c9918a9f3e996888ce1bb9c5ab96dee8b266063a442a6c7d9f11ae7ab27",
    D6_EVIDENCE:
        "a81148619f816b12184cf4de4d6da511419e7b504252d2d5f0fd552c04c2870f",
    D6_TARGET:
        "e0740d7d8cbeb2d9d64fc044ce63343395c45be89ceb2d740bb42d51eaeab5bc",
    D5_EVIDENCE:
        "7ee47902bf6462251eee9973b167e4e10215491182e91c55f6eb1ac7e6710990",
    C6_PROGRESS:
        "35bb6304f3addc20d843ef0215e33b121155a75acafd0443a1cbb3e2f7bcef6e",
    C6_JOURNAL:
        "e8dcff49f0f23eb69e1e3b513387dc7609c05ef93621dc1a5d482c8c0a5e38e9",
    D7_V1_HARNESS:
        "f7137a61cbf9957b97b38863436ba8b82661b6e6daa97da251a5aa4ec7ab2596",
    D7_V1_EVIDENCE:
        "bd58013dc8a843b4ac99aa09012c776c88997d6f83c8438cd60d931b1dfcf231",
}

EXPECTED_DOCS = 256
EXPECTED_PRE_OPS = 5910
EXPECTED_SHARDED_PARENTS = 8
EXPECTED_CHILDREN = 56
EXPECTED_POST_OPS = 5966
LIMIT = 4 * 1024 * 1024

ADDED_HELPERS = {
    "_oversized_annex_utf8_size",
    "_oversized_annex_components",
    "_oversized_annex_split_paragraphs",
    "_oversized_annex_visible_part_title",
    "_oversized_annex_base_part_title",
    "_oversized_annex_parent_body",
    "_oversized_annex_publication_plan",
}

HELPER_BLOCK = r'''
_OVERSIZED_ANNEX_BODY_LIMIT_BYTES = 4 * 1024 * 1024


def _oversized_annex_utf8_size(value):
    return len(str(value).encode("utf-8"))


def _oversized_annex_components(chunks):
    body = _build_article_body(chunks)
    marker = "\n<p>"
    marker_index = body.find(marker)

    if marker_index < 0:
        raise ValueError(
            "Oversized Annex body has no generated chunk paragraph boundary."
        )

    metadata_prefix = body[: marker_index + 1]
    paragraph_stream = body[marker_index + 1 :]
    paragraphs = paragraph_stream.split("\n")

    if (
        not paragraphs
        or any(
            not paragraph.startswith("<p>")
            or not paragraph.endswith("</p>")
            for paragraph in paragraphs
        )
    ):
        raise ValueError(
            "Oversized Annex body is not an exact newline-separated "
            "generated paragraph stream."
        )

    if metadata_prefix + "\n".join(paragraphs) != body:
        raise ValueError(
            "Oversized Annex body decomposition is not byte-exact."
        )

    return body, metadata_prefix, paragraphs


def _oversized_annex_split_paragraphs(
    paragraphs,
    threshold_bytes=_OVERSIZED_ANNEX_BODY_LIMIT_BYTES,
):
    groups = []
    current = []

    for paragraph in paragraphs:
        if _oversized_annex_utf8_size(paragraph) > threshold_bytes:
            raise ValueError(
                "A single generated legal chunk paragraph exceeds the "
                "oversized Annex body threshold."
            )

        candidate = (
            paragraph
            if not current
            else "\n".join(current + [paragraph])
        )

        if (
            current
            and _oversized_annex_utf8_size(candidate) > threshold_bytes
        ):
            groups.append(current)
            current = [paragraph]
        else:
            current.append(paragraph)

    if current:
        groups.append(current)

    if not groups:
        raise ValueError("Oversized Annex sharding produced zero parts.")

    return groups


def _oversized_annex_visible_part_title(
    parent_visible_title,
    reg_id,
    part_index,
):
    reg_id = str(reg_id)
    suffix = " — " + reg_id
    parent_visible_title = str(parent_visible_title)

    if not parent_visible_title.endswith(suffix):
        raise ValueError(
            "Oversized Annex parent visible title does not preserve reg_id suffix."
        )

    base = parent_visible_title[: -len(suffix)]
    part_suffix = " — Part " + f"{int(part_index):03d}" + " — " + reg_id
    candidate = base + part_suffix

    if len(candidate) <= 255:
        return candidate

    room = 255 - len(part_suffix) - 1

    if room < 1:
        raise ValueError(
            "Oversized Annex Part suffix leaves no room for a visible title."
        )

    return base[:room].rstrip() + "…" + part_suffix


def _oversized_annex_base_part_title(
    parent_visible_title,
    reg_id,
    part_index,
):
    visible = _oversized_annex_visible_part_title(
        parent_visible_title,
        reg_id,
        part_index,
    )
    suffix = " — " + str(reg_id)

    if not visible.endswith(suffix):
        raise ValueError(
            "Oversized Annex Part title lost exact reg_id suffix."
        )

    return visible[: -len(suffix)]


def _oversized_annex_parent_body(
    metadata_prefix,
    part_visible_titles,
):
    lines = [
        str(metadata_prefix).rstrip("\n"),
        "<p><strong>Oversized Annex publication</strong></p>",
        (
            "<p>The legal text of this Annex is preserved in "
            + str(len(part_visible_titles))
            + " ordered child pages.</p>"
        ),
        "<ol>",
    ]

    for title in part_visible_titles:
        lines.append("<li>" + str(title) + "</li>")

    lines.append("</ol>")
    return "\n".join(lines)


def _oversized_annex_publication_plan(
    page_chunks,
    title,
    reg_id,
):
    if not page_chunks:
        return None

    page_metadata = page_chunks[0].get("metadata", {})

    if _logical_content_type(page_metadata) != "annex":
        return None

    body, metadata_prefix, paragraphs = _oversized_annex_components(
        page_chunks
    )

    if (
        _oversized_annex_utf8_size(body)
        <= _OVERSIZED_ANNEX_BODY_LIMIT_BYTES
    ):
        return None

    groups = _oversized_annex_split_paragraphs(paragraphs)
    parent_visible_title = _confluence_visible_title(title, reg_id)

    children = []
    visible_titles = []

    for part_index, group in enumerate(groups, start=1):
        visible_title = _oversized_annex_visible_part_title(
            parent_visible_title,
            reg_id,
            part_index,
        )
        base_title = _oversized_annex_base_part_title(
            parent_visible_title,
            reg_id,
            part_index,
        )
        child_body = "\n".join(group)

        if (
            _oversized_annex_utf8_size(child_body)
            > _OVERSIZED_ANNEX_BODY_LIMIT_BYTES
        ):
            raise ValueError(
                "Oversized Annex child body exceeds configured threshold."
            )

        visible_titles.append(visible_title)
        children.append(
            {
                "part_index": part_index,
                "base_title": base_title,
                "visible_title": visible_title,
                "body": child_body,
            }
        )

    if "\n".join(
        child["body"]
        for child in children
    ) != "\n".join(paragraphs):
        raise ValueError(
            "Oversized Annex children do not reconstruct the exact "
            "legal paragraph stream."
        )

    return {
        "parent_body": _oversized_annex_parent_body(
            metadata_prefix,
            visible_titles,
        ),
        "children": children,
    }
'''.strip("\n")


NEW_LOOP_BODY = r'''
for page_key, page_chunks in _group_chunks_by_article(level_chunks).items():
    page_metadata = page_chunks[0].get("metadata", {})
    title = str(
        page_metadata.get("Article_Title")
        or page_metadata.get("Article_number")
        or page_key
    )[:240]

    try:
        oversized_plan = _oversized_annex_publication_plan(
            page_chunks,
            title,
            reg_id,
        )

        if oversized_plan is None:
            _, action = client.create_or_update_page(
                title,
                _build_article_body(page_chunks),
                level_page_id,
            )
            stats[action] += 1
        else:
            annex_page_id, action = client.create_or_update_page(
                title,
                oversized_plan["parent_body"],
                level_page_id,
            )
            stats[action] += 1

            for child in oversized_plan["children"]:
                _, action = client.create_or_update_page(
                    child["base_title"],
                    child["body"],
                    annex_page_id,
                )
                stats[action] += 1
    except Exception as exc:
        print(f"[confluence] Échec article {title}: {exc}")
        stats["failed"] += 1
'''.strip("\n")


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise RuntimeError("Non-object JSONL row: " + str(path))
                rows.append(value)
    return rows


def write_evidence(payload: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if EVIDENCE.exists():
        raise RuntimeError("Refusing to overwrite D7-V2 evidence")
    EVIDENCE.write_text(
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


def top_functions(source: str) -> dict[str, ast.AST]:
    tree = ast.parse(source)
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def top_classes(source: str) -> dict[str, ast.ClassDef]:
    tree = ast.parse(source)
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.ClassDef)
    }


def class_methods(node: ast.ClassDef) -> dict[str, ast.AST]:
    return {
        child.name: child
        for child in node.body
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def node_source(source: str, node: ast.AST) -> str:
    value = ast.get_source_segment(source, node)
    if value is None:
        raise RuntimeError("Could not recover AST source segment")
    return value


def node_hash(source: str, node: ast.AST) -> str:
    return text_digest(node_source(source, node))


def statement_line_offsets(
    source: str,
    node: ast.AST,
) -> tuple[int, int]:
    """
    Return a splice covering complete physical lines occupied by a statement.

    D7-V1 started the splice at node.col_offset while source[:start] already
    retained the leading indentation on that physical line. The replacement
    then re-injected that indentation, double-indenting the first line and
    producing the immutable D7-V1 IndentationError.

    V2 splices from column 0 of the first physical line through the complete
    final physical line. This also avoids relying on AST UTF-8 byte columns
    as Python string character offsets.
    """
    if (
        not hasattr(node, "lineno")
        or not hasattr(node, "end_lineno")
        or node.end_lineno is None
    ):
        raise RuntimeError("AST node has no complete source line positions")

    lines = source.splitlines(keepends=True)

    if not (1 <= node.lineno <= len(lines)):
        raise RuntimeError("Invalid AST start line")
    if not (node.lineno <= node.end_lineno <= len(lines)):
        raise RuntimeError("Invalid AST end line")

    start = sum(len(line) for line in lines[: node.lineno - 1])
    end = sum(len(line) for line in lines[: node.end_lineno])

    return start, end


def find_publish_page_loop(source: str) -> ast.For:
    publish = top_functions(source).get("publish_regulation")
    if publish is None:
        raise RuntimeError("publish_regulation missing")

    matches = []

    for node in ast.walk(publish):
        if not isinstance(node, ast.For):
            continue

        target = node.target
        if not (
            isinstance(target, ast.Tuple)
            and len(target.elts) == 2
            and all(isinstance(item, ast.Name) for item in target.elts)
            and [item.id for item in target.elts]
            == ["page_key", "page_chunks"]
        ):
            continue

        iterator = node.iter
        if not (
            isinstance(iterator, ast.Call)
            and isinstance(iterator.func, ast.Attribute)
            and iterator.func.attr == "items"
            and isinstance(iterator.func.value, ast.Call)
            and isinstance(iterator.func.value.func, ast.Name)
            and iterator.func.value.func.id == "_group_chunks_by_article"
        ):
            continue

        matches.append(node)

    if len(matches) != 1:
        raise RuntimeError(
            "Expected exactly one publish page loop, got "
            + str(len(matches))
        )

    return matches[0]


def protected_hashes(source: str) -> dict[str, str]:
    funcs = top_functions(source)
    classes = top_classes(source)
    result = {}

    for name in [
        "_build_article_body",
        "_group_chunks_by_article",
        "_publication_group_key",
        "_page_metadata_rows",
        "_logical_content_type",
        "_control_plane_operation_key",
        "_confluence_visible_title",
    ]:
        node = funcs.get(name)
        if node is None:
            raise RuntimeError("Protected function missing: " + name)
        result["function:" + name] = node_hash(source, node)

    for cls_name in [
        "PublicationControlPlane",
        "_ConfluenceVisibleTitleClientAdapter",
        "_ControlPlaneClientAdapter",
        "ConfluenceClient",
    ]:
        cls = classes.get(cls_name)
        if cls is None:
            raise RuntimeError("Protected class missing: " + cls_name)

        for method_name, method in class_methods(cls).items():
            result[
                "class:" + cls_name + ":" + method_name
            ] = node_hash(source, method)

    return result


def build_candidate(source: str) -> tuple[str, dict[str, Any]]:
    funcs_before = top_functions(source)

    collisions = sorted(
        name for name in ADDED_HELPERS
        if name in funcs_before
    )
    if collisions:
        raise RuntimeError(
            "Oversized Annex helpers already exist: " + repr(collisions)
        )

    loop = find_publish_page_loop(source)
    old_loop = node_source(source, loop)
    loop_start, loop_end = statement_line_offsets(source, loop)

    loop_indent = " " * loop.col_offset
    new_loop = textwrap.indent(NEW_LOOP_BODY, loop_indent) + "\n"

    updated = source[:loop_start] + new_loop + source[loop_end:]

    publish_after_loop = top_functions(updated).get("publish_regulation")
    if publish_after_loop is None:
        raise RuntimeError("publish_regulation missing after loop replacement")

    lines = updated.splitlines(keepends=True)
    insert_index = publish_after_loop.lineno - 1
    lines.insert(
        insert_index,
        HELPER_BLOCK + "\n\n\n",
    )
    updated = "".join(lines)

    compile(updated, str(PRODUCTION), "exec")

    funcs_after = top_functions(updated)
    added = set(funcs_after) - set(funcs_before)
    removed = set(funcs_before) - set(funcs_after)

    if added != ADDED_HELPERS:
        raise RuntimeError(
            "Unexpected added top-level functions: "
            + repr(sorted(added))
        )
    if removed:
        raise RuntimeError(
            "Unexpected removed top-level functions: "
            + repr(sorted(removed))
        )

    changed_existing = []
    for name in sorted(set(funcs_before) & set(funcs_after)):
        if node_hash(source, funcs_before[name]) != node_hash(
            updated,
            funcs_after[name],
        ):
            changed_existing.append(name)

    if changed_existing != ["publish_regulation"]:
        raise RuntimeError(
            "Expected only publish_regulation to change among existing "
            "functions, got "
            + repr(changed_existing)
        )

    if protected_hashes(source) != protected_hashes(updated):
        raise RuntimeError("Protected functions/classes changed")

    return updated, {
        "old_publish_loop_sha256": text_digest(old_loop),
        "new_publish_loop_sha256": text_digest(
            node_source(
                updated,
                find_publish_page_loop(updated),
            )
        ),
        "added_helpers": sorted(ADDED_HELPERS),
        "changed_existing_functions": changed_existing,
    }


def import_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not build import spec for " + str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RecordingCP:
    def __init__(self, reg_id: str):
        self.reg_id = reg_id
        self.rows = []
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        page_id = f"D7:{self.reg_id}:{self.counter}"
        self.rows.append(
            {
                "reg_id": self.reg_id,
                "operation_key": str(operation_key),
                "title": str(title),
                "body": str(body),
                "body_utf8_bytes": len(str(body).encode("utf-8")),
                "body_sha256": text_digest(str(body)),
                "parent_id": str(parent_id),
                "page_id": page_id,
            }
        )
        return (page_id, "created")


class Bypass:
    def create_or_update_page(self, *args, **kwargs):
        raise AssertionError("D7 planning bypassed supplied control plane")


def plan_module(module) -> list[dict[str, Any]]:
    rows = []

    files = sorted(STAGE4_ROOT.glob("*/json/*_chunked.json"))
    if len(files) != EXPECTED_DOCS:
        raise RuntimeError("Stage4 document count changed")

    for path in files:
        reg_id = path.parents[1].name
        cp = RecordingCP(reg_id)
        result = module.publish_regulation(
            reg_id=reg_id,
            json_chunked_path=path,
            client=Bypass(),
            root_page_id="65825",
            control_plane=cp,
        )

        if result.get("failed") != 0:
            raise RuntimeError(
                f"Local plan failed for {reg_id}: {result!r}"
            )

        rows.extend(cp.rows)

    return rows


def target_oracle() -> dict[tuple[str, str], dict[str, Any]]:
    parents = {}
    for row in load_jsonl(D6_TARGET):
        key = (
            str(row["reg_id"]),
            str(row["parent_visible_title"]),
        )
        parents[key] = row
    if len(parents) != EXPECTED_SHARDED_PARENTS:
        raise RuntimeError("D6 target does not contain exactly 8 parents")
    return parents


def candidate_behavior_gate(
    pre_rows: list[dict[str, Any]],
    post_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    oracle = target_oracle()

    if len(pre_rows) != EXPECTED_PRE_OPS:
        raise RuntimeError("Prepatch planning no longer yields 5910")
    if len(post_rows) != EXPECTED_POST_OPS:
        raise RuntimeError("Candidate planning does not yield 5966")

    pre_by_title = {
        (row["reg_id"], row["title"]): row
        for row in pre_rows
    }
    post_by_title = {
        (row["reg_id"], row["title"]): row
        for row in post_rows
    }

    if len(pre_by_title) != len(pre_rows):
        raise RuntimeError("Prepatch title identity is not unique")
    if len(post_by_title) != len(post_rows):
        raise RuntimeError("Candidate title identity is not unique")

    parent_keys = set(oracle)
    normal_keys = set(pre_by_title) - parent_keys

    normal_failures = []

    for key in sorted(normal_keys):
        before = pre_by_title[key]
        after = post_by_title.get(key)

        if after is None:
            normal_failures.append(
                {"key": key, "reason": "missing_after"}
            )
            continue

        if (
            before["body"] != after["body"]
            or before["title"] != after["title"]
        ):
            normal_failures.append(
                {"key": key, "reason": "body_or_title_changed"}
            )

    parent_failures = []
    child_failures = []
    child_count = 0

    for key, target in sorted(oracle.items()):
        parent = post_by_title.get(key)
        if parent is None:
            parent_failures.append(
                {"key": key, "reason": "parent_missing"}
            )
            continue

        if (
            parent["body_sha256"]
            != target["target_parent_body_sha256"]
            or parent["body_utf8_bytes"]
            != target["target_parent_body_utf8_bytes"]
        ):
            parent_failures.append(
                {
                    "key": key,
                    "reason": "parent_body_mismatch",
                    "actual_sha": parent["body_sha256"],
                    "expected_sha": target["target_parent_body_sha256"],
                }
            )

        for child in target["children"]:
            child_count += 1
            child_key = (
                str(target["reg_id"]),
                str(child["visible_title"]),
            )
            actual = post_by_title.get(child_key)

            if actual is None:
                child_failures.append(
                    {"key": child_key, "reason": "missing"}
                )
                continue

            if (
                actual["body_sha256"] != child["body_sha256"]
                or actual["body_utf8_bytes"] != child["body_utf8_bytes"]
                or len(actual["title"]) > 255
                or actual["parent_id"] != parent["page_id"]
            ):
                child_failures.append(
                    {
                        "key": child_key,
                        "reason": "body_title_or_parent_mismatch",
                    }
                )

    oversized_post = [
        row
        for row in post_rows
        if row["body_utf8_bytes"] > LIMIT
    ]

    checks = {
        "prepatch_5910_exact": len(pre_rows) == EXPECTED_PRE_OPS,
        "candidate_5966_exact": len(post_rows) == EXPECTED_POST_OPS,
        "normal_5902_title_body_byte_identical":
            len(normal_keys) == 5902 and not normal_failures,
        "exact_8_parent_bodies_match_D6": not parent_failures,
        "exact_56_child_pages_match_D6":
            child_count == EXPECTED_CHILDREN and not child_failures,
        "candidate_all_bodies_lte_4MiB": not oversized_post,
        "candidate_titles_unique": len(post_by_title) == len(post_rows),
        "candidate_titles_lte_255":
            all(len(row["title"]) <= 255 for row in post_rows),
    }

    return {
        "checks": checks,
        "green": all(checks.values()),
        "normal_failures": normal_failures[:20],
        "parent_failures": parent_failures,
        "child_failures": child_failures[:20],
        "post_over_4MiB": [
            {
                "reg_id": row["reg_id"],
                "title": row["title"],
                "body_utf8_bytes": row["body_utf8_bytes"],
            }
            for row in oversized_post
        ],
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
    print("P1-07C6-D7-V2 — GUARDED GENERIC OVERSIZED-ANNEX SHARDING PRODUCT PATCH")
    print("=" * 120)

    evidence = {
        "phase": "P1-07C6-D7-V2",
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "error": None,
        "network_used": False,
        "confluence_write_invoked": False,
        "checkpoint_modified": False,
    }

    protected = list(EXPECTED)
    protected_before = {
        str(path): path.read_bytes()
        for path in protected
    }

    try:
        print()
        print("1. FROZEN RED / CORPUS / C6 STATE")
        print("-" * 120)

        for path, expected_sha in EXPECTED.items():
            actual = digest(path)
            passed = actual == expected_sha
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: " + str(path.relative_to(ROOT))
                )

        d6 = load_json(D6_EVIDENCE)
        d6_gate = (
            d6.get("status") == "RED"
            and d6.get("classification")
            == "CLEAN_PRODUCT_OVERSIZED_ANNEX_SHARDING_RED"
            and d6.get("current_operation_count") == EXPECTED_PRE_OPS
            and d6.get("target_sharded_parent_count")
            == EXPECTED_SHARDED_PARENTS
            and d6.get("target_derived_child_count")
            == EXPECTED_CHILDREN
            and d6.get("target_full_operation_count")
            == EXPECTED_POST_OPS
        )
        print("D6 clean PRODUCT RED semantic gate:", "PASS" if d6_gate else "FAIL")
        if not d6_gate:
            raise RuntimeError("D6 semantic RED gate failed")

        d7_v1 = load_json(D7_V1_EVIDENCE)
        d7_v1_gate = (
            d7_v1.get("status") == "RED"
            and d7_v1.get("classification")
            == "P1_07C6_D7_GUARDED_PATCH_RED"
            and "IndentationError: unexpected indent"
            in str(d7_v1.get("error") or "")
            and d7_v1.get("production_sha256_final")
            == EXPECTED[PRODUCTION]
            and d7_v1.get("backup_sha256_final") is None
            and d7_v1.get("candidate_sha256_final") is None
            and d7_v1.get("network_used") is False
            and d7_v1.get("confluence_write_invoked") is False
            and d7_v1.get("checkpoint_modified") is False
        )
        print(
            "D7-V1 immutable applicator HARNESS RED gate:",
            "PASS" if d7_v1_gate else "FAIL",
        )
        if not d7_v1_gate:
            raise RuntimeError("D7-V1 immutable RED semantic gate failed")

        if D7_V1_BACKUP.exists():
            raise RuntimeError(
                "Historical D7-V1 backup unexpectedly exists; "
                "frozen RED stated no production write"
            )
        if D7_V1_CANDIDATE.exists():
            raise RuntimeError(
                "Historical D7-V1 candidate unexpectedly exists; "
                "frozen RED stated candidate build failed before write"
            )

        if BACKUP.exists():
            raise RuntimeError(
                "D7-V2 production backup already exists; refusing rerun"
            )
        if CANDIDATE.exists():
            raise RuntimeError(
                "D7-V2 candidate already exists; refusing rerun"
            )
        if OUTPUT_DIR.exists():
            raise RuntimeError(
                "D7-V2 evidence directory already exists; refusing rerun"
            )

        print()
        print("2. BUILD GUARDED CANDIDATE")
        print("-" * 120)

        source = PRODUCTION.read_text(encoding="utf-8")
        candidate_source, isolation = build_candidate(source)

        CANDIDATE.write_text(
            candidate_source,
            encoding="utf-8",
            newline="",
        )

        print("candidate SHA256:", digest(CANDIDATE))
        print("added helpers:", isolation["added_helpers"])
        print(
            "changed existing functions:",
            isolation["changed_existing_functions"],
        )

        print()
        print("3. FULL-CORPUS CANDIDATE SELF-CHECK")
        print("-" * 120)

        pre_module = import_module(
            PRODUCTION,
            "_ekb_d7_prepatch_confluencer",
        )
        candidate_module = import_module(
            CANDIDATE,
            "_ekb_d7_candidate_confluencer",
        )

        pre_rows = plan_module(pre_module)
        post_rows = plan_module(candidate_module)

        behavior = candidate_behavior_gate(
            pre_rows,
            post_rows,
        )

        for name, passed in behavior["checks"].items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not behavior["green"]:
            raise RuntimeError(
                "Candidate behavioral self-check failed: "
                + repr(
                    {
                        "normal": behavior["normal_failures"],
                        "parents": behavior["parent_failures"],
                        "children": behavior["child_failures"],
                        "oversized": behavior["post_over_4MiB"],
                    }
                )
            )

        print()
        print("4. GUARDED PRODUCTION WRITE")
        print("-" * 120)

        if digest(PRODUCTION) != EXPECTED[PRODUCTION]:
            raise RuntimeError(
                "Production changed after candidate self-check"
            )

        shutil.copy2(PRODUCTION, BACKUP)

        if digest(BACKUP) != EXPECTED[PRODUCTION]:
            raise RuntimeError("D7 prepatch backup hash mismatch")

        candidate_bytes = CANDIDATE.read_bytes()
        atomic_write(PRODUCTION, candidate_bytes)

        post_sha = digest(PRODUCTION)
        candidate_sha = digest(CANDIDATE)

        print("backup SHA256:", digest(BACKUP))
        print("production SHA256:", post_sha)
        print("candidate SHA256:", candidate_sha)

        if post_sha != candidate_sha:
            raise RuntimeError(
                "Postwrite production does not equal candidate"
            )

        print()
        print("5. POSTWRITE REIMPORT / SELF-CHECK")
        print("-" * 120)

        post_module = import_module(
            PRODUCTION,
            "_ekb_d7_postpatch_confluencer",
        )
        postwrite_rows = plan_module(post_module)
        post_behavior = candidate_behavior_gate(
            pre_rows,
            postwrite_rows,
        )

        for name, passed in post_behavior["checks"].items():
            print("postwrite " + name + ":", "PASS" if passed else "FAIL")

        if not post_behavior["green"]:
            raise RuntimeError(
                "Postwrite production behavioral self-check failed"
            )

        immutable_checks = {}
        for path in protected:
            if path == PRODUCTION:
                continue
            passed = path.read_bytes() == protected_before[str(path)]
            immutable_checks[str(path.relative_to(ROOT))] = passed
            print(
                "immutable",
                path.relative_to(ROOT),
                "PASS" if passed else "FAIL",
            )

        if not all(immutable_checks.values()):
            raise RuntimeError(
                "A frozen non-production artifact changed during D7"
            )

        evidence.update(
            {
                "status": "PATCH_APPLIED_GUARDED_GREEN",
                "classification":
                    "GUARDED_PRODUCT_OVERSIZED_ANNEX_SHARDING_PATCH_GREEN_V2",
                "checks": {
                    **behavior["checks"],
                    **{
                        "backup_exact_prepatch":
                            digest(BACKUP) == EXPECTED[PRODUCTION],
                        "production_equals_candidate":
                            post_sha == candidate_sha,
                        "postwrite_behavior_selfcheck_green":
                            post_behavior["green"],
                        "frozen_nonproduction_artifacts_immutable":
                            all(immutable_checks.values()),
                        "zero_network": True,
                        "zero_confluence_write": True,
                        "zero_checkpoint_mutation": True,
                        "d7_v1_immutable_harness_red_preserved": True,
                    },
                },
                "prepatch_production_sha256": EXPECTED[PRODUCTION],
                "backup_sha256": digest(BACKUP),
                "candidate_sha256": candidate_sha,
                "postpatch_production_sha256": post_sha,
                "isolation": isolation,
                "candidate_behavior": behavior,
                "postwrite_behavior": post_behavior,
                "immutable_checks": immutable_checks,
                "target_counts": {
                    "documents": EXPECTED_DOCS,
                    "prepatch_operations": EXPECTED_PRE_OPS,
                    "sharded_parents": EXPECTED_SHARDED_PARENTS,
                    "derived_children": EXPECTED_CHILDREN,
                    "postpatch_operations": EXPECTED_POST_OPS,
                    "max_body_bytes": LIMIT,
                },
            }
        )

        print()
        print(
            "classification:",
            evidence["classification"],
        )
        print(
            "D7-V2 patch applicator GREEN. "
            "Distinct D8 behavioral certification still required."
        )

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = "P1_07C6_D7_V2_GUARDED_PATCH_RED"
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        print()
        print("D7-V2 RED:", evidence["error"])
        print(
            "Do not repair/reset production automatically. "
            "Preserve evidence and inspect exact stage of failure."
        )

    finally:
        evidence["production_sha256_final"] = (
            digest(PRODUCTION) if PRODUCTION.exists() else None
        )
        evidence["backup_sha256_final"] = (
            digest(BACKUP) if BACKUP.exists() else None
        )
        evidence["candidate_sha256_final"] = (
            digest(CANDIDATE) if CANDIDATE.exists() else None
        )

        write_evidence(evidence)

        print()
        print("Evidence:", EVIDENCE.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE))
        print(
            "Production SHA256 final:",
            evidence["production_sha256_final"],
        )
        print(
            "Backup:",
            BACKUP.relative_to(ROOT)
            if BACKUP.exists()
            else "<none>",
        )
        print("Network used: False")
        print("Confluence writes: False")
        print("C6 checkpoint mutation: False")

    return (
        0
        if evidence["status"] == "PATCH_APPLIED_GUARDED_GREEN"
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
