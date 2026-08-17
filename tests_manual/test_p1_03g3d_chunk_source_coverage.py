from __future__ import annotations

from collections import Counter
import importlib.util
from pathlib import Path
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking, xml_parser


G3_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03g3_structural_boundary_policy_dry_run.py"
)

CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)


def load_g3_module():
    spec = importlib.util.spec_from_file_location(
        "p1_03g3_alignment_module",
        G3_TEST,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load G3 dry-run module: {G3_TEST}"
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    return text.lstrip("0") or "0"


def parse_document_object():
    xml_text = CRR_XML.read_text(encoding="utf-8")

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )

        soup = BeautifulSoup(
            xml_text,
            "lxml",
        )

    return xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    )


def proposed_documents_from_g3(
    document_object,
    g3,
) -> tuple[list[dict], list[dict]]:
    baseline_documents = document_object.dump()

    article_objects = g3.current_article_objects(
        document_object
    )

    proposed_articles = {}

    for article in article_objects:
        text, scopes, _insertions = g3.render_article_proposed(
            article
        )

        proposed_articles[
            normalize_article(
                article.art_num
            )
        ] = {
            "text":
                text,

            "text_length":
                len(text),

            "legal_scopes":
                scopes,
        }

    proposed_documents = []

    for document in baseline_documents:
        metadata = dict(
            document.get(
                "metadata",
                {},
            )
        )

        article = normalize_article(
            str(
                metadata.get(
                    "Article_number",
                    "",
                )
            )
        )

        content_type = str(
            metadata.get(
                "content_type",
                "article",
            )
        ).casefold()

        if (
            content_type == "article"
            and article in proposed_articles
        ):
            proposed = dict(document)
            proposed.update(
                proposed_articles[
                    article
                ]
            )
            proposed_documents.append(
                proposed
            )
        else:
            proposed_documents.append(
                document
            )

    return baseline_documents, proposed_documents


def chunk_all(
    documents: list[dict],
) -> list[dict]:
    result = []

    for document in documents:
        result.extend(
            chunking.chunk_document(
                document
            )
        )

    return result


def chunks_by_article(
    chunks: list[dict],
) -> dict[str, list[dict]]:
    result = {}

    for chunk in chunks:
        article = normalize_article(
            str(
                chunk.get(
                    "metadata",
                    {},
                ).get(
                    "Article_number",
                    "",
                )
            )
        )

        result.setdefault(
            article,
            [],
        ).append(
            chunk
        )

    return result


def documents_by_article(
    documents: list[dict],
) -> dict[str, dict]:
    result = {}

    for document in documents:
        metadata = document.get(
            "metadata",
            {},
        )

        content_type = str(
            metadata.get(
                "content_type",
                "article",
            )
        ).casefold()

        article = normalize_article(
            str(
                metadata.get(
                    "Article_number",
                    "",
                )
            )
        )

        if content_type == "article":
            result[
                article
            ] = document

    return result


def candidate_positions(
    source: str,
    needle: str,
    *,
    start: int,
) -> list[int]:
    positions = []

    position = source.find(
        needle,
        max(
            0,
            start,
        ),
    )

    while position >= 0:
        positions.append(
            position
        )

        position = source.find(
            needle,
            position + 1,
        )

    return positions


def align_article_chunks(
    source: str,
    chunks: list[dict],
    *,
    configured_overlap: int,
) -> dict:
    """Align ordered chunk texts back to exact source positions.

    RecursiveCharacterTextSplitter strips boundary whitespace, so whitespace-
    only source gaps are allowed. Non-whitespace gaps are not.
    """
    intervals = []
    unaligned = []

    previous_start = -1
    previous_end = 0

    for index, chunk in enumerate(chunks):
        text = str(
            chunk.get(
                "text",
                "",
            )
        )

        if not text:
            unaligned.append(
                {
                    "chunk_index":
                        index,

                    "reason":
                        "EMPTY_CHUNK",
                }
            )
            continue

        search_start = (
            0
            if previous_start < 0
            else previous_start + 1
        )

        positions = candidate_positions(
            source,
            text,
            start=search_start,
        )

        if not positions:
            unaligned.append(
                {
                    "chunk_index":
                        index,

                    "reason":
                        "NOT_EXACT_SUBSTRING",

                    "text_prefix":
                        text[:160],
                }
            )
            continue

        if previous_start < 0:
            chosen = positions[0]
        else:
            overlap_candidates = [
                position
                for position in positions
                if (
                    position > previous_start
                    and position <= previous_end
                )
            ]

            if overlap_candidates:
                expected_start = max(
                    previous_start + 1,
                    previous_end - configured_overlap,
                )

                chosen = min(
                    overlap_candidates,
                    key=lambda position: (
                        abs(
                            position
                            - expected_start
                        ),
                        -position,
                    ),
                )
            else:
                forward_candidates = [
                    position
                    for position in positions
                    if position > previous_start
                ]

                if not forward_candidates:
                    unaligned.append(
                        {
                            "chunk_index":
                                index,

                            "reason":
                                "NO_MONOTONIC_POSITION",

                            "text_prefix":
                                text[:160],
                        }
                    )
                    continue

                chosen = forward_candidates[0]

        end = chosen + len(text)

        intervals.append(
            {
                "chunk_index":
                    index,

                "start":
                    chosen,

                "end":
                    end,

                "length":
                    len(text),
            }
        )

        previous_start = chosen
        previous_end = end

    coverage = [
        0
    ] * len(source)

    for interval in intervals:
        for position in range(
            interval[
                "start"
            ],
            interval[
                "end"
            ],
        ):
            coverage[
                position
            ] += 1

    uncovered_chars = sum(
        1
        for count in coverage
        if count == 0
    )

    uncovered_nonspace = sum(
        1
        for position, count in enumerate(
            coverage
        )
        if (
            count == 0
            and not source[
                position
            ].isspace()
        )
    )

    duplicated_chars = sum(
        max(
            0,
            count - 1,
        )
        for count in coverage
    )

    boundaries = []

    for previous, current in zip(
        intervals,
        intervals[1:],
    ):
        overlap = max(
            0,
            previous[
                "end"
            ]
            - current[
                "start"
            ],
        )

        gap = max(
            0,
            current[
                "start"
            ]
            - previous[
                "end"
            ],
        )

        gap_text = (
            source[
                previous[
                    "end"
                ]:
                current[
                    "start"
                ]
            ]
            if gap
            else ""
        )

        boundaries.append(
            {
                "overlap":
                    overlap,

                "gap":
                    gap,

                "gap_nonspace":
                    sum(
                        1
                        for char in gap_text
                        if not char.isspace()
                    ),
            }
        )

    return {
        "source_chars":
            len(source),

        "source_nonspace":
            sum(
                1
                for char in source
                if not char.isspace()
            ),

        "chunk_count":
            len(chunks),

        "aligned_count":
            len(intervals),

        "unaligned":
            unaligned,

        "uncovered_chars":
            uncovered_chars,

        "uncovered_nonspace":
            uncovered_nonspace,

        "duplicated_chars":
            duplicated_chars,

        "boundaries":
            boundaries,
    }


def validate_corpus(
    documents: list[dict],
    chunks: list[dict],
    *,
    configured_overlap: int,
) -> dict:
    article_documents = documents_by_article(
        documents
    )

    article_chunks = chunks_by_article(
        chunks
    )

    total_source_chars = 0
    total_source_nonspace = 0
    total_aligned = 0
    total_unaligned = 0
    total_uncovered = 0
    total_uncovered_nonspace = 0
    total_duplicated = 0
    all_boundaries = []

    unaligned_articles = []
    nonspace_gap_articles = []
    chunkless_articles = []
    metadata_failures = []
    length_failures = []

    chunk_size = int(
        chunking.config.CHUNK_DICT[
            "chunk_size"
        ]
    )

    for article, document in article_documents.items():
        chunks_for_article = article_chunks.get(
            article,
            [],
        )

        if not chunks_for_article:
            chunkless_articles.append(
                article
            )
            continue

        source = str(
            document.get(
                "text",
                "",
            )
        )

        metrics = align_article_chunks(
            source,
            chunks_for_article,
            configured_overlap=configured_overlap,
        )

        total_source_chars += metrics[
            "source_chars"
        ]

        total_source_nonspace += metrics[
            "source_nonspace"
        ]

        total_aligned += metrics[
            "aligned_count"
        ]

        total_unaligned += len(
            metrics[
                "unaligned"
            ]
        )

        total_uncovered += metrics[
            "uncovered_chars"
        ]

        total_uncovered_nonspace += metrics[
            "uncovered_nonspace"
        ]

        total_duplicated += metrics[
            "duplicated_chars"
        ]

        all_boundaries.extend(
            metrics[
                "boundaries"
            ]
        )

        if metrics[
            "unaligned"
        ]:
            unaligned_articles.append(
                {
                    "article":
                        article,

                    "details":
                        metrics[
                            "unaligned"
                        ],
                }
            )

        if (
            metrics[
                "uncovered_nonspace"
            ]
            > 0
            or any(
                boundary[
                    "gap_nonspace"
                ]
                > 0
                for boundary in metrics[
                    "boundaries"
                ]
            )
        ):
            nonspace_gap_articles.append(
                article
            )

        expected_total = len(
            chunks_for_article
        )

        for expected_index, chunk in enumerate(
            chunks_for_article
        ):
            metadata = chunk.get(
                "metadata",
                {},
            )

            if (
                metadata.get(
                    "chunk_index"
                )
                != expected_index
                or metadata.get(
                    "chunk_total"
                )
                != expected_total
            ):
                metadata_failures.append(
                    {
                        "article":
                            article,

                        "expected_index":
                            expected_index,

                        "actual_index":
                            metadata.get(
                                "chunk_index"
                            ),

                        "expected_total":
                            expected_total,

                        "actual_total":
                            metadata.get(
                                "chunk_total"
                            ),
                    }
                )

            text = str(
                chunk.get(
                    "text",
                    "",
                )
            )

            if (
                len(text)
                != chunk.get(
                    "text_length"
                )
                or len(text)
                > chunk_size
            ):
                length_failures.append(
                    {
                        "article":
                            article,

                        "chunk_index":
                            expected_index,

                        "text_length":
                            len(text),

                        "stored_text_length":
                            chunk.get(
                                "text_length"
                            ),

                        "chunk_size":
                            chunk_size,
                    }
                )

    positive_overlaps = [
        boundary[
            "overlap"
        ]
        for boundary in all_boundaries
        if boundary[
            "overlap"
        ]
        > 0
    ]

    zero_overlap_boundaries = sum(
        1
        for boundary in all_boundaries
        if (
            boundary[
                "overlap"
            ]
            == 0
            and boundary[
                "gap"
            ]
            == 0
        )
    )

    gap_boundaries = [
        boundary
        for boundary in all_boundaries
        if boundary[
            "gap"
        ]
        > 0
    ]

    nonspace_gap_boundaries = [
        boundary
        for boundary in gap_boundaries
        if boundary[
            "gap_nonspace"
        ]
        > 0
    ]

    duplication_percent = (
        (
            total_duplicated
            / total_source_chars
        )
        * 100
        if total_source_chars
        else 0.0
    )

    return {
        "article_count":
            len(
                article_documents
            ),

        "chunk_count":
            len(chunks),

        "source_chars":
            total_source_chars,

        "source_nonspace":
            total_source_nonspace,

        "aligned_chunks":
            total_aligned,

        "unaligned_chunks":
            total_unaligned,

        "uncovered_chars":
            total_uncovered,

        "uncovered_nonspace":
            total_uncovered_nonspace,

        "duplicated_chars":
            total_duplicated,

        "duplication_percent":
            duplication_percent,

        "boundary_count":
            len(
                all_boundaries
            ),

        "positive_overlap_boundaries":
            len(
                positive_overlaps
            ),

        "average_positive_overlap":
            (
                sum(
                    positive_overlaps
                )
                / len(
                    positive_overlaps
                )
                if positive_overlaps
                else 0.0
            ),

        "zero_overlap_boundaries":
            zero_overlap_boundaries,

        "gap_boundaries":
            len(
                gap_boundaries
            ),

        "nonspace_gap_boundaries":
            len(
                nonspace_gap_boundaries
            ),

        "chunkless_articles":
            chunkless_articles,

        "unaligned_articles":
            unaligned_articles,

        "nonspace_gap_articles":
            sorted(
                set(
                    nonspace_gap_articles
                )
            ),

        "metadata_failures":
            metadata_failures,

        "length_failures":
            length_failures,
    }


def main() -> int:
    print("=" * 120)
    print("P1-03G3D - EXACT STAGE4 SOURCE COVERAGE AFTER STRUCTURAL-BOUNDARY DRY-RUN")
    print("=" * 120)

    if not G3_TEST.exists():
        print(
            f"ERROR: G3 dry-run test missing: {G3_TEST}"
        )
        return 2

    g3 = load_g3_module()
    document_object = parse_document_object()

    (
        baseline_documents,
        proposed_documents,
    ) = proposed_documents_from_g3(
        document_object,
        g3,
    )

    baseline_chunks = chunk_all(
        baseline_documents
    )

    proposed_chunks = chunk_all(
        proposed_documents
    )

    configured_overlap = int(
        chunking.config.CHUNK_DICT[
            "chunk_overlap"
        ]
    )

    baseline = validate_corpus(
        baseline_documents,
        baseline_chunks,
        configured_overlap=configured_overlap,
    )

    proposed = validate_corpus(
        proposed_documents,
        proposed_chunks,
        configured_overlap=configured_overlap,
    )

    proposed_chunks_second_run = chunk_all(
        proposed_documents
    )

    deterministic = (
        proposed_chunks
        == proposed_chunks_second_run
    )

    print()
    print("=" * 120)
    print("1. BASELINE COVERAGE")
    print("=" * 120)

    for key in (
        "article_count",
        "chunk_count",
        "source_chars",
        "source_nonspace",
        "aligned_chunks",
        "unaligned_chunks",
        "uncovered_chars",
        "uncovered_nonspace",
        "duplicated_chars",
        "duplication_percent",
        "boundary_count",
        "positive_overlap_boundaries",
        "average_positive_overlap",
        "zero_overlap_boundaries",
        "gap_boundaries",
        "nonspace_gap_boundaries",
    ):
        print(
            f"{key}:",
            baseline[
                key
            ],
        )

    print()
    print("=" * 120)
    print("2. PROPOSED COVERAGE")
    print("=" * 120)

    for key in (
        "article_count",
        "chunk_count",
        "source_chars",
        "source_nonspace",
        "aligned_chunks",
        "unaligned_chunks",
        "uncovered_chars",
        "uncovered_nonspace",
        "duplicated_chars",
        "duplication_percent",
        "boundary_count",
        "positive_overlap_boundaries",
        "average_positive_overlap",
        "zero_overlap_boundaries",
        "gap_boundaries",
        "nonspace_gap_boundaries",
    ):
        print(
            f"{key}:",
            proposed[
                key
            ],
        )

    print()
    print(
        "Chunk delta:",
        proposed[
            "chunk_count"
        ]
        - baseline[
            "chunk_count"
        ],
    )

    print(
        "Source-char delta:",
        proposed[
            "source_chars"
        ]
        - baseline[
            "source_chars"
        ],
    )

    print(
        "Duplicated-char delta:",
        proposed[
            "duplicated_chars"
        ]
        - baseline[
            "duplicated_chars"
        ],
    )

    print(
        "Deterministic proposed chunking:",
        deterministic,
    )

    print()
    print("=" * 120)
    print("3. PROPOSED FAILURE DETAILS")
    print("=" * 120)

    print(
        "Chunkless Articles:",
        proposed[
            "chunkless_articles"
        ],
    )

    print(
        "Unaligned Articles:",
        proposed[
            "unaligned_articles"
        ][
            :20
        ],
    )

    print(
        "Articles with non-space coverage gaps:",
        proposed[
            "nonspace_gap_articles"
        ],
    )

    print(
        "Metadata failures:",
        proposed[
            "metadata_failures"
        ][
            :20
        ],
    )

    print(
        "Length failures:",
        proposed[
            "length_failures"
        ][
            :20
        ],
    )

    checks = {
        "baseline_chunks_3030":
            baseline[
                "chunk_count"
            ]
            == 3030,

        "proposed_chunks_3012":
            proposed[
                "chunk_count"
            ]
            == 3012,

        "chunk_delta_minus_18":
            (
                proposed[
                    "chunk_count"
                ]
                - baseline[
                    "chunk_count"
                ]
            )
            == -18,

        "proposed_all_chunks_exactly_aligned":
            (
                proposed[
                    "aligned_chunks"
                ]
                == proposed[
                    "chunk_count"
                ]
                and proposed[
                    "unaligned_chunks"
                ]
                == 0
            ),

        "proposed_zero_uncovered_nonspace":
            proposed[
                "uncovered_nonspace"
            ]
            == 0,

        "proposed_zero_nonspace_gap_boundaries":
            proposed[
                "nonspace_gap_boundaries"
            ]
            == 0,

        "proposed_no_chunkless_articles":
            not proposed[
                "chunkless_articles"
            ],

        "proposed_metadata_coherent":
            not proposed[
                "metadata_failures"
            ],

        "proposed_chunk_lengths_valid":
            not proposed[
                "length_failures"
            ],

        "proposed_chunking_deterministic":
            deterministic,

        "baseline_alignment_self_check":
            (
                baseline[
                    "aligned_chunks"
                ]
                == baseline[
                    "chunk_count"
                ]
                and baseline[
                    "unaligned_chunks"
                ]
                == 0
                and baseline[
                    "uncovered_nonspace"
                ]
                == 0
            ),
    }

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)

    print(
        "Overall diagnostic:",
        "GREEN"
        if overall
        else "RED",
    )

    print(
        "Production code modified: False"
    )

    print(
        "Network used: False"
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
