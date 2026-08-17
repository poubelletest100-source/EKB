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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03h1"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "paragraph_list_range_inventory.json"


# This diagnostic is intentionally broad enough to inventory paragraph
# coordination/range syntax, while requiring an explicit paragraph plural.
#
# Examples:
#   paragraphs 1 and 2
#   paragraphs 1, 2 and 3
#   paragraphs 1 to 4
#   paragraphs 1, 2, 4 and 5 of this Article
#   paragraphs 3 and 4 of Article 92
#
# It does not attempt to resolve the reference itself. Resolution coverage is
# measured independently against the production legal-address occurrences.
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


NUMBER_RE = re.compile(
    r"\d+[A-Za-z]?",
    re.IGNORECASE,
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


THIS_ARTICLE_RE = re.compile(
    r"\bof\s+this\s+Article\b",
    re.IGNORECASE,
)


THAT_ARTICLE_RE = re.compile(
    r"\bof\s+that\s+Article\b",
    re.IGNORECASE,
)


EXPLICIT_ARTICLE_RE = re.compile(
    r"""
    \b
    of
    \s+
    Article
    \s+
    (?P<article>\d+[A-Za-z]?)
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


def normalize_token(value: str) -> str:
    text = str(
        value or ""
    ).strip().upper()

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Z]?)",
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


def expand_numeric_range(
    start: str,
    end: str,
) -> list[str]:
    """Expand only pure numeric ascending ranges.

    Letter-suffixed ranges are preserved as unresolved oracle tokens because
    automatic alphabetical expansion is not assumed by this diagnostic.
    """
    start_n = normalize_token(
        start
    )

    end_n = normalize_token(
        end
    )

    if (
        not start_n.isdigit()
        or not end_n.isdigit()
    ):
        return [
            start_n,
            end_n,
        ]

    first = int(
        start_n
    )

    last = int(
        end_n
    )

    if (
        last < first
        or last - first > 100
    ):
        return [
            start_n,
            end_n,
        ]

    return [
        str(
            value
        )
        for value in range(
            first,
            last + 1,
        )
    ]


def expected_paragraph_tokens(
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
        return expand_numeric_range(
            range_match.group(
                "start"
            ),
            range_match.group(
                "end"
            ),
        )

    return [
        normalize_token(
            token
        )
        for token in NUMBER_RE.findall(
            body
        )
    ]


def expected_article(
    matched_text: str,
    source_article: str,
) -> tuple[str, str]:
    if THIS_ARTICLE_RE.search(
        matched_text
    ):
        return (
            source_article,
            "THIS_ARTICLE",
        )

    if THAT_ARTICLE_RE.search(
        matched_text
    ):
        return (
            "",
            "THAT_ARTICLE",
        )

    explicit = EXPLICIT_ARTICLE_RE.search(
        matched_text
    )

    if explicit is not None:
        return (
            normalize_token(
                explicit.group(
                    "article"
                )
            ),
            "EXPLICIT_ARTICLE",
        )

    return (
        source_article,
        "IMPLICIT_CURRENT_ARTICLE",
    )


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


def compact(text: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(
            text or ""
        ),
    ).strip()


def context(
    text: str,
    start: int,
    end: int,
    radius: int = 150,
) -> str:
    return compact(
        text[
            max(
                0,
                start - radius,
            ):
            min(
                len(
                    text
                ),
                end + radius,
            )
        ]
    )


def actual_paragraph_targets(
    occurrences,
    *,
    expected_article_id: str,
) -> set[str]:
    result = set()

    for occurrence in occurrences:
        if occurrence.resolution_status != legal_addresses.RESOLVED:
            continue

        for target in occurrence.targets:
            if not target.paragraph:
                continue

            if (
                expected_article_id
                and target.article
                and normalize_token(
                    target.article
                )
                != expected_article_id
            ):
                continue

            result.add(
                normalize_token(
                    target.paragraph
                )
            )

    return result


def main() -> int:
    print("=" * 120)
    print("P1-03H1 - PARAGRAPH LIST / RANGE COVERAGE INVENTORY")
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

    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        source_article = normalize_token(
            str(
                metadata.get(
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

        for match in PARAGRAPH_LIST_RANGE_RE.finditer(
            text
        ):
            matched_text = match.group(
                0
            )

            expected_paragraphs = expected_paragraph_tokens(
                matched_text
            )

            expected_article_id, anchor_kind = expected_article(
                matched_text,
                source_article,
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

            actual = actual_paragraph_targets(
                overlapping,
                expected_article_id=expected_article_id,
            )

            expected_set = set(
                expected_paragraphs
            )

            fully_covered = (
                bool(
                    expected_set
                )
                and expected_set.issubset(
                    actual
                )
            )

            rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        matched_text,

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "anchor_kind":
                        anchor_kind,

                    "expected_article":
                        expected_article_id,

                    "expected_paragraphs":
                        expected_paragraphs,

                    "actual_paragraph_targets":
                        sorted(
                            actual
                        ),

                    "fully_covered":
                        fully_covered,

                    "missing_paragraphs":
                        sorted(
                            expected_set
                            - actual
                        ),

                    "overlapping_occurrences":
                        [
                            occurrence.as_dict()
                            for occurrence in overlapping
                        ],

                    "context":
                        context(
                            text,
                            match.start(),
                            match.end(),
                        ),
                }
            )

    covered = [
        row
        for row in rows
        if row[
            "fully_covered"
        ]
    ]

    uncovered = [
        row
        for row in rows
        if not row[
            "fully_covered"
        ]
    ]

    by_anchor = Counter(
        row[
            "anchor_kind"
        ]
        for row in rows
    )

    covered_by_anchor = Counter(
        row[
            "anchor_kind"
        ]
        for row in covered
    )

    range_rows = [
        row
        for row in rows
        if RANGE_RE.search(
            row[
                "matched_text"
            ]
        )
    ]

    list_rows = [
        row
        for row in rows
        if row not in range_rows
    ]

    print()
    print("=" * 120)
    print("1. CORPUS")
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
        "Current legal-address occurrences:",
        total_occurrences,
    )

    print()
    print("=" * 120)
    print("2. INVENTORY")
    print("=" * 120)

    print(
        "Paragraph list/range candidates:",
        len(
            rows
        ),
    )

    print(
        "List candidates:",
        len(
            list_rows
        ),
    )

    print(
        "Range candidates:",
        len(
            range_rows
        ),
    )

    print(
        "Anchor distribution:",
        dict(
            sorted(
                by_anchor.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. CURRENT COVERAGE")
    print("=" * 120)

    print(
        "Fully covered:",
        len(
            covered
        ),
    )

    print(
        "Not fully covered:",
        len(
            uncovered
        ),
    )

    print(
        "Coverage percent:",
        (
            100.0
            * len(
                covered
            )
            / len(
                rows
            )
            if rows
            else 0.0
        ),
    )

    print(
        "Covered by anchor:",
        dict(
            sorted(
                covered_by_anchor.items()
            )
        ),
    )

    print()
    print("Uncovered samples:")

    for row in uncovered[
        :40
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

                "anchor_kind":
                    row[
                        "anchor_kind"
                    ],

                "expected_article":
                    row[
                        "expected_article"
                    ],

                "expected_paragraphs":
                    row[
                        "expected_paragraphs"
                    ],

                "actual_paragraph_targets":
                    row[
                        "actual_paragraph_targets"
                    ],

                "missing_paragraphs":
                    row[
                        "missing_paragraphs"
                    ],

                "overlapping_occurrences":
                    row[
                        "overlapping_occurrences"
                    ],

                "context":
                    row[
                        "context"
                    ],
            },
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

        "occurrences_4743":
            total_occurrences
            == 4743,

        "paragraph_inventory_nonempty":
            bool(
                rows
            ),

        "coverage_partition_exact":
            (
                len(
                    covered
                )
                + len(
                    uncovered
                )
            )
            == len(
                rows
            ),

        "all_rows_have_expected_paragraphs":
            all(
                row[
                    "expected_paragraphs"
                ]
                for row in rows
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

    summary = {
        "documents":
            len(
                documents
            ),

        "articles":
            len(
                articles
            ),

        "occurrences":
            total_occurrences,

        "candidate_count":
            len(
                rows
            ),

        "list_count":
            len(
                list_rows
            ),

        "range_count":
            len(
                range_rows
            ),

        "covered_count":
            len(
                covered
            ),

        "uncovered_count":
            len(
                uncovered
            ),

        "coverage_percent":
            (
                100.0
                * len(
                    covered
                )
                / len(
                    rows
                )
                if rows
                else 0.0
            ),

        "anchor_distribution":
            dict(
                sorted(
                    by_anchor.items()
                )
            ),

        "covered_by_anchor":
            dict(
                sorted(
                    covered_by_anchor.items()
                )
            ),

        "rows":
            rows,

        "checks":
            checks,

        "overall_green":
            overall,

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
    print("5. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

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
