from __future__ import annotations

from collections import Counter, defaultdict
import csv
import importlib.util
import json
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.chunking as chunking
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03a"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "internal_reference_inventory.json"
CANDIDATES_CSV = OUT_DIR / "internal_reference_candidates.csv"


# ---------------------------------------------------------------------------
# Candidate patterns
# ---------------------------------------------------------------------------
#
# These patterns are deliberately diagnostic rather than production parsers.
# They inventory the vocabulary used by the real CRR so that the future
# legal-address grammar is based on evidence instead of assumptions.
#

ARTICLE_RE = re.compile(
    r"""
    \b
    (?P<label>Article|Articles)
    \s+
    (?P<article>
        \d+[A-Za-z]?
        (?:\(\d+[A-Za-z]?\))?
        (?:\([a-zA-Z]+\))?
        (?:\([ivxlcdmIVXLCDM]+\))?
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

PARAGRAPH_RE = re.compile(
    r"""
    \b
    (?P<label>paragraph|paragraphs)
    \s+
    (?P<value>
        (?:\(\d+[A-Za-z]?\)|\d+[A-Za-z]?)
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

POINT_RE = re.compile(
    r"""
    \b
    (?P<label>point|points)
    \s+
    (?P<value>
        \([a-zA-Z0-9ivxlcdmIVXLCDM]+\)
    )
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

STRUCTURE_RE = re.compile(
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

DEICTIC_RE = re.compile(
    r"""
    \b
    (?P<value>
        this\s+Article|
        this\s+paragraph|
        this\s+point|
        that\s+Article|
        that\s+paragraph|
        that\s+point|
        the\s+preceding\s+paragraph|
        the\s+previous\s+paragraph|
        the\s+following\s+paragraph|
        the\s+first\s+subparagraph|
        the\s+second\s+subparagraph|
        the\s+third\s+subparagraph|
        the\s+last\s+subparagraph
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


# Signals that an Article/paragraph/point citation is explicitly attached to
# another legal act rather than to the current CRR.
EXTERNAL_ACT_AFTER_RE = re.compile(
    r"""
    ^\s*
    (?:
        of\s+
        (?:
            Regulation|
            Directive|
            Decision
        )
        \b
        |
        of\s+that\s+
        (?:
            Regulation|
            Directive|
            Decision
        )
        \b
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


def parse_current_crr() -> list[dict]:
    """Parse the frozen CRR with the current corrected production parser."""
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


def article_documents(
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


def compact_context(
    text: str,
    start: int,
    end: int,
    radius: int = 100,
) -> str:
    """Return a compact single-line context around one candidate."""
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


def classify_act_scope(
    text: str,
    end: int,
) -> str:
    """Classify whether the candidate is visibly attached to another act.

    This is only a diagnostic heuristic. It must not be reused as the future
    production legal-address resolver.
    """
    tail = text[
        end:
        min(
            len(text),
            end + 140,
        )
    ]

    if EXTERNAL_ACT_AFTER_RE.match(
        tail
    ):
        return "EXTERNAL_ACT_CONTEXT"

    return "CURRENT_ACT_OR_CONTEXTUAL"


def add_candidates(
    rows: list[dict],
    *,
    source_article: str,
    text: str,
    pattern_name: str,
    regex: re.Pattern,
) -> None:
    """Append all matches of one diagnostic pattern."""
    for match in regex.finditer(
        text
    ):
        rows.append(
            {
                "source_article":
                    source_article,

                "pattern":
                    pattern_name,

                "matched_text":
                    match.group(0),

                "char_start":
                    match.start(),

                "char_end":
                    match.end(),

                "scope_hint":
                    classify_act_scope(
                        text,
                        match.end(),
                    ),

                "context":
                    compact_context(
                        text,
                        match.start(),
                        match.end(),
                    ),
            }
        )


def write_candidates_csv(
    rows: list[dict],
) -> None:
    """Write the complete diagnostic candidate inventory."""
    fieldnames = [
        "source_article",
        "pattern",
        "matched_text",
        "char_start",
        "char_end",
        "scope_hint",
        "context",
    ]

    with CANDIDATES_CSV.open(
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
    print("P1-03A - INTERNAL LEGAL ADDRESS INVENTORY - BASELINE RED")
    print("=" * 120)

    if not CRR_XML.exists():
        print(
            f"ERROR: frozen CRR XML not found: {CRR_XML}"
        )
        return 2

    documents = parse_current_crr()
    articles = article_documents(
        documents
    )

    print()
    print("=" * 120)
    print("1. CURRENT CORPUS")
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

    print()
    print("=" * 120)
    print("2. CURRENT INTERNAL-REFERENCE CAPABILITY")
    print("=" * 120)

    legal_addresses_spec = importlib.util.find_spec(
        "modules.legal_addresses"
    )

    capability = {
        "modules.legal_addresses_exists":
            legal_addresses_spec
            is not None,

        "chunking.extract_internal_reference_occurrences_exists":
            hasattr(
                chunking,
                "extract_internal_reference_occurrences",
            ),
    }

    for name, present in capability.items():
        print(
            f"{name}: {present}"
        )

    print()
    print("=" * 120)
    print("3. REAL CRR CANDIDATE INVENTORY")
    print("=" * 120)

    rows: list[dict] = []

    patterns = [
        (
            "ARTICLE_EXPLICIT",
            ARTICLE_RE,
        ),
        (
            "PARAGRAPH_RELATIVE",
            PARAGRAPH_RE,
        ),
        (
            "POINT_RELATIVE",
            POINT_RE,
        ),
        (
            "SUBPARAGRAPH_RELATIVE",
            SUBPARAGRAPH_RE,
        ),
        (
            "STRUCTURE_REFERENCE",
            STRUCTURE_RE,
        ),
        (
            "DEICTIC_REFERENCE",
            DEICTIC_RE,
        ),
    ]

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

        for pattern_name, regex in patterns:
            add_candidates(
                rows,
                source_article=source_article,
                text=text,
                pattern_name=pattern_name,
                regex=regex,
            )

    write_candidates_csv(
        rows
    )

    pattern_counts = Counter(
        row[
            "pattern"
        ]
        for row in rows
    )

    scope_counts = Counter(
        row[
            "scope_hint"
        ]
        for row in rows
    )

    unique_articles_by_pattern = {
        pattern:
            len(
                {
                    row[
                        "source_article"
                    ]
                    for row in rows
                    if row[
                        "pattern"
                    ]
                    == pattern
                }
            )
        for pattern in pattern_counts
    }

    for pattern_name, _ in patterns:
        print(
            f"{pattern_name}:",
            pattern_counts.get(
                pattern_name,
                0,
            ),
            "| source_articles:",
            unique_articles_by_pattern.get(
                pattern_name,
                0,
            ),
        )

    print()
    print("Scope hints:")

    for scope, count in sorted(
        scope_counts.items()
    ):
        print(
            f"  {scope}: {count}"
        )

    print()
    print("=" * 120)
    print("4. REPRESENTATIVE SAMPLES")
    print("=" * 120)

    grouped = defaultdict(
        list
    )

    for row in rows:
        grouped[
            row[
                "pattern"
            ]
        ].append(
            row
        )

    for pattern_name, _ in patterns:
        print()
        print(
            f"[{pattern_name}]"
        )

        samples = grouped.get(
            pattern_name,
            [],
        )[
            :8
        ]

        if not samples:
            print(
                "  no sample"
            )
            continue

        for row in samples:
            print(
                f"  Article {row['source_article']}"
                f" | {row['matched_text']!r}"
                f" | {row['scope_hint']}"
            )

            print(
                "   ",
                row[
                    "context"
                ],
            )

    print()
    print("=" * 120)
    print("5. TARGET P1-03 CONTRACT")
    print("=" * 120)

    target_contract = {
        "canonical_internal_address_model":
            (
                "Represent Article / paragraph / point / subparagraph / "
                "Part / Title / Chapter / Section / Annex as structured "
                "legal addresses."
            ),

        "absolute_reference_resolution":
            (
                "Resolve references such as Article 92(1)(a) without "
                "depending on the source Article."
            ),

        "relative_reference_resolution":
            (
                "Resolve paragraph 2 / point (b) / first subparagraph "
                "against the correct source context."
            ),

        "external_act_boundary":
            (
                "Do not incorrectly resolve Article 2 of Regulation (...) "
                "as a subdivision of the current CRR."
            ),

        "occurrence_provenance":
            (
                "Preserve source CELEX, source Article, matched text, span, "
                "address kind and resolution status."
            ),

        "graph_ready_edges":
            (
                "Produce canonical source-address -> target-address edges "
                "without requiring a RAG layer."
            ),
    }

    for key, description in target_contract.items():
        print(
            f"{key}: {description}"
        )

    print()
    print("=" * 120)
    print("6. BASELINE / RED ASSERTIONS")
    print("=" * 120)

    baseline_checks = {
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

        "article_candidates_exist":
            pattern_counts.get(
                "ARTICLE_EXPLICIT",
                0,
            )
            > 0,

        "relative_paragraph_candidates_exist":
            pattern_counts.get(
                "PARAGRAPH_RELATIVE",
                0,
            )
            > 0,

        "relative_point_candidates_exist":
            pattern_counts.get(
                "POINT_RELATIVE",
                0,
            )
            > 0,

        "subparagraph_candidates_exist":
            pattern_counts.get(
                "SUBPARAGRAPH_RELATIVE",
                0,
            )
            > 0,

        "structural_candidates_exist":
            pattern_counts.get(
                "STRUCTURE_REFERENCE",
                0,
            )
            > 0,

        "diagnostic_inventory_nonempty":
            len(
                rows
            )
            > 0,
    }

    for name, passed in baseline_checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    target_checks = {
        "legal_addresses_module_exists":
            legal_addresses_spec
            is not None,

        "internal_reference_api_exists":
            hasattr(
                chunking,
                "extract_internal_reference_occurrences",
            ),
    }

    for name, passed in target_checks.items():
        print(
            f"{name} => {'PASS' if passed else 'RED_EXPECTED'}"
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

        "candidate_count":
            len(
                rows
            ),

        "pattern_counts":
            dict(
                sorted(
                    pattern_counts.items()
                )
            ),

        "source_articles_by_pattern":
            dict(
                sorted(
                    unique_articles_by_pattern.items()
                )
            ),

        "scope_counts":
            dict(
                sorted(
                    scope_counts.items()
                )
            ),

        "capability":
            capability,

        "baseline_checks":
            baseline_checks,

        "target_checks":
            target_checks,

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
        "Candidate CSV:",
        CANDIDATES_CSV,
    )

    baseline_green = all(
        baseline_checks.values()
    )

    target_ready = all(
        target_checks.values()
    )

    if not baseline_green:
        print(
            "STATUS: RED - diagnostic baseline itself is invalid."
        )
        return 2

    if target_ready:
        print(
            "STATUS: GREEN - internal reference capability already exists."
        )
        return 0

    print(
        "STATUS: RED AS EXPECTED - no production internal legal-address engine exists."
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

    # Intentional RED phase.
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
