from __future__ import annotations

import json
from pathlib import Path
import re
import sys

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]

CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03h2d"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "article_114_deleted_paragraph_position.json"


def local_name(node) -> str:
    if not isinstance(
        getattr(node, "tag", None),
        str,
    ):
        return ""

    return etree.QName(node).localname.upper()


def attr(node, wanted: str) -> str:
    wanted_upper = wanted.upper()

    for raw_name, value in node.attrib.items():
        try:
            name = etree.QName(
                raw_name
            ).localname.upper()
        except ValueError:
            name = str(raw_name).upper()

        if name == wanted_upper:
            return str(value)

    return ""


def nearest_ancestor(
    node,
    wanted: str,
):
    wanted_upper = wanted.upper()
    current = node.getparent()

    while current is not None:
        if local_name(current) == wanted_upper:
            return current

        current = current.getparent()

    return None


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group("number")))
        + match.group("suffix")
    )


def paragraph_label(parag_node) -> str:
    for node in parag_node.iterdescendants():
        if local_name(node) != "NO.PARAG":
            continue

        if nearest_ancestor(
            node,
            "PARAG",
        ) is not parag_node:
            continue

        text = " ".join(
            node.itertext()
        ).strip()

        match = re.fullmatch(
            r"\s*(\d+[A-Za-z]?)\s*[.)]?\s*",
            text,
            re.IGNORECASE,
        )

        if match is not None:
            return match.group(1).upper()

    identifier = attr(
        parag_node,
        "IDENTIFIER",
    )

    match = re.fullmatch(
        r"[0-9A-Za-z]+\.(\d+[A-Za-z]?)",
        identifier,
        re.IGNORECASE,
    )

    if match is not None:
        raw = match.group(1).upper()

        numeric = re.fullmatch(
            r"0*(\d+)([A-Z]?)",
            raw,
        )

        if numeric is not None:
            return (
                str(int(numeric.group(1)))
                + numeric.group(2)
            )

    return ""


def parse_pi_attributes(text: str) -> dict[str, str]:
    return {
        key.upper():
            value
        for key, value in re.findall(
            r'([A-Za-z0-9_.:-]+)\s*=\s*"([^"]*)"',
            str(text or ""),
        )
    }


def parse_tree():
    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_blank_text=False,
    )

    return etree.parse(
        str(CRR_XML),
        parser,
    )


def find_article_114(tree):
    for node in tree.getroot().iter():
        if local_name(node) != "ARTICLE":
            continue

        if normalize_article(
            attr(
                node,
                "IDENTIFIER",
            )
        ) == "114":
            return node

    raise RuntimeError(
        "Article 114 not found."
    )


def article_event_stream(article_node) -> list[dict]:
    events = []

    for node in article_node.iter():
        if node is article_node:
            continue

        # Exclude anything inside a nested ARTICLE if one ever exists.
        nearest_article = nearest_ancestor(
            node,
            "ARTICLE",
        )

        if nearest_article is not article_node:
            continue

        if isinstance(
            node,
            etree._ProcessingInstruction,
        ):
            attrs = parse_pi_attributes(
                str(node.text or "")
            )

            events.append(
                {
                    "kind":
                        "PI",

                    "target":
                        str(node.target or ""),

                    "text":
                        str(node.text or ""),

                    "attrs":
                        attrs,

                    "action":
                        attrs.get(
                            "ACTION",
                            "",
                        ).upper(),

                    "parent_tag":
                        local_name(
                            node.getparent()
                        )
                        if node.getparent() is not None
                        else "",
                }
            )

            continue

        if local_name(node) == "PARAG":
            events.append(
                {
                    "kind":
                        "PARAG",

                    "label":
                        paragraph_label(
                            node
                        ),

                    "identifier":
                        attr(
                            node,
                            "IDENTIFIER",
                        ),

                    "text_prefix":
                        re.sub(
                            r"\s+",
                            " ",
                            " ".join(
                                node.itertext()
                            ),
                        ).strip()[:220],
                }
            )

    return events


def nearest_paragraph(
    events: list[dict],
    index: int,
    *,
    direction: int,
) -> dict | None:
    position = index + direction

    while 0 <= position < len(events):
        if events[position]["kind"] == "PARAG":
            return {
                "event_index":
                    position,

                **events[position],
            }

        position += direction

    return None


def find_deleted_pi_rows(
    events: list[dict],
) -> list[dict]:
    result = []

    for index, event in enumerate(events):
        if event["kind"] != "PI":
            continue

        if event.get(
            "action"
        ) != "DELETED":
            continue

        before = nearest_paragraph(
            events,
            index,
            direction=-1,
        )

        after = nearest_paragraph(
            events,
            index,
            direction=1,
        )

        next_pi = None

        for future_index in range(
            index + 1,
            len(events),
        ):
            future = events[
                future_index
            ]

            if future["kind"] != "PI":
                continue

            next_pi = {
                "event_index":
                    future_index,

                **future,
            }
            break

        result.append(
            {
                "event_index":
                    index,

                **event,

                "nearest_previous_paragraph":
                    before,

                "nearest_next_paragraph":
                    after,

                "next_processing_instruction":
                    next_pi,
            }
        )

    return result


def main() -> int:
    print("=" * 120)
    print("P1-03H2D - ARTICLE 114 DELETED-PARAGRAPH POSITION DIAGNOSTIC")
    print("=" * 120)

    tree = parse_tree()
    article = find_article_114(
        tree
    )

    events = article_event_stream(
        article
    )

    paragraphs = [
        event
        for event in events
        if event["kind"] == "PARAG"
    ]

    pis = [
        {
            "event_index":
                index,
            **event,
        }
        for index, event in enumerate(
            events
        )
        if event["kind"] == "PI"
    ]

    deleted = find_deleted_pi_rows(
        events
    )

    print()
    print("=" * 120)
    print("1. ARTICLE 114 EVENT STREAM")
    print("=" * 120)

    print(
        "Visible paragraph labels:",
        [
            row[
                "label"
            ]
            for row in paragraphs
        ],
    )

    print(
        "Processing instruction count:",
        len(
            pis
        ),
    )

    print()
    print("Compact event stream:")

    for index, event in enumerate(
        events
    ):
        if event["kind"] == "PARAG":
            print(
                {
                    "event_index":
                        index,

                    "kind":
                        "PARAG",

                    "label":
                        event[
                            "label"
                        ],

                    "identifier":
                        event[
                            "identifier"
                        ],
                }
            )
        else:
            print(
                {
                    "event_index":
                        index,

                    "kind":
                        "PI",

                    "target":
                        event[
                            "target"
                        ],

                    "action":
                        event[
                            "action"
                        ],

                    "attrs":
                        event[
                            "attrs"
                        ],
                }
            )

    print()
    print("=" * 120)
    print("2. DELETED PI POSITION")
    print("=" * 120)

    for row in deleted:
        print(
            row
        )

    deleted_between_4_and_6 = [
        row
        for row in deleted
        if (
            row[
                "nearest_previous_paragraph"
            ]
            is not None
            and row[
                "nearest_previous_paragraph"
            ].get(
                "label"
            )
            == "4"
            and row[
                "nearest_next_paragraph"
            ]
            is not None
            and row[
                "nearest_next_paragraph"
            ].get(
                "label"
            )
            == "6"
        )
    ]

    next_pi_targets = [
        str(
            row.get(
                "next_processing_instruction",
                {},
            ).get(
                "target",
                ""
            )
        ).upper()
        for row in deleted
        if row.get(
            "next_processing_instruction"
        )
    ]

    checks = {
        "visible_paragraphs_exact_1_2_3_4_6_7":
            [
                row[
                    "label"
                ]
                for row in paragraphs
            ]
            == [
                "1",
                "2",
                "3",
                "4",
                "6",
                "7",
            ],

        "one_deleted_action_pi":
            len(
                deleted
            )
            == 1,

        "deleted_pi_position_measured":
            bool(
                deleted
            )
            and deleted[
                0
            ][
                "nearest_previous_paragraph"
            ]
            is not None
            and deleted[
                0
            ][
                "nearest_next_paragraph"
            ]
            is not None,

        "next_pi_after_deleted_measured":
            bool(
                next_pi_targets
            ),
    }

    print()
    print("=" * 120)
    print("3. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    print()
    print(
        "Deleted PI lies between visible paragraphs 4 and 6:",
        bool(
            deleted_between_4_and_6
        ),
    )

    overall = all(
        checks.values()
    )

    summary = {
        "visible_paragraphs":
            paragraphs,

        "processing_instructions":
            pis,

        "deleted_processing_instructions":
            deleted,

        "deleted_between_4_and_6":
            bool(
                deleted_between_4_and_6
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
    print("4. RESULT")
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
