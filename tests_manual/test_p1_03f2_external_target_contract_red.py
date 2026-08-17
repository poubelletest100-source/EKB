from __future__ import annotations

from collections import Counter
import inspect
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


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    return text.lstrip("0") or "0"


def canonical_celex(value: str) -> str:
    text = str(value or "").strip().upper()

    consolidated = re.fullmatch(
        r"0(?P<year>\d{4})(?P<type>[RLD])(?P<number>\d{4})(?:-\d{8})?",
        text,
    )

    if consolidated is not None:
        return (
            "3"
            + consolidated.group("year")
            + consolidated.group("type")
            + consolidated.group("number")
        )

    return text


def overlap(
    occurrence,
    start: int,
    end: int,
) -> bool:
    return not (
        occurrence.char_end <= start
        or end <= occurrence.char_start
    )


def occurrence_act_type(matched_text: str) -> str:
    match = ACT_TYPE_RE.search(
        str(matched_text or "")
    )
    if match is None:
        return ""
    return match.group(1).upper()


def effective_source_for_span(
    *,
    host_celex: str,
    legal_scopes: list[dict],
    start: int,
    end: int,
) -> str:
    containing = []

    for scope in legal_scopes:
        scope_start = scope.get("char_start")
        scope_end = scope.get("char_end")

        if not isinstance(scope_start, int) or not isinstance(scope_end, int):
            continue

        if (
            scope_start <= start
            and end <= scope_end
            and str(
                scope.get("resolution_status", "")
            ).upper()
            == "RESOLVED"
            and scope.get("target_celex")
        ):
            containing.append(scope)

    if not containing:
        return canonical_celex(host_celex)

    innermost = min(
        containing,
        key=lambda scope: (
            scope["char_end"] - scope["char_start"],
            -scope["char_start"],
        ),
    )

    return canonical_celex(
        str(innermost["target_celex"])
    )


def resolve_that_target(
    text: str,
    *,
    candidate_start: int,
    act_type: str,
    source_article: str,
    effective_source_celex: str,
) -> str:
    paragraph_start = text.rfind(
        "\n",
        0,
        candidate_start,
    )

    if paragraph_start < 0:
        paragraph_start = 0
    else:
        paragraph_start += 1

    for start in (
        paragraph_start,
        max(0, candidate_start - 800),
    ):
        prefix = text[
            start:
            candidate_start
        ]

        refs = legal_references.extract_reference_occurrences(
            prefix,
            source_celex=effective_source_celex,
            source_article=source_article,
        )

        matching = [
            occurrence
            for occurrence in refs
            if (
                not occurrence.is_self_reference
                and occurrence_act_type(
                    occurrence.matched_text
                )
                == act_type.upper()
            )
        ]

        if matching:
            nearest = max(
                matching,
                key=lambda occurrence: (
                    occurrence.char_end,
                    occurrence.char_start,
                ),
            )
            return nearest.target_celex

    return ""


def resolve_coordinated_target(
    text: str,
    *,
    start: int,
    end: int,
    source_article: str,
    effective_source_celex: str,
) -> str:
    phrase = text[
        start:
        min(
            len(text),
            end + 220,
        )
    ]

    refs = legal_references.extract_reference_occurrences(
        phrase,
        source_celex=effective_source_celex,
        source_article=source_article,
    )

    external = [
        occurrence
        for occurrence in refs
        if not occurrence.is_self_reference
    ]

    if not external:
        return ""

    return min(
        external,
        key=lambda occurrence: (
            occurrence.char_start,
            occurrence.char_end,
        ),
    ).target_celex


def main() -> int:
    print("=" * 120)
    print("P1-03F2 - EXTERNAL TARGET CELEX + PHRASE-SCOPE CONTRACT RED")
    print("=" * 120)

    articles = parse_articles()

    occurrence_fields = {
        name
        for name in getattr(
            legal_addresses.InternalReferenceOccurrence,
            "__dataclass_fields__",
            {},
        )
    }

    has_external_target_celex = (
        "external_target_celex"
        in occurrence_fields
    )

    print()
    print("=" * 120)
    print("1. CURRENT API CAPABILITY")
    print("=" * 120)

    print(
        "extract_internal_reference_occurrences signature:",
        inspect.signature(
            legal_addresses.extract_internal_reference_occurrences
        ),
    )

    print(
        "InternalReferenceOccurrence.external_target_celex exists:",
        has_external_target_celex,
    )

    that_rows = []
    coordinated_rows = []
    this_rows = []
    total_occurrences = 0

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

        host_celex = "32013R0575"

        text = str(
            document.get(
                "text",
                "",
            )
        )

        legal_scopes = document.get(
            "legal_scopes",
            [],
        )

        occurrences = legal_addresses.extract_internal_reference_occurrences(
            text,
            source_celex=host_celex,
            source_article=source_article,
            legal_scopes=legal_scopes,
        )

        total_occurrences += len(
            occurrences
        )

        for regex in (
            THAT_EXTERNAL_RE,
            NESTED_THAT_EXTERNAL_RE,
        ):
            for match in regex.finditer(
                text
            ):
                effective_source = effective_source_for_span(
                    host_celex=host_celex,
                    legal_scopes=legal_scopes,
                    start=match.start(),
                    end=match.end(),
                )

                expected_target = resolve_that_target(
                    text,
                    candidate_start=match.start(),
                    act_type=match.group("act_type"),
                    source_article=source_article,
                    effective_source_celex=effective_source,
                )

                overlapping_occurrences = [
                    occurrence
                    for occurrence in occurrences
                    if overlap(
                        occurrence,
                        match.start(),
                        match.end(),
                    )
                ]

                that_rows.append(
                    {
                        "source_article":
                            source_article,

                        "matched_text":
                            match.group(0),

                        "char_start":
                            match.start(),

                        "char_end":
                            match.end(),

                        "effective_source_celex":
                            effective_source,

                        "expected_target_celex":
                            expected_target,

                        "occurrences":
                            overlapping_occurrences,
                    }
                )

        for match in COORDINATED_EXTERNAL_RE.finditer(
            text
        ):
            effective_source = effective_source_for_span(
                host_celex=host_celex,
                legal_scopes=legal_scopes,
                start=match.start(),
                end=match.end(),
            )

            expected_target = resolve_coordinated_target(
                text,
                start=match.start(),
                end=match.end(),
                source_article=source_article,
                effective_source_celex=effective_source,
            )

            coordinated_rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(0),

                    "first_article":
                        match.group("first"),

                    "second_article":
                        match.group("second"),

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "expected_target_celex":
                        expected_target,

                    "occurrences":
                        [
                            occurrence
                            for occurrence in occurrences
                            if overlap(
                                occurrence,
                                match.start(),
                                match.end(),
                            )
                        ],
                }
            )

        for match in THIS_REGULATION_RE.finditer(
            text
        ):
            this_rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(0),

                    "occurrences":
                        [
                            occurrence
                            for occurrence in occurrences
                            if overlap(
                                occurrence,
                                match.start(),
                                match.end(),
                            )
                        ],
                }
            )

    expected_that_targets = Counter(
        row[
            "expected_target_celex"
        ]
        for row in that_rows
    )

    expected_coordinated_targets = Counter(
        row[
            "expected_target_celex"
        ]
        for row in coordinated_rows
    )

    current_that_resolved = sum(
        1
        for row in that_rows
        if any(
            occurrence.resolution_status
            == legal_addresses.RESOLVED
            for occurrence in row[
                "occurrences"
            ]
        )
    )

    current_coordinated_resolved = sum(
        1
        for row in coordinated_rows
        if any(
            occurrence.resolution_status
            == legal_addresses.RESOLVED
            for occurrence in row[
                "occurrences"
            ]
        )
    )

    print()
    print("=" * 120)
    print("2. INDEPENDENT TARGET ORACLE")
    print("=" * 120)

    print(
        "'of that ...' candidates:",
        len(
            that_rows
        ),
    )

    print(
        "'of that ...' expected target distribution:",
        dict(
            sorted(
                expected_that_targets.items()
            )
        ),
    )

    print(
        "'of that ...' with current RESOLVED overlap:",
        current_that_resolved,
    )

    print(
        "Coordinated candidates:",
        len(
            coordinated_rows
        ),
    )

    print(
        "Coordinated expected target distribution:",
        dict(
            sorted(
                expected_coordinated_targets.items()
            )
        ),
    )

    print(
        "Coordinated with current RESOLVED overlap:",
        current_coordinated_resolved,
    )

    print(
        "'of this Regulation' candidates:",
        len(
            this_rows
        ),
    )

    print(
        "Total current occurrences with legal scopes:",
        total_occurrences,
    )

    oracle_checks = {
        "articles_737":
            len(
                articles
            )
            == 737,

        "total_occurrences_4739":
            total_occurrences
            == 4739,

        "that_candidates_37":
            len(
                that_rows
            )
            == 37,

        "that_targets_all_bound":
            all(
                row[
                    "expected_target_celex"
                ]
                for row in that_rows
            ),

        "that_target_distribution_exact":
            expected_that_targets
            == Counter(
                {
                    "32009L0138": 8,
                    "32010R1093": 2,
                    "32012R0648": 7,
                    "32013L0036": 3,
                    "32013R0575": 8,
                    "32014L0059": 4,
                    "32014R0909": 2,
                    "32019L2162": 3,
                }
            ),

        "that_current_resolved_29":
            current_that_resolved
            == 29,

        "coordinated_candidates_8":
            len(
                coordinated_rows
            )
            == 8,

        "coordinated_targets_all_bound":
            all(
                row[
                    "expected_target_celex"
                ]
                for row in coordinated_rows
            ),

        "coordinated_target_distribution_exact":
            expected_coordinated_targets
            == Counter(
                {
                    "32006L0048": 1,
                    "32009R1060": 1,
                    "32013L0036": 1,
                    "32014L0059": 3,
                    "32014R0909": 2,
                }
            ),

        "coordinated_current_resolved_8":
            current_coordinated_resolved
            == 8,

        "this_regulation_candidates_90":
            len(
                this_rows
            )
            == 90,
    }

    for name, passed in oracle_checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    if not all(
        oracle_checks.values()
    ):
        print()
        print(
            "STATUS: INVALID RED - independent oracle did not reproduce F1B."
        )
        return 2

    print()
    print("=" * 120)
    print("3. TARGET PRODUCTION CONTRACT")
    print("=" * 120)

    print(
        "Occurrence model must add optional external_target_celex."
    )

    print(
        "For every 'of that ...' phrase, overlapping external occurrence(s) "
        "must expose the independently bound target CELEX."
    )

    print(
        "No 'of that ...' phrase may retain a host-act RESOLVED overlap."
    )

    print(
        "For coordinated external phrases, the currently host-RESOLVED first member "
        "must be externalized to the same CELEX as the explicit final act."
    )

    print(
        "The 90 'of this Regulation' candidates must retain at least one RESOLVED current-act occurrence."
    )

    if not has_external_target_celex:
        print()
        print("=" * 120)
        print("4. RESULT")
        print("=" * 120)

        print(
            "STATUS: RED AS EXPECTED - external_target_celex is not yet represented."
        )

        print(
            "Production code modified by this test: False"
        )

        print(
            "Network used: False"
        )

        print("=" * 120)
        print("FIN")
        print("=" * 120)

        return 1

    # Future GREEN assertions.
    that_failures = []

    for row in that_rows:
        target = row[
            "expected_target_celex"
        ]

        occurrences = row[
            "occurrences"
        ]

        host_resolved = [
            occurrence
            for occurrence in occurrences
            if occurrence.resolution_status
            == legal_addresses.RESOLVED
        ]

        correctly_targeted = [
            occurrence
            for occurrence in occurrences
            if (
                occurrence.resolution_status
                == legal_addresses.EXTERNAL_ACT
                and occurrence.external_target_celex
                == target
            )
        ]

        if (
            host_resolved
            or not correctly_targeted
        ):
            that_failures.append(
                {
                    "source_article":
                        row[
                            "source_article"
                        ],

                    "matched_text":
                        row[
                            "matched_text"
                        ],

                    "expected_target_celex":
                        target,

                    "host_resolved_count":
                        len(
                            host_resolved
                        ),

                    "correct_target_count":
                        len(
                            correctly_targeted
                        ),
                }
            )

    coordinated_failures = []

    for row in coordinated_rows:
        target = row[
            "expected_target_celex"
        ]

        occurrences = row[
            "occurrences"
        ]

        host_resolved = [
            occurrence
            for occurrence in occurrences
            if occurrence.resolution_status
            == legal_addresses.RESOLVED
        ]

        correctly_targeted = [
            occurrence
            for occurrence in occurrences
            if (
                occurrence.resolution_status
                == legal_addresses.EXTERNAL_ACT
                and occurrence.external_target_celex
                == target
            )
        ]

        if (
            host_resolved
            or not correctly_targeted
        ):
            coordinated_failures.append(
                {
                    "source_article":
                        row[
                            "source_article"
                        ],

                    "matched_text":
                        row[
                            "matched_text"
                        ],

                    "expected_target_celex":
                        target,

                    "host_resolved_count":
                        len(
                            host_resolved
                        ),

                    "correct_target_count":
                        len(
                            correctly_targeted
                        ),
                }
            )

    this_failures = []

    for row in this_rows:
        resolved_current = [
            occurrence
            for occurrence in row[
                "occurrences"
            ]
            if occurrence.resolution_status
            == legal_addresses.RESOLVED
        ]

        incorrectly_external_targeted = [
            occurrence
            for occurrence in row[
                "occurrences"
            ]
            if getattr(
                occurrence,
                "external_target_celex",
                "",
            )
        ]

        if (
            not resolved_current
            or incorrectly_external_targeted
        ):
            this_failures.append(
                {
                    "source_article":
                        row[
                            "source_article"
                        ],

                    "matched_text":
                        row[
                            "matched_text"
                        ],

                    "resolved_count":
                        len(
                            resolved_current
                        ),

                    "external_targeted_count":
                        len(
                            incorrectly_external_targeted
                        ),
                }
            )

    article_520_that = [
        row
        for row in that_rows
        if row[
            "source_article"
        ]
        == "520"
    ]

    article_520_scope_target_split_ok = all(
        any(
            occurrence.effective_scope_celex
            == "32012R0648"
            and occurrence.external_target_celex
            == "32013R0575"
            for occurrence in row[
                "occurrences"
            ]
        )
        for row in article_520_that
    )

    checks = {
        "external_target_celex_field_exists":
            has_external_target_celex,

        "that_all_37_correctly_externalized_and_targeted":
            not that_failures,

        "coordinated_all_8_correctly_externalized_and_targeted":
            not coordinated_failures,

        "article_520_effective_source_vs_external_target_distinct":
            article_520_scope_target_split_ok,

        "this_regulation_all_90_protected":
            not this_failures,
    }

    print()
    print("=" * 120)
    print("4. FUNCTIONAL ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    if that_failures:
        print(
            "That failures:",
            that_failures[
                :20
            ],
        )

    if coordinated_failures:
        print(
            "Coordinated failures:",
            coordinated_failures[
                :20
            ],
        )

    if this_failures:
        print(
            "This-Regulation failures:",
            this_failures[
                :20
            ],
        )

    overall = all(
        checks.values()
    )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)

    print(
        "Overall:",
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
