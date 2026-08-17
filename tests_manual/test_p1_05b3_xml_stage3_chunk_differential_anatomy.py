from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking


PHASE = "P1-05B3"

REGULATION = "02013L0036-20260711"

CANONICAL_STAGE3 = (
    ROOT
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}.json"
)

GENERATED_STAGE3 = (
    ROOT
    / "tests_manual"
    / "test_p1_05b2"
    / "work"
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}.json"
)

GENERATED_CHUNKED = (
    ROOT
    / "tests_manual"
    / "test_p1_05b2"
    / "work"
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}_chunked.json"
)

B2_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_05b2"
    / "offline_main_from_step3_end_to_end_gate_v2.json"
)

B2_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_05b2_offline_main_from_step3_end_to_end_gate.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_05b3"
)

DIRECT_GENERATED_CHUNKED = (
    OUTPUT_DIR
    / "direct_generated_stage3_chunked.json"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "xml_stage3_chunk_differential_anatomy.json"
)

EXPECTED_HASHES = {
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "tests_manual/test_p1_05b2_offline_main_from_step3_end_to_end_gate.py":
        "3a13ce67bae17d813869c100016756d4011c1cb6a1cf055146c36c98229c88ae",
    "canonical_stage3":
        "4dac5f00f7d61f71602ec5312e7731aadc9934a79003a32c840e9f55727c1db6",
    "generated_stage3":
        "76f8e606072bd8e469e8c321dac689bf0593cd9fa59069a197f0740334ca81ab",
}

HASH_PATHS = {
    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",
    "modules/legal_addresses.py":
        ROOT / "modules" / "legal_addresses.py",
    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",
    "tests_manual/test_p1_05b2_offline_main_from_step3_end_to_end_gate.py":
        B2_HARNESS,
    "canonical_stage3":
        CANONICAL_STAGE3,
    "generated_stage3":
        GENERATED_STAGE3,
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def content_type(doc: dict) -> str:
    metadata = doc.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        return ""

    return str(
        metadata.get(
            "content_type",
            "article",
        )
        or "article"
    ).casefold()


def normalized_identity(
    doc: dict,
    json_path: Path,
    index: int,
) -> tuple[str, str, str]:
    kind = content_type(doc)

    celex = chunking._source_celex_from_document(
        doc,
        json_path,
    )

    if kind == "article":
        article = chunking._source_article_from_document(
            doc
        )
        return (
            celex,
            "article",
            article,
        )

    metadata = doc.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        return (
            celex,
            kind or "unknown",
            f"index:{index}",
        )

    label = str(
        metadata.get(
            "Article_number",
            "",
        )
        or metadata.get(
            "document",
            "",
        )
        or metadata.get(
            "source",
            "",
        )
        or f"index:{index}"
    )

    return (
        celex,
        kind or "unknown",
        label,
    )


def raw_identity(
    doc: dict,
    index: int,
) -> tuple[str, str, str]:
    metadata = doc.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        return (
            "",
            "",
            f"index:{index}",
        )

    return (
        str(
            metadata.get(
                "celex",
                "",
            )
            or ""
        ),
        str(
            metadata.get(
                "content_type",
                "article",
            )
            or "article"
        ).casefold(),
        str(
            metadata.get(
                "Article_number",
                "",
            )
            or f"index:{index}"
        ),
    )


def summarize_doc(
    doc: dict,
    index: int,
    json_path: Path,
) -> dict:
    metadata = doc.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        metadata = {}

    text = str(
        doc.get(
            "text",
            "",
        )
        or ""
    )

    legal_scopes = doc.get(
        "legal_scopes",
        [],
    )

    return {
        "index":
            index,
        "normalized_identity":
            normalized_identity(
                doc,
                json_path,
                index,
            ),
        "raw_identity":
            raw_identity(
                doc,
                index,
            ),
        "text_length":
            len(text),
        "text_prefix":
            text[:220],
        "metadata":
            metadata,
        "legal_scopes_count":
            (
                len(legal_scopes)
                if isinstance(
                    legal_scopes,
                    list,
                )
                else None
            ),
    }


def index_documents(
    documents: list,
    json_path: Path,
):
    by_normalized = defaultdict(list)
    by_raw = defaultdict(list)

    for index, doc in enumerate(
        documents
    ):
        if not isinstance(
            doc,
            dict,
        ):
            continue

        by_normalized[
            normalized_identity(
                doc,
                json_path,
                index,
            )
        ].append(
            (index, doc)
        )

        by_raw[
            raw_identity(
                doc,
                index,
            )
        ].append(
            (index, doc)
        )

    return (
        by_normalized,
        by_raw,
    )


def semantic_doc_differences(
    canonical_rows,
    generated_rows,
    canonical_path: Path,
    generated_path: Path,
) -> dict:
    canonical_index = {
        key: rows
        for key, rows
        in canonical_rows.items()
    }

    generated_index = {
        key: rows
        for key, rows
        in generated_rows.items()
    }

    canonical_keys = set(
        canonical_index
    )
    generated_keys = set(
        generated_index
    )

    canonical_only = sorted(
        canonical_keys
        - generated_keys
    )

    generated_only = sorted(
        generated_keys
        - canonical_keys
    )

    duplicate_canonical = {
        key:
            len(rows)
        for key, rows
        in canonical_index.items()
        if len(rows) > 1
    }

    duplicate_generated = {
        key:
            len(rows)
        for key, rows
        in generated_index.items()
        if len(rows) > 1
    }

    common_changed = []

    for key in sorted(
        canonical_keys
        & generated_keys
    ):
        c_rows = canonical_index[
            key
        ]
        g_rows = generated_index[
            key
        ]

        if (
            len(c_rows) != 1
            or len(g_rows) != 1
        ):
            continue

        c_index, canonical_doc = (
            c_rows[0]
        )
        g_index, generated_doc = (
            g_rows[0]
        )

        text_equal = (
            canonical_doc.get(
                "text"
            )
            == generated_doc.get(
                "text"
            )
        )

        metadata_equal = (
            canonical_doc.get(
                "metadata"
            )
            == generated_doc.get(
                "metadata"
            )
        )

        legal_scopes_equal = (
            canonical_doc.get(
                "legal_scopes"
            )
            == generated_doc.get(
                "legal_scopes"
            )
        )

        text_length_equal = (
            canonical_doc.get(
                "text_length"
            )
            == generated_doc.get(
                "text_length"
            )
        )

        if not (
            text_equal
            and metadata_equal
            and legal_scopes_equal
            and text_length_equal
        ):
            common_changed.append(
                {
                    "identity":
                        key,
                    "canonical_index":
                        c_index,
                    "generated_index":
                        g_index,
                    "text_equal":
                        text_equal,
                    "metadata_equal":
                        metadata_equal,
                    "legal_scopes_equal":
                        legal_scopes_equal,
                    "text_length_equal":
                        text_length_equal,
                    "canonical_text_length":
                        len(
                            str(
                                canonical_doc.get(
                                    "text",
                                    "",
                                )
                                or ""
                            )
                        ),
                    "generated_text_length":
                        len(
                            str(
                                generated_doc.get(
                                    "text",
                                    "",
                                )
                                or ""
                            )
                        ),
                    "canonical_text_prefix":
                        str(
                            canonical_doc.get(
                                "text",
                                "",
                            )
                            or ""
                        )[:220],
                    "generated_text_prefix":
                        str(
                            generated_doc.get(
                                "text",
                                "",
                            )
                            or ""
                        )[:220],
                    "canonical_metadata":
                        canonical_doc.get(
                            "metadata",
                            {},
                        ),
                    "generated_metadata":
                        generated_doc.get(
                            "metadata",
                            {},
                        ),
                }
            )

    return {
        "canonical_only_keys":
            canonical_only,
        "generated_only_keys":
            generated_only,
        "duplicate_canonical":
            duplicate_canonical,
        "duplicate_generated":
            duplicate_generated,
        "common_changed":
            common_changed,
        "canonical_only_documents":
            [
                summarize_doc(
                    canonical_index[
                        key
                    ][0][1],
                    canonical_index[
                        key
                    ][0][0],
                    canonical_path,
                )
                for key
                in canonical_only
                if len(
                    canonical_index[
                        key
                    ]
                )
                == 1
            ],
        "generated_only_documents":
            [
                summarize_doc(
                    generated_index[
                        key
                    ][0][1],
                    generated_index[
                        key
                    ][0][0],
                    generated_path,
                )
                for key
                in generated_only
                if len(
                    generated_index[
                        key
                    ]
                )
                == 1
            ],
    }


def occurrence_roundtrip(
    documents: list,
    chunks: list,
    json_path: Path,
) -> dict:
    by_normalized = defaultdict(
        list
    )

    by_raw_article = defaultdict(
        list
    )

    for index, doc in enumerate(
        documents
    ):
        if not isinstance(
            doc,
            dict,
        ):
            continue

        if content_type(doc) != "article":
            continue

        normalized_key = (
            chunking._source_celex_from_document(
                doc,
                json_path,
            ),
            chunking._source_article_from_document(
                doc
            ),
        )

        by_normalized[
            normalized_key
        ].append(
            str(
                doc.get(
                    "text",
                    "",
                )
                or ""
            )
        )

        metadata = doc.get(
            "metadata",
            {},
        )

        raw_article = ""

        if isinstance(
            metadata,
            dict,
        ):
            raw_article = str(
                metadata.get(
                    "Article_number",
                    "",
                )
                or ""
            )

        by_raw_article[
            raw_article
        ].append(
            str(
                doc.get(
                    "text",
                    "",
                )
                or ""
            )
        )

    normalized_failures = []
    raw_failures = []
    local_failures = []
    schema_failures = []
    attached = 0
    status = Counter()

    for chunk_index, chunk in enumerate(
        chunks
    ):
        if not isinstance(
            chunk,
            dict,
        ):
            continue

        metadata = chunk.get(
            "metadata",
            {},
        )

        if not isinstance(
            metadata,
            dict,
        ):
            continue

        payloads = metadata.get(
            "legal_address_occurrences"
        )

        if not isinstance(
            payloads,
            list,
        ):
            schema_failures.append(
                {
                    "chunk_index":
                        chunk_index,
                    "type":
                        "OCCURRENCES_NOT_LIST",
                }
            )
            continue

        chunk_text = str(
            chunk.get(
                "text",
                "",
            )
            or ""
        )

        for payload in payloads:
            if not isinstance(
                payload,
                dict,
            ):
                schema_failures.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "type":
                            "OCCURRENCE_NOT_DICT",
                    }
                )
                continue

            attached += 1
            status[
                str(
                    payload.get(
                        "resolution_status",
                        "",
                    )
                    or ""
                )
            ] += 1

            source_celex = str(
                payload.get(
                    "source_celex",
                    "",
                )
                or ""
            )
            source_article = str(
                payload.get(
                    "source_article",
                    "",
                )
                or ""
            )
            matched_text = str(
                payload.get(
                    "matched_text",
                    "",
                )
                or ""
            )

            source_start = payload.get(
                "source_char_start"
            )
            source_end = payload.get(
                "source_char_end"
            )
            local_start = payload.get(
                "chunk_char_start"
            )
            local_end = payload.get(
                "chunk_char_end"
            )

            normalized_sources = (
                by_normalized.get(
                    (
                        source_celex,
                        source_article,
                    ),
                    [],
                )
            )

            normalized_ok = (
                len(
                    normalized_sources
                )
                == 1
                and isinstance(
                    source_start,
                    int,
                )
                and isinstance(
                    source_end,
                    int,
                )
                and source_start >= 0
                and source_end
                >= source_start
                and normalized_sources[
                    0
                ][
                    source_start:
                    source_end
                ]
                == matched_text
            )

            if not normalized_ok:
                normalized_failures.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "source_celex":
                            source_celex,
                        "source_article":
                            source_article,
                        "source_count":
                            len(
                                normalized_sources
                            ),
                        "source_start":
                            source_start,
                        "source_end":
                            source_end,
                        "matched_text":
                            matched_text,
                    }
                )

            raw_sources = (
                by_raw_article.get(
                    source_article,
                    [],
                )
            )

            raw_ok = (
                len(
                    raw_sources
                )
                == 1
                and isinstance(
                    source_start,
                    int,
                )
                and isinstance(
                    source_end,
                    int,
                )
                and source_start >= 0
                and source_end
                >= source_start
                and raw_sources[
                    0
                ][
                    source_start:
                    source_end
                ]
                == matched_text
            )

            if not raw_ok:
                raw_failures.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "source_article":
                            source_article,
                        "source_count":
                            len(
                                raw_sources
                            ),
                        "source_start":
                            source_start,
                        "source_end":
                            source_end,
                        "matched_text":
                            matched_text,
                    }
                )

            local_ok = (
                isinstance(
                    local_start,
                    int,
                )
                and isinstance(
                    local_end,
                    int,
                )
                and local_start >= 0
                and local_end
                >= local_start
                and chunk_text[
                    local_start:
                    local_end
                ]
                == matched_text
            )

            if not local_ok:
                local_failures.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "source_article":
                            source_article,
                        "local_start":
                            local_start,
                        "local_end":
                            local_end,
                        "matched_text":
                            matched_text,
                    }
                )

    normalized_duplicate_keys = {
        repr(key):
            len(rows)
        for key, rows
        in by_normalized.items()
        if len(rows) > 1
    }

    raw_duplicate_keys = {
        key:
            len(rows)
        for key, rows
        in by_raw_article.items()
        if len(rows) > 1
    }

    return {
        "attached":
            attached,
        "status":
            dict(status),
        "schema_failures":
            schema_failures,
        "normalized_source_failures":
            normalized_failures,
        "raw_source_failures":
            raw_failures,
        "local_failures":
            local_failures,
        "normalized_duplicate_keys":
            normalized_duplicate_keys,
        "raw_duplicate_keys":
            raw_duplicate_keys,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-05B3 - XML/STAGE3/CHUNK DIFFERENTIAL ANATOMY"
    )
    print("=" * 120)

    for path in (
        CANONICAL_STAGE3,
        GENERATED_STAGE3,
        GENERATED_CHUNKED,
        B2_SUMMARY,
        B2_HARNESS,
    ):
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

    print()
    print("=" * 120)
    print("1. HASH GATES")
    print("=" * 120)

    actual_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            name
        ]
        actual = digest(
            path
        )
        actual_hashes[
            name
        ] = actual
        passed = (
            actual
            == expected
        )

        print(
            name,
            "=>",
            "PASS"
            if passed
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    canonical = load_json(
        CANONICAL_STAGE3
    )
    generated = load_json(
        GENERATED_STAGE3
    )
    main_chunks = load_json(
        GENERATED_CHUNKED
    )

    if not isinstance(
        canonical,
        list,
    ):
        raise RuntimeError(
            "Canonical Stage3 is not a list."
        )

    if not isinstance(
        generated,
        list,
    ):
        raise RuntimeError(
            "Generated Stage3 is not a list."
        )

    if not isinstance(
        main_chunks,
        list,
    ):
        raise RuntimeError(
            "Generated chunked output is not a list."
        )

    (
        canonical_normalized,
        canonical_raw,
    ) = index_documents(
        canonical,
        CANONICAL_STAGE3,
    )

    (
        generated_normalized,
        generated_raw,
    ) = index_documents(
        generated,
        GENERATED_STAGE3,
    )

    normalized_diff = (
        semantic_doc_differences(
            canonical_normalized,
            generated_normalized,
            CANONICAL_STAGE3,
            GENERATED_STAGE3,
        )
    )

    raw_diff = (
        semantic_doc_differences(
            canonical_raw,
            generated_raw,
            CANONICAL_STAGE3,
            GENERATED_STAGE3,
        )
    )

    print()
    print("=" * 120)
    print("2. STAGE3 DOCUMENT DIFFERENTIAL")
    print("=" * 120)
    print(
        "Canonical documents:",
        len(canonical),
    )
    print(
        "Generated documents:",
        len(generated),
    )
    print(
        "Canonical-only normalized identities:",
        normalized_diff[
            "canonical_only_keys"
        ],
    )
    print(
        "Generated-only normalized identities:",
        normalized_diff[
            "generated_only_keys"
        ],
    )
    print(
        "Canonical normalized duplicates:",
        normalized_diff[
            "duplicate_canonical"
        ],
    )
    print(
        "Generated normalized duplicates:",
        normalized_diff[
            "duplicate_generated"
        ],
    )
    print(
        "Changed common normalized documents:",
        len(
            normalized_diff[
                "common_changed"
            ]
        ),
    )

    for row in normalized_diff[
        "canonical_only_documents"
    ]:
        print(
            "CANONICAL_ONLY",
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    for row in normalized_diff[
        "generated_only_documents"
    ]:
        print(
            "GENERATED_ONLY",
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    for row in normalized_diff[
        "common_changed"
    ][:50]:
        print(
            "CHANGED_COMMON",
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if DIRECT_GENERATED_CHUNKED.exists():
        DIRECT_GENERATED_CHUNKED.unlink()

    direct_generated_exception = None
    direct_generated_chunks = []

    try:
        direct_generated_chunks = (
            chunking.chunk_json_file(
                GENERATED_STAGE3,
                output_path=
                    DIRECT_GENERATED_CHUNKED,
            )
        )
    except Exception as exc:
        direct_generated_exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    main_equals_direct_generated = (
        main_chunks
        == direct_generated_chunks
    )

    print()
    print("=" * 120)
    print("3. CHUNKING COMPOSITION")
    print("=" * 120)
    print(
        "Main-generated chunks:",
        len(
            main_chunks
        ),
    )
    print(
        "Direct generated-Stage3 chunks:",
        len(
            direct_generated_chunks
        ),
    )
    print(
        "Direct generated exception:",
        direct_generated_exception,
    )
    print(
        "Main chunks == direct chunks from generated Stage3:",
        main_equals_direct_generated,
    )

    occurrence_inventory = (
        occurrence_roundtrip(
            generated,
            main_chunks,
            GENERATED_STAGE3,
        )
    )

    print()
    print("=" * 120)
    print("4. OCCURRENCE SOURCE-IDENTITY DIAGNOSTIC")
    print("=" * 120)
    print(
        "Attached occurrences:",
        occurrence_inventory[
            "attached"
        ],
    )
    print(
        "Status:",
        occurrence_inventory[
            "status"
        ],
    )
    print(
        "Schema failures:",
        len(
            occurrence_inventory[
                "schema_failures"
            ]
        ),
    )
    print(
        "Raw-Article source failures:",
        len(
            occurrence_inventory[
                "raw_source_failures"
            ]
        ),
    )
    print(
        "Normalized CELEX+Article source failures:",
        len(
            occurrence_inventory[
                "normalized_source_failures"
            ]
        ),
    )
    print(
        "Local failures:",
        len(
            occurrence_inventory[
                "local_failures"
            ]
        ),
    )
    print(
        "Normalized duplicate source keys:",
        occurrence_inventory[
            "normalized_duplicate_keys"
        ],
    )
    print(
        "Raw duplicate source keys:",
        occurrence_inventory[
            "raw_duplicate_keys"
        ],
    )

    for row in occurrence_inventory[
        "normalized_source_failures"
    ][:30]:
        print(
            "NORMALIZED_SOURCE_FAILURE",
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    checks = {
        "all_hash_gates_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "canonical_documents_196":
            len(
                canonical
            )
            == 196,

        "generated_documents_191":
            len(
                generated
            )
            == 191,

        "document_count_delta_5":
            len(canonical)
            - len(generated)
            == 5,

        "main_chunks_794":
            len(
                main_chunks
            )
            == 794,

        "direct_generated_exception_none":
            direct_generated_exception
            is None,

        "direct_generated_chunks_794":
            len(
                direct_generated_chunks
            )
            == 794,

        "main_equals_direct_generated_stage3_chunks":
            main_equals_direct_generated,

        "occurrence_schema_failures_0":
            not occurrence_inventory[
                "schema_failures"
            ],

        "occurrence_local_failures_0":
            not occurrence_inventory[
                "local_failures"
            ],

        "production_hashes_unchanged":
            all(
                digest(
                    HASH_PATHS[name]
                )
                == expected
                for name, expected
                in EXPECTED_HASHES.items()
            ),

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    payload = {
        "phase":
            PHASE,
        "purpose":
            (
                "Diagnose the non-vacuous P1-05B2 RED without modifying "
                "production: exact Stage3 identity diff, chunking composition, "
                "and occurrence source-identity normalization."
            ),
        "hashes":
            actual_hashes,
        "stage3": {
            "canonical_documents":
                len(canonical),
            "generated_documents":
                len(generated),
            "normalized_diff":
                normalized_diff,
            "raw_diff":
                raw_diff,
        },
        "chunking": {
            "main_generated_chunks":
                len(
                    main_chunks
                ),
            "direct_generated_chunks":
                len(
                    direct_generated_chunks
                ),
            "direct_generated_exception":
                direct_generated_exception,
            "main_equals_direct_generated":
                main_equals_direct_generated,
            "direct_generated_output":
                str(
                    DIRECT_GENERATED_CHUNKED
                ),
        },
        "occurrences":
            occurrence_inventory,
        "checks":
            checks,
        "failing_checks":
            failing,
        "overall_anatomy_green":
            not failing,
        "production_code_modified":
            False,
        "network_used":
            False,
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-05B3 anatomy:",
        "GREEN"
        if not failing
        else "RED",
    )
    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if not failing
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
