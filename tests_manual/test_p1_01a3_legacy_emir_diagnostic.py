from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.xml_parser as xml_parser
from modules.legal_references import extract_reference_occurrences


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

TARGET_CELEX = "32012R0648"


LEGACY_DIRECTIVE_RE = re.compile(
    r"""
    \b
    Directive
    \s+
    (?P<year2>\d{2})
    \s*/\s*
    (?P<number>\d{1,4})
    \s*/\s*
    (?P<jurisdiction>EEC|EC|EU)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


def parse_current_crr_documents() -> list[dict]:
    """Parse the frozen CRR using the current corrected production parser."""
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


def context_window(
    text: str,
    start: int,
    end: int,
    radius: int = 90,
) -> str:
    """Return a compact single-line context around one match."""
    left = max(
        0,
        start - radius,
    )

    right = min(
        len(text),
        end + radius,
    )

    return (
        text[
            left:right
        ]
        .replace(
            "\r",
            " ",
        )
        .replace(
            "\n",
            " ",
        )
    )


def main() -> int:
    print("=" * 120)
    print("P1-01A3 - DIAGNOSTIC: LEGACY DIRECTIVES AND EMIR +1 OCCURRENCE")
    print("=" * 120)

    if not CRR_XML.exists():
        print(
            f"ERROR: CRR XML not found: {CRR_XML}"
        )
        return 2

    documents = parse_current_crr_documents()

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
        not in {
            "preamble",
            "annex",
        }
    ]

    print()
    print("Article documents:", len(articles))

    print()
    print("=" * 120)
    print("1. ALL CURRENT ENGINE OCCURRENCES FOR 32012R0648")
    print("=" * 120)

    emir_rows = []

    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        article = str(
            metadata.get(
                "Article_number",
                "",
            )
        )

        title = str(
            metadata.get(
                "Article_Title",
                "",
            )
        )

        source_celex = str(
            metadata.get(
                "celex",
                "32013R0575",
            )
        )

        text = str(
            document.get(
                "text",
                "",
            )
        )

        first_line_end = text.find(
            "\n"
        )

        if first_line_end < 0:
            first_line_end = len(
                text
            )

        occurrences = extract_reference_occurrences(
            text,
            source_celex=source_celex,
            source_article=article,
        )

        for occurrence in occurrences:
            if occurrence.target_celex != TARGET_CELEX:
                continue

            in_heading_line = (
                occurrence.char_start
                < first_line_end
            )

            emir_rows.append(
                {
                    "article":
                        article,

                    "article_title":
                        title,

                    "matched_text":
                        occurrence.matched_text,

                    "char_start":
                        occurrence.char_start,

                    "char_end":
                        occurrence.char_end,

                    "pattern":
                        occurrence.detection_pattern,

                    "in_heading_line":
                        in_heading_line,

                    "context":
                        context_window(
                            text,
                            occurrence.char_start,
                            occurrence.char_end,
                        ),
                }
            )

    emir_rows.sort(
        key=lambda row: (
            row[
                "article"
            ],
            row[
                "char_start"
            ],
        )
    )

    for index, row in enumerate(
        emir_rows,
        start=1,
    ):
        print(
            f"{index:02d}"
            f" | article={row['article']}"
            f" | heading={row['in_heading_line']}"
            f" | span={row['char_start']}:{row['char_end']}"
            f" | pattern={row['pattern']}"
        )

        print(
            "   match  :",
            row[
                "matched_text"
            ],
        )

        print(
            "   title  :",
            row[
                "article_title"
            ],
        )

        print(
            "   context:",
            row[
                "context"
            ],
        )

    heading_emir = [
        row
        for row in emir_rows
        if row[
            "in_heading_line"
        ]
    ]

    body_emir = [
        row
        for row in emir_rows
        if not row[
            "in_heading_line"
        ]
    ]

    print()
    print("EMIR total matches  :", len(emir_rows))
    print("EMIR heading matches:", len(heading_emir))
    print("EMIR body matches   :", len(body_emir))

    print()
    print("=" * 120)
    print("2. LEGACY TWO-DIGIT-YEAR DIRECTIVE CANDIDATES")
    print("=" * 120)

    legacy_rows = []

    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        article = str(
            metadata.get(
                "Article_number",
                "",
            )
        )

        text = str(
            document.get(
                "text",
                "",
            )
        )

        for match in LEGACY_DIRECTIVE_RE.finditer(
            text
        ):
            year2 = int(
                match.group(
                    "year2"
                )
            )

            number = int(
                match.group(
                    "number"
                )
            )

            # EU legacy two-digit-year citations in the audited CRR are
            # twentieth-century acts. This diagnostic does not yet change
            # production resolution policy.
            year4 = (
                1900 + year2
            )

            celex = (
                f"3"
                f"{year4:04d}"
                f"L"
                f"{number:04d}"
            )

            legacy_rows.append(
                {
                    "article":
                        article,

                    "matched_text":
                        match.group(0),

                    "year2":
                        year2,

                    "year4":
                        year4,

                    "number":
                        number,

                    "celex":
                        celex,

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "context":
                        context_window(
                            text,
                            match.start(),
                            match.end(),
                        ),
                }
            )

    legacy_counts = Counter(
        row[
            "celex"
        ]
        for row in legacy_rows
    )

    print(
        "Legacy candidate occurrences:",
        len(
            legacy_rows
        ),
    )

    print(
        "Legacy distinct targets:",
        len(
            legacy_counts
        ),
    )

    print()
    print("Counts by CELEX:")

    for celex, count in sorted(
        legacy_counts.items()
    ):
        print(
            f"  {celex}: {count}"
        )

    print()
    print("Detailed rows:")

    for index, row in enumerate(
        legacy_rows,
        start=1,
    ):
        print(
            f"{index:02d}"
            f" | article={row['article']}"
            f" | {row['matched_text']}"
            f" -> {row['celex']}"
            f" | span={row['char_start']}:{row['char_end']}"
        )

        print(
            "   context:",
            row[
                "context"
            ],
        )

    print()
    print("=" * 120)
    print("3. DIAGNOSTIC ASSERTIONS")
    print("=" * 120)

    expected_legacy_counts = {
        "31983L0349":
            1,

        "31986L0635":
            12,

        "31994L0019":
            6,

        "31998L0026":
            2,
    }

    checks = {
        "emir_engine_total_39":
            len(
                emir_rows
            )
            == 39,

        "emir_exactly_one_heading_match":
            len(
                heading_emir
            )
            == 1,

        "emir_body_matches_38":
            len(
                body_emir
            )
            == 38,

        "emir_heading_match_is_article_520":
            (
                len(
                    heading_emir
                )
                == 1
                and heading_emir[
                    0
                ][
                    "article"
                ]
                == "520"
            ),

        "legacy_occurrences_21":
            len(
                legacy_rows
            )
            == 21,

        "legacy_targets_exact":
            dict(
                sorted(
                    legacy_counts.items()
                )
            )
            == expected_legacy_counts,
    }

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    print()
    print("=" * 120)
    print("4. INTERPRETATION")
    print("=" * 120)

    if checks[
        "emir_exactly_one_heading_match"
    ] and checks[
        "emir_body_matches_38"
    ]:
        print(
            "The +1 EMIR occurrence is explained by a Stage3 Article heading."
        )
        print(
            "It is not a regex duplicate and should be classified explicitly "
            "as TITLE provenance instead of being silently removed."
        )
    else:
        print(
            "The +1 EMIR occurrence is not fully explained by the Article "
            "heading hypothesis. Further diagnosis is required."
        )

    if checks[
        "legacy_targets_exact"
    ]:
        print(
            "The 21 missing occurrences are fully explained by four "
            "two-digit-year legacy Directives."
        )
    else:
        print(
            "Legacy two-digit-year candidates do not exactly explain the "
            "missing reference inventory."
        )

    print()
    print(
        "Overall diagnostic:",
        "GREEN"
        if overall
        else "RED",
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
