from __future__ import annotations

from collections import Counter
import json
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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03h3"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "implicit_paragraph_contract_red.json"


PARAGRAPH_LIST_RANGE_RE = re.compile(
    r"""
    \b
    paragraphs
    \s+
    (?P<body>
        \d+[A-Za-z]?
        (?:
            \s*
            (?:
                ,
                |
                and
                |
                or
                |
                to
                |
                –
                |
                —
                |
                -
            )
            \s*
            \d+[A-Za-z]?
        )+
    )
    (?P<tail>
        (?:
            \s+
            of
            \s+
            (?:
                this
                \s+
                Article
                |
                that
                \s+
                Article
                |
                Article
                \s+
                \d+[A-Za-z]?
                (?:
                    \(\d+[A-Za-z]?\)
                )?
            )
        )?
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


RANGE_RE = re.compile(
    r"""
    (?P<start>\d+[A-Za-z]?)
    \s*
    (?:
        to
        |
        –
        |
        —
        |
        -
    )
    \s*
    (?P<end>\d+[A-Za-z]?)
    """,
    re.IGNORECASE | re.VERBOSE,
)


NUMBER_RE = re.compile(
    r"\d+[A-Za-z]?",
    re.IGNORECASE,
)


THIS_ARTICLE_RE = re.compile(
    r"\bof\s+this\s+Article\b",
    re.IGNORECASE,
)


THAT_ARTICLE_RE = re.compile(
    r"\bof\s+that\s+Article\b",
    re.IGNORECASE,
)


EXPLICIT_ARTICLE_RE = re.compile(
    r"\bof\s+Article\s+\d+[A-Za-z]?\b",
    re.IGNORECASE,
)


IAS39_AFTER_RE = re.compile(
    r"^\s+of\s+IAS\s+39\b",
    re.IGNORECASE,
)


THOSE_ARTICLES_AFTER_RE = re.compile(
    r"^\s+of\s+those\s+Articles\b",
    re.IGNORECASE,
)


ANY_OF_AFTER_RE = re.compile(
    r"^\s+of\b",
    re.IGNORECASE,
)


def normalize_article(value: str) -> str:
    text = str(
        value or ""
    ).strip().upper()

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(
            int(
                match.group(
                    "number"
                )
            )
        )
        + match.group(
            "suffix"
        )
    )


def normalize_paragraph(value: str) -> str:
    text = str(
        value or ""
    ).strip()

    if (
        text.startswith("(")
        and text.endswith(")")
    ):
        text = text[
            1:-1
        ].strip()

    match = re.fullmatch(
        r"0*(?P<number>\d+)(?P<suffix>[A-Za-z]*)",
        text,
    )

    if match is None:
        return text.upper()

    return (
        str(
            int(
                match.group(
                    "number"
                )
            )
        )
        + match.group(
            "suffix"
        ).upper()
    )


def expected_paragraphs(
    matched_text: str,
) -> list[str]:
    match = PARAGRAPH_LIST_RANGE_RE.fullmatch(
        matched_text
    )

    if match is None:
        return []

    body = match.group(
        "body"
    )

    range_match = RANGE_RE.search(
        body
    )

    if range_match is not None:
        start = normalize_paragraph(
            range_match.group(
                "start"
            )
        )

        end = normalize_paragraph(
            range_match.group(
                "end"
            )
        )

        if (
            start.isdigit()
            and end.isdigit()
            and int(
                end
            )
            >= int(
                start
            )
            and int(
                end
            )
            - int(
                start
            )
            <= 100
        ):
            return [
                str(
                    number
                )
                for number in range(
                    int(
                        start
                    ),
                    int(
                        end
                    )
                    + 1,
                )
            ]

        raise RuntimeError(
            "H3 oracle encountered a non-numeric paragraph range that "
            f"cannot be safely expanded: {matched_text!r}"
        )

    return [
        normalize_paragraph(
            token
        )
        for token in NUMBER_RE.findall(
            body
        )
    ]


def parse_documents() -> list[dict]:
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

    return xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()


def overlaps(
    occurrence,
    start: int,
    end: int,
) -> bool:
    return not (
        occurrence.char_end
        <= start
        or end
        <= occurrence.char_start
    )


def target_signature(
    occurrence,
) -> set[tuple[str, str]]:
    return {
        (
            normalize_article(
                target.article or ""
            ),
            normalize_paragraph(
                target.paragraph or ""
            ),
        )
        for target in occurrence.targets
        if target.paragraph
    }


def expected_signature(
    *,
    source_article: str,
    paragraphs: list[str],
) -> set[tuple[str, str]]:
    return {
        (
            normalize_article(
                source_article
            ),
            normalize_paragraph(
                paragraph
            ),
        )
        for paragraph in paragraphs
    }


def classify_candidate(
    text: str,
    match: re.Match[str],
) -> str:
    matched_text = match.group(
        0
    )

    if THIS_ARTICLE_RE.search(
        matched_text
    ):
        return "THIS_ARTICLE"

    if THAT_ARTICLE_RE.search(
        matched_text
    ):
        return "THAT_ARTICLE"

    if EXPLICIT_ARTICLE_RE.search(
        matched_text
    ):
        return "EXPLICIT_ARTICLE"

    after = text[
        match.end():
        min(
            len(
                text
            ),
            match.end()
            + 120,
        )
    ]

    if IAS39_AFTER_RE.match(
        after
    ):
        return "IAS39"

    if THOSE_ARTICLES_AFTER_RE.match(
        after
    ):
        return "THOSE_ARTICLES"

    if ANY_OF_AFTER_RE.match(
        after
    ):
        return "UNCLASSIFIED_OF_QUALIFIER"

    return "IMPLICIT_CURRENT_ARTICLE"


def implicit_correct_occurrences(
    occurrences,
    *,
    start: int,
    end: int,
    expected_targets: set[tuple[str, str]],
) -> list:
    return [
        occurrence
        for occurrence in occurrences
        if (
            occurrence.char_start
            == start
            and occurrence.char_end
            == end
            and occurrence.resolution_status
            == legal_addresses.RESOLVED
            and occurrence.reference_kind
            == "PARAGRAPH"
            and occurrence.detection_pattern
            == "paragraph_implicit_current"
            and target_signature(
                occurrence
            )
            == expected_targets
        )
    ]


def main() -> int:
    print("=" * 120)
    print("P1-03H3 - IMPLICIT SAME-ARTICLE PARAGRAPH LIST/RANGE - CONTRACT RED")
    print("=" * 120)

    documents = parse_documents()

    articles = [
        document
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
    ]

    rows = []
    total_occurrences = 0
    status_counts = Counter()

    this_article_failures = []
    that_article_failures = []
    excluded_capture_failures = []

    for document in articles:
        source_article = normalize_article(
            str(
                document.get(
                    "metadata",
                    {},
                ).get(
                    "Article_number",
                    "",
                )
            )
        )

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
                source_article=source_article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        total_occurrences += len(
            occurrences
        )

        status_counts.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

        for match in PARAGRAPH_LIST_RANGE_RE.finditer(
            text
        ):
            classification = classify_candidate(
                text,
                match,
            )

            overlapping = [
                occurrence
                for occurrence in occurrences
                if overlaps(
                    occurrence,
                    match.start(),
                    match.end(),
                )
            ]

            if classification == "THIS_ARTICLE":
                expected = expected_signature(
                    source_article=source_article,
                    paragraphs=expected_paragraphs(
                        match.group(
                            0
                        )
                    ),
                )

                exact = [
                    occurrence
                    for occurrence in overlapping
                    if (
                        occurrence.resolution_status
                        == legal_addresses.RESOLVED
                        and occurrence.reference_kind
                        == "PARAGRAPH"
                        and occurrence.detection_pattern
                        == "paragraph_this_article"
                        and target_signature(
                            occurrence
                        )
                        == expected
                    )
                ]

                if not exact:
                    this_article_failures.append(
                        {
                            "source_article":
                                source_article,

                            "matched_text":
                                match.group(
                                    0
                                ),

                            "occurrences":
                                [
                                    occurrence.as_dict()
                                    for occurrence in overlapping
                                ],
                        }
                    )

                continue

            if classification == "THAT_ARTICLE":
                implicit = [
                    occurrence
                    for occurrence in overlapping
                    if occurrence.detection_pattern
                    == "paragraph_implicit_current"
                ]

                unresolved_that = [
                    occurrence
                    for occurrence in overlapping
                    if (
                        occurrence.resolution_status
                        == legal_addresses.UNRESOLVED
                        and occurrence.detection_pattern
                        == "that_article_unresolved"
                    )
                ]

                if (
                    implicit
                    or not unresolved_that
                ):
                    that_article_failures.append(
                        {
                            "source_article":
                                source_article,

                            "matched_text":
                                match.group(
                                    0
                                ),

                            "occurrences":
                                [
                                    occurrence.as_dict()
                                    for occurrence in overlapping
                                ],
                        }
                    )

                continue

            if classification in {
                "IAS39",
                "THOSE_ARTICLES",
            }:
                implicit = [
                    occurrence
                    for occurrence in overlapping
                    if occurrence.detection_pattern
                    == "paragraph_implicit_current"
                ]

                if implicit:
                    excluded_capture_failures.append(
                        {
                            "classification":
                                classification,

                            "source_article":
                                source_article,

                            "matched_text":
                                match.group(
                                    0
                                ),

                            "occurrences":
                                [
                                    occurrence.as_dict()
                                    for occurrence in overlapping
                                ],
                        }
                    )

                rows.append(
                    {
                        "classification":
                            classification,

                        "source_article":
                            source_article,

                        "matched_text":
                            match.group(
                                0
                            ),

                        "char_start":
                            match.start(),

                        "char_end":
                            match.end(),

                        "overlapping_occurrence_count":
                            len(
                                overlapping
                            ),
                    }
                )

                continue

            if classification == "UNCLASSIFIED_OF_QUALIFIER":
                rows.append(
                    {
                        "classification":
                            classification,

                        "source_article":
                            source_article,

                        "matched_text":
                            match.group(
                                0
                            ),

                        "char_start":
                            match.start(),

                        "char_end":
                            match.end(),

                        "following_text":
                            text[
                                match.end():
                                min(
                                    len(
                                        text
                                    ),
                                    match.end()
                                    + 120,
                                )
                            ],
                    }
                )

                continue

            if classification == "EXPLICIT_ARTICLE":
                rows.append(
                    {
                        "classification":
                            classification,

                        "source_article":
                            source_article,

                        "matched_text":
                            match.group(
                                0
                            ),

                        "char_start":
                            match.start(),

                        "char_end":
                            match.end(),
                    }
                )

                continue

            paragraphs = expected_paragraphs(
                match.group(
                    0
                )
            )

            expected = expected_signature(
                source_article=source_article,
                paragraphs=paragraphs,
            )

            exact = implicit_correct_occurrences(
                occurrences,
                start=match.start(),
                end=match.end(),
                expected_targets=expected,
            )

            rows.append(
                {
                    "classification":
                        classification,

                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "expected_paragraphs":
                        paragraphs,

                    "expected_targets":
                        sorted(
                            expected
                        ),

                    "overlapping_occurrences":
                        [
                            occurrence.as_dict()
                            for occurrence in overlapping
                        ],

                    "correct_occurrence_count":
                        len(
                            exact
                        ),
                }
            )

    by_classification = Counter(
        row[
            "classification"
        ]
        for row in rows
    )

    implicit_rows = [
        row
        for row in rows
        if row[
            "classification"
        ]
        == "IMPLICIT_CURRENT_ARTICLE"
    ]

    implicit_current_correct = [
        row
        for row in implicit_rows
        if row[
            "correct_occurrence_count"
        ]
        == 1
    ]

    implicit_current_missing = [
        row
        for row in implicit_rows
        if row[
            "correct_occurrence_count"
        ]
        != 1
    ]

    unclassified_qualifiers = [
        row
        for row in rows
        if row[
            "classification"
        ]
        == "UNCLASSIFIED_OF_QUALIFIER"
    ]

    ias39_rows = [
        row
        for row in rows
        if row[
            "classification"
        ]
        == "IAS39"
    ]

    those_articles_rows = [
        row
        for row in rows
        if row[
            "classification"
        ]
        == "THOSE_ARTICLES"
    ]

    article_114_rows = [
        row
        for row in implicit_rows
        if (
            row[
                "source_article"
            ]
            == "114"
            and row[
                "matched_text"
            ].casefold()
            == "paragraphs 2 to 7"
        )
    ]

    article_114_contract_ok = (
        len(
            article_114_rows
        )
        == 1
        and article_114_rows[
            0
        ][
            "expected_paragraphs"
        ]
        == [
            "2",
            "3",
            "4",
            "5",
            "6",
            "7",
        ]
    )

    # Synthetic behavior contract.  These become GREEN after production H.
    synthetic_text = (
        "The requirements in paragraphs 1a, 3a and 3b shall apply."
    )

    synthetic = (
        legal_addresses.extract_internal_reference_occurrences(
            synthetic_text,
            source_celex="32013R0575",
            source_article="129",
        )
    )

    synthetic_expected = {
        (
            "129",
            "1A",
        ),
        (
            "129",
            "3A",
        ),
        (
            "129",
            "3B",
        ),
    }

    synthetic_correct = [
        occurrence
        for occurrence in synthetic
        if (
            occurrence.resolution_status
            == legal_addresses.RESOLVED
            and occurrence.reference_kind
            == "PARAGRAPH"
            and occurrence.detection_pattern
            == "paragraph_implicit_current"
            and target_signature(
                occurrence
            )
            == synthetic_expected
        )
    ]

    no_source_text = (
        "The requirements in paragraphs 1 and 2 shall apply."
    )

    no_source = (
        legal_addresses.extract_internal_reference_occurrences(
            no_source_text,
            source_celex="32013R0575",
            source_article="",
        )
    )

    no_source_resolved = [
        occurrence
        for occurrence in no_source
        if (
            occurrence.detection_pattern
            == "paragraph_implicit_current"
            and occurrence.resolution_status
            == legal_addresses.RESOLVED
        )
    ]

    print()
    print("=" * 120)
    print("1. BASELINE")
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
        "Current occurrences:",
        total_occurrences,
    )

    print(
        "Current status counts:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. INDEPENDENT H3 PARTITION")
    print("=" * 120)

    print(
        "Classification counts:",
        dict(
            sorted(
                by_classification.items()
            )
        ),
    )

    print(
        "Implicit same-Article contract candidates:",
        len(
            implicit_rows
        ),
    )

    print(
        "IAS 39 exclusions:",
        len(
            ias39_rows
        ),
    )

    print(
        "'those Articles' exclusions:",
        len(
            those_articles_rows
        ),
    )

    print(
        "Unclassified immediate 'of ...' qualifiers:",
        len(
            unclassified_qualifiers
        ),
    )

    print(
        "Article 114 deleted-paragraph contract:",
        article_114_contract_ok,
    )

    print()
    print("=" * 120)
    print("3. CURRENT PRODUCT CAPABILITY")
    print("=" * 120)

    print(
        "Implicit candidates correctly resolved now:",
        len(
            implicit_current_correct
        ),
    )

    print(
        "Implicit candidates missing/incorrect now:",
        len(
            implicit_current_missing
        ),
    )

    print(
        "Existing 'of this Article' failures:",
        len(
            this_article_failures
        ),
    )

    print(
        "Existing 'that Article' protection failures:",
        len(
            that_article_failures
        ),
    )

    print(
        "IAS39 / those-Articles accidental implicit captures:",
        len(
            excluded_capture_failures
        ),
    )

    print(
        "Synthetic suffix-list resolved correctly now:",
        bool(
            synthetic_correct
        ),
    )

    print(
        "No-source implicit reference incorrectly RESOLVED:",
        bool(
            no_source_resolved
        ),
    )

    print()
    print("Missing implicit samples:")

    for row in implicit_current_missing[
        :30
    ]:
        print(
            " ",
            {
                "source_article":
                    row[
                        "source_article"
                    ],

                "matched_text":
                    row[
                        "matched_text"
                    ],

                "expected_paragraphs":
                    row[
                        "expected_paragraphs"
                    ],

                "overlapping_occurrences":
                    row[
                        "overlapping_occurrences"
                    ],
            }
        )

    preconditions = {
        "documents_738":
            len(
                documents
            )
            == 738,

        "articles_737":
            len(
                articles
            )
            == 737,

        "baseline_occurrences_4743":
            total_occurrences
            == 4743,

        "baseline_status_distribution_exact":
            status_counts
            == Counter(
                {
                    legal_addresses.EXTERNAL_ACT:
                        476,
                    legal_addresses.RESOLVED:
                        4254,
                    legal_addresses.UNRESOLVED:
                        13,
                }
            ),

        "implicit_contract_candidates_114":
            len(
                implicit_rows
            )
            == 114,

        "ias39_exclusion_exact_1":
            len(
                ias39_rows
            )
            == 1
            and ias39_rows[
                0
            ][
                "source_article"
            ]
            == "473A",

        "those_articles_exclusion_exact_1":
            len(
                those_articles_rows
            )
            == 1
            and those_articles_rows[
                0
            ][
                "source_article"
            ]
            == "491",

        "no_unclassified_of_qualifiers":
            not unclassified_qualifiers,

        "article_114_deleted_paragraph_range_exact":
            article_114_contract_ok,

        "existing_this_article_regression_0":
            not this_article_failures,

        "existing_that_article_protection_regression_0":
            not that_article_failures,

        "excluded_context_accidental_capture_0":
            not excluded_capture_failures,

        "no_source_fail_closed":
            not no_source_resolved,
    }

    target_contract = {
        "all_114_implicit_candidates_resolved":
            len(
                implicit_current_correct
            )
            == 114,

        "no_implicit_candidate_missing":
            not implicit_current_missing,

        "synthetic_suffix_list_supported":
            bool(
                synthetic_correct
            ),
    }

    print()
    print("=" * 120)
    print("4. PRECONDITIONS")
    print("=" * 120)

    for name, passed in preconditions.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    preconditions_green = all(
        preconditions.values()
    )

    print()
    print("=" * 120)
    print("5. TARGET H3 CONTRACT")
    print("=" * 120)

    for name, passed in target_contract.items():
        print(
            f"{name} => {'PASS' if passed else 'RED_EXPECTED'}"
        )

    target_green = all(
        target_contract.values()
    )

    expected_post_patch_total = (
        4743
        + 114
    )

    expected_post_patch_status = {
        legal_addresses.EXTERNAL_ACT:
            476,
        legal_addresses.RESOLVED:
            4254
            + 114,
        legal_addresses.UNRESOLVED:
            13,
    }

    print()
    print(
        "Expected post-patch occurrence total:",
        expected_post_patch_total,
    )

    print(
        "Expected post-patch status distribution:",
        expected_post_patch_status,
    )

    summary = {
        "documents":
            len(
                documents
            ),

        "articles":
            len(
                articles
            ),

        "baseline_occurrences":
            total_occurrences,

        "baseline_status_counts":
            dict(
                sorted(
                    status_counts.items()
                )
            ),

        "classification_counts":
            dict(
                sorted(
                    by_classification.items()
                )
            ),

        "implicit_contract_candidates":
            len(
                implicit_rows
            ),

        "implicit_current_correct":
            len(
                implicit_current_correct
            ),

        "implicit_current_missing":
            len(
                implicit_current_missing
            ),

        "ias39_rows":
            ias39_rows,

        "those_articles_rows":
            those_articles_rows,

        "unclassified_of_qualifiers":
            unclassified_qualifiers,

        "article_114_rows":
            article_114_rows,

        "this_article_failures":
            this_article_failures,

        "that_article_failures":
            that_article_failures,

        "excluded_capture_failures":
            excluded_capture_failures,

        "synthetic_suffix_list_supported":
            bool(
                synthetic_correct
            ),

        "no_source_resolved_failures":
            [
                occurrence.as_dict()
                for occurrence in no_source_resolved
            ],

        "expected_post_patch_occurrences":
            expected_post_patch_total,

        "expected_post_patch_status_counts":
            expected_post_patch_status,

        "preconditions":
            preconditions,

        "target_contract":
            target_contract,

        "production_code_modified":
            False,

        "network_used":
            False,
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    if not preconditions_green:
        print(
            "STATUS: HARNESS / ORACLE PRECONDITION FAILURE - "
            "do not patch production."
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

        return 2

    if target_green:
        print(
            "STATUS: GREEN - H3 capability is already present."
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

        return 0

    print(
        "STATUS: RED AS EXPECTED - implicit same-Article paragraph "
        "list/range capability is not yet implemented."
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

    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
