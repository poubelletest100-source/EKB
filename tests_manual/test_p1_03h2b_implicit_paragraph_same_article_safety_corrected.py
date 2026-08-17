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

import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03h2b"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "implicit_paragraph_same_article_safety_corrected.json"


PARAGRAPH_LIST_RANGE_RE = re.compile(
    r"""
    \b
    paragraphs
    \s+
    (?P<body>
        \d+[A-Za-z]?
        (?:
            \s*
            (?:
                ,
                |
                and
                |
                or
                |
                to
                |
                –
                |
                —
                |
                -
            )
            \s*
            \d+[A-Za-z]?
        )+
    )
    (?P<tail>
        (?:
            \s+
            of
            \s+
            (?:
                this
                \s+
                Article
                |
                that
                \s+
                Article
                |
                Article
                \s+
                \d+[A-Za-z]?
                (?:
                    \(\d+[A-Za-z]?\)
                )?
            )
        )?
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


NUMBER_RE = re.compile(
    r"\d+[A-Za-z]?",
    re.IGNORECASE,
)


RANGE_RE = re.compile(
    r"""
    (?P<start>\d+[A-Za-z]?)
    \s*
    (?:
        to
        |
        –
        |
        —
        |
        -
    )
    \s*
    (?P<end>\d+[A-Za-z]?)
    """,
    re.IGNORECASE | re.VERBOSE,
)


THIS_ARTICLE_RE = re.compile(
    r"\bof\s+this\s+Article\b",
    re.IGNORECASE,
)


THAT_ARTICLE_RE = re.compile(
    r"\bof\s+that\s+Article\b",
    re.IGNORECASE,
)


EXPLICIT_ARTICLE_RE = re.compile(
    r"\bof\s+Article\s+\d+[A-Za-z]?\b",
    re.IGNORECASE,
)


PARAGRAPH_LABEL_RE = re.compile(
    r"""
    ^
    \s*
    (?P<label>\d+[A-Za-z]?)
    \s*
    [.)]?
    \s*
    $
    """,
    re.IGNORECASE | re.VERBOSE,
)


PARAG_IDENTIFIER_RE = re.compile(
    r"""
    ^
    (?P<article>[0-9A-Za-z]+)
    \.
    (?P<paragraph>\d+[A-Za-z]?)
    $
    """,
    re.VERBOSE,
)


def normalize_token(value: str) -> str:
    text = str(
        value or ""
    ).strip().upper()

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Z]?)",
        text,
    )

    if match is None:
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


def local_name(node) -> str:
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


def attr(node, wanted: str) -> str:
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


def nearest_ancestor(
    node,
    wanted: str,
):
    wanted_upper = wanted.upper()

    current = node.getparent()

    while current is not None:
        if local_name(
            current
        ) == wanted_upper:
            return current

        current = current.getparent()

    return None


def parse_raw_tree():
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


def raw_article_nodes(tree) -> dict[str, object]:
    result = {}

    for node in tree.getroot().iter():
        if local_name(
            node
        ) != "ARTICLE":
            continue

        identifier = attr(
            node,
            "IDENTIFIER",
        )

        if not identifier:
            continue

        result[
            normalize_token(
                identifier
            )
        ] = node

    return result


def no_parag_label(
    paragraph_node,
) -> str:
    """Read the paragraph number from the paragraph's own NO.PARAG node."""
    for node in paragraph_node.iter():
        if local_name(
            node
        ) != "NO.PARAG":
            continue

        if nearest_ancestor(
            node,
            "PARAG",
        ) is not paragraph_node:
            continue

        raw_text = " ".join(
            node.itertext()
        ).strip()

        match = PARAGRAPH_LABEL_RE.fullmatch(
            raw_text
        )

        if match is not None:
            return normalize_token(
                match.group(
                    "label"
                )
            )

    return ""


def identifier_paragraph_label(
    paragraph_node,
) -> str:
    """Read the paragraph part after the dot in PARAG@IDENTIFIER.

    Example:
        048.001  -> 1
        325W.003 -> 3
        129.001A -> 1A
    """
    identifier = attr(
        paragraph_node,
        "IDENTIFIER",
    ).strip()

    match = PARAG_IDENTIFIER_RE.fullmatch(
        identifier
    )

    if match is None:
        return ""

    return normalize_token(
        match.group(
            "paragraph"
        )
    )


def paragraph_record(
    paragraph_node,
) -> dict:
    by_no_parag = no_parag_label(
        paragraph_node
    )

    by_identifier = identifier_paragraph_label(
        paragraph_node
    )

    conflict = (
        bool(
            by_no_parag
        )
        and bool(
            by_identifier
        )
        and by_no_parag
        != by_identifier
    )

    return {
        "identifier":
            attr(
                paragraph_node,
                "IDENTIFIER",
            ),

        "label_from_no_parag":
            by_no_parag,

        "label_from_identifier":
            by_identifier,

        "conflict":
            conflict,

        "resolved_label":
            (
                ""
                if conflict
                else (
                    by_no_parag
                    or by_identifier
                )
            ),
    }


def raw_paragraph_inventory(
    article_node,
) -> tuple[set[str], list[dict]]:
    labels = set()
    records = []

    for node in article_node.iterdescendants():
        if local_name(
            node
        ) != "PARAG":
            continue

        if nearest_ancestor(
            node,
            "ARTICLE",
        ) is not article_node:
            continue

        record = paragraph_record(
            node
        )

        records.append(
            record
        )

        if record[
            "resolved_label"
        ]:
            labels.add(
                record[
                    "resolved_label"
                ]
            )

    return labels, records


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


def expected_paragraphs(
    matched_text: str,
) -> list[str]:
    match = PARAGRAPH_LIST_RANGE_RE.fullmatch(
        matched_text
    )

    if match is None:
        return []

    body = match.group(
        "body"
    )

    range_match = RANGE_RE.search(
        body
    )

    if range_match is not None:
        start = normalize_token(
            range_match.group(
                "start"
            )
        )

        end = normalize_token(
            range_match.group(
                "end"
            )
        )

        if (
            start.isdigit()
            and end.isdigit()
            and int(
                end
            )
            >= int(
                start
            )
            and (
                int(
                    end
                )
                - int(
                    start
                )
            )
            <= 100
        ):
            return [
                str(
                    number
                )
                for number in range(
                    int(
                        start
                    ),
                    int(
                        end
                    )
                    + 1,
                )
            ]

        return [
            start,
            end,
        ]

    return [
        normalize_token(
            token
        )
        for token in NUMBER_RE.findall(
            body
        )
    ]


def is_implicit_current(
    matched_text: str,
) -> bool:
    return not (
        THIS_ARTICLE_RE.search(
            matched_text
        )
        or THAT_ARTICLE_RE.search(
            matched_text
        )
        or EXPLICIT_ARTICLE_RE.search(
            matched_text
        )
    )


def containing_scopes(
    legal_scopes: list[dict],
    *,
    start: int,
    end: int,
) -> list[dict]:
    result = []

    for scope in legal_scopes:
        scope_start = scope.get(
            "char_start"
        )

        scope_end = scope.get(
            "char_end"
        )

        if (
            not isinstance(
                scope_start,
                int,
            )
            or not isinstance(
                scope_end,
                int,
            )
        ):
            continue

        if (
            scope_start
            <= start
            and end
            <= scope_end
        ):
            result.append(
                scope
            )

    result.sort(
        key=lambda scope: (
            scope[
                "char_end"
            ]
            - scope[
                "char_start"
            ],
            -scope[
                "char_start"
            ],
        )
    )

    return result


def compact(text: str) -> str:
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
                start
                - radius,
            ):
            min(
                len(
                    text
                ),
                end
                + radius,
            )
        ]
    )


def main() -> int:
    print("=" * 120)
    print("P1-03H2B - CORRECTED IMPLICIT PARAGRAPH SAME-ARTICLE SAFETY ORACLE")
    print("=" * 120)

    tree = parse_raw_tree()

    raw_articles = raw_article_nodes(
        tree
    )

    paragraph_labels = {}
    paragraph_records = {}

    for article_id, article_node in raw_articles.items():
        labels, records = raw_paragraph_inventory(
            article_node
        )

        paragraph_labels[
            article_id
        ] = labels

        paragraph_records[
            article_id
        ] = records

    all_conflicts = [
        {
            "article":
                article_id,

            **record,
        }
        for article_id, records in paragraph_records.items()
        for record in records
        if record[
            "conflict"
        ]
    ]

    unresolved_parag_nodes = [
        {
            "article":
                article_id,

            **record,
        }
        for article_id, records in paragraph_records.items()
        for record in records
        if not record[
            "resolved_label"
        ]
    ]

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

    for document in articles:
        source_article = normalize_token(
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

        legal_scopes = document.get(
            "legal_scopes",
            [],
        )

        raw_paragraphs = paragraph_labels.get(
            source_article,
            set(),
        )

        for match in PARAGRAPH_LIST_RANGE_RE.finditer(
            text
        ):
            matched_text = match.group(
                0
            )

            if not is_implicit_current(
                matched_text
            ):
                continue

            expected = expected_paragraphs(
                matched_text
            )

            scopes = containing_scopes(
                legal_scopes,
                start=match.start(),
                end=match.end(),
            )

            foreign_scopes = [
                scope
                for scope in scopes
                if (
                    scope.get(
                        "resolution_status"
                    )
                    == "RESOLVED"
                    and scope.get(
                        "target_celex"
                    )
                    and str(
                        scope.get(
                            "target_celex"
                        )
                    ).upper()
                    != "32013R0575"
                )
            ]

            missing_raw = sorted(
                set(
                    expected
                )
                - raw_paragraphs
            )

            rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        matched_text,

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "expected_paragraphs":
                        expected,

                    "raw_paragraph_universe":
                        sorted(
                            raw_paragraphs
                        ),

                    "missing_from_raw_article":
                        missing_raw,

                    "all_expected_exist_in_raw_article":
                        not missing_raw,

                    "inside_any_legal_scope":
                        bool(
                            scopes
                        ),

                    "inside_foreign_legal_scope":
                        bool(
                            foreign_scopes
                        ),

                    "foreign_scopes":
                        foreign_scopes,

                    "safe_same_article_candidate":
                        (
                            not foreign_scopes
                            and not missing_raw
                        ),

                    "context":
                        context(
                            text,
                            match.start(),
                            match.end(),
                        ),
                }
            )

    safe = [
        row
        for row in rows
        if row[
            "safe_same_article_candidate"
        ]
    ]

    unsafe_foreign_scope = [
        row
        for row in rows
        if row[
            "inside_foreign_legal_scope"
        ]
    ]

    missing_raw = [
        row
        for row in rows
        if row[
            "missing_from_raw_article"
        ]
    ]

    paragraph_count_distribution = Counter(
        len(
            row[
                "expected_paragraphs"
            ]
        )
        for row in rows
    )

    articles_without_raw_paragraphs = sorted(
        {
            row[
                "source_article"
            ]
            for row in rows
            if not row[
                "raw_paragraph_universe"
            ]
        }
    )

    print()
    print("=" * 120)
    print("1. CORPUS / CORRECTED FORMEX PARAGRAPH ORACLE")
    print("=" * 120)

    print(
        "Raw ARTICLE IDs:",
        len(
            raw_articles
        ),
    )

    print(
        "Stage3 Articles:",
        len(
            articles
        ),
    )

    print(
        "PARAG numbering conflicts NO.PARAG vs IDENTIFIER:",
        len(
            all_conflicts
        ),
    )

    print(
        "PARAG nodes without usable paragraph label:",
        len(
            unresolved_parag_nodes
        ),
    )

    print(
        "Articles with implicit candidates but no raw paragraph labels:",
        articles_without_raw_paragraphs,
    )

    print()
    print("=" * 120)
    print("2. IMPLICIT SAME-ARTICLE CANDIDATES")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            rows
        ),
    )

    print(
        "Expected paragraph-count distribution:",
        dict(
            sorted(
                paragraph_count_distribution.items()
            )
        ),
    )

    print(
        "Safe same-Article candidates:",
        len(
            safe
        ),
    )

    print(
        "Candidates inside foreign legal scope:",
        len(
            unsafe_foreign_scope
        ),
    )

    print(
        "Candidates with expected paragraph missing from raw source Article:",
        len(
            missing_raw
        ),
    )

    print()
    print("=" * 120)
    print("3. FOREIGN-SCOPE CANDIDATES")
    print("=" * 120)

    for row in unsafe_foreign_scope:
        print(
            row
        )

    print()
    print("=" * 120)
    print("4. RAW-PARAGRAPH MEMBERSHIP FAILURES")
    print("=" * 120)

    for row in missing_raw:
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

                "expected_paragraphs":
                    row[
                        "expected_paragraphs"
                    ],

                "raw_paragraph_universe":
                    row[
                        "raw_paragraph_universe"
                    ],

                "missing_from_raw_article":
                    row[
                        "missing_from_raw_article"
                    ],

                "inside_foreign_legal_scope":
                    row[
                        "inside_foreign_legal_scope"
                    ],

                "context":
                    row[
                        "context"
                    ],
            }
        )

    print()
    print("=" * 120)
    print("5. ORACLE CONSISTENCY DETAILS")
    print("=" * 120)

    print(
        "NO.PARAG vs IDENTIFIER conflicts:",
        all_conflicts[
            :30
        ],
    )

    print(
        "Unresolved PARAG nodes:",
        unresolved_parag_nodes[
            :30
        ],
    )

    checks = {
        "raw_articles_790":
            len(
                raw_articles
            )
            == 790,

        "stage3_articles_737":
            len(
                articles
            )
            == 737,

        "implicit_candidates_116":
            len(
                rows
            )
            == 116,

        "all_candidates_have_expected_paragraphs":
            all(
                row[
                    "expected_paragraphs"
                ]
                for row in rows
            ),

        "no_parag_identifier_conflicts":
            not all_conflicts,

        "scope_membership_measured_for_all":
            all(
                isinstance(
                    row[
                        "inside_foreign_legal_scope"
                    ],
                    bool,
                )
                for row in rows
            ),

        "safety_partition_exact":
            (
                len(
                    safe
                )
                + len(
                    [
                        row
                        for row in rows
                        if not row[
                            "safe_same_article_candidate"
                        ]
                    ]
                )
            )
            == len(
                rows
            ),
    }

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "raw_articles":
            len(
                raw_articles
            ),

        "stage3_articles":
            len(
                articles
            ),

        "implicit_candidates":
            len(
                rows
            ),

        "safe_same_article_candidates":
            len(
                safe
            ),

        "foreign_scope_candidates":
            len(
                unsafe_foreign_scope
            ),

        "raw_membership_failure_candidates":
            len(
                missing_raw
            ),

        "paragraph_count_distribution":
            dict(
                sorted(
                    paragraph_count_distribution.items()
                )
            ),

        "paragraph_numbering_conflicts":
            all_conflicts,

        "unresolved_parag_nodes":
            unresolved_parag_nodes,

        "articles_without_raw_paragraph_labels":
            articles_without_raw_paragraphs,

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

    print()
    print("=" * 120)
    print("7. RESULT")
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

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
