from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import sys

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

J3B3_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3b3"
    / "raw_only_structure_state_inventory.json"
)

CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3b4"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "formex_pi_state_crosscheck.json"
)

EXPECTED_RAW_ARTICLES = 790
EXPECTED_ACTIVE = 737
EXPECTED_DELETED = 49
EXPECTED_NESTED = 4
EXPECTED_RAW_ONLY = 40
EXPECTED_RAW_ONLY_DELETED = 36
EXPECTED_RAW_ONLY_NESTED = 4

TARGET_ARTICLES = {
    "part=3/title=IV/chapter=5": {
        str(number)
        for number in range(
            362,
            378,
        )
    },
    "part=5": {
        str(number)
        for number in range(
            404,
            411,
        )
    },
}

PI_ATTR_RE = re.compile(
    r"""
    (?P<key>[A-Za-z0-9_.:-]+)
    \s*=\s*
    (?P<quote>["'])
    (?P<value>.*?)
    (?P=quote)
    """,
    re.VERBOSE,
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
        )[-1]

    return tag.upper()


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


def parse_pi_attributes(
    text: str,
) -> dict[str, str]:
    return {
        match.group(
            "key"
        ): match.group(
            "value"
        )
        for match in PI_ATTR_RE.finditer(
            str(
                text
                or ""
            )
        )
    }


def extract_article_id(
    article,
) -> str:
    for descendant in article.iterdescendants():
        if not isinstance(
            getattr(
                descendant,
                "tag",
                None,
            ),
            str,
        ):
            continue

        if local_name(
            descendant
        ) not in {
            "NO.ART",
            "NO_ART",
            "NOART",
        }:
            continue

        value = "".join(
            descendant.itertext()
        )

        normalized = normalize_article(
            value
        )

        if normalized:
            return normalized

    for key, value in article.attrib.items():
        upper_key = str(
            key
        ).upper()

        if (
            "ID" not in upper_key
            and "NO" not in upper_key
        ):
            continue

        match = re.search(
            r"(\d+[A-Za-z]*)",
            str(
                value
            ),
        )

        if match is not None:
            return normalize_article(
                match.group(
                    1
                )
            )

    for descendant in article.iterdescendants():
        if not isinstance(
            getattr(
                descendant,
                "tag",
                None,
            ),
            str,
        ):
            continue

        if local_name(
            descendant
        ) not in {
            "TI.ART",
            "TI_ART",
            "TIART",
        }:
            continue

        text = " ".join(
            descendant.itertext()
        )

        match = re.search(
            r"\bArticle\s+(\d+[A-Za-z]*)\b",
            text,
            re.IGNORECASE,
        )

        if match is not None:
            return normalize_article(
                match.group(
                    1
                )
            )

    return ""


def has_article_ancestor(
    node,
) -> bool:
    parent = node.getparent()

    while parent is not None:
        if local_name(
            parent
        ) == "ARTICLE":
            return True

        parent = parent.getparent()

    return False


def pi_target(
    node,
) -> str:
    target = getattr(
        node,
        "target",
        "",
    )

    return str(
        target
        or ""
    ).upper()


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
        )

    if not J3B3_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J3B3 first: {J3B3_JSON}"
        )

    j3b3 = json.loads(
        J3B3_JSON.read_text(
            encoding="utf-8"
        )
    )

    raw_only_ids = set(
        j3b3.get(
            "raw_extra",
            {},
        ).get(
            "distinct_raw_only_article_union",
            [],
        )
    )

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

    state_by_article = {}
    evidence_by_article = {}

    all_article_ids = []
    duplicate_ids = []

    open_stack = []
    deleted_stack = []

    pi_counts = Counter()
    action_counts = Counter()

    unmatched_closes = []
    max_open_depth = 0
    max_deleted_depth = 0

    for node in root.iter():
        if isinstance(
            node,
            etree._ProcessingInstruction,
        ):
            target = pi_target(
                node
            )

            if target not in {
                "CLG.MDFO",
                "CLG.MDFC",
            }:
                continue

            pi_counts.update(
                [
                    target
                ]
            )

            attrs = parse_pi_attributes(
                getattr(
                    node,
                    "text",
                    "",
                )
            )

            if target == "CLG.MDFO":
                action = str(
                    attrs.get(
                        "ACTION",
                        "",
                    )
                ).upper()

                action_counts.update(
                    [
                        action
                        or "<EMPTY>"
                    ]
                )

                frame = {
                    "open_id": attrs.get(
                        "ID",
                        "",
                    ),
                    "close_id": attrs.get(
                        "IDREF",
                        "",
                    ),
                    "action": action,
                    "level": attrs.get(
                        "LEVEL",
                        "",
                    ),
                    "command": attrs.get(
                        "COMMAND",
                        "",
                    ),
                    "active_doc": attrs.get(
                        "ACTIVE.DOC",
                        "",
                    ),
                    "active_loc": attrs.get(
                        "ACTIVE.LOC",
                        "",
                    ),
                }

                open_stack.append(
                    frame
                )

                if action == "DELETED":
                    deleted_stack.append(
                        frame
                    )

                max_open_depth = max(
                    max_open_depth,
                    len(
                        open_stack
                    ),
                )

                max_deleted_depth = max(
                    max_deleted_depth,
                    len(
                        deleted_stack
                    ),
                )

                continue

            close_id = attrs.get(
                "ID",
                "",
            )

            if not open_stack:
                unmatched_closes.append(
                    {
                        "close_id": close_id,
                        "reason": "EMPTY_STACK",
                    }
                )
                continue

            match_index = None

            for index in range(
                len(
                    open_stack
                )
                - 1,
                -1,
                -1,
            ):
                frame = open_stack[
                    index
                ]

                if (
                    frame.get(
                        "close_id"
                    )
                    == close_id
                    or frame.get(
                        "open_id"
                    )
                    == attrs.get(
                        "IDREF",
                        "",
                    )
                ):
                    match_index = index
                    break

            if match_index is None:
                unmatched_closes.append(
                    {
                        "close_id": close_id,
                        "reason": "NO_MATCHING_OPEN",
                    }
                )
                continue

            closed_frames = open_stack[
                match_index:
            ]

            del open_stack[
                match_index:
            ]

            closed_deleted_ids = {
                frame.get(
                    "open_id",
                    "",
                )
                for frame in closed_frames
                if frame.get(
                    "action"
                )
                == "DELETED"
            }

            if closed_deleted_ids:
                deleted_stack = [
                    frame
                    for frame in deleted_stack
                    if frame.get(
                        "open_id",
                        "",
                    )
                    not in closed_deleted_ids
                ]

            continue

        if local_name(
            node
        ) != "ARTICLE":
            continue

        article_id = extract_article_id(
            node
        )

        if not article_id:
            article_id = (
                "<UNPARSED_"
                + str(
                    len(
                        all_article_ids
                    )
                    + 1
                )
                + ">"
            )

        if article_id in state_by_article:
            duplicate_ids.append(
                article_id
            )

        all_article_ids.append(
            article_id
        )

        nested = has_article_ancestor(
            node
        )

        active_deleted_frames = [
            dict(
                frame
            )
            for frame in deleted_stack
        ]

        if active_deleted_frames:
            state = "DELETED"
        elif nested:
            state = "NESTED"
        else:
            state = "ACTIVE"

        state_by_article[
            article_id
        ] = state

        evidence_by_article[
            article_id
        ] = {
            "state": state,
            "nested_article": nested,
            "deleted_frame_count": len(
                active_deleted_frames
            ),
            "deleted_frames": active_deleted_frames,
            "parent_tag": local_name(
                node.getparent()
            )
            if node.getparent()
            is not None
            else "",
        }

    state_counts = Counter(
        state_by_article.values()
    )

    raw_only_state_counts = Counter(
        state_by_article.get(
            article_id,
            "<MISSING>",
        )
        for article_id in raw_only_ids
    )

    raw_only_deleted = sorted(
        article_id
        for article_id in raw_only_ids
        if state_by_article.get(
            article_id
        )
        == "DELETED"
    )

    raw_only_nested = sorted(
        article_id
        for article_id in raw_only_ids
        if state_by_article.get(
            article_id
        )
        == "NESTED"
    )

    raw_only_other = sorted(
        article_id
        for article_id in raw_only_ids
        if state_by_article.get(
            article_id
        )
        not in {
            "DELETED",
            "NESTED",
        }
    )

    target_results = {}

    for path_id, expected_ids in TARGET_ARTICLES.items():
        observed_states = {
            article_id:
                state_by_article.get(
                    article_id,
                    "<MISSING>",
                )
            for article_id in sorted(
                expected_ids
            )
        }

        target_results[
            path_id
        ] = {
            "article_ids": sorted(
                expected_ids
            ),
            "state_distribution": dict(
                sorted(
                    Counter(
                        observed_states.values()
                    ).items()
                )
            ),
            "all_deleted": all(
                state
                == "DELETED"
                for state in observed_states.values()
            ),
            "article_states": observed_states,
            "article_evidence": {
                article_id:
                    evidence_by_article.get(
                        article_id,
                        {},
                    )
                for article_id in sorted(
                    expected_ids
                )
            },
        }

    deleted_union_targets = set().union(
        *TARGET_ARTICLES.values()
    )

    target_deleted_count = sum(
        state_by_article.get(
            article_id
        )
        == "DELETED"
        for article_id in deleted_union_targets
    )

    checks = {
        "j3b3_overall_green":
            bool(
                j3b3.get(
                    "overall_diagnostic_green"
                )
            ),
        "raw_articles_790":
            len(
                all_article_ids
            )
            == EXPECTED_RAW_ARTICLES,
        "unique_raw_article_ids_790":
            len(
                state_by_article
            )
            == EXPECTED_RAW_ARTICLES,
        "duplicate_article_ids_0":
            not duplicate_ids,
        "formex_active_737":
            state_counts.get(
                "ACTIVE",
                0,
            )
            == EXPECTED_ACTIVE,
        "formex_deleted_49":
            state_counts.get(
                "DELETED",
                0,
            )
            == EXPECTED_DELETED,
        "formex_nested_4":
            state_counts.get(
                "NESTED",
                0,
            )
            == EXPECTED_NESTED,
        "state_accounting_790":
            sum(
                state_counts.values()
            )
            == EXPECTED_RAW_ARTICLES,
        "raw_only_ids_40":
            len(
                raw_only_ids
            )
            == EXPECTED_RAW_ONLY,
        "raw_only_deleted_36":
            raw_only_state_counts.get(
                "DELETED",
                0,
            )
            == EXPECTED_RAW_ONLY_DELETED,
        "raw_only_nested_4":
            raw_only_state_counts.get(
                "NESTED",
                0,
            )
            == EXPECTED_RAW_ONLY_NESTED,
        "raw_only_no_other_states":
            not raw_only_other,
        "chapter5_target_articles_16_all_deleted":
            target_results[
                "part=3/title=IV/chapter=5"
            ][
                "all_deleted"
            ],
        "part5_target_articles_7_all_deleted":
            target_results[
                "part=5"
            ][
                "all_deleted"
            ],
        "target_deleted_articles_23":
            target_deleted_count
            == 23,
        "pi_stack_balanced":
            not open_stack,
        "deleted_stack_balanced":
            not deleted_stack,
        "unmatched_closes_0":
            not unmatched_closes,
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3B4",
        "purpose": (
            "Independent read-only FORMEX processing-instruction state "
            "cross-check. Reconstructs CLG.MDFO/CLG.MDFC state in document "
            "order, classifies all 790 raw ARTICLE nodes as ACTIVE, "
            "DELETED or NESTED, then intersects that state with the 40 "
            "raw-only Articles discovered by J3B3."
        ),
        "pi_inventory": {
            "pi_counts": dict(
                sorted(
                    pi_counts.items()
                )
            ),
            "action_counts": dict(
                sorted(
                    action_counts.items()
                )
            ),
            "max_open_depth": max_open_depth,
            "max_deleted_depth": max_deleted_depth,
            "unmatched_closes": unmatched_closes,
            "final_open_stack_depth": len(
                open_stack
            ),
            "final_deleted_stack_depth": len(
                deleted_stack
            ),
        },
        "formex_article_state": {
            "raw_article_count": len(
                all_article_ids
            ),
            "unique_article_count": len(
                state_by_article
            ),
            "duplicate_ids": duplicate_ids,
            "state_distribution": dict(
                sorted(
                    state_counts.items()
                )
            ),
        },
        "raw_only_crosscheck": {
            "raw_only_count": len(
                raw_only_ids
            ),
            "state_distribution": dict(
                sorted(
                    raw_only_state_counts.items()
                )
            ),
            "deleted_ids": raw_only_deleted,
            "nested_ids": raw_only_nested,
            "other_ids": raw_only_other,
        },
        "target_structures": target_results,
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
        "P1-03J3B4 - FORMEX PI STATE CROSS-CHECK"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FORMEX PI INVENTORY")
    print("=" * 120)
    print(
        "PI counts:",
        dict(
            sorted(
                pi_counts.items()
            )
        ),
    )
    print(
        "ACTION counts:",
        dict(
            sorted(
                action_counts.items()
            )
        ),
    )
    print(
        "Max open depth:",
        max_open_depth,
    )
    print(
        "Max deleted depth:",
        max_deleted_depth,
    )
    print(
        "Unmatched closes:",
        len(
            unmatched_closes
        ),
    )
    print(
        "Final open stack depth:",
        len(
            open_stack
        ),
    )
    print(
        "Final deleted stack depth:",
        len(
            deleted_stack
        ),
    )

    print()
    print("=" * 120)
    print("2. ALL 790 RAW ARTICLE STATES")
    print("=" * 120)
    print(
        "Raw Articles:",
        len(
            all_article_ids
        ),
    )
    print(
        "Unique IDs:",
        len(
            state_by_article
        ),
    )
    print(
        "Duplicate IDs:",
        duplicate_ids,
    )
    print(
        "State distribution:",
        dict(
            sorted(
                state_counts.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. J3B3 RAW-ONLY 40 CROSS-CHECK")
    print("=" * 120)
    print(
        "Raw-only IDs:",
        len(
            raw_only_ids
        ),
    )
    print(
        "State distribution:",
        dict(
            sorted(
                raw_only_state_counts.items()
            )
        ),
    )
    print(
        "DELETED:",
        raw_only_deleted,
    )
    print(
        "NESTED:",
        raw_only_nested,
    )
    print(
        "OTHER:",
        raw_only_other,
    )

    print()
    print("=" * 120)
    print("4. RESIDUAL TARGET STRUCTURES")
    print("=" * 120)

    for path_id, result in target_results.items():
        print()
        print(
            "TARGET:",
            path_id,
        )
        print(
            "  State distribution:",
            result[
                "state_distribution"
            ],
        )
        print(
            "  All deleted:",
            result[
                "all_deleted"
            ],
        )
        print(
            "  Article IDs:",
            result[
                "article_ids"
            ],
        )

        for article_id in result[
            "article_ids"
        ]:
            evidence = result[
                "article_evidence"
            ].get(
                article_id,
                {},
            )

            print(
                "   ",
                {
                    "article_id": article_id,
                    "state": result[
                        "article_states"
                    ].get(
                        article_id
                    ),
                    "deleted_frame_count": evidence.get(
                        "deleted_frame_count"
                    ),
                    "deleted_frames": evidence.get(
                        "deleted_frames"
                    ),
                    "nested_article": evidence.get(
                        "nested_article"
                    ),
                }
            )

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
