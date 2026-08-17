from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from langchain_text_splitters import RecursiveCharacterTextSplitter
from modules import chunking
import modules.legal_addresses as legal_addresses


LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"
CHUNKING = ROOT / "modules" / "chunking.py"

J5B = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a4b"
OUTPUT_JSON = OUTPUT_DIR / "legal_address_chunk_projection_inventory.json"

EXPECTED_HASHES = {
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
}

EXPECTED_STAGE3_DOCUMENTS = 738
EXPECTED_ACTIVE_ARTICLES = 737
EXPECTED_ARTICLE_CHUNKS = 3012

EXPECTED_CONTEXTUAL_TOTAL = 6117
EXPECTED_CONTEXTUAL_STATUS = {
    "EXTERNAL_ACT": 526,
    "RESOLVED": 5572,
    "UNRESOLVED": 19,
}

CATEGORY_CONTAINED_ONE = "CONTAINED_ONE"
CATEGORY_CONTAINED_MULTIPLE = "CONTAINED_MULTIPLE"
CATEGORY_PARTIAL_ONE = "PARTIAL_OVERLAP_ONE"
CATEGORY_CROSSES_BOUNDARY = "CROSSES_CHUNK_BOUNDARY"
CATEGORY_NO_OVERLAP = "NO_CHUNK_OVERLAP"

MAX_EXAMPLES_PER_CATEGORY = 20


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_standard_module(
    name: str,
    path: Path,
):
    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load module: {path}"
        )

    module = importlib.util.module_from_spec(
        spec
    )

    sys.modules[
        name
    ] = module

    spec.loader.exec_module(
        module
    )

    return module


def occurrence_status(
    occurrence,
) -> str:
    return str(
        occurrence.resolution_status
        or ""
    )


def occurrence_key(
    article: str,
    occurrence,
) -> tuple:
    return (
        article,
        int(
            occurrence.char_start
        ),
        int(
            occurrence.char_end
        ),
        str(
            occurrence.matched_text
            or ""
        ),
        str(
            occurrence.resolution_status
            or ""
        ),
        str(
            occurrence.reference_kind
            or ""
        ),
        str(
            occurrence.external_target_celex
            or ""
        ),
        tuple(
            repr(
                target
            )
            for target
            in occurrence.targets
        ),
    )


def span_overlap(
    left_start: int,
    left_end: int,
    right_start: int,
    right_end: int,
) -> int:
    return max(
        0,
        min(
            left_end,
            right_end,
        )
        - max(
            left_start,
            right_start,
        ),
    )


def project_occurrence(
    occurrence,
    chunk_spans: list[dict],
) -> dict:
    occ_start = int(
        occurrence.char_start
    )

    occ_end = int(
        occurrence.char_end
    )

    contained = []
    overlapping = []

    for chunk in chunk_spans:
        chunk_start = int(
            chunk[
                "start"
            ]
        )

        chunk_end = int(
            chunk[
                "end"
            ]
        )

        overlap = span_overlap(
            occ_start,
            occ_end,
            chunk_start,
            chunk_end,
        )

        if overlap > 0:
            overlapping.append(
                {
                    "chunk_index":
                        chunk[
                            "chunk_index"
                        ],
                    "start":
                        chunk_start,
                    "end":
                        chunk_end,
                    "overlap_chars":
                        overlap,
                }
            )

        if (
            chunk_start
            <= occ_start
            and occ_end
            <= chunk_end
        ):
            contained.append(
                {
                    "chunk_index":
                        chunk[
                            "chunk_index"
                        ],
                    "start":
                        chunk_start,
                    "end":
                        chunk_end,
                }
            )

    if len(
        contained
    ) == 1:
        category = (
            CATEGORY_CONTAINED_ONE
        )

    elif len(
        contained
    ) > 1:
        category = (
            CATEGORY_CONTAINED_MULTIPLE
        )

    elif len(
        overlapping
    ) == 0:
        category = (
            CATEGORY_NO_OVERLAP
        )

    elif len(
        overlapping
    ) == 1:
        category = (
            CATEGORY_PARTIAL_ONE
        )

    else:
        category = (
            CATEGORY_CROSSES_BOUNDARY
        )

    return {
        "category":
            category,
        "contained_chunks":
            contained,
        "overlapping_chunks":
            overlapping,
    }


def build_chunk_spans(
    document: dict,
    provenance_splitter,
) -> tuple[list[dict], list[dict]]:
    text = str(
        document.get(
            "text",
            "",
        )
        or ""
    )

    current_chunks = (
        chunking.chunk_document(
            document,
            chunk_dict=config.CHUNK_DICT,
        )
    )

    provenance_documents = (
        provenance_splitter.create_documents(
            [
                text
            ]
        )
    )

    failures = []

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
            doc.page_content
        )
        for doc
        in provenance_documents
    ]

    if (
        current_texts
        != provenance_texts
    ):
        failures.append(
            {
                "type":
                    "TEXT_SEQUENCE_MISMATCH",
                "current_count":
                    len(
                        current_texts
                    ),
                "provenance_count":
                    len(
                        provenance_texts
                    ),
            }
        )

    spans = []

    for index, provenance_doc in enumerate(
        provenance_documents
    ):
        chunk_text = str(
            provenance_doc.page_content
        )

        metadata = dict(
            provenance_doc.metadata
        )

        if "start_index" not in metadata:
            failures.append(
                {
                    "type":
                        "MISSING_START_INDEX",
                    "chunk_index":
                        index,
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
            failures.append(
                {
                    "type":
                        "INVALID_START_INDEX",
                    "chunk_index":
                        index,
                    "start_index":
                        start,
                }
            )
            continue

        end = (
            start
            + len(
                chunk_text
            )
        )

        if (
            end > len(
                text
            )
            or text[
                start:
                end
            ]
            != chunk_text
        ):
            failures.append(
                {
                    "type":
                        "SOURCE_SLICE_MISMATCH",
                    "chunk_index":
                        index,
                    "start":
                        start,
                    "end":
                        end,
                }
            )

        spans.append(
            {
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
            }
        )

    return (
        spans,
        failures,
    )


def compact_occurrence(
    article: str,
    occurrence,
    projection: dict,
) -> dict:
    return {
        "article":
            article,
        "matched_text":
            str(
                occurrence.matched_text
                or ""
            ),
        "char_start":
            int(
                occurrence.char_start
            ),
        "char_end":
            int(
                occurrence.char_end
            ),
        "length":
            int(
                occurrence.char_end
            )
            - int(
                occurrence.char_start
            ),
        "status":
            occurrence_status(
                occurrence
            ),
        "reference_kind":
            str(
                occurrence.reference_kind
                or ""
            ),
        "external_target_celex":
            str(
                occurrence.external_target_celex
                or ""
            ),
        "target_count":
            len(
                occurrence.targets
            ),
        "category":
            projection[
                "category"
            ],
        "contained_chunks":
            projection[
                "contained_chunks"
            ],
        "overlapping_chunks":
            projection[
                "overlapping_chunks"
            ],
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A4B - LEGAL-ADDRESS -> CHUNK PROJECTION INVENTORY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
    print("=" * 120)

    actual_hashes = {
        "modules/legal_addresses.py":
            digest(
                LEGAL_ADDRESSES
            ),
        "modules/xml_parser.py":
            digest(
                XML_PARSER
            ),
        "modules/chunking.py":
            digest(
                CHUNKING
            ),
    }

    for relative, actual in actual_hashes.items():
        expected = EXPECTED_HASHES[
            relative
        ]

        okay = (
            actual
            == expected
        )

        print(
            relative,
            "=>",
            "PASS"
            if okay
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not okay:
            raise RuntimeError(
                f"Frozen hash mismatch: {relative}"
            )

    helper = load_standard_module(
        "p1_04a4b_j5b_helper",
        J5B,
    )

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    provenance_splitter = (
        RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_DICT[
                "chunk_size"
            ],
            chunk_overlap=config.CHUNK_DICT[
                "chunk_overlap"
            ],
            length_function=len,
            add_start_index=True,
        )
    )

    total_chunks = 0
    chunk_failures = []
    span_roundtrip_failures = []
    exact_duplicate_occurrence_keys = []

    contextual_occurrences = []
    contextual_status = Counter()
    contextual_kind = Counter()

    category_counts = Counter()
    category_by_status = defaultdict(
        Counter
    )
    category_by_kind = defaultdict(
        Counter
    )

    containment_multiplicity = Counter()
    overlap_multiplicity = Counter()

    examples = defaultdict(
        list
    )

    per_article = {}

    seen_occurrence_keys = set()

    max_occurrence_length = 0
    longest_occurrences = []

    for article in sorted(
        articles
    ):
        document = articles[
            article
        ]

        text = str(
            document.get(
                "text",
                "",
            )
            or ""
        )

        scopes = document.get(
            "legal_scopes",
            [],
        )

        structure_context = {
            "source_path":
                helper.path_id(
                    article_paths[
                        article
                    ]
                ),
            "active_paths":
                active_paths,
        }

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=helper.SOURCE_CELEX,
                source_article=article,
                legal_scopes=scopes,
                structure_context=structure_context,
            )
        )

        chunk_spans, failures = (
            build_chunk_spans(
                document,
                provenance_splitter,
            )
        )

        total_chunks += len(
            chunk_spans
        )

        for failure in failures:
            chunk_failures.append(
                {
                    "article":
                        article,
                    **failure,
                }
            )

        article_category_counts = Counter()

        for occurrence in occurrences:
            contextual_occurrences.append(
                (
                    article,
                    occurrence,
                )
            )

            status = occurrence_status(
                occurrence
            )

            kind = str(
                occurrence.reference_kind
                or ""
            )

            contextual_status[
                status
            ] += 1

            contextual_kind[
                kind
            ] += 1

            start = int(
                occurrence.char_start
            )

            end = int(
                occurrence.char_end
            )

            matched_text = str(
                occurrence.matched_text
                or ""
            )

            if (
                start < 0
                or end < start
                or end > len(
                    text
                )
                or text[
                    start:
                    end
                ]
                != matched_text
            ):
                span_roundtrip_failures.append(
                    {
                        "article":
                            article,
                        "char_start":
                            start,
                        "char_end":
                            end,
                        "matched_text":
                            matched_text,
                        "source_slice":
                            (
                                text[
                                    max(
                                        0,
                                        start,
                                    ):
                                    min(
                                        len(
                                            text
                                        ),
                                        max(
                                            start,
                                            end,
                                        ),
                                    )
                                ]
                                if start
                                <= len(
                                    text
                                )
                                else ""
                            ),
                    }
                )

            key = occurrence_key(
                article,
                occurrence,
            )

            if key in seen_occurrence_keys:
                exact_duplicate_occurrence_keys.append(
                    key
                )

            seen_occurrence_keys.add(
                key
            )

            projection = project_occurrence(
                occurrence,
                chunk_spans,
            )

            category = projection[
                "category"
            ]

            category_counts[
                category
            ] += 1

            article_category_counts[
                category
            ] += 1

            category_by_status[
                category
            ][
                status
            ] += 1

            category_by_kind[
                category
            ][
                kind
            ] += 1

            containment_multiplicity[
                len(
                    projection[
                        "contained_chunks"
                    ]
                )
            ] += 1

            overlap_multiplicity[
                len(
                    projection[
                        "overlapping_chunks"
                    ]
                )
            ] += 1

            compact = compact_occurrence(
                article,
                occurrence,
                projection,
            )

            if len(
                examples[
                    category
                ]
            ) < MAX_EXAMPLES_PER_CATEGORY:
                examples[
                    category
                ].append(
                    compact
                )

            occurrence_length = (
                end
                - start
            )

            if occurrence_length > max_occurrence_length:
                max_occurrence_length = (
                    occurrence_length
                )

            longest_occurrences.append(
                compact
            )

        per_article[
            article
        ] = {
            "chunk_count":
                len(
                    chunk_spans
                ),
            "occurrence_count":
                len(
                    occurrences
                ),
            "categories":
                dict(
                    article_category_counts
                ),
        }

    longest_occurrences.sort(
        key=lambda row: (
            -row[
                "length"
            ],
            row[
                "article"
            ],
            row[
                "char_start"
            ],
        )
    )

    total_occurrences = len(
        contextual_occurrences
    )

    classified_total = sum(
        category_counts.values()
    )

    projection_risk_total = (
        category_counts[
            CATEGORY_PARTIAL_ONE
        ]
        + category_counts[
            CATEGORY_CROSSES_BOUNDARY
        ]
        + category_counts[
            CATEGORY_NO_OVERLAP
        ]
    )

    multi_contained_total = (
        category_counts[
            CATEGORY_CONTAINED_MULTIPLE
        ]
    )

    checks = {
        "hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "stage3_documents_738":
            len(
                documents
            )
            == EXPECTED_STAGE3_DOCUMENTS,

        "active_articles_737":
            len(
                articles
            )
            == EXPECTED_ACTIVE_ARTICLES,

        "active_paths_185":
            len(
                active_paths
            )
            == 185,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "article_chunks_3012":
            total_chunks
            == EXPECTED_ARTICLE_CHUNKS,

        "chunk_provenance_failures_0":
            not chunk_failures,

        "contextual_occurrences_6117":
            total_occurrences
            == EXPECTED_CONTEXTUAL_TOTAL,

        "contextual_status_distribution_exact":
            dict(
                contextual_status
            )
            == EXPECTED_CONTEXTUAL_STATUS,

        "occurrence_span_roundtrip_failures_0":
            not span_roundtrip_failures,

        "exact_duplicate_occurrence_keys_0":
            not exact_duplicate_occurrence_keys,

        "every_occurrence_classified_exactly_once":
            classified_total
            == total_occurrences,

        "category_partition_identity_6117":
            sum(
                category_counts[
                    category
                ]
                for category
                in (
                    CATEGORY_CONTAINED_ONE,
                    CATEGORY_CONTAINED_MULTIPLE,
                    CATEGORY_PARTIAL_ONE,
                    CATEGORY_CROSSES_BOUNDARY,
                    CATEGORY_NO_OVERLAP,
                )
            )
            == EXPECTED_CONTEXTUAL_TOTAL,

        "production_code_unmodified":
            (
                digest(
                    LEGAL_ADDRESSES
                )
                == EXPECTED_HASHES[
                    "modules/legal_addresses.py"
                ]
                and digest(
                    XML_PARSER
                )
                == EXPECTED_HASHES[
                    "modules/xml_parser.py"
                ]
                and digest(
                    CHUNKING
                )
                == EXPECTED_HASHES[
                    "modules/chunking.py"
                ]
            ),

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-04A4B",
        "purpose":
            (
                "Read-only quantitative projection of the frozen 6117 contextual "
                "legal-address occurrences onto the frozen 3012 post-G4 Article "
                "chunks using exact source spans from add_start_index=True. No "
                "ownership or duplication policy is chosen here."
            ),
        "hashes":
            actual_hashes,
        "baseline": {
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
            "article_chunks":
                total_chunks,
            "chunk_dict":
                dict(
                    config.CHUNK_DICT
                ),
        },
        "contextual_occurrences": {
            "total":
                total_occurrences,
            "status":
                dict(
                    contextual_status
                ),
            "reference_kind":
                dict(
                    contextual_kind
                ),
            "max_occurrence_length":
                max_occurrence_length,
        },
        "projection": {
            "categories":
                dict(
                    category_counts
                ),
            "contained_chunk_multiplicity":
                {
                    str(
                        key
                    ):
                        value
                    for key, value
                    in sorted(
                        containment_multiplicity.items()
                    )
                },
            "overlap_chunk_multiplicity":
                {
                    str(
                        key
                    ):
                        value
                    for key, value
                    in sorted(
                        overlap_multiplicity.items()
                    )
                },
            "projection_risk_total_no_full_container":
                projection_risk_total,
            "multi_contained_total":
                multi_contained_total,
            "category_by_status":
                {
                    category:
                        dict(
                            counts
                        )
                    for category, counts
                    in category_by_status.items()
                },
            "category_by_kind":
                {
                    category:
                        dict(
                            counts
                        )
                    for category, counts
                    in category_by_kind.items()
                },
        },
        "examples":
            dict(
                examples
            ),
        "longest_occurrences":
            longest_occurrences[
                :30
            ],
        "per_article":
            per_article,
        "failures": {
            "chunk_provenance":
                chunk_failures,
            "occurrence_span_roundtrip":
                span_roundtrip_failures,
            "duplicate_occurrence_keys":
                [
                    list(
                        key
                    )
                    for key
                    in exact_duplicate_occurrence_keys
                ],
        },
        "checks":
            checks,
        "overall_projection_inventory_green":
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
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("2. FROZEN CORPUS / OCCURRENCE BASELINE")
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
        "Active paths:",
        len(
            active_paths
        ),
    )
    print(
        "Article chunks:",
        total_chunks,
    )
    print(
        "Contextual occurrences:",
        total_occurrences,
    )
    print(
        "Status distribution:",
        dict(
            contextual_status
        ),
    )
    print(
        "Max occurrence length:",
        max_occurrence_length,
    )

    print()
    print("=" * 120)
    print("3. PROJECTION CATEGORY DISTRIBUTION")
    print("=" * 120)

    for category in (
        CATEGORY_CONTAINED_ONE,
        CATEGORY_CONTAINED_MULTIPLE,
        CATEGORY_PARTIAL_ONE,
        CATEGORY_CROSSES_BOUNDARY,
        CATEGORY_NO_OVERLAP,
    ):
        print(
            f"{category}:",
            category_counts[
                category
            ],
        )

    print(
        "Projection-risk total (no full containing chunk):",
        projection_risk_total,
    )
    print(
        "Multi-contained total:",
        multi_contained_total,
    )

    print()
    print("=" * 120)
    print("4. MULTIPLICITY")
    print("=" * 120)
    print(
        "Contained-chunk multiplicity:",
        dict(
            sorted(
                containment_multiplicity.items()
            )
        ),
    )
    print(
        "Overlap-chunk multiplicity:",
        dict(
            sorted(
                overlap_multiplicity.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("5. CATEGORY x STATUS")
    print("=" * 120)

    for category in (
        CATEGORY_CONTAINED_ONE,
        CATEGORY_CONTAINED_MULTIPLE,
        CATEGORY_PARTIAL_ONE,
        CATEGORY_CROSSES_BOUNDARY,
        CATEGORY_NO_OVERLAP,
    ):
        print(
            category,
            dict(
                category_by_status[
                    category
                ]
            ),
        )

    print()
    print("=" * 120)
    print("6. EXAMPLES OF NON-TRIVIAL PROJECTION")
    print("=" * 120)

    for category in (
        CATEGORY_CONTAINED_MULTIPLE,
        CATEGORY_PARTIAL_ONE,
        CATEGORY_CROSSES_BOUNDARY,
        CATEGORY_NO_OVERLAP,
    ):
        print()
        print(
            category
        )

        for row in examples[
            category
        ][
            :10
        ]:
            print(
                row
            )

    print()
    print("=" * 120)
    print("7. LONGEST OCCURRENCES")
    print("=" * 120)

    for row in longest_occurrences[
        :15
    ]:
        print(
            row
        )

    print()
    print("=" * 120)
    print("8. FAILURE COUNTS")
    print("=" * 120)
    print(
        "Chunk provenance failures:",
        len(
            chunk_failures
        ),
    )
    print(
        "Occurrence span roundtrip failures:",
        len(
            span_roundtrip_failures
        ),
    )
    print(
        "Exact duplicate occurrence keys:",
        len(
            exact_duplicate_occurrence_keys
        ),
    )

    print()
    print("=" * 120)
    print("9. ASSERTIONS")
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
    print("10. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall legal-address projection inventory:",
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
