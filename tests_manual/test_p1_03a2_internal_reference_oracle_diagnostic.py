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

import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03a2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "internal_reference_oracle_diagnostic.json"


# ---------------------------------------------------------------------------
# Diagnostic patterns
# ---------------------------------------------------------------------------

ARTICLE_HEADING_RE = re.compile(
    r"""
    ^\s*
    \#{1,6}
    [ \t]+
    Article
    [ \t]+
    (?P<article>\d+[A-Za-z]*)
    \b
    """,
    re.VERBOSE,
)

# Strict legal-structure grammar used only to quantify the false positives
# created by the broad P1-03A inventory regex.
STRICT_STRUCTURE_RE = re.compile(
    r"""
    \b
    (?:
        Part
        \s+
        (?:
            One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|
            [IVXLCDM]+|\d+
        )
        |
        Title
        \s+
        (?:[IVXLCDM]+|\d+)
        |
        Chapter
        \s+
        \d+[A-Za-z]?
        |
        Section
        \s+
        (?:[A-Z]|\d+[A-Za-z]?)
        |
        Subsection
        \s+
        \d+[A-Za-z]?
        |
        Annex
        \s+
        (?:[IVXLCDM]+|[A-Z]|\d+[A-Za-z]?)
    )
    \b
    """,
    re.VERBOSE,
)

# Intentionally broad expression mirroring the P1-03A diagnostic structure
# family so the difference can be measured on the same corpus.
BROAD_STRUCTURE_RE = re.compile(
    r"""
    \b
    (?P<label>
        Part|Title|Chapter|Section|Subsection|Annex
    )
    \s+
    (?P<value>
        [A-Z0-9]+
        (?:[A-Za-z])?
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

SUBPARAGRAPH_RE = re.compile(
    r"""
    \b
    (?P<ordinal>
        first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|
        last|final
    )
    \s+
    subparagraph
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

DEICTIC_SUBPARAGRAPH_RE = re.compile(
    r"""
    \b
    the
    \s+
    (?P<ordinal>
        first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|
        last|final
    )
    \s+
    subparagraph
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


_ADDRESS_TOKEN = (
    r"\d+[A-Za-z]?"
    r"(?:\(\d+[A-Za-z]?\))?"
    r"(?:\([A-Za-z]+\))?"
    r"(?:\([ivxlcdmIVXLCDM]+\))?"
)

ARTICLE_LIST_OR_RANGE_RE = re.compile(
    rf"""
    \b
    Articles?
    \s+
    (?P<first>{_ADDRESS_TOKEN})
    (?P<continuations>
        (?:
            \s*,\s*
            |
            \s+and\s+
            |
            \s+or\s+
            |
            \s+to\s+
        )
        {_ADDRESS_TOKEN}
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
            {_ADDRESS_TOKEN}
        )*
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

_PARAGRAPH_TOKEN = r"\(?\d+[A-Za-z]?\)?"

PARAGRAPH_LIST_OR_RANGE_RE = re.compile(
    rf"""
    \b
    paragraphs?
    \s+
    {_PARAGRAPH_TOKEN}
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
        {_PARAGRAPH_TOKEN}
    )+
    """,
    re.IGNORECASE | re.VERBOSE,
)

_POINT_TOKEN = r"\([A-Za-z0-9ivxlcdmIVXLCDM]+\)"

POINT_LIST_OR_RANGE_RE = re.compile(
    rf"""
    \b
    points?
    \s+
    {_POINT_TOKEN}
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
        {_POINT_TOKEN}
    )+
    """,
    re.IGNORECASE | re.VERBOSE,
)

# A full Article/list reference followed by another act. This catches direct
# external references that a current-act resolver must not turn into CRR edges.
EXTERNAL_ARTICLE_CHAIN_RE = re.compile(
    rf"""
    \b
    Articles?
    \s+
    {_ADDRESS_TOKEN}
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
        {_ADDRESS_TOKEN}
    )*
    \s+
    of
    \s+
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Lower-level address attached to an Article that is itself explicitly attached
# to another legal act.
NESTED_EXTERNAL_ADDRESS_RE = re.compile(
    rf"""
    \b
    (?:
        point
        \s+
        {_POINT_TOKEN}
        |
        paragraph
        \s+
        {_PARAGRAPH_TOKEN}
    )
    \s+
    of
    \s+
    Article
    \s+
    {_ADDRESS_TOKEN}
    \s+
    of
    \s+
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


def parse_current_crr() -> list[dict]:
    """Parse the frozen CRR using the corrected production parser."""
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


def get_articles(
    documents: list[dict],
) -> list[dict]:
    """Return active Article documents only."""
    return [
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


def normalize_article_number(
    value: str,
) -> str:
    """Normalize Article labels for metadata-versus-heading comparison."""
    text = str(
        value or ""
    ).strip().upper()

    stripped = text.lstrip(
        "0"
    )

    return (
        stripped
        if stripped
        else "0"
    )


def compact_context(
    text: str,
    start: int,
    end: int,
    radius: int = 85,
) -> str:
    """Return compact context for diagnostic examples."""
    left = max(
        0,
        start - radius,
    )

    right = min(
        len(text),
        end + radius,
    )

    return re.sub(
        r"\s+",
        " ",
        text[
            left:right
        ],
    ).strip()


def collect_matches(
    articles: list[dict],
    regex: re.Pattern,
) -> list[dict]:
    """Collect matches with Article provenance."""
    rows = []

    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        source_article = str(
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

        for match in regex.finditer(
            text
        ):
            rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(0),

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "context":
                        compact_context(
                            text,
                            match.start(),
                            match.end(),
                        ),
                }
            )

    return rows


def main() -> int:
    print("=" * 120)
    print("P1-03A2 - INTERNAL REFERENCE INVENTORY ORACLE DIAGNOSTIC")
    print("=" * 120)

    if not CRR_XML.exists():
        print(
            f"ERROR: frozen CRR XML not found: {CRR_XML}"
        )
        return 2

    documents = parse_current_crr()
    articles = get_articles(
        documents
    )

    print()
    print("=" * 120)
    print("1. ARTICLE HEADING CONTAMINATION")
    print("=" * 120)

    heading_rows = []
    heading_mismatches = []

    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        source_article = str(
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

        match = ARTICLE_HEADING_RE.match(
            text
        )

        if match is None:
            continue

        heading_article = match.group(
            "article"
        )

        row = {
            "source_article":
                source_article,

            "heading_article":
                heading_article,

            "matched_text":
                match.group(0),
        }

        heading_rows.append(
            row
        )

        if (
            normalize_article_number(
                source_article
            )
            != normalize_article_number(
                heading_article
            )
        ):
            heading_mismatches.append(
                row
            )

    print(
        "Article headings detected:",
        len(
            heading_rows
        ),
    )

    print(
        "Heading/metadata mismatches:",
        len(
            heading_mismatches
        ),
    )

    print()
    print("Representative heading mismatches:")

    for row in heading_mismatches[
        :15
    ]:
        print(
            " ",
            row,
        )

    print()
    print("=" * 120)
    print("2. STRUCTURE-REFERENCE FALSE POSITIVES")
    print("=" * 120)

    broad_structures = collect_matches(
        articles,
        BROAD_STRUCTURE_RE,
    )

    strict_structures = collect_matches(
        articles,
        STRICT_STRUCTURE_RE,
    )

    strict_keys = {
        (
            row[
                "source_article"
            ],
            row[
                "char_start"
            ],
            row[
                "char_end"
            ],
        )
        for row in strict_structures
    }

    broad_only = [
        row
        for row in broad_structures
        if (
            row[
                "source_article"
            ],
            row[
                "char_start"
            ],
            row[
                "char_end"
            ],
        )
        not in strict_keys
    ]

    broad_only_counts = Counter(
        row[
            "matched_text"
        ]
        for row in broad_only
    )

    print(
        "Broad structure candidates:",
        len(
            broad_structures
        ),
    )

    print(
        "Strict structure candidates:",
        len(
            strict_structures
        ),
    )

    print(
        "Broad-only candidates:",
        len(
            broad_only
        ),
    )

    print()
    print("Top broad-only lexical forms:")

    for value, count in broad_only_counts.most_common(
        20
    ):
        print(
            f"  {value!r}: {count}"
        )

    print()
    print("=" * 120)
    print("3. SUBPARAGRAPH / DEICTIC OVERLAP")
    print("=" * 120)

    subparagraph_rows = collect_matches(
        articles,
        SUBPARAGRAPH_RE,
    )

    deictic_subparagraph_rows = collect_matches(
        articles,
        DEICTIC_SUBPARAGRAPH_RE,
    )

    subparagraph_by_article = {}

    for row in subparagraph_rows:
        subparagraph_by_article.setdefault(
            row[
                "source_article"
            ],
            [],
        ).append(
            row
        )

    overlap_count = 0

    for deictic in deictic_subparagraph_rows:
        for subparagraph in subparagraph_by_article.get(
            deictic[
                "source_article"
            ],
            [],
        ):
            if (
                deictic[
                    "char_start"
                ]
                <= subparagraph[
                    "char_start"
                ]
                and deictic[
                    "char_end"
                ]
                >= subparagraph[
                    "char_end"
                ]
            ):
                overlap_count += 1
                break

    print(
        "Subparagraph candidates:",
        len(
            subparagraph_rows
        ),
    )

    print(
        "Deictic 'the ... subparagraph' candidates:",
        len(
            deictic_subparagraph_rows
        ),
    )

    print(
        "Nested/overlapping candidates:",
        overlap_count,
    )

    print()
    print("=" * 120)
    print("4. LISTS AND RANGES MISSED BY SINGLE-TOKEN INVENTORY")
    print("=" * 120)

    article_lists = collect_matches(
        articles,
        ARTICLE_LIST_OR_RANGE_RE,
    )

    paragraph_lists = collect_matches(
        articles,
        PARAGRAPH_LIST_OR_RANGE_RE,
    )

    point_lists = collect_matches(
        articles,
        POINT_LIST_OR_RANGE_RE,
    )

    print(
        "Article lists/ranges:",
        len(
            article_lists
        ),
    )

    print(
        "Paragraph lists/ranges:",
        len(
            paragraph_lists
        ),
    )

    print(
        "Point lists/ranges:",
        len(
            point_lists
        ),
    )

    for label, rows in (
        (
            "ARTICLE",
            article_lists,
        ),
        (
            "PARAGRAPH",
            paragraph_lists,
        ),
        (
            "POINT",
            point_lists,
        ),
    ):
        print()
        print(
            f"{label} samples:"
        )

        for row in rows[
            :8
        ]:
            print(
                f"  Article {row['source_article']}"
                f" | {row['matched_text']!r}"
            )

            print(
                "   ",
                row[
                    "context"
                ],
            )

    print()
    print("=" * 120)
    print("5. EXTERNAL-ACT BOUNDARY COMPLEXITY")
    print("=" * 120)

    external_article_chains = collect_matches(
        articles,
        EXTERNAL_ARTICLE_CHAIN_RE,
    )

    nested_external_addresses = collect_matches(
        articles,
        NESTED_EXTERNAL_ADDRESS_RE,
    )

    print(
        "Article/list references explicitly attached to another act:",
        len(
            external_article_chains
        ),
    )

    print(
        "Nested lower-level addresses explicitly attached to another act:",
        len(
            nested_external_addresses
        ),
    )

    print()
    print("External Article-chain samples:")

    for row in external_article_chains[
        :10
    ]:
        print(
            f"  Article {row['source_article']}"
            f" | {row['matched_text']!r}"
        )

        print(
            "   ",
            row[
                "context"
            ],
        )

    print()
    print("Nested external-address samples:")

    for row in nested_external_addresses[
        :10
    ]:
        print(
            f"  Article {row['source_article']}"
            f" | {row['matched_text']!r}"
        )

        print(
            "   ",
            row[
                "context"
            ],
        )

    print()
    print("=" * 120)
    print("6. DESIGN CONSEQUENCES")
    print("=" * 120)

    design_consequences = [
        (
            "SOURCE_IDENTITY_FROM_METADATA",
            "Use metadata Article_number as the canonical source Article; "
            "do not infer source identity from the rendered Markdown heading.",
        ),
        (
            "SKIP_STAGE3_HEADING_AS_EDGE",
            "The Stage3 Article heading identifies the source node and must "
            "not become a self-edge internal citation.",
        ),
        (
            "STRUCTURED_LIST_EXPANSION",
            "The production grammar must expand lists/ranges into individual "
            "target addresses instead of keeping only the first token.",
        ),
        (
            "OVERLAP_RESOLUTION",
            "Compound/deictic matches must be merged into one occurrence "
            "rather than double-counted by independent regex families.",
        ),
        (
            "EXTERNAL_SCOPE_BINDING",
            "Act attachment must be resolved at phrase level so Article/"
            "paragraph/point addresses belonging to another act do not become "
            "current-CRR graph edges.",
        ),
    ]

    for key, description in design_consequences:
        print(
            f"{key}: {description}"
        )

    print()
    print("=" * 120)
    print("7. DIAGNOSTIC ASSERTIONS")
    print("=" * 120)

    checks = {
        "stage3_documents_738":
            len(
                documents
            )
            == 738,

        "stage3_articles_737":
            len(
                articles
            )
            == 737,

        "all_article_headings_detected":
            len(
                heading_rows
            )
            == 737,

        # This is an existing title/hierarchy serializer issue already
        # scheduled for P3, not a new P1-03 product defect.
        "heading_metadata_mismatches_present":
            len(
                heading_mismatches
            )
            > 0,

        "broad_structure_false_positives_present":
            len(
                broad_only
            )
            > 0,

        "subparagraph_deictic_overlap_present":
            overlap_count
            > 0,

        "article_lists_or_ranges_present":
            len(
                article_lists
            )
            > 0,

        "paragraph_lists_or_ranges_present":
            len(
                paragraph_lists
            )
            > 0,

        "point_lists_or_ranges_present":
            len(
                point_lists
            )
            > 0,

        "external_article_chains_present":
            len(
                external_article_chains
            )
            > 0,

        "nested_external_addresses_present":
            len(
                nested_external_addresses
            )
            > 0,
    }

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "stage3_documents":
            len(
                documents
            ),

        "stage3_articles":
            len(
                articles
            ),

        "article_headings":
            len(
                heading_rows
            ),

        "heading_metadata_mismatches":
            len(
                heading_mismatches
            ),

        "heading_mismatch_examples":
            heading_mismatches[
                :25
            ],

        "broad_structure_candidates":
            len(
                broad_structures
            ),

        "strict_structure_candidates":
            len(
                strict_structures
            ),

        "broad_only_structure_candidates":
            len(
                broad_only
            ),

        "top_broad_only_structure_forms":
            dict(
                broad_only_counts.most_common(
                    30
                )
            ),

        "subparagraph_candidates":
            len(
                subparagraph_rows
            ),

        "deictic_subparagraph_candidates":
            len(
                deictic_subparagraph_rows
            ),

        "subparagraph_deictic_overlap":
            overlap_count,

        "article_lists_or_ranges":
            len(
                article_lists
            ),

        "paragraph_lists_or_ranges":
            len(
                paragraph_lists
            ),

        "point_lists_or_ranges":
            len(
                point_lists
            ),

        "external_article_chains":
            len(
                external_article_chains
            ),

        "nested_external_addresses":
            len(
                nested_external_addresses
            ),

        "checks":
            checks,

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
    print("8. RESULT")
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

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
