from __future__ import annotations

from collections import Counter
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


ARTICLE_TOKEN = (
    r"\d+[A-Za-z]*"
    r"(?:\(\d+[A-Za-z]*\))?"
    r"(?:\([A-Za-z]+\))?"
    r"(?:\([ivxlcdmIVXLCDM]+\))?"
)

THAT_EXTERNAL_RE = re.compile(
    rf"""
    \b
    Articles?
    \s+
    {ARTICLE_TOKEN}
    (?:
        (?:
            \s*,\s*
            |
            \s+and\s+
            |
            \s+or\s+
            |
            \s+to\s+
        )
        {ARTICLE_TOKEN}
    )*
    \s+
    of
    \s+
    that
    \s+
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

NESTED_THAT_EXTERNAL_RE = re.compile(
    rf"""
    \b
    (?:
        point
        \s+
        \([^)]+\)
        |
        paragraph
        \s+
        \(?\d+[A-Za-z]?\)?
    )
    \s+
    of
    \s+
    Article
    \s+
    {ARTICLE_TOKEN}
    \s+
    of
    \s+
    that
    \s+
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

COORDINATED_EXTERNAL_RE = re.compile(
    r"""
    \b
    Article
    \s+
    (?P<first>\d+[A-Za-z]*(?:\([^)]+\))*)
    \s+
    (?:and|or)
    \s+
    (?:
        point\s+\([^)]+\)\s+of\s+
    )?
    Article
    \s+
    (?P<second>\d+[A-Za-z]*(?:\([^)]+\))*)
    \s*
    (?:
        ,
        [^.;]{0,100}?
    )?
    \s+
    of
    \s+
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

THIS_REGULATION_RE = re.compile(
    rf"""
    \b
    Articles?
    \s+
    {ARTICLE_TOKEN}
    (?:
        (?:
            \s*,\s*
            |
            \s+and\s+
            |
            \s+or\s+
            |
            \s+to\s+
        )
        {ARTICLE_TOKEN}
    )*
    \s+
    of
    \s+
    this
    \s+
    Regulation
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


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


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    return text.lstrip("0") or "0"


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


def external_target_for_phrase(
    occurrences,
    start: int,
    end: int,
) -> tuple[str, ...]:
    targets = sorted(
        {
            occurrence.external_target_celex
            for occurrence in occurrences
            if (
                overlaps(
                    occurrence,
                    start,
                    end,
                )
                and occurrence.external_target_celex
            )
        }
    )

    return tuple(
        targets
    )


def main() -> int:
    print("=" * 120)
    print("P1-03H4C - POST-PARAGRAPH EXTERNAL-SCOPE REGRESSION")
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

    that_rows = []
    coordinated_rows = []
    this_rows = []

    all_occurrences = []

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

        all_occurrences.extend(
            occurrences
        )

        for regex in (
            THAT_EXTERNAL_RE,
            NESTED_THAT_EXTERNAL_RE,
        ):
            for match in regex.finditer(
                text
            ):
                overlaps_current = [
                    occurrence
                    for occurrence in occurrences
                    if overlaps(
                        occurrence,
                        match.start(),
                        match.end(),
                    )
                ]

                that_rows.append(
                    {
                        "source_article":
                            source_article,

                        "matched_text":
                            match.group(
                                0
                            ),

                        "targets":
                            external_target_for_phrase(
                                occurrences,
                                match.start(),
                                match.end(),
                            ),

                        "resolved_overlap":
                            any(
                                occurrence.resolution_status
                                == legal_addresses.RESOLVED
                                for occurrence in overlaps_current
                            ),

                        "occurrences":
                            overlaps_current,
                    }
                )

        for match in COORDINATED_EXTERNAL_RE.finditer(
            text
        ):
            overlaps_current = [
                occurrence
                for occurrence in occurrences
                if overlaps(
                    occurrence,
                    match.start(),
                    match.end(),
                )
            ]

            coordinated_rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "targets":
                        external_target_for_phrase(
                            occurrences,
                            match.start(),
                            match.end(),
                        ),

                    "resolved_overlap":
                        any(
                            occurrence.resolution_status
                            == legal_addresses.RESOLVED
                            for occurrence in overlaps_current
                        ),

                    "occurrences":
                        overlaps_current,
                }
            )

        for match in THIS_REGULATION_RE.finditer(
            text
        ):
            overlaps_current = [
                occurrence
                for occurrence in occurrences
                if overlaps(
                    occurrence,
                    match.start(),
                    match.end(),
                )
            ]

            this_rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "has_resolved":
                        any(
                            occurrence.resolution_status
                            == legal_addresses.RESOLVED
                            for occurrence in overlaps_current
                        ),

                    "has_external_target":
                        any(
                            occurrence.external_target_celex
                            for occurrence in overlaps_current
                        ),

                    "occurrences":
                        overlaps_current,
                }
            )

    that_failures = [
        row
        for row in that_rows
        if (
            row[
                "resolved_overlap"
            ]
            or len(
                row[
                    "targets"
                ]
            )
            != 1
        )
    ]

    coordinated_failures = [
        row
        for row in coordinated_rows
        if (
            row[
                "resolved_overlap"
            ]
            or len(
                row[
                    "targets"
                ]
            )
            != 1
        )
    ]

    this_failures = [
        row
        for row in this_rows
        if (
            not row[
                "has_resolved"
            ]
            or row[
                "has_external_target"
            ]
        )
    ]

    that_distribution = Counter(
        row[
            "targets"
        ][
            0
        ]
        for row in that_rows
        if len(
            row[
                "targets"
            ]
        )
        == 1
    )

    coordinated_distribution = Counter(
        row[
            "targets"
        ][
            0
        ]
        for row in coordinated_rows
        if len(
            row[
                "targets"
            ]
        )
        == 1
    )

    article_520_that = [
        row
        for row in that_rows
        if row[
            "source_article"
        ]
        == "520"
    ]

    article_520_split_ok = (
        len(
            article_520_that
        )
        == 8
        and all(
            row[
                "targets"
            ]
            == (
                "32013R0575",
            )
            and any(
                occurrence.effective_scope_celex
                == "32012R0648"
                for occurrence in row[
                    "occurrences"
                ]
            )
            for row in article_520_that
        )
    )

    status_counts = Counter(
        occurrence.resolution_status
        for occurrence in all_occurrences
    )

    print()
    print("=" * 120)
    print("1. GLOBAL")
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
        "Occurrences:",
        len(
            all_occurrences
        ),
    )

    print(
        "Status counts:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. 'OF THAT ...'")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            that_rows
        ),
    )

    print(
        "Failures:",
        len(
            that_failures
        ),
    )

    print(
        "Target distribution:",
        dict(
            sorted(
                that_distribution.items()
            )
        ),
    )

    print(
        "Article 520 candidates:",
        len(
            article_520_that
        ),
    )

    print(
        "Article 520 EMIR-scope / CRR-target split:",
        article_520_split_ok,
    )

    print()
    print("=" * 120)
    print("3. COORDINATED")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            coordinated_rows
        ),
    )

    print(
        "Failures:",
        len(
            coordinated_failures
        ),
    )

    print(
        "Target distribution:",
        dict(
            sorted(
                coordinated_distribution.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("4. 'OF THIS REGULATION'")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            this_rows
        ),
    )

    print(
        "Failures:",
        len(
            this_failures
        ),
    )

    checks = {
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

        "occurrences_4857":
            len(
                all_occurrences
            )
            == 4857,

        "status_distribution_exact":
            status_counts
            == Counter(
                {
                    legal_addresses.EXTERNAL_ACT:
                        476,
                    legal_addresses.RESOLVED:
                        4368,
                    legal_addresses.UNRESOLVED:
                        13,
                }
            ),

        "that_candidates_37":
            len(
                that_rows
            )
            == 37,

        "that_failures_0":
            not that_failures,

        "that_distribution_exact":
            that_distribution
            == Counter(
                {
                    "32009L0138": 8,
                    "32010R1093": 2,
                    "32012R0648": 7,
                    "32013L0036": 3,
                    "32013R0575": 8,
                    "32014L0059": 4,
                    "32014R0909": 2,
                    "32019L2162": 3,
                }
            ),

        "article_520_scope_target_split":
            article_520_split_ok,

        "coordinated_candidates_8":
            len(
                coordinated_rows
            )
            == 8,

        "coordinated_failures_0":
            not coordinated_failures,

        "coordinated_distribution_exact":
            coordinated_distribution
            == Counter(
                {
                    "32006L0048": 1,
                    "32009R1060": 1,
                    "32013L0036": 1,
                    "32014L0059": 3,
                    "32014R0909": 2,
                }
            ),

        "this_regulation_candidates_90":
            len(
                this_rows
            )
            == 90,

        "this_regulation_failures_0":
            not this_failures,
    }

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    if that_failures:
        print(
            "That failures:",
            [
                {
                    "article":
                        row[
                            "source_article"
                        ],
                    "matched_text":
                        row[
                            "matched_text"
                        ],
                    "targets":
                        row[
                            "targets"
                        ],
                    "resolved_overlap":
                        row[
                            "resolved_overlap"
                        ],
                    "occurrences":
                        [
                            occurrence.as_dict()
                            for occurrence in row[
                                "occurrences"
                            ]
                        ],
                }
                for row in that_failures[
                    :20
                ]
            ],
        )

    if coordinated_failures:
        print(
            "Coordinated failures:",
            [
                {
                    "article":
                        row[
                            "source_article"
                        ],
                    "matched_text":
                        row[
                            "matched_text"
                        ],
                    "targets":
                        row[
                            "targets"
                        ],
                    "resolved_overlap":
                        row[
                            "resolved_overlap"
                        ],
                    "occurrences":
                        [
                            occurrence.as_dict()
                            for occurrence in row[
                                "occurrences"
                            ]
                        ],
                }
                for row in coordinated_failures[
                    :20
                ]
            ],
        )

    overall = all(
        checks.values()
    )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)

    print(
        "Overall:",
        "GREEN"
        if overall
        else "RED",
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
