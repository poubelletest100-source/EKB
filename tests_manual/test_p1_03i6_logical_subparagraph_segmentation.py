from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import sys

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

I3_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03i3"
    / "subparagraph_safe_anchor_refinement.json"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03i6"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "logical_subparagraph_segmentation.json"


ORDINAL_NUMBER = {
    "FIRST": 1,
    "SECOND": 2,
    "THIRD": 3,
    "FOURTH": 4,
    "FIFTH": 5,
    "SIXTH": 6,
    "SEVENTH": 7,
    "EIGHTH": 8,
    "NINTH": 9,
    "TENTH": 10,
    "ELEVENTH": 11,
    "TWELFTH": 12,
}


def normalize_article(value: str) -> str:
    text = str(
        value or ""
    ).strip().upper()

    match = re.fullmatch(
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


def normalize_paragraph(value: str) -> str:
    text = str(
        value or ""
    ).strip().upper()

    match = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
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


def attr(
    node,
    wanted: str,
) -> str:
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


def parse_tree():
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


def article_nodes(
    tree,
) -> dict[str, object]:
    result = {}

    for node in tree.getroot().iter():
        if local_name(
            node
        ) != "ARTICLE":
            continue

        article = normalize_article(
            attr(
                node,
                "IDENTIFIER",
            )
        )

        if article:
            result[
                article
            ] = node

    return result


def paragraph_label(
    node,
) -> str:
    for descendant in node.iterdescendants():
        if local_name(
            descendant
        ) != "NO.PARAG":
            continue

        if nearest_ancestor(
            descendant,
            "PARAG",
        ) is not node:
            continue

        raw = compact(
            " ".join(
                descendant.itertext()
            )
        )

        match = re.fullmatch(
            r"(\d+[A-Za-z]?)\s*[.)]?",
            raw,
            re.IGNORECASE,
        )

        if match is not None:
            return normalize_paragraph(
                match.group(
                    1
                )
            )

    identifier = attr(
        node,
        "IDENTIFIER",
    )

    match = re.fullmatch(
        r"[0-9A-Za-z]+\.(\d+[A-Za-z]?)",
        identifier,
        re.IGNORECASE,
    )

    if match is not None:
        return normalize_paragraph(
            match.group(
                1
            )
        )

    return ""


def paragraph_nodes(
    article_node,
) -> dict[str, object]:
    result = {}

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

        label = paragraph_label(
            node
        )

        if label:
            result[
                label
            ] = node

    return result


def direct_elements(
    node,
) -> list:
    return [
        child
        for child in node
        if isinstance(
            getattr(
                child,
                "tag",
                None,
            ),
            str,
        )
    ]


def logical_units_from_single_alinea(
    alinea,
) -> list[dict]:
    children = direct_elements(
        alinea
    )

    p_indexes = [
        index
        for index, child in enumerate(
            children
        )
        if local_name(
            child
        )
        == "P"
    ]

    if len(
        p_indexes
    ) <= 1:
        return [
            {
                "mode":
                    "SINGLE_ALINEA",

                "child_tags":
                    [
                        local_name(
                            child
                        )
                        for child in children
                    ],

                "text_prefix":
                    compact(
                        " ".join(
                            alinea.itertext()
                        )
                    )[
                        :260
                    ],
            }
        ]

    units = []

    for p_position, start_index in enumerate(
        p_indexes
    ):
        end_index = (
            p_indexes[
                p_position
                + 1
            ]
            if p_position
            + 1
            < len(
                p_indexes
            )
            else len(
                children
            )
        )

        unit_children = children[
            start_index:
            end_index
        ]

        units.append(
            {
                "mode":
                    "P_SEGMENT_WITHIN_ALINEA",

                "child_tags":
                    [
                        local_name(
                            child
                        )
                        for child in unit_children
                    ],

                "text_prefix":
                    compact(
                        " ".join(
                            " ".join(
                                child.itertext()
                            )
                            for child in unit_children
                        )
                    )[
                        :260
                    ],
            }
        )

    return units


def logical_subparagraph_units(
    target_node,
    *,
    target_is_article_level: bool,
) -> tuple[str, list[dict]]:
    direct_alineas = [
        child
        for child in direct_elements(
            target_node
        )
        if local_name(
            child
        )
        == "ALINEA"
    ]

    if target_is_article_level:
        return (
            "ARTICLE_DIRECT_ALINEA",
            [
                {
                    "mode":
                        "ARTICLE_DIRECT_ALINEA",

                    "child_tags":
                        [
                            local_name(
                                child
                            )
                            for child in direct_elements(
                                alinea
                            )
                        ],

                    "text_prefix":
                        compact(
                            " ".join(
                                alinea.itertext()
                            )
                        )[
                            :260
                        ],
                }
                for alinea in direct_alineas
            ],
        )

    if len(
        direct_alineas
    ) > 1:
        return (
            "MULTI_ALINEA",
            [
                {
                    "mode":
                        "DIRECT_ALINEA",

                    "child_tags":
                        [
                            local_name(
                                child
                            )
                            for child in direct_elements(
                                alinea
                            )
                        ],

                    "text_prefix":
                        compact(
                            " ".join(
                                alinea.itertext()
                            )
                        )[
                            :260
                        ],
                }
                for alinea in direct_alineas
            ],
        )

    if len(
        direct_alineas
    ) == 1:
        units = logical_units_from_single_alinea(
            direct_alineas[
                0
            ]
        )

        mode = (
            "SINGLE_ALINEA_P_SEGMENTS"
            if len(
                units
            )
            > 1
            else "SINGLE_ALINEA"
        )

        return (
            mode,
            units,
        )

    return (
        "NO_DIRECT_ALINEA",
        [],
    )


def ordinal_number(
    ordinal: str,
    unit_count: int,
) -> int | None:
    name = str(
        ordinal or ""
    ).upper()

    if name in ORDINAL_NUMBER:
        return ORDINAL_NUMBER[
            name
        ]

    if name == "LAST":
        return (
            unit_count
            if unit_count
            >= 1
            else None
        )

    if name == "PENULTIMATE":
        return (
            unit_count
            - 1
            if unit_count
            >= 2
            else None
        )

    return None


def main() -> int:
    print("=" * 120)
    print("P1-03I6 - LOGICAL SUBPARAGRAPH SEGMENTATION ORACLE")
    print("=" * 120)

    if not I3_JSON.exists():
        print(
            f"ERROR: I3 summary missing: {I3_JSON}"
        )
        return 2

    i3 = json.loads(
        I3_JSON.read_text(
            encoding="utf-8"
        )
    )

    rows = i3[
        "rows"
    ]

    safe_rows = [
        row
        for row in rows
        if str(
            row.get(
                "classification",
                "",
            )
        ).startswith(
            "SAFE_"
        )
    ]

    internal_safe_rows = [
        row
        for row in safe_rows
        if not row.get(
            "external_target_celex"
        )
    ]

    external_safe_rows = [
        row
        for row in safe_rows
        if row.get(
            "external_target_celex"
        )
    ]

    tree = parse_tree()

    raw_articles = article_nodes(
        tree
    )

    evaluated = []

    unresolved_target = []

    ordinal_failures = []

    mode_counts = Counter()

    direct_vs_logical_delta = []

    for row in internal_safe_rows:
        target_article = normalize_article(
            row.get(
                "target_article",
                "",
            )
        )

        target_paragraph = normalize_paragraph(
            row.get(
                "target_paragraph",
                "",
            )
        )

        ordinal = str(
            row.get(
                "ordinal",
                "",
            )
        ).upper()

        article_node = raw_articles.get(
            target_article
        )

        if article_node is None:
            unresolved_target.append(
                {
                    **row,
                    "reason":
                        "TARGET_ARTICLE_NOT_FOUND",
                }
            )
            continue

        if target_paragraph:
            target_node = paragraph_nodes(
                article_node
            ).get(
                target_paragraph
            )

            target_is_article_level = False

        else:
            target_node = article_node

            target_is_article_level = True

        if target_node is None:
            unresolved_target.append(
                {
                    **row,
                    "reason":
                        "TARGET_PARAGRAPH_NOT_FOUND",
                }
            )
            continue

        direct_alinea_count = sum(
            1
            for child in direct_elements(
                target_node
            )
            if local_name(
                child
            )
            == "ALINEA"
        )

        mode, units = logical_subparagraph_units(
            target_node,
            target_is_article_level=
                target_is_article_level,
        )

        logical_count = len(
            units
        )

        requested_number = ordinal_number(
            ordinal,
            logical_count,
        )

        exists = (
            requested_number is not None
            and 1
            <= requested_number
            <= logical_count
        )

        result = {
            **row,

            "target_article":
                target_article,

            "target_paragraph":
                target_paragraph,

            "direct_alinea_count":
                direct_alinea_count,

            "logical_mode":
                mode,

            "logical_subparagraph_count":
                logical_count,

            "requested_ordinal_number":
                requested_number,

            "ordinal_target_exists":
                exists,

            "logical_units":
                units,
        }

        evaluated.append(
            result
        )

        mode_counts[
            mode
        ] += 1

        if (
            logical_count
            != direct_alinea_count
        ):
            direct_vs_logical_delta.append(
                result
            )

        if not exists:
            ordinal_failures.append(
                result
            )

    special_150 = [
        row
        for row in evaluated
        if (
            row[
                "target_article"
            ]
            == "150"
            and row[
                "target_paragraph"
            ]
            == "1"
            and row[
                "ordinal"
            ]
            == "SECOND"
        )
    ]

    special_151 = [
        row
        for row in evaluated
        if (
            row[
                "target_article"
            ]
            == "151"
            and row[
                "target_paragraph"
            ]
            == "8"
            and row[
                "ordinal"
            ]
            == "SECOND"
        )
    ]

    special_270e = [
        row
        for row in evaluated
        if (
            row[
                "target_article"
            ]
            == "270E"
            and not row[
                "target_paragraph"
            ]
            and row[
                "ordinal"
            ]
            == "FIRST"
        )
    ]

    print()
    print("=" * 120)
    print("1. I3 SAFE SET")
    print("=" * 120)

    print(
        "Safe rows:",
        len(
            safe_rows
        ),
    )

    print(
        "Safe internal rows:",
        len(
            internal_safe_rows
        ),
    )

    print(
        "Safe external rows:",
        len(
            external_safe_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. LOGICAL SEGMENTATION")
    print("=" * 120)

    print(
        "Evaluated internal rows:",
        len(
            evaluated
        ),
    )

    print(
        "Unresolved raw targets:",
        len(
            unresolved_target
        ),
    )

    print(
        "Logical mode distribution:",
        dict(
            sorted(
                mode_counts.items()
            )
        ),
    )

    print(
        "Rows where logical count != direct ALINEA count:",
        len(
            direct_vs_logical_delta
        ),
    )

    print(
        "Ordinal failures after logical segmentation:",
        len(
            ordinal_failures
        ),
    )

    print()
    print("=" * 120)
    print("3. SPECIAL CASES")
    print("=" * 120)

    print(
        "150(1) second-subparagraph rows:"
    )

    for row in special_150:
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],

                "direct_alinea_count":
                    row[
                        "direct_alinea_count"
                    ],

                "logical_mode":
                    row[
                        "logical_mode"
                    ],

                "logical_count":
                    row[
                        "logical_subparagraph_count"
                    ],

                "ordinal_target_exists":
                    row[
                        "ordinal_target_exists"
                    ],

                "logical_units":
                    row[
                        "logical_units"
                    ],
            }
        )

    print()
    print(
        "151(8) second-subparagraph rows:"
    )

    for row in special_151:
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],

                "direct_alinea_count":
                    row[
                        "direct_alinea_count"
                    ],

                "logical_mode":
                    row[
                        "logical_mode"
                    ],

                "logical_count":
                    row[
                        "logical_subparagraph_count"
                    ],

                "ordinal_target_exists":
                    row[
                        "ordinal_target_exists"
                    ],

                "logical_units":
                    row[
                        "logical_units"
                    ],
            }
        )

    print()
    print(
        "270E first-subparagraph rows:"
    )

    for row in special_270e:
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],

                "direct_alinea_count":
                    row[
                        "direct_alinea_count"
                    ],

                "logical_mode":
                    row[
                        "logical_mode"
                    ],

                "logical_count":
                    row[
                        "logical_subparagraph_count"
                    ],

                "ordinal_target_exists":
                    row[
                        "ordinal_target_exists"
                    ],

                "logical_units":
                    row[
                        "logical_units"
                    ],
            }
        )

    print()
    print("=" * 120)
    print("4. LOGICAL-COUNT DELTA SAMPLES")
    print("=" * 120)

    for row in direct_vs_logical_delta[
        :30
    ]:
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],

                "classification":
                    row[
                        "classification"
                    ],

                "target_article":
                    row[
                        "target_article"
                    ],

                "target_paragraph":
                    row[
                        "target_paragraph"
                    ],

                "ordinal":
                    row[
                        "ordinal"
                    ],

                "direct_alinea_count":
                    row[
                        "direct_alinea_count"
                    ],

                "logical_mode":
                    row[
                        "logical_mode"
                    ],

                "logical_count":
                    row[
                        "logical_subparagraph_count"
                    ],

                "ordinal_target_exists":
                    row[
                        "ordinal_target_exists"
                    ],

                "context":
                    row[
                        "context"
                    ],
            }
        )

    print()
    print("=" * 120)
    print("5. ORDINAL FAILURE SAMPLES")
    print("=" * 120)

    for row in ordinal_failures[
        :30
    ]:
        print(
            row
        )

    checks = {
        "i3_subparagraph_mentions_512":
            i3.get(
                "subparagraph_mentions"
            )
            == 512,

        "safe_rows_179":
            len(
                safe_rows
            )
            == 179,

        "safe_internal_rows_175":
            len(
                internal_safe_rows
            )
            == 175,

        "safe_external_rows_4":
            len(
                external_safe_rows
            )
            == 4,

        "all_internal_safe_targets_evaluated":
            len(
                evaluated
            )
            == 175
            and not unresolved_target,

        "article_150_second_subparagraph_explained":
            len(
                special_150
            )
            == 2
            and all(
                row[
                    "ordinal_target_exists"
                ]
                for row in special_150
            ),

        "article_151_second_subparagraph_explained":
            len(
                special_151
            )
            == 1
            and all(
                row[
                    "ordinal_target_exists"
                ]
                for row in special_151
            ),

        "article_270e_first_subparagraph_explained":
            len(
                special_270e
            )
            == 1
            and all(
                row[
                    "ordinal_target_exists"
                ]
                for row in special_270e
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
        "i3_subparagraph_mentions":
            i3.get(
                "subparagraph_mentions"
            ),

        "safe_rows":
            len(
                safe_rows
            ),

        "safe_internal_rows":
            len(
                internal_safe_rows
            ),

        "safe_external_rows":
            len(
                external_safe_rows
            ),

        "evaluated_internal_rows":
            len(
                evaluated
            ),

        "unresolved_target_rows":
            unresolved_target,

        "logical_mode_counts":
            dict(
                sorted(
                    mode_counts.items()
                )
            ),

        "logical_count_delta_rows":
            len(
                direct_vs_logical_delta
            ),

        "ordinal_failure_rows":
            ordinal_failures,

        "special_150":
            special_150,

        "special_151":
            special_151,

        "special_270e":
            special_270e,

        "evaluated_rows":
            evaluated,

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
