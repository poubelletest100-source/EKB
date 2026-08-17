from __future__ import annotations

"""
P1-07B3C — RECONCILED SEMANTIC STAGE-3 GREEN GATE

This gate reconciles P1-07B3 with the proven source semantics from B3A/B3B.

Revised corpus contract
-----------------------
1. Stage-3 object identity is metadata.id, not Article_number alone.
2. Article_number need not be globally/intra-act injective when FORMEX itself
   reuses an identifier for two distinct legal Articles.
   Proven oracle: AIFMD 02011L0061-20260416 has two distinct source Articles,
   "Article 69a" and "Article 69-a", both with FORMEX identifier="069A".
3. Empty text is forbidden for articles and annexes.
4. Empty text is allowed only for structural preamble placeholders emitted
   because a PREAMBLE/GR.CONSID element exists but contains no textual content.
   Proven current corpus oracle: exactly 56 such preamble objects.
5. Every metadata.id remains globally unique and exactly reproducible.
6. CELEX/source provenance, text_length, content_type and legal_scopes schema
   remain strict.
7. Chunking boundary preview:
   - each of the 56 empty preambles must yield zero chunks;
   - the two AIFMD 069A objects must each yield non-empty chunks;
   - their chunks must preserve distinct metadata.id and Article_Title.

No Stage-4 files are written.
No production/worktree/sealed-source files are modified.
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

from modules import chunking, xml_parser


EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "0cad94c76b90e2d09f93917fc304e4ae25c01e5c6ebb9a7e13c58712bf59c886",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",
    "tests_manual/test_p1_07b2_real_stage3_isolated_worktree.py":
        "dc0a5e49030dfe1bfdbefb96f0b26b0e131519309d478fd0f40da3a6cd160e14",
    "tests_manual/test_p1_07b3_stage3_semantic_integrity_audit_v2.py":
        "07c7fd02c29db0b0c757ea4689e9e32896b338af5144109fe2294d4498654e60",
    "tests_manual/test_p1_07b3a_single_duplicate_article_anatomy.py":
        "434c802652a357c4bd756182ec1d31c64989f94e3b5bea879ffc1a5f688a96d6",
    "tests_manual/test_p1_07b3b_empty_text_and_formex_identity_anatomy.py":
        "8e10d541c4169cccceed799116093c5e9d3fbc50244ca81afa5422d12b5bbe29",
    "tests_manual/test_p1_07b3/STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
    "tests_manual/test_p1_06x17b/staging_manifest.json":
        "c6c7e2db8aa08adce1e508a4b7a05a344347f5523ac76b91dc7fcbe632bd0663",
    "tests_manual/test_p1_06x17b/SHA256SUMS.txt":
        "ec52d5f6879ab4ba28ce2511e6500c66183888f14a03c03c7675519c9fc50d59",
}

WORKTREE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
    / "worktree_documents"
)

B2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
    / "stage3_execution_audit.json"
)

B3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3"
    / "stage3_semantic_integrity_audit.json"
)

B3A_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3a"
    / "single_duplicate_article_anatomy.json"
)

B3B_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3b"
    / "empty_text_and_formex_identity_anatomy.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3c"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "reconciled_stage3_semantic_green.json"
)

RECONCILED_JSON_SHA256SUMS = (
    OUTPUT_DIR
    / "RECONCILED_STAGE3_JSON_SHA256SUMS.txt"
)

EXPECTED_DOCUMENTS = 256
EXPECTED_OBJECTS = 5174
EXPECTED_CONTENT_TYPES = {
    "annex": 338,
    "article": 4580,
    "preamble": 256,
}
EXPECTED_EMPTY_PREAMBLES = 56
EXPECTED_DUPLICATE_GROUPS = 1
EXPECTED_DUPLICATE_DOCUMENT = "02011L0061-20260416"
EXPECTED_DUPLICATE_NUMBER = "069A"

ALLOWED_CONTENT_TYPES = {
    "article",
    "annex",
    "preamble",
}

FOLDER_RE = re.compile(
    r"^(?P<sector>[023])"
    r"(?P<year>\d{4})"
    r"(?P<kind>[RLD])"
    r"(?P<number>\d{4})"
    r"(?:-(?P<date>\d{8}))?$",
    re.IGNORECASE,
)

CELEX_RE = re.compile(
    r"(?:CELEX:)?"
    r"(?P<sector>[023])"
    r"(?P<year>\d{4})"
    r"(?P<kind>[RLD])"
    r"(?P<number>\d{4})"
    r"(?:-(?P<date>\d{8}))?",
    re.IGNORECASE,
)


def digest(path: Path) -> str:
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


def nonempty_string(
    value: Any,
) -> bool:
    return (
        isinstance(
            value,
            str,
        )
        and bool(
            value.strip()
        )
    )


def folder_base_celex(
    name: str,
) -> str | None:
    match = FOLDER_RE.fullmatch(
        name
    )

    if not match:
        return None

    return (
        "3"
        + match.group("year")
        + match.group("kind").upper()
        + match.group("number")
    )


def canonical_base_celex(
    value: Any,
) -> str | None:
    text = str(
        value
        if value is not None
        else ""
    ).strip().upper()

    match = CELEX_RE.search(
        text
    )

    if not match:
        return None

    return (
        "3"
        + match.group("year")
        + match.group("kind").upper()
        + match.group("number")
    )


def semantic_evidence_gates() -> tuple[
    bool,
    dict[str, Any],
]:
    if not all(
        path.is_file()
        for path in (
            B2_EVIDENCE,
            B3_EVIDENCE,
            B3A_EVIDENCE,
            B3B_EVIDENCE,
        )
    ):
        return (
            False,
            {
                "reason":
                    "one or more semantic evidence files missing",
            },
        )

    b2 = load_json(
        B2_EVIDENCE
    )
    b3 = load_json(
        B3_EVIDENCE
    )
    b3a = load_json(
        B3A_EVIDENCE
    )
    b3b = load_json(
        B3B_EVIDENCE
    )

    b2_gate = (
        b2.get("phase")
        == "P1-07B2"
        and b2.get("status")
        == "GREEN"
        and (
            b2.get(
                "stage3_output_audit",
                {},
            ).get(
                "total_json_objects"
            )
            == EXPECTED_OBJECTS
        )
    )

    b3_gate = (
        b3.get("phase")
        == "P1-07B3"
        and b3.get("status")
        == "RED"
        and b3.get(
            "hard_failure_counts"
        )
        == {
            "empty_text": 56,
            "duplicate_article_number_within_act": 1,
        }
        and b3.get(
            "unique_metadata_ids"
        )
        == EXPECTED_OBJECTS
    )

    b3a_gate = (
        b3a.get("phase")
        == "P1-07B3A"
        and b3a.get("status")
        == "GREEN_DIAGNOSTIC"
        and b3a.get(
            "duplicate_document"
        )
        == EXPECTED_DUPLICATE_DOCUMENT
        and str(
            b3a.get(
                "duplicate_article_number",
                "",
            )
        ).upper()
        == EXPECTED_DUPLICATE_NUMBER
    )

    b3b_collision = (
        b3b.get(
            "formex_article_identity_collision",
            {}
        )
    )

    b3b_empty = (
        b3b.get(
            "empty_text_anatomy",
            {}
        )
    )

    b3b_gate = (
        b3b.get("phase")
        == "P1-07B3B"
        and b3b.get("status")
        == "GREEN_DIAGNOSTIC"
        and b3b_collision.get(
            "raw_identifier_069A_count"
        )
        == 2
        and b3b_collision.get(
            "exact_raw_identifier_collision"
        )
        is True
        and b3b_collision.get(
            "parser_directly_preserves_collision"
        )
        is True
        and b3b_empty.get(
            "count"
        )
        == EXPECTED_EMPTY_PREAMBLES
        and b3b_empty.get(
            "content_type_distribution"
        )
        == {
            "preamble": EXPECTED_EMPTY_PREAMBLES,
        }
        and b3b_empty.get(
            "classification_distribution"
        )
        == {
            "EMPTY_PREAMBLE": EXPECTED_EMPTY_PREAMBLES,
        }
    )

    gate = (
        b2_gate
        and b3_gate
        and b3a_gate
        and b3b_gate
    )

    return (
        gate,
        {
            "b2":
                b2_gate,
            "b3_expected_red":
                b3_gate,
            "b3a":
                b3a_gate,
            "b3b":
                b3b_gate,
        },
    )


def load_documents() -> tuple[
    dict[str, list[dict]],
    list[tuple[str, str]],
]:
    documents = {}
    json_hashes = []

    for document_dir in sorted(
        [
            path
            for path in WORKTREE.iterdir()
            if path.is_dir()
        ],
        key=lambda path:
            path.name.casefold(),
    ):
        json_path = (
            document_dir
            / "json"
            / f"{document_dir.name}.json"
        )

        if not json_path.is_file():
            raise RuntimeError(
                f"Missing Stage3 JSON: {json_path}"
            )

        payload = load_json(
            json_path
        )

        if not isinstance(
            payload,
            list,
        ):
            raise RuntimeError(
                f"Stage3 JSON top-level not list: {json_path}"
            )

        documents[
            document_dir.name
        ] = payload

        json_hashes.append(
            (
                json_path.relative_to(
                    WORKTREE
                ).as_posix(),
                digest(
                    json_path
                ),
            )
        )

    return (
        documents,
        json_hashes,
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07B3C — RECONCILED SEMANTIC STAGE-3 GREEN GATE"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / EVIDENCE GATES")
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

    evidence_green, evidence_summary = (
        semantic_evidence_gates()
    )

    print(
        "B2/B3/B3A/B3B semantic evidence gate:",
        evidence_green,
    )
    print(
        "evidence summary:",
        evidence_summary,
    )

    if not (
        hashes_green
        and evidence_green
    ):
        print(
            "P1-07B3C: ABORT — reconciled baseline not established."
        )
        return 2

    print()
    print("2. FULL 5,174-OBJECT RECONCILED SEMANTIC AUDIT")
    print("-" * 120)

    documents, json_hashes = (
        load_documents()
    )

    failures = defaultdict(
        list
    )

    content_types = Counter()
    empty_by_type = Counter()
    empty_rows = []

    ids = defaultdict(
        list
    )

    article_number_groups = defaultdict(
        lambda:
            defaultdict(
                list
            )
    )

    total_objects = 0
    legal_scope_objects = 0
    legal_scope_rows = 0

    for document_name, payload in (
        documents.items()
    ):
        folder_base = (
            folder_base_celex(
                document_name
            )
        )

        xml_names = {
            path.name
            for path in (
                WORKTREE
                / document_name
                / "xml"
            ).glob(
                "*.xml"
            )
            if path.is_file()
        }

        for index, obj in enumerate(
            payload
        ):
            total_objects += 1

            location = {
                "document":
                    document_name,
                "index":
                    index,
            }

            if not isinstance(
                obj,
                dict,
            ):
                failures[
                    "object_not_dict"
                ].append(
                    location
                )
                continue

            metadata = obj.get(
                "metadata"
            )
            text = obj.get(
                "text"
            )
            text_length = obj.get(
                "text_length"
            )

            if not isinstance(
                metadata,
                dict,
            ):
                failures[
                    "metadata_not_dict"
                ].append(
                    location
                )
                continue

            content_type = str(
                metadata.get(
                    "content_type",
                    "article",
                )
                or "article"
            ).strip().casefold()

            content_types[
                content_type
            ] += 1

            if content_type not in (
                ALLOWED_CONTENT_TYPES
            ):
                failures[
                    "unknown_content_type"
                ].append(
                    {
                        **location,
                        "content_type":
                            content_type,
                    }
                )

            if not isinstance(
                text,
                str,
            ):
                failures[
                    "text_not_str"
                ].append(
                    location
                )
            else:
                if not text.strip():
                    empty_by_type[
                        content_type
                    ] += 1

                    empty_rows.append(
                        {
                            **location,
                            "content_type":
                                content_type,
                            "metadata_id":
                                metadata.get(
                                    "id"
                                ),
                            "Article_number":
                                metadata.get(
                                    "Article_number"
                                ),
                        }
                    )

                    if content_type != (
                        "preamble"
                    ):
                        failures[
                            "empty_non_preamble"
                        ].append(
                            location
                        )

            if not isinstance(
                text_length,
                int,
            ):
                failures[
                    "text_length_not_int"
                ].append(
                    location
                )
            elif (
                isinstance(
                    text,
                    str,
                )
                and text_length
                != len(
                    text
                )
            ):
                failures[
                    "text_length_mismatch"
                ].append(
                    {
                        **location,
                        "stored":
                            text_length,
                        "actual":
                            len(
                                text
                            ),
                    }
                )

            for key in (
                "id",
                "Article_number",
                "Article_Title",
                "celex",
                "source",
            ):
                if not nonempty_string(
                    metadata.get(
                        key
                    )
                ):
                    failures[
                        "missing_metadata_value"
                    ].append(
                        {
                            **location,
                            "key":
                                key,
                        }
                    )

            metadata_id = str(
                metadata.get(
                    "id",
                    "",
                )
                or ""
            )

            if metadata_id:
                ids[
                    metadata_id
                ].append(
                    location
                )

            metadata_without_id = {
                key:
                    value
                for key, value in (
                    metadata.items()
                )
                if key != "id"
            }

            try:
                recomputed = (
                    xml_parser.create_id(
                        metadata_without_id
                    )
                )
            except Exception as exc:
                failures[
                    "id_recompute_error"
                ].append(
                    {
                        **location,
                        "error":
                            f"{type(exc).__name__}: {exc}",
                    }
                )
                recomputed = None

            if (
                recomputed
                is not None
                and recomputed
                != metadata_id
            ):
                failures[
                    "id_recompute_mismatch"
                ].append(
                    {
                        **location,
                        "stored":
                            metadata_id,
                        "recomputed":
                            recomputed,
                    }
                )

            metadata_celex = (
                canonical_base_celex(
                    metadata.get(
                        "celex"
                    )
                )
            )

            if (
                folder_base is None
                or metadata_celex
                != folder_base
            ):
                failures[
                    "celex_mismatch"
                ].append(
                    {
                        **location,
                        "folder_base":
                            folder_base,
                        "metadata_celex":
                            metadata.get(
                                "celex"
                            ),
                    }
                )

            source = str(
                metadata.get(
                    "source",
                    "",
                )
                or ""
            ).strip()

            if source not in (
                xml_names
            ):
                failures[
                    "source_not_real_xml"
                ].append(
                    {
                        **location,
                        "source":
                            source,
                    }
                )

            if content_type == "article":
                number = str(
                    metadata.get(
                        "Article_number",
                        "",
                    )
                    or ""
                ).strip().upper()

                if number:
                    article_number_groups[
                        document_name
                    ][
                        number
                    ].append(
                        {
                            **location,
                            "metadata_id":
                                metadata_id,
                            "Article_Title":
                                metadata.get(
                                    "Article_Title"
                                ),
                            "text_sha256":
                                (
                                    sha256(
                                        text.encode(
                                            "utf-8"
                                        )
                                    ).hexdigest()
                                    if isinstance(
                                        text,
                                        str,
                                    )
                                    else None
                                ),
                        }
                    )

            if "legal_scopes" in obj:
                legal_scope_objects += 1

                scopes = obj.get(
                    "legal_scopes"
                )

                if not isinstance(
                    scopes,
                    list,
                ):
                    failures[
                        "legal_scopes_not_list"
                    ].append(
                        location
                    )
                else:
                    legal_scope_rows += len(
                        scopes
                    )

                    for scope_index, scope in enumerate(
                        scopes
                    ):
                        if not isinstance(
                            scope,
                            dict,
                        ):
                            failures[
                                "legal_scope_row_not_dict"
                            ].append(
                                {
                                    **location,
                                    "scope_index":
                                        scope_index,
                                }
                            )

    duplicate_ids = {
        key:
            rows
        for key, rows in (
            ids.items()
        )
        if len(
            rows
        ) > 1
    }

    duplicate_article_groups = []

    for document_name, mapping in (
        article_number_groups.items()
    ):
        for number, rows in (
            mapping.items()
        ):
            if len(
                rows
            ) > 1:
                duplicate_article_groups.append(
                    {
                        "document":
                            document_name,
                        "Article_number":
                            number,
                        "rows":
                            rows,
                    }
                )

    reconciled_duplicate_oracle = (
        len(
            duplicate_article_groups
        )
        == EXPECTED_DUPLICATE_GROUPS
        and duplicate_article_groups[
            0
        ][
            "document"
        ]
        == EXPECTED_DUPLICATE_DOCUMENT
        and duplicate_article_groups[
            0
        ][
            "Article_number"
        ]
        == EXPECTED_DUPLICATE_NUMBER
        and len(
            duplicate_article_groups[
                0
            ][
                "rows"
            ]
        )
        == 2
        and len(
            {
                row[
                    "metadata_id"
                ]
                for row in (
                    duplicate_article_groups[
                        0
                    ][
                        "rows"
                    ]
                )
            }
        )
        == 2
        and len(
            {
                str(
                    row[
                        "Article_Title"
                    ]
                )
                for row in (
                    duplicate_article_groups[
                        0
                    ][
                        "rows"
                    ]
                )
            }
        )
        == 2
        and len(
            {
                row[
                    "text_sha256"
                ]
                for row in (
                    duplicate_article_groups[
                        0
                    ][
                        "rows"
                    ]
                )
            }
        )
        == 2
    )

    if duplicate_ids:
        failures[
            "duplicate_metadata_ids"
        ].extend(
            [
                {
                    "metadata_id":
                        key,
                    "rows":
                        rows,
                }
                for key, rows in (
                    duplicate_ids.items()
                )
            ]
        )

    if not reconciled_duplicate_oracle:
        failures[
            "unexplained_article_number_collision"
        ].extend(
            duplicate_article_groups
            or [
                {
                    "reason":
                        "expected FORMEX 069A collision not found exactly"
                }
            ]
        )

    empty_preamble_oracle = (
        empty_by_type
        == Counter(
            {
                "preamble":
                    EXPECTED_EMPTY_PREAMBLES,
            }
        )
    )

    if not empty_preamble_oracle:
        failures[
            "empty_text_profile_changed"
        ].append(
            {
                "observed":
                    dict(
                        sorted(
                            empty_by_type.items()
                        )
                    )
            }
        )

    content_type_oracle = (
        dict(
            sorted(
                content_types.items()
            )
        )
        == EXPECTED_CONTENT_TYPES
    )

    if not content_type_oracle:
        failures[
            "content_type_profile_changed"
        ].append(
            {
                "observed":
                    dict(
                        sorted(
                            content_types.items()
                        )
                    )
            }
        )

    print(
        "documents:",
        len(
            documents
        ),
    )
    print(
        "objects:",
        total_objects,
    )
    print(
        "content types:",
        dict(
            sorted(
                content_types.items()
            )
        ),
    )
    print(
        "empty text by content_type:",
        dict(
            sorted(
                empty_by_type.items()
            )
        ),
    )
    print(
        "unique metadata IDs:",
        len(
            ids
        ),
    )
    print(
        "duplicate metadata IDs:",
        len(
            duplicate_ids
        ),
    )
    print(
        "duplicate Article_number groups:",
        len(
            duplicate_article_groups
        ),
    )
    print(
        "duplicate Article_number groups detail:",
        duplicate_article_groups,
    )
    print(
        "FORMEX-justified duplicate oracle:",
        reconciled_duplicate_oracle,
    )
    print(
        "legal_scopes objects:",
        legal_scope_objects,
    )
    print(
        "legal_scopes rows:",
        legal_scope_rows,
    )

    print()
    print("3. EDGE-CASE CHUNKING BOUNDARY PREVIEW — NO FILE WRITES")
    print("-" * 120)

    empty_preamble_chunk_failures = []

    for row in empty_rows:
        obj = (
            documents[
                row[
                    "document"
                ]
            ][
                row[
                    "index"
                ]
            ]
        )

        chunks = chunking.chunk_document(
            obj
        )

        if chunks != []:
            empty_preamble_chunk_failures.append(
                {
                    **row,
                    "chunk_count":
                        len(
                            chunks
                        ),
                }
            )

    duplicate_group = (
        duplicate_article_groups[
            0
        ]
        if reconciled_duplicate_oracle
        else None
    )

    collision_chunk_rows = []

    if duplicate_group is not None:
        for row in duplicate_group[
            "rows"
        ]:
            obj = (
                documents[
                    row[
                        "document"
                    ]
                ][
                    row[
                        "index"
                    ]
                ]
            )

            chunks = chunking.chunk_document(
                obj
            )

            ids_in_chunks = {
                str(
                    chunk.get(
                        "metadata",
                        {},
                    ).get(
                        "id",
                        "",
                    )
                )
                for chunk in chunks
            }

            titles_in_chunks = {
                str(
                    chunk.get(
                        "metadata",
                        {},
                    ).get(
                        "Article_Title",
                        "",
                    )
                )
                for chunk in chunks
            }

            collision_chunk_rows.append(
                {
                    "metadata_id":
                        row[
                            "metadata_id"
                        ],
                    "Article_Title":
                        row[
                            "Article_Title"
                        ],
                    "chunk_count":
                        len(
                            chunks
                        ),
                    "ids_in_chunks":
                        sorted(
                            ids_in_chunks
                        ),
                    "titles_in_chunks":
                        sorted(
                            titles_in_chunks
                        ),
                    "preserves_exact_id":
                        ids_in_chunks
                        == {
                            row[
                                "metadata_id"
                            ]
                        },
                    "preserves_exact_title":
                        titles_in_chunks
                        == {
                            str(
                                row[
                                    "Article_Title"
                                ]
                            )
                        },
                }
            )

    collision_chunk_boundary_green = (
        len(
            collision_chunk_rows
        )
        == 2
        and all(
            row[
                "chunk_count"
            ] > 0
            and row[
                "preserves_exact_id"
            ]
            and row[
                "preserves_exact_title"
            ]
            for row in (
                collision_chunk_rows
            )
        )
        and len(
            {
                row[
                    "metadata_id"
                ]
                for row in (
                    collision_chunk_rows
                )
            }
        )
        == 2
    )

    empty_preamble_chunk_boundary_green = (
        len(
            empty_rows
        )
        == EXPECTED_EMPTY_PREAMBLES
        and empty_preamble_chunk_failures
        == []
    )

    print(
        "empty preamble objects previewed:",
        len(
            empty_rows
        ),
    )
    print(
        "empty preambles yielding nonzero chunks:",
        empty_preamble_chunk_failures,
    )
    print(
        "empty preamble -> zero chunks:",
        empty_preamble_chunk_boundary_green,
    )
    print(
        "069A collision chunk preview:",
        collision_chunk_rows,
    )
    print(
        "069A objects remain distinct through chunk_document:",
        collision_chunk_boundary_green,
    )

    print()
    print("4. FINAL RECONCILED RESULT")
    print("-" * 120)

    hard_failure_counts = {
        name:
            len(
                rows
            )
        for name, rows in (
            failures.items()
        )
        if rows
    }

    semantic_core_green = (
        len(
            documents
        )
        == EXPECTED_DOCUMENTS
        and total_objects
        == EXPECTED_OBJECTS
        and content_type_oracle
        and empty_preamble_oracle
        and len(
            ids
        )
        == EXPECTED_OBJECTS
        and duplicate_ids
        == {}
        and reconciled_duplicate_oracle
        and hard_failure_counts
        == {}
    )

    checks = {
        "hashes_green":
            hashes_green,
        "diagnostic_evidence_chain_green":
            evidence_green,
        "stage3_256_json_5174_objects_exact":
            (
                len(
                    documents
                )
                == EXPECTED_DOCUMENTS
                and total_objects
                == EXPECTED_OBJECTS
            ),
        "content_type_distribution_exact":
            content_type_oracle,
        "empty_text_only_56_structural_preambles":
            empty_preamble_oracle,
        "zero_empty_articles_or_annexes":
            (
                int(
                    empty_by_type.get(
                        "article",
                        0,
                    )
                )
                == 0
                and int(
                    empty_by_type.get(
                        "annex",
                        0,
                    )
                )
                == 0
            ),
        "all_metadata_ids_unique":
            (
                len(
                    ids
                )
                == EXPECTED_OBJECTS
                and duplicate_ids
                == {}
            ),
        "all_metadata_ids_recompute_exact":
            not bool(
                failures.get(
                    "id_recompute_mismatch"
                )
                or failures.get(
                    "id_recompute_error"
                )
            ),
        "all_metadata_celex_match_folder":
            not bool(
                failures.get(
                    "celex_mismatch"
                )
            ),
        "all_metadata_sources_reference_real_xml":
            not bool(
                failures.get(
                    "source_not_real_xml"
                )
            ),
        "legal_scopes_schema_valid":
            not bool(
                failures.get(
                    "legal_scopes_not_list"
                )
                or failures.get(
                    "legal_scope_row_not_dict"
                )
            ),
        "single_duplicate_article_number_is_raw_formex_collision":
            reconciled_duplicate_oracle,
        "empty_preambles_produce_zero_chunks":
            empty_preamble_chunk_boundary_green,
        "formex_069A_objects_remain_distinct_through_chunking":
            collision_chunk_boundary_green,
        "semantic_stage3_reconciled_green_for_stage4":
            (
                semantic_core_green
                and empty_preamble_chunk_boundary_green
                and collision_chunk_boundary_green
            ),
    }

    final_failures = [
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

    RECONCILED_JSON_SHA256SUMS.write_text(
        "".join(
            f"{hash_value}  {relative}\n"
            for relative, hash_value in sorted(
                json_hashes,
                key=lambda row:
                    row[
                        0
                    ].casefold(),
            )
        ),
        encoding="utf-8",
        newline="",
    )

    payload = {
        "phase":
            "P1-07B3C",
        "status":
            (
                "GREEN"
                if not final_failures
                else "RED"
            ),
        "checks":
            checks,
        "failures":
            final_failures,
        "hard_failure_counts":
            hard_failure_counts,
        "document_count":
            len(
                documents
            ),
        "total_objects":
            total_objects,
        "content_type_distribution":
            dict(
                sorted(
                    content_types.items()
                )
            ),
        "empty_text_distribution":
            dict(
                sorted(
                    empty_by_type.items()
                )
            ),
        "empty_preamble_count":
            len(
                empty_rows
            ),
        "duplicate_metadata_id_count":
            len(
                duplicate_ids
            ),
        "article_number_collision_groups":
            duplicate_article_groups,
        "reconciled_article_number_collision":
            {
                "document":
                    EXPECTED_DUPLICATE_DOCUMENT,
                "Article_number":
                    EXPECTED_DUPLICATE_NUMBER,
                "source_provenance":
                    "RAW_FORMEX_IDENTIFIER_COLLISION_PROVEN_BY_P1-07B3B",
            },
        "chunking_boundary_preview":
            {
                "empty_preamble_nonzero_chunk_failures":
                    empty_preamble_chunk_failures,
                "aifmd_069A_rows":
                    collision_chunk_rows,
            },
        "reconciled_stage3_json_sha256sums":
            str(
                RECONCILED_JSON_SHA256SUMS
            ),
        "reconciled_stage3_json_sha256sums_sha256":
            digest(
                RECONCILED_JSON_SHA256SUMS
            ),
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "runtime_data_input_modified":
            False,
        "b2_worktree_modified":
            False,
        "sealed_staging_modified":
            False,
        "external_network_used":
            False,
        "acquisition_invoked":
            False,
        "stage3_parser_invoked":
            False,
        "stage4_files_written":
            False,
        "chunk_document_boundary_preview_invoked":
            True,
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
        "Reconciled Stage3 JSON SHA256SUMS:",
        RECONCILED_JSON_SHA256SUMS.relative_to(
            ROOT
        ),
    )
    print(
        "Reconciled Stage3 JSON SHA256SUMS SHA256:",
        digest(
            RECONCILED_JSON_SHA256SUMS
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "B2 worktree modified:",
        False,
    )
    print(
        "Stage-4 files written:",
        False,
    )

    if final_failures:
        print(
            "P1-07B3C: RED — reconciled Stage-3 contract still has "
            "unexplained semantic failures; do not run full Stage 4."
        )
        return 1

    print(
        "P1-07B3C: GREEN / RECONCILED SEMANTIC STAGE-3 SEALED — "
        "5,174 objects satisfy the corrected corpus contract; the only "
        "Article_number collision is the proven raw FORMEX AIFMD 069A case, "
        "the 56 empty objects are structural preamble placeholders that "
        "produce zero chunks, and the two distinct 069A legal Articles remain "
        "distinct through the chunking boundary."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
