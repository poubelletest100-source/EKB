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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03c3"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "root_cause_diagnostic.json"


PRONOMINAL_EXTERNAL_RE = re.compile(
    r"""
    \b
    Articles?
    \s+
    \d+[A-Za-z]*
    (?:\([^)]+\))*
    \s+
    of
    \s+
    (?:
        that|the|this
    )
    \s+
    (?:
        Regulation|Directive|Decision
    )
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
    \s+
    of
    \s+
    (?:
        Regulation|Directive|Decision
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

GLUED_ARTICLE_RE = re.compile(
    r"""
    \b
    Article
    \s+
    (?P<token>\d+[A-Za-z]{2,})
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

NUMERIC_GLUE_RE = re.compile(
    r"""
    \b
    Article
    \s+
    (?P<token>\d{4,})
    (?:,\d+)?
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

PARAGRAPH_LIST_RE = re.compile(
    r"""
    \b
    paragraphs?
    \s+
    \(?\d+[A-Za-z]?\)?
    (?:
        \s*,\s*
        |
        \s+and\s+
        |
        \s+or\s+
        |
        \s+to\s+
    )
    \(?\d+[A-Za-z]?\)?
    """,
    re.IGNORECASE | re.VERBOSE,
)

SUBPARAGRAPH_RE = re.compile(
    r"""
    \b
    (?:
        first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|
        last|final
    )
    \s+
    subparagraph
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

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


def parse_current_crr() -> list[dict]:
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


def normalize_article(
    value: str,
) -> str:
    text = str(
        value or ""
    ).strip().upper()

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Z]*)",
        text,
    )

    if not match:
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


def compact_context(
    text: str,
    start: int,
    end: int,
    radius: int = 100,
) -> str:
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


def spans_overlap(
    left_start: int,
    left_end: int,
    right_start: int,
    right_end: int,
) -> bool:
    return not (
        left_end
        <= right_start
        or right_end
        <= left_start
    )


def collect_regex_rows(
    articles: list[dict],
    regex: re.Pattern,
) -> list[dict]:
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
    print("P1-03C3 - ROOT-CAUSE DIAGNOSTIC FOR REAL CRR LEGAL-ADDRESS DEFECTS")
    print("=" * 120)

    documents = parse_current_crr()
    articles = get_articles(
        documents
    )

    active_ids = {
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
        )
        for document in articles
    }

    suffix_lengths = Counter()
    suffix_examples = {}

    for article_id in sorted(
        active_ids
    ):
        match = re.fullmatch(
            r"\d+(?P<suffix>[A-Z]*)",
            article_id,
        )

        if match is None:
            continue

        suffix = match.group(
            "suffix"
        )

        suffix_lengths[
            len(
                suffix
            )
        ] += 1

        suffix_examples.setdefault(
            len(
                suffix
            ),
            [],
        ).append(
            article_id
        )

    all_occurrences = []
    by_article = {}
    source_text = {}

    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        article_id = normalize_article(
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

        source_text[
            article_id
        ] = text

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=str(
                    metadata.get(
                        "celex",
                        "32013R0575",
                    )
                    or "32013R0575"
                ),
                source_article=article_id,
            )
        )

        by_article[
            article_id
        ] = occurrences

        all_occurrences.extend(
            occurrences
        )

    resolved = [
        occurrence
        for occurrence in all_occurrences
        if occurrence.resolution_status
        == legal_addresses.RESOLVED
    ]

    suspicious_non_active = []

    for occurrence in resolved:
        for target in occurrence.targets:
            if (
                target.article is not None
                and normalize_article(
                    target.article
                )
                not in active_ids
            ):
                text = source_text.get(
                    normalize_article(
                        occurrence.source_article
                    ),
                    "",
                )

                suspicious_non_active.append(
                    {
                        "source_article":
                            occurrence.source_article,

                        "matched_text":
                            occurrence.matched_text,

                        "target":
                            target.canonical_id,

                        "context":
                            compact_context(
                                text,
                                occurrence.char_start,
                                occurrence.char_end,
                            ),
                    }
                )

    pronominal_rows = collect_regex_rows(
        articles,
        PRONOMINAL_EXTERNAL_RE,
    )

    coordinated_rows = collect_regex_rows(
        articles,
        COORDINATED_EXTERNAL_RE,
    )

    glued_rows = collect_regex_rows(
        articles,
        GLUED_ARTICLE_RE,
    )

    numeric_glue_rows = collect_regex_rows(
        articles,
        NUMERIC_GLUE_RE,
    )

    paragraph_rows = collect_regex_rows(
        articles,
        PARAGRAPH_LIST_RE,
    )

    subparagraph_rows = collect_regex_rows(
        articles,
        SUBPARAGRAPH_RE,
    )

    structure_rows = collect_regex_rows(
        articles,
        STRICT_STRUCTURE_RE,
    )

    def resolved_overlaps(
        row: dict,
    ) -> list:
        return [
            occurrence
            for occurrence in by_article.get(
                normalize_article(
                    row[
                        "source_article"
                    ]
                ),
                [],
            )
            if (
                occurrence.resolution_status
                == legal_addresses.RESOLVED
                and spans_overlap(
                    occurrence.char_start,
                    occurrence.char_end,
                    row[
                        "char_start"
                    ],
                    row[
                        "char_end"
                    ],
                )
            )
        ]

    pronominal_misresolved = [
        {
            **row,
            "engine_matches":
                [
                    occurrence.as_dict()
                    for occurrence in resolved_overlaps(
                        row
                    )
                ],
        }
        for row in pronominal_rows
        if resolved_overlaps(
            row
        )
    ]

    coordinated_misresolved = [
        {
            **row,
            "engine_matches":
                [
                    occurrence.as_dict()
                    for occurrence in resolved_overlaps(
                        row
                    )
                ],
        }
        for row in coordinated_rows
        if resolved_overlaps(
            row
        )
    ]

    glued_misresolved = [
        {
            **row,
            "engine_matches":
                [
                    occurrence.as_dict()
                    for occurrence in resolved_overlaps(
                        row
                    )
                ],
        }
        for row in glued_rows
        if resolved_overlaps(
            row
        )
    ]

    numeric_glue_misresolved = [
        {
            **row,
            "engine_matches":
                [
                    occurrence.as_dict()
                    for occurrence in resolved_overlaps(
                        row
                    )
                ],
        }
        for row in numeric_glue_rows
        if resolved_overlaps(
            row
        )
    ]

    article_520 = by_article.get(
        "520",
        [],
    )

    article_520_resolved = [
        occurrence
        for occurrence in article_520
        if occurrence.resolution_status
        == legal_addresses.RESOLVED
    ]

    article_520_non_active = [
        {
            "matched_text":
                occurrence.matched_text,

            "targets":
                [
                    target.canonical_id
                    for target in occurrence.targets
                    if (
                        target.article is not None
                        and normalize_article(
                            target.article
                        )
                        not in active_ids
                    )
                ],
        }
        for occurrence in article_520_resolved
        if any(
            target.article is not None
            and normalize_article(
                target.article
            )
            not in active_ids
            for target in occurrence.targets
        )
    ]

    print()
    print("=" * 120)
    print("1. ACTIVE CRR ARTICLE-ID GRAMMAR")
    print("=" * 120)

    print(
        "Suffix-length distribution:",
        dict(
            sorted(
                suffix_lengths.items()
            )
        ),
    )

    for length, values in sorted(
        suffix_examples.items()
    ):
        print(
            f"suffix_length={length}: count={len(values)}"
        )

        if length > 0:
            print(
                "  examples:",
                values[
                    :30
                ],
            )

    print()
    print("=" * 120)
    print("2. TOKENIZATION / GLUED-TEXT SIGNALS")
    print("=" * 120)

    print(
        "Glued Article lexical candidates:",
        len(
            glued_rows
        ),
    )

    print(
        "Glued candidates currently RESOLVED:",
        len(
            glued_misresolved
        ),
    )

    print(
        "Long numeric Article candidates:",
        len(
            numeric_glue_rows
        ),
    )

    print(
        "Long numeric candidates currently RESOLVED:",
        len(
            numeric_glue_misresolved
        ),
    )

    for row in (
        glued_misresolved
        + numeric_glue_misresolved
    )[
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

                "context":
                    row[
                        "context"
                    ],

                "engine_matches":
                    [
                        {
                            "matched_text":
                                value[
                                    "matched_text"
                                ],

                            "targets":
                                [
                                    target[
                                        "canonical_id"
                                    ]
                                    for target in value[
                                        "targets"
                                    ]
                                ],
                        }
                        for value in row[
                            "engine_matches"
                        ]
                    ],
            },
        )

    print()
    print("=" * 120)
    print("3. EXTERNAL SCOPE BEYOND EXPLICIT ACT NAMES")
    print("=" * 120)

    print(
        "Pronominal external candidates:",
        len(
            pronominal_rows
        ),
    )

    print(
        "Pronominal candidates currently RESOLVED internally:",
        len(
            pronominal_misresolved
        ),
    )

    print(
        "Coordinated external candidates:",
        len(
            coordinated_rows
        ),
    )

    print(
        "Coordinated candidates currently RESOLVED internally:",
        len(
            coordinated_misresolved
        ),
    )

    for row in (
        pronominal_misresolved
        + coordinated_misresolved
    )[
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

                "context":
                    row[
                        "context"
                    ],

                "engine_matches":
                    [
                        value[
                            "matched_text"
                        ]
                        for value in row[
                            "engine_matches"
                        ]
                    ],
            },
        )

    print()
    print("=" * 120)
    print("4. ARTICLE 520 QUOTED-AMENDMENT SCOPE")
    print("=" * 120)

    print(
        "Article 520 occurrences:",
        len(
            article_520
        ),
    )

    print(
        "Article 520 RESOLVED occurrences:",
        len(
            article_520_resolved
        ),
    )

    print(
        "Article 520 resolved occurrences with non-active target Article:",
        len(
            article_520_non_active
        ),
    )

    for row in article_520_non_active[
        :30
    ]:
        print(
            " ",
            row,
        )

    print()
    print("=" * 120)
    print("5. KNOWN COVERAGE GAPS")
    print("=" * 120)

    print(
        "Paragraph list/range candidates:",
        len(
            paragraph_rows
        ),
    )

    print(
        "Subparagraph candidates:",
        len(
            subparagraph_rows
        ),
    )

    print(
        "Strict structure candidates:",
        len(
            structure_rows
        ),
    )

    print()
    print("=" * 120)
    print("6. SUSPICIOUS TARGET ROOT-CAUSE INVENTORY")
    print("=" * 120)

    print(
        "Resolved targets outside active CRR Article set:",
        len(
            suspicious_non_active
        ),
    )

    categories = Counter()

    for row in suspicious_non_active:
        context = row[
            "context"
        ].casefold()

        matched = row[
            "matched_text"
        ]

        if re.search(
            r"article\s+\d+[a-z]{2,}",
            matched,
            flags=re.IGNORECASE,
        ):
            categories[
                "TOKEN_GLUE_LETTERS"
            ] += 1

        elif re.search(
            r"article\s+\d{4,}",
            matched,
            flags=re.IGNORECASE,
        ):
            categories[
                "TOKEN_GLUE_NUMERIC"
            ] += 1

        elif (
            " of that directive" in context
            or " of that regulation" in context
            or " of that decision" in context
        ):
            categories[
                "PRONOMINAL_EXTERNAL_SCOPE"
            ] += 1

        elif normalize_article(
            row[
                "source_article"
            ]
        ) == "520":
            categories[
                "ARTICLE_520_QUOTED_SCOPE"
            ] += 1

        else:
            categories[
                "OTHER_OR_REPEALED_OR_EXTERNAL_CONTEXT"
            ] += 1

    print(
        "Heuristic categories:",
        dict(
            sorted(
                categories.items()
            )
        ),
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

        "token_glue_is_real":
            (
                len(
                    glued_misresolved
                )
                + len(
                    numeric_glue_misresolved
                )
            )
            > 0,

        "external_pronominal_or_coordinated_scope_gap_is_real":
            (
                len(
                    pronominal_misresolved
                )
                + len(
                    coordinated_misresolved
                )
            )
            > 0,

        "article_520_scope_gap_is_real":
            len(
                article_520_non_active
            )
            > 0,

        "paragraph_coverage_gap_is_real":
            len(
                paragraph_rows
            )
            > 0,

        "subparagraph_coverage_gap_is_real":
            len(
                subparagraph_rows
            )
            > 0,

        "structure_coverage_gap_is_real":
            len(
                structure_rows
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

        "active_article_suffix_length_distribution":
            dict(
                sorted(
                    suffix_lengths.items()
                )
            ),

        "active_article_suffix_examples":
            {
                str(
                    key
                ):
                    values[
                        :100
                    ]
                for key, values in sorted(
                    suffix_examples.items()
                )
            },

        "suspicious_non_active_targets":
            len(
                suspicious_non_active
            ),

        "suspicious_categories":
            dict(
                sorted(
                    categories.items()
                )
            ),

        "glued_candidates":
            len(
                glued_rows
            ),

        "glued_misresolved":
            len(
                glued_misresolved
            ),

        "numeric_glue_candidates":
            len(
                numeric_glue_rows
            ),

        "numeric_glue_misresolved":
            len(
                numeric_glue_misresolved
            ),

        "pronominal_external_candidates":
            len(
                pronominal_rows
            ),

        "pronominal_misresolved":
            len(
                pronominal_misresolved
            ),

        "coordinated_external_candidates":
            len(
                coordinated_rows
            ),

        "coordinated_misresolved":
            len(
                coordinated_misresolved
            ),

        "article_520_occurrences":
            len(
                article_520
            ),

        "article_520_resolved":
            len(
                article_520_resolved
            ),

        "article_520_non_active_targets":
            len(
                article_520_non_active
            ),

        "paragraph_list_candidates":
            len(
                paragraph_rows
            ),

        "subparagraph_candidates":
            len(
                subparagraph_rows
            ),

        "strict_structure_candidates":
            len(
                structure_rows
            ),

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
