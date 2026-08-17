from __future__ import annotations

from collections import Counter
import importlib.util
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

BASELINE_MODULE = (
    ROOT
    / "checkpoints"
    / "p1_03i8_red_pre_i9_20260815"
    / "modules"
    / "legal_addresses.py"
)

I7_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03i7"
    / "point_subparagraph_composition_inventory.json"
)


I9_PATTERNS = {
    "subparagraph_internal",
    "point_subparagraph",
}


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        text,
    )
    if match is None:
        return text
    return str(int(match.group(1))) + match.group(2)


def normalize_paragraph(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        text,
    )
    if match is None:
        return text
    return str(int(match.group(1))) + match.group(2)


def target_tuple(target) -> tuple[str, str, str, str, str]:
    return (
        normalize_article(
            str(getattr(target, "article", "") or "")
        ),
        normalize_paragraph(
            str(getattr(target, "paragraph", "") or "")
        ),
        str(getattr(target, "subparagraph", "") or "").upper(),
        str(getattr(target, "point", "") or "").casefold(),
        str(getattr(target, "subpoint", "") or "").casefold(),
    )


def occurrence_key(occurrence) -> tuple:
    return (
        occurrence.matched_text,
        occurrence.char_start,
        occurrence.char_end,
        occurrence.resolution_status,
        occurrence.reference_kind,
        occurrence.detection_pattern,
        tuple(
            target_tuple(target)
            for target in occurrence.targets
        ),
        str(
            getattr(
                occurrence,
                "effective_scope_celex",
                "",
            )
            or ""
        ),
        str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        ),
    )


def overlaps(
    start_a: int,
    end_a: int,
    start_b: int,
    end_b: int,
) -> bool:
    return not (
        end_a <= start_b
        or end_b <= start_a
    )


def parse_documents() -> dict[str, dict]:
    xml_text = CRR_XML.read_text(
        encoding="utf-8"
    )

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )
        soup = BeautifulSoup(
            xml_text,
            "lxml",
        )

    documents = xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()

    return {
        normalize_article(
            str(
                document.get(
                    "metadata",
                    {},
                ).get(
                    "Article_number",
                    "",
                )
            )
        ): document
        for document in documents
        if str(
            document.get(
                "metadata",
                {},
            ).get(
                "content_type",
                "article",
            )
        ).casefold()
        == "article"
    }


def load_baseline_module():
    spec = importlib.util.spec_from_file_location(
        "p1_03i8_baseline_legal_addresses_for_i9e",
        BASELINE_MODULE,
    )

    if (
        spec is None
        or spec.loader is None
    ):
        raise RuntimeError(
            f"Unable to create import spec for {BASELINE_MODULE}"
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


def find_phrase_span(
    text: str,
    phrase: str,
    *,
    start_from: int = 0,
) -> tuple[int, int]:
    start = text.casefold().find(
        phrase.casefold(),
        start_from,
    )

    if start < 0:
        raise RuntimeError(
            f"Phrase not found: {phrase!r}"
        )

    return (
        start,
        start + len(phrase),
    )


def find_all_phrase_spans(
    text: str,
    phrase: str,
    *,
    start_from: int = 0,
) -> list[tuple[int, int]]:
    result = []
    cursor = start_from

    while True:
        start = text.casefold().find(
            phrase.casefold(),
            cursor,
        )

        if start < 0:
            break

        end = start + len(phrase)
        result.append(
            (
                start,
                end,
            )
        )
        cursor = end

    return result


def occurrence_view(occurrence) -> dict:
    return {
        "matched_text":
            occurrence.matched_text,
        "span":
            (
                occurrence.char_start,
                occurrence.char_end,
            ),
        "status":
            occurrence.resolution_status,
        "kind":
            occurrence.reference_kind,
        "pattern":
            occurrence.detection_pattern,
        "targets":
            [
                target_tuple(target)
                for target in occurrence.targets
            ],
        "effective_scope_celex":
            str(
                getattr(
                    occurrence,
                    "effective_scope_celex",
                    "",
                )
                or ""
            ),
        "external_target_celex":
            str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            ),
    }


def overlapping_i9(
    occurrences,
    *,
    start: int,
    end: int,
) -> list:
    return [
        occurrence
        for occurrence in occurrences
        if (
            occurrence.detection_pattern
            in I9_PATTERNS
            and overlaps(
                occurrence.char_start,
                occurrence.char_end,
                start,
                end,
            )
        )
    ]


def exact_subparagraph_contract(
    occurrences,
    *,
    start: int,
    end: int,
    expected_targets: list[
        tuple[str, str, str, str, str]
    ],
) -> tuple[bool, list[dict]]:
    matches = overlapping_i9(
        occurrences,
        start=start,
        end=end,
    )

    expected = tuple(
        expected_targets
    )

    exact = [
        occurrence
        for occurrence in matches
        if (
            occurrence.resolution_status
            == legal_addresses.RESOLVED
            and occurrence.reference_kind
            == "SUBPARAGRAPH"
            and occurrence.detection_pattern
            == "subparagraph_internal"
            and tuple(
                target_tuple(target)
                for target in occurrence.targets
            )
            == expected
        )
    ]

    return (
        len(
            matches
        )
        == 1
        and len(
            exact
        )
        == 1,
        [
            occurrence_view(
                occurrence
            )
            for occurrence in matches
        ],
    )


def main() -> int:
    print("=" * 120)
    print("P1-03I9E - RECONCILED INTERNAL SUBPARAGRAPH PRODUCTION CONTRACT (RED)")
    print("=" * 120)

    for required in (
        CRR_XML,
        BASELINE_MODULE,
        I7_JSON,
    ):
        if not required.exists():
            print(
                "ERROR: required artefact missing:",
                required,
            )
            return 2

    documents = parse_documents()

    # ---------------------------------------------------------------
    # Extract current production for all 737 active Stage3 Articles.
    # ---------------------------------------------------------------
    all_occurrences: dict[
        str,
        list,
    ] = {}

    total = 0
    status_counts = Counter()
    i9_total = 0
    i9_patterns = Counter()
    no_source_resolved_failures = []
    overlap_failures = []

    for article, document in documents.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        all_occurrences[
            article
        ] = occurrences

        total += len(
            occurrences
        )

        status_counts.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

        i9 = [
            occurrence
            for occurrence in occurrences
            if occurrence.detection_pattern
            in I9_PATTERNS
        ]

        i9_total += len(
            i9
        )

        i9_patterns.update(
            occurrence.detection_pattern
            for occurrence in i9
        )

        for occurrence in i9:
            if (
                occurrence.resolution_status
                == legal_addresses.RESOLVED
                and not occurrence.targets
            ):
                no_source_resolved_failures.append(
                    {
                        "source_article":
                            article,
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
                    }
                )

        sorted_i9 = sorted(
            i9,
            key=lambda occurrence:
                (
                    occurrence.char_start,
                    occurrence.char_end,
                ),
        )

        for left, right in zip(
            sorted_i9,
            sorted_i9[
                1:
            ],
        ):
            if overlaps(
                left.char_start,
                left.char_end,
                right.char_start,
                right.char_end,
            ):
                overlap_failures.append(
                    {
                        "source_article":
                            article,
                        "left":
                            occurrence_view(
                                left
                            ),
                        "right":
                            occurrence_view(
                                right
                            ),
                    }
                )

    # ---------------------------------------------------------------
    # Strict non-I9 retention vs pre-I9 checkpoint.
    # Same contract principle as I9B: production fix must remain isolated.
    # ---------------------------------------------------------------
    baseline = load_baseline_module()

    baseline_total = 0
    baseline_status = Counter()
    baseline_removed_point_relative = 0
    retained_differences = []
    removal_failures = []

    # Reconstruct the 37 composite spans directly from I7 JSON.
    import json

    i7 = json.loads(
        I7_JSON.read_text(
            encoding="utf-8"
        )
    )

    composite_spans_by_article = {}

    for row in i7[
        "rows"
    ]:
        if row[
            "safe_is_external"
        ]:
            continue

        article = normalize_article(
            row[
                "source_article"
            ]
        )

        composite_spans_by_article.setdefault(
            article,
            [],
        ).append(
            (
                int(
                    row[
                        "char_start"
                    ]
                ),
                int(
                    row[
                        "char_end"
                    ]
                ),
            )
        )

    for article, document in documents.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )
        scopes = document.get(
            "legal_scopes",
            [],
        )

        before = (
            baseline.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=scopes,
            )
        )

        after = all_occurrences[
            article
        ]

        baseline_total += len(
            before
        )

        baseline_status.update(
            occurrence.resolution_status
            for occurrence in before
        )

        removed_indexes = set()

        for span_start, span_end in (
            composite_spans_by_article.get(
                article,
                [],
            )
        ):
            candidates = [
                index
                for index, occurrence in enumerate(
                    before
                )
                if (
                    occurrence.resolution_status
                    == baseline.RESOLVED
                    and occurrence.reference_kind
                    == "POINT"
                    and occurrence.detection_pattern
                    == "point_relative"
                    and overlaps(
                        occurrence.char_start,
                        occurrence.char_end,
                        span_start,
                        span_end,
                    )
                )
            ]

            if len(
                candidates
            ) != 1:
                removal_failures.append(
                    {
                        "source_article":
                            article,
                        "span":
                            (
                                span_start,
                                span_end,
                            ),
                        "candidate_count":
                            len(
                                candidates
                            ),
                    }
                )
                continue

            removed_indexes.add(
                candidates[
                    0
                ]
            )

        baseline_removed_point_relative += len(
            removed_indexes
        )

        retained_before = [
            occurrence_key(
                occurrence
            )
            for index, occurrence in enumerate(
                before
            )
            if index not in removed_indexes
        ]

        retained_after = [
            occurrence_key(
                occurrence
            )
            for occurrence in after
            if occurrence.detection_pattern
            not in I9_PATTERNS
        ]

        if (
            retained_before
            != retained_after
        ):
            retained_differences.append(
                {
                    "source_article":
                        article,
                    "baseline_retained":
                        len(
                            retained_before
                        ),
                    "current_retained":
                        len(
                            retained_after
                        ),
                }
            )

    # ---------------------------------------------------------------
    # Exact local contract.
    # ---------------------------------------------------------------
    article_520 = documents[
        "520"
    ]
    text_520 = str(
        article_520.get(
            "text",
            "",
        )
    )
    occ_520 = all_occurrences[
        "520"
    ]

    inserted_5a = text_520.casefold().find(
        "5a."
    )

    if inserted_5a < 0:
        print(
            "ERROR: unable to locate Article 520 inserted paragraph 5a"
        )
        return 2

    third_spans = find_all_phrase_spans(
        text_520,
        "third subparagraph of this paragraph",
        start_from=inserted_5a,
    )

    fourth_spans = find_all_phrase_spans(
        text_520,
        "fourth subparagraph of this paragraph",
        start_from=inserted_5a,
    )

    # In the inserted 5a quotation there are exactly two third refs and one fourth ref.
    third_spans = third_spans[
        :2
    ]
    fourth_spans = fourth_spans[
        :1
    ]

    local_contract_rows = []

    for index, span in enumerate(
        third_spans,
        start=1,
    ):
        passed, actual = exact_subparagraph_contract(
            occ_520,
            start=span[
                0
            ],
            end=span[
                1
            ],
            expected_targets=[
                (
                    "520",
                    "5A",
                    "3",
                    "",
                    "",
                ),
            ],
        )

        local_contract_rows.append(
            {
                "name":
                    f"520_5A_third_{index}",
                "span":
                    span,
                "source_text":
                    text_520[
                        span[
                            0
                        ]:
                        span[
                            1
                        ]
                    ],
                "expected_targets":
                    [
                        (
                            "520",
                            "5A",
                            "3",
                            "",
                            "",
                        ),
                    ],
                "actual":
                    actual,
                "passed":
                    passed,
            }
        )

    for index, span in enumerate(
        fourth_spans,
        start=1,
    ):
        passed, actual = exact_subparagraph_contract(
            occ_520,
            start=span[
                0
            ],
            end=span[
                1
            ],
            expected_targets=[
                (
                    "520",
                    "5A",
                    "4",
                    "",
                    "",
                ),
            ],
        )

        local_contract_rows.append(
            {
                "name":
                    f"520_5A_fourth_{index}",
                "span":
                    span,
                "source_text":
                    text_520[
                        span[
                            0
                        ]:
                        span[
                            1
                        ]
                    ],
                "expected_targets":
                    [
                        (
                            "520",
                            "5A",
                            "4",
                            "",
                            "",
                        ),
                    ],
                "actual":
                    actual,
                "passed":
                    passed,
            }
        )

    coordinated_phrase = (
        "first and second subparagraphs of this paragraph"
    )

    coordinated_span = find_phrase_span(
        text_520,
        coordinated_phrase,
        start_from=inserted_5a,
    )

    coordinated_passed, coordinated_actual = (
        exact_subparagraph_contract(
            occ_520,
            start=coordinated_span[
                0
            ],
            end=coordinated_span[
                1
            ],
            expected_targets=[
                (
                    "520",
                    "5A",
                    "1",
                    "",
                    "",
                ),
                (
                    "520",
                    "5A",
                    "2",
                    "",
                    "",
                ),
            ],
        )
    )

    local_contract_rows.append(
        {
            "name":
                "520_5A_first_and_second",
            "span":
                coordinated_span,
            "source_text":
                text_520[
                    coordinated_span[
                        0
                    ]:
                    coordinated_span[
                        1
                    ]
                ],
            "expected_targets":
                [
                    (
                        "520",
                        "5A",
                        "1",
                        "",
                        "",
                    ),
                    (
                        "520",
                        "5A",
                        "2",
                        "",
                        "",
                    ),
                ],
            "actual":
                coordinated_actual,
            "passed":
                coordinated_passed,
        }
    )

    cardinal_phrase = (
        "first two subparagraphs of this paragraph"
    )

    cardinal_span = find_phrase_span(
        text_520,
        cardinal_phrase,
        start_from=inserted_5a,
    )

    cardinal_passed, cardinal_actual = (
        exact_subparagraph_contract(
            occ_520,
            start=cardinal_span[
                0
            ],
            end=cardinal_span[
                1
            ],
            expected_targets=[
                (
                    "520",
                    "5A",
                    "1",
                    "",
                    "",
                ),
                (
                    "520",
                    "5A",
                    "2",
                    "",
                    "",
                ),
            ],
        )
    )

    local_contract_rows.append(
        {
            "name":
                "520_5A_first_two",
            "span":
                cardinal_span,
            "source_text":
                text_520[
                    cardinal_span[
                        0
                    ]:
                    cardinal_span[
                        1
                    ]
                ],
            "expected_targets":
                [
                    (
                        "520",
                        "5A",
                        "1",
                        "",
                        "",
                    ),
                    (
                        "520",
                        "5A",
                        "2",
                        "",
                        "",
                    ),
                ],
            "actual":
                cardinal_actual,
            "passed":
                cardinal_passed,
        }
    )

    # ---------------------------------------------------------------
    # Preserve the valid 325AZ -> 325BF(6), second subparagraph case.
    # ---------------------------------------------------------------
    text_325az = str(
        documents[
            "325AZ"
        ].get(
            "text",
            "",
        )
    )

    occ_325az = all_occurrences[
        "325AZ"
    ]

    span_325az = find_phrase_span(
        text_325az,
        "Article 325bf(6), second subparagraph",
    )

    candidates_325az = overlapping_i9(
        occ_325az,
        start=span_325az[
            0
        ],
        end=span_325az[
            1
        ],
    )

    valid_325az = [
        occurrence
        for occurrence in candidates_325az
        if (
            occurrence.resolution_status
            == legal_addresses.RESOLVED
            and occurrence.reference_kind
            == "SUBPARAGRAPH"
            and occurrence.detection_pattern
            == "subparagraph_internal"
            and tuple(
                target_tuple(target)
                for target in occurrence.targets
            )
            == (
                (
                    "325BF",
                    "6",
                    "2",
                    "",
                    "",
                ),
            )
        )
    ]

    preserve_325az = (
        len(
            candidates_325az
        )
        == 1
        and len(
            valid_325az
        )
        == 1
    )

    # ---------------------------------------------------------------
    # Diagnostic printing.
    # ---------------------------------------------------------------
    print()
    print("=" * 120)
    print("1. GLOBAL")
    print("=" * 120)

    print(
        "Stage3 Articles:",
        len(
            documents
        ),
    )
    print(
        "Occurrences:",
        total,
    )
    print(
        "Status counts:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )
    print(
        "I9 occurrences:",
        i9_total,
    )
    print(
        "I9 pattern distribution:",
        dict(
            sorted(
                i9_patterns.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. ARTICLE 520 RECONCILED CONTRACT")
    print("=" * 120)

    for row in local_contract_rows:
        print()
        print(
            row[
                "name"
            ],
            "=>",
            "PASS"
            if row[
                "passed"
            ]
            else "FAIL",
        )
        print(
            "  span:",
            row[
                "span"
            ],
        )
        print(
            "  source:",
            repr(
                row[
                    "source_text"
                ]
            ),
        )
        print(
            "  expected:",
            row[
                "expected_targets"
            ],
        )
        print(
            "  actual:",
            row[
                "actual"
            ],
        )

    print()
    print("=" * 120)
    print("3. VALID 325AZ ORACLE CORRECTION MUST BE PRESERVED")
    print("=" * 120)

    print(
        "Source:",
        repr(
            text_325az[
                span_325az[
                    0
                ]:
                span_325az[
                    1
                ]
            ]
        ),
    )
    print(
        "I9 overlaps:",
        [
            occurrence_view(
                occurrence
            )
            for occurrence in candidates_325az
        ],
    )
    print(
        "Exact target preserved:",
        preserve_325az,
    )

    print()
    print("=" * 120)
    print("4. STRICT NON-I9 RETENTION")
    print("=" * 120)

    print(
        "Pre-I9 baseline occurrences:",
        baseline_total,
    )
    print(
        "Pre-I9 baseline status:",
        dict(
            sorted(
                baseline_status.items()
            )
        ),
    )
    print(
        "Baseline point_relative removed for composites:",
        baseline_removed_point_relative,
    )
    print(
        "Expected retained non-I9:",
        baseline_total
        - baseline_removed_point_relative,
    )
    print(
        "Retained articles with differences:",
        len(
            retained_differences
        ),
    )
    print(
        "Composite removal failures:",
        len(
            removal_failures
        ),
    )

    if retained_differences:
        print(
            "Retained difference samples:",
            retained_differences[
                :10
            ],
        )

    if removal_failures:
        print(
            "Removal failure samples:",
            removal_failures[
                :10
            ],
        )

    print()
    print("=" * 120)
    print("5. SAFETY")
    print("=" * 120)

    print(
        "I9 overlap failures:",
        len(
            overlap_failures
        ),
    )
    print(
        "I9 RESOLVED with no targets:",
        len(
            no_source_resolved_failures
        ),
    )

    if overlap_failures:
        print(
            "Overlap samples:",
            overlap_failures[
                :10
            ],
        )

    if no_source_resolved_failures:
        print(
            "No-target samples:",
            no_source_resolved_failures[
                :10
            ],
        )

    # ---------------------------------------------------------------
    # RED -> GREEN contract.
    # ---------------------------------------------------------------
    expected_status = Counter(
        {
            legal_addresses.EXTERNAL_ACT:
                476,
            legal_addresses.RESOLVED:
                4508,
            legal_addresses.UNRESOLVED:
                13,
        }
    )

    local_checks = {
        row[
            "name"
        ]:
            row[
                "passed"
            ]
        for row in local_contract_rows
    }

    checks = {
        "stage3_articles_737":
            len(
                documents
            )
            == 737,

        "occurrences_4997":
            total
            == 4997,

        "status_distribution_476_4508_13":
            status_counts
            == expected_status,

        "i9_occurrences_177":
            i9_total
            == 177,

        "i9_pattern_distribution_140_37":
            i9_patterns
            == Counter(
                {
                    "subparagraph_internal":
                        140,
                    "point_subparagraph":
                        37,
                }
            ),

        **local_checks,

        "valid_325az_325bf6_second_preserved":
            preserve_325az,

        "baseline_total_4857":
            baseline_total
            == 4857,

        "baseline_status_exact":
            baseline_status
            == Counter(
                {
                    baseline.EXTERNAL_ACT:
                        476,
                    baseline.RESOLVED:
                        4368,
                    baseline.UNRESOLVED:
                        13,
                }
            ),

        "baseline_removed_composite_point_relative_37":
            baseline_removed_point_relative
            == 37
            and not removal_failures,

        "retained_4820_non_i9_exact":
            not retained_differences
            and (
                baseline_total
                - baseline_removed_point_relative
            )
            == 4820
            and (
                total
                - i9_total
            )
            == 4820,

        "no_i9_overlap":
            not overlap_failures,

        "no_resolved_i9_without_targets":
            not no_source_resolved_failures,
    }

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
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
    print("7. RESULT")
    print("=" * 120)

    print(
        "Overall:",
        "GREEN"
        if overall
        else "RED",
    )
    print(
        "Expected before production patch: RED"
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
