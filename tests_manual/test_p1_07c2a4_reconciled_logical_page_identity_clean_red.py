from __future__ import annotations

"""
P1-07C2A4 — RECONCILED CLEAN PRODUCT RED:
SOURCE-OBJECT IDENTITY VS LOGICAL CONFLUENCE PAGE IDENTITY

Established evidence
--------------------
C2A:
- Article_number is not a unique source-object identity.
- Real AIFMD 069A collision:
    Article 69a  -> 1 chunk
    Article 69-a -> 4 chunks
  Current production merges them into one Article_number bucket.

C2A2:
- 5,118 nonempty Stage4 metadata.id source objects.
- Current Article_number publication groups: 4,861.
- Naive metadata.id groups: 5,118.
- 58 raw Article_number collision groups.
- Naive metadata.id publication would expose 45 same-parent/same-title page
  collisions.

C2A3:
- all 45 same-title groups are exact pairs;
- all 45 are annex/annex;
- all share exact Article_Title and raw Article_number within each pair;
- all 45 source-object pairs are adjacent in Stage3;
- all 45 come from sibling FORMEX source files (...01/...02);
- all 45 have DISTINCT_TEXTS, not duplicate/containment text;
- current chunk_index-only body order happens to preserve object order for all
  45 current pairs.

Reconciled identity model
-------------------------
1. metadata.id is the authoritative SOURCE OBJECT identity.
2. Article_number remains a legal/display label and is never a source-object
   grouping key.
3. A logical Confluence page normally maps 1:1 to metadata.id.
4. Exception: multiple Annex source objects are coalesced into one logical page
   only when they are proven sibling FORMEX fragments of the same legal Annex:
      - content_type == annex;
      - same level 1 parent;
      - same raw Article_number;
      - same exact Article_Title;
      - sibling source-file family derived from metadata.id.
5. Page display title remains Article_Title, then Article_number fallback.
6. AIFMD 69a / 69-a must remain separate pages.
7. Current 45 sibling Annex pairs must remain 45 logical pages, not 90.

Expected exact target:
    5,118 source objects
  -    45 intended sibling-Annex coalescences
  = 5,073 logical Confluence pages

Current production:
    4,861 Article_number groups

Therefore exactly:
    5,073 - 4,861 = 212 logical pages are currently lost by over-grouping.

This harness is READ-ONLY. It builds the target reference grouping independently
and proves current production violates it. It does not patch confluencer and
does not call Confluence/network.
"""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import confluencer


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

C2A_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a"
    / "downstream_article_identity_clean_red.json"
)

C2A2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a2"
    / "full_corpus_downstream_identity_anatomy.json"
)

C2A3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a3"
    / "same_title_annex_page_semantics_anatomy.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a4"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "reconciled_logical_page_identity_clean_red.json"
)


EXPECTED_HASHES = {
    "modules/confluencer.py":
        "266e3e46c6cc566b4d9ebf33b8d1a837bb5cf38fc6c8420025ba898a66692805",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c1e_reconciled_full_stage4_green.py":
        "203badda1338780d2e2bbf437cfb8718595900f293711e88dcb57df89b90498a",
    "tests_manual/test_p1_07c2a_confluencer_article_identity_clean_red.py":
        "a3668ec1fc2cecdaff763989db926cb2ec1e176d1fae276a9c29a82352778a72",
    "tests_manual/test_p1_07c2a2_full_corpus_downstream_identity_anatomy.py":
        "cd31b3f91802d27a660a8669f74e87ec0d6c44218fefb5a7b8460e0a1d9d0bb5",
    "tests_manual/test_p1_07c2a3_same_title_annex_page_semantics_anatomy.py":
        "b872683462e7e0bb8efe4bf16f4883d098fd7209bea91f3ecb5fbb7ffe370f8f",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_CHUNKS = 239271
EXPECTED_SOURCE_OBJECTS = 5118

EXPECTED_CURRENT_GROUPS = 4861
EXPECTED_SIBLING_ANNEX_PAGE_MERGES = 45
EXPECTED_TARGET_LOGICAL_PAGES = 5073
EXPECTED_CURRENT_TO_TARGET_DELTA = 212

EXPECTED_RAW_COLLISION_GROUPS = 58
EXPECTED_SAME_TITLE_GROUPS = 45

AIFMD_DOCUMENT = "02011L0061-20260416"
AIFMD_ARTICLE_NUMBER = "069A"

UNKNOWN = "Unknown"


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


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

        hash_value, relative = line.split(
            "  ",
            1,
        )

        relative = (
            relative.strip()
            .replace("\\", "/")
        )

        if relative in result:
            raise RuntimeError(
                f"Duplicate Stage4 checksum path: {relative}"
            )

        result[relative] = (
            hash_value.strip().lower()
        )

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
            len(expected),
        "missing":
            missing,
        "mismatches":
            mismatches,
        "surface_exact":
            actual_paths
            == set(expected),
        "green":
            (
                len(expected)
                == EXPECTED_DOCUMENTS
                and not missing
                and not mismatches
                and actual_paths
                == set(expected)
            ),
    }


def evidence_gate() -> dict[str, Any]:
    if not all(
        path.is_file()
        for path in (
            C1E_EVIDENCE,
            C2A_EVIDENCE,
            C2A2_EVIDENCE,
            C2A3_EVIDENCE,
        )
    ):
        return {
            "green":
                False,
            "reason":
                "C1E/C2A/C2A2/C2A3 evidence missing",
        }

    c1e = load_json(
        C1E_EVIDENCE
    )

    c2a = load_json(
        C2A_EVIDENCE
    )

    c2a2 = load_json(
        C2A2_EVIDENCE
    )

    c2a3 = load_json(
        C2A3_EVIDENCE
    )

    c1e_checks = (
        c1e.get("checks")
        or {}
    )

    c2a_checks = (
        c2a.get("checks")
        or {}
    )

    c2a2_checks = (
        c2a2.get("checks")
        or {}
    )

    c2a3_checks = (
        c2a3.get("checks")
        or {}
    )

    c1e_green = (
        c1e.get("phase")
        == "P1-07C1E"
        and c1e.get("status")
        == "GREEN"
        and bool(c1e_checks)
        and all(
            value is True
            for value in c1e_checks.values()
        )
        and c1e.get("failures")
        == []
    )

    c2a_red = (
        c2a.get("phase")
        == "P1-07C2A"
        and c2a.get("status")
        == "CLEAN_PRODUCT_RED"
        and c2a_checks.get(
            "clean_product_red"
        )
        is True
    )

    c2a2_expected_red = (
        c2a2.get("phase")
        == "P1-07C2A2"
        and c2a2.get("status")
        == "DIAGNOSTIC_RED"
        and c2a2_checks.get(
            "target_page_titles_unique_per_parent"
        )
        is False
        and c2a2_checks.get(
            "patch_boundary_safe"
        )
        is False
        and (
            c2a2.get("totals")
            or {}
        ).get(
            "current_publication_groups"
        )
        == EXPECTED_CURRENT_GROUPS
        and (
            c2a2.get("totals")
            or {}
        ).get(
            "target_publication_groups"
        )
        == EXPECTED_SOURCE_OBJECTS
        and len(
            c2a2.get(
                "raw_article_number_collisions"
            )
            or []
        )
        == EXPECTED_RAW_COLLISION_GROUPS
        and len(
            c2a2.get(
                "target_page_title_collisions"
            )
            or []
        )
        == EXPECTED_SAME_TITLE_GROUPS
    )

    c2a3_aggregate = (
        c2a3.get("aggregate")
        or {}
    )

    c2a3_green = (
        c2a3.get("phase")
        == "P1-07C2A3"
        and c2a3.get("status")
        == "GREEN_DIAGNOSTIC"
        and bool(c2a3_checks)
        and all(
            value is True
            for value in c2a3_checks.values()
        )
        and c2a3.get("failures")
        == []
        and c2a3_aggregate.get(
            "same_title_pair_count"
        )
        == EXPECTED_SAME_TITLE_GROUPS
        and c2a3_aggregate.get(
            "distinct_text_groups"
        )
        == EXPECTED_SAME_TITLE_GROUPS
        and c2a3_aggregate.get(
            "normalized_duplicate_groups"
        )
        == 0
        and c2a3_aggregate.get(
            "containment_groups"
        )
        == 0
        and c2a3_aggregate.get(
            "current_order_risk_groups"
        )
        == 0
    )

    return {
        "green":
            (
                c1e_green
                and c2a_red
                and c2a2_expected_red
                and c2a3_green
            ),
        "c1e_green":
            c1e_green,
        "c2a_clean_red":
            c2a_red,
        "c2a2_expected_boundary_red":
            c2a2_expected_red,
        "c2a3_green":
            c2a3_green,
    }


def source_filename(
    metadata_id: str,
) -> str:
    first = str(
        metadata_id
        or ""
    ).split(
        " > ",
        1,
    )[0]

    return first.splitlines()[0].strip()


def source_sibling_signature(
    metadata_id: str,
) -> str:
    """
    Current-corpus FORMEX sibling family signal, derived only from metadata.id.

    Examples:
      ...01000301.xml -> ...0100030?.xml
      ...01000302.xml -> ...0100030?.xml
      ...000401.fmx.xml -> ...00040?.fmx.xml
      ...000402.fmx.xml -> ...00040?.fmx.xml
    """
    value = source_filename(
        metadata_id
    )

    if value.endswith(
        ".fmx.xml"
    ):
        stem = value[
            :-len(".fmx.xml")
        ]

        if stem and stem[-1].isdigit():
            return (
                stem[:-1]
                + "?"
                + ".fmx.xml"
            )

        return value

    if value.endswith(
        ".xml"
    ):
        stem = value[
            :-len(".xml")
        ]

        if stem and stem[-1].isdigit():
            return (
                stem[:-1]
                + "?"
                + ".xml"
            )

    return value


def display_title(
    metadata: dict[str, Any],
) -> str:
    return str(
        metadata.get(
            "Article_Title"
        )
        or metadata.get(
            "Article_number"
        )
        or metadata.get(
            "id"
        )
        or UNKNOWN
    )


def build_object_groups(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    First pass: authoritative source objects keyed by metadata.id.
    Encounter order is retained.
    """
    objects = []
    index_by_id = {}

    for chunk_position, chunk in enumerate(
        chunks
    ):
        if not isinstance(
            chunk,
            dict,
        ):
            raise RuntimeError(
                f"Chunk {chunk_position} is not a dict."
            )

        metadata = chunk.get(
            "metadata",
            {},
        )

        if not isinstance(
            metadata,
            dict,
        ):
            raise RuntimeError(
                f"Chunk {chunk_position} metadata is not a dict."
            )

        metadata_id = str(
            metadata.get(
                "id",
                "",
            )
            or ""
        )

        if not metadata_id:
            raise RuntimeError(
                f"Chunk {chunk_position} has no metadata.id."
            )

        if metadata_id not in index_by_id:
            index_by_id[
                metadata_id
            ] = len(
                objects
            )

            objects.append(
                {
                    "metadata_id":
                        metadata_id,
                    "metadata":
                        metadata,
                    "chunks":
                        [],
                    "first_chunk_position":
                        chunk_position,
                }
            )

        row = objects[
            index_by_id[
                metadata_id
            ]
        ]

        # Identity/display metadata must stay internally stable.
        for key in (
            "Article_number",
            "Article_Title",
            "content_type",
            "level 1",
        ):
            if row[
                "metadata"
            ].get(
                key
            ) != metadata.get(
                key
            ):
                raise RuntimeError(
                    f"Inconsistent {key!r} inside metadata.id {metadata_id!r}"
                )

        row[
            "chunks"
        ].append(
            chunk
        )

    return objects


def logical_page_key(
    obj: dict[str, Any],
) -> tuple[str, ...]:
    """
    Reconciled target reference key.

    Default:
      one logical page per authoritative metadata.id.

    Proven sibling-Annex fragments:
      coalesce on same parent + raw legal label + exact display title +
      FORMEX sibling source family.
    """
    metadata = obj[
        "metadata"
    ]

    metadata_id = obj[
        "metadata_id"
    ]

    content_type = str(
        metadata.get(
            "content_type",
            "",
        )
        or ""
    ).strip().casefold()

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
        content_type
        == "annex"
        and article_number
        and article_title
    ):
        return (
            "ANNEX_LOGICAL_PAGE",
            level1,
            article_number,
            article_title,
            source_sibling_signature(
                metadata_id
            ),
        )

    return (
        "SOURCE_OBJECT",
        metadata_id,
    )


def build_reference_pages(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    objects = build_object_groups(
        chunks
    )

    pages = []
    page_index = {}

    for obj in objects:
        key = logical_page_key(
            obj
        )

        if key not in page_index:
            page_index[
                key
            ] = len(
                pages
            )

            pages.append(
                {
                    "key":
                        key,
                    "objects":
                        [],
                    "chunks":
                        [],
                }
            )

        page = pages[
            page_index[
                key
            ]
        ]

        page[
            "objects"
        ].append(
            obj
        )

        # Preserve source-object encounter order, then per-object chunk_index.
        ordered_chunks = sorted(
            obj[
                "chunks"
            ],
            key=lambda chunk:
                int(
                    chunk.get(
                        "metadata",
                        {},
                    ).get(
                        "chunk_index",
                        0,
                    )
                ),
        )

        page[
            "chunks"
        ].extend(
            ordered_chunks
        )

    return pages


def page_profile(
    page: dict[str, Any],
) -> dict[str, Any]:
    objects = page[
        "objects"
    ]

    first_meta = objects[
        0
    ][
        "metadata"
    ]

    return {
        "level1":
            str(
                first_meta.get(
                    "level 1",
                    "General",
                )
                or "General"
            ),
        "display_title":
            display_title(
                first_meta
            ),
        "Article_number":
            str(
                first_meta.get(
                    "Article_number",
                    "",
                )
                or ""
            ),
        "content_type":
            str(
                first_meta.get(
                    "content_type",
                    "",
                )
                or ""
            ).strip().casefold(),
        "metadata_ids":
            [
                obj[
                    "metadata_id"
                ]
                for obj in objects
            ],
        "object_count":
            len(
                objects
            ),
        "chunk_count":
            len(
                page[
                    "chunks"
                ]
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C2A4 — RECONCILED CLEAN PRODUCT RED: "
        "SOURCE OBJECT VS LOGICAL CONFLUENCE PAGE IDENTITY"
    )
    print("=" * 120)

    print()
    print("1. FROZEN EVIDENCE / PRODUCTION / STAGE4 GATES")
    print("-" * 120)

    hashes_green = True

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

    print(
        "evidence gates:",
        evidence,
    )
    print(
        "Stage4 byte/surface gate:",
        stage4_gate,
    )

    if not (
        hashes_green
        and evidence[
            "green"
        ]
        and stage4_gate[
            "green"
        ]
    ):
        print(
            "P1-07C2A4: ABORT — frozen evidence/Stage4 baseline changed."
        )
        return 2

    print()
    print("2. FULL-CORPUS CURRENT VS RECONCILED REFERENCE GROUPING")
    print("-" * 120)

    total_chunks = 0
    total_source_objects = 0
    current_groups = 0
    reference_pages_count = 0

    merged_reference_pages = []
    reference_page_title_collisions = []

    current_vs_target_document_deltas = []

    aifmd_current_group_count = None
    aifmd_target_pages = []

    for relative in sorted(
        stage4_expected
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
                f"Sealed Stage4 file is not a list: {relative}"
            )

        document = (
            path.parent.parent.name
        )

        total_chunks += len(
            chunks
        )

        objects = build_object_groups(
            chunks
        )

        pages = build_reference_pages(
            chunks
        )

        total_source_objects += len(
            objects
        )

        # Current production _group_chunks_by_article() is invoked globally by
        # _build_regulation_summary(), so this is the exact current summary
        # grouping surface per document.
        production_groups = (
            confluencer
            ._group_chunks_by_article(
                chunks
            )
        )

        current_groups += len(
            production_groups
        )

        reference_pages_count += len(
            pages
        )

        delta = (
            len(
                pages
            )
            - len(
                production_groups
            )
        )

        if delta:
            current_vs_target_document_deltas.append(
                {
                    "document":
                        document,
                    "current_groups":
                        len(
                            production_groups
                        ),
                    "target_logical_pages":
                        len(
                            pages
                        ),
                    "delta":
                        delta,
                }
            )

        title_buckets = defaultdict(
            list
        )

        for page in pages:
            profile = page_profile(
                page
            )

            title_buckets[
                (
                    profile[
                        "level1"
                    ],
                    profile[
                        "display_title"
                    ][:240],
                )
            ].append(
                profile
            )

            if profile[
                "object_count"
            ] > 1:
                merged_reference_pages.append(
                    {
                        "document":
                            document,
                        **profile,
                    }
                )

            if (
                document
                == AIFMD_DOCUMENT
                and profile[
                    "Article_number"
                ].strip().upper()
                == AIFMD_ARTICLE_NUMBER
            ):
                aifmd_target_pages.append(
                    {
                        "document":
                            document,
                        **profile,
                    }
                )

        for (
            level1,
            title,
        ), profiles in (
            title_buckets.items()
        ):
            if len(
                profiles
            ) > 1:
                reference_page_title_collisions.append(
                    {
                        "document":
                            document,
                        "level1":
                            level1,
                        "title":
                            title,
                        "pages":
                            profiles,
                    }
                )

        if document == AIFMD_DOCUMENT:
            collision_chunks = [
                chunk
                for chunk in chunks
                if (
                    isinstance(
                        chunk,
                        dict,
                    )
                    and isinstance(
                        chunk.get(
                            "metadata",
                            {},
                        ),
                        dict,
                    )
                    and str(
                        chunk[
                            "metadata"
                        ].get(
                            "Article_number",
                            "",
                        )
                        or ""
                    ).strip().upper()
                    == AIFMD_ARTICLE_NUMBER
                )
            ]

            aifmd_current_group_count = len(
                confluencer
                ._group_chunks_by_article(
                    collision_chunks
                )
            )

    merged_page_size_counts = Counter(
        row[
            "object_count"
        ]
        for row in merged_reference_pages
    )

    merged_page_content_type_counts = Counter(
        row[
            "content_type"
        ]
        for row in merged_reference_pages
    )

    merged_page_article_number_counts = Counter(
        row[
            "Article_number"
        ]
        for row in merged_reference_pages
    )

    print(
        "documents:",
        len(
            stage4_expected
        ),
    )
    print(
        "chunks:",
        total_chunks,
    )
    print(
        "source metadata.id objects:",
        total_source_objects,
    )
    print(
        "current Article_number groups:",
        current_groups,
    )
    print(
        "reconciled logical pages:",
        reference_pages_count,
    )
    print(
        "current -> target page delta:",
        reference_pages_count
        - current_groups,
    )
    print(
        "logical pages containing multiple source objects:",
        len(
            merged_reference_pages
        ),
    )
    print(
        "merged logical-page object-count distribution:",
        dict(
            merged_page_size_counts
        ),
    )
    print(
        "merged logical-page content types:",
        dict(
            merged_page_content_type_counts
        ),
    )
    print(
        "merged logical-page Article_number counts:",
        dict(
            merged_page_article_number_counts
        ),
    )
    print(
        "target same-parent title collisions:",
        len(
            reference_page_title_collisions
        ),
    )

    print()
    print("3. AIFMD 069A CONTROL")
    print("-" * 120)

    aifmd_titles = sorted(
        row[
            "display_title"
        ]
        for row in aifmd_target_pages
    )

    aifmd_object_counts = sorted(
        row[
            "object_count"
        ]
        for row in aifmd_target_pages
    )

    aifmd_chunk_counts = sorted(
        row[
            "chunk_count"
        ]
        for row in aifmd_target_pages
    )

    aifmd_green = (
        aifmd_current_group_count
        == 1
        and len(
            aifmd_target_pages
        )
        == 2
        and aifmd_object_counts
        == [
            1,
            1,
        ]
        and aifmd_chunk_counts
        == [
            1,
            4,
        ]
        and len(
            set(
                aifmd_titles
            )
        )
        == 2
    )

    print(
        "current AIFMD 069A production group count:",
        aifmd_current_group_count,
    )
    print(
        "target AIFMD logical pages:",
        len(
            aifmd_target_pages
        ),
    )
    print(
        "target AIFMD page titles:",
        aifmd_titles,
    )
    print(
        "target AIFMD object counts:",
        aifmd_object_counts,
    )
    print(
        "target AIFMD chunk counts:",
        aifmd_chunk_counts,
    )
    print(
        "AIFMD reconciled identity control GREEN:",
        aifmd_green,
    )

    print()
    print("4. 45 SIBLING-ANNEX COALESCENCE CONTROL")
    print("-" * 120)

    annex_merge_green = (
        len(
            merged_reference_pages
        )
        == EXPECTED_SIBLING_ANNEX_PAGE_MERGES
        and dict(
            merged_page_size_counts
        )
        == {
            2:
                EXPECTED_SIBLING_ANNEX_PAGE_MERGES
        }
        and dict(
            merged_page_content_type_counts
        )
        == {
            "annex":
                EXPECTED_SIBLING_ANNEX_PAGE_MERGES
        }
        and dict(
            merged_page_article_number_counts
        )
        == {
            "ANNEX_1":
                EXPECTED_SIBLING_ANNEX_PAGE_MERGES
        }
    )

    print(
        "exact 45 merged logical Annex pages:",
        len(
            merged_reference_pages
        ),
    )
    print(
        "all are 2-object Annex pages with ANNEX_1:",
        annex_merge_green,
    )

    print()
    print("5. RECONCILED CLEAN PRODUCT RED CONTRACT")
    print("-" * 120)

    exact_target_profile = (
        len(
            stage4_expected
        )
        == EXPECTED_DOCUMENTS
        and total_chunks
        == EXPECTED_CHUNKS
        and total_source_objects
        == EXPECTED_SOURCE_OBJECTS
        and current_groups
        == EXPECTED_CURRENT_GROUPS
        and reference_pages_count
        == EXPECTED_TARGET_LOGICAL_PAGES
        and (
            reference_pages_count
            - current_groups
        )
        == EXPECTED_CURRENT_TO_TARGET_DELTA
        and (
            total_source_objects
            - reference_pages_count
        )
        == EXPECTED_SIBLING_ANNEX_PAGE_MERGES
    )

    page_title_safe = (
        not reference_page_title_collisions
    )

    clean_product_red = (
        exact_target_profile
        and annex_merge_green
        and aifmd_green
        and page_title_safe
        and current_groups
        != reference_pages_count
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
        "source_objects_5118_exact":
            total_source_objects
            == EXPECTED_SOURCE_OBJECTS,
        "current_groups_4861_exact":
            current_groups
            == EXPECTED_CURRENT_GROUPS,
        "target_logical_pages_5073_exact":
            reference_pages_count
            == EXPECTED_TARGET_LOGICAL_PAGES,
        "current_loses_exactly_212_logical_pages":
            (
                reference_pages_count
                - current_groups
            )
            == EXPECTED_CURRENT_TO_TARGET_DELTA,
        "exactly_45_intended_sibling_annex_coalescences":
            annex_merge_green,
        "target_has_zero_same_parent_title_collisions":
            page_title_safe,
        "aifmd_069A_current_one_target_two":
            aifmd_green,
        "clean_product_red":
            clean_product_red,
    }

    for name, passed in (
        checks.items()
    ):
        if name == "clean_product_red":
            print(
                f"{name}: "
                f"{'RED_EXPECTED' if passed else 'FAIL'}"
            )
        else:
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
            "P1-07C2A4",
        "status":
            (
                "CLEAN_PRODUCT_RED"
                if clean_product_red
                else "HARNESS_FAILURE"
            ),
        "checks":
            checks,
        "totals": {
            "documents":
                len(
                    stage4_expected
                ),
            "chunks":
                total_chunks,
            "source_objects":
                total_source_objects,
            "current_article_number_groups":
                current_groups,
            "target_logical_pages":
                reference_pages_count,
            "current_to_target_delta":
                (
                    reference_pages_count
                    - current_groups
                ),
            "intended_multi_object_logical_pages":
                len(
                    merged_reference_pages
                ),
        },
        "logical_page_contract": {
            "source_object_identity":
                "metadata.id",
            "default_page_mapping":
                "one metadata.id -> one logical page",
            "annex_fragment_exception":
                (
                    "coalesce Annex source objects only when level1, raw "
                    "Article_number, exact Article_Title and FORMEX sibling "
                    "source family are identical"
                ),
            "display_title":
                "Article_Title, then Article_number fallback",
            "Article_number":
                "legal/display label only; never authoritative source identity",
            "body_order":
                "source-object encounter order, then chunk_index inside each object",
        },
        "merged_reference_pages":
            merged_reference_pages,
        "reference_page_title_collisions":
            reference_page_title_collisions,
        "aifmd_target_pages":
            aifmd_target_pages,
        "current_vs_target_document_deltas":
            current_vs_target_document_deltas,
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
        "Confluence write invoked:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    if not clean_product_red:
        print(
            "P1-07C2A4: HARNESS FAILURE — reconciled logical-page CLEAN RED "
            "was not reproduced exactly; do not patch confluencer."
        )
        return 2

    print(
        "P1-07C2A4: EXPECTED RECONCILED CLEAN PRODUCT RED — current production "
        "creates 4,861 Article_number groups, while the evidence-derived logical "
        "page contract requires exactly 5,073 pages from 5,118 authoritative "
        "metadata.id source objects with exactly 45 proven sibling-Annex "
        "coalescences. Current production therefore loses exactly 212 logical "
        "pages, including the AIFMD 69a/69-a split, while the reconciled target "
        "has zero same-parent page-title collisions."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
