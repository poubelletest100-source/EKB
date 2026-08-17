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
import modules.legal_references as legal_references
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03f1"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "external_scope_binding_inventory.json"


ARTICLE_TOKEN = (
    r"\d+[A-Za-z]?"
    r"(?:\(\d+[A-Za-z]?\))?"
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

ACT_TYPE_RE = re.compile(
    r"\b(Regulation|Directive|Decision)\b",
    re.IGNORECASE,
)


def parse_articles() -> list[dict]:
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

    documents = xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()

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

    return text.lstrip(
        "0"
    ) or "0"


def compact(
    text: str,
) -> str:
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
    radius: int = 180,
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


def overlapping(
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


def occurrence_act_type(
    matched_text: str,
) -> str:
    match = ACT_TYPE_RE.search(
        str(
            matched_text or ""
        )
    )

    if match is None:
        return ""

    return match.group(
        1
    ).upper()


def resolve_that_antecedent(
    text: str,
    *,
    candidate_start: int,
    act_type: str,
    source_article: str,
) -> dict:
    """Resolve the nearest preceding explicit act mention of the same type.

    This is diagnostic-only. It looks back within the same rendered paragraph
    first, then up to 800 characters if the paragraph contains no candidate.
    """
    paragraph_start = text.rfind(
        "\n",
        0,
        candidate_start,
    )

    if paragraph_start < 0:
        paragraph_start = 0
    else:
        paragraph_start += 1

    windows = [
        (
            "PARAGRAPH",
            paragraph_start,
        ),
        (
            "LOOKBACK_800",
            max(
                0,
                candidate_start - 800,
            ),
        ),
    ]

    wanted_type = act_type.upper()

    for strategy, start in windows:
        prefix = text[
            start:
            candidate_start
        ]

        refs = (
            legal_references.extract_reference_occurrences(
                prefix,
                source_celex="32013R0575",
                source_article=source_article,
            )
        )

        matching = [
            occurrence
            for occurrence in refs
            if (
                not occurrence.is_self_reference
                and occurrence_act_type(
                    occurrence.matched_text
                )
                == wanted_type
            )
        ]

        if not matching:
            continue

        nearest = max(
            matching,
            key=lambda occurrence: (
                occurrence.char_end,
                occurrence.char_start,
            ),
        )

        return {
            "status":
                "RESOLVED",

            "target_celex":
                nearest.target_celex,

            "strategy":
                strategy,

            "antecedent_text":
                nearest.matched_text,

            "antecedent_start":
                start
                + nearest.char_start,

            "antecedent_end":
                start
                + nearest.char_end,
        }

    return {
        "status":
            "UNRESOLVED",

        "target_celex":
            "",

        "strategy":
            "",

        "antecedent_text":
            "",

        "antecedent_start":
            None,

        "antecedent_end":
            None,
    }


def resolve_coordinated_target(
    text: str,
    *,
    candidate_start: int,
    candidate_end: int,
    source_article: str,
) -> dict:
    """Resolve the explicit act written at the end of a coordinated phrase."""
    extended_end = min(
        len(
            text
        ),
        candidate_end
        + 220,
    )

    phrase = text[
        candidate_start:
        extended_end
    ]

    refs = (
        legal_references.extract_reference_occurrences(
            phrase,
            source_celex="32013R0575",
            source_article=source_article,
        )
    )

    external = [
        occurrence
        for occurrence in refs
        if not occurrence.is_self_reference
    ]

    if not external:
        return {
            "status":
                "UNRESOLVED",

            "target_celex":
                "",

            "matched_act_text":
                "",
        }

    first = min(
        external,
        key=lambda occurrence: (
            occurrence.char_start,
            occurrence.char_end,
        ),
    )

    return {
        "status":
            "RESOLVED",

        "target_celex":
            first.target_celex,

        "matched_act_text":
            first.matched_text,
    }


def main() -> int:
    print("=" * 120)
    print("P1-03F1 - PRONOMINAL / COORDINATED EXTERNAL-SCOPE TARGET BINDING DIAGNOSTIC")
    print("=" * 120)

    articles = parse_articles()

    that_rows = []
    this_rows = []
    coordinated_rows = []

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

        current_occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=source_article,
                legal_scopes=document.get(
                    "legal_scopes",
                ),
            )
        )

        for regex in (
            THAT_EXTERNAL_RE,
            NESTED_THAT_EXTERNAL_RE,
        ):
            for match in regex.finditer(
                text
            ):
                resolved_overlaps = [
                    occurrence.as_dict()
                    for occurrence in current_occurrences
                    if (
                        occurrence.resolution_status
                        == legal_addresses.RESOLVED
                        and overlapping(
                            occurrence,
                            match.start(),
                            match.end(),
                        )
                    )
                ]

                binding = resolve_that_antecedent(
                    text,
                    candidate_start=match.start(),
                    act_type=match.group(
                        "act_type"
                    ),
                    source_article=source_article,
                )

                that_rows.append(
                    {
                        "source_article":
                            source_article,

                        "matched_text":
                            match.group(
                                0
                            ),

                        "act_type":
                            match.group(
                                "act_type"
                            ).upper(),

                        "char_start":
                            match.start(),

                        "char_end":
                            match.end(),

                        "context":
                            context(
                                text,
                                match.start(),
                                match.end(),
                            ),

                        "binding":
                            binding,

                        "current_resolved_overlaps":
                            resolved_overlaps,
                    }
                )

        for match in THIS_REGULATION_RE.finditer(
            text
        ):
            resolved_overlaps = [
                occurrence.as_dict()
                for occurrence in current_occurrences
                if (
                    occurrence.resolution_status
                    == legal_addresses.RESOLVED
                    and overlapping(
                        occurrence,
                        match.start(),
                        match.end(),
                    )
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

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "resolved_overlap_count":
                        len(
                            resolved_overlaps
                        ),
                }
            )

        for match in COORDINATED_EXTERNAL_RE.finditer(
            text
        ):
            resolved_overlaps = [
                occurrence.as_dict()
                for occurrence in current_occurrences
                if (
                    occurrence.resolution_status
                    == legal_addresses.RESOLVED
                    and overlapping(
                        occurrence,
                        match.start(),
                        match.end(),
                    )
                )
            ]

            binding = resolve_coordinated_target(
                text,
                candidate_start=match.start(),
                candidate_end=match.end(),
                source_article=source_article,
            )

            coordinated_rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "first_article":
                        match.group(
                            "first"
                        ),

                    "second_article":
                        match.group(
                            "second"
                        ),

                    "act_type":
                        match.group(
                            "act_type"
                    ).upper(),

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "context":
                        context(
                            text,
                            match.start(),
                            match.end(),
                        ),

                    "binding":
                        binding,

                    "current_resolved_overlaps":
                        resolved_overlaps,
                }
            )

    that_bound = [
        row
        for row in that_rows
        if row[
            "binding"
        ][
            "status"
        ]
        == "RESOLVED"
    ]

    that_unbound = [
        row
        for row in that_rows
        if row[
            "binding"
        ][
            "status"
        ]
        != "RESOLVED"
    ]

    that_misresolved = [
        row
        for row in that_rows
        if row[
            "current_resolved_overlaps"
        ]
    ]

    coordinated_bound = [
        row
        for row in coordinated_rows
        if row[
            "binding"
        ][
            "status"
        ]
        == "RESOLVED"
    ]

    coordinated_unbound = [
        row
        for row in coordinated_rows
        if row[
            "binding"
        ][
            "status"
        ]
        != "RESOLVED"
    ]

    coordinated_misresolved = [
        row
        for row in coordinated_rows
        if row[
            "current_resolved_overlaps"
        ]
    ]

    this_resolved = [
        row
        for row in this_rows
        if row[
            "resolved_overlap_count"
        ]
        > 0
    ]

    that_target_counts = Counter(
        row[
            "binding"
        ][
            "target_celex"
        ]
        for row in that_bound
    )

    coordinated_target_counts = Counter(
        row[
            "binding"
        ][
            "target_celex"
        ]
        for row in coordinated_bound
    )

    print()
    print("=" * 120)
    print("1. 'OF THAT ...' INVENTORY")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            that_rows
        ),
    )

    print(
        "Currently internally RESOLVED overlaps:",
        len(
            that_misresolved
        ),
    )

    print(
        "Antecedent target RESOLVED:",
        len(
            that_bound
        ),
    )

    print(
        "Antecedent target UNRESOLVED:",
        len(
            that_unbound
        ),
    )

    print(
        "Resolved target counts:",
        dict(
            sorted(
                that_target_counts.items()
            )
        ),
    )

    print()
    print("Unresolved 'that' samples:")

    for row in that_unbound[
        :30
    ]:
        print(
            " ",
            row,
        )

    print()
    print("Resolved 'that' samples:")

    for row in that_bound[
        :20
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

                "target_celex":
                    row[
                        "binding"
                    ][
                        "target_celex"
                    ],

                "strategy":
                    row[
                        "binding"
                    ][
                        "strategy"
                    ],

                "antecedent_text":
                    row[
                        "binding"
                    ][
                        "antecedent_text"
                    ],
            },
        )

    print()
    print("=" * 120)
    print("2. COORDINATED EXTERNAL INVENTORY")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            coordinated_rows
        ),
    )

    print(
        "Currently internally RESOLVED overlaps:",
        len(
            coordinated_misresolved
        ),
    )

    print(
        "Explicit target RESOLVED:",
        len(
            coordinated_bound
        ),
    )

    print(
        "Explicit target UNRESOLVED:",
        len(
            coordinated_unbound
        ),
    )

    print(
        "Resolved target counts:",
        dict(
            sorted(
                coordinated_target_counts.items()
            )
        ),
    )

    print()
    print("Coordinated samples:")

    for row in coordinated_rows[
        :20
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

                "target_celex":
                    row[
                        "binding"
                    ][
                        "target_celex"
                    ],

                "current_resolved_overlap_count":
                    len(
                        row[
                            "current_resolved_overlaps"
                        ]
                    ),

                "context":
                    row[
                        "context"
                    ],
            },
        )

    print()
    print("=" * 120)
    print("3. 'OF THIS REGULATION' ANTI-REGRESSION ORACLE")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            this_rows
        ),
    )

    print(
        "Currently internally RESOLVED:",
        len(
            this_resolved
        ),
    )

    checks = {
        "stage3_articles_737":
            len(
                articles
            )
            == 737,

        "that_candidates_37":
            len(
                that_rows
            )
            == 37,

        "that_current_misresolved_37":
            len(
                that_misresolved
            )
            == 37,

        "that_binding_inventory_available":
            len(
                that_bound
            )
            + len(
                that_unbound
            )
            == 37,

        "coordinated_candidates_8":
            len(
                coordinated_rows
            )
            == 8,

        "coordinated_current_misresolved_8":
            len(
                coordinated_misresolved
            )
            == 8,

        "coordinated_binding_inventory_available":
            len(
                coordinated_bound
            )
            + len(
                coordinated_unbound
            )
            == 8,

        "this_regulation_candidates_90":
            len(
                this_rows
            )
            == 90,

        "this_regulation_current_resolved_90":
            len(
                this_resolved
            )
            == 90,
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
        "articles":
            len(
                articles
            ),

        "that_candidates":
            len(
                that_rows
            ),

        "that_current_misresolved":
            len(
                that_misresolved
            ),

        "that_bound":
            len(
                that_bound
            ),

        "that_unbound":
            len(
                that_unbound
            ),

        "that_target_counts":
            dict(
                sorted(
                    that_target_counts.items()
                )
            ),

        "that_rows":
            that_rows,

        "coordinated_candidates":
            len(
                coordinated_rows
            ),

        "coordinated_current_misresolved":
            len(
                coordinated_misresolved
            ),

        "coordinated_bound":
            len(
                coordinated_bound
            ),

        "coordinated_unbound":
            len(
                coordinated_unbound
            ),

        "coordinated_target_counts":
            dict(
                sorted(
                    coordinated_target_counts.items()
                )
            ),

        "coordinated_rows":
            coordinated_rows,

        "this_regulation_candidates":
            len(
                this_rows
            ),

        "this_regulation_current_resolved":
            len(
                this_resolved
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

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
