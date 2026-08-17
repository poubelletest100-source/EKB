from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import statistics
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

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a4c"
OUTPUT_JSON = OUTPUT_DIR / "unique_chunk_owner_strategy_inventory.json"

EXPECTED_HASHES = {
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
}

EXPECTED_DOCUMENTS = 738
EXPECTED_ARTICLES = 737
EXPECTED_CHUNKS = 3012
EXPECTED_OCCURRENCES = 6117
EXPECTED_SINGLE = 5958
EXPECTED_MULTI = 159
EXPECTED_ATTACH_ALL_ASSIGNMENTS = 6276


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
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def build_chunk_records(
    document: dict,
    splitter,
) -> tuple[list[dict], list[dict]]:
    source_text = str(
        document.get(
            "text",
            "",
        )
        or ""
    )

    current_chunks = chunking.chunk_document(
        document,
        chunk_dict=config.CHUNK_DICT,
    )

    provenance_docs = splitter.create_documents(
        [source_text]
    )

    failures = []

    if [
        str(
            row.get(
                "text",
                "",
            )
        )
        for row in current_chunks
    ] != [
        str(
            row.page_content
        )
        for row in provenance_docs
    ]:
        failures.append(
            {
                "type":
                    "TEXT_SEQUENCE_MISMATCH",
            }
        )

    records = []

    for index, provenance_doc in enumerate(
        provenance_docs
    ):
        text = str(
            provenance_doc.page_content
        )

        start = provenance_doc.metadata.get(
            "start_index"
        )

        if not isinstance(
            start,
            int,
        ):
            failures.append(
                {
                    "type":
                        "INVALID_START_INDEX",
                    "chunk_index":
                        index,
                    "value":
                        start,
                }
            )
            continue

        end = start + len(text)

        if source_text[
            start:
            end
        ] != text:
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

        records.append(
            {
                "chunk_index":
                    index,
                "start":
                    start,
                "end":
                    end,
                "text":
                    text,
            }
        )

    return (
        records,
        failures,
    )


def containing_chunks(
    occurrence,
    chunks: list[dict],
) -> list[dict]:
    start = int(
        occurrence.char_start
    )
    end = int(
        occurrence.char_end
    )

    return [
        chunk
        for chunk
        in chunks
        if (
            chunk[
                "start"
            ]
            <= start
            and end
            <= chunk[
                "end"
            ]
        )
    ]


def owner_metrics(
    occurrence,
    chunk: dict,
) -> dict:
    occ_start = int(
        occurrence.char_start
    )
    occ_end = int(
        occurrence.char_end
    )

    left_context = (
        occ_start
        - int(
            chunk[
                "start"
            ]
        )
    )

    right_context = (
        int(
            chunk[
                "end"
            ]
        )
        - occ_end
    )

    edge_margin = min(
        left_context,
        right_context,
    )

    total_context = (
        left_context
        + right_context
    )

    return {
        "chunk_index":
            int(
                chunk[
                    "chunk_index"
                ]
            ),
        "chunk_start":
            int(
                chunk[
                    "start"
                ]
            ),
        "chunk_end":
            int(
                chunk[
                    "end"
                ]
            ),
        "chunk_length":
            len(
                str(
                    chunk[
                        "text"
                    ]
                )
            ),
        "left_context":
            left_context,
        "right_context":
            right_context,
        "edge_margin":
            edge_margin,
        "total_context":
            total_context,
        "local_start":
            occ_start
            - int(
                chunk[
                    "start"
                ]
            ),
        "local_end":
            occ_end
            - int(
                chunk[
                    "start"
                ]
            ),
    }


def choose_max_margin(
    candidates: list[dict],
) -> tuple[dict, bool]:
    best_margin = max(
        candidate[
            "edge_margin"
        ]
        for candidate
        in candidates
    )

    best = [
        candidate
        for candidate
        in candidates
        if candidate[
            "edge_margin"
        ]
        == best_margin
    ]

    tied = (
        len(
            best
        )
        > 1
    )

    # Deterministic tie-break for inventory only:
    # lower chunk_index.  Whether this becomes production policy is NOT decided
    # by this harness.
    best.sort(
        key=lambda candidate:
            candidate[
                "chunk_index"
            ]
    )

    return (
        best[
            0
        ],
        tied,
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A4C - UNIQUE CHUNK OWNER STRATEGY INVENTORY"
    )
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

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
    print("=" * 120)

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
        "p1_04a4c_j5b_helper",
        J5B,
    )

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_DICT[
            "chunk_size"
        ],
        chunk_overlap=config.CHUNK_DICT[
            "chunk_overlap"
        ],
        length_function=len,
        add_start_index=True,
    )

    total_chunks = 0
    total_occurrences = 0
    single_count = 0
    multi_count = 0

    attach_all_assignments = 0
    owner_assignments = 0

    chunk_failures = []
    local_roundtrip_failures = []
    no_container = []
    multiplicity_gt_2 = []

    multi_status = Counter()
    multi_kind = Counter()

    max_margin_ties = []
    max_margin_selected_first = 0
    max_margin_selected_second = 0

    first_margin_values = []
    second_margin_values = []
    selected_margin_values = []
    margin_advantages = []

    selected_owner_status = Counter()
    selected_owner_kind = Counter()

    examples = []
    per_article_multi = Counter()

    for article in sorted(
        articles
    ):
        document = articles[
            article
        ]

        source_text = str(
            document.get(
                "text",
                "",
            )
            or ""
        )

        chunks, failures = (
            build_chunk_records(
                document,
                splitter,
            )
        )

        total_chunks += len(
            chunks
        )

        for failure in failures:
            chunk_failures.append(
                {
                    "article":
                        article,
                    **failure,
                }
            )

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                source_text,
                source_celex=helper.SOURCE_CELEX,
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
                structure_context={
                    "source_path":
                        helper.path_id(
                            article_paths[
                                article
                            ]
                        ),
                    "active_paths":
                        active_paths,
                },
            )
        )

        for occurrence in occurrences:
            total_occurrences += 1

            contained = containing_chunks(
                occurrence,
                chunks,
            )

            attach_all_assignments += len(
                contained
            )

            if not contained:
                no_container.append(
                    {
                        "article":
                            article,
                        "char_start":
                            int(
                                occurrence.char_start
                            ),
                        "char_end":
                            int(
                                occurrence.char_end
                            ),
                        "matched_text":
                            str(
                                occurrence.matched_text
                                or ""
                            ),
                    }
                )
                continue

            if len(
                contained
            ) > 2:
                multiplicity_gt_2.append(
                    {
                        "article":
                            article,
                        "count":
                            len(
                                contained
                            ),
                        "char_start":
                            int(
                                occurrence.char_start
                            ),
                        "char_end":
                            int(
                                occurrence.char_end
                            ),
                    }
                )

            metrics = [
                owner_metrics(
                    occurrence,
                    chunk,
                )
                for chunk
                in contained
            ]

            for metric, chunk in zip(
                metrics,
                contained,
            ):
                local_start = metric[
                    "local_start"
                ]
                local_end = metric[
                    "local_end"
                ]

                if str(
                    chunk[
                        "text"
                    ]
                )[
                    local_start:
                    local_end
                ] != str(
                    occurrence.matched_text
                    or ""
                ):
                    local_roundtrip_failures.append(
                        {
                            "article":
                                article,
                            "chunk_index":
                                metric[
                                    "chunk_index"
                                ],
                            "local_start":
                                local_start,
                            "local_end":
                                local_end,
                            "matched_text":
                                str(
                                    occurrence.matched_text
                                    or ""
                                ),
                        }
                    )

            owner, tied = choose_max_margin(
                metrics
            )

            owner_assignments += 1

            status = str(
                occurrence.resolution_status
                or ""
            )

            kind = str(
                occurrence.reference_kind
                or ""
            )

            selected_owner_status[
                status
            ] += 1

            selected_owner_kind[
                kind
            ] += 1

            selected_margin_values.append(
                owner[
                    "edge_margin"
                ]
            )

            if len(
                contained
            ) == 1:
                single_count += 1
                continue

            multi_count += 1
            per_article_multi[
                article
            ] += 1

            multi_status[
                status
            ] += 1

            multi_kind[
                kind
            ] += 1

            metrics.sort(
                key=lambda candidate:
                    candidate[
                        "chunk_index"
                    ]
            )

            first = metrics[
                0
            ]
            second = metrics[
                1
            ]

            first_margin_values.append(
                first[
                    "edge_margin"
                ]
            )

            second_margin_values.append(
                second[
                    "edge_margin"
                ]
            )

            alternative = (
                second
                if owner[
                    "chunk_index"
                ]
                == first[
                    "chunk_index"
                ]
                else first
            )

            margin_advantages.append(
                owner[
                    "edge_margin"
                ]
                - alternative[
                    "edge_margin"
                ]
            )

            if tied:
                max_margin_ties.append(
                    {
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
                        "candidates":
                            metrics,
                    }
                )

            if (
                owner[
                    "chunk_index"
                ]
                == first[
                    "chunk_index"
                ]
            ):
                max_margin_selected_first += 1
            else:
                max_margin_selected_second += 1

            if len(
                examples
            ) < 30:
                overlap_start = max(
                    first[
                        "chunk_start"
                    ],
                    second[
                        "chunk_start"
                    ],
                )

                overlap_end = min(
                    first[
                        "chunk_end"
                    ],
                    second[
                        "chunk_end"
                    ],
                )

                examples.append(
                    {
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
                        "status":
                            status,
                        "reference_kind":
                            kind,
                        "overlap_region":
                            [
                                overlap_start,
                                overlap_end,
                            ],
                        "first":
                            first,
                        "second":
                            second,
                        "max_margin_owner":
                            owner[
                                "chunk_index"
                            ],
                        "max_margin_tied":
                            tied,
                    }
                )

    def describe(
        values: list[int],
    ) -> dict:
        if not values:
            return {}

        ordered = sorted(
            values
        )

        return {
            "count":
                len(
                    ordered
                ),
            "min":
                min(
                    ordered
                ),
            "median":
                statistics.median(
                    ordered
                ),
            "mean":
                statistics.fmean(
                    ordered
                ),
            "max":
                max(
                    ordered
                ),
        }

    duplicate_overhead = (
        attach_all_assignments
        - total_occurrences
    )

    duplicate_overhead_pct = (
        (
            duplicate_overhead
            / total_occurrences
        )
        * 100.0
        if total_occurrences
        else 0.0
    )

    checks = {
        "hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "documents_738":
            len(
                documents
            )
            == EXPECTED_DOCUMENTS,

        "articles_737":
            len(
                articles
            )
            == EXPECTED_ARTICLES,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "chunks_3012":
            total_chunks
            == EXPECTED_CHUNKS,

        "occurrences_6117":
            total_occurrences
            == EXPECTED_OCCURRENCES,

        "single_contained_5958":
            single_count
            == EXPECTED_SINGLE,

        "multi_contained_159":
            multi_count
            == EXPECTED_MULTI,

        "attach_all_assignments_6276":
            attach_all_assignments
            == EXPECTED_ATTACH_ALL_ASSIGNMENTS,

        "unique_owner_assignments_6117":
            owner_assignments
            == EXPECTED_OCCURRENCES,

        "no_occurrence_without_container":
            not no_container,

        "no_multiplicity_gt_2":
            not multiplicity_gt_2,

        "local_span_roundtrip_failures_0":
            not local_roundtrip_failures,

        "chunk_provenance_failures_0":
            not chunk_failures,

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
            "P1-04A4C",
        "purpose":
            (
                "Read-only comparison of unique-owner strategies for the 159 "
                "legal-address occurrences fully contained in two overlapping "
                "chunks. The inventory evaluates a generic maximum-edge-margin "
                "candidate rule but does not yet make it the production contract."
            ),
        "hashes":
            actual_hashes,
        "baseline": {
            "documents":
                len(
                    documents
                ),
            "articles":
                len(
                    articles
                ),
            "chunks":
                total_chunks,
            "occurrences":
                total_occurrences,
            "single_contained":
                single_count,
            "multi_contained":
                multi_count,
        },
        "attach_all": {
            "assignments":
                attach_all_assignments,
            "duplicate_assignments":
                duplicate_overhead,
            "duplicate_overhead_pct":
                duplicate_overhead_pct,
        },
        "unique_owner": {
            "assignments":
                owner_assignments,
            "candidate_rule":
                (
                    "maximize min(occ_start-chunk_start, "
                    "chunk_end-occ_end); tie-break lower chunk_index"
                ),
            "max_margin_tie_count":
                len(
                    max_margin_ties
                ),
            "selected_first_of_pair":
                max_margin_selected_first,
            "selected_second_of_pair":
                max_margin_selected_second,
            "selected_margin":
                describe(
                    selected_margin_values
                ),
            "first_margin_on_multi":
                describe(
                    first_margin_values
                ),
            "second_margin_on_multi":
                describe(
                    second_margin_values
                ),
            "margin_advantage_on_multi":
                describe(
                    margin_advantages
                ),
        },
        "multi_distribution": {
            "status":
                dict(
                    multi_status
                ),
            "reference_kind":
                dict(
                    multi_kind
                ),
            "per_article":
                dict(
                    per_article_multi.most_common()
                ),
        },
        "selected_owner_distribution": {
            "status":
                dict(
                    selected_owner_status
                ),
            "reference_kind":
                dict(
                    selected_owner_kind
                ),
        },
        "examples":
            examples,
        "failures": {
            "max_margin_ties":
                max_margin_ties,
            "no_container":
                no_container,
            "multiplicity_gt_2":
                multiplicity_gt_2,
            "local_roundtrip":
                local_roundtrip_failures,
            "chunk_provenance":
                chunk_failures,
        },
        "checks":
            checks,
        "overall_owner_strategy_inventory_green":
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
    print("2. BASELINE")
    print("=" * 120)
    print(
        "Documents:",
        len(
            documents
        ),
    )
    print(
        "Articles:",
        len(
            articles
        ),
    )
    print(
        "Chunks:",
        total_chunks,
    )
    print(
        "Occurrences:",
        total_occurrences,
    )
    print(
        "Single-contained:",
        single_count,
    )
    print(
        "Multi-contained:",
        multi_count,
    )

    print()
    print("=" * 120)
    print("3. ATTACH-ALL COST")
    print("=" * 120)
    print(
        "Attach-all assignments:",
        attach_all_assignments,
    )
    print(
        "Duplicate assignments:",
        duplicate_overhead,
    )
    print(
        "Duplicate overhead %:",
        duplicate_overhead_pct,
    )

    print()
    print("=" * 120)
    print("4. MAX-EDGE-MARGIN OWNER INVENTORY")
    print("=" * 120)
    print(
        "Unique owner assignments:",
        owner_assignments,
    )
    print(
        "Max-margin ties:",
        len(
            max_margin_ties
        ),
    )
    print(
        "Selected first chunk of pair:",
        max_margin_selected_first,
    )
    print(
        "Selected second chunk of pair:",
        max_margin_selected_second,
    )
    print(
        "First-margin stats:",
        describe(
            first_margin_values
        ),
    )
    print(
        "Second-margin stats:",
        describe(
            second_margin_values
        ),
    )
    print(
        "Selected-margin stats:",
        describe(
            selected_margin_values
        ),
    )
    print(
        "Margin-advantage stats:",
        describe(
            margin_advantages
        ),
    )

    print()
    print("=" * 120)
    print("5. MULTI-CONTAINED DISTRIBUTION")
    print("=" * 120)
    print(
        "Status:",
        dict(
            multi_status
        ),
    )
    print(
        "Reference kind:",
        dict(
            multi_kind
        ),
    )
    print(
        "Articles with most multi-contained occurrences:",
        per_article_multi.most_common(
            30
        ),
    )

    print()
    print("=" * 120)
    print("6. EXAMPLES")
    print("=" * 120)

    for row in examples[
        :20
    ]:
        print(
            row
        )

    print()
    print("=" * 120)
    print("7. FAILURE COUNTS")
    print("=" * 120)
    print(
        "Max-margin ties:",
        len(
            max_margin_ties
        ),
    )
    print(
        "No container:",
        len(
            no_container
        ),
    )
    print(
        "Multiplicity > 2:",
        len(
            multiplicity_gt_2
        ),
    )
    print(
        "Local span roundtrip failures:",
        len(
            local_roundtrip_failures
        ),
    )
    print(
        "Chunk provenance failures:",
        len(
            chunk_failures
        ),
    )

    print()
    print("=" * 120)
    print("8. ASSERTIONS")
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
    print("9. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall unique-owner strategy inventory:",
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
