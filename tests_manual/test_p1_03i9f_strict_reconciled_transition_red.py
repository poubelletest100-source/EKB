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

import modules.legal_addresses as current_legal_addresses
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

PRE_FIX_MODULE = (
    ROOT
    / "checkpoints"
    / "p1_03i9e_red_pre_i9f_20260815"
    / "modules"
    / "legal_addresses.py"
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
        str(
            getattr(
                target,
                "subparagraph",
                "",
            )
            or ""
        ).upper(),
        str(
            getattr(
                target,
                "point",
                "",
            )
            or ""
        ).casefold(),
        str(
            getattr(
                target,
                "subpoint",
                "",
            )
            or ""
        ).casefold(),
    )


def occurrence_signature(
    source_article: str,
    occurrence,
) -> tuple:
    return (
        normalize_article(
            source_article
        ),
        occurrence.matched_text,
        int(
            occurrence.char_start
        ),
        int(
            occurrence.char_end
        ),
        str(
            occurrence.resolution_status
        ),
        str(
            occurrence.reference_kind
        ),
        str(
            occurrence.detection_pattern
        ),
        tuple(
            target_tuple(
                target
            )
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
                target_tuple(
                    target
                )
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


def load_pre_fix_module():
    spec = importlib.util.spec_from_file_location(
        "p1_03i9e_pre_fix_legal_addresses",
        PRE_FIX_MODULE,
    )

    if (
        spec is None
        or spec.loader is None
    ):
        raise RuntimeError(
            f"Unable to load pre-fix module: {PRE_FIX_MODULE}"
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
        start + len(
            phrase
        ),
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

        end = start + len(
            phrase
        )

        result.append(
            (
                start,
                end,
            )
        )

        cursor = end

    return result


def in_any_region(
    occurrence,
    regions: list[
        tuple[int, int]
    ],
) -> bool:
    return any(
        overlaps(
            occurrence.char_start,
            occurrence.char_end,
            start,
            end,
        )
        for start, end in regions
    )


def exact_i9_overlaps(
    occurrences,
    *,
    region: tuple[int, int],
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
                region[
                    0
                ],
                region[
                    1
                ],
            )
        )
    ]


def exact_target_contract(
    occurrences,
    *,
    region: tuple[int, int],
    expected_targets: tuple[
        tuple[str, str, str, str, str],
        ...
    ],
) -> tuple[bool, list[dict]]:
    matches = exact_i9_overlaps(
        occurrences,
        region=region,
    )

    exact = [
        occurrence
        for occurrence in matches
        if (
            occurrence.resolution_status
            == current_legal_addresses.RESOLVED
            and occurrence.reference_kind
            == "SUBPARAGRAPH"
            and occurrence.detection_pattern
            == "subparagraph_internal"
            and tuple(
                target_tuple(
                    target
                )
                for target in occurrence.targets
            )
            == expected_targets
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
    print("P1-03I9F - STRICT RECONCILED I9 DIFFERENTIAL CONTRACT")
    print("=" * 120)

    for required in (
        CRR_XML,
        PRE_FIX_MODULE,
    ):
        if not required.exists():
            print(
                "ERROR: required artefact missing:",
                required,
            )
            return 2

    pre_fix = load_pre_fix_module()
    documents = parse_documents()

    before_by_article = {}
    after_by_article = {}

    before_total = 0
    after_total = 0

    before_status = Counter()
    after_status = Counter()

    before_i9_count = 0
    after_i9_count = 0

    before_i9_patterns = Counter()
    after_i9_patterns = Counter()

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
            pre_fix.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=scopes,
            )
        )

        after = (
            current_legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=scopes,
            )
        )

        before_by_article[
            article
        ] = before

        after_by_article[
            article
        ] = after

        before_total += len(
            before
        )
        after_total += len(
            after
        )

        before_status.update(
            occurrence.resolution_status
            for occurrence in before
        )
        after_status.update(
            occurrence.resolution_status
            for occurrence in after
        )

        before_i9 = [
            occurrence
            for occurrence in before
            if occurrence.detection_pattern
            in I9_PATTERNS
        ]
        after_i9 = [
            occurrence
            for occurrence in after
            if occurrence.detection_pattern
            in I9_PATTERNS
        ]

        before_i9_count += len(
            before_i9
        )
        after_i9_count += len(
            after_i9
        )

        before_i9_patterns.update(
            occurrence.detection_pattern
            for occurrence in before_i9
        )
        after_i9_patterns.update(
            occurrence.detection_pattern
            for occurrence in after_i9
        )

    article_520_text = str(
        documents[
            "520"
        ].get(
            "text",
            "",
        )
    )

    inserted_5a = article_520_text.casefold().find(
        "5a."
    )

    if inserted_5a < 0:
        print(
            "ERROR: Article 520 inserted 5a marker not found"
        )
        return 2

    third_regions = find_all_phrase_spans(
        article_520_text,
        "third subparagraph of this paragraph",
        start_from=inserted_5a,
    )[
        :2
    ]

    fourth_regions = find_all_phrase_spans(
        article_520_text,
        "fourth subparagraph of this paragraph",
        start_from=inserted_5a,
    )[
        :1
    ]

    singular_regions = (
        third_regions
        + fourth_regions
    )

    coordinated_region = find_phrase_span(
        article_520_text,
        "first and second subparagraphs of this paragraph",
        start_from=inserted_5a,
    )

    cardinal_region = find_phrase_span(
        article_520_text,
        "first two subparagraphs of this paragraph",
        start_from=inserted_5a,
    )

    addition_regions = [
        coordinated_region,
        cardinal_region,
    ]

    # ------------------------------------------------------------------
    # 1. Lock every historical non-I9 occurrence.
    # ------------------------------------------------------------------
    before_non_i9 = []
    after_non_i9 = []

    for article in documents:
        before_non_i9.extend(
            occurrence_signature(
                article,
                occurrence,
            )
            for occurrence in before_by_article[
                article
            ]
            if occurrence.detection_pattern
            not in I9_PATTERNS
        )

        after_non_i9.extend(
            occurrence_signature(
                article,
                occurrence,
            )
            for occurrence in after_by_article[
                article
            ]
            if occurrence.detection_pattern
            not in I9_PATTERNS
        )

    # ------------------------------------------------------------------
    # 2. Lock the 172 already-correct I9 occurrences exactly.
    #    Only the three singular Article-520 regions may be retargeted.
    #    The two plural regions are additions, not historical occurrences.
    # ------------------------------------------------------------------
    before_retained_i9 = []
    after_retained_i9 = []

    for article in documents:
        for occurrence in before_by_article[
            article
        ]:
            if occurrence.detection_pattern not in I9_PATTERNS:
                continue

            if (
                article
                == "520"
                and in_any_region(
                    occurrence,
                    singular_regions,
                )
            ):
                continue

            before_retained_i9.append(
                occurrence_signature(
                    article,
                    occurrence,
                )
            )

        for occurrence in after_by_article[
            article
        ]:
            if occurrence.detection_pattern not in I9_PATTERNS:
                continue

            if (
                article
                == "520"
                and (
                    in_any_region(
                        occurrence,
                        singular_regions,
                    )
                    or in_any_region(
                        occurrence,
                        addition_regions,
                    )
                )
            ):
                continue

            after_retained_i9.append(
                occurrence_signature(
                    article,
                    occurrence,
                )
            )

    # ------------------------------------------------------------------
    # 3. Baseline defect must itself be exactly the three known wrong
    #    Article-520 targets. This proves we are not hiding other changes.
    # ------------------------------------------------------------------
    before_520 = before_by_article[
        "520"
    ]
    after_520 = after_by_article[
        "520"
    ]

    baseline_local_rows = []

    for index, region in enumerate(
        third_regions,
        start=1,
    ):
        matches = exact_i9_overlaps(
            before_520,
            region=region,
        )

        baseline_local_rows.append(
            {
                "name":
                    f"baseline_third_{index}",
                "matches":
                    [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence in matches
                    ],
                "passed":
                    len(
                        matches
                    )
                    == 1
                    and tuple(
                        target_tuple(
                            target
                        )
                        for target in matches[
                            0
                        ].targets
                    )
                    == (
                        (
                            "520",
                            "3",
                            "3",
                            "",
                            "",
                        ),
                    ),
            }
        )

    for index, region in enumerate(
        fourth_regions,
        start=1,
    ):
        matches = exact_i9_overlaps(
            before_520,
            region=region,
        )

        baseline_local_rows.append(
            {
                "name":
                    f"baseline_fourth_{index}",
                "matches":
                    [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence in matches
                    ],
                "passed":
                    len(
                        matches
                    )
                    == 1
                    and tuple(
                        target_tuple(
                            target
                        )
                        for target in matches[
                            0
                        ].targets
                    )
                    == (
                        (
                            "520",
                            "3",
                            "4",
                            "",
                            "",
                        ),
                    ),
            }
        )

    # ------------------------------------------------------------------
    # 4. Post-fix local target contract.
    # ------------------------------------------------------------------
    after_local_rows = []

    for index, region in enumerate(
        third_regions,
        start=1,
    ):
        passed, actual = exact_target_contract(
            after_520,
            region=region,
            expected_targets=(
                (
                    "520",
                    "5A",
                    "3",
                    "",
                    "",
                ),
            ),
        )

        after_local_rows.append(
            {
                "name":
                    f"after_third_{index}",
                "actual":
                    actual,
                "passed":
                    passed,
            }
        )

    for index, region in enumerate(
        fourth_regions,
        start=1,
    ):
        passed, actual = exact_target_contract(
            after_520,
            region=region,
            expected_targets=(
                (
                    "520",
                    "5A",
                    "4",
                    "",
                    "",
                ),
            ),
        )

        after_local_rows.append(
            {
                "name":
                    f"after_fourth_{index}",
                "actual":
                    actual,
                "passed":
                    passed,
            }
        )

    coordinated_passed, coordinated_actual = (
        exact_target_contract(
            after_520,
            region=coordinated_region,
            expected_targets=(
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
            ),
        )
    )

    cardinal_passed, cardinal_actual = (
        exact_target_contract(
            after_520,
            region=cardinal_region,
            expected_targets=(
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
            ),
        )
    )

    # ------------------------------------------------------------------
    # 5. Report.
    # ------------------------------------------------------------------
    print()
    print("=" * 120)
    print("1. PRE-FIX BASELINE")
    print("=" * 120)

    print(
        "Pre-fix occurrences:",
        before_total,
    )
    print(
        "Pre-fix status:",
        dict(
            sorted(
                before_status.items()
            )
        ),
    )
    print(
        "Pre-fix I9 occurrences:",
        before_i9_count,
    )
    print(
        "Pre-fix I9 patterns:",
        dict(
            sorted(
                before_i9_patterns.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. CURRENT / POST-FIX CANDIDATE")
    print("=" * 120)

    print(
        "Current occurrences:",
        after_total,
    )
    print(
        "Current status:",
        dict(
            sorted(
                after_status.items()
            )
        ),
    )
    print(
        "Current I9 occurrences:",
        after_i9_count,
    )
    print(
        "Current I9 patterns:",
        dict(
            sorted(
                after_i9_patterns.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. STRICT RETENTION")
    print("=" * 120)

    print(
        "Historical non-I9 before:",
        len(
            before_non_i9
        ),
    )
    print(
        "Historical non-I9 after:",
        len(
            after_non_i9
        ),
    )
    print(
        "Retained I9 before:",
        len(
            before_retained_i9
        ),
    )
    print(
        "Retained I9 after:",
        len(
            after_retained_i9
        ),
    )
    print(
        "Retained 172 I9 exact:",
        before_retained_i9
        == after_retained_i9,
    )

    print()
    print("=" * 120)
    print("4. THREE AUTHORISED RETARGETINGS")
    print("=" * 120)

    for row in baseline_local_rows:
        print(
            row[
                "name"
            ],
            "baseline =>",
            "PASS"
            if row[
                "passed"
            ]
            else "FAIL",
            row[
                "matches"
            ],
        )

    for row in after_local_rows:
        print(
            row[
                "name"
            ],
            "post-fix =>",
            "PASS"
            if row[
                "passed"
            ]
            else "FAIL",
            row[
                "actual"
            ],
        )

    print()
    print("=" * 120)
    print("5. TWO AUTHORISED ADDITIONS")
    print("=" * 120)

    print(
        "first and second =>",
        "PASS"
        if coordinated_passed
        else "FAIL",
        coordinated_actual,
    )

    print(
        "first two =>",
        "PASS"
        if cardinal_passed
        else "FAIL",
        cardinal_actual,
    )

    expected_before_status = Counter(
        {
            pre_fix.EXTERNAL_ACT:
                476,
            pre_fix.RESOLVED:
                4506,
            pre_fix.UNRESOLVED:
                13,
        }
    )

    expected_after_status = Counter(
        {
            current_legal_addresses.EXTERNAL_ACT:
                476,
            current_legal_addresses.RESOLVED:
                4508,
            current_legal_addresses.UNRESOLVED:
                13,
        }
    )

    checks = {
        "stage3_articles_737":
            len(
                documents
            )
            == 737,

        "pref_fix_total_4995":
            before_total
            == 4995,

        "pre_fix_status_exact":
            before_status
            == expected_before_status,

        "pre_fix_i9_175":
            before_i9_count
            == 175,

        "pre_fix_i9_distribution_138_37":
            before_i9_patterns
            == Counter(
                {
                    "subparagraph_internal":
                        138,
                    "point_subparagraph":
                        37,
                }
            ),

        "baseline_exactly_three_known_wrong_targets":
            len(
                baseline_local_rows
            )
            == 3
            and all(
                row[
                    "passed"
                ]
                for row in baseline_local_rows
            ),

        "historical_non_i9_4820_exact":
            len(
                before_non_i9
            )
            == 4820
            and before_non_i9
            == after_non_i9,

        "historical_correct_i9_172_exact":
            len(
                before_retained_i9
            )
            == 172
            and before_retained_i9
            == after_retained_i9,

        "current_total_4997":
            after_total
            == 4997,

        "current_status_476_4508_13":
            after_status
            == expected_after_status,

        "current_i9_177":
            after_i9_count
            == 177,

        "current_i9_distribution_140_37":
            after_i9_patterns
            == Counter(
                {
                    "subparagraph_internal":
                        140,
                    "point_subparagraph":
                        37,
                }
            ),

        "three_authorised_retargetings_exact":
            len(
                after_local_rows
            )
            == 3
            and all(
                row[
                    "passed"
                ]
                for row in after_local_rows
            ),

        "coordinated_plural_exact_addition":
            coordinated_passed,

        "cardinal_plural_exact_addition":
            cardinal_passed,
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
        "Allowed production differential: exactly 3 retargetings + 2 additions"
    )
    print(
        "Production code modified by this test: False"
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
