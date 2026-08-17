from __future__ import annotations

from collections import Counter
import csv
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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03c2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "real_crr_legal_address_coverage.json"
OCCURRENCES_CSV = OUT_DIR / "real_crr_legal_address_occurrences.csv"
SUSPICIOUS_CSV = OUT_DIR / "real_crr_suspicious_internal_targets.csv"


# ---------------------------------------------------------------------------
# Independent diagnostic oracle patterns
# ---------------------------------------------------------------------------

_ADDRESS_TOKEN = (
    r"\d+[A-Za-z]?"
    r"(?:\(\d+[A-Za-z]?\))?"
    r"(?:\([A-Za-z]+\))?"
    r"(?:\([ivxlcdmIVXLCDM]+\))?"
)

_PARAGRAPH_TOKEN = r"\(?\d+[A-Za-z]?\)?"
_POINT_TOKEN = r"\([A-Za-z0-9ivxlcdmIVXLCDM]+\)"

ARTICLE_LIST_OR_RANGE_RE = re.compile(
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
    )+
    """,
    re.IGNORECASE | re.VERBOSE,
)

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
    """Normalize Article labels for corpus-set comparison."""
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


def spans_overlap(
    left_start: int,
    left_end: int,
    right_start: int,
    right_end: int,
) -> bool:
    """Return whether two source spans overlap."""
    return not (
        left_end
        <= right_start
        or right_end
        <= left_start
    )


def compact_context(
    text: str,
    start: int,
    end: int,
    radius: int = 100,
) -> str:
    """Return compact single-line context around one occurrence."""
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


def independent_matches(
    articles: list[dict],
    regex: re.Pattern,
) -> list[dict]:
    """Collect independent diagnostic matches with source provenance."""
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

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "matched_text":
                        match.group(0),
                }
            )

    return rows


def occurrence_overlaps_oracle(
    occurrence,
    oracle_row: dict,
) -> bool:
    """Return whether one engine occurrence covers an oracle candidate span."""
    if (
        normalize_article_number(
            occurrence.source_article
        )
        != normalize_article_number(
            oracle_row[
                "source_article"
            ]
        )
    ):
        return False

    return spans_overlap(
        occurrence.char_start,
        occurrence.char_end,
        oracle_row[
            "char_start"
        ],
        oracle_row[
            "char_end"
        ],
    )


def oracle_coverage(
    occurrences: list,
    oracle_rows: list[dict],
) -> tuple[int, list[dict]]:
    """Return overlap-based coverage count and uncovered rows."""
    uncovered = []

    for row in oracle_rows:
        if not any(
            occurrence_overlaps_oracle(
                occurrence,
                row,
            )
            for occurrence in occurrences
        ):
            uncovered.append(
                row
            )

    return (
        len(
            oracle_rows
        )
        - len(
            uncovered
        ),
        uncovered,
    )


def serialize_targets(
    occurrence,
) -> str:
    """Serialize occurrence target canonical IDs for CSV output."""
    return "|".join(
        target.canonical_id
        for target in occurrence.targets
    )


def write_occurrence_csv(
    rows: list[dict],
    path: Path,
) -> None:
    """Write occurrence diagnostics to CSV."""
    fieldnames = [
        "source_article",
        "status",
        "kind",
        "pattern",
        "matched_text",
        "char_start",
        "char_end",
        "targets",
        "external_act_text",
        "context",
    ]

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(
            rows
        )


def main() -> int:
    print("=" * 120)
    print("P1-03C2 - REAL CRR INTERNAL LEGAL-ADDRESS COVERAGE DIAGNOSTIC")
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

    active_article_ids = {
        normalize_article_number(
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

    all_occurrences = []
    occurrence_rows = []
    source_text_by_article = {}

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

        source_celex = str(
            metadata.get(
                "celex",
                "32013R0575",
            )
            or "32013R0575"
        )

        text = str(
            document.get(
                "text",
                "",
            )
        )

        source_text_by_article[
            normalize_article_number(
                source_article
            )
        ] = text

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=source_celex,
                source_article=source_article,
            )
        )

        all_occurrences.extend(
            occurrences
        )

        for occurrence in occurrences:
            occurrence_rows.append(
                {
                    "source_article":
                        occurrence.source_article,

                    "status":
                        occurrence.resolution_status,

                    "kind":
                        occurrence.reference_kind,

                    "pattern":
                        occurrence.detection_pattern,

                    "matched_text":
                        occurrence.matched_text,

                    "char_start":
                        occurrence.char_start,

                    "char_end":
                        occurrence.char_end,

                    "targets":
                        serialize_targets(
                            occurrence
                        ),

                    "external_act_text":
                        occurrence.external_act_text,

                    "context":
                        compact_context(
                            text,
                            occurrence.char_start,
                            occurrence.char_end,
                        ),
                }
            )

    write_occurrence_csv(
        occurrence_rows,
        OCCURRENCES_CSV,
    )

    status_counts = Counter(
        occurrence.resolution_status
        for occurrence in all_occurrences
    )

    kind_counts = Counter(
        occurrence.reference_kind
        for occurrence in all_occurrences
    )

    pattern_counts = Counter(
        occurrence.detection_pattern
        for occurrence in all_occurrences
    )

    resolved = [
        occurrence
        for occurrence in all_occurrences
        if occurrence.resolution_status
        == legal_addresses.RESOLVED
    ]

    external = [
        occurrence
        for occurrence in all_occurrences
        if occurrence.resolution_status
        == legal_addresses.EXTERNAL_ACT
    ]

    unresolved = [
        occurrence
        for occurrence in all_occurrences
        if occurrence.resolution_status
        == legal_addresses.UNRESOLVED
    ]

    resolved_targets = [
        target
        for occurrence in resolved
        for target in occurrence.targets
    ]

    resolved_target_ids = Counter(
        target.canonical_id
        for target in resolved_targets
    )

    resolved_target_articles = Counter(
        target.article
        for target in resolved_targets
        if target.article is not None
    )

    suspicious_target_rows = []

    for occurrence in resolved:
        for target in occurrence.targets:
            if (
                target.article is not None
                and normalize_article_number(
                    target.article
                )
                not in active_article_ids
            ):
                source_text = source_text_by_article.get(
                    normalize_article_number(
                        occurrence.source_article
                    ),
                    "",
                )

                suspicious_target_rows.append(
                    {
                        "source_article":
                            occurrence.source_article,

                        "matched_text":
                            occurrence.matched_text,

                        "char_start":
                            occurrence.char_start,

                        "char_end":
                            occurrence.char_end,

                        "target":
                            target.canonical_id,

                        "context":
                            compact_context(
                                source_text,
                                occurrence.char_start,
                                occurrence.char_end,
                            ),
                    }
                )

    with SUSPICIOUS_CSV.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:
        fieldnames = [
            "source_article",
            "matched_text",
            "char_start",
            "char_end",
            "target",
            "context",
        ]

        writer = csv.DictWriter(
            handle,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(
            suspicious_target_rows
        )

    # -----------------------------------------------------------------------
    # Independent oracle families established by P1-03A2.
    # -----------------------------------------------------------------------

    oracle_families = {
        "article_lists_or_ranges":
            independent_matches(
                articles,
                ARTICLE_LIST_OR_RANGE_RE,
            ),

        "paragraph_lists_or_ranges":
            independent_matches(
                articles,
                PARAGRAPH_LIST_OR_RANGE_RE,
            ),

        "point_lists_or_ranges":
            independent_matches(
                articles,
                POINT_LIST_OR_RANGE_RE,
            ),

        "subparagraphs":
            independent_matches(
                articles,
                SUBPARAGRAPH_RE,
            ),

        "strict_structures":
            independent_matches(
                articles,
                STRICT_STRUCTURE_RE,
            ),

        "external_article_chains":
            independent_matches(
                articles,
                EXTERNAL_ARTICLE_CHAIN_RE,
            ),

        "nested_external_addresses":
            independent_matches(
                articles,
                NESTED_EXTERNAL_ADDRESS_RE,
            ),
    }

    oracle_expected_counts = {
        "article_lists_or_ranges":
            361,

        "paragraph_lists_or_ranges":
            175,

        "point_lists_or_ranges":
            312,

        "external_article_chains":
            415,

        "nested_external_addresses":
            78,
    }

    coverage = {}

    for family, rows in oracle_families.items():
        covered_count, uncovered_rows = oracle_coverage(
            all_occurrences,
            rows,
        )

        coverage[
            family
        ] = {
            "oracle_count":
                len(
                    rows
                ),

            "covered_by_any_engine_occurrence":
                covered_count,

            "uncovered":
                len(
                    uncovered_rows
                ),

            "coverage_pct":
                (
                    round(
                        100.0
                        * covered_count
                        / len(
                            rows
                        ),
                        2,
                    )
                    if rows
                    else 100.0
                ),

            "uncovered_examples":
                uncovered_rows[
                    :20
                ],
        }

    # A stronger external-scope safety check: no RESOLVED current-act
    # occurrence may overlap an independent explicit external-act phrase.
    external_oracle_rows = (
        oracle_families[
            "external_article_chains"
        ]
        + oracle_families[
            "nested_external_addresses"
        ]
    )

    resolved_overlapping_external = []

    for occurrence in resolved:
        for row in external_oracle_rows:
            if occurrence_overlaps_oracle(
                occurrence,
                row,
            ):
                resolved_overlapping_external.append(
                    {
                        "source_article":
                            occurrence.source_article,

                        "matched_text":
                            occurrence.matched_text,

                        "targets":
                            serialize_targets(
                                occurrence
                            ),

                        "oracle_external_text":
                            row[
                                "matched_text"
                            ],
                    }
                )
                break

    # Check that the engine itself emits no overlapping public occurrences.
    occurrence_overlap_pairs = []

    by_article = {}

    for occurrence in all_occurrences:
        by_article.setdefault(
            normalize_article_number(
                occurrence.source_article
            ),
            [],
        ).append(
            occurrence
        )

    for source_article, occurrences in by_article.items():
        ordered = sorted(
            occurrences,
            key=lambda occurrence: (
                occurrence.char_start,
                occurrence.char_end,
            ),
        )

        for index in range(
            1,
            len(
                ordered
            ),
        ):
            previous = ordered[
                index - 1
            ]

            current = ordered[
                index
            ]

            if spans_overlap(
                previous.char_start,
                previous.char_end,
                current.char_start,
                current.char_end,
            ):
                occurrence_overlap_pairs.append(
                    {
                        "source_article":
                            source_article,

                        "left":
                            previous.matched_text,

                        "right":
                            current.matched_text,
                    }
                )

    # Article 520 is a known cross-act amendment container.  Inventory it
    # explicitly because quoted EMIR text can expose scope beyond a local
    # "of Regulation ..." phrase.
    article_520_occurrences = [
        occurrence.as_dict()
        for occurrence in all_occurrences
        if normalize_article_number(
            occurrence.source_article
        )
        == "520"
    ]

    print()
    print("=" * 120)
    print("1. CORPUS")
    print("=" * 120)

    print(
        "Stage3 documents:",
        len(
            documents
        ),
    )

    print(
        "Article documents:",
        len(
            articles
        ),
    )

    print(
        "Active Article IDs:",
        len(
            active_article_ids
        ),
    )

    print()
    print("=" * 120)
    print("2. ENGINE OUTPUT")
    print("=" * 120)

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

    print(
        "Kind counts:",
        dict(
            sorted(
                kind_counts.items()
            )
        ),
    )

    print(
        "Pattern counts:",
        dict(
            sorted(
                pattern_counts.items()
            )
        ),
    )

    print(
        "Resolved target addresses:",
        len(
            resolved_targets
        ),
    )

    print(
        "Distinct resolved target IDs:",
        len(
            resolved_target_ids
        ),
    )

    print(
        "Resolved targets outside active CRR Article set:",
        len(
            suspicious_target_rows
        ),
    )

    print()
    print("Top resolved target Articles:")

    for article, count in resolved_target_articles.most_common(
        20
    ):
        print(
            f"  Article {article}: {count}"
        )

    print()
    print("=" * 120)
    print("3. INDEPENDENT ORACLE COVERAGE")
    print("=" * 120)

    for family, result in coverage.items():
        print(
            f"{family}: "
            f"{result['covered_by_any_engine_occurrence']}/"
            f"{result['oracle_count']} "
            f"({result['coverage_pct']:.2f}%) "
            f"| uncovered={result['uncovered']}"
        )

    print()
    print("=" * 120)
    print("4. SAFETY / PROVENANCE INVARIANTS")
    print("=" * 120)

    heading_overlap_count = 0

    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        source_article = normalize_article_number(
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

        heading_match = re.match(
            r"^\s*#{1,6}[^\r\n]*(?:\r?\n|$)",
            text,
        )

        if heading_match is None:
            continue

        for occurrence in by_article.get(
            source_article,
            [],
        ):
            if spans_overlap(
                heading_match.start(),
                heading_match.end(),
                occurrence.char_start,
                occurrence.char_end,
            ):
                heading_overlap_count += 1

    span_roundtrip_ok = all(
        (
            source_text_by_article.get(
                normalize_article_number(
                    occurrence.source_article
                ),
                "",
            )[
                occurrence.char_start:
                occurrence.char_end
            ]
            == occurrence.matched_text
        )
        for occurrence in all_occurrences
    )

    resolved_targets_ok = all(
        occurrence.targets
        for occurrence in resolved
    )

    external_targets_empty = all(
        not occurrence.targets
        for occurrence in external
    )

    unresolved_targets_empty = all(
        not occurrence.targets
        for occurrence in unresolved
    )

    source_article_present = all(
        bool(
            occurrence.source_article
        )
        for occurrence in all_occurrences
    )

    source_celex_present = all(
        bool(
            occurrence.source_celex
        )
        for occurrence in all_occurrences
    )

    baseline_oracle_counts_match = all(
        len(
            oracle_families[
                family
            ]
        )
        == expected
        for family, expected in oracle_expected_counts.items()
    )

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

        "baseline_oracle_counts_match_a2":
            baseline_oracle_counts_match,

        "span_roundtrip":
            span_roundtrip_ok,

        "resolved_occurrences_have_targets":
            resolved_targets_ok,

        "external_occurrences_have_no_current_targets":
            external_targets_empty,

        "unresolved_occurrences_have_no_targets":
            unresolved_targets_empty,

        "source_article_present":
            source_article_present,

        "source_celex_present":
            source_celex_present,

        "no_heading_edges":
            heading_overlap_count
            == 0,

        "no_overlapping_public_occurrences":
            not occurrence_overlap_pairs,

        "no_resolved_edge_overlaps_explicit_external_oracle":
            not resolved_overlapping_external,
    }

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    print()
    print(
        "Heading-overlap occurrences:",
        heading_overlap_count,
    )

    print(
        "Public overlap pairs:",
        len(
            occurrence_overlap_pairs
        ),
    )

    print(
        "Resolved occurrences overlapping explicit external oracle:",
        len(
            resolved_overlapping_external
        ),
    )

    print()
    print("=" * 120)
    print("5. ARTICLE 520 SCOPE INVENTORY")
    print("=" * 120)

    print(
        "Article 520 engine occurrences:",
        len(
            article_520_occurrences
        ),
    )

    for row in article_520_occurrences[
        :40
    ]:
        print(
            " ",
            {
                "matched_text":
                    row[
                        "matched_text"
                    ],

                "resolution_status":
                    row[
                        "resolution_status"
                    ],

                "targets":
                    [
                        target[
                            "canonical_id"
                        ]
                        for target in row[
                            "targets"
                        ]
                    ],

                "external_act_text":
                    row[
                        "external_act_text"
                    ],
            },
        )

    print()
    print("=" * 120)
    print("6. SUSPICIOUS NON-ACTIVE TARGET SAMPLES")
    print("=" * 120)

    for row in suspicious_target_rows[
        :30
    ]:
        print(
            " ",
            row,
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

        "active_article_ids":
            len(
                active_article_ids
            ),

        "occurrence_count":
            len(
                all_occurrences
            ),

        "status_counts":
            dict(
                sorted(
                    status_counts.items()
                )
            ),

        "kind_counts":
            dict(
                sorted(
                    kind_counts.items()
                )
            ),

        "pattern_counts":
            dict(
                sorted(
                    pattern_counts.items()
                )
            ),

        "resolved_target_addresses":
            len(
                resolved_targets
            ),

        "distinct_resolved_target_ids":
            len(
                resolved_target_ids
            ),

        "resolved_targets_outside_active_article_set":
            len(
                suspicious_target_rows
            ),

        "coverage":
            coverage,

        "heading_overlap_occurrences":
            heading_overlap_count,

        "public_overlap_pairs":
            occurrence_overlap_pairs[
                :50
            ],

        "resolved_overlapping_external_oracle":
            resolved_overlapping_external[
                :50
            ],

        "article_520_occurrences":
            article_520_occurrences,

        "checks":
            checks,

        "overall_diagnostic_green":
            all(
                checks.values()
            ),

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
    print("7. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Occurrences CSV:",
        OCCURRENCES_CSV,
    )

    print(
        "Suspicious targets CSV:",
        SUSPICIOUS_CSV,
    )

    print(
        "Overall diagnostic:",
        "GREEN"
        if all(
            checks.values()
        )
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
        if all(
            checks.values()
        )
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
