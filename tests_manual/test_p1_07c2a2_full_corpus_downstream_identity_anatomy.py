from __future__ import annotations

"""
P1-07C2A2 — READ-ONLY FULL-CORPUS DOWNSTREAM IDENTITY / PAGE-TITLE ANATOMY

Purpose
-------
P1-07C2A proved a CLEAN PRODUCT RED on the real sealed AIFMD Stage4 output:
two legitimate metadata.id objects sharing Article_number='069A' are merged by
production confluencer._group_chunks_by_article().

Before patching, this harness measures the complete 256-document / 239,271
chunk downstream identity surface.

It answers:
1. How many raw Article_number collision groups exist corpus-wide?
2. How many Confluence publication groups are lost by Article_number grouping?
3. Which documents / level-1 divisions are affected?
4. Is metadata.id present and internally consistent for every chunk?
5. Would grouping by metadata.id introduce any page-title collisions under the
   same Confluence parent division?
6. Are Article_Title / Article_number available as display labels so grouping
   identity can change without exposing metadata.id as a page title?
7. What exact summary count changes would _build_regulation_summary() produce?

READ-ONLY:
- no production write;
- no Confluence/network call;
- no Stage4 rerun;
- no Stage4 worktree mutation.

Writes only:
    tests_manual/test_p1_07c2a2/full_corpus_downstream_identity_anatomy.json
"""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "full_corpus_downstream_identity_anatomy.json"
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
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_CHUNKS = 239271
EXPECTED_STAGE3_NONEMPTY_OBJECTS = 5118

AIFMD_DOCUMENT = "02011L0061-20260416"
AIFMD_ARTICLE_NUMBER = "069A"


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

    expected_paths = set(expected)

    return {
        "entry_count":
            len(expected),
        "missing":
            missing,
        "mismatches":
            mismatches,
        "surface_exact":
            actual_paths
            == expected_paths,
        "green":
            (
                len(expected)
                == EXPECTED_DOCUMENTS
                and not missing
                and not mismatches
                and actual_paths
                == expected_paths
            ),
    }


def evidence_gates() -> dict[str, Any]:
    if not (
        C1E_EVIDENCE.is_file()
        and C2A_EVIDENCE.is_file()
    ):
        return {
            "green":
                False,
            "reason":
                "C1E/C2A evidence missing",
        }

    c1e = load_json(C1E_EVIDENCE)
    c2a = load_json(C2A_EVIDENCE)

    c1e_checks = (
        c1e.get("checks")
        or {}
    )

    c2a_checks = (
        c2a.get("checks")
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
        and (
            c1e.get("audit")
            or {}
        ).get("total_chunks")
        == EXPECTED_CHUNKS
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
        and c2a_checks.get(
            "production_grouping_merges_two_metadata_ids"
        )
        is True
        and c2a_checks.get(
            "metadata_id_reference_preserves_two_objects"
        )
        is True
        and c2a.get(
            "production_code_modified"
        )
        is False
        and c2a.get(
            "confluence_write_invoked"
        )
        is False
    )

    return {
        "green":
            c1e_green
            and c2a_red,
        "c1e_green":
            c1e_green,
        "c2a_clean_red":
            c2a_red,
    }


def display_title_for_object(
    metadata: dict[str, Any],
) -> str:
    """
    Target display contract:
    - Article_Title first;
    - raw legal/display Article_number second;
    - metadata.id only as a final diagnostic fallback.
    """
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
        or "Unknown"
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C2A2 — READ-ONLY FULL-CORPUS "
        "DOWNSTREAM IDENTITY / PAGE-TITLE ANATOMY"
    )
    print("=" * 120)

    print()
    print("1. FROZEN C1E / C2A / STAGE4 / PRODUCTION GATES")
    print("-" * 120)

    hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative

        actual = (
            digest(path)
            if path.is_file()
            else None
        )

        passed = (
            actual == expected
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
    expected_files = parse_sums()
    stage4_gate = verify_stage4(
        expected_files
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
        and evidence["green"]
        and stage4_gate["green"]
    ):
        print(
            "P1-07C2A2: ABORT — frozen C1E/C2A/Stage4 baseline changed."
        )
        return 2

    print()
    print("2. FULL-CORPUS OBJECT IDENTITY INVENTORY")
    print("-" * 120)

    total_chunks = 0

    global_object_profiles = {}
    per_document_ids = defaultdict(set)
    per_document_article_numbers = defaultdict(set)

    raw_collision_groups = []
    publication_collision_groups = []

    summary_differences = []

    missing_metadata_id_chunks = 0
    missing_article_title_objects = 0
    missing_article_number_objects = 0
    missing_both_display_labels_objects = 0

    inconsistent_id_profiles = []

    target_page_title_groups = defaultdict(
        set
    )

    current_page_group_count = 0
    target_page_group_count = 0

    article_number_bucket_to_ids = defaultdict(
        set
    )

    per_doc_chunks = {}

    for relative in sorted(expected_files):
        path = WORKTREE / Path(relative)
        chunks = load_json(path)

        if not isinstance(
            chunks,
            list,
        ):
            raise RuntimeError(
                f"Sealed chunk file not a list: {relative}"
            )

        document = (
            path.parent.parent.name
        )

        per_doc_chunks[
            document
        ] = chunks

        total_chunks += len(chunks)

        # Per-object profiles.
        local_profiles = {}

        # Current publish key is level1 + Article_number.
        current_publish_buckets = defaultdict(
            set
        )

        # Target publish key is level1 + metadata.id.
        target_publish_buckets = set()

        # Current summary key is Article_number alone.
        current_summary_keys = set()

        # Target summary key is metadata.id alone.
        target_summary_keys = set()

        for chunk in chunks:
            if not isinstance(
                chunk,
                dict,
            ):
                raise RuntimeError(
                    f"Sealed chunk not dict: {relative}"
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
                    f"Sealed chunk metadata not dict: {relative}"
                )

            metadata_id = str(
                metadata.get(
                    "id",
                    "",
                )
                or ""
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

            level1 = str(
                metadata.get(
                    "level 1",
                    "General",
                )
                or "General"
            )

            if not metadata_id:
                missing_metadata_id_chunks += 1
                continue

            profile = local_profiles.setdefault(
                metadata_id,
                {
                    "metadata_id":
                        metadata_id,
                    "Article_number":
                        article_number,
                    "Article_Title":
                        article_title,
                    "level1":
                        level1,
                    "chunk_count":
                        0,
                    "chunk_indices":
                        [],
                },
            )

            profile[
                "chunk_count"
            ] += 1

            profile[
                "chunk_indices"
            ].append(
                metadata.get(
                    "chunk_index"
                )
            )

            # Detect inconsistent identity/display metadata within one object.
            if (
                profile["Article_number"]
                != article_number
                or profile["Article_Title"]
                != article_title
                or profile["level1"]
                != level1
            ):
                inconsistent_id_profiles.append(
                    {
                        "document":
                            document,
                        "metadata_id":
                            metadata_id,
                        "first":
                            {
                                "Article_number":
                                    profile[
                                        "Article_number"
                                    ],
                                "Article_Title":
                                    profile[
                                        "Article_Title"
                                    ],
                                "level1":
                                    profile[
                                        "level1"
                                    ],
                            },
                        "current":
                            {
                                "Article_number":
                                    article_number,
                                "Article_Title":
                                    article_title,
                                "level1":
                                    level1,
                            },
                    }
                )

            per_document_ids[
                document
            ].add(
                metadata_id
            )

            per_document_article_numbers[
                document
            ].add(
                article_number
            )

            article_number_bucket_to_ids[
                (
                    document,
                    article_number,
                )
            ].add(
                metadata_id
            )

            current_summary_keys.add(
                article_number
            )

            target_summary_keys.add(
                metadata_id
            )

            current_publish_buckets[
                (
                    level1,
                    article_number,
                )
            ].add(
                metadata_id
            )

            target_publish_buckets.add(
                (
                    level1,
                    metadata_id,
                )
            )

        # Finalize display/page-title profiles.
        for metadata_id, profile in local_profiles.items():
            if not profile[
                "Article_Title"
            ]:
                missing_article_title_objects += 1

            if not profile[
                "Article_number"
            ]:
                missing_article_number_objects += 1

            if not (
                profile[
                    "Article_Title"
                ]
                or profile[
                    "Article_number"
                ]
            ):
                missing_both_display_labels_objects += 1

            display_title = (
                profile[
                    "Article_Title"
                ]
                or profile[
                    "Article_number"
                ]
                or metadata_id
            )

            target_page_title_groups[
                (
                    document,
                    profile[
                        "level1"
                    ],
                    display_title[
                        :240
                    ],
                )
            ].add(
                metadata_id
            )

            global_key = (
                document,
                metadata_id,
            )

            global_object_profiles[
                global_key
            ] = profile

        for (
            level1,
            article_number,
        ), ids in current_publish_buckets.items():
            if len(ids) > 1:
                publication_collision_groups.append(
                    {
                        "document":
                            document,
                        "level1":
                            level1,
                        "Article_number":
                            article_number,
                        "metadata_ids":
                            sorted(ids),
                        "metadata_id_count":
                            len(ids),
                    }
                )

        current_page_group_count += len(
            current_publish_buckets
        )

        target_page_group_count += len(
            target_publish_buckets
        )

        current_summary_count = len(
            current_summary_keys
        )

        target_summary_count = len(
            target_summary_keys
        )

        if (
            current_summary_count
            != target_summary_count
        ):
            summary_differences.append(
                {
                    "document":
                        document,
                    "current_Article_number_count":
                        current_summary_count,
                    "target_metadata_id_count":
                        target_summary_count,
                    "delta":
                        target_summary_count
                        - current_summary_count,
                }
            )

    # Raw Article_number collisions over full document.
    for (
        document,
        article_number,
    ), ids in sorted(
        article_number_bucket_to_ids.items()
    ):
        if len(ids) <= 1:
            continue

        raw_collision_groups.append(
            {
                "document":
                    document,
                "Article_number":
                    article_number,
                "metadata_ids":
                    sorted(ids),
                "metadata_id_count":
                    len(ids),
            }
        )

    target_page_title_collisions = []

    for (
        document,
        level1,
        title,
    ), ids in sorted(
        target_page_title_groups.items()
    ):
        if len(ids) <= 1:
            continue

        target_page_title_collisions.append(
            {
                "document":
                    document,
                "level1":
                    level1,
                "page_title":
                    title,
                "metadata_ids":
                    sorted(ids),
                "metadata_id_count":
                    len(ids),
            }
        )

    print(
        "documents:",
        len(
            per_doc_chunks
        ),
    )
    print(
        "chunks:",
        total_chunks,
    )
    print(
        "unique nonempty Stage4 metadata.id objects:",
        len(
            global_object_profiles
        ),
    )
    print(
        "missing metadata.id chunks:",
        missing_metadata_id_chunks,
    )
    print(
        "inconsistent metadata within metadata.id groups:",
        len(
            inconsistent_id_profiles
        ),
    )
    print(
        "objects missing Article_Title:",
        missing_article_title_objects,
    )
    print(
        "objects missing Article_number:",
        missing_article_number_objects,
    )
    print(
        "objects missing BOTH display labels:",
        missing_both_display_labels_objects,
    )

    print()
    print("3. CURRENT ARTICLE_NUMBER COLLISION SURFACE")
    print("-" * 120)

    print(
        "raw Article_number collision groups across documents:",
        len(
            raw_collision_groups
        ),
    )
    print(
        "raw collision groups:",
        raw_collision_groups,
    )
    print(
        "publication collisions within same level1 parent:",
        len(
            publication_collision_groups
        ),
    )
    print(
        "publication collision groups:",
        publication_collision_groups,
    )

    print()
    print("4. CURRENT VS TARGET GROUP COUNTS")
    print("-" * 120)

    print(
        "current publication groups (level1 + Article_number):",
        current_page_group_count,
    )
    print(
        "target publication groups (level1 + metadata.id):",
        target_page_group_count,
    )
    print(
        "publication group delta:",
        target_page_group_count
        - current_page_group_count,
    )
    print(
        "documents whose regulation-summary object count changes:",
        len(
            summary_differences
        ),
    )
    print(
        "summary count differences:",
        summary_differences,
    )

    print()
    print("5. TARGET CONFLUENCE PAGE-TITLE SAFETY")
    print("-" * 120)

    print(
        "target page-title collisions under same document+level1 parent:",
        len(
            target_page_title_collisions
        ),
    )
    print(
        "target page-title collision groups:",
        target_page_title_collisions,
    )

    target_page_title_safe = (
        not target_page_title_collisions
    )

    display_fallback_safe = (
        missing_both_display_labels_objects
        == 0
    )

    print(
        "target page-title safety GREEN:",
        target_page_title_safe,
    )
    print(
        "display fallback safety GREEN:",
        display_fallback_safe,
    )

    print()
    print("6. REAL AIFMD DIFFERENTIAL")
    print("-" * 120)

    aifmd_raw = [
        row
        for row in raw_collision_groups
        if (
            row[
                "document"
            ]
            == AIFMD_DOCUMENT
            and row[
                "Article_number"
            ]
            == AIFMD_ARTICLE_NUMBER
        )
    ]

    aifmd_publish = [
        row
        for row in publication_collision_groups
        if (
            row[
                "document"
            ]
            == AIFMD_DOCUMENT
            and row[
                "Article_number"
            ]
            == AIFMD_ARTICLE_NUMBER
        )
    ]

    aifmd_summary = [
        row
        for row in summary_differences
        if row[
            "document"
        ]
        == AIFMD_DOCUMENT
    ]

    print(
        "AIFMD raw collision rows:",
        aifmd_raw,
    )
    print(
        "AIFMD publication collision rows:",
        aifmd_publish,
    )
    print(
        "AIFMD summary count differential:",
        aifmd_summary,
    )

    print()
    print("7. PATCH-BOUNDARY DECISION INPUTS")
    print("-" * 120)

    frozen_profile_green = (
        len(
            per_doc_chunks
        )
        == EXPECTED_DOCUMENTS
        and total_chunks
        == EXPECTED_CHUNKS
        and len(
            global_object_profiles
        )
        == EXPECTED_STAGE3_NONEMPTY_OBJECTS
        and missing_metadata_id_chunks
        == 0
        and not inconsistent_id_profiles
    )

    patch_boundary_safe = (
        frozen_profile_green
        and target_page_title_safe
        and display_fallback_safe
        and bool(
            aifmd_raw
        )
        and bool(
            aifmd_publish
        )
        and bool(
            aifmd_summary
        )
    )

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c1e_c2a_evidence_chain_green":
            evidence[
                "green"
            ],
        "stage4_byte_surface_green":
            stage4_gate[
                "green"
            ],
        "documents_256_exact":
            len(
                per_doc_chunks
            )
            == EXPECTED_DOCUMENTS,
        "chunks_239271_exact":
            total_chunks
            == EXPECTED_CHUNKS,
        "metadata_id_objects_5118_exact":
            len(
                global_object_profiles
            )
            == EXPECTED_STAGE3_NONEMPTY_OBJECTS,
        "zero_missing_metadata_id_chunks":
            missing_metadata_id_chunks
            == 0,
        "zero_inconsistent_metadata_id_profiles":
            not inconsistent_id_profiles,
        "aifmd_collision_present":
            bool(
                aifmd_raw
            )
            and bool(
                aifmd_publish
            ),
        "target_page_titles_unique_per_parent":
            target_page_title_safe,
        "all_objects_have_display_fallback":
            display_fallback_safe,
        "patch_boundary_safe":
            patch_boundary_safe,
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

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            "P1-07C2A2",
        "status":
            (
                "GREEN_DIAGNOSTIC"
                if not failures
                else "DIAGNOSTIC_RED"
            ),
        "checks":
            checks,
        "failures":
            failures,
        "totals": {
            "documents":
                len(
                    per_doc_chunks
                ),
            "chunks":
                total_chunks,
            "metadata_id_objects":
                len(
                    global_object_profiles
                ),
            "current_publication_groups":
                current_page_group_count,
            "target_publication_groups":
                target_page_group_count,
            "publication_group_delta":
                (
                    target_page_group_count
                    - current_page_group_count
                ),
        },
        "identity_quality": {
            "missing_metadata_id_chunks":
                missing_metadata_id_chunks,
            "inconsistent_metadata_id_profiles":
                inconsistent_id_profiles,
            "missing_article_title_objects":
                missing_article_title_objects,
            "missing_article_number_objects":
                missing_article_number_objects,
            "missing_both_display_labels_objects":
                missing_both_display_labels_objects,
        },
        "raw_article_number_collisions":
            raw_collision_groups,
        "publication_collision_groups":
            publication_collision_groups,
        "summary_count_differences":
            summary_differences,
        "target_page_title_collisions":
            target_page_title_collisions,
        "aifmd": {
            "raw_collision":
                aifmd_raw,
            "publication_collision":
                aifmd_publish,
            "summary_difference":
                aifmd_summary,
        },
        "target_contract": {
            "group_identity":
                "metadata.id",
            "page_display_title":
                "Article_Title or Article_number; metadata.id only diagnostic fallback",
            "Article_number":
                "legal/display label, not unique identity",
        },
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

    if failures:
        print(
            "P1-07C2A2: DIAGNOSTIC RED — do not patch confluencer yet; "
            "inspect the failed downstream boundary invariant(s)."
        )
        return 1

    print(
        "P1-07C2A2: GREEN DIAGNOSTIC / PATCH BOUNDARY SAFE — the complete "
        "sealed Stage4 corpus has authoritative metadata.id identity on all "
        "5,118 nonempty objects, the Article_number collision surface is "
        "fully enumerated, target metadata.id grouping introduces no same-parent "
        "Confluence page-title collision, and every object retains a legal/display "
        "label independent of its grouping identity. A guarded confluencer patch "
        "may now be bounded to identity grouping plus display fallback semantics."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
