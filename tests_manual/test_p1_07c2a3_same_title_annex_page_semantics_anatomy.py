from __future__ import annotations

"""
P1-07C2A3 — READ-ONLY SAME-TITLE ANNEX / PAGE-SEMANTICS ANATOMY

Context
-------
P1-07C2A proved the current Confluence grouping is a CLEAN PRODUCT RED because
Article_number is not a unique Stage3/Stage4 object identity.

P1-07C2A2 then proved that a naive replacement with metadata.id is not yet a
safe publication patch:
- 256 documents / 239,271 chunks / 5,118 metadata.id objects are sealed;
- 58 raw Article_number collision groups exist;
- current publication groups = 4,861;
- metadata.id publication groups = 5,118 (+257);
- 45 target page-title collisions remain under the same document + level1
  parent;
- all 45 same-title collision groups contain exactly two metadata.id objects;
- they are concentrated in 10 documents and are Annex-shaped.

This diagnostic determines what those 45 same-title pairs actually are.

Questions
---------
For every same-parent/same-title pair:
1. What are the two Stage3 source objects and their source order?
2. Are their texts exact/normalized duplicates?
3. Does one contain the other?
4. Are they distinct complementary fragments?
5. Are the source XML names sibling 01/02-style fragments?
6. Are the objects adjacent in Stage3 order?
7. Do their chunk_index domains overlap/reset at zero?
8. Would current _build_article_body() interleave chunks from different
   metadata.id objects because it sorts only by chunk_index?
9. What would a stable object-order + chunk-index body order look like?
10. Is Article_Title a plausible LOGICAL PAGE label while metadata.id remains
    the authoritative SOURCE OBJECT identity?

No product decision is hardcoded for semantic merge vs title disambiguation.
The output gives exact evidence for that decision.

READ-ONLY:
- no production write;
- no Confluence/network call;
- no Stage4 rerun;
- no Stage3/Stage4 mutation.

Writes only:
    tests_manual/test_p1_07c2a3/same_title_annex_page_semantics_anatomy.json
"""

from collections import Counter, defaultdict
from hashlib import sha256
import html
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import confluencer


B2_WORKTREE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
    / "worktree_documents"
)

STAGE3_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3c"
    / "RECONCILED_STAGE3_JSON_SHA256SUMS.txt"
)

STAGE4_WORKTREE = (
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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "same_title_annex_page_semantics_anatomy.json"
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
    "tests_manual/test_p1_07b3c/RECONCILED_STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_STAGE3_OBJECTS = 5174
EXPECTED_NONEMPTY_OBJECTS = 5118
EXPECTED_CHUNKS = 239271

EXPECTED_RAW_COLLISION_GROUPS = 58
EXPECTED_PUBLICATION_COLLISION_GROUPS = 58
EXPECTED_CURRENT_PUBLICATION_GROUPS = 4861
EXPECTED_METADATA_ID_PUBLICATION_GROUPS = 5118
EXPECTED_PUBLICATION_DELTA = 257

EXPECTED_SAME_TITLE_GROUPS = 45
EXPECTED_SAME_TITLE_GROUP_SIZE = 2
EXPECTED_SAME_TITLE_EXTRA_OBJECTS = 45

EXPECTED_SAME_TITLE_DOC_COUNTS = {
    "32017R1486": 6,
    "32018R0688": 5,
    "32019R0439": 7,
    "32019R2091": 1,
    "32021R1971": 5,
    "32021R2017": 8,
    "32022R0951": 9,
    "32022R1994": 2,
    "32023R2056": 1,
    "32026R0519": 1,
}

EXPECTED_RAW_COLLISION_ARTICLE_NUMBER_COUNTS = {
    "069A": 1,
    "ANNEX_1": 57,
}


def digest(
    path: Path,
) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def text_digest(
    value: str,
) -> str:
    return sha256(
        value.encode(
            "utf-8"
        )
    ).hexdigest()


def load_json(
    path: Path,
) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def normalize_text(
    value: str,
) -> str:
    return " ".join(
        str(
            value
            or ""
        ).split()
    )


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
    name: str,
) -> str:
    """
    Diagnostic-only source family signature.

    It strips a final FORMEX component digit immediately before .xml or
    .fmx.xml when present:
        ...01000301.xml -> ...0100030?.xml
        ...01000302.xml -> ...0100030?.xml
        ...000401.fmx.xml -> ...00040?.fmx.xml
        ...000402.fmx.xml -> ...00040?.fmx.xml
    """
    value = str(
        name
        or ""
    )

    value = re.sub(
        r"(\d)(?=\.xml$)",
        "?",
        value,
    )

    value = re.sub(
        r"(\d)(?=\.fmx\.xml$)",
        "?",
        value,
    )

    return value


def parse_sums(
    path: Path,
) -> dict[str, str]:
    result = {}

    for line_number, line in enumerate(
        path.read_text(
            encoding="utf-8"
        ).splitlines(),
        start=1,
    ):
        if not line.strip():
            continue

        if "  " not in line:
            raise RuntimeError(
                f"Invalid checksum line {line_number}: {line!r}"
            )

        hash_value, relative = line.split(
            "  ",
            1,
        )

        relative = (
            relative.strip()
            .replace(
                "\\",
                "/",
            )
        )

        if relative in result:
            raise RuntimeError(
                f"Duplicate checksum path: {relative}"
            )

        result[
            relative
        ] = hash_value.strip().lower()

    return result


def verify_tree(
    base: Path,
    expected: dict[str, str],
) -> dict[str, Any]:
    missing = []
    mismatches = []

    for relative, expected_hash in expected.items():
        path = base / Path(relative)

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

    return {
        "entry_count":
            len(
                expected
            ),
        "missing":
            missing,
        "mismatches":
            mismatches,
        "green":
            (
                not missing
                and not mismatches
            ),
    }


def evidence_gates() -> dict[str, Any]:
    if not all(
        path.is_file()
        for path in (
            C1E_EVIDENCE,
            C2A_EVIDENCE,
            C2A2_EVIDENCE,
        )
    ):
        return {
            "green":
                False,
            "reason":
                "one or more evidence files missing",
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

    c1e_checks = (
        c1e.get(
            "checks"
        )
        or {}
    )

    c2a_checks = (
        c2a.get(
            "checks"
        )
        or {}
    )

    c2a2_checks = (
        c2a2.get(
            "checks"
        )
        or {}
    )

    c1e_green = (
        c1e.get(
            "phase"
        )
        == "P1-07C1E"
        and c1e.get(
            "status"
        )
        == "GREEN"
        and bool(
            c1e_checks
        )
        and all(
            value is True
            for value in c1e_checks.values()
        )
        and c1e.get(
            "failures"
        )
        == []
    )

    c2a_red = (
        c2a.get(
            "phase"
        )
        == "P1-07C2A"
        and c2a.get(
            "status"
        )
        == "CLEAN_PRODUCT_RED"
        and c2a_checks.get(
            "clean_product_red"
        )
        is True
    )

    c2a2_failures = set(
        c2a2.get(
            "failures"
        )
        or []
    )

    c2a2_totals = (
        c2a2.get(
            "totals"
        )
        or {}
    )

    c2a2_boundary_red = (
        c2a2.get(
            "phase"
        )
        == "P1-07C2A2"
        and c2a2.get(
            "status"
        )
        == "DIAGNOSTIC_RED"
        and c2a2_checks.get(
            "target_page_titles_unique_per_parent"
        )
        is False
        and c2a2_checks.get(
            "patch_boundary_safe"
        )
        is False
        and c2a2_checks.get(
            "frozen_hashes_green"
        )
        is True
        and c2a2_checks.get(
            "c1e_c2a_evidence_chain_green"
        )
        is True
        and c2a2_checks.get(
            "stage4_byte_surface_green"
        )
        is True
        and c2a2_checks.get(
            "metadata_id_objects_5118_exact"
        )
        is True
        and c2a2_checks.get(
            "zero_missing_metadata_id_chunks"
        )
        is True
        and c2a2_checks.get(
            "zero_inconsistent_metadata_id_profiles"
        )
        is True
        and c2a2_checks.get(
            "all_objects_have_display_fallback"
        )
        is True
        and c2a2_failures
        == {
            "target_page_titles_unique_per_parent",
            "patch_boundary_safe",
        }
        and c2a2_totals.get(
            "current_publication_groups"
        )
        == EXPECTED_CURRENT_PUBLICATION_GROUPS
        and c2a2_totals.get(
            "target_publication_groups"
        )
        == EXPECTED_METADATA_ID_PUBLICATION_GROUPS
        and c2a2_totals.get(
            "publication_group_delta"
        )
        == EXPECTED_PUBLICATION_DELTA
        and len(
            c2a2.get(
                "raw_article_number_collisions"
            )
            or []
        )
        == EXPECTED_RAW_COLLISION_GROUPS
        and len(
            c2a2.get(
                "publication_collision_groups"
            )
            or []
        )
        == EXPECTED_PUBLICATION_COLLISION_GROUPS
        and len(
            c2a2.get(
                "target_page_title_collisions"
            )
            or []
        )
        == EXPECTED_SAME_TITLE_GROUPS
    )

    return {
        "green":
            (
                c1e_green
                and c2a_red
                and c2a2_boundary_red
            ),
        "c1e_green":
            c1e_green,
        "c2a_clean_product_red":
            c2a_red,
        "c2a2_expected_boundary_red":
            c2a2_boundary_red,
    }


def build_stage3_index(
    expected: dict[str, str],
) -> tuple[
    dict[str, dict[str, Any]],
    int,
]:
    by_id = {}
    total = 0

    for relative in sorted(
        expected
    ):
        path = (
            B2_WORKTREE
            / Path(
                relative
            )
        )

        payload = load_json(
            path
        )

        if not isinstance(
            payload,
            list,
        ):
            raise RuntimeError(
                f"Stage3 JSON not list: {relative}"
            )

        document = (
            path.parent.parent.name
        )

        for object_index, obj in enumerate(
            payload
        ):
            total += 1

            if not isinstance(
                obj,
                dict,
            ):
                raise RuntimeError(
                    f"Stage3 object not dict: {relative} index={object_index}"
                )

            metadata = obj.get(
                "metadata",
                {},
            )

            if not isinstance(
                metadata,
                dict,
            ):
                raise RuntimeError(
                    f"Stage3 metadata not dict: {relative} index={object_index}"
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
                    f"Stage3 metadata.id missing: {relative} index={object_index}"
                )

            if metadata_id in by_id:
                raise RuntimeError(
                    f"Duplicate Stage3 metadata.id: {metadata_id}"
                )

            by_id[
                metadata_id
            ] = {
                "document":
                    document,
                "relative":
                    relative,
                "object_index":
                    object_index,
                "metadata":
                    metadata,
                "text":
                    str(
                        obj.get(
                            "text",
                            "",
                        )
                        or ""
                    ),
            }

    return (
        by_id,
        total,
    )


def build_stage4_object_index(
    expected: dict[str, str],
) -> tuple[
    dict[str, dict[str, Any]],
    int,
]:
    by_id = {}
    total_chunks = 0

    for relative in sorted(
        expected
    ):
        path = (
            STAGE4_WORKTREE
            / Path(
                relative
            )
        )

        payload = load_json(
            path
        )

        if not isinstance(
            payload,
            list,
        ):
            raise RuntimeError(
                f"Stage4 JSON not list: {relative}"
            )

        document = (
            path.parent.parent.name
        )

        for file_index, chunk in enumerate(
            payload
        ):
            total_chunks += 1

            if not isinstance(
                chunk,
                dict,
            ):
                raise RuntimeError(
                    f"Stage4 chunk not dict: {relative} index={file_index}"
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
                    f"Stage4 metadata not dict: {relative} index={file_index}"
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
                    f"Stage4 metadata.id missing: {relative} index={file_index}"
                )

            row = by_id.setdefault(
                metadata_id,
                {
                    "document":
                        document,
                    "metadata":
                        metadata,
                    "chunks":
                        [],
                },
            )

            row[
                "chunks"
            ].append(
                chunk
            )

    return (
        by_id,
        total_chunks,
    )


def current_body_object_sequence(
    objects: list[dict[str, Any]],
) -> list[str]:
    chunks = []

    for row in objects:
        chunks.extend(
            row[
                "stage4"
            ][
                "chunks"
            ]
        )

    ordered = sorted(
        chunks,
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

    return [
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
        for chunk in ordered
    ]


def stable_object_then_chunk_sequence(
    objects: list[dict[str, Any]],
) -> list[str]:
    ordered_objects = sorted(
        objects,
        key=lambda row:
            row[
                "stage3"
            ][
                "object_index"
            ],
    )

    result = []

    for row in ordered_objects:
        chunks = sorted(
            row[
                "stage4"
            ][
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

        result.extend(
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
        )

    return result


def sequence_switch_count(
    values: list[str],
) -> int:
    if not values:
        return 0

    return sum(
        1
        for left, right in zip(
            values,
            values[1:],
        )
        if left != right
    )


def classify_text_pair(
    first: str,
    second: str,
) -> dict[str, Any]:
    first_norm = normalize_text(
        first
    )

    second_norm = normalize_text(
        second
    )

    exact_equal = (
        first
        == second
    )

    normalized_equal = (
        first_norm
        == second_norm
    )

    first_contains_second = (
        bool(
            second_norm
        )
        and second_norm
        in first_norm
    )

    second_contains_first = (
        bool(
            first_norm
        )
        and first_norm
        in second_norm
    )

    if normalized_equal:
        category = (
            "NORMALIZED_DUPLICATE"
        )
    elif (
        first_contains_second
        or second_contains_first
    ):
        category = (
            "TEXT_CONTAINMENT"
        )
    else:
        category = (
            "DISTINCT_TEXTS"
        )

    return {
        "category":
            category,
        "exact_equal":
            exact_equal,
        "normalized_equal":
            normalized_equal,
        "first_contains_second":
            first_contains_second,
        "second_contains_first":
            second_contains_first,
        "first_length":
            len(
                first
            ),
        "second_length":
            len(
                second
            ),
        "first_normalized_length":
            len(
                first_norm
            ),
        "second_normalized_length":
            len(
                second_norm
            ),
        "first_sha256":
            text_digest(
                first
            ),
        "second_sha256":
            text_digest(
                second
            ),
        "first_excerpt":
            first_norm[
                :300
            ],
        "second_excerpt":
            second_norm[
                :300
            ],
        "first_tail_excerpt":
            first_norm[
                -300:
            ],
        "second_tail_excerpt":
            second_norm[
                -300:
            ],
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C2A3 — READ-ONLY SAME-TITLE ANNEX / PAGE-SEMANTICS ANATOMY"
    )
    print("=" * 120)

    print()
    print("1. FROZEN C1E / C2A / C2A2 / STAGE3 / STAGE4 GATES")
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

    evidence = evidence_gates()

    stage3_expected = (
        parse_sums(
            STAGE3_SUMS
        )
    )

    stage4_expected = (
        parse_sums(
            STAGE4_SUMS
        )
    )

    stage3_gate = (
        verify_tree(
            B2_WORKTREE,
            stage3_expected,
        )
    )

    stage4_gate = (
        verify_tree(
            STAGE4_WORKTREE,
            stage4_expected,
        )
    )

    print(
        "evidence gates:",
        evidence,
    )
    print(
        "Stage3 seal:",
        stage3_gate,
    )
    print(
        "Stage4 seal:",
        stage4_gate,
    )

    if not (
        hashes_green
        and evidence[
            "green"
        ]
        and stage3_gate[
            "green"
        ]
        and stage4_gate[
            "green"
        ]
        and len(
            stage3_expected
        )
        == EXPECTED_DOCUMENTS
        and len(
            stage4_expected
        )
        == EXPECTED_DOCUMENTS
    ):
        print(
            "P1-07C2A3: ABORT — frozen evidence/source/output baseline changed."
        )
        return 2

    stage3_by_id, stage3_total = (
        build_stage3_index(
            stage3_expected
        )
    )

    stage4_by_id, total_chunks = (
        build_stage4_object_index(
            stage4_expected
        )
    )

    nonempty_stage3_ids = {
        metadata_id
        for metadata_id, row in (
            stage3_by_id.items()
        )
        if row[
            "text"
        ].strip()
    }

    object_index_green = (
        stage3_total
        == EXPECTED_STAGE3_OBJECTS
        and len(
            nonempty_stage3_ids
        )
        == EXPECTED_NONEMPTY_OBJECTS
        and set(
            stage4_by_id
        )
        == nonempty_stage3_ids
        and total_chunks
        == EXPECTED_CHUNKS
    )

    print(
        "Stage3 objects:",
        stage3_total,
    )
    print(
        "nonempty Stage3 metadata.id objects:",
        len(
            nonempty_stage3_ids
        ),
    )
    print(
        "Stage4 metadata.id objects:",
        len(
            stage4_by_id
        ),
    )
    print(
        "Stage4 chunks:",
        total_chunks,
    )
    print(
        "Stage3/Stage4 object identity index GREEN:",
        object_index_green,
    )

    if not object_index_green:
        print(
            "P1-07C2A3: ABORT — Stage3/Stage4 identity surface changed."
        )
        return 2

    print()
    print("2. RECONSTRUCT C2A2 COLLISION SURFACE")
    print("-" * 120)

    c2a2 = load_json(
        C2A2_EVIDENCE
    )

    raw_collisions = (
        c2a2.get(
            "raw_article_number_collisions"
        )
        or []
    )

    title_collisions = (
        c2a2.get(
            "target_page_title_collisions"
        )
        or []
    )

    raw_article_counts = Counter(
        str(
            row.get(
                "Article_number",
                "",
            )
        )
        for row in raw_collisions
    )

    title_doc_counts = Counter(
        str(
            row.get(
                "document",
                "",
            )
        )
        for row in title_collisions
    )

    title_group_sizes = Counter(
        int(
            row.get(
                "metadata_id_count",
                0,
            )
            or 0
        )
        for row in title_collisions
    )

    collision_surface_green = (
        len(
            raw_collisions
        )
        == EXPECTED_RAW_COLLISION_GROUPS
        and dict(
            raw_article_counts
        )
        == EXPECTED_RAW_COLLISION_ARTICLE_NUMBER_COUNTS
        and len(
            title_collisions
        )
        == EXPECTED_SAME_TITLE_GROUPS
        and dict(
            title_doc_counts
        )
        == EXPECTED_SAME_TITLE_DOC_COUNTS
        and dict(
            title_group_sizes
        )
        == {
            EXPECTED_SAME_TITLE_GROUP_SIZE:
                EXPECTED_SAME_TITLE_GROUPS
        }
        and sum(
            row[
                "metadata_id_count"
            ]
            - 1
            for row in title_collisions
        )
        == EXPECTED_SAME_TITLE_EXTRA_OBJECTS
    )

    print(
        "raw Article_number collision groups:",
        len(
            raw_collisions
        ),
    )
    print(
        "raw Article_number collision key counts:",
        dict(
            raw_article_counts
        ),
    )
    print(
        "same-parent/same-title collision groups:",
        len(
            title_collisions
        ),
    )
    print(
        "same-title groups by document:",
        dict(
            title_doc_counts
        ),
    )
    print(
        "same-title group sizes:",
        dict(
            title_group_sizes
        ),
    )
    print(
        "collision surface exact:",
        collision_surface_green,
    )

    if not collision_surface_green:
        print(
            "P1-07C2A3: ABORT — C2A2 collision profile changed."
        )
        return 2

    print()
    print("3. FULL 45-PAIR SOURCE/TEXT/ORDER ANATOMY")
    print("-" * 120)

    pair_rows = []

    category_counts = Counter()
    source_sibling_counts = Counter()
    adjacent_source_counts = Counter()
    chunk_index_overlap_counts = Counter()
    current_interleave_counts = Counter()
    content_type_pair_counts = Counter()

    missing_pair_objects = []

    for group_index, group in enumerate(
        title_collisions
    ):
        ids = list(
            group.get(
                "metadata_ids"
            )
            or []
        )

        if len(
            ids
        ) != 2:
            missing_pair_objects.append(
                {
                    "group_index":
                        group_index,
                    "reason":
                        "group does not contain exactly two metadata ids",
                    "ids":
                        ids,
                }
            )
            continue

        objects = []

        for metadata_id in ids:
            stage3 = stage3_by_id.get(
                metadata_id
            )

            stage4 = stage4_by_id.get(
                metadata_id
            )

            if (
                stage3 is None
                or stage4 is None
            ):
                missing_pair_objects.append(
                    {
                        "group_index":
                            group_index,
                        "metadata_id":
                            metadata_id,
                        "stage3_present":
                            stage3
                            is not None,
                        "stage4_present":
                            stage4
                            is not None,
                    }
                )
                continue

            objects.append(
                {
                    "metadata_id":
                        metadata_id,
                    "stage3":
                        stage3,
                    "stage4":
                        stage4,
                }
            )

        if len(
            objects
        ) != 2:
            continue

        objects = sorted(
            objects,
            key=lambda row:
                row[
                    "stage3"
                ][
                    "object_index"
                ],
        )

        first = objects[0]
        second = objects[1]

        first_meta = first[
            "stage3"
        ][
            "metadata"
        ]

        second_meta = second[
            "stage3"
        ][
            "metadata"
        ]

        text_profile = classify_text_pair(
            first[
                "stage3"
            ][
                "text"
            ],
            second[
                "stage3"
            ][
                "text"
            ],
        )

        category_counts[
            text_profile[
                "category"
            ]
        ] += 1

        first_source = source_filename(
            first[
                "metadata_id"
            ]
        )

        second_source = source_filename(
            second[
                "metadata_id"
            ]
        )

        sibling_source = (
            source_sibling_signature(
                first_source
            )
            == source_sibling_signature(
                second_source
            )
        )

        source_sibling_counts[
            sibling_source
        ] += 1

        source_index_delta = (
            second[
                "stage3"
            ][
                "object_index"
            ]
            - first[
                "stage3"
            ][
                "object_index"
            ]
        )

        adjacent_source = (
            source_index_delta
            == 1
        )

        adjacent_source_counts[
            adjacent_source
        ] += 1

        first_chunk_indices = sorted(
            int(
                chunk.get(
                    "metadata",
                    {},
                ).get(
                    "chunk_index",
                    0,
                )
            )
            for chunk in first[
                "stage4"
            ][
                "chunks"
            ]
        )

        second_chunk_indices = sorted(
            int(
                chunk.get(
                    "metadata",
                    {},
                ).get(
                    "chunk_index",
                    0,
                )
            )
            for chunk in second[
                "stage4"
            ][
                "chunks"
            ]
        )

        chunk_index_overlap = bool(
            set(
                first_chunk_indices
            )
            & set(
                second_chunk_indices
            )
        )

        chunk_index_overlap_counts[
            chunk_index_overlap
        ] += 1

        current_sequence = (
            current_body_object_sequence(
                objects
            )
        )

        stable_sequence = (
            stable_object_then_chunk_sequence(
                objects
            )
        )

        current_switches = (
            sequence_switch_count(
                current_sequence
            )
        )

        stable_switches = (
            sequence_switch_count(
                stable_sequence
            )
        )

        current_interleaves = (
            current_sequence
            != stable_sequence
        )

        current_interleave_counts[
            current_interleaves
        ] += 1

        content_type_pair = (
            str(
                first_meta.get(
                    "content_type",
                    "",
                )
                or ""
            ).strip().casefold(),
            str(
                second_meta.get(
                    "content_type",
                    "",
                )
                or ""
            ).strip().casefold(),
        )

        content_type_pair_counts[
            content_type_pair
        ] += 1

        pair_rows.append(
            {
                "document":
                    group[
                        "document"
                    ],
                "level1":
                    group[
                        "level1"
                    ],
                "page_title":
                    group[
                        "page_title"
                    ],
                "metadata_ids":
                    [
                        first[
                            "metadata_id"
                        ],
                        second[
                            "metadata_id"
                        ],
                    ],
                "source_files":
                    [
                        first_source,
                        second_source,
                    ],
                "source_sibling_signature_equal":
                    sibling_source,
                "stage3_object_indices":
                    [
                        first[
                            "stage3"
                        ][
                            "object_index"
                        ],
                        second[
                            "stage3"
                        ][
                            "object_index"
                        ],
                    ],
                "stage3_object_index_delta":
                    source_index_delta,
                "stage3_objects_adjacent":
                    adjacent_source,
                "content_types":
                    list(
                        content_type_pair
                    ),
                "Article_numbers":
                    [
                        str(
                            first_meta.get(
                                "Article_number",
                                "",
                            )
                            or ""
                        ),
                        str(
                            second_meta.get(
                                "Article_number",
                                "",
                            )
                            or ""
                        ),
                    ],
                "Article_Titles":
                    [
                        str(
                            first_meta.get(
                                "Article_Title",
                                "",
                            )
                            or ""
                        ),
                        str(
                            second_meta.get(
                                "Article_Title",
                                "",
                            )
                            or ""
                        ),
                    ],
                "text_profile":
                    text_profile,
                "chunk_counts":
                    [
                        len(
                            first[
                                "stage4"
                            ][
                                "chunks"
                            ]
                        ),
                        len(
                            second[
                                "stage4"
                            ][
                                "chunks"
                            ]
                        ),
                    ],
                "chunk_indices":
                    [
                        first_chunk_indices,
                        second_chunk_indices,
                    ],
                "chunk_index_domains_overlap":
                    chunk_index_overlap,
                "current_body_object_sequence":
                    current_sequence[
                        :100
                    ],
                "stable_object_then_chunk_sequence":
                    stable_sequence[
                        :100
                    ],
                "current_body_switch_count":
                    current_switches,
                "stable_body_switch_count":
                    stable_switches,
                "current_chunk_index_sort_interleaves_objects":
                    current_interleaves,
            }
        )

    print(
        "pair rows:",
        len(
            pair_rows
        ),
    )
    print(
        "missing pair objects:",
        missing_pair_objects,
    )
    print(
        "text relationship categories:",
        dict(
            category_counts
        ),
    )
    print(
        "source sibling signatures equal:",
        dict(
            source_sibling_counts
        ),
    )
    print(
        "Stage3 objects adjacent:",
        dict(
            adjacent_source_counts
        ),
    )
    print(
        "chunk-index domains overlap:",
        dict(
            chunk_index_overlap_counts
        ),
    )
    print(
        "current chunk_index-only body order interleaves objects:",
        dict(
            current_interleave_counts
        ),
    )
    print(
        "content-type pairs:",
        {
            str(
                key
            ):
                value
            for key, value in (
                content_type_pair_counts.items()
            )
        },
    )

    print()
    print("4. PAIR-BY-PAIR DECISION TABLE")
    print("-" * 120)

    for index, row in enumerate(
        pair_rows,
        start=1,
    ):
        print(
            f"[{index:02d}] "
            f"{row['document']} | "
            f"{row['page_title']} | "
            f"text={row['text_profile']['category']} | "
            f"len={row['text_profile']['first_length']}/"
            f"{row['text_profile']['second_length']} | "
            f"chunks={row['chunk_counts']} | "
            f"adjacent={row['stage3_objects_adjacent']} | "
            f"source_siblings={row['source_sibling_signature_equal']} | "
            f"chunk_index_overlap={row['chunk_index_domains_overlap']} | "
            f"current_interleaves={row['current_chunk_index_sort_interleaves_objects']}"
        )
        print(
            "     source files:",
            row[
                "source_files"
            ],
        )
        print(
            "     stage3 indices:",
            row[
                "stage3_object_indices"
            ],
        )
        print(
            "     first excerpt:",
            row[
                "text_profile"
            ][
                "first_excerpt"
            ],
        )
        print(
            "     second excerpt:",
            row[
                "text_profile"
            ][
                "second_excerpt"
            ],
        )

    print()
    print("5. SEMANTIC/PUBLICATION DECISION INPUTS")
    print("-" * 120)

    same_title_pairs_all_present = (
        len(
            pair_rows
        )
        == EXPECTED_SAME_TITLE_GROUPS
        and not missing_pair_objects
    )

    all_pairs_annex = (
        bool(
            pair_rows
        )
        and all(
            all(
                content_type
                == "annex"
                for content_type in row[
                    "content_types"
                ]
            )
            for row in pair_rows
        )
    )

    all_pairs_same_display_title = (
        bool(
            pair_rows
        )
        and all(
            len(
                set(
                    row[
                        "Article_Titles"
                    ]
                )
            )
            == 1
            for row in pair_rows
        )
    )

    all_pairs_same_raw_article_number = (
        bool(
            pair_rows
        )
        and all(
            len(
                set(
                    row[
                        "Article_numbers"
                    ]
                )
            )
            == 1
            for row in pair_rows
        )
    )

    current_order_risk_groups = sum(
        1
        for row in pair_rows
        if row[
            "current_chunk_index_sort_interleaves_objects"
        ]
    )

    exact_or_normalized_duplicate_groups = (
        category_counts[
            "NORMALIZED_DUPLICATE"
        ]
    )

    containment_groups = (
        category_counts[
            "TEXT_CONTAINMENT"
        ]
    )

    distinct_text_groups = (
        category_counts[
            "DISTINCT_TEXTS"
        ]
    )

    print(
        "all 45 pair objects present:",
        same_title_pairs_all_present,
    )
    print(
        "all same-title pairs are annex/annex:",
        all_pairs_annex,
    )
    print(
        "all pairs share exact Article_Title:",
        all_pairs_same_display_title,
    )
    print(
        "all pairs share raw Article_number:",
        all_pairs_same_raw_article_number,
    )
    print(
        "normalized duplicate groups:",
        exact_or_normalized_duplicate_groups,
    )
    print(
        "containment groups:",
        containment_groups,
    )
    print(
        "distinct-text groups:",
        distinct_text_groups,
    )
    print(
        "groups where current chunk_index-only sort changes object order:",
        current_order_risk_groups,
    )

    diagnostic_green = (
        same_title_pairs_all_present
        and all_pairs_annex
        and all_pairs_same_display_title
        and all_pairs_same_raw_article_number
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c1e_c2a_c2a2_evidence_chain_green":
            evidence[
                "green"
            ],
        "stage3_byte_seal_green":
            stage3_gate[
                "green"
            ],
        "stage4_byte_seal_green":
            stage4_gate[
                "green"
            ],
        "stage3_stage4_identity_surface_green":
            object_index_green,
        "c2a2_collision_surface_exact":
            collision_surface_green,
        "all_45_same_title_pairs_resolved_to_stage3_stage4_objects":
            same_title_pairs_all_present,
        "all_45_same_title_pairs_are_annex_objects":
            all_pairs_annex,
        "all_45_pairs_share_exact_display_title":
            all_pairs_same_display_title,
        "all_45_pairs_share_raw_article_number":
            all_pairs_same_raw_article_number,
        "diagnostic_green":
            diagnostic_green,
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
            "P1-07C2A3",
        "status":
            (
                "GREEN_DIAGNOSTIC"
                if not failures
                else "HARNESS_FAILURE"
            ),
        "checks":
            checks,
        "failures":
            failures,
        "aggregate": {
            "same_title_pair_count":
                len(
                    pair_rows
                ),
            "text_relationship_categories":
                dict(
                    category_counts
                ),
            "source_sibling_signature_counts":
                {
                    str(
                        key
                    ):
                        value
                    for key, value in (
                        source_sibling_counts.items()
                    )
                },
            "stage3_adjacent_counts":
                {
                    str(
                        key
                    ):
                        value
                    for key, value in (
                        adjacent_source_counts.items()
                    )
                },
            "chunk_index_overlap_counts":
                {
                    str(
                        key
                    ):
                        value
                    for key, value in (
                        chunk_index_overlap_counts.items()
                    )
                },
            "current_interleave_counts":
                {
                    str(
                        key
                    ):
                        value
                    for key, value in (
                        current_interleave_counts.items()
                    )
                },
            "content_type_pair_counts":
                {
                    str(
                        key
                    ):
                        value
                    for key, value in (
                        content_type_pair_counts.items()
                    )
                },
            "normalized_duplicate_groups":
                exact_or_normalized_duplicate_groups,
            "containment_groups":
                containment_groups,
            "distinct_text_groups":
                distinct_text_groups,
            "current_order_risk_groups":
                current_order_risk_groups,
        },
        "pairs":
            pair_rows,
        "decision_boundary": {
            "object_identity":
                "metadata.id remains authoritative source-object identity",
            "logical_page_question":
                (
                    "C2A3 intentionally does not decide whether same-title Annex "
                    "source objects should become one logical page or multiple "
                    "disambiguated pages; decide from text/source/order anatomy."
                ),
            "current_body_order_warning":
                (
                    "_build_article_body sorts only by chunk_index, so any logical "
                    "page containing multiple metadata.id objects requires an "
                    "explicit object-order + chunk-index ordering contract."
                ),
        },
        "production_code_modified":
            False,
        "confluence_write_invoked":
            False,
        "network_used":
            False,
        "stage4_invoked":
            False,
        "stage3_worktree_modified":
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

    if failures:
        print(
            "P1-07C2A3: HARNESS FAILURE — do not draw a downstream page-semantics "
            "conclusion or patch confluencer from this run."
        )
        return 2

    print(
        "P1-07C2A3: GREEN DIAGNOSTIC — the 45 same-parent/same-title collisions "
        "have been resolved to their exact Stage3 source objects and sealed Stage4 "
        "chunks, with text relationship, source-file pairing, source order, chunk "
        "index overlap and current body-order behavior measured independently. "
        "Use these exact results to choose the logical Confluence page identity "
        "and ordering contract before any production patch."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
