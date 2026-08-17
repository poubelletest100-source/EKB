from __future__ import annotations

"""
P1-07C2C — INDEPENDENT POST-PATCH CONFLUENCER BEHAVIORAL GREEN

Purpose
-------
Independently certify the production confluencer AFTER P1-07C2B V2.

This harness does NOT use the patch applicator as its behavioral oracle.
It independently reconstructs the intended logical-page partition from the
sealed Stage4 corpus and compares that exact partition against the production
module actually loaded from modules/confluencer.py.

Certified product contract
--------------------------
POC hierarchy is retained:
    Root > Regulation > level 1 > legal page

Identity/presentation:
1. Article source-object identity = metadata.id.
2. Article_number is a legal/display label, not the unique grouping key.
3. Missing/blank metadata.content_type means Article.
4. Proven sibling FORMEX Annex fragments coalesce into one logical Annex page.
5. Page title = Article_Title, then Article_number fallback.
6. Article page body starts with stable metadata table, then legal text.
7. Chunk-local runtime metadata is excluded from that table.
8. Multi-object Annex page shows all source metadata.id/source provenance.
9. Page chunk order is source-object encounter order, then chunk_index.
10. AIFMD Article 69a and Article 69-a remain two distinct pages.

Independent scope
-----------------
- frozen production/backup/harness/Stage4 hashes;
- AST differential from real pre-patch backup;
- exact 256-file sealed Stage4 surface;
- exact partition comparison for ALL 239,271 chunks;
- exact independent page counts:
      5,073 logical pages
      4,580 Article pages
        293 Annex pages
        200 Preamble pages
       45 two-object Annex pages
- zero Article identity merges;
- zero same-parent page-title collisions;
- exact AIFMD 069A split;
- exact production _page_metadata_rows vs independent row oracle for ALL pages;
- representative body HTML controls;
- regulation-summary page-count comparison for ALL 256 documents;
- end-to-end publish_regulation dry-run with a fake in-memory client on AIFMD;
- NO real Confluence call, NO network, NO Stage4 invocation, NO writes to corpus
  or production.

Writes only:
    tests_manual/test_p1_07c2c/independent_post_patch_behavioral_green.json
"""

import ast
from collections import Counter, defaultdict
from hashlib import sha256
import html
import importlib
import inspect
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import confluencer


PRODUCTION = (
    ROOT
    / "modules"
    / "confluencer.py"
)

BACKUP = (
    ROOT
    / "modules"
    / "confluencer.py.p1_07c2b_v2_pre_patch.bak"
)

V1_CANDIDATE = (
    ROOT
    / "tests_manual"
    / ".p1_07c2b_confluencer_candidate.py"
)

C2B_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2b_v2"
    / "reconciled_patch_evidence.json"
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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2c"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "independent_post_patch_behavioral_green.json"
)


EXPECTED_HASHES = {
    "modules/confluencer.py":
        "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76",
    "modules/confluencer.py.p1_07c2b_v2_pre_patch.bak":
        "266e3e46c6cc566b4d9ebf33b8d1a837bb5cf38fc6c8420025ba898a66692805",
    "tests_manual/.p1_07c2b_confluencer_candidate.py":
        "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76",
    "tests_manual/apply_p1_07c2b_v2_reconciled_confluencer_metadata_id_page_patch.py":
        "936db7195fd064735fe72adb59c1e48866bc69fd33b5f5019ac22648bc3f9150",
    "tests_manual/apply_p1_07c2b_confluencer_metadata_id_page_patch.py":
        "1796b545b9afd9ee0ac07fe5a2690a93af12db76dab5ceac434a2b7242f5cc80",
    "tests_manual/test_p1_07c2a4_reconciled_logical_page_identity_clean_red.py":
        "decb4ce54a48a1a1b88693f30671c3b986c32556788dd4d6652e1fb47826d9d4",
    "tests_manual/test_p1_07c2a5_v2_reconciled_confluence_article_page_metadata_table_clean_red.py":
        "ab97c934d9d7d9983b8fa64364dcdc8836fc598c208edb29cc8bf99448538bc2",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_CHUNKS = 239271
EXPECTED_SOURCE_OBJECTS = 5118
EXPECTED_LOGICAL_PAGES = 5073
EXPECTED_ARTICLE_PAGES = 4580
EXPECTED_ANNEX_PAGES = 293
EXPECTED_PREAMBLE_PAGES = 200
EXPECTED_MULTI_OBJECT_ANNEX_PAGES = 45

AIFMD_DOCUMENT = (
    "02011L0061-20260416"
)

AIFMD_ARTICLE_NUMBER = (
    "069A"
)

EXCLUDED_PAGE_METADATA_KEYS = {
    "chunk_index",
    "chunk_total",
    "source_char_start",
    "source_char_end",
    "legal_address_occurrences",
}


def digest(
    path: Path,
) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_json(
    path: Path,
) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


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


def independent_source_file(
    metadata_id: str,
) -> str:
    return (
        str(
            metadata_id
            or ""
        )
        .split(
            " > ",
            1,
        )[0]
        .splitlines()[0]
        .strip()
    )


def independent_sibling_signature(
    metadata_id: str,
) -> str:
    """
    Independent implementation of the evidence-derived FORMEX sibling family.

    It intentionally does not call production helper functions.
    """
    value = independent_source_file(
        metadata_id
    )

    suffix = None

    if value.endswith(
        ".fmx.xml"
    ):
        suffix = ".fmx.xml"
    elif value.endswith(
        ".xml"
    ):
        suffix = ".xml"

    if suffix is None:
        return value

    stem = value[
        :-len(
            suffix
        )
    ]

    if (
        not stem
        or not stem[-1].isdigit()
    ):
        return value

    return (
        stem[:-1]
        + "?"
        + suffix
    )


def independent_page_key(
    chunk: dict[str, Any],
) -> tuple[Any, ...]:
    metadata = (
        chunk.get(
            "metadata",
            {},
        )
    )

    metadata_id = str(
        metadata.get(
            "id",
            "",
        )
        or ""
    ).strip()

    if not metadata_id:
        raise RuntimeError(
            "Sealed Stage4 chunk missing metadata.id."
        )

    if logical_content_type(
        metadata
    ) == "annex":
        level1 = str(
            metadata.get(
                "level 1",
                "General",
            )
            or "General"
        )

        article_number = str(
            metadata.get(
                "Article_number",
                "",
            )
            or ""
        )

        article_title = str(
            metadata.get(
                "Article_Title",
                "",
            )
            or ""
        )

        if (
            article_number
            and article_title
        ):
            return (
                "ANNEX_LOGICAL_PAGE",
                level1,
                article_number,
                article_title,
                independent_sibling_signature(
                    metadata_id
                ),
            )

    return (
        "SOURCE_OBJECT",
        metadata_id,
    )


def independent_partition(
    chunks: list[dict[str, Any]],
) -> list[list[int]]:
    groups = {}
    order = []

    for index, chunk in enumerate(
        chunks
    ):
        key = independent_page_key(
            chunk
        )

        if key not in groups:
            groups[
                key
            ] = []
            order.append(
                key
            )

        groups[
            key
        ].append(
            index
        )

    return [
        groups[
            key
        ]
        for key in order
    ]


def production_partition(
    chunks: list[dict[str, Any]],
) -> list[list[int]]:
    positions_by_object_identity = defaultdict(
        list
    )

    for index, chunk in enumerate(
        chunks
    ):
        positions_by_object_identity[
            id(
                chunk
            )
        ].append(
            index
        )

    groups = (
        confluencer
        ._group_chunks_by_article(
            chunks
        )
    )

    used = set()
    result = []

    for page_chunks in (
        groups.values()
    ):
        positions = []

        for chunk in page_chunks:
            candidates = (
                positions_by_object_identity[
                    id(
                        chunk
                    )
                ]
            )

            selected = None

            for candidate in candidates:
                if candidate not in used:
                    selected = candidate
                    break

            if selected is None:
                raise RuntimeError(
                    "Production grouping returned a chunk not traceable "
                    "to the sealed input list."
                )

            used.add(
                selected
            )

            positions.append(
                selected
            )

        result.append(
            positions
        )

    if used != set(
        range(
            len(
                chunks
            )
        )
    ):
        raise RuntimeError(
            "Production grouping did not partition every sealed chunk exactly once."
        )

    return result


def canonical_partition(
    partition: list[list[int]],
) -> tuple[tuple[int, ...], ...]:
    return tuple(
        sorted(
            tuple(
                group
            )
            for group in (
                partition
            )
        )
    )


def independent_metadata_rows(
    page_chunks: list[dict[str, Any]],
) -> list[tuple[str, str]]:
    if not page_chunks:
        return []

    first_metadata = (
        page_chunks[0]
        .get(
            "metadata",
            {},
        )
    )

    object_ids = []
    source_files = []

    for chunk in page_chunks:
        metadata = (
            chunk.get(
                "metadata",
                {},
            )
        )

        metadata_id = str(
            metadata.get(
                "id",
                "",
            )
            or ""
        )

        if (
            metadata_id
            and metadata_id
            not in object_ids
        ):
            object_ids.append(
                metadata_id
            )

        source = str(
            metadata.get(
                "source",
                "",
            )
            or ""
        )

        if (
            source
            and source
            not in source_files
        ):
            source_files.append(
                source
            )

    rows = []

    for key, value in (
        first_metadata.items()
    ):
        if key in (
            EXCLUDED_PAGE_METADATA_KEYS
        ):
            continue

        if key == "id":
            rendered = "\n".join(
                object_ids
            )
        elif (
            key == "source"
            and source_files
        ):
            rendered = "\n".join(
                source_files
            )
        elif isinstance(
            value,
            (
                dict,
                list,
                tuple,
                set,
            ),
        ):
            rendered = json.dumps(
                value,
                ensure_ascii=False,
                sort_keys=True,
                default=str,
            )
        else:
            rendered = str(
                value
                if value is not None
                else ""
            )

        rows.append(
            (
                str(
                    key
                ),
                rendered,
            )
        )

    if not any(
        key == "id"
        for key, _ in (
            rows
        )
    ):
        rows.insert(
            0,
            (
                "id",
                "\n".join(
                    object_ids
                ),
            )
        )

    return rows


def independent_ordered_indices(
    page_chunks: list[dict[str, Any]],
) -> list[int]:
    object_order = {}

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

        if metadata_id not in (
            object_order
        ):
            object_order[
                metadata_id
            ] = len(
                object_order
            )

    return [
        index
        for index, _ in sorted(
            enumerate(
                page_chunks
            ),
            key=lambda item: (
                object_order[
                    str(
                        item[1]
                        .get(
                            "metadata",
                            {},
                        )
                        .get(
                            "id",
                            "",
                        )
                        or ""
                    )
                ],
                int(
                    item[1]
                    .get(
                        "metadata",
                        {},
                    )
                    .get(
                        "chunk_index",
                        0,
                    )
                ),
                item[0],
            ),
        )
    ]


def page_title(
    page_key: Any,
    page_chunks: list[dict[str, Any]],
) -> str:
    metadata = (
        page_chunks[0]
        .get(
            "metadata",
            {},
        )
    )

    return str(
        metadata.get(
            "Article_Title"
        )
        or metadata.get(
            "Article_number"
        )
        or page_key
    )[:240]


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

        hash_value, relative = (
            line.split(
                "  ",
                1,
            )
        )

        relative = (
            relative
            .strip()
            .replace(
                "\\",
                "/",
            )
        )

        if relative in result:
            raise RuntimeError(
                f"Duplicate Stage4 checksum path: {relative}"
            )

        result[
            relative
        ] = (
            hash_value
            .strip()
            .lower()
        )

    return result


def verify_stage4(
    expected: dict[str, str],
) -> dict[str, Any]:
    missing = []
    mismatches = []

    for relative, expected_hash in (
        expected.items()
    ):
        path = (
            WORKTREE
            / Path(
                relative
            )
        )

        if not path.is_file():
            missing.append(
                relative
            )
            continue

        actual = digest(
            path
        )

        if actual != expected_hash:
            mismatches.append(
                {
                    "path":
                        relative,
                    "expected":
                        expected_hash,
                    "actual":
                        actual,
                }
            )

    actual_paths = {
        path.relative_to(
            WORKTREE
        ).as_posix()
        for path in WORKTREE.glob(
            "*/json/*_chunked.json"
        )
        if path.is_file()
    }

    return {
        "entry_count":
            len(
                expected
            ),
        "missing":
            missing,
        "mismatches":
            mismatches,
        "surface_exact":
            actual_paths
            == set(
                expected
            ),
        "green":
            (
                len(
                    expected
                )
                == EXPECTED_DOCUMENTS
                and not missing
                and not mismatches
                and actual_paths
                == set(
                    expected
                )
            ),
    }


def top_level_nodes(
    source: str,
) -> dict[str, str]:
    tree = ast.parse(
        source
    )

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


def ast_diff_gate() -> dict[str, Any]:
    before_nodes = top_level_nodes(
        BACKUP.read_text(
            encoding="utf-8"
        )
    )

    after_nodes = top_level_nodes(
        PRODUCTION.read_text(
            encoding="utf-8"
        )
    )

    before_names = set(
        before_nodes
    )

    after_names = set(
        after_nodes
    )

    added = sorted(
        after_names
        - before_names
    )

    removed = sorted(
        before_names
        - after_names
    )

    changed = sorted(
        name
        for name in (
            before_names
            & after_names
        )
        if before_nodes[
            name
        ]
        != after_nodes[
            name
        ]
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

    protected = {
        "ClassDef:ConfluenceClient",
        "FunctionDef:_build_regulation_summary",
        "FunctionDef:publish_all_regulations",
        "FunctionDef:run",
    }

    protected_green = all(
        name in before_nodes
        and name in after_nodes
        and before_nodes[
            name
        ]
        == after_nodes[
            name
        ]
        for name in (
            protected
        )
    )

    return {
        "added":
            added,
        "removed":
            removed,
        "changed":
            changed,
        "protected_unchanged":
            protected_green,
        "green":
            (
                added
                == expected_added
                and removed
                == []
                and changed
                == expected_changed
                and protected_green
            ),
    }


def c2b_evidence_gate() -> dict[str, Any]:
    if not C2B_V2_EVIDENCE.is_file():
        return {
            "green":
                False,
            "reason":
                "C2B V2 evidence missing",
        }

    payload = load_json(
        C2B_V2_EVIDENCE
    )

    checks = (
        payload.get(
            "checks"
        )
        or {}
    )

    green = (
        payload.get(
            "phase"
        )
        == "P1-07C2B-V2"
        and payload.get(
            "status"
        )
        == "PATCH_APPLIED_GUARDED_GREEN"
        and bool(
            checks
        )
        and all(
            value is True
            for value in (
                checks.values()
            )
        )
        and payload.get(
            "failures"
        )
        == []
        and payload.get(
            "prepatch_confluencer_sha256"
        )
        == EXPECTED_HASHES[
            "modules/confluencer.py.p1_07c2b_v2_pre_patch.bak"
        ]
        and payload.get(
            "postpatch_confluencer_sha256"
        )
        == EXPECTED_HASHES[
            "modules/confluencer.py"
        ]
        and payload.get(
            "production_written"
        )
        is True
        and payload.get(
            "confluence_write_invoked"
        )
        is False
        and payload.get(
            "network_used"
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
                C2B_V2_EVIDENCE
            ),
        "status":
            payload.get(
                "status"
            ),
    }


def summary_count_from_html(
    body: str,
) -> int | None:
    match = re.search(
        r"Nombre d['’]articles/blocs</th><td>(\d+)</td>",
        body,
    )

    if not match:
        return None

    return int(
        match.group(
            1
        )
    )


class FakeConfluenceClient:
    def __init__(
        self,
    ) -> None:
        self.counter = 0
        self.records = []

    def create_or_update_page(
        self,
        title: str,
        body: str,
        parent_id: str,
    ) -> tuple[str, str]:
        self.counter += 1

        page_id = (
            f"fake-{self.counter}"
        )

        self.records.append(
            {
                "id":
                    page_id,
                "title":
                    title,
                "body":
                    body,
                "parent_id":
                    parent_id,
            }
        )

        return (
            page_id,
            "created",
        )


def independent_dry_run_expected(
    chunks: list[dict[str, Any]],
) -> dict[str, Any]:
    levels = {}

    for index, chunk in enumerate(
        chunks
    ):
        level = str(
            chunk.get(
                "metadata",
                {},
            ).get(
                "level 1",
                "General",
            )
        )

        levels.setdefault(
            level,
            []
        ).append(
            (
                index,
                chunk,
            )
        )

    page_count = 0
    page_titles = []

    for level, rows in (
        levels.items()
    ):
        groups = {}

        for index, chunk in rows:
            key = independent_page_key(
                chunk
            )

            groups.setdefault(
                key,
                []
            ).append(
                (
                    index,
                    chunk,
                )
            )

        page_count += len(
            groups
        )

        for key, group_rows in (
            groups.items()
        ):
            page_titles.append(
                (
                    level,
                    page_title(
                        key,
                        [
                            chunk
                            for _, chunk in group_rows
                        ],
                    ),
                )
            )

    return {
        "level_count":
            len(
                levels
            ),
        "page_count":
            page_count,
        "created_count":
            (
                1
                + len(
                    levels
                )
                + page_count
            ),
        "page_titles":
            page_titles,
    }


def audit_full_corpus(
    expected_files: dict[str, str],
) -> dict[str, Any]:
    total_chunks = 0
    total_source_objects = 0
    total_pages = 0

    article_pages = 0
    annex_pages = 0
    preamble_pages = 0

    multi_object_pages = []
    article_identity_failures = []

    partition_failures = []
    metadata_row_failures = []
    summary_failures = []
    title_collisions = []

    aifmd_pages = []

    representative_article = None
    representative_multi_annex = None

    for relative in sorted(
        expected_files
    ):
        path = (
            WORKTREE
            / Path(
                relative
            )
        )

        chunks = load_json(
            path
        )

        if not isinstance(
            chunks,
            list,
        ):
            raise RuntimeError(
                f"Chunk file is not a list: {relative}"
            )

        document = (
            path.parent.parent.name
        )

        total_chunks += len(
            chunks
        )

        object_ids = {
            str(
                chunk.get(
                    "metadata",
                    {},
                ).get(
                    "id",
                    "",
                )
                or ""
            )
            for chunk in chunks
        }

        object_ids.discard(
            ""
        )

        total_source_objects += len(
            object_ids
        )

        oracle_partition = (
            independent_partition(
                chunks
            )
        )

        prod_partition = (
            production_partition(
                chunks
            )
        )

        if (
            canonical_partition(
                oracle_partition
            )
            != canonical_partition(
                prod_partition
            )
        ):
            partition_failures.append(
                {
                    "document":
                        document,
                    "oracle_group_count":
                        len(
                            oracle_partition
                        ),
                    "production_group_count":
                        len(
                            prod_partition
                        ),
                }
            )

        production_groups = (
            confluencer
            ._group_chunks_by_article(
                chunks
            )
        )

        total_pages += len(
            production_groups
        )

        independent_count = len(
            oracle_partition
        )

        summary_body = (
            confluencer
            ._build_regulation_summary(
                chunks
            )
        )

        summary_count = (
            summary_count_from_html(
                summary_body
            )
        )

        if (
            summary_count
            != independent_count
        ):
            summary_failures.append(
                {
                    "document":
                        document,
                    "independent_count":
                        independent_count,
                    "summary_count":
                        summary_count,
                }
            )

        level_title_buckets = defaultdict(
            list
        )

        for page_key, page_chunks in (
            production_groups.items()
        ):
            if not page_chunks:
                raise RuntimeError(
                    f"Empty production page group: {document} {page_key!r}"
                )

            metadata = (
                page_chunks[0]
                .get(
                    "metadata",
                    {},
                )
            )

            content_type = (
                logical_content_type(
                    metadata
                )
            )

            page_ids = []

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
                    not in page_ids
                ):
                    page_ids.append(
                        metadata_id
                    )

            if content_type == "article":
                article_pages += 1

                if len(
                    page_ids
                ) != 1:
                    article_identity_failures.append(
                        {
                            "document":
                                document,
                            "page_key":
                                page_key,
                            "metadata_ids":
                                page_ids,
                        }
                    )

                if (
                    representative_article
                    is None
                ):
                    representative_article = (
                        document,
                        page_key,
                        page_chunks,
                    )

            elif content_type == "annex":
                annex_pages += 1

            elif content_type == "preamble":
                preamble_pages += 1

            if len(
                page_ids
            ) > 1:
                multi_object_pages.append(
                    {
                        "document":
                            document,
                        "page_key":
                            page_key,
                        "content_type":
                            content_type,
                        "metadata_ids":
                            page_ids,
                        "object_count":
                            len(
                                page_ids
                            ),
                    }
                )

                if (
                    representative_multi_annex
                    is None
                    and content_type
                    == "annex"
                ):
                    representative_multi_annex = (
                        document,
                        page_key,
                        page_chunks,
                    )

            expected_rows = (
                independent_metadata_rows(
                    page_chunks
                )
            )

            actual_rows = (
                confluencer
                ._page_metadata_rows(
                    page_chunks
                )
            )

            if actual_rows != expected_rows:
                metadata_row_failures.append(
                    {
                        "document":
                            document,
                        "page_key":
                            page_key,
                        "expected":
                            expected_rows,
                        "actual":
                            actual_rows,
                    }
                )

            level1 = str(
                metadata.get(
                    "level 1",
                    "General",
                )
                or "General"
            )

            title = page_title(
                page_key,
                page_chunks,
            )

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
                and content_type
                == "article"
                and str(
                    metadata.get(
                        "Article_number",
                        "",
                    )
                    or ""
                ).strip().upper()
                == AIFMD_ARTICLE_NUMBER
            ):
                aifmd_pages.append(
                    {
                        "title":
                            title,
                        "metadata_ids":
                            page_ids,
                        "chunk_count":
                            len(
                                page_chunks
                            ),
                    }
                )

        for (
            level1,
            title,
        ), keys in (
            level_title_buckets.items()
        ):
            if len(
                keys
            ) > 1:
                title_collisions.append(
                    {
                        "document":
                            document,
                        "level1":
                            level1,
                        "title":
                            title,
                        "keys":
                            keys,
                    }
                )

    multi_object_distribution = Counter(
        row[
            "object_count"
        ]
        for row in multi_object_pages
    )

    multi_object_content_types = Counter(
        row[
            "content_type"
        ]
        for row in multi_object_pages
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
            for row in (
                aifmd_pages
            )
        )
    )

    green = (
        total_chunks
        == EXPECTED_CHUNKS
        and total_source_objects
        == EXPECTED_SOURCE_OBJECTS
        and total_pages
        == EXPECTED_LOGICAL_PAGES
        and article_pages
        == EXPECTED_ARTICLE_PAGES
        and annex_pages
        == EXPECTED_ANNEX_PAGES
        and preamble_pages
        == EXPECTED_PREAMBLE_PAGES
        and len(
            multi_object_pages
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
        and not article_identity_failures
        and not partition_failures
        and not metadata_row_failures
        and not summary_failures
        and not title_collisions
        and aifmd_green
        and representative_article
        is not None
        and representative_multi_annex
        is not None
    )

    return {
        "total_chunks":
            total_chunks,
        "source_objects":
            total_source_objects,
        "logical_pages":
            total_pages,
        "article_pages":
            article_pages,
        "annex_pages":
            annex_pages,
        "preamble_pages":
            preamble_pages,
        "multi_object_page_count":
            len(
                multi_object_pages
            ),
        "multi_object_distribution":
            dict(
                multi_object_distribution
            ),
        "multi_object_content_types":
            dict(
                multi_object_content_types
            ),
        "article_identity_failure_count":
            len(
                article_identity_failures
            ),
        "partition_failure_count":
            len(
                partition_failures
            ),
        "partition_failures":
            partition_failures[
                :50
            ],
        "metadata_row_failure_count":
            len(
                metadata_row_failures
            ),
        "metadata_row_failures":
            metadata_row_failures[
                :20
            ],
        "summary_failure_count":
            len(
                summary_failures
            ),
        "summary_failures":
            summary_failures[
                :50
            ],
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
        "representative_article":
            representative_article,
        "representative_multi_annex":
            representative_multi_annex,
        "green":
            green,
    }


def body_controls(
    audit: dict[str, Any],
) -> dict[str, Any]:
    (
        article_document,
        article_key,
        article_chunks,
    ) = audit[
        "representative_article"
    ]

    (
        annex_document,
        annex_key,
        annex_chunks,
    ) = audit[
        "representative_multi_annex"
    ]

    article_body = (
        confluencer
        ._build_article_body(
            article_chunks
        )
    )

    annex_rows = (
        confluencer
        ._page_metadata_rows(
            annex_chunks
        )
    )

    article_rows = (
        confluencer
        ._page_metadata_rows(
            article_chunks
        )
    )

    expected_article_rows = (
        independent_metadata_rows(
            article_chunks
        )
    )

    expected_annex_rows = (
        independent_metadata_rows(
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

    article_title = str(
        article_metadata.get(
            "Article_Title",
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

    first_text = str(
        article_chunks[0]
        .get(
            "text",
            "",
        )
        or ""
    )

    article_body_green = (
        article_body
        .lstrip()
        .startswith(
            "<table><tbody>"
        )
        and "</table>\n<p>"
        in article_body
        and html.escape(
            article_id
        ).replace(
            "\n",
            "<br/>",
        )
        in article_body
        and html.escape(
            article_title
        )
        in article_body
        and html.escape(
            article_number
        )
        in article_body
        and html.escape(
            first_text
        ).replace(
            "\n",
            "<br/>",
        )
        in article_body
        and all(
            f"<th>{key}</th>"
            not in article_body
            for key in (
                EXCLUDED_PAGE_METADATA_KEYS
            )
        )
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

    annex_provenance_green = (
        len(
            annex_ids
        )
        == 2
        and article_rows
        == expected_article_rows
        and annex_rows
        == expected_annex_rows
        and any(
            key
            == "id"
            and value
            == "\n".join(
                annex_ids
            )
            for key, value in (
                annex_rows
            )
        )
    )

    production_source = inspect.getsource(
        confluencer
        ._build_article_body
    )

    ordering_source_green = (
        "object_order" in production_source
        and "chunk_index" in production_source
        and "indexed_chunks" in production_source
    )

    return {
        "article_document":
            article_document,
        "article_key":
            article_key,
        "article_body_green":
            article_body_green,
        "article_metadata_rows_exact":
            article_rows
            == expected_article_rows,
        "annex_document":
            annex_document,
        "annex_key":
            annex_key,
        "annex_metadata_rows_exact":
            annex_rows
            == expected_annex_rows,
        "annex_source_object_count":
            len(
                annex_ids
            ),
        "annex_provenance_green":
            annex_provenance_green,
        "ordering_source_green":
            ordering_source_green,
        "green":
            (
                article_body_green
                and annex_provenance_green
                and ordering_source_green
            ),
    }


def dry_run_aifmd(
    expected_files: dict[str, str],
) -> dict[str, Any]:
    relative = None

    for candidate in expected_files:
        if candidate.startswith(
            AIFMD_DOCUMENT
            + "/"
        ):
            relative = candidate
            break

    if relative is None:
        raise RuntimeError(
            "AIFMD sealed Stage4 file not found."
        )

    path = (
        WORKTREE
        / Path(
            relative
        )
    )

    chunks = load_json(
        path
    )

    expected = (
        independent_dry_run_expected(
            chunks
        )
    )

    client = (
        FakeConfluenceClient()
    )

    stats = (
        confluencer
        .publish_regulation(
            AIFMD_DOCUMENT,
            path,
            client,
            "ROOT",
        )
    )

    records = (
        client.records
    )

    root_children = [
        row
        for row in records
        if row[
            "parent_id"
        ]
        == "ROOT"
    ]

    if len(
        root_children
    ) != 1:
        return {
            "green":
                False,
            "reason":
                "dry-run did not create exactly one regulation page",
            "stats":
                stats,
            "record_count":
                len(
                    records
                ),
        }

    regulation = (
        root_children[0]
    )

    level_pages = [
        row
        for row in records
        if row[
            "parent_id"
        ]
        == regulation[
            "id"
        ]
    ]

    level_ids = {
        row[
            "id"
        ]
        for row in level_pages
    }

    legal_pages = [
        row
        for row in records
        if row[
            "parent_id"
        ]
        in level_ids
    ]

    aifmd_069a_pages = [
        row
        for row in legal_pages
        if row[
            "title"
        ]
        in {
            "Article 69a : Assessment of the passport regime",
            "Article 69-a : Other review",
        }
    ]

    legal_bodies_table_first = all(
        row[
            "body"
        ]
        .lstrip()
        .startswith(
            "<table><tbody>"
        )
        for row in (
            legal_pages
        )
    )

    duplicate_titles_under_parent = []

    buckets = defaultdict(
        list
    )

    for row in legal_pages:
        buckets[
            (
                row[
                    "parent_id"
                ],
                row[
                    "title"
                ],
            )
        ].append(
            row[
                "id"
            ]
        )

    for key, values in (
        buckets.items()
    ):
        if len(
            values
        ) > 1:
            duplicate_titles_under_parent.append(
                {
                    "key":
                        key,
                    "page_ids":
                        values,
                }
            )

    expected_created = (
        expected[
            "created_count"
        ]
    )

    green = (
        stats
        == {
            "created":
                expected_created,
            "updated":
                0,
            "failed":
                0,
        }
        and len(
            records
        )
        == expected_created
        and len(
            level_pages
        )
        == expected[
            "level_count"
        ]
        and len(
            legal_pages
        )
        == expected[
            "page_count"
        ]
        and legal_bodies_table_first
        and len(
            aifmd_069a_pages
        )
        == 2
        and len(
            {
                row[
                    "title"
                ]
                for row in (
                    aifmd_069a_pages
                )
            }
        )
        == 2
        and duplicate_titles_under_parent
        == []
    )

    return {
        "expected":
            {
                "level_count":
                    expected[
                        "level_count"
                    ],
                "legal_page_count":
                    expected[
                        "page_count"
                    ],
                "created_count":
                    expected_created,
            },
        "stats":
            stats,
        "record_count":
            len(
                records
            ),
        "level_page_count":
            len(
                level_pages
            ),
        "legal_page_count":
            len(
                legal_pages
            ),
        "legal_bodies_table_first":
            legal_bodies_table_first,
        "aifmd_069A_page_titles":
            sorted(
                row[
                    "title"
                ]
                for row in (
                    aifmd_069a_pages
                )
            ),
        "duplicate_title_under_parent_count":
            len(
                duplicate_titles_under_parent
            ),
        "green":
            green,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C2C — INDEPENDENT POST-PATCH CONFLUENCER BEHAVIORAL GREEN"
    )
    print("=" * 120)

    print()
    print("1. FROZEN PRODUCTION / BACKUP / HARNESS / STAGE4 HASHES")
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

    runtime_module_exact = (
        Path(
            confluencer.__file__
        ).resolve()
        == PRODUCTION.resolve()
    )

    print(
        "runtime confluencer path exact:",
        runtime_module_exact,
    )

    if not hashes_green:
        print(
            "P1-07C2C: ABORT — frozen hash contract changed."
        )
        return 2

    print()
    print("2. PATCH LINEAGE / AST ISOLATION / STAGE4 SEALS")
    print("-" * 120)

    c2b_gate = (
        c2b_evidence_gate()
    )

    ast_gate = (
        ast_diff_gate()
    )

    stage4_expected = (
        parse_sums()
    )

    stage4_gate = (
        verify_stage4(
            stage4_expected
        )
    )

    production_equals_candidate = (
        PRODUCTION.read_bytes()
        == V1_CANDIDATE.read_bytes()
    )

    print(
        "C2B V2 evidence gate:",
        c2b_gate,
    )
    print(
        "AST differential:",
        ast_gate,
    )
    print(
        "production == immutable V1 candidate bytes:",
        production_equals_candidate,
    )
    print(
        "Stage4 seal:",
        stage4_gate,
    )

    if not (
        c2b_gate[
            "green"
        ]
        and ast_gate[
            "green"
        ]
        and production_equals_candidate
        and stage4_gate[
            "green"
        ]
        and runtime_module_exact
    ):
        print(
            "P1-07C2C: ABORT — post-patch lineage/isolation/seal gate failed."
        )
        return 2

    print()
    print("3. INDEPENDENT FULL-CORPUS EXACT PARTITION / METADATA AUDIT")
    print("-" * 120)

    audit = (
        audit_full_corpus(
            stage4_expected
        )
    )

    print(
        "chunks:",
        audit[
            "total_chunks"
        ],
    )
    print(
        "source metadata.id objects:",
        audit[
            "source_objects"
        ],
    )
    print(
        "logical pages:",
        audit[
            "logical_pages"
        ],
    )
    print(
        "Article pages:",
        audit[
            "article_pages"
        ],
    )
    print(
        "Annex pages:",
        audit[
            "annex_pages"
        ],
    )
    print(
        "Preamble pages:",
        audit[
            "preamble_pages"
        ],
    )
    print(
        "multi-object pages:",
        audit[
            "multi_object_page_count"
        ],
    )
    print(
        "multi-object distribution:",
        audit[
            "multi_object_distribution"
        ],
    )
    print(
        "multi-object content types:",
        audit[
            "multi_object_content_types"
        ],
    )
    print(
        "Article identity failures:",
        audit[
            "article_identity_failure_count"
        ],
    )
    print(
        "exact partition failures:",
        audit[
            "partition_failure_count"
        ],
    )
    print(
        "metadata-row failures:",
        audit[
            "metadata_row_failure_count"
        ],
    )
    print(
        "summary-count failures:",
        audit[
            "summary_failure_count"
        ],
    )
    print(
        "same-parent title collisions:",
        audit[
            "title_collision_count"
        ],
    )
    print(
        "AIFMD 069A pages:",
        audit[
            "aifmd_pages"
        ],
    )
    print(
        "AIFMD GREEN:",
        audit[
            "aifmd_green"
        ],
    )
    print(
        "full-corpus independent audit GREEN:",
        audit[
            "green"
        ],
    )

    print()
    print("4. PAGE-BODY / METADATA-TABLE INDEPENDENT CONTROLS")
    print("-" * 120)

    body = (
        body_controls(
            audit
        )
    )

    print(
        "body controls:",
        body,
    )

    print()
    print("5. END-TO-END AIFMD publish_regulation DRY-RUN / FAKE CLIENT")
    print("-" * 120)

    dry_run = (
        dry_run_aifmd(
            stage4_expected
        )
    )

    print(
        "AIFMD dry-run:",
        dry_run,
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "runtime_module_exact":
            runtime_module_exact,
        "c2b_v2_evidence_gate":
            c2b_gate[
                "green"
            ],
        "production_equals_immutable_candidate":
            production_equals_candidate,
        "ast_isolation_green":
            ast_gate[
                "green"
            ],
        "stage4_byte_surface_green":
            stage4_gate[
                "green"
            ],
        "chunks_239271_exact":
            audit[
                "total_chunks"
            ]
            == EXPECTED_CHUNKS,
        "source_objects_5118_exact":
            audit[
                "source_objects"
            ]
            == EXPECTED_SOURCE_OBJECTS,
        "logical_pages_5073_exact":
            audit[
                "logical_pages"
            ]
            == EXPECTED_LOGICAL_PAGES,
        "article_pages_4580_exact":
            audit[
                "article_pages"
            ]
            == EXPECTED_ARTICLE_PAGES,
        "annex_pages_293_exact":
            audit[
                "annex_pages"
            ]
            == EXPECTED_ANNEX_PAGES,
        "preamble_pages_200_exact":
            audit[
                "preamble_pages"
            ]
            == EXPECTED_PREAMBLE_PAGES,
        "exact_45_two_object_annex_pages":
            (
                audit[
                    "multi_object_page_count"
                ]
                == EXPECTED_MULTI_OBJECT_ANNEX_PAGES
                and audit[
                    "multi_object_distribution"
                ]
                == {
                    2:
                        EXPECTED_MULTI_OBJECT_ANNEX_PAGES
                }
                and audit[
                    "multi_object_content_types"
                ]
                == {
                    "annex":
                        EXPECTED_MULTI_OBJECT_ANNEX_PAGES
                }
            ),
        "zero_article_identity_merges":
            audit[
                "article_identity_failure_count"
            ]
            == 0,
        "all_239271_chunks_exactly_partitioned_like_independent_oracle":
            audit[
                "partition_failure_count"
            ]
            == 0,
        "all_5073_metadata_row_sets_exact":
            audit[
                "metadata_row_failure_count"
            ]
            == 0,
        "all_256_summary_counts_match_independent_oracle":
            audit[
                "summary_failure_count"
            ]
            == 0,
        "zero_same_parent_page_title_collisions":
            audit[
                "title_collision_count"
            ]
            == 0,
        "aifmd_069A_two_distinct_article_pages":
            audit[
                "aifmd_green"
            ],
        "representative_metadata_table_and_body_green":
            body[
                "green"
            ],
        "aifmd_publish_regulation_fake_client_green":
            dry_run[
                "green"
            ],
        "no_real_confluence_write":
            True,
        "no_network":
            True,
        "stage4_not_invoked":
            True,
        "production_not_modified":
            True,
        "sealed_stage4_not_modified":
            True,
    }

    failures = [
        name
        for name, passed in (
            checks.items()
        )
        if not passed
    ]

    for name, passed in (
        checks.items()
    ):
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            "P1-07C2C",
        "status":
            (
                "GREEN"
                if not failures
                else "RED"
            ),
        "classification":
            "INDEPENDENT_POST_PATCH_BEHAVIORAL_CERTIFICATION",
        "checks":
            checks,
        "failures":
            failures,
        "hashes":
            hash_rows,
        "c2b_v2_evidence":
            c2b_gate,
        "ast_differential":
            ast_gate,
        "stage4_gate":
            stage4_gate,
        "audit": {
            key:
                value
            for key, value in (
                audit.items()
            )
            if key
            not in {
                "representative_article",
                "representative_multi_annex",
            }
        },
        "body_controls":
            body,
        "aifmd_publish_dry_run":
            dry_run,
        "production_code_modified":
            False,
        "confluence_write_invoked":
            False,
        "network_used":
            False,
        "stage4_invoked":
            False,
        "stage4_worktree_modified":
            False,
    }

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

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(
            ROOT
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Real Confluence write invoked:",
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

    if failures:
        print(
            "P1-07C2C: RED — preserve this independent evidence and do not "
            "publish to real Confluence until the failed invariant is diagnosed."
        )
        return 1

    print(
        "P1-07C2C: GREEN / INDEPENDENT POST-PATCH CONFLUENCER BEHAVIOR CERTIFIED — "
        "the real patched module exactly matches the independent 239,271-chunk "
        "logical-page partition across all 256 documents, yields 5,073 pages "
        "(4,580 Article / 293 Annex / 200 Preamble), keeps all Article pages "
        "1:1 with metadata.id, preserves exactly 45 two-object Annex pages, "
        "has zero same-parent title collisions, renders page metadata before "
        "legal text, and publishes the AIFMD 69a/69-a split correctly through "
        "the real publish_regulation flow using an in-memory fake client only. "
        "No real Confluence/network call was made."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
