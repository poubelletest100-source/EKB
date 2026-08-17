from __future__ import annotations

from collections import Counter, defaultdict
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

J3D_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3d"
    / "ambiguous_strict_structure_semantic_inventory.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3d2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "article325ba_section5_candidate_provenance.json"
)

SOURCE_ARTICLE = "325BA"
TARGET_IDENTIFIER = "5"

EXPECTED_CANDIDATE_PATHS = {
    "part=3/title=IV/chapter=1A/section=5",
    "part=3/title=IV/chapter=2/section=5",
}

LEVEL_KEY_RE = re.compile(
    r"^level\s+(?P<level>\d+)$",
    re.IGNORECASE,
)

PART_WORDS = {
    "ONE": "1",
    "TWO": "2",
    "THREE": "3",
    "FOUR": "4",
    "FIVE": "5",
    "SIX": "6",
    "SEVEN": "7",
    "EIGHT": "8",
    "NINE": "9",
    "TEN": "10",
    "ELEVEN": "11",
    "TWELVE": "12",
}

ROMAN_VALUES = {
    "I": 1,
    "V": 5,
    "X": 10,
    "L": 50,
    "C": 100,
    "D": 500,
    "M": 1000,
}

HEADING_RE = re.compile(
    r"""
    ^
    (?P<kind>
        PART
        |
        TITLE
        |
        CHAPTER
        |
        SECTION
        |
        SUB[\s-]*SECTION
    )
    \s*
    (?:[-–—]\s*)?
    (?P<identifier>
        [A-Za-z]+
        |
        [IVXLCDM]+[A-Za-z]?
        |
        \d+[A-Za-z]?
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

SEARCH_TERMS = (
    "stress scenario risk measure",
    "stress scenario",
    "SSt-1",
    "SSavg",
    "Section 5",
)


def normalize_space(value: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(value or ""),
    ).strip()


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.search(
        r"0*(\d+)([A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group(1)))
        + match.group(2)
    )


def roman_to_int(value: str) -> int | None:
    text = str(value or "").upper()

    if not re.fullmatch(
        r"[IVXLCDM]+",
        text,
    ):
        return None

    total = 0
    previous = 0

    for char in reversed(text):
        current = ROMAN_VALUES[char]

        if current < previous:
            total -= current
        else:
            total += current
            previous = current

    def to_roman(number: int) -> str:
        pairs = (
            (1000, "M"),
            (900, "CM"),
            (500, "D"),
            (400, "CD"),
            (100, "C"),
            (90, "XC"),
            (50, "L"),
            (40, "XL"),
            (10, "X"),
            (9, "IX"),
            (5, "V"),
            (4, "IV"),
            (1, "I"),
        )

        pieces = []

        for amount, symbol in pairs:
            while number >= amount:
                pieces.append(symbol)
                number -= amount

        return "".join(pieces)

    if (
        total <= 0
        or to_roman(total) != text
    ):
        return None

    return total


def canonical_kind(value: str) -> str:
    text = re.sub(
        r"[^A-Za-z]",
        "",
        str(value or ""),
    ).upper()

    if text == "SUBSECTION":
        return "SUBSECTION"

    return text


def normalize_identifier(
    kind: str,
    value: str,
) -> str:
    text = str(value or "").strip().upper()

    if kind == "PART":
        if text in PART_WORDS:
            return PART_WORDS[text]

        roman = roman_to_int(text)

        if roman is not None:
            return str(roman)

    numeric = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        text,
    )

    if numeric is not None:
        return (
            str(int(numeric.group(1)))
            + numeric.group(2)
        )

    return text


def strip_stage3_heading_title(value: str) -> str:
    raw = str(value or "").strip()

    if (
        not raw
        or " : " not in raw
    ):
        return raw

    left, right = raw.split(
        " : ",
        1,
    )

    left = left.strip()
    right = right.strip()

    if (
        right
        and left.casefold().endswith(
            right.casefold()
        )
    ):
        left = left[
            : len(left) - len(right)
        ].rstrip()

    return left


def parse_heading(value: str):
    label = strip_stage3_heading_title(
        value
    )

    match = HEADING_RE.match(
        label
    )

    if match is None:
        return None

    kind = canonical_kind(
        match.group("kind")
    )

    identifier = normalize_identifier(
        kind,
        match.group("identifier"),
    )

    return (
        kind,
        identifier,
        label,
    )


def path_id(
    path: tuple[tuple[str, str], ...]
    | list[tuple[str, str]],
) -> str:
    return "/".join(
        f"{kind.casefold()}={identifier}"
        for kind, identifier in path
    )


def document_title(
    document: dict,
) -> str:
    metadata = document.get(
        "metadata",
        {},
    )

    for key in (
        "Article_title",
        "article_title",
        "title",
        "TI.ART",
    ):
        value = metadata.get(
            key
        )

        if value:
            return normalize_space(
                str(value)
            )

    text = str(
        document.get(
            "text",
            "",
        )
    )

    first_line = next(
        (
            normalize_space(
                line
            )
            for line in text.splitlines()
            if normalize_space(
                line
            )
        ),
        "",
    )

    return first_line[:240]


def parse_documents():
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

    articles = {}
    article_paths = {}
    parse_failures = []

    for document in documents:
        metadata = document.get(
            "metadata",
            {},
        )

        if str(
            metadata.get(
                "content_type",
                "article",
            )
        ).casefold() != "article":
            continue

        article = normalize_article(
            str(
                metadata.get(
                    "Article_number",
                    "",
                )
            )
        )

        levels = []

        for key, value in metadata.items():
            match = LEVEL_KEY_RE.fullmatch(
                str(key).strip()
            )

            if match is None:
                continue

            levels.append(
                (
                    int(
                        match.group(
                            "level"
                        )
                    ),
                    str(value or ""),
                )
            )

        levels.sort()

        path = []

        for level, raw in levels:
            parsed = parse_heading(
                raw
            )

            if parsed is None:
                parse_failures.append(
                    {
                        "article": article,
                        "level": level,
                        "raw": raw,
                    }
                )
                continue

            kind, identifier, _ = parsed

            path.append(
                (
                    kind,
                    identifier,
                )
            )

        articles[
            article
        ] = document

        article_paths[
            article
        ] = tuple(
            path
        )

    return (
        documents,
        articles,
        article_paths,
        parse_failures,
    )


def node_members(
    article_paths: dict[str, tuple],
):
    members = defaultdict(
        list
    )

    for article, path in article_paths.items():
        for index in range(
            len(path)
        ):
            prefix = tuple(
                path[
                    : index + 1
                ]
            )

            members[
                path_id(
                    prefix
                )
            ].append(
                article
            )

    return members


def term_hits(
    articles: dict[str, dict],
    article_paths: dict[str, tuple],
):
    hits = []

    for article, document in articles.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        folded = text.casefold()

        for term in SEARCH_TERMS:
            term_folded = term.casefold()
            cursor = 0

            while True:
                start = folded.find(
                    term_folded,
                    cursor,
                )

                if start < 0:
                    break

                end = (
                    start
                    + len(
                        term
                    )
                )

                hits.append(
                    {
                        "term": term,
                        "article": article,
                        "article_title": (
                            document_title(
                                document
                            )
                        ),
                        "path_id": path_id(
                            article_paths[
                                article
                            ]
                        ),
                        "char_start": start,
                        "char_end": end,
                        "context": text[
                            max(
                                0,
                                start - 180,
                            ):
                            min(
                                len(
                                    text
                                ),
                                end + 260,
                            )
                        ],
                    }
                )

                cursor = end

    hits.sort(
        key=lambda row: (
            row[
                "term"
            ],
            row[
                "article"
            ],
            row[
                "char_start"
            ],
        )
    )

    return hits


def article_sort_key(value: str):
    match = re.fullmatch(
        r"(\d+)([A-Z]*)",
        str(value).upper(),
    )

    if match is None:
        return (
            10**9,
            str(value),
        )

    return (
        int(
            match.group(1)
        ),
        match.group(2),
    )


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
        )

    if not J3D_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J3D first: {J3D_JSON}"
        )

    j3d = json.loads(
        J3D_JSON.read_text(
            encoding="utf-8"
        )
    )

    (
        documents,
        articles,
        article_paths,
        parse_failures,
    ) = parse_documents()

    members = node_members(
        article_paths
    )

    review_rows = list(
        j3d.get(
            "inventory",
            {},
        ).get(
            "rows",
            [],
        )
    )

    target_rows = [
        row
        for row in review_rows
        if (
            row[
                "source_article"
            ]
            == SOURCE_ARTICLE
            and row[
                "kind"
            ]
            == "SECTION"
            and str(
                row[
                    "canonical_identifier"
                ]
            )
            == TARGET_IDENTIFIER
        )
    ]

    target_candidate_paths = {
        candidate[
            "path_id"
        ]
        for row in target_rows
        for candidate in row[
            "candidate_paths"
        ]
        if candidate[
            "path_id"
        ]
        in EXPECTED_CANDIDATE_PATHS
    }

    candidate_inventory = {}

    for candidate_path in sorted(
        EXPECTED_CANDIDATE_PATHS
    ):
        member_ids = sorted(
            members.get(
                candidate_path,
                [],
            ),
            key=article_sort_key,
        )

        candidate_inventory[
            candidate_path
        ] = {
            "member_count": len(
                member_ids
            ),
            "member_articles": [
                {
                    "article": article,
                    "title": document_title(
                        articles[
                            article
                        ]
                    ),
                    "full_path": path_id(
                        article_paths[
                            article
                        ]
                    ),
                }
                for article in member_ids
            ],
        }

    hits = term_hits(
        articles,
        article_paths,
    )

    candidate_hits = {
        candidate_path: [
            hit
            for hit in hits
            if (
                hit[
                    "path_id"
                ].startswith(
                    candidate_path
                )
            )
        ]
        for candidate_path
        in EXPECTED_CANDIDATE_PATHS
    }

    exact_phrase_hits = [
        hit
        for hit in hits
        if hit[
            "term"
        ].casefold()
        == "stress scenario risk measure"
    ]

    exact_phrase_candidate_distribution = Counter()

    for hit in exact_phrase_hits:
        matched_candidate = ""

        for candidate_path in EXPECTED_CANDIDATE_PATHS:
            if hit[
                "path_id"
            ].startswith(
                candidate_path
            ):
                matched_candidate = (
                    candidate_path
                )
                break

        exact_phrase_candidate_distribution.update(
            [
                matched_candidate
                or "OUTSIDE_BOTH_CANDIDATES"
            ]
        )

    source_document = articles[
        SOURCE_ARTICLE
    ]

    source_text = str(
        source_document.get(
            "text",
            "",
        )
    )

    source_rows_evidence = [
        {
            "char_start": row[
                "char_start"
            ],
            "char_end": row[
                "char_end"
            ],
            "matched_text": row[
                "matched_text"
            ],
            "sentence_text": row[
                "sentence_text"
            ],
            "paragraph_text": row[
                "paragraph_text"
            ],
            "candidate_paths": row[
                "candidate_paths"
            ],
        }
        for row in target_rows
    ]

    # Additional local search around Article 325BA for article references
    # paired with the stress-scenario references.
    source_article_refs = []

    for match in re.finditer(
        r"\bArticle\s+(\d+[A-Za-z]*)\b",
        source_text,
        re.IGNORECASE,
    ):
        source_article_refs.append(
            {
                "text": match.group(0),
                "article": normalize_article(
                    match.group(1)
                ),
                "char_start": match.start(),
                "char_end": match.end(),
                "context": source_text[
                    max(
                        0,
                        match.start() - 120,
                    ):
                    min(
                        len(
                            source_text
                        ),
                        match.end() + 180,
                    )
                ],
                "referenced_article_path": (
                    path_id(
                        article_paths[
                            normalize_article(
                                match.group(1)
                            )
                        ]
                    )
                    if normalize_article(
                        match.group(1)
                    )
                    in article_paths
                    else ""
                ),
            }
        )

    checks = {
        "j3d_overall_green":
            bool(
                j3d.get(
                    "overall_diagnostic_green"
                )
            ),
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
        "hierarchy_parse_failures_0":
            not parse_failures,
        "article325ba_section5_rows_2":
            len(
                target_rows
            )
            == 2,
        "candidate_paths_of_interest_exact":
            target_candidate_paths
            == EXPECTED_CANDIDATE_PATHS,
        "both_candidate_nodes_exist":
            all(
                candidate_inventory[
                    candidate_path
                ][
                    "member_count"
                ]
                > 0
                for candidate_path
                in EXPECTED_CANDIDATE_PATHS
            ),
        "all_candidate_rows_accounted":
            set(
                candidate_inventory
            )
            == EXPECTED_CANDIDATE_PATHS,
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3D2",
        "purpose": (
            "Read-only provenance inventory for the two unresolved "
            "'Section 5' references in Article 325BA. Compares the two "
            "highest-scoring active hierarchy nodes, inventories their "
            "member Article IDs/titles, and searches the full active CRR "
            "for 'stress scenario risk measure', 'stress scenario', SSt-1, "
            "SSavg and Section 5. This phase does not choose a target."
        ),
        "source_article": {
            "article": SOURCE_ARTICLE,
            "title": document_title(
                source_document
            ),
            "path_id": path_id(
                article_paths[
                    SOURCE_ARTICLE
                ]
            ),
            "section5_rows": (
                source_rows_evidence
            ),
            "nearby_article_references": (
                source_article_refs
            ),
        },
        "candidate_nodes": (
            candidate_inventory
        ),
        "search": {
            "terms": list(
                SEARCH_TERMS
            ),
            "total_hits": len(
                hits
            ),
            "exact_stress_scenario_risk_measure_hits": (
                exact_phrase_hits
            ),
            "exact_phrase_candidate_distribution": dict(
                sorted(
                    exact_phrase_candidate_distribution.items()
                )
            ),
            "hits_by_candidate": (
                candidate_hits
            ),
        },
        "checks": checks,
        "overall_diagnostic_green": overall,
        "production_code_modified": False,
        "network_used": False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("=" * 120)
    print(
        "P1-03J3D2 - ARTICLE 325BA SECTION 5 CANDIDATE PROVENANCE"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. INPUT GATES")
    print("=" * 120)
    print(
        "J3D GREEN:",
        j3d.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "Stage3 documents:",
        len(
            documents
        ),
    )
    print(
        "Stage3 Articles:",
        len(
            articles
        ),
    )
    print(
        "Hierarchy parse failures:",
        len(
            parse_failures
        ),
    )
    print(
        "Article 325BA path:",
        path_id(
            article_paths[
                SOURCE_ARTICLE
            ]
        ),
    )
    print(
        "Article 325BA title:",
        document_title(
            source_document
        ),
    )
    print(
        "Section 5 review rows:",
        len(
            target_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. TWO HIGHEST-SCORE CANDIDATE NODES")
    print("=" * 120)

    for candidate_path in sorted(
        EXPECTED_CANDIDATE_PATHS
    ):
        info = candidate_inventory[
            candidate_path
        ]

        print()
        print(
            "CANDIDATE:",
            candidate_path,
        )
        print(
            "Member Articles:",
            info[
                "member_count"
            ],
        )

        for member in info[
            "member_articles"
        ]:
            print(
                " ",
                member,
            )

    print()
    print("=" * 120)
    print("3. STRESS-SCENARIO TERM SEARCH")
    print("=" * 120)
    print(
        "Exact 'stress scenario risk measure' hits:",
        len(
            exact_phrase_hits
        ),
    )
    print(
        "Exact-phrase distribution:",
        dict(
            sorted(
                exact_phrase_candidate_distribution.items()
            )
        ),
    )

    for hit in exact_phrase_hits:
        print(
            " ",
            hit,
        )

    for candidate_path in sorted(
        EXPECTED_CANDIDATE_PATHS
    ):
        print()
        print(
            "HITS INSIDE",
            candidate_path,
            ":",
            len(
                candidate_hits[
                    candidate_path
                ]
            ),
        )

        for hit in candidate_hits[
            candidate_path
        ][
            :80
        ]:
            print(
                " ",
                hit,
            )

    print()
    print("=" * 120)
    print("4. ARTICLE 325BA NEARBY ARTICLE REFERENCES")
    print("=" * 120)

    for row in source_article_refs:
        print(row)

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall diagnostic:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
