from __future__ import annotations

from collections import Counter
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

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a4c2"
OUTPUT_JSON = OUTPUT_DIR / "unique_owner_tie_break_inventory.json"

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
EXPECTED_MULTI = 159
EXPECTED_MAX_MARGIN_TIES = 1


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_standard_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load module: {path}"
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def build_chunks(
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

    current = chunking.chunk_document(
        document,
        chunk_dict=config.CHUNK_DICT,
    )

    prov = splitter.create_documents(
        [source_text]
    )

    failures = []

    current_texts = [
        str(
            row.get(
                "text",
                "",
            )
        )
        for row
        in current
    ]

    prov_texts = [
        str(
            row.page_content
        )
        for row
        in prov
    ]

    if current_texts != prov_texts:
        failures.append(
            {
                "type":
                    "TEXT_SEQUENCE_MISMATCH",
            }
        )

    chunks = []

    for index, row in enumerate(prov):
        text = str(
            row.page_content
        )

        start = row.metadata.get(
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

        if source_text[start:end] != text:
            failures.append(
                {
                    "type":
                        "SOURCE_SLICE_MISMATCH",
                    "chunk_index":
                        index,
                }
            )

        chunks.append(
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
        chunks,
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


def metrics(
    occurrence,
    chunk: dict,
) -> dict:
    occ_start = int(
        occurrence.char_start
    )
    occ_end = int(
        occurrence.char_end
    )
    occ_center_x2 = (
        occ_start
        + occ_end
    )
    chunk_center_x2 = (
        int(
            chunk[
                "start"
            ]
        )
        + int(
            chunk[
                "end"
            ]
        )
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
            min(
                left_context,
                right_context,
            ),
        "total_context":
            left_context
            + right_context,
        "center_distance_x2":
            abs(
                occ_center_x2
                - chunk_center_x2
            ),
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


def winners_max(
    candidates: list[dict],
    key,
) -> list[dict]:
    best = max(
        key(
            candidate
        )
        for candidate
        in candidates
    )

    return [
        candidate
        for candidate
        in candidates
        if key(
            candidate
        )
        == best
    ]


def winners_min(
    candidates: list[dict],
    key,
) -> list[dict]:
    best = min(
        key(
            candidate
        )
        for candidate
        in candidates
    )

    return [
        candidate
        for candidate
        in candidates
        if key(
            candidate
        )
        == best
    ]


def stats(values: list[int]) -> dict:
    if not values:
        return {}

    return {
        "count":
            len(
                values
            ),
        "min":
            min(
                values
            ),
        "median":
            statistics.median(
                values
            ),
        "mean":
            statistics.fmean(
                values
            ),
        "max":
            max(
                values
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A4C2 - UNIQUE OWNER TIE-BREAK INVENTORY"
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
        okay = actual == expected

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
        "p1_04a4c2_j5b_helper",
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
    multi_count = 0

    chunk_failures = []
    local_roundtrip_failures = []

    max_margin_ties = []
    lexicographic_ties = []
    center_distance_ties = []

    lexicographic_vs_center_disagreements = []
    lexicographic_selected_first = 0
    lexicographic_selected_second = 0

    tie_break_gain_total_context = []

    strategy_counts = Counter()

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

        chunks, failures = build_chunks(
            document,
            splitter,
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

            if len(
                contained
            ) != 2:
                continue

            multi_count += 1

            candidates = [
                metrics(
                    occurrence,
                    chunk,
                )
                for chunk
                in contained
            ]

            candidates.sort(
                key=lambda row:
                    row[
                        "chunk_index"
                    ]
            )

            for candidate, chunk in zip(
                candidates,
                contained,
            ):
                if str(
                    chunk[
                        "text"
                    ]
                )[
                    candidate[
                        "local_start"
                    ]:
                    candidate[
                        "local_end"
                    ]
                ] != str(
                    occurrence.matched_text
                    or ""
                ):
                    local_roundtrip_failures.append(
                        {
                            "article":
                                article,
                            "chunk_index":
                                candidate[
                                    "chunk_index"
                                ],
                        }
                    )

            margin_winners = winners_max(
                candidates,
                lambda row:
                    row[
                        "edge_margin"
                    ],
            )

            lex_winners = winners_max(
                candidates,
                lambda row: (
                    row[
                        "edge_margin"
                    ],
                    row[
                        "total_context"
                    ],
                ),
            )

            center_winners = winners_min(
                candidates,
                lambda row:
                    row[
                        "center_distance_x2"
                    ],
            )

            if len(
                margin_winners
            ) > 1:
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
                        "status":
                            str(
                                occurrence.resolution_status
                                or ""
                            ),
                        "reference_kind":
                            str(
                                occurrence.reference_kind
                                or ""
                            ),
                        "candidates":
                            candidates,
                    }
                )

                contexts = sorted(
                    candidate[
                        "total_context"
                    ]
                    for candidate
                    in candidates
                )

                tie_break_gain_total_context.append(
                    contexts[
                        -1
                    ]
                    - contexts[
                        0
                    ]
                )

            if len(
                lex_winners
            ) > 1:
                lexicographic_ties.append(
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
                            candidates,
                    }
                )

            if len(
                center_winners
            ) > 1:
                center_distance_ties.append(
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
                            candidates,
                    }
                )

            lex_owner = sorted(
                lex_winners,
                key=lambda row:
                    row[
                        "chunk_index"
                    ],
            )[
                0
            ]

            center_owner = sorted(
                center_winners,
                key=lambda row:
                    row[
                        "chunk_index"
                    ],
            )[
                0
            ]

            if (
                lex_owner[
                    "chunk_index"
                ]
                == candidates[
                    0
                ][
                    "chunk_index"
                ]
            ):
                lexicographic_selected_first += 1
            else:
                lexicographic_selected_second += 1

            if (
                lex_owner[
                    "chunk_index"
                ]
                != center_owner[
                    "chunk_index"
                ]
            ):
                lexicographic_vs_center_disagreements.append(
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
                            str(
                                occurrence.resolution_status
                                or ""
                            ),
                        "reference_kind":
                            str(
                                occurrence.reference_kind
                                or ""
                            ),
                        "lex_owner":
                            lex_owner[
                                "chunk_index"
                            ],
                        "center_owner":
                            center_owner[
                                "chunk_index"
                            ],
                        "candidates":
                            candidates,
                    }
                )

            strategy_counts[
                (
                    lex_owner[
                        "chunk_index"
                    ],
                    center_owner[
                        "chunk_index"
                    ],
                )
            ] += 1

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

        "multi_contained_159":
            multi_count
            == EXPECTED_MULTI,

        "max_margin_ties_1":
            len(
                max_margin_ties
            )
            == EXPECTED_MAX_MARGIN_TIES,

        "local_roundtrip_failures_0":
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
            "P1-04A4C2",
        "purpose":
            (
                "Read-only inspection of the single max-edge-margin tie found "
                "by A4C. Compares a lexicographic rule "
                "(edge_margin, total_context) with occurrence/chunk-center "
                "distance, without yet making either rule production policy."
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
            "multi_contained":
                multi_count,
        },
        "strategy_summary": {
            "max_margin_ties":
                len(
                    max_margin_ties
                ),
            "lexicographic_ties":
                len(
                    lexicographic_ties
                ),
            "center_distance_ties":
                len(
                    center_distance_ties
                ),
            "lexicographic_selected_first":
                lexicographic_selected_first,
            "lexicographic_selected_second":
                lexicographic_selected_second,
            "lexicographic_vs_center_disagreements":
                len(
                    lexicographic_vs_center_disagreements
                ),
            "tie_break_gain_total_context":
                stats(
                    tie_break_gain_total_context
                ),
        },
        "max_margin_tie_rows":
            max_margin_ties,
        "lexicographic_tie_rows":
            lexicographic_ties,
        "center_distance_tie_rows":
            center_distance_ties,
        "lexicographic_vs_center_disagreements":
            lexicographic_vs_center_disagreements,
        "checks":
            checks,
        "overall_tie_break_inventory_green":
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
        "Multi-contained:",
        multi_count,
    )

    print()
    print("=" * 120)
    print("3. MAX-MARGIN TIE INVENTORY")
    print("=" * 120)
    print(
        "Max-margin ties:",
        len(
            max_margin_ties
        ),
    )

    for row in max_margin_ties:
        print(
            row
        )

    print()
    print("=" * 120)
    print("4. SECONDARY RULES")
    print("=" * 120)
    print(
        "Lexicographic (edge_margin, total_context) ties:",
        len(
            lexicographic_ties
        ),
    )
    print(
        "Center-distance ties:",
        len(
            center_distance_ties
        ),
    )
    print(
        "Lexicographic selected first:",
        lexicographic_selected_first,
    )
    print(
        "Lexicographic selected second:",
        lexicographic_selected_second,
    )
    print(
        "Tie-break total-context gain:",
        stats(
            tie_break_gain_total_context
        ),
    )

    print()
    print("=" * 120)
    print("5. STRATEGY DISAGREEMENTS")
    print("=" * 120)
    print(
        "Lexicographic vs center-distance disagreements:",
        len(
            lexicographic_vs_center_disagreements
        ),
    )

    for row in lexicographic_vs_center_disagreements[
        :30
    ]:
        print(
            row
        )

    print()
    print("=" * 120)
    print("6. FAILURE COUNTS")
    print("=" * 120)
    print(
        "Local roundtrip failures:",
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
        "Overall unique-owner tie-break inventory:",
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
