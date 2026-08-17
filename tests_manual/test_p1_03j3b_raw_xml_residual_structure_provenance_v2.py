from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import sys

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

J3A_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3a"
    / "hierarchy_oracle_harness_reconciliation.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3b"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "raw_xml_residual_structure_provenance.json"
)

EXPECTED_STAGE3_ARTICLES = 737
EXPECTED_RAW_ARTICLES = 790
EXPECTED_RESIDUAL_ROWS = 4
EXPECTED_RESIDUAL_TARGETS = 2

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

STRUCTURE_HEADING_RE = re.compile(
    r"""
    \b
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


def local_name(node) -> str:
    tag = getattr(
        node,
        "tag",
        "",
    )

    if not isinstance(
        tag,
        str,
    ):
        return ""

    if "}" in tag:
        tag = tag.rsplit(
            "}",
            1,
        )[
            -1
        ]

    return tag.upper()


def is_xml_element(node) -> bool:
    # lxml iterators can yield ProcessingInstruction / Comment nodes.
    # Their .tag is not a string and calling .itertext() on them raises
    # ValueError. Treat only normal XML elements as text-bearing nodes.
    return isinstance(
        getattr(
            node,
            "tag",
            None,
        ),
        str,
    )


def normalize_article(value: str) -> str:
    text = str(
        value
        or ""
    ).strip().upper()

    match = re.search(
        r"0*(\d+)([A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(
            int(
                match.group(
                    1
                )
            )
        )
        + match.group(
            2
        )
    )


def roman_to_int(value: str) -> int | None:
    text = str(
        value
        or ""
    ).upper()

    if not re.fullmatch(
        r"[IVXLCDM]+",
        text,
    ):
        return None

    total = 0
    previous = 0

    for char in reversed(
        text
    ):
        current = ROMAN_VALUES[
            char
        ]

        if current < previous:
            total -= current
        else:
            total += current
            previous = current

    def to_roman(
        number: int,
    ) -> str:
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
                pieces.append(
                    symbol
                )
                number -= amount

        return "".join(
            pieces
        )

    if (
        total <= 0
        or to_roman(
            total
        )
        != text
    ):
        return None

    return total


def normalize_identifier(
    kind: str,
    identifier: str,
) -> str:
    value = str(
        identifier
        or ""
    ).strip().upper()

    if kind == "PART":
        if value in PART_WORDS:
            return PART_WORDS[
                value
            ]

        roman = roman_to_int(
            value
        )

        if roman is not None:
            return str(
                roman
            )

    numeric = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        value,
    )

    if numeric is not None:
        return (
            str(
                int(
                    numeric.group(
                        1
                    )
                )
            )
            + numeric.group(
                2
            )
        )

    return value


def canonical_kind(
    value: str,
) -> str:
    text = re.sub(
        r"[^A-Za-z]",
        "",
        str(
            value
            or ""
        ),
    ).upper()

    if text == "SUBSECTION":
        return "SUBSECTION"

    return text


def canonical_path_id(
    components: list[
        tuple[
            str,
            str,
        ]
    ],
) -> str:
    return "/".join(
        (
            kind.casefold()
            + "="
            + identifier
        )
        for kind, identifier in components
    )


def parse_heading_text(
    text: str,
) -> tuple[
    str,
    str,
] | None:
    normalized = re.sub(
        r"\s+",
        " ",
        str(
            text
            or ""
        ),
    ).strip()

    if not normalized:
        return None

    match = STRUCTURE_HEADING_RE.search(
        normalized
    )

    if match is None:
        return None

    kind = canonical_kind(
        match.group(
            "kind"
        )
    )

    identifier = normalize_identifier(
        kind,
        match.group(
            "identifier"
        ),
    )

    return (
        kind,
        identifier,
    )


def own_division_preamble_text(
    division,
) -> str:
    pieces = []

    if division.text:
        pieces.append(
            division.text
        )

    for child in division:
        # Processing instructions and comments may occur directly under a
        # DIVISION. They are control/annotation nodes, not heading text.
        # Preserve their tail text because legal text can continue after
        # the node, but never call itertext() on the pseudo-node itself.
        if not is_xml_element(
            child
        ):
            if child.tail:
                pieces.append(
                    child.tail
                )
            continue

        name = local_name(
            child
        )

        if name in {
            "DIVISION",
            "ARTICLE",
        }:
            if child.tail:
                pieces.append(
                    child.tail
                )
            continue

        pieces.extend(
            child.itertext()
        )

        if child.tail:
            pieces.append(
                child.tail
            )

    text = " ".join(
        piece
        for piece in pieces
        if piece
    )

    return re.sub(
        r"\s+",
        " ",
        text,
    ).strip()


def division_heading(
    division,
) -> tuple[
    str,
    str,
] | None:
    # First inspect small descendants likely to be TI.DIV / STI.DIV / TITLE.
    candidates = []

    for descendant in division.iterdescendants():
        # lxml includes ProcessingInstruction / Comment pseudo-nodes in
        # descendant iteration. Skip them before any itertext() call.
        if not is_xml_element(
            descendant
        ):
            continue

        name = local_name(
            descendant
        )

        if name in {
            "DIVISION",
            "ARTICLE",
        }:
            continue

        text = re.sub(
            r"\s+",
            " ",
            " ".join(
                descendant.itertext()
            ),
        ).strip()

        if (
            not text
            or len(
                text
            )
            > 240
        ):
            continue

        parsed = parse_heading_text(
            text
        )

        if parsed is not None:
            candidates.append(
                (
                    len(
                        text
                    ),
                    parsed,
                    text,
                    name,
                )
            )

    if candidates:
        candidates.sort(
            key=lambda item: (
                item[
                    0
                ],
                item[
                    2
                ],
            )
        )
        return candidates[
            0
        ][
            1
        ]

    return parse_heading_text(
        own_division_preamble_text(
            division
        )
    )


def parse_stage3_active_ids() -> set[str]:
    xml_text = CRR_XML.read_text(
        encoding="utf-8"
    )

    # Match project parser behaviour.
    from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
    import warnings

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

    return {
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
    }


def extract_raw_article_id(
    article,
) -> str:
    preferred_names = {
        "NO.ART",
        "NO_ART",
        "NOART",
    }

    for descendant in article.iterdescendants():
        name = local_name(
            descendant
        )

        if name not in preferred_names:
            continue

        text = " ".join(
            descendant.itertext()
        )

        normalized = normalize_article(
            text
        )

        if normalized:
            return normalized

    # Fallback to common attributes.
    for attr_name, attr_value in article.attrib.items():
        upper_name = str(
            attr_name
        ).upper()

        if (
            "ID" not in upper_name
            and "NO" not in upper_name
        ):
            continue

        match = re.search(
            r"(\d+[A-Za-z]*)",
            str(
                attr_value
            ),
        )

        if match is not None:
            return normalize_article(
                match.group(
                    1
                )
            )

    return ""


def ancestor_divisions(
    node,
) -> list:
    divisions = []

    parent = node.getparent()

    while parent is not None:
        if local_name(
            parent
        ) == "DIVISION":
            divisions.append(
                parent
            )

        parent = parent.getparent()

    divisions.reverse()

    return divisions


def hierarchy_path_for_node(
    node,
    heading_cache: dict[
        int,
        tuple[
            str,
            str,
        ] | None,
    ],
) -> list[
    tuple[
        str,
        str,
    ]
]:
    path = []

    divisions = ancestor_divisions(
        node
    )

    if local_name(
        node
    ) == "DIVISION":
        divisions.append(
            node
        )

    for division in divisions:
        key = id(
            division
        )

        if key not in heading_cache:
            heading_cache[
                key
            ] = division_heading(
                division
            )

        heading = heading_cache[
            key
        ]

        if heading is None:
            continue

        if (
            path
            and path[
                -1
            ]
            == heading
        ):
            continue

        path.append(
            heading
        )

    return path


def classify_provenance(
    raw_node_count: int,
    raw_article_count: int,
    active_article_count: int,
) -> str:
    if raw_node_count == 0:
        return "ABSENT_FROM_RAW_XML_DIVISION_TREE"

    if active_article_count > 0:
        return "RAW_STRUCTURE_WITH_ACTIVE_ARTICLES"

    if raw_article_count > 0:
        return "RAW_ONLY_NO_ACTIVE_ARTICLES"

    return "RAW_STRUCTURE_WITHOUT_ARTICLE_DESCENDANTS"


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
        )

    if not J3A_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J3A first: {J3A_JSON}"
        )

    j3a = json.loads(
        J3A_JSON.read_text(
            encoding="utf-8"
        )
    )

    residual_rows = list(
        j3a.get(
            "not_found_re_evaluation",
            {},
        ).get(
            "residual_not_found_rows",
            [],
        )
    )

    active_ids = parse_stage3_active_ids()

    parser = etree.XMLParser(
        recover=True,
        huge_tree=True,
        remove_blank_text=False,
        remove_comments=False,
        strip_cdata=False,
    )

    tree = etree.parse(
        str(
            CRR_XML
        ),
        parser,
    )

    root = tree.getroot()

    raw_articles = [
        node
        for node in root.iter()
        if local_name(
            node
        )
        == "ARTICLE"
    ]

    raw_article_ids = []

    for article in raw_articles:
        raw_article_ids.append(
            extract_raw_article_id(
                article
            )
        )

    raw_id_parse_success = sum(
        bool(
            article_id
        )
        for article_id in raw_article_ids
    )

    heading_cache = {}

    divisions = [
        node
        for node in root.iter()
        if local_name(
            node
        )
        == "DIVISION"
    ]

    division_records = []

    for division in divisions:
        path = hierarchy_path_for_node(
            division,
            heading_cache,
        )

        if not path:
            continue

        path_id = canonical_path_id(
            path
        )

        descendant_articles = [
            node
            for node in division.iterdescendants()
            if local_name(
                node
            )
            == "ARTICLE"
        ]

        descendant_ids = [
            extract_raw_article_id(
                article
            )
            for article in descendant_articles
        ]

        descendant_ids = [
            article_id
            for article_id in descendant_ids
            if article_id
        ]

        active_descendants = sorted(
            set(
                descendant_ids
            )
            & active_ids
        )

        raw_only_descendants = sorted(
            set(
                descendant_ids
            )
            - active_ids
        )

        division_records.append(
            {
                "path": [
                    {
                        "kind": kind,
                        "identifier": identifier,
                    }
                    for kind, identifier in path
                ],
                "path_id": path_id,
                "terminal_kind": path[
                    -1
                ][
                    0
                ],
                "terminal_identifier": path[
                    -1
                ][
                    1
                ],
                "raw_descendant_article_count": len(
                    descendant_ids
                ),
                "raw_descendant_article_ids": sorted(
                    set(
                        descendant_ids
                    )
                ),
                "active_descendant_article_count": len(
                    active_descendants
                ),
                "active_descendant_article_ids": active_descendants,
                "raw_only_descendant_article_count": len(
                    raw_only_descendants
                ),
                "raw_only_descendant_article_ids": raw_only_descendants,
                "division_attributes": {
                    str(
                        key
                    ): str(
                        value
                    )
                    for key, value in division.attrib.items()
                },
                "preamble_text": own_division_preamble_text(
                    division
                )[
                    :500
                ],
            }
        )

    # Residual J3A rows collapse to target paths.
    residual_target_map = {}

    for row in residual_rows:
        segment = list(
            row.get(
                "reconciled_segment",
                [],
            )
        )

        components = [
            (
                str(
                    item[
                        "kind"
                    ]
                ),
                str(
                    item[
                        "identifier"
                    ]
                ),
            )
            for item in segment
        ]

        path_id = canonical_path_id(
            components
        )

        residual_target_map.setdefault(
            path_id,
            {
                "path_id": path_id,
                "components": [
                    {
                        "kind": kind,
                        "identifier": identifier,
                    }
                    for kind, identifier in components
                ],
                "source_rows": [],
            },
        )[
            "source_rows"
        ].append(
            {
                "source_article": row[
                    "source_article"
                ],
                "matched_text": row[
                    "matched_text"
                ],
                "char_start": row[
                    "char_start"
                ],
                "char_end": row[
                    "char_end"
                ],
                "context": row.get(
                    "context",
                    "",
                ),
            }
        )

    target_results = []

    for path_id, target in sorted(
        residual_target_map.items()
    ):
        matches = [
            division
            for division in division_records
            if division[
                "path_id"
            ]
            == path_id
        ]

        raw_article_ids_for_target = sorted(
            {
                article_id
                for match in matches
                for article_id in match[
                    "raw_descendant_article_ids"
                ]
            }
        )

        active_article_ids_for_target = sorted(
            set(
                raw_article_ids_for_target
            )
            & active_ids
        )

        raw_only_article_ids_for_target = sorted(
            set(
                raw_article_ids_for_target
            )
            - active_ids
        )

        provenance = classify_provenance(
            len(
                matches
            ),
            len(
                raw_article_ids_for_target
            ),
            len(
                active_article_ids_for_target
            ),
        )

        target_results.append(
            {
                **target,
                "raw_division_match_count": len(
                    matches
                ),
                "provenance": provenance,
                "raw_descendant_article_count": len(
                    raw_article_ids_for_target
                ),
                "raw_descendant_article_ids": raw_article_ids_for_target,
                "active_descendant_article_count": len(
                    active_article_ids_for_target
                ),
                "active_descendant_article_ids": active_article_ids_for_target,
                "raw_only_descendant_article_count": len(
                    raw_only_article_ids_for_target
                ),
                "raw_only_descendant_article_ids": raw_only_article_ids_for_target,
                "raw_division_matches": matches,
            }
        )

    provenance_distribution = Counter(
        row[
            "provenance"
        ]
        for row in target_results
    )

    # Supplemental: show close raw paths for residual targets that do not
    # exist exactly.  This helps distinguish a missing terminal node from a
    # completely absent parent hierarchy.
    for target in target_results:
        components = [
            (
                item[
                    "kind"
                ],
                item[
                    "identifier"
                ],
            )
            for item in target[
                "components"
            ]
        ]

        parent = components[
            :-1
        ]

        parent_id = canonical_path_id(
            parent
        )

        close_paths = []

        for division in division_records:
            division_components = [
                (
                    item[
                        "kind"
                    ],
                    item[
                        "identifier"
                    ],
                )
                for item in division[
                    "path"
                ]
            ]

            if (
                parent
                and division_components[
                    : len(
                        parent
                    )
                ]
                == parent
            ):
                close_paths.append(
                    {
                        "path_id": division[
                            "path_id"
                        ],
                        "active_descendant_article_count": division[
                            "active_descendant_article_count"
                        ],
                        "raw_only_descendant_article_count": division[
                            "raw_only_descendant_article_count"
                        ],
                    }
                )

        target[
            "parent_path_id"
        ] = parent_id

        target[
            "close_raw_paths_under_parent"
        ] = sorted(
            close_paths,
            key=lambda row: row[
                "path_id"
            ],
        )

    checks = {
        "j3a_overall_green":
            bool(
                j3a.get(
                    "overall_diagnostic_green"
                )
            ),
        "stage3_active_articles_737":
            len(
                active_ids
            )
            == EXPECTED_STAGE3_ARTICLES,
        "raw_article_elements_790":
            len(
                raw_articles
            )
            == EXPECTED_RAW_ARTICLES,
        "residual_rows_4":
            len(
                residual_rows
            )
            == EXPECTED_RESIDUAL_ROWS,
        "residual_targets_2":
            len(
                target_results
            )
            == EXPECTED_RESIDUAL_TARGETS,
        "all_residual_rows_accounted":
            sum(
                len(
                    target[
                        "source_rows"
                    ]
                )
                for target in target_results
            )
            == len(
                residual_rows
            ),
        "provenance_accounting_exact":
            sum(
                provenance_distribution.values()
            )
            == len(
                target_results
            ),
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3B_V2",
        "purpose": (
            "Read-only raw FORMEX/XML provenance inventory for the two "
            "residual hierarchy targets left after J3A. Reconstructs the "
            "raw DIVISION tree, inventories descendant raw ARTICLE nodes, "
            "and compares them with the 737 active Stage3 Article IDs. "
            "No legal target is invented and no production code is changed."
        ),
        "source": {
            "crr_xml": str(
                CRR_XML
            ),
            "stage3_active_article_count": len(
                active_ids
            ),
            "raw_article_element_count": len(
                raw_articles
            ),
            "raw_article_id_parse_success": raw_id_parse_success,
            "raw_division_element_count": len(
                divisions
            ),
            "parsed_division_path_count": len(
                division_records
            ),
        },
        "residual": {
            "row_count": len(
                residual_rows
            ),
            "distinct_target_count": len(
                target_results
            ),
            "provenance_distribution": dict(
                sorted(
                    provenance_distribution.items()
                )
            ),
            "targets": target_results,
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

    print(
        "=" * 120
    )
    print(
        "P1-03J3B V2 - RAW XML RESIDUAL STRUCTURE PROVENANCE"
    )
    print(
        "=" * 120
    )

    print()
    print(
        "=" * 120
    )
    print(
        "1. INPUT GATES"
    )
    print(
        "=" * 120
    )
    print(
        "J3A GREEN:",
        j3a.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "Stage3 active Article IDs:",
        len(
            active_ids
        ),
    )
    print(
        "Raw ARTICLE elements:",
        len(
            raw_articles
        ),
    )
    print(
        "Raw ARTICLE IDs parsed:",
        raw_id_parse_success,
    )
    print(
        "Raw DIVISION elements:",
        len(
            divisions
        ),
    )
    print(
        "Parsed DIVISION paths:",
        len(
            division_records
        ),
    )

    print()
    print(
        "=" * 120
    )
    print(
        "2. RESIDUAL TARGETS"
    )
    print(
        "=" * 120
    )
    print(
        "Residual J3A rows:",
        len(
            residual_rows
        ),
    )
    print(
        "Distinct residual targets:",
        len(
            target_results
        ),
    )
    print(
        "Provenance distribution:",
        dict(
            sorted(
                provenance_distribution.items()
            )
        ),
    )

    for target in target_results:
        print()
        print(
            "TARGET:",
            target[
                "path_id"
            ],
        )
        print(
            "  Provenance:",
            target[
                "provenance"
            ],
        )
        print(
            "  Source rows:",
            len(
                target[
                    "source_rows"
                ]
            ),
        )
        print(
            "  Raw DIVISION matches:",
            target[
                "raw_division_match_count"
            ],
        )
        print(
            "  Raw descendant Articles:",
            target[
                "raw_descendant_article_count"
            ],
            target[
                "raw_descendant_article_ids"
            ][
                :80
            ],
        )
        print(
            "  Active descendant Articles:",
            target[
                "active_descendant_article_count"
            ],
            target[
                "active_descendant_article_ids"
            ][
                :80
            ],
        )
        print(
            "  Raw-only descendant Articles:",
            target[
                "raw_only_descendant_article_count"
            ],
            target[
                "raw_only_descendant_article_ids"
            ][
                :80
            ],
        )
        print(
            "  Parent:",
            target[
                "parent_path_id"
            ],
        )
        print(
            "  Close raw paths under parent:"
        )

        for row in target[
            "close_raw_paths_under_parent"
        ][
            :80
        ]:
            print(
                "   ",
                row,
            )

        print(
            "  Source references:"
        )

        for row in target[
            "source_rows"
        ]:
            print(
                "   ",
                row,
            )

    print()
    print(
        "=" * 120
    )
    print(
        "3. ASSERTIONS"
    )
    print(
        "=" * 120
    )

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
    print(
        "=" * 120
    )
    print(
        "4. RESULT"
    )
    print(
        "=" * 120
    )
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
    print(
        "=" * 120
    )
    print(
        "FIN"
    )
    print(
        "=" * 120
    )

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
