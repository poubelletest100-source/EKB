from __future__ import annotations

from collections import Counter
from hashlib import sha256
import importlib.util
import inspect
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from langchain_text_splitters import RecursiveCharacterTextSplitter
from modules import chunking


LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"
RUNTIME_CHUNKING = ROOT / "modules" / "chunking.py"

HELPER_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a3b"
OUTPUT_JSON = OUTPUT_DIR / "chunk_source_provenance_harness_reconciliation.json"

EXPECTED_HASHES = {
    "legal_addresses":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "xml_parser":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "runtime_chunking":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
}

EXPECTED_STAGE3_DOCUMENTS = 738
EXPECTED_ACTIVE_ARTICLES = 737
EXPECTED_ARTICLE_CHUNKS = 3012
EXPECTED_NON_ARTICLE_DOCUMENTS = 1
EXPECTED_NON_ARTICLE_CHUNKS = 18
EXPECTED_ALL_STAGE3_CHUNKS = 3030


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_p1_04a3b",
        HELPER_TEST,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            "Unable to load J5B helper module."
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def document_sequence(documents) -> list[dict]:
    if isinstance(documents, dict):
        return list(documents.values())

    if isinstance(documents, (list, tuple)):
        return list(documents)

    return list(documents)


def doc_fingerprint(doc: dict) -> tuple[str, str]:
    text = str(doc.get("text", "") or "")
    metadata = doc.get("metadata", {})
    try:
        metadata_serialized = json.dumps(
            metadata,
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        )
    except TypeError:
        metadata_serialized = repr(metadata)

    return (
        text,
        metadata_serialized,
    )


def article_number(doc: dict) -> str:
    metadata = doc.get("metadata", {}) or {}

    for key in (
        "Article_number",
        "article_number",
        "article",
        "source_article",
    ):
        value = metadata.get(key)

        if value is not None and str(value).strip():
            return str(value).strip()

    return ""


def count_occurrences_up_to_two(
    text: str,
    needle: str,
) -> int:
    if not needle:
        return 0

    count = 0
    start = 0

    while True:
        index = text.find(
            needle,
            start,
        )

        if index < 0:
            return count

        count += 1

        if count >= 2:
            return count

        start = index + 1


def validate_doc_chunks(
    doc: dict,
    *,
    label: str,
    splitter: RecursiveCharacterTextSplitter,
    chunk_dict: dict,
) -> dict:
    source_text = str(
        doc.get(
            "text",
            "",
        )
        or ""
    )

    current_chunks = chunking.chunk_document(
        doc,
        chunk_dict=chunk_dict,
    )

    provenance_documents = splitter.create_documents(
        [
            source_text
        ]
    )

    current_texts = [
        str(
            row.get(
                "text",
                "",
            )
        )
        for row
        in current_chunks
    ]

    provenance_texts = [
        str(
            row.page_content
        )
        for row
        in provenance_documents
    ]

    text_sequence_exact = (
        current_texts
        == provenance_texts
    )

    missing_start_indices = []
    invalid_start_indices = []
    source_slice_mismatches = []
    non_increasing_starts = []
    duplicate_spans = False
    repeated_text_rows = []
    naive_first_find_mismatches = []

    starts = []
    spans = []

    for index, row in enumerate(
        provenance_documents
    ):
        chunk_text = str(
            row.page_content
        )

        metadata = dict(
            row.metadata
        )

        if "start_index" not in metadata:
            missing_start_indices.append(index)
            continue

        start = metadata[
            "start_index"
        ]

        if (
            not isinstance(start, int)
            or start < 0
        ):
            invalid_start_indices.append(
                {
                    "chunk_index": index,
                    "start_index": start,
                }
            )
            continue

        end = (
            start
            + len(
                chunk_text
            )
        )

        starts.append(start)
        spans.append(
            (
                start,
                end,
            )
        )

        if (
            end > len(
                source_text
            )
            or source_text[
                start:
                end
            ]
            != chunk_text
        ):
            source_slice_mismatches.append(
                {
                    "chunk_index": index,
                    "start": start,
                    "end": end,
                }
            )

        occurrence_count = (
            count_occurrences_up_to_two(
                source_text,
                chunk_text,
            )
        )

        if occurrence_count >= 2:
            repeated_text_rows.append(
                {
                    "chunk_index": index,
                    "start_index": start,
                    "text_length": len(chunk_text),
                    "preview": chunk_text[:160],
                }
            )

        naive_start = source_text.find(
            chunk_text
        )

        if (
            naive_start >= 0
            and naive_start
            != start
        ):
            naive_first_find_mismatches.append(
                {
                    "chunk_index": index,
                    "exact_start_index": start,
                    "naive_first_find": naive_start,
                    "text_length": len(chunk_text),
                    "preview": chunk_text[:160],
                }
            )

    for left, right in zip(
        starts,
        starts[
            1:
        ],
    ):
        if right <= left:
            non_increasing_starts.append(
                {
                    "left": left,
                    "right": right,
                }
            )

    duplicate_spans = (
        len(
            spans
        )
        != len(
            set(
                spans
            )
        )
    )

    return {
        "label":
            label,
        "article_number":
            article_number(
                doc
            ),
        "source_text_length":
            len(
                source_text
            ),
        "current_chunk_count":
            len(
                current_chunks
            ),
        "provenance_chunk_count":
            len(
                provenance_documents
            ),
        "text_sequence_exact":
            text_sequence_exact,
        "missing_start_indices":
            missing_start_indices,
        "invalid_start_indices":
            invalid_start_indices,
        "source_slice_mismatches":
            source_slice_mismatches,
        "non_increasing_starts":
            non_increasing_starts,
        "duplicate_spans":
            duplicate_spans,
        "repeated_text_rows":
            repeated_text_rows,
        "naive_first_find_mismatches":
            naive_first_find_mismatches,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A3B - CHUNK SOURCE-PROVENANCE HARNESS RECONCILIATION"
    )
    print("=" * 120)

    actual_hashes = {
        "legal_addresses":
            digest(
                LEGAL_ADDRESSES
            ),
        "xml_parser":
            digest(
                XML_PARSER
            ),
        "runtime_chunking":
            digest(
                RUNTIME_CHUNKING
            ),
    }

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
    print("=" * 120)

    for name, actual in actual_hashes.items():
        expected = EXPECTED_HASHES[name]
        ok = actual == expected

        print(
            name,
            "=>",
            "PASS" if ok else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not ok:
            raise RuntimeError(
                f"Frozen input mismatch: {name}"
            )

    helper = load_helper()

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    all_docs = document_sequence(
        documents
    )

    article_docs = list(
        articles.values()
    )

    article_identity_ids = {
        id(
            doc
        )
        for doc
        in article_docs
    }

    non_article_docs = [
        doc
        for doc
        in all_docs
        if id(
            doc
        )
        not in article_identity_ids
    ]

    # Defensive fallback in case parse_stage3 materializes copied dicts.
    if len(non_article_docs) != (
        len(
            all_docs
        )
        - len(
            article_docs
        )
    ):
        article_fingerprints = Counter(
            doc_fingerprint(
                doc
            )
            for doc
            in article_docs
        )

        remaining = []

        for doc in all_docs:
            fingerprint = doc_fingerprint(
                doc
            )

            if article_fingerprints[
                fingerprint
            ]:
                article_fingerprints[
                    fingerprint
                ] -= 1
            else:
                remaining.append(
                    doc
                )

        non_article_docs = remaining

    chunk_dict = dict(
        config.CHUNK_DICT
    )

    provenance_splitter = (
        RecursiveCharacterTextSplitter(
            chunk_size=chunk_dict[
                "chunk_size"
            ],
            chunk_overlap=chunk_dict[
                "chunk_overlap"
            ],
            length_function=len,
            add_start_index=True,
        )
    )

    print()
    print("=" * 120)
    print("2. DOCUMENT PARTITION")
    print("=" * 120)
    print(
        "Stage3 documents:",
        len(
            all_docs
        ),
    )
    print(
        "Active Article documents:",
        len(
            article_docs
        ),
    )
    print(
        "Non-Article documents:",
        len(
            non_article_docs
        ),
    )

    article_results = []

    for article in sorted(
        articles
    ):
        article_results.append(
            validate_doc_chunks(
                articles[
                    article
                ],
                label=f"ARTICLE:{article}",
                splitter=provenance_splitter,
                chunk_dict=chunk_dict,
            )
        )

    non_article_results = []

    for index, doc in enumerate(
        non_article_docs
    ):
        non_article_results.append(
            validate_doc_chunks(
                doc,
                label=f"NON_ARTICLE:{index}",
                splitter=provenance_splitter,
                chunk_dict=chunk_dict,
            )
        )

    all_results = (
        article_results
        + non_article_results
    )

    article_current_chunks = sum(
        row[
            "current_chunk_count"
        ]
        for row
        in article_results
    )

    article_provenance_chunks = sum(
        row[
            "provenance_chunk_count"
        ]
        for row
        in article_results
    )

    non_article_current_chunks = sum(
        row[
            "current_chunk_count"
        ]
        for row
        in non_article_results
    )

    non_article_provenance_chunks = sum(
        row[
            "provenance_chunk_count"
        ]
        for row
        in non_article_results
    )

    total_current_chunks = (
        article_current_chunks
        + non_article_current_chunks
    )

    total_provenance_chunks = (
        article_provenance_chunks
        + non_article_provenance_chunks
    )

    text_sequence_failures = [
        row[
            "label"
        ]
        for row
        in all_results
        if not row[
            "text_sequence_exact"
        ]
    ]

    missing_start_index_total = sum(
        len(
            row[
                "missing_start_indices"
            ]
        )
        for row
        in all_results
    )

    invalid_start_index_total = sum(
        len(
            row[
                "invalid_start_indices"
            ]
        )
        for row
        in all_results
    )

    source_slice_mismatch_total = sum(
        len(
            row[
                "source_slice_mismatches"
            ]
        )
        for row
        in all_results
    )

    non_increasing_total = sum(
        len(
            row[
                "non_increasing_starts"
            ]
        )
        for row
        in all_results
    )

    duplicate_span_docs = [
        row[
            "label"
        ]
        for row
        in all_results
        if row[
            "duplicate_spans"
        ]
    ]

    repeated_text_rows = [
        {
            "document":
                row[
                    "label"
                ],
            **item,
        }
        for row
        in all_results
        for item
        in row[
            "repeated_text_rows"
        ]
    ]

    naive_find_mismatches = [
        {
            "document":
                row[
                    "label"
                ],
            **item,
        }
        for row
        in all_results
        for item
        in row[
            "naive_first_find_mismatches"
        ]
    ]

    non_article_inventory = [
        {
            "label":
                row[
                    "label"
                ],
            "article_number":
                row[
                    "article_number"
                ],
            "source_text_length":
                row[
                    "source_text_length"
                ],
            "current_chunk_count":
                row[
                    "current_chunk_count"
                ],
            "provenance_chunk_count":
                row[
                    "provenance_chunk_count"
                ],
            "text_sequence_exact":
                row[
                    "text_sequence_exact"
                ],
        }
        for row
        in non_article_results
    ]

    checks = {
        "hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "stage3_documents_738":
            len(
                all_docs
            )
            == EXPECTED_STAGE3_DOCUMENTS,

        "active_articles_737":
            len(
                article_docs
            )
            == EXPECTED_ACTIVE_ARTICLES,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "non_article_documents_1":
            len(
                non_article_docs
            )
            == EXPECTED_NON_ARTICLE_DOCUMENTS,

        "article_chunks_3012":
            article_current_chunks
            == EXPECTED_ARTICLE_CHUNKS,

        "non_article_chunks_18":
            non_article_current_chunks
            == EXPECTED_NON_ARTICLE_CHUNKS,

        "all_stage3_chunks_3030":
            total_current_chunks
            == EXPECTED_ALL_STAGE3_CHUNKS,

        "article_provenance_chunk_count_exact":
            article_provenance_chunks
            == article_current_chunks,

        "non_article_provenance_chunk_count_exact":
            non_article_provenance_chunks
            == non_article_current_chunks,

        "all_provenance_chunk_count_3030":
            total_provenance_chunks
            == EXPECTED_ALL_STAGE3_CHUNKS,

        "all_chunk_text_sequences_exact":
            not text_sequence_failures,

        "all_chunks_have_start_index":
            missing_start_index_total
            == 0,

        "all_start_indices_valid":
            invalid_start_index_total
            == 0,

        "all_start_indices_map_exact_source_slice":
            source_slice_mismatch_total
            == 0,

        "all_chunk_starts_strictly_increasing":
            non_increasing_total
            == 0,

        "all_chunk_spans_unique_per_document":
            not duplicate_span_docs,

        "naive_find_is_proven_unsafe_somewhere":
            bool(
                naive_find_mismatches
            ),

        "production_code_unmodified":
            digest(
                RUNTIME_CHUNKING
            )
            == EXPECTED_HASHES[
                "runtime_chunking"
            ],

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-04A3B",
        "purpose":
            (
                "Reconcile the A3 3012-vs-3030 harness discrepancy by separating "
                "737 active Article documents from the one non-Article Stage3 "
                "document, while re-validating exact add_start_index provenance "
                "over all 738 Stage3 documents."
            ),
        "hashes":
            actual_hashes,
        "document_partition": {
            "stage3_documents":
                len(
                    all_docs
                ),
            "active_articles":
                len(
                    article_docs
                ),
            "non_article_documents":
                len(
                    non_article_docs
                ),
            "non_article_inventory":
                non_article_inventory,
        },
        "chunk_counts": {
            "article_current":
                article_current_chunks,
            "article_provenance":
                article_provenance_chunks,
            "non_article_current":
                non_article_current_chunks,
            "non_article_provenance":
                non_article_provenance_chunks,
            "all_current":
                total_current_chunks,
            "all_provenance":
                total_provenance_chunks,
        },
        "provenance_failures": {
            "text_sequence_failures":
                text_sequence_failures,
            "missing_start_index_total":
                missing_start_index_total,
            "invalid_start_index_total":
                invalid_start_index_total,
            "source_slice_mismatch_total":
                source_slice_mismatch_total,
            "non_increasing_start_total":
                non_increasing_total,
            "duplicate_span_documents":
                duplicate_span_docs,
        },
        "ambiguity": {
            "repeated_chunk_text_rows":
                repeated_text_rows,
            "naive_first_find_mismatches":
                naive_find_mismatches,
        },
        "checks":
            checks,
        "overall_harness_reconciliation_green":
            overall,
        "production_code_modified":
            False,
        "network_used":
            False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("3. RECONCILED CHUNK COUNTS")
    print("=" * 120)
    print(
        "Article chunks:",
        article_current_chunks,
    )
    print(
        "Non-Article chunks:",
        non_article_current_chunks,
    )
    print(
        "All Stage3 chunks:",
        total_current_chunks,
    )
    print(
        "All provenance chunks:",
        total_provenance_chunks,
    )
    print(
        "Identity:",
        f"{article_current_chunks} + {non_article_current_chunks} = {total_current_chunks}",
    )

    print()
    print("=" * 120)
    print("4. NON-ARTICLE DOCUMENT INVENTORY")
    print("=" * 120)

    for row in non_article_inventory:
        print(
            row
        )

    print()
    print("=" * 120)
    print("5. PROVENANCE FAILURE COUNTS")
    print("=" * 120)
    print(
        "Text sequence failures:",
        len(
            text_sequence_failures
        ),
    )
    print(
        "Missing start_index:",
        missing_start_index_total,
    )
    print(
        "Invalid start_index:",
        invalid_start_index_total,
    )
    print(
        "Source slice mismatches:",
        source_slice_mismatch_total,
    )
    print(
        "Non-increasing starts:",
        non_increasing_total,
    )
    print(
        "Duplicate-span documents:",
        len(
            duplicate_span_docs
        ),
    )

    print()
    print("=" * 120)
    print("6. NAIVE TEXT-SEARCH SAFETY")
    print("=" * 120)
    print(
        "Repeated chunk-text rows:",
        len(
            repeated_text_rows
        ),
    )
    print(
        "Naive first-find mismatches:",
        len(
            naive_find_mismatches
        ),
    )

    for row in naive_find_mismatches[
        :10
    ]:
        print(
            row
        )

    print()
    print("=" * 120)
    print("7. ASSERTIONS")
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
    print("8. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall A3 harness reconciliation:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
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

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
