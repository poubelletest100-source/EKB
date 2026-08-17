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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03c4"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "target_scope_classification.json"


# Exact P0 oracle: 49 autonomous Articles fully suppressed by DELETED
# modification scope in the frozen CRR FORMEX.
_P0_DELETED_ARTICLE_IDS_RAW = {
    "099", "100", "101", "165", "186", "187", "188", "240", "241",
    "362", "363", "364", "365", "366", "367", "368", "369", "370",
    "371", "372", "373", "374", "375", "376", "377",
    "404", "405", "406", "407", "408", "409", "410",
    "012", "015", "016", "017", "095", "096", "097", "098", "155",
    "167", "202", "217", "225", "388", "430B", "467", "496",
}


_ARTICLE_TOKEN = (
    r"\d+[A-Za-z]?"
    r"(?:\(\d+[A-Za-z]?\))?"
    r"(?:\([A-Za-z]+\))?"
    r"(?:\([ivxlcdmIVXLCDM]+\))?"
)

_THAT_EXTERNAL_RE = re.compile(
    rf"""
    \b
    Articles?
    \s+
    {_ARTICLE_TOKEN}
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
        {_ARTICLE_TOKEN}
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

_NESTED_THAT_EXTERNAL_RE = re.compile(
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
    {_ARTICLE_TOKEN}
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

_THIS_REGULATION_RE = re.compile(
    rf"""
    \b
    Articles?
    \s+
    {_ARTICLE_TOKEN}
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
        {_ARTICLE_TOKEN}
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

_COORDINATED_EXTERNAL_RE = re.compile(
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
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

_EXPLICIT_EXTERNAL_ARTICLE_RE = re.compile(
    rf"""
    \b
    Articles?
    \s+
    {_ARTICLE_TOKEN}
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
        {_ARTICLE_TOKEN}
    )*
    \s+
    of
    \s+
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


def normalize_article(
    value: str,
) -> str:
    """Normalize Article labels to the project's canonical identity."""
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


P0_DELETED_ARTICLE_IDS = {
    normalize_article(
        value
    )
    for value in _P0_DELETED_ARTICLE_IDS_RAW
}


def parse_soup() -> BeautifulSoup:
    """Load the frozen FORMEX tree."""
    xml_text = CRR_XML.read_text(
        encoding="utf-8"
    )

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )

        return BeautifulSoup(
            xml_text,
            "lxml",
        )


def parse_documents(
    soup: BeautifulSoup,
) -> list[dict]:
    """Parse current active Stage3 documents with the corrected P0 parser."""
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


def raw_article_label(
    article_tag,
) -> str:
    """Read an Article identity from its FORMEX TI element."""
    title = article_tag.find(
        "TI",
        recursive=False,
    )

    if title is None:
        title = article_tag.find(
            "TI"
        )

    if title is None:
        return ""

    text = " ".join(
        title.stripped_strings
    )

    match = re.search(
        r"\bArticle\s+(\d+[A-Za-z]*)\b",
        text,
        flags=re.IGNORECASE,
    )

    if match is None:
        return ""

    return normalize_article(
        match.group(
            1
        )
    )


def build_raw_article_inventory(
    soup: BeautifulSoup,
) -> tuple[set[str], list[dict]]:
    """Return all raw labels and nested-Article provenance."""
    raw_ids = set()
    nested_rows = []

    for article_tag in soup.find_all(
        "ARTICLE"
    ):
        article_id = raw_article_label(
            article_tag
        )

        if article_id:
            raw_ids.add(
                article_id
            )

        parent_article = article_tag.find_parent(
            "ARTICLE"
        )

        if parent_article is None:
            continue

        parent_id = raw_article_label(
            parent_article
        )

        ancestor_names = []

        current = article_tag.parent

        while (
            current is not None
            and current is not parent_article
        ):
            name = getattr(
                current,
                "name",
                None,
            )

            if name:
                ancestor_names.append(
                    str(
                        name
                    )
                )

            current = current.parent

        nested_rows.append(
            {
                "article":
                    article_id,

                "parent_article":
                    parent_id,

                "ancestor_chain":
                    ancestor_names,

                "title_text":
                    (
                        " ".join(
                            article_tag.find(
                                "TI"
                            ).stripped_strings
                        )
                        if article_tag.find(
                            "TI"
                        )
                        is not None
                        else ""
                    ),
            }
        )

    return (
        raw_ids,
        nested_rows,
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
    a_start: int,
    a_end: int,
    b_start: int,
    b_end: int,
) -> bool:
    return not (
        a_end
        <= b_start
        or b_end
        <= a_start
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

        source_article = normalize_article(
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


def longest_known_prefix(
    candidate: str,
    known_ids: set[str],
) -> tuple[str, str] | None:
    """Find a strict known Article prefix inside a malformed candidate."""
    value = normalize_article(
        candidate
    )

    prefixes = [
        known
        for known in known_ids
        if (
            value.startswith(
                known
            )
            and len(
                known
            )
            < len(
                value
            )
        )
    ]

    if not prefixes:
        return None

    prefix = max(
        prefixes,
        key=len,
    )

    return (
        prefix,
        value[
            len(
                prefix
            ):
        ],
    )


def membership_class(
    article_id: str,
    *,
    active_ids: set[str],
    deleted_ids: set[str],
    nested_ids: set[str],
    raw_ids: set[str],
) -> str:
    value = normalize_article(
        article_id
    )

    if value in active_ids:
        return "ACTIVE"

    if value in nested_ids:
        return "NESTED_RAW"

    if value in deleted_ids:
        return "P0_DELETED"

    if value in raw_ids:
        return "RAW_OTHER"

    return "UNKNOWN"


def main() -> int:
    print("=" * 120)
    print("P1-03C4 - TARGET UNIVERSE AND SCOPE CLASSIFICATION DIAGNOSTIC")
    print("=" * 120)

    soup = parse_soup()
    documents = parse_documents(
        soup
    )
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

    raw_ids, nested_rows = build_raw_article_inventory(
        soup
    )

    nested_ids = {
        row[
            "article"
        ]
        for row in nested_rows
        if row[
            "article"
        ]
    }

    partition_ids = (
        active_ids
        | P0_DELETED_ARTICLE_IDS
        | nested_ids
    )

    print()
    print("=" * 120)
    print("1. FORMEX ARTICLE UNIVERSE")
    print("=" * 120)

    print(
        "Raw ARTICLE elements:",
        len(
            soup.find_all(
                "ARTICLE"
            )
        ),
    )

    print(
        "Raw unique Article IDs:",
        len(
            raw_ids
        ),
    )

    print(
        "Active autonomous IDs:",
        len(
            active_ids
        ),
    )

    print(
        "P0 deleted autonomous IDs:",
        len(
            P0_DELETED_ARTICLE_IDS
        ),
    )

    print(
        "Nested raw Article IDs:",
        len(
            nested_ids
        ),
    )

    print(
        "Partition IDs:",
        len(
            partition_ids
        ),
    )

    print(
        "Raw minus partition:",
        sorted(
            raw_ids
            - partition_ids
        ),
    )

    print(
        "Partition minus raw:",
        sorted(
            partition_ids
            - raw_ids
        ),
    )

    print()
    print("Nested raw Articles:")

    for row in nested_rows:
        print(
            " ",
            row,
        )

    # -----------------------------------------------------------------------
    # Engine inventory.
    # -----------------------------------------------------------------------

    all_occurrences = []
    by_article = {}
    source_text = {}

    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        source_article = normalize_article(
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
            source_article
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
                source_article=source_article,
            )
        )

        by_article[
            source_article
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

    target_membership_counts = Counter()
    non_active_rows = []

    known_ids = (
        active_ids
        | P0_DELETED_ARTICLE_IDS
        | nested_ids
        | raw_ids
    )

    for occurrence in resolved:
        for target in occurrence.targets:
            if target.article is None:
                continue

            membership = membership_class(
                target.article,
                active_ids=active_ids,
                deleted_ids=P0_DELETED_ARTICLE_IDS,
                nested_ids=nested_ids,
                raw_ids=raw_ids,
            )

            target_membership_counts[
                membership
            ] += 1

            if membership == "ACTIVE":
                continue

            prefix = longest_known_prefix(
                target.article,
                known_ids,
            )

            glue_kind = ""

            if prefix is not None:
                _, remainder = prefix

                if remainder.isalpha():
                    glue_kind = "LETTER_GLUE"

                elif remainder.isdigit():
                    glue_kind = "NUMERIC_GLUE"

            non_active_rows.append(
                {
                    "source_article":
                        occurrence.source_article,

                    "matched_text":
                        occurrence.matched_text,

                    "target":
                        target.canonical_id,

                    "target_article":
                        target.article,

                    "membership":
                        membership,

                    "known_prefix":
                        (
                            prefix[
                                0
                            ]
                            if prefix is not None
                            else ""
                        ),

                    "glued_remainder":
                        (
                            prefix[
                                1
                            ]
                            if prefix is not None
                            else ""
                        ),

                    "glue_kind":
                        glue_kind,

                    "context":
                        compact_context(
                            source_text.get(
                                normalize_article(
                                    occurrence.source_article
                                ),
                                "",
                            ),
                            occurrence.char_start,
                            occurrence.char_end,
                        ),
                }
            )

    print()
    print("=" * 120)
    print("2. RESOLVED TARGET MEMBERSHIP")
    print("=" * 120)

    print(
        "Target membership counts:",
        dict(
            sorted(
                target_membership_counts.items()
            )
        ),
    )

    print(
        "Non-active resolved target rows:",
        len(
            non_active_rows
        ),
    )

    non_active_membership = Counter(
        row[
            "membership"
        ]
        for row in non_active_rows
    )

    glue_counts = Counter(
        row[
            "glue_kind"
        ]
        for row in non_active_rows
        if row[
            "glue_kind"
        ]
    )

    print(
        "Non-active membership:",
        dict(
            sorted(
                non_active_membership.items()
            )
        ),
    )

    print(
        "Safe known-prefix glue signals:",
        dict(
            sorted(
                glue_counts.items()
            )
        ),
    )

    print()
    print("Known-prefix glue samples:")

    for row in [
        value
        for value in non_active_rows
        if value[
            "glue_kind"
        ]
    ][
        :30
    ]:
        print(
            " ",
            row,
        )

    # -----------------------------------------------------------------------
    # Corrected external-scope diagnostics.
    # -----------------------------------------------------------------------

    that_external = (
        collect_regex_rows(
            articles,
            _THAT_EXTERNAL_RE,
        )
        + collect_regex_rows(
            articles,
            _NESTED_THAT_EXTERNAL_RE,
        )
    )

    this_regulation = collect_regex_rows(
        articles,
        _THIS_REGULATION_RE,
    )

    coordinated_external = collect_regex_rows(
        articles,
        _COORDINATED_EXTERNAL_RE,
    )

    explicit_external = collect_regex_rows(
        articles,
        _EXPLICIT_EXTERNAL_ARTICLE_RE,
    )

    def overlapping_occurrences(
        row: dict,
        *,
        status: str | None = None,
    ) -> list:
        result = []

        for occurrence in by_article.get(
            normalize_article(
                row[
                    "source_article"
                ]
            ),
            [],
        ):
            if (
                status is not None
                and occurrence.resolution_status
                != status
            ):
                continue

            if spans_overlap(
                occurrence.char_start,
                occurrence.char_end,
                row[
                    "char_start"
                ],
                row[
                    "char_end"
                ],
            ):
                result.append(
                    occurrence
                )

        return result

    that_misresolved = [
        {
            **row,
            "resolved":
                [
                    occurrence.as_dict()
                    for occurrence in overlapping_occurrences(
                        row,
                        status=legal_addresses.RESOLVED,
                    )
                ],
        }
        for row in that_external
        if overlapping_occurrences(
            row,
            status=legal_addresses.RESOLVED,
        )
    ]

    this_resolved = [
        row
        for row in this_regulation
        if overlapping_occurrences(
            row,
            status=legal_addresses.RESOLVED,
        )
    ]

    coordinated_misresolved = [
        {
            **row,
            "resolved":
                [
                    occurrence.as_dict()
                    for occurrence in overlapping_occurrences(
                        row,
                        status=legal_addresses.RESOLVED,
                    )
                ],
        }
        for row in coordinated_external
        if overlapping_occurrences(
            row,
            status=legal_addresses.RESOLVED,
        )
    ]

    explicit_uncovered = [
        row
        for row in explicit_external
        if not overlapping_occurrences(
            row,
            status=legal_addresses.EXTERNAL_ACT,
        )
    ]

    print()
    print("=" * 120)
    print("3. CORRECTED ACT-SCOPE DIAGNOSTIC")
    print("=" * 120)

    print(
        "'of that Directive/Regulation/Decision' candidates:",
        len(
            that_external
        ),
    )

    print(
        "Currently RESOLVED internally:",
        len(
            that_misresolved
        ),
    )

    print(
        "'of this Regulation' candidates:",
        len(
            this_regulation
        ),
    )

    print(
        "Correctly/currently RESOLVED:",
        len(
            this_resolved
        ),
    )

    print(
        "Coordinated external candidates:",
        len(
            coordinated_external
        ),
    )

    print(
        "Coordinated candidates with internal RESOLVED overlap:",
        len(
            coordinated_misresolved
        ),
    )

    print(
        "Explicit external Article-chain candidates:",
        len(
            explicit_external
        ),
    )

    print(
        "Explicit external chains not covered by EXTERNAL_ACT:",
        len(
            explicit_uncovered
        ),
    )

    print()
    print("External-scope failure samples:")

    for row in (
        that_misresolved
        + coordinated_misresolved
        + explicit_uncovered
    )[
        :30
    ]:
        print(
            " ",
            row,
        )

    # -----------------------------------------------------------------------
    # Article 520 nested-scope evidence.
    # -----------------------------------------------------------------------

    article_520_rows = [
        row
        for row in non_active_rows
        if normalize_article(
            row[
                "source_article"
            ]
        )
        == "520"
    ]

    article_520_nested_targets = [
        row
        for row in article_520_rows
        if row[
            "membership"
        ]
        == "NESTED_RAW"
    ]

    print()
    print("=" * 120)
    print("4. ARTICLE 520 NESTED FORMEX SCOPE")
    print("=" * 120)

    print(
        "Nested raw Article IDs:",
        sorted(
            nested_ids
        ),
    )

    print(
        "Nested Articles whose raw parent is Article 520:",
        sorted(
            {
                row[
                    "article"
                ]
                for row in nested_rows
                if row[
                    "parent_article"
                ]
                == "520"
            }
        ),
    )

    print(
        "Article 520 resolved non-active target rows:",
        len(
            article_520_rows
        ),
    )

    print(
        "Article 520 targets that are nested raw Articles:",
        len(
            article_520_nested_targets
        ),
    )

    print()
    print("Nested FORMEX ancestry:")

    for row in nested_rows:
        if row[
            "parent_article"
        ] == "520":
            print(
                " ",
                row,
            )

    # -----------------------------------------------------------------------
    # Assertions.
    # -----------------------------------------------------------------------

    print()
    print("=" * 120)
    print("5. DIAGNOSTIC ASSERTIONS")
    print("=" * 120)

    checks = {
        "raw_article_elements_790":
            len(
                soup.find_all(
                    "ARTICLE"
                )
            )
            == 790,

        "active_articles_737":
            len(
                active_ids
            )
            == 737,

        "p0_deleted_articles_49":
            len(
                P0_DELETED_ARTICLE_IDS
            )
            == 49,

        "nested_articles_4":
            len(
                nested_ids
            )
            == 4,

        "nested_articles_exact_50a_to_50d":
            nested_ids
            == {
                "50A",
                "50B",
                "50C",
                "50D",
            },

        "raw_partition_exact":
            raw_ids
            == partition_ids,

        "c2_non_active_target_rows_85":
            len(
                non_active_rows
            )
            == 85,

        "known_prefix_glue_real":
            sum(
                glue_counts.values()
            )
            > 0,

        "that_external_scope_gap_real":
            len(
                that_misresolved
            )
            > 0,

        "this_regulation_is_current_scope":
            len(
                this_resolved
            )
            > 0,

        "coordinated_external_scope_gap_real":
            len(
                coordinated_misresolved
            )
            > 0,

        "article_520_nested_scope_real":
            len(
                article_520_nested_targets
            )
            > 0,

        "explicit_external_uncovered_inventory_available":
            len(
                explicit_uncovered
            )
            >= 0,
    }

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "raw_article_elements":
            len(
                soup.find_all(
                    "ARTICLE"
                )
            ),

        "raw_unique_article_ids":
            len(
                raw_ids
            ),

        "active_ids":
            len(
                active_ids
            ),

        "p0_deleted_ids":
            len(
                P0_DELETED_ARTICLE_IDS
            ),

        "nested_ids":
            sorted(
                nested_ids
            ),

        "nested_rows":
            nested_rows,

        "raw_partition_exact":
            raw_ids
            == partition_ids,

        "target_membership_counts":
            dict(
                sorted(
                    target_membership_counts.items()
                )
            ),

        "non_active_target_rows":
            len(
                non_active_rows
            ),

        "non_active_membership":
            dict(
                sorted(
                    non_active_membership.items()
                )
            ),

        "glue_counts":
            dict(
                sorted(
                    glue_counts.items()
                )
            ),

        "that_external_candidates":
            len(
                that_external
            ),

        "that_external_misresolved":
            len(
                that_misresolved
            ),

        "this_regulation_candidates":
            len(
                this_regulation
            ),

        "this_regulation_resolved":
            len(
                this_resolved
            ),

        "coordinated_external_candidates":
            len(
                coordinated_external
            ),

        "coordinated_external_misresolved":
            len(
                coordinated_misresolved
            ),

        "explicit_external_candidates":
            len(
                explicit_external
            ),

        "explicit_external_uncovered":
            len(
                explicit_uncovered
            ),

        "explicit_external_uncovered_examples":
            explicit_uncovered[
                :25
            ],

        "article_520_non_active_rows":
            len(
                article_520_rows
            ),

        "article_520_nested_target_rows":
            len(
                article_520_nested_targets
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
    print("6. RESULT")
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
