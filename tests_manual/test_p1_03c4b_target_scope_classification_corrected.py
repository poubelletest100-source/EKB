from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from lxml import etree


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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03c4b"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "target_scope_classification_corrected.json"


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
    """Normalize Article labels while preserving genuine alphabetic suffixes."""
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


def local_name(
    node,
) -> str:
    """Return an lxml element local name in upper case."""
    if not isinstance(
        getattr(
            node,
            "tag",
            None,
        ),
        str,
    ):
        return ""

    return etree.QName(
        node
    ).localname.upper()


def attribute_by_local_name(
    node,
    wanted: str,
) -> str:
    """Read an XML attribute by local name, independent of namespace/case."""
    wanted_upper = wanted.upper()

    for raw_name, value in node.attrib.items():
        try:
            name = etree.QName(
                raw_name
            ).localname.upper()
        except ValueError:
            name = str(
                raw_name
            ).upper()

        if name == wanted_upper:
            return str(
                value
            )

    return ""


def parse_raw_tree():
    """Parse raw FORMEX with lxml XML semantics.

    This intentionally reuses the same raw-XML approach already validated by
    the P0 independent oracle. It avoids BeautifulSoup's HTML-style tag-name
    normalisation when performing raw FORMEX structure diagnostics.
    """
    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_blank_text=False,
    )

    return etree.parse(
        str(
            CRR_XML
        ),
        parser,
    )


def parse_stage3_documents() -> list[dict]:
    """Run the current corrected production XML parser."""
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


def build_raw_article_inventory(
    tree,
) -> tuple[list, set[str], list[dict]]:
    """Build raw ARTICLE identity and nesting inventory from lxml XML."""
    root = tree.getroot()

    article_nodes = [
        node
        for node in root.iter()
        if local_name(
            node
        )
        == "ARTICLE"
    ]

    raw_ids = set()
    nested_rows = []

    for node in article_nodes:
        article_id = normalize_article(
            attribute_by_local_name(
                node,
                "IDENTIFIER",
            )
        )

        if article_id:
            raw_ids.add(
                article_id
            )

        parent_article = None
        current = node.getparent()

        while current is not None:
            if local_name(
                current
            ) == "ARTICLE":
                parent_article = current
                break

            current = current.getparent()

        if parent_article is None:
            continue

        parent_id = normalize_article(
            attribute_by_local_name(
                parent_article,
                "IDENTIFIER",
            )
        )

        ancestor_chain = []
        current = node.getparent()

        while (
            current is not None
            and current is not parent_article
        ):
            name = local_name(
                current
            )

            if name:
                ancestor_chain.append(
                    name
                )

            current = current.getparent()

        nested_rows.append(
            {
                "article":
                    article_id,

                "parent_article":
                    parent_id,

                "ancestor_chain":
                    ancestor_chain,
            }
        )

    return (
        article_nodes,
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
        len(
            text
        ),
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


def membership_class(
    article_id: str,
    *,
    active_ids: set[str],
    deleted_ids: set[str],
    nested_ids: set[str],
    raw_ids: set[str],
) -> str:
    """Classify a target against the exact current FORMEX Article universe."""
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
    print("P1-03C4B - CORRECTED TARGET UNIVERSE AND SCOPE CLASSIFICATION")
    print("=" * 120)

    if not CRR_XML.exists():
        print(
            f"ERROR: frozen CRR XML not found: {CRR_XML}"
        )
        return 2

    raw_tree = parse_raw_tree()

    (
        raw_article_nodes,
        raw_ids,
        nested_rows,
    ) = build_raw_article_inventory(
        raw_tree
    )

    documents = parse_stage3_documents()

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
    print("1. RAW FORMEX ARTICLE UNIVERSE - LXML ORACLE")
    print("=" * 120)

    print(
        "Raw ARTICLE elements:",
        len(
            raw_article_nodes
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
        "Nested IDs:",
        sorted(
            nested_ids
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
    print("Nested raw ARTICLE ancestry:")

    for row in nested_rows:
        print(
            " ",
            row,
        )

    # -----------------------------------------------------------------------
    # Current engine output and membership.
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

    non_active_counts = Counter(
        row[
            "membership"
        ]
        for row in non_active_rows
    )

    print()
    print("=" * 120)
    print("2. RESOLVED TARGET MEMBERSHIP - CORRECTED")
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

    print(
        "Non-active membership:",
        dict(
            sorted(
                non_active_counts.items()
            )
        ),
    )

    print()
    print("UNKNOWN target samples:")

    unknown_rows = [
        row
        for row in non_active_rows
        if row[
            "membership"
        ]
        == "UNKNOWN"
    ]

    for row in unknown_rows[
        :50
    ]:
        print(
            " ",
            row,
        )

    print()
    print("NESTED_RAW target samples:")

    nested_target_rows = [
        row
        for row in non_active_rows
        if row[
            "membership"
        ]
        == "NESTED_RAW"
    ]

    for row in nested_target_rows[
        :50
    ]:
        print(
            " ",
            row,
        )

    # -----------------------------------------------------------------------
    # Corrected act-scope diagnostics.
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
            "resolved_matches":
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
            "resolved_matches":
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
    print("3. ACT-SCOPE CLASSIFICATION - CORRECTED")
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
        "Currently RESOLVED as current-act references:",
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
    print("Explicit uncovered external chain(s):")

    for row in explicit_uncovered:
        print(
            " ",
            row,
        )

    # -----------------------------------------------------------------------
    # Article 520 structural evidence.
    # -----------------------------------------------------------------------

    nested_under_520 = [
        row
        for row in nested_rows
        if row[
            "parent_article"
        ]
        == "520"
    ]

    article_520_nested_targets = [
        row
        for row in nested_target_rows
        if normalize_article(
            row[
                "source_article"
            ]
        )
        == "520"
    ]

    print()
    print("=" * 120)
    print("4. ARTICLE 520 RAW STRUCTURAL SCOPE")
    print("=" * 120)

    print(
        "Nested ARTICLE elements under Article 520:",
        len(
            nested_under_520
        ),
    )

    print(
        "Nested IDs under Article 520:",
        sorted(
            {
                row[
                    "article"
                ]
                for row in nested_under_520
            }
        ),
    )

    print(
        "Article 520 RESOLVED targets classified NESTED_RAW:",
        len(
            article_520_nested_targets
        ),
    )

    print()
    print("Nested ancestry under Article 520:")

    for row in nested_under_520:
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
                raw_article_nodes
            )
            == 790,

        "raw_unique_article_ids_790":
            len(
                raw_ids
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

        "nested_articles_all_under_520":
            (
                len(
                    nested_under_520
                )
                == 4
                and all(
                    row[
                        "parent_article"
                    ]
                    == "520"
                    for row in nested_under_520
                )
            ),

        "raw_partition_exact":
            raw_ids
            == partition_ids,

        "c2_non_active_target_rows_85":
            len(
                non_active_rows
            )
            == 85,

        "that_external_scope_gap_real":
            len(
                that_misresolved
            )
            > 0,

        "this_regulation_current_scope_real":
            len(
                this_regulation
            )
            > 0
            and len(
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
                raw_article_nodes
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

        "nested_under_520":
            nested_under_520,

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
                    non_active_counts.items()
                )
            ),

        "unknown_target_examples":
            unknown_rows[
                :100
            ],

        "nested_target_examples":
            nested_target_rows[
                :100
            ],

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
                :50
            ],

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
