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


PARAGRAPH_RE = re.compile(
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
            )
            \s*
            \d+[A-Za-z]?
        )+
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

RANGE_RE = re.compile(
    r"(?P<start>\d+)\s+to\s+(?P<end>\d+)",
    re.IGNORECASE,
)

TOKEN_RE = re.compile(
    r"\d+[A-Za-z]?",
    re.IGNORECASE,
)

IMMEDIATE_OF_RE = re.compile(
    r"^\s+of\b",
    re.IGNORECASE,
)


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group(1)))
        + match.group(2)
    )


def normalize_paragraph(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group(1)))
        + match.group(2)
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


def expected_paragraphs(
    body: str,
) -> list[str]:
    range_match = RANGE_RE.fullmatch(
        body.strip()
    )

    if range_match is not None:
        first = int(
            range_match.group(
                "start"
            )
        )

        last = int(
            range_match.group(
                "end"
            )
        )

        return [
            str(value)
            for value in range(
                first,
                last + 1,
            )
        ]

    return [
        normalize_paragraph(
            token
        )
        for token in TOKEN_RE.findall(
            body
        )
    ]


def target_pairs(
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


def main() -> int:
    print("=" * 120)
    print("P1-03H4A2 - CORRECTED IMPLICIT SAME-ARTICLE PARAGRAPH PRODUCTION CONTRACT")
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

    total_occurrences = 0
    status_counts = Counter()

    implicit_rows = []
    excluded_rows = []
    failures = []

    this_article_occurrences = []
    that_article_occurrences = []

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

        for match in PARAGRAPH_RE.finditer(
            text
        ):
            after = text[
                match.end():
                match.end()
                + 120
            ]

            if IMMEDIATE_OF_RE.match(
                after
            ):
                excluded_rows.append(
                    {
                        "source_article":
                            source_article,

                        "matched_text":
                            match.group(
                                0
                            ),

                        "following_text":
                            after[:80],
                    }
                )
                continue

            expected = {
                (
                    source_article,
                    paragraph,
                )
                for paragraph in expected_paragraphs(
                    match.group(
                        "body"
                    )
                )
            }

            exact = [
                occurrence
                for occurrence in occurrences
                if (
                    occurrence.char_start
                    == match.start()
                    and occurrence.char_end
                    == match.end()
                    and occurrence.resolution_status
                    == legal_addresses.RESOLVED
                    and occurrence.reference_kind
                    == "PARAGRAPH"
                    and occurrence.detection_pattern
                    == "paragraph_implicit_current"
                    and target_pairs(
                        occurrence
                    )
                    == expected
                )
            ]

            row = {
                "source_article":
                    source_article,

                "matched_text":
                    match.group(
                        0
                    ),

                "expected_targets":
                    sorted(
                        expected
                    ),

                "correct_occurrence_count":
                    len(
                        exact
                    ),
            }

            implicit_rows.append(
                row
            )

            if len(
                exact
            ) != 1:
                failures.append(
                    row
                )

        for occurrence in occurrences:
            if (
                occurrence.detection_pattern
                == "paragraph_this_article"
            ):
                this_article_occurrences.append(
                    occurrence.as_dict()
                )

            if (
                occurrence.detection_pattern
                == "that_article_unresolved"
            ):
                that_article_occurrences.append(
                    occurrence.as_dict()
                )

    article_114 = [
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

    article_114_has_deleted_5 = (
        len(
            article_114
        )
        == 1
        and (
            "114",
            "5",
        )
        in set(
            article_114[
                0
            ][
                "expected_targets"
            ]
        )
    )

    synthetic = (
        legal_addresses.extract_internal_reference_occurrences(
            "The requirements in paragraphs 1a, 3a and 3b shall apply.",
            source_celex="32013R0575",
            source_article="129",
        )
    )

    synthetic_ok = any(
        occurrence.resolution_status
        == legal_addresses.RESOLVED
        and occurrence.reference_kind
        == "PARAGRAPH"
        and occurrence.detection_pattern
        == "paragraph_implicit_current"
        and target_pairs(
            occurrence
        )
        == {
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
        for occurrence in synthetic
    )

    no_source = (
        legal_addresses.extract_internal_reference_occurrences(
            "The requirements in paragraphs 1 and 2 shall apply.",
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
        total_occurrences,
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
    print("2. H4 IMPLICIT CONTRACT")
    print("=" * 120)

    print(
        "Implicit candidates:",
        len(
            implicit_rows
        ),
    )

    print(
        "Failures:",
        len(
            failures
        ),
    )

    print(
        "Immediate 'of ...' exclusions observed:",
        len(
            excluded_rows
        ),
    )

    print(
        "Article 114 includes deleted paragraph 5:",
        article_114_has_deleted_5,
    )

    print(
        "Synthetic suffix list supported:",
        synthetic_ok,
    )

    print(
        "No-source RESOLVED failures:",
        len(
            no_source_resolved
        ),
    )

    if failures:
        print(
            "Failure samples:",
            failures[
                :20
            ],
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
            total_occurrences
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

        "implicit_candidates_114":
            len(
                implicit_rows
            )
            == 114,

        "all_114_resolved_exactly":
            not failures,

        "article_114_deleted_5_included":
            article_114_has_deleted_5,

        "synthetic_suffix_list_supported":
            synthetic_ok,

        "no_source_fail_closed":
            not no_source_resolved,

        "this_article_occurrences_still_present":
            len(
                this_article_occurrences
            )
            > 0,

        "that_article_occurrences_still_unresolved":
            all(
                occurrence.get(
                    "resolution_status"
                )
                == legal_addresses.UNRESOLVED
                for occurrence in that_article_occurrences
            ),
    }

    print()
    print("=" * 120)
    print("3. ASSERTIONS")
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
    print("4. RESULT")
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
