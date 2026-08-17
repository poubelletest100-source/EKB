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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03i1"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "subparagraph_inventory.json"
CSV_PATH = OUT_DIR / "subparagraph_inventory.csv"


ORDINAL = (
    r"first|second|third|fourth|fifth|sixth|seventh|"
    r"eighth|ninth|tenth|eleventh|twelfth|last|penultimate"
)

SUBPARAGRAPH_LEXEME_RE = re.compile(
    r"\bsubparagraphs?\b",
    re.IGNORECASE,
)

ORDINAL_BEFORE_RE = re.compile(
    rf"""
    (?P<prefix>
        (?:
            the
            \s+
        )?
        (?P<ordinal>{ORDINAL})
        (?:
            \s*
            (?:
                ,
                |
                and
                |
                or
            )
            \s*
            (?P<ordinal2>{ORDINAL})
        )?
        \s+
    )
    $
    """,
    re.IGNORECASE | re.VERBOSE,
)

OF_PARAGRAPH_AFTER_RE = re.compile(
    r"""
    ^
    \s+
    of
    \s+
    paragraph
    \s+
    (?P<paragraph>\d+[A-Za-z]?)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

OF_THIS_PARAGRAPH_AFTER_RE = re.compile(
    r"^\s+of\s+this\s+paragraph\b",
    re.IGNORECASE,
)

OF_THAT_PARAGRAPH_AFTER_RE = re.compile(
    r"^\s+of\s+that\s+paragraph\b",
    re.IGNORECASE,
)

OF_ARTICLE_AFTER_RE = re.compile(
    r"""
    ^
    \s+
    of
    \s+
    Article
    \s+
    (?P<article>\d+[A-Za-z]?)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

OF_THIS_ARTICLE_AFTER_RE = re.compile(
    r"^\s+of\s+this\s+Article\b",
    re.IGNORECASE,
)

OF_THAT_ARTICLE_AFTER_RE = re.compile(
    r"^\s+of\s+that\s+Article\b",
    re.IGNORECASE,
)

DEICTIC_BEFORE_RE = re.compile(
    r"""
    (?P<prefix>
        (?:
            the
            |
            this
            |
            that
            |
            previous
            |
            preceding
            |
            following
            |
            above
            |
            below
        )
        \s+
    )
    $
    """,
    re.IGNORECASE | re.VERBOSE,
)

POINT_OF_ORDINAL_SUBPARAGRAPH_RE = re.compile(
    rf"""
    \b
    point
    \s*
    \(
        (?P<point>[A-Za-z0-9ivxlcdm]+)
    \)
    \s+
    of
    \s+
    (?:
        the
        \s+
    )?
    (?P<ordinal>{ORDINAL})
    \s+
    subparagraph
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

SENTENCE_OF_ORDINAL_SUBPARAGRAPH_RE = re.compile(
    rf"""
    \b
    (?P<sentence>{ORDINAL})
    \s+
    sentence
    \s+
    of
    \s+
    (?:
        the
        \s+
    )?
    (?P<ordinal>{ORDINAL})
    \s+
    subparagraph
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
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


def compact(text: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(text or ""),
    ).strip()


def context(
    text: str,
    start: int,
    end: int,
    radius: int = 180,
) -> str:
    return compact(
        text[
            max(0, start - radius):
            min(len(text), end + radius)
        ]
    )


def overlaps(
    occurrence,
    start: int,
    end: int,
) -> bool:
    return not (
        occurrence.char_end <= start
        or end <= occurrence.char_start
    )


def classify_mention(
    text: str,
    match: re.Match[str],
) -> dict:
    before = text[
        max(0, match.start() - 120):
        match.start()
    ]

    after = text[
        match.end():
        min(len(text), match.end() + 160)
    ]

    ordinal_match = ORDINAL_BEFORE_RE.search(
        before
    )

    deictic_match = DEICTIC_BEFORE_RE.search(
        before
    )

    ordinal = (
        ordinal_match.group("ordinal").upper()
        if ordinal_match is not None
        else ""
    )

    ordinal2 = (
        ordinal_match.group("ordinal2").upper()
        if (
            ordinal_match is not None
            and ordinal_match.group("ordinal2")
        )
        else ""
    )

    if ordinal_match is not None:
        anchored = OF_PARAGRAPH_AFTER_RE.match(
            after
        )

        if anchored is not None:
            return {
                "classification":
                    "ORDINAL_OF_PARAGRAPH",

                "ordinal":
                    ordinal,

                "ordinal2":
                    ordinal2,

                "anchor_paragraph":
                    anchored.group(
                        "paragraph"
                    ).upper(),

                "anchor_article":
                    "",
            }

        if OF_THIS_PARAGRAPH_AFTER_RE.match(
            after
        ):
            return {
                "classification":
                    "ORDINAL_OF_THIS_PARAGRAPH",

                "ordinal":
                    ordinal,

                "ordinal2":
                    ordinal2,

                "anchor_paragraph":
                    "",

                "anchor_article":
                    "",
            }

        if OF_THAT_PARAGRAPH_AFTER_RE.match(
            after
        ):
            return {
                "classification":
                    "ORDINAL_OF_THAT_PARAGRAPH",

                "ordinal":
                    ordinal,

                "ordinal2":
                    ordinal2,

                "anchor_paragraph":
                    "",

                "anchor_article":
                    "",
            }

        article_match = OF_ARTICLE_AFTER_RE.match(
            after
        )

        if article_match is not None:
            return {
                "classification":
                    "ORDINAL_OF_ARTICLE",

                "ordinal":
                    ordinal,

                "ordinal2":
                    ordinal2,

                "anchor_paragraph":
                    "",

                "anchor_article":
                    normalize_article(
                        article_match.group(
                            "article"
                        )
                    ),
            }

        if OF_THIS_ARTICLE_AFTER_RE.match(
            after
        ):
            return {
                "classification":
                    "ORDINAL_OF_THIS_ARTICLE",

                "ordinal":
                    ordinal,

                "ordinal2":
                    ordinal2,

                "anchor_paragraph":
                    "",

                "anchor_article":
                    "",
            }

        if OF_THAT_ARTICLE_AFTER_RE.match(
            after
        ):
            return {
                "classification":
                    "ORDINAL_OF_THAT_ARTICLE",

                "ordinal":
                    ordinal,

                "ordinal2":
                    ordinal2,

                "anchor_paragraph":
                    "",

                "anchor_article":
                    "",
            }

        return {
            "classification":
                "ORDINAL_UNQUALIFIED",

            "ordinal":
                ordinal,

            "ordinal2":
                ordinal2,

            "anchor_paragraph":
                "",

            "anchor_article":
                "",
        }

    if deictic_match is not None:
        token = compact(
            deictic_match.group(
                "prefix"
            )
        ).upper()

        return {
            "classification":
                f"DEICTIC_{token.replace(' ', '_')}",

            "ordinal":
                "",

            "ordinal2":
                "",

            "anchor_paragraph":
                "",

            "anchor_article":
                "",
        }

    if match.group(0).casefold() == "subparagraphs":
        return {
            "classification":
                "PLURAL_GENERIC",

            "ordinal":
                "",

            "ordinal2":
                "",

            "anchor_paragraph":
                "",

            "anchor_article":
                "",
        }

    return {
        "classification":
            "GENERIC",

        "ordinal":
            "",

        "ordinal2":
            "",

        "anchor_paragraph":
            "",

        "anchor_article":
            "",
    }


def main() -> int:
    print("=" * 120)
    print("P1-03I1 - SUBPARAGRAPH REFERENCE INVENTORY")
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

    point_of_ordinal_subparagraph = []
    sentence_of_ordinal_subparagraph = []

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

        for match in SUBPARAGRAPH_LEXEME_RE.finditer(
            text
        ):
            classification = classify_mention(
                text,
                match,
            )

            overlapping = [
                occurrence.as_dict()
                for occurrence in occurrences
                if overlaps(
                    occurrence,
                    match.start(),
                    match.end(),
                )
            ]

            rows.append(
                {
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

                    **classification,

                    "overlapping_occurrence_count":
                        len(
                            overlapping
                        ),

                    "overlapping_occurrences":
                        overlapping,

                    "context":
                        context(
                            text,
                            match.start(),
                            match.end(),
                        ),
                }
            )

        for match in POINT_OF_ORDINAL_SUBPARAGRAPH_RE.finditer(
            text
        ):
            point_of_ordinal_subparagraph.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "point":
                        match.group(
                            "point"
                        ),

                    "ordinal":
                        match.group(
                            "ordinal"
                        ).upper(),

                    "context":
                        context(
                            text,
                            match.start(),
                            match.end(),
                        ),
                }
            )

        for match in SENTENCE_OF_ORDINAL_SUBPARAGRAPH_RE.finditer(
            text
        ):
            sentence_of_ordinal_subparagraph.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "sentence":
                        match.group(
                            "sentence"
                        ).upper(),

                    "ordinal":
                        match.group(
                            "ordinal"
                        ).upper(),

                    "context":
                        context(
                            text,
                            match.start(),
                            match.end(),
                        ),
                }
            )

    classification_counts = Counter(
        row[
            "classification"
        ]
        for row in rows
    )

    source_article_count = len(
        {
            row[
                "source_article"
            ]
            for row in rows
        }
    )

    overlapped_rows = [
        row
        for row in rows
        if row[
            "overlapping_occurrence_count"
        ]
        > 0
    ]

    no_overlap_rows = [
        row
        for row in rows
        if row[
            "overlapping_occurrence_count"
        ]
        == 0
    ]

    ordinal_rows = [
        row
        for row in rows
        if row[
            "classification"
        ].startswith(
            "ORDINAL_"
        )
    ]

    deictic_rows = [
        row
        for row in rows
        if row[
            "classification"
        ].startswith(
            "DEICTIC_"
        )
    ]

    generic_rows = [
        row
        for row in rows
        if row[
            "classification"
        ]
        in {
            "GENERIC",
            "PLURAL_GENERIC",
        }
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
        "Legal-address occurrences:",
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
    print("2. LEXICAL INVENTORY")
    print("=" * 120)

    print(
        "Subparagraph lexeme mentions:",
        len(
            rows
        ),
    )

    print(
        "Source Articles containing mentions:",
        source_article_count,
    )

    print(
        "Classification counts:",
        dict(
            sorted(
                classification_counts.items()
            )
        ),
    )

    print(
        "Ordinal mentions:",
        len(
            ordinal_rows
        ),
    )

    print(
        "Deictic mentions:",
        len(
            deictic_rows
        ),
    )

    print(
        "Generic/plural-generic mentions:",
        len(
            generic_rows
        ),
    )

    print()
    print("=" * 120)
    print("3. CURRENT PRODUCTION OVERLAP")
    print("=" * 120)

    print(
        "Mentions overlapping >=1 current occurrence:",
        len(
            overlapped_rows
        ),
    )

    print(
        "Mentions with no current occurrence overlap:",
        len(
            no_overlap_rows
        ),
    )

    print()
    print("=" * 120)
    print("4. LOWER-LEVEL COMPOSITES")
    print("=" * 120)

    print(
        "point (...) of ordinal subparagraph:",
        len(
            point_of_ordinal_subparagraph
        ),
    )

    print(
        "ordinal sentence of ordinal subparagraph:",
        len(
            sentence_of_ordinal_subparagraph
        ),
    )

    print()
    print("=" * 120)
    print("5. REPRESENTATIVE SAMPLES BY CLASSIFICATION")
    print("=" * 120)

    for classification in sorted(
        classification_counts
    ):
        print()
        print(
            f"[{classification}] count={classification_counts[classification]}"
        )

        samples = [
            row
            for row in rows
            if row[
                "classification"
            ]
            == classification
        ][
            :8
        ]

        for row in samples:
            print(
                {
                    "source_article":
                        row[
                            "source_article"
                        ],

                    "matched_text":
                        row[
                            "matched_text"
                        ],

                    "ordinal":
                        row[
                            "ordinal"
                        ],

                    "ordinal2":
                        row[
                            "ordinal2"
                        ],

                    "anchor_paragraph":
                        row[
                            "anchor_paragraph"
                        ],

                    "anchor_article":
                        row[
                            "anchor_article"
                        ],

                    "overlap_count":
                        row[
                            "overlapping_occurrence_count"
                        ],

                    "context":
                        row[
                            "context"
                        ],
                }
            )

    print()
    print("=" * 120)
    print("6. LOWER-LEVEL COMPOSITE SAMPLES")
    print("=" * 120)

    print(
        "Point/subparagraph samples:"
    )

    for row in point_of_ordinal_subparagraph[
        :15
    ]:
        print(
            row
        )

    print()
    print(
        "Sentence/subparagraph samples:"
    )

    for row in sentence_of_ordinal_subparagraph[
        :15
    ]:
        print(
            row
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

        "subparagraph_inventory_nonempty":
            bool(
                rows
            ),

        "classification_partition_exact":
            sum(
                classification_counts.values()
            )
            == len(
                rows
            ),

        "overlap_partition_exact":
            (
                len(
                    overlapped_rows
                )
                + len(
                    no_overlap_rows
                )
            )
            == len(
                rows
            ),
    }

    print()
    print("=" * 120)
    print("7. ASSERTIONS")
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

        "legal_address_occurrences":
            total_occurrences,

        "status_counts":
            dict(
                sorted(
                    status_counts.items()
                )
            ),

        "subparagraph_mentions":
            len(
                rows
            ),

        "source_articles_with_mentions":
            source_article_count,

        "classification_counts":
            dict(
                sorted(
                    classification_counts.items()
                )
            ),

        "ordinal_mentions":
            len(
                ordinal_rows
            ),

        "deictic_mentions":
            len(
                deictic_rows
            ),

        "generic_mentions":
            len(
                generic_rows
            ),

        "mentions_with_occurrence_overlap":
            len(
                overlapped_rows
            ),

        "mentions_without_occurrence_overlap":
            len(
                no_overlap_rows
            ),

        "point_of_ordinal_subparagraph":
            point_of_ordinal_subparagraph,

        "sentence_of_ordinal_subparagraph":
            sentence_of_ordinal_subparagraph,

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

    csv_lines = [
        "source_article,classification,matched_text,char_start,char_end,"
        "ordinal,ordinal2,anchor_paragraph,anchor_article,"
        "overlapping_occurrence_count,context"
    ]

    def csv_escape(value) -> str:
        text = str(
            value if value is not None else ""
        ).replace(
            '"',
            '""',
        )

        return f'"{text}"'

    for row in rows:
        csv_lines.append(
            ",".join(
                [
                    csv_escape(
                        row[
                            "source_article"
                        ]
                    ),
                    csv_escape(
                        row[
                            "classification"
                        ]
                    ),
                    csv_escape(
                        row[
                            "matched_text"
                        ]
                    ),
                    str(
                        row[
                            "char_start"
                        ]
                    ),
                    str(
                        row[
                            "char_end"
                        ]
                    ),
                    csv_escape(
                        row[
                            "ordinal"
                        ]
                    ),
                    csv_escape(
                        row[
                            "ordinal2"
                        ]
                    ),
                    csv_escape(
                        row[
                            "anchor_paragraph"
                        ]
                    ),
                    csv_escape(
                        row[
                            "anchor_article"
                        ]
                    ),
                    str(
                        row[
                            "overlapping_occurrence_count"
                        ]
                    ),
                    csv_escape(
                        row[
                            "context"
                        ]
                    ),
                ]
            )
        )

    CSV_PATH.write_text(
        "\n".join(
            csv_lines
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("8. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Inventory CSV:",
        CSV_PATH,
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
