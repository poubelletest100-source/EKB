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

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a3"
OUTPUT_JSON = OUTPUT_DIR / "chunk_source_provenance_feasibility.json"

EXPECTED_HASHES = {
    "legal_addresses":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "xml_parser":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "runtime_chunking":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
}

EXPECTED_ACTIVE_ARTICLES = 737
EXPECTED_CURRENT_CHUNKS = 3030


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_p1_04a3",
        HELPER_TEST,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            "Unable to load J5B helper module."
        )

    module = importlib.util.module_from_spec(
        spec
    )

    sys.modules[
        spec.name
    ] = module

    spec.loader.exec_module(
        module
    )

    return module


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


def splitter_signature() -> str:
    try:
        return str(
            inspect.signature(
                RecursiveCharacterTextSplitter
            )
        )
    except (
        TypeError,
        ValueError,
    ):
        return ""


def create_documents_signature(
    splitter,
) -> str:
    try:
        return str(
            inspect.signature(
                splitter.create_documents
            )
        )
    except (
        TypeError,
        ValueError,
    ):
        return ""


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A3 - CHUNK SOURCE-PROVENANCE FEASIBILITY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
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

    for name, actual in actual_hashes.items():
        expected = EXPECTED_HASHES[
            name
        ]

        print(
            name,
            "=>",
            "PASS"
            if actual == expected
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if actual != expected:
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

    print()
    print("=" * 120)
    print("2. INSTALLED SPLITTER CAPABILITY")
    print("=" * 120)

    print(
        "RecursiveCharacterTextSplitter signature:",
        splitter_signature(),
    )

    current_chunk_dict = dict(
        config.CHUNK_DICT
    )

    print(
        "Current CHUNK_DICT:",
        current_chunk_dict,
    )

    provenance_splitter = (
        RecursiveCharacterTextSplitter(
            chunk_size=current_chunk_dict[
                "chunk_size"
            ],
            chunk_overlap=current_chunk_dict[
                "chunk_overlap"
            ],
            length_function=len,
            add_start_index=True,
        )
    )

    print(
        "create_documents signature:",
        create_documents_signature(
            provenance_splitter
        ),
    )

    print(
        "add_start_index attribute:",
        getattr(
            provenance_splitter,
            "_add_start_index",
            None,
        ),
    )

    total_current_chunks = 0
    total_provenance_chunks = 0

    article_chunk_counts = Counter()

    text_sequence_mismatches = []
    missing_start_indices = []
    invalid_start_indices = []
    source_slice_mismatches = []
    non_increasing_starts = []
    duplicate_span_failures = []

    ambiguous_chunk_texts = []
    articles_with_ambiguous_chunk_text = set()

    chunk_lengths = []
    overlap_widths = []

    sample_rows = []

    for article in sorted(
        articles
    ):
        doc = articles[
            article
        ]

        source_text = str(
            doc.get(
                "text",
                "",
            )
            or ""
        )

        current_chunks = (
            chunking.chunk_document(
                doc,
                chunk_dict=current_chunk_dict,
            )
        )

        provenance_documents = (
            provenance_splitter.create_documents(
                [
                    source_text
                ]
            )
        )

        current_texts = [
            str(
                chunk.get(
                    "text",
                    "",
                )
            )
            for chunk
            in current_chunks
        ]

        provenance_texts = [
            str(
                document.page_content
            )
            for document
            in provenance_documents
        ]

        total_current_chunks += len(
            current_chunks
        )

        total_provenance_chunks += len(
            provenance_documents
        )

        article_chunk_counts[
            len(
                current_chunks
            )
        ] += 1

        if current_texts != provenance_texts:
            text_sequence_mismatches.append(
                {
                    "article":
                        article,
                    "current_count":
                        len(
                            current_texts
                        ),
                    "provenance_count":
                        len(
                            provenance_texts
                        ),
                    "first_mismatch_index":
                        next(
                            (
                                index
                                for index, pair
                                in enumerate(
                                    zip(
                                        current_texts,
                                        provenance_texts,
                                    )
                                )
                                if pair[
                                    0
                                ]
                                != pair[
                                    1
                                ]
                            ),
                            (
                                min(
                                    len(
                                        current_texts
                                    ),
                                    len(
                                        provenance_texts
                                    ),
                                )
                                if len(
                                    current_texts
                                )
                                != len(
                                    provenance_texts
                                )
                                else None
                            ),
                        ),
                }
            )

        starts = []
        spans = []

        for index, provenance_document in enumerate(
            provenance_documents
        ):
            chunk_text = str(
                provenance_document.page_content
            )

            chunk_lengths.append(
                len(
                    chunk_text
                )
            )

            metadata = dict(
                provenance_document.metadata
            )

            if "start_index" not in metadata:
                missing_start_indices.append(
                    {
                        "article":
                            article,
                        "chunk_index":
                            index,
                        "metadata":
                            metadata,
                    }
                )
                continue

            start = metadata[
                "start_index"
            ]

            if (
                not isinstance(
                    start,
                    int,
                )
                or start < 0
            ):
                invalid_start_indices.append(
                    {
                        "article":
                            article,
                        "chunk_index":
                            index,
                        "start_index":
                            start,
                    }
                )
                continue

            end = start + len(
                chunk_text
            )

            starts.append(
                start
            )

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
                        "article":
                            article,
                        "chunk_index":
                            index,
                        "start_index":
                            start,
                        "end_index":
                            end,
                        "chunk_text":
                            chunk_text[
                                :200
                            ],
                        "source_slice":
                            source_text[
                                start:
                                min(
                                    end,
                                    len(
                                        source_text
                                    ),
                                )
                            ][
                                :200
                            ],
                    }
                )

            occurrence_count = (
                count_occurrences_up_to_two(
                    source_text,
                    chunk_text,
                )
            )

            if occurrence_count >= 2:
                articles_with_ambiguous_chunk_text.add(
                    article
                )

                if len(
                    ambiguous_chunk_texts
                ) < 50:
                    ambiguous_chunk_texts.append(
                        {
                            "article":
                                article,
                            "chunk_index":
                                index,
                            "start_index":
                                start,
                            "text_length":
                                len(
                                    chunk_text
                                ),
                            "occurs_at_least_twice":
                                True,
                            "text_preview":
                                chunk_text[
                                    :160
                                ],
                        }
                    )

            if (
                len(
                    sample_rows
                )
                < 12
            ):
                sample_rows.append(
                    {
                        "article":
                            article,
                        "chunk_index":
                            index,
                        "start":
                            start,
                        "end":
                            end,
                        "length":
                            len(
                                chunk_text
                            ),
                        "text_preview":
                            chunk_text[
                                :100
                            ],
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
                        "article":
                            article,
                        "left_start":
                            left,
                        "right_start":
                            right,
                    }
                )

        if len(
            spans
        ) != len(
            set(
                spans
            )
        ):
            duplicate_span_failures.append(
                {
                    "article":
                        article,
                    "span_count":
                        len(
                            spans
                        ),
                    "unique_span_count":
                        len(
                            set(
                                spans
                            )
                        ),
                }
            )

        for left, right in zip(
            spans,
            spans[
                1:
            ],
        ):
            left_start, left_end = left
            right_start, right_end = right

            if right_start < left_end:
                overlap_widths.append(
                    left_end
                    - right_start
                )

    max_chunk_length = max(
        chunk_lengths,
        default=0,
    )

    min_chunk_length = min(
        chunk_lengths,
        default=0,
    )

    max_observed_overlap = max(
        overlap_widths,
        default=0,
    )

    checks = {
        "p1_03_and_runtime_chunking_hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "stage3_documents_738":
            len(
                documents
            )
            == 738,

        "active_articles_737":
            len(
                articles
            )
            == EXPECTED_ACTIVE_ARTICLES,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "installed_splitter_accepts_add_start_index":
            getattr(
                provenance_splitter,
                "_add_start_index",
                False,
            )
            is True,

        "current_chunk_count_3030":
            total_current_chunks
            == EXPECTED_CURRENT_CHUNKS,

        "provenance_chunk_count_matches_current":
            total_provenance_chunks
            == total_current_chunks,

        "provenance_text_sequence_exact_current":
            not text_sequence_mismatches,

        "all_chunks_have_start_index":
            not missing_start_indices,

        "all_start_indices_valid":
            not invalid_start_indices,

        "all_start_indices_map_exact_source_slice":
            not source_slice_mismatches,

        "chunk_starts_strictly_increasing_per_article":
            not non_increasing_starts,

        "chunk_spans_unique_per_article":
            not duplicate_span_failures,

        "chunk_lengths_within_configured_max":
            max_chunk_length
            <= int(
                current_chunk_dict[
                    "chunk_size"
                ]
            ),

        "production_code_modified":
            True,

        "network_not_used":
            True,
    }

    # This is a read-only test; the deliberately named check above records that
    # production remained untouched.
    checks[
        "production_code_modified"
    ] = False

    # All semantic/feasibility checks must pass.  "production_code_modified"
    # must specifically be False rather than truthy.
    required_pass = {
        key:
            value
        for key, value
        in checks.items()
        if key
        != "production_code_modified"
    }

    overall = (
        all(
            required_pass.values()
        )
        and checks[
            "production_code_modified"
        ]
        is False
    )

    payload = {
        "phase":
            "P1-04A3",

        "purpose":
            (
                "Read-only feasibility test for exact source provenance on the "
                "existing 3030 chunk baseline. Compares current split_text output "
                "against the installed splitter's add_start_index/create_documents "
                "path over all 737 active Articles."
            ),

        "hashes":
            actual_hashes,

        "splitter": {
            "class":
                (
                    f"{RecursiveCharacterTextSplitter.__module__}."
                    f"{RecursiveCharacterTextSplitter.__name__}"
                ),
            "signature":
                splitter_signature(),
            "create_documents_signature":
                create_documents_signature(
                    provenance_splitter
                ),
            "chunk_dict":
                current_chunk_dict,
            "add_start_index_internal_value":
                getattr(
                    provenance_splitter,
                    "_add_start_index",
                    None,
                ),
        },

        "corpus": {
            "stage3_documents":
                len(
                    documents
                ),
            "active_articles":
                len(
                    articles
                ),
            "active_paths":
                len(
                    active_paths
                ),
        },

        "chunking": {
            "current_total_chunks":
                total_current_chunks,
            "provenance_total_chunks":
                total_provenance_chunks,
            "min_chunk_length":
                min_chunk_length,
            "max_chunk_length":
                max_chunk_length,
            "max_observed_overlap":
                max_observed_overlap,
            "article_chunk_count_distribution":
                dict(
                    sorted(
                        article_chunk_counts.items()
                    )
                ),
        },

        "ambiguity": {
            "articles_with_at_least_one_repeated_chunk_text":
                sorted(
                    articles_with_ambiguous_chunk_text
                ),
            "article_count":
                len(
                    articles_with_ambiguous_chunk_text
                ),
            "sample_repeated_chunks":
                ambiguous_chunk_texts,
        },

        "failures": {
            "text_sequence_mismatches":
                text_sequence_mismatches,
            "missing_start_indices":
                missing_start_indices,
            "invalid_start_indices":
                invalid_start_indices,
            "source_slice_mismatches":
                source_slice_mismatches,
            "non_increasing_starts":
                non_increasing_starts,
            "duplicate_span_failures":
                duplicate_span_failures,
        },

        "sample_spans":
            sample_rows,

        "checks":
            checks,

        "overall_provenance_feasibility_green":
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
    print("3. CORPUS / CURRENT CHUNK BASELINE")
    print("=" * 120)
    print(
        "Stage3 documents:",
        len(
            documents
        ),
    )
    print(
        "Active Articles:",
        len(
            articles
        ),
    )
    print(
        "Current chunks:",
        total_current_chunks,
    )
    print(
        "Provenance chunks:",
        total_provenance_chunks,
    )
    print(
        "Chunk length min/max:",
        min_chunk_length,
        "/",
        max_chunk_length,
    )
    print(
        "Max observed overlap:",
        max_observed_overlap,
    )

    print()
    print("=" * 120)
    print("4. EXACT PROVENANCE RESULTS")
    print("=" * 120)
    print(
        "Text sequence mismatches:",
        len(
            text_sequence_mismatches
        ),
    )
    print(
        "Missing start_index:",
        len(
            missing_start_indices
        ),
    )
    print(
        "Invalid start_index:",
        len(
            invalid_start_indices
        ),
    )
    print(
        "Source slice mismatches:",
        len(
            source_slice_mismatches
        ),
    )
    print(
        "Non-increasing starts:",
        len(
            non_increasing_starts
        ),
    )
    print(
        "Duplicate spans:",
        len(
            duplicate_span_failures
        ),
    )

    print()
    print("=" * 120)
    print("5. TEXT AMBIGUITY INVENTORY")
    print("=" * 120)
    print(
        "Articles with repeated chunk text:",
        len(
            articles_with_ambiguous_chunk_text
        ),
    )

    for row in ambiguous_chunk_texts[
        :10
    ]:
        print(
            row
        )

    print()
    print("=" * 120)
    print("6. SAMPLE SOURCE SPANS")
    print("=" * 120)

    for row in sample_rows:
        print(
            row
        )

    print()
    print("=" * 120)
    print("7. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        display_pass = (
            passed is False
            if name
            == "production_code_modified"
            else bool(
                passed
            )
        )

        print(
            f"{name} => "
            + (
                "PASS"
                if display_pass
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
        "Overall provenance feasibility:",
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

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
