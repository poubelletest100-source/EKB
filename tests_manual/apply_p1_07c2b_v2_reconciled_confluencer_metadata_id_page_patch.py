from __future__ import annotations

"""
P1-07C2B V2 — RECONCILED GUARDED CONFLUENCER IDENTITY + METADATA-TABLE PATCH

Applies the reconciled Confluence publication contract established by:
- C1E  : sealed real Stage4 GREEN;
- C2A4 : logical-page identity CLEAN PRODUCT RED;
- C2A5 V2 : one-page-per-Article + metadata-table CLEAN PRODUCT RED.

Production contract:
- keep the POC hierarchy Root > Regulation > level 1 > legal page;
- Article identity = metadata.id;
- Article_number remains a legal/display label;
- missing/blank metadata.content_type means Article;
- proven sibling FORMEX Annex fragments coalesce into one logical Annex page;
- page title = Article_Title, then Article_number, then internal key fallback;
- stable metadata table first, then the same escaped chunk text;
- multi-object page order = source-object encounter order, then chunk_index;
- no Confluence/network/Stage4 call from this applicator.

V1 stopped safely PRE-WRITE because its provenance smoke compared an HTML
value containing <br/> against the same metadata.id with a raw newline. V2
freezes and reuses the exact same candidate bytes; only that applicator oracle
is reconciled.

Do not rerun after a successful production write.
"""

import ast
from collections import Counter, defaultdict
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
BACKUP = ROOT / "modules" / "confluencer.py.p1_07c2b_v2_pre_patch.bak"
V1_CANDIDATE = ROOT / "tests_manual" / ".p1_07c2b_confluencer_candidate.py"
EXPECTED_V1_CANDIDATE_SHA256 = (
    "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76"
)

WORKTREE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "stage4_worktree"
)

STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

C1E_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1e"
    / "reconciled_full_stage4_green.json"
)

C2A4_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a4"
    / "reconciled_logical_page_identity_clean_red.json"
)

C2A5_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a5_v2"
    / "reconciled_confluence_article_page_metadata_table_clean_red.json"
)

EVIDENCE_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2b_v2"
)

EVIDENCE_JSON = (
    EVIDENCE_DIR
    / "reconciled_patch_evidence.json"
)


EXPECTED_HASHES = {
    "modules/confluencer.py":
        "266e3e46c6cc566b4d9ebf33b8d1a837bb5cf38fc6c8420025ba898a66692805",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c1e_reconciled_full_stage4_green.py":
        "203badda1338780d2e2bbf437cfb8718595900f293711e88dcb57df89b90498a",
    "tests_manual/test_p1_07c2a4_reconciled_logical_page_identity_clean_red.py":
        "decb4ce54a48a1a1b88693f30671c3b986c32556788dd4d6652e1fb47826d9d4",
    "tests_manual/test_p1_07c2a5_v2_reconciled_confluence_article_page_metadata_table_clean_red.py":
        "ab97c934d9d7d9983b8fa64364dcdc8836fc598c208edb29cc8bf99448538bc2",
    "tests_manual/apply_p1_07c2b_confluencer_metadata_id_page_patch.py":
        "1796b545b9afd9ee0ac07fe5a2690a93af12db76dab5ceac434a2b7242f5cc80",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_CHUNKS = 239271
EXPECTED_SOURCE_OBJECTS = 5118
EXPECTED_LOGICAL_PAGES = 5073
EXPECTED_ARTICLE_PAGES = 4580
EXPECTED_ANNEX_PAGES = 293
EXPECTED_PREAMBLE_PAGES = 200
EXPECTED_MULTI_OBJECT_ANNEX_PAGES = 45
EXPECTED_CURRENT_GROUPS = 4861
EXPECTED_CURRENT_TO_TARGET_DELTA = 212

AIFMD_DOCUMENT = "02011L0061-20260416"
AIFMD_ARTICLE_NUMBER = "069A"


OLD_BLOCK = r"""def _build_article_body(chunks: List[Dict]) -> str:
    parts = []

    for chunk in sorted(
        chunks,
        key=lambda c: int(c.get("metadata", {}).get("chunk_index", 0)),
    ):
        text = html.escape(chunk.get("text", ""))
        parts.append(f"<p>{text.replace(chr(10), '<br/>')}</p>")

    return "\n".join(parts)


def _group_chunks_by_article(chunks: List[Dict]) -> Dict[str, List[Dict]]:
    grouped: Dict[str, List[Dict]] = {}

    for chunk in chunks:
        article = str(
            chunk.get("metadata", {}).get("Article_number", "Unknown")
        )
        grouped.setdefault(article, []).append(chunk)

    return grouped
"""


NEW_BLOCK = r"""_PAGE_METADATA_EXCLUDED_KEYS = {
    "chunk_index",
    "chunk_total",
    "source_char_start",
    "source_char_end",
    "legal_address_occurrences",
}


def _logical_content_type(metadata: Dict) -> str:
    # Historical Stage3 contract: missing/blank content_type means Article.
    return str(
        metadata.get("content_type", "article")
        or "article"
    ).strip().casefold()


def _source_file_from_metadata_id(metadata_id: str) -> str:
    return (
        str(metadata_id or "")
        .split(" > ", 1)[0]
        .splitlines()[0]
        .strip()
    )


def _source_sibling_signature(metadata_id: str) -> str:
    value = _source_file_from_metadata_id(metadata_id)

    if value.endswith(".fmx.xml"):
        stem = value[:-len(".fmx.xml")]
        if stem and stem[-1].isdigit():
            return stem[:-1] + "?.fmx.xml"
        return value

    if value.endswith(".xml"):
        stem = value[:-len(".xml")]
        if stem and stem[-1].isdigit():
            return stem[:-1] + "?.xml"

    return value


def _publication_group_key(chunk: Dict) -> str:
    metadata = chunk.get("metadata", {})
    metadata_id = str(metadata.get("id", "") or "").strip()

    if not metadata_id:
        raise ValueError(
            "Stage4 chunk has no metadata.id for Confluence publication."
        )

    if _logical_content_type(metadata) == "annex":
        level1 = str(metadata.get("level 1", "General") or "General")
        article_number = str(metadata.get("Article_number", "") or "")
        article_title = str(metadata.get("Article_Title", "") or "")

        if article_number and article_title:
            return json.dumps(
                [
                    "ANNEX_LOGICAL_PAGE",
                    level1,
                    article_number,
                    article_title,
                    _source_sibling_signature(metadata_id),
                ],
                ensure_ascii=False,
                separators=(",", ":"),
            )

    return metadata_id


def _page_metadata_rows(chunks: List[Dict]) -> List[tuple[str, str]]:
    if not chunks:
        return []

    first_metadata = chunks[0].get("metadata", {})
    rows: List[tuple[str, str]] = []

    object_ids: List[str] = []
    source_files: List[str] = []

    for chunk in chunks:
        metadata = chunk.get("metadata", {})

        metadata_id = str(metadata.get("id", "") or "")
        if metadata_id and metadata_id not in object_ids:
            object_ids.append(metadata_id)

        source = str(metadata.get("source", "") or "")
        if source and source not in source_files:
            source_files.append(source)

    for key, value in first_metadata.items():
        if key in _PAGE_METADATA_EXCLUDED_KEYS:
            continue

        if key == "id":
            rendered = "\n".join(object_ids)
        elif key == "source" and source_files:
            rendered = "\n".join(source_files)
        elif isinstance(value, (dict, list, tuple, set)):
            rendered = json.dumps(
                value,
                ensure_ascii=False,
                sort_keys=True,
                default=str,
            )
        else:
            rendered = str(value if value is not None else "")

        rows.append((str(key), rendered))

    if not any(key == "id" for key, _ in rows):
        rows.insert(0, ("id", "\n".join(object_ids)))

    return rows


def _build_article_body(chunks: List[Dict]) -> str:
    if not chunks:
        return ""

    rows = _page_metadata_rows(chunks)

    metadata_rows = []
    for key, value in rows:
        key_html = html.escape(key)
        value_html = html.escape(value).replace(chr(10), "<br/>")
        metadata_rows.append(
            f"<tr><th>{key_html}</th><td>{value_html}</td></tr>"
        )

    metadata_table = (
        "<table><tbody>\n"
        + "\n".join(metadata_rows)
        + "\n</tbody></table>"
    )

    object_order: Dict[str, int] = {}

    for chunk in chunks:
        metadata_id = str(
            chunk.get("metadata", {}).get("id", "")
            or ""
        )
        if metadata_id not in object_order:
            object_order[metadata_id] = len(object_order)

    indexed_chunks = list(enumerate(chunks))
    ordered_chunks = sorted(
        indexed_chunks,
        key=lambda item: (
            object_order[
                str(
                    item[1].get("metadata", {}).get("id", "")
                    or ""
                )
            ],
            int(
                item[1].get("metadata", {}).get("chunk_index", 0)
            ),
            item[0],
        ),
    )

    parts = [metadata_table]

    for _, chunk in ordered_chunks:
        text = html.escape(chunk.get("text", ""))
        parts.append(f"<p>{text.replace(chr(10), '<br/>')}</p>")

    return "\n".join(parts)


def _group_chunks_by_article(chunks: List[Dict]) -> Dict[str, List[Dict]]:
    grouped: Dict[str, List[Dict]] = {}

    for chunk in chunks:
        page_key = _publication_group_key(chunk)
        grouped.setdefault(page_key, []).append(chunk)

    return grouped
"""


OLD_PUBLISH_LOOP = r"""        for art_num, art_chunks in _group_chunks_by_article(level_chunks).items():
            title = str(
                art_chunks[0].get("metadata", {}).get("Article_Title")
                or art_num
            )[:240]

            try:
                _, action = client.create_or_update_page(
                    title,
                    _build_article_body(art_chunks),
                    level_page_id,
                )
                stats[action] += 1
            except Exception as exc:
                print(f"[confluence] Échec article {title}: {exc}")
                stats["failed"] += 1
"""


NEW_PUBLISH_LOOP = r"""        for page_key, page_chunks in _group_chunks_by_article(level_chunks).items():
            page_metadata = page_chunks[0].get("metadata", {})
            title = str(
                page_metadata.get("Article_Title")
                or page_metadata.get("Article_number")
                or page_key
            )[:240]

            try:
                _, action = client.create_or_update_page(
                    title,
                    _build_article_body(page_chunks),
                    level_page_id,
                )
                stats[action] += 1
            except Exception as exc:
                print(f"[confluence] Échec article {title}: {exc}")
                stats["failed"] += 1
"""


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def parse_sums() -> dict[str, str]:
    result = {}

    for line_number, line in enumerate(
        STAGE4_SUMS.read_text(
            encoding="utf-8"
        ).splitlines(),
        start=1,
    ):
        if not line.strip():
            continue

        if "  " not in line:
            raise RuntimeError(
                f"Invalid Stage4 checksum line {line_number}: {line!r}"
            )

        hash_value, relative = line.split("  ", 1)
        relative = relative.strip().replace("\\", "/")

        if relative in result:
            raise RuntimeError(
                f"Duplicate Stage4 checksum path: {relative}"
            )

        result[relative] = hash_value.strip().lower()

    return result


def verify_stage4(
    expected: dict[str, str],
) -> dict[str, Any]:
    missing = []
    mismatches = []

    for relative, expected_hash in expected.items():
        path = WORKTREE / Path(relative)

        if not path.is_file():
            missing.append(relative)
            continue

        actual = digest(path)

        if actual != expected_hash:
            mismatches.append(
                {
                    "path": relative,
                    "expected": expected_hash,
                    "actual": actual,
                }
            )

    actual_paths = {
        path.relative_to(WORKTREE).as_posix()
        for path in WORKTREE.glob("*/json/*_chunked.json")
        if path.is_file()
    }

    return {
        "entry_count": len(expected),
        "missing": missing,
        "mismatches": mismatches,
        "surface_exact": actual_paths == set(expected),
        "green": (
            len(expected) == EXPECTED_DOCUMENTS
            and not missing
            and not mismatches
            and actual_paths == set(expected)
        ),
    }


def evidence_gate() -> dict[str, Any]:
    required = (
        C1E_EVIDENCE,
        C2A4_EVIDENCE,
        C2A5_V2_EVIDENCE,
    )

    if not all(path.is_file() for path in required):
        return {
            "green": False,
            "reason": "C1E/C2A4/C2A5-V2 evidence missing",
        }

    c1e = load_json(C1E_EVIDENCE)
    c2a4 = load_json(C2A4_EVIDENCE)
    c2a5 = load_json(C2A5_V2_EVIDENCE)

    c1e_checks = c1e.get("checks") or {}
    c2a4_checks = c2a4.get("checks") or {}
    c2a5_checks = c2a5.get("checks") or {}

    c1e_green = (
        c1e.get("phase") == "P1-07C1E"
        and c1e.get("status") == "GREEN"
        and bool(c1e_checks)
        and all(value is True for value in c1e_checks.values())
        and c1e.get("failures") == []
    )

    c2a4_red = (
        c2a4.get("phase") == "P1-07C2A4"
        and c2a4.get("status") == "CLEAN_PRODUCT_RED"
        and c2a4_checks.get("clean_product_red") is True
        and (c2a4.get("totals") or {}).get("source_objects")
        == EXPECTED_SOURCE_OBJECTS
        and (c2a4.get("totals") or {}).get("current_article_number_groups")
        == EXPECTED_CURRENT_GROUPS
        and (c2a4.get("totals") or {}).get("target_logical_pages")
        == EXPECTED_LOGICAL_PAGES
        and (c2a4.get("totals") or {}).get("current_to_target_delta")
        == EXPECTED_CURRENT_TO_TARGET_DELTA
        and (c2a4.get("totals") or {}).get("intended_multi_object_logical_pages")
        == EXPECTED_MULTI_OBJECT_ANNEX_PAGES
    )

    c2a5_red = (
        c2a5.get("phase") == "P1-07C2A5-V2"
        and c2a5.get("status") == "CLEAN_PRODUCT_RED"
        and c2a5_checks.get("clean_product_red") is True
        and c2a5_checks.get("logical_pages_5073_exact") is True
        and c2a5_checks.get("article_pages_4580_exact") is True
        and c2a5_checks.get("annex_pages_293_exact") is True
        and c2a5_checks.get("preamble_pages_200_exact") is True
        and c2a5_checks.get("all_article_pages_are_one_metadata_id") is True
        and c2a5_checks.get("aifmd_069A_is_two_article_pages") is True
        and c2a5_checks.get("target_metadata_table_first_green") is True
        and c2a5.get("production_code_modified") is False
        and c2a5.get("confluence_write_invoked") is False
    )

    return {
        "green": c1e_green and c2a4_red and c2a5_red,
        "c1e_green": c1e_green,
        "c2a4_clean_red": c2a4_red,
        "c2a5_v2_clean_red": c2a5_red,
        "evidence_sha256": {
            "c1e": digest(C1E_EVIDENCE),
            "c2a4": digest(C2A4_EVIDENCE),
            "c2a5_v2": digest(C2A5_V2_EVIDENCE),
        },
    }


def normalized_source_bytes(
    raw: bytes,
) -> tuple[str, str]:
    text = raw.decode("utf-8")

    if "\r\n" in text:
        newline = "\r\n"
    else:
        newline = "\n"

    normalized = (
        text.replace("\r\n", "\n")
        .replace("\r", "\n")
    )

    return normalized, newline


def render_source_bytes(
    normalized: str,
    newline: str,
) -> bytes:
    return normalized.replace(
        "\n",
        newline,
    ).encode("utf-8")


def make_candidate(
    production_raw: bytes,
) -> tuple[bytes, dict[str, Any]]:
    normalized, newline = normalized_source_bytes(
        production_raw
    )

    old_block_count = normalized.count(OLD_BLOCK)
    new_block_count = normalized.count(NEW_BLOCK)
    old_publish_count = normalized.count(OLD_PUBLISH_LOOP)
    new_publish_count = normalized.count(NEW_PUBLISH_LOOP)

    if not (
        old_block_count == 1
        and new_block_count == 0
        and old_publish_count == 1
        and new_publish_count == 0
    ):
        raise RuntimeError(
            "Exact patch anchors not established: "
            f"old_block={old_block_count}, "
            f"new_block={new_block_count}, "
            f"old_publish={old_publish_count}, "
            f"new_publish={new_publish_count}"
        )

    candidate = normalized.replace(
        OLD_BLOCK,
        NEW_BLOCK,
        1,
    )

    candidate = candidate.replace(
        OLD_PUBLISH_LOOP,
        NEW_PUBLISH_LOOP,
        1,
    )

    return (
        render_source_bytes(
            candidate,
            newline,
        ),
        {
            "newline":
                repr(
                    newline
                ),
            "old_block_count":
                old_block_count,
            "new_block_count_before":
                new_block_count,
            "old_publish_count":
                old_publish_count,
            "new_publish_count_before":
                new_publish_count,
        },
    )


def top_level_named_nodes(
    source: str,
) -> dict[str, str]:
    tree = ast.parse(source)

    result = {}

    for node in tree.body:
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        ):
            result[
                f"{type(node).__name__}:{node.name}"
            ] = ast.dump(
                node,
                include_attributes=False,
            )

    return result


def ast_isolation(
    before_bytes: bytes,
    after_bytes: bytes,
) -> dict[str, Any]:
    before = before_bytes.decode("utf-8")
    after = after_bytes.decode("utf-8")

    before_nodes = top_level_named_nodes(before)
    after_nodes = top_level_named_nodes(after)

    before_names = set(before_nodes)
    after_names = set(after_nodes)

    added = sorted(
        after_names
        - before_names
    )

    removed = sorted(
        before_names
        - after_names
    )

    changed_existing = sorted(
        name
        for name in (
            before_names
            & after_names
        )
        if before_nodes[name]
        != after_nodes[name]
    )

    expected_added = sorted(
        [
            "FunctionDef:_logical_content_type",
            "FunctionDef:_page_metadata_rows",
            "FunctionDef:_publication_group_key",
            "FunctionDef:_source_file_from_metadata_id",
            "FunctionDef:_source_sibling_signature",
        ]
    )

    expected_changed = sorted(
        [
            "FunctionDef:_build_article_body",
            "FunctionDef:_group_chunks_by_article",
            "FunctionDef:publish_regulation",
        ]
    )

    protected = [
        "FunctionDef:_build_regulation_summary",
        "FunctionDef:publish_all_regulations",
        "FunctionDef:run",
        "ClassDef:ConfluenceClient",
    ]

    protected_green = all(
        name in before_nodes
        and name in after_nodes
        and before_nodes[name]
        == after_nodes[name]
        for name in protected
    )

    return {
        "added_named_nodes":
            added,
        "removed_named_nodes":
            removed,
        "changed_existing_named_nodes":
            changed_existing,
        "protected_nodes_unchanged":
            protected_green,
        "green":
            (
                added == expected_added
                and removed == []
                and changed_existing == expected_changed
                and protected_green
            ),
    }


def load_module(
    path: Path,
    name: str,
):
    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )

    if (
        spec is None
        or spec.loader is None
    ):
        raise RuntimeError(
            f"Unable to build import spec for {path}"
        )

    module = importlib.util.module_from_spec(
        spec
    )

    spec.loader.exec_module(
        module
    )

    return module


def logical_content_type(
    metadata: dict[str, Any],
) -> str:
    return str(
        metadata.get(
            "content_type",
            "article",
        )
        or "article"
    ).strip().casefold()


def group_profile(
    module,
    expected_files: dict[str, str],
) -> dict[str, Any]:
    total_chunks = 0
    total_groups = 0

    article_pages = 0
    annex_pages = 0
    preamble_pages = 0

    article_multi_id_failures = []
    multi_object_groups = []
    title_collisions = []
    aifmd_pages = []

    first_article_group = None
    first_multi_annex_group = None

    for relative in sorted(
        expected_files
    ):
        path = (
            WORKTREE
            / Path(relative)
        )

        chunks = load_json(path)

        if not isinstance(
            chunks,
            list,
        ):
            raise RuntimeError(
                f"Stage4 chunk file not a list: {relative}"
            )

        total_chunks += len(chunks)
        document = path.parent.parent.name

        groups = (
            module
            ._group_chunks_by_article(
                chunks
            )
        )

        total_groups += len(groups)

        level_title_buckets = defaultdict(
            list
        )

        for page_key, page_chunks in groups.items():
            if not page_chunks:
                raise RuntimeError(
                    f"Empty publication group in {document}: {page_key!r}"
                )

            first_metadata = (
                page_chunks[0]
                .get(
                    "metadata",
                    {},
                )
            )

            content_type = (
                logical_content_type(
                    first_metadata
                )
            )

            metadata_ids = []

            for chunk in page_chunks:
                metadata_id = str(
                    chunk.get(
                        "metadata",
                        {},
                    ).get(
                        "id",
                        "",
                    )
                    or ""
                )

                if (
                    metadata_id
                    and metadata_id
                    not in metadata_ids
                ):
                    metadata_ids.append(
                        metadata_id
                    )

            if content_type == "article":
                article_pages += 1

                if len(metadata_ids) != 1:
                    article_multi_id_failures.append(
                        {
                            "document":
                                document,
                            "page_key":
                                page_key,
                            "metadata_ids":
                                metadata_ids,
                        }
                    )

                if first_article_group is None:
                    first_article_group = (
                        document,
                        page_key,
                        page_chunks,
                    )

            elif content_type == "annex":
                annex_pages += 1

            elif content_type == "preamble":
                preamble_pages += 1

            if len(metadata_ids) > 1:
                multi_object_groups.append(
                    {
                        "document":
                            document,
                        "page_key":
                            page_key,
                        "content_type":
                            content_type,
                        "metadata_ids":
                            metadata_ids,
                        "object_count":
                            len(metadata_ids),
                    }
                )

                if (
                    content_type == "annex"
                    and first_multi_annex_group
                    is None
                ):
                    first_multi_annex_group = (
                        document,
                        page_key,
                        page_chunks,
                    )

            level1 = str(
                first_metadata.get(
                    "level 1",
                    "General",
                )
                or "General"
            )

            title = str(
                first_metadata.get(
                    "Article_Title"
                )
                or first_metadata.get(
                    "Article_number"
                )
                or page_key
            )[:240]

            level_title_buckets[
                (
                    level1,
                    title,
                )
            ].append(
                page_key
            )

            if (
                document
                == AIFMD_DOCUMENT
                and str(
                    first_metadata.get(
                        "Article_number",
                        "",
                    )
                    or ""
                ).strip().upper()
                == AIFMD_ARTICLE_NUMBER
                and content_type
                == "article"
            ):
                aifmd_pages.append(
                    {
                        "title":
                            title,
                        "metadata_ids":
                            metadata_ids,
                        "chunk_count":
                            len(
                                page_chunks
                            ),
                    }
                )

        for (
            level1,
            title,
        ), page_keys in (
            level_title_buckets.items()
        ):
            if len(page_keys) > 1:
                title_collisions.append(
                    {
                        "document":
                            document,
                        "level1":
                            level1,
                        "title":
                            title,
                        "page_keys":
                            page_keys,
                    }
                )

    multi_object_distribution = Counter(
        row[
            "object_count"
        ]
        for row in multi_object_groups
    )

    multi_object_content_types = Counter(
        row[
            "content_type"
        ]
        for row in multi_object_groups
    )

    aifmd_green = (
        len(
            aifmd_pages
        )
        == 2
        and sorted(
            row[
                "chunk_count"
            ]
            for row in aifmd_pages
        )
        == [
            1,
            4,
        ]
        and len(
            {
                row[
                    "title"
                ]
                for row in aifmd_pages
            }
        )
        == 2
        and all(
            len(
                row[
                    "metadata_ids"
                ]
            )
            == 1
            for row in aifmd_pages
        )
    )

    profile_green = (
        total_chunks
        == EXPECTED_CHUNKS
        and total_groups
        == EXPECTED_LOGICAL_PAGES
        and article_pages
        == EXPECTED_ARTICLE_PAGES
        and annex_pages
        == EXPECTED_ANNEX_PAGES
        and preamble_pages
        == EXPECTED_PREAMBLE_PAGES
        and article_multi_id_failures
        == []
        and len(
            multi_object_groups
        )
        == EXPECTED_MULTI_OBJECT_ANNEX_PAGES
        and dict(
            multi_object_distribution
        )
        == {
            2:
                EXPECTED_MULTI_OBJECT_ANNEX_PAGES
        }
        and dict(
            multi_object_content_types
        )
        == {
            "annex":
                EXPECTED_MULTI_OBJECT_ANNEX_PAGES
        }
        and title_collisions
        == []
        and aifmd_green
        and first_article_group
        is not None
        and first_multi_annex_group
        is not None
    )

    return {
        "total_chunks":
            total_chunks,
        "logical_pages":
            total_groups,
        "article_pages":
            article_pages,
        "annex_pages":
            annex_pages,
        "preamble_pages":
            preamble_pages,
        "article_multi_id_failure_count":
            len(
                article_multi_id_failures
            ),
        "article_multi_id_failures":
            article_multi_id_failures[
                :50
            ],
        "multi_object_page_count":
            len(
                multi_object_groups
            ),
        "multi_object_distribution":
            dict(
                multi_object_distribution
            ),
        "multi_object_content_types":
            dict(
                multi_object_content_types
            ),
        "title_collision_count":
            len(
                title_collisions
            ),
        "title_collisions":
            title_collisions[
                :50
            ],
        "aifmd_pages":
            aifmd_pages,
        "aifmd_green":
            aifmd_green,
        "first_article_group":
            first_article_group,
        "first_multi_annex_group":
            first_multi_annex_group,
        "green":
            profile_green,
    }


def html_escape(
    value: str,
) -> str:
    import html
    return html.escape(
        value
    )


def body_controls(
    module,
    profile: dict[str, Any],
) -> dict[str, Any]:
    (
        article_document,
        article_key,
        article_chunks,
    ) = profile[
        "first_article_group"
    ]

    (
        annex_document,
        annex_key,
        annex_chunks,
    ) = profile[
        "first_multi_annex_group"
    ]

    article_body = (
        module
        ._build_article_body(
            article_chunks
        )
    )

    annex_body = (
        module
        ._build_article_body(
            annex_chunks
        )
    )

    article_metadata = (
        article_chunks[0]
        .get(
            "metadata",
            {},
        )
    )

    article_id = str(
        article_metadata.get(
            "id",
            "",
        )
        or ""
    )

    article_number = str(
        article_metadata.get(
            "Article_number",
            "",
        )
        or ""
    )

    article_title = str(
        article_metadata.get(
            "Article_Title",
            "",
        )
        or ""
    )

    article_text = str(
        article_chunks[0]
        .get(
            "text",
            "",
        )
        or ""
    )

    annex_ids = []

    for chunk in annex_chunks:
        metadata_id = str(
            chunk.get(
                "metadata",
                {},
            ).get(
                "id",
                "",
            )
            or ""
        )

        if (
            metadata_id
            and metadata_id
            not in annex_ids
        ):
            annex_ids.append(
                metadata_id
            )

    article_table_green = (
        article_body
        .lstrip()
        .startswith(
            "<table><tbody>"
        )
        and "</table>\n<p>"
        in article_body
        and html_escape(
            article_id
        )
        in article_body
        and html_escape(
            article_number
        )
        in article_body
        and html_escape(
            article_title
        )
        in article_body
        and html_escape(
            article_text
        ).replace(
            "\n",
            "<br/>",
        )
        in article_body
        and all(
            f"<th>{key}</th>"
            not in article_body
            for key in (
                "chunk_index",
                "chunk_total",
                "source_char_start",
                "source_char_end",
                "legal_address_occurrences",
            )
        )
    )

    annex_provenance_green = (
        annex_body
        .lstrip()
        .startswith(
            "<table><tbody>"
        )
        and len(
            annex_ids
        )
        == 2
        and all(
            html_escape(
                metadata_id
            ).replace(
                "\n",
                "<br/>",
            )
            in annex_body
            for metadata_id in (
                annex_ids
            )
        )
    )

    return {
        "article_document":
            article_document,
        "article_key":
            article_key,
        "article_table_green":
            article_table_green,
        "annex_document":
            annex_document,
        "annex_key":
            annex_key,
        "annex_source_object_count":
            len(
                annex_ids
            ),
        "annex_provenance_green":
            annex_provenance_green,
        "green":
            (
                article_table_green
                and annex_provenance_green
            ),
    }


def write_evidence(
    payload: dict[str, Any],
) -> None:
    EVIDENCE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    EVIDENCE_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )


def compact_profile(
    profile: dict[str, Any],
) -> dict[str, Any]:
    return {
        key:
            value
        for key, value in profile.items()
        if key
        not in {
            "first_article_group",
            "first_multi_annex_group",
        }
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C2B V2 — RECONCILED GUARDED CONFLUENCER IDENTITY + METADATA-TABLE PATCH"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / EVIDENCE / FORENSIC GATES")
    print("-" * 120)

    hashes_green = True
    hash_rows = {}

    for relative, expected in (
        EXPECTED_HASHES.items()
    ):
        path = (
            ROOT
            / relative
        )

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

        hash_rows[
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

    evidence = evidence_gate()
    stage4_expected = parse_sums()
    stage4_gate = verify_stage4(
        stage4_expected
    )

    v1_candidate_sha = (
        digest(
            V1_CANDIDATE
        )
        if V1_CANDIDATE.is_file()
        else None
    )

    forensic_green = (
        not BACKUP.exists()
        and V1_CANDIDATE.is_file()
        and v1_candidate_sha
        == EXPECTED_V1_CANDIDATE_SHA256
    )

    print(
        "evidence gate:",
        evidence,
    )
    print(
        "Stage4 byte/surface gate:",
        stage4_gate,
    )
    print(
        "V2 pre-patch backup absent:",
        not BACKUP.exists(),
    )
    print(
        "preserved V1 candidate exists:",
        V1_CANDIDATE.is_file(),
    )
    print(
        "preserved V1 candidate SHA256:",
        v1_candidate_sha,
    )
    print(
        "preserved V1 candidate exact:",
        v1_candidate_sha
        == EXPECTED_V1_CANDIDATE_SHA256,
    )

    if not (
        hashes_green
        and evidence[
            "green"
        ]
        and stage4_gate[
            "green"
        ]
        and forensic_green
    ):
        print(
            "P1-07C2B V2: ABORT — frozen pre-patch/V1-candidate contract not established."
        )
        return 2

    print()
    print("2. EXACT CANDIDATE CONSTRUCTION / AST ISOLATION")
    print("-" * 120)

    production_raw = (
        PRODUCTION
        .read_bytes()
    )

    candidate_raw, anchors = (
        make_candidate(
            production_raw
        )
    )

    candidate_sha = sha256(
        candidate_raw
    ).hexdigest()

    preserved_v1_candidate_raw = (
        V1_CANDIDATE
        .read_bytes()
    )

    candidate_exact_v1 = (
        candidate_sha
        == EXPECTED_V1_CANDIDATE_SHA256
        and candidate_raw
        == preserved_v1_candidate_raw
    )

    ast_gate = ast_isolation(
        production_raw,
        candidate_raw,
    )

    print(
        "patch anchors:",
        anchors,
    )
    print(
        "rebuilt candidate SHA256:",
        candidate_sha,
    )
    print(
        "rebuilt candidate == preserved V1 candidate:",
        candidate_exact_v1,
    )
    print(
        "AST isolation:",
        ast_gate,
    )

    if not (
        candidate_exact_v1
        and ast_gate[
            "green"
        ]
    ):
        write_evidence(
            {
                "phase":
                    "P1-07C2B-V2",
                "status":
                    "CANDIDATE_IDENTITY_OR_AST_RED",
                "hashes":
                    hash_rows,
                "evidence_gate":
                    evidence,
                "stage4_gate":
                    stage4_gate,
                "anchors":
                    anchors,
                "candidate_sha256":
                    candidate_sha,
                "expected_v1_candidate_sha256":
                    EXPECTED_V1_CANDIDATE_SHA256,
                "candidate_exact_v1":
                    candidate_exact_v1,
                "ast_isolation":
                    ast_gate,
                "production_written":
                    False,
                "confluence_write_invoked":
                    False,
                "network_used":
                    False,
                "stage4_invoked":
                    False,
            }
        )

        print(
            "P1-07C2B V2: ABORT PRE-WRITE — rebuilt candidate no longer "
            "matches the immutable V1 candidate or AST isolation failed."
        )
        return 2

    print()
    print("3. FULL 256-DOCUMENT PRE-WRITE CANDIDATE CERTIFICATION")
    print("-" * 120)

    candidate_module = load_module(
        V1_CANDIDATE,
        "_p1_07c2b_v2_preserved_candidate",
    )

    profile = group_profile(
        candidate_module,
        stage4_expected,
    )

    controls = body_controls(
        candidate_module,
        profile,
    )

    print(
        "candidate profile:",
        compact_profile(
            profile
        ),
    )

    print(
        "body controls:",
        controls,
    )

    prewrite_green = (
        profile[
            "green"
        ]
        and controls[
            "green"
        ]
    )

    if not prewrite_green:
        write_evidence(
            {
                "phase":
                    "P1-07C2B-V2",
                "status":
                    "CANDIDATE_BEHAVIOR_RED",
                "hashes":
                    hash_rows,
                "evidence_gate":
                    evidence,
                "stage4_gate":
                    stage4_gate,
                "anchors":
                    anchors,
                "candidate_sha256":
                    candidate_sha,
                "ast_isolation":
                    ast_gate,
                "candidate_profile":
                    compact_profile(
                        profile
                    ),
                "body_controls":
                    controls,
                "production_written":
                    False,
                "confluence_write_invoked":
                    False,
                "network_used":
                    False,
                "stage4_invoked":
                    False,
            }
        )

        print(
            "P1-07C2B V2: ABORT PRE-WRITE — candidate behavioral contract failed; "
            "candidate preserved."
        )
        return 2

    print()
    print("4. BACKUP / ATOMIC PRODUCTION WRITE")
    print("-" * 120)

    shutil.copy2(
        PRODUCTION,
        BACKUP,
    )

    backup_sha = digest(
        BACKUP
    )

    if backup_sha != (
        EXPECTED_HASHES[
            "modules/confluencer.py"
        ]
    ):
        print(
            "P1-07C2B V2: ABORT — backup hash mismatch before production write."
        )
        return 2

    temp_production = (
        PRODUCTION.parent
        / (
            PRODUCTION.name
            + ".p1_07c2b_v2.tmp"
        )
    )

    if temp_production.exists():
        raise RuntimeError(
            f"Unexpected temp production path already exists: {temp_production}"
        )

    temp_production.write_bytes(
        candidate_raw
    )

    if digest(
        temp_production
    ) != candidate_sha:
        raise RuntimeError(
            "Temporary production candidate hash mismatch."
        )

    os.replace(
        temp_production,
        PRODUCTION,
    )

    postwrite_sha = digest(
        PRODUCTION
    )

    production_written = (
        postwrite_sha
        == candidate_sha
    )

    print(
        "backup:",
        BACKUP.relative_to(
            ROOT
        ),
    )
    print(
        "backup SHA256:",
        backup_sha,
    )
    print(
        "production SHA256:",
        postwrite_sha,
    )
    print(
        "atomic production write exact:",
        production_written,
    )

    if not production_written:
        write_evidence(
            {
                "phase":
                    "P1-07C2B-V2",
                "status":
                    "POSTWRITE_HASH_RED",
                "candidate_sha256":
                    candidate_sha,
                "backup_sha256":
                    backup_sha,
                "postwrite_sha256":
                    postwrite_sha,
                "production_written":
                    True,
                "confluence_write_invoked":
                    False,
                "network_used":
                    False,
                "stage4_invoked":
                    False,
            }
        )

        print(
            "P1-07C2B V2: POST-WRITE RED — preserve production/backup; "
            "do not silently restore or rerun."
        )
        return 1

    print()
    print("5. POST-WRITE READ-ONLY CERTIFICATION")
    print("-" * 120)

    production_module = load_module(
        PRODUCTION,
        "_p1_07c2b_v2_postwrite",
    )

    post_profile = group_profile(
        production_module,
        stage4_expected,
    )

    post_controls = body_controls(
        production_module,
        post_profile,
    )

    post_ast = ast_isolation(
        BACKUP.read_bytes(),
        PRODUCTION.read_bytes(),
    )

    print(
        "post-write profile:",
        compact_profile(
            post_profile
        ),
    )

    print(
        "post-write body controls:",
        post_controls,
    )

    print(
        "post-write AST isolation:",
        post_ast,
    )

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "evidence_chain_green":
            evidence[
                "green"
            ],
        "stage4_byte_surface_green":
            stage4_gate[
                "green"
            ],
        "candidate_exact_immutable_v1":
            candidate_exact_v1,
        "candidate_ast_isolated":
            ast_gate[
                "green"
            ],
        "candidate_5073_logical_pages":
            profile[
                "logical_pages"
            ]
            == EXPECTED_LOGICAL_PAGES,
        "candidate_4580_article_pages":
            profile[
                "article_pages"
            ]
            == EXPECTED_ARTICLE_PAGES,
        "candidate_293_annex_pages":
            profile[
                "annex_pages"
            ]
            == EXPECTED_ANNEX_PAGES,
        "candidate_200_preamble_pages":
            profile[
                "preamble_pages"
            ]
            == EXPECTED_PREAMBLE_PAGES,
        "candidate_zero_article_identity_merges":
            profile[
                "article_multi_id_failure_count"
            ]
            == 0,
        "candidate_exact_45_multi_object_annex_pages":
            (
                profile[
                    "multi_object_page_count"
                ]
                == EXPECTED_MULTI_OBJECT_ANNEX_PAGES
                and profile[
                    "multi_object_content_types"
                ]
                == {
                    "annex":
                        EXPECTED_MULTI_OBJECT_ANNEX_PAGES
                }
            ),
        "candidate_zero_page_title_collisions":
            profile[
                "title_collision_count"
            ]
            == 0,
        "candidate_aifmd_069A_two_pages":
            profile[
                "aifmd_green"
            ],
        "candidate_metadata_table_first":
            controls[
                "article_table_green"
            ],
        "candidate_multi_annex_provenance_table":
            controls[
                "annex_provenance_green"
            ],
        "backup_exact":
            backup_sha
            == EXPECTED_HASHES[
                "modules/confluencer.py"
            ],
        "production_write_exact":
            production_written,
        "postwrite_sha_matches_candidate":
            postwrite_sha
            == candidate_sha,
        "postwrite_ast_isolated":
            post_ast[
                "green"
            ],
        "postwrite_behavior_matches_candidate":
            (
                post_profile[
                    "green"
                ]
                and post_controls[
                    "green"
                ]
                and compact_profile(
                    post_profile
                )
                == compact_profile(
                    profile
                )
            ),
        "no_confluence_write":
            True,
        "no_network":
            True,
        "stage4_not_invoked":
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

    payload = {
        "phase":
            "P1-07C2B-V2",
        "status":
            (
                "PATCH_APPLIED_GUARDED_GREEN"
                if not failures
                else "POSTWRITE_BEHAVIOR_RED"
            ),
        "checks":
            checks,
        "failures":
            failures,
        "prepatch_confluencer_sha256":
            EXPECTED_HASHES[
                "modules/confluencer.py"
            ],
        "backup_confluencer_sha256":
            backup_sha,
        "preserved_v1_candidate_sha256":
            v1_candidate_sha,
        "candidate_exact_immutable_v1":
            candidate_exact_v1,
        "candidate_confluencer_sha256":
            candidate_sha,
        "postpatch_confluencer_sha256":
            postwrite_sha,
        "evidence_gate":
            evidence,
        "stage4_gate":
            stage4_gate,
        "patch_anchors":
            anchors,
        "ast_isolation":
            ast_gate,
        "postwrite_ast_isolation":
            post_ast,
        "candidate_profile":
            compact_profile(
                profile
            ),
        "postwrite_profile":
            compact_profile(
                post_profile
            ),
        "body_controls":
            controls,
        "postwrite_body_controls":
            post_controls,
        "production_written":
            True,
        "confluence_write_invoked":
            False,
        "network_used":
            False,
        "stage4_invoked":
            False,
        "stage4_worktree_modified":
            False,
    }

    write_evidence(
        payload
    )

    if failures:
        print(
            "P1-07C2B V2: POST-WRITE RED — production has been written; preserve "
            "production, backup, candidate and evidence. Do not rerun or silently restore."
        )
        return 1

    print(
        "Evidence:",
        EVIDENCE_JSON.relative_to(
            ROOT
        ),
    )
    print(
        "Production code modified:",
        True,
    )
    print(
        "Confluence write invoked:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )
    print(
        "P1-07C2B V2: PATCH APPLIED / GUARDED GREEN — confluencer now keeps the "
        "POC hierarchy while using metadata.id as Article identity, preserving "
        "exactly 45 proven sibling-Annex logical pages, producing the reconciled "
        "5,073-page corpus with zero same-parent title collisions, and rendering "
        "a stable metadata table above page text. A distinct post-patch behavioral "
        "GREEN harness is still required before any real Confluence publication."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
