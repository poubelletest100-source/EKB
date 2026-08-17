from __future__ import annotations

import json
from pathlib import Path
import re
import sys

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import legal_references


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03c5"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "quoted_scope_provenance_c5b.json"


def local_name(node) -> str:
    """Return the XML local name in upper case."""
    if not isinstance(
        getattr(node, "tag", None),
        str,
    ):
        return ""

    return etree.QName(node).localname.upper()


def attr(node, name: str) -> str:
    """Read one attribute independently of namespaces."""
    wanted = name.upper()

    for raw_name, value in node.attrib.items():
        try:
            current = etree.QName(raw_name).localname.upper()
        except ValueError:
            current = str(raw_name).upper()

        if current == wanted:
            return str(value)

    return ""


def normalize_article(value: str) -> str:
    """Normalize an Article identifier."""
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


def compact(text: str) -> str:
    """Collapse XML whitespace for readable diagnostics."""
    return re.sub(
        r"\s+",
        " ",
        str(text or ""),
    ).strip()


def node_text(node) -> str:
    """Return all descendant text from one XML element."""
    return compact(
        " ".join(
            value
            for value in node.itertext()
            if value
        )
    )


def find_article(root, article_id: str):
    """Find one raw FORMEX ARTICLE by IDENTIFIER."""
    wanted = normalize_article(article_id)

    for node in root.iter():
        if local_name(node) != "ARTICLE":
            continue

        if normalize_article(
            attr(node, "IDENTIFIER")
        ) == wanted:
            return node

    return None


def nearest_ancestor(node, wanted_name: str):
    """Find the nearest ancestor with the requested local name."""
    wanted = wanted_name.upper()
    current = node.getparent()

    while current is not None:
        if local_name(current) == wanted:
            return current

        current = current.getparent()

    return None


def is_xml_element(node) -> bool:
    """Return True only for normal lxml XML elements.

    Processing instructions and comments can appear among an element's direct
    children. Their ``tag`` is not a string and calling ``itertext()`` on such
    nodes raises ``ValueError``. Their tail text, however, still belongs to the
    surrounding document flow and must be preserved.
    """
    return isinstance(
        getattr(
            node,
            "tag",
            None,
        ),
        str,
    )


def text_before_child(parent, child) -> str:
    """Return textual content in ``parent`` that precedes ``child``.

    The traversal is deliberately robust to FORMEX processing instructions.

    For normal XML element siblings, descendant text is collected with
    ``with_tail=False`` and the sibling tail is appended exactly once.

    For processing instructions/comments, no subtree text is requested, but
    their tail is retained because it may contain legally relevant prose.
    """
    parts = []

    if parent is None:
        return ""

    if parent.text:
        parts.append(
            parent.text
        )

    for current in parent:
        if current is child:
            break

        if is_xml_element(
            current
        ):
            parts.extend(
                value
                for value in current.itertext(
                    with_tail=False
                )
                if value
            )

        if current.tail:
            parts.append(
                current.tail
            )

    return compact(
        " ".join(
            parts
        )
    )


def article_descendants(node) -> list:
    """Return descendant ARTICLE elements, excluding the node itself."""
    return [
        child
        for child in node.iterdescendants()
        if local_name(child) == "ARTICLE"
    ]


def main() -> int:
    print("=" * 120)
    print("P1-03C5B - RAW FORMEX QUOTED-SCOPE PROVENANCE DIAGNOSTIC - HARNESS FIX")
    print("=" * 120)

    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_blank_text=False,
    )

    tree = etree.parse(
        str(CRR_XML),
        parser,
    )

    root = tree.getroot()

    article_520 = find_article(
        root,
        "520",
    )

    if article_520 is None:
        print("ERROR: raw Article 520 not found.")
        return 2

    nested_articles = article_descendants(
        article_520
    )

    nested_ids = [
        normalize_article(
            attr(node, "IDENTIFIER")
        )
        for node in nested_articles
    ]

    quote_nodes = []
    seen = set()

    for nested in nested_articles:
        quote = nearest_ancestor(
            nested,
            "QUOT.S",
        )

        if quote is None:
            continue

        marker = id(quote)

        if marker in seen:
            continue

        seen.add(marker)
        quote_nodes.append(
            quote
        )

    print()
    print("=" * 120)
    print("1. ARTICLE 520 RAW NESTED SCOPE")
    print("=" * 120)

    print(
        "Nested Article IDs:",
        nested_ids,
    )

    print(
        "Distinct QUOT.S ancestors:",
        len(quote_nodes),
    )

    quote_summaries = []

    for index, quote in enumerate(
        quote_nodes,
        start=1,
    ):
        quote_parent = quote.getparent()

        quote_text = node_text(
            quote
        )

        parent_text = (
            node_text(quote_parent)
            if quote_parent is not None
            else ""
        )

        preceding_text = (
            text_before_child(
                quote_parent,
                quote,
            )
            if quote_parent is not None
            else ""
        )

        # If the immediate P contains no meaningful lead-in, inspect successive
        # ancestors while keeping the quote as the child boundary.
        ancestor_contexts = []
        child = quote
        current = quote_parent

        for depth in range(1, 7):
            if current is None:
                break

            before = text_before_child(
                current,
                child,
            )

            ancestor_contexts.append(
                {
                    "depth":
                        depth,

                    "ancestor":
                        local_name(
                            current
                        ),

                    "text_before_child":
                        before[
                            -1500:
                        ],
                }
            )

            child = current
            current = current.getparent()

        combined_preceding = " ".join(
            value[
                "text_before_child"
            ]
            for value in ancestor_contexts
            if value[
                "text_before_child"
            ]
        )

        external_occurrences = (
            legal_references.extract_reference_occurrences(
                combined_preceding,
                source_celex="32013R0575",
                source_article="520",
            )
        )

        external_targets = [
            occurrence.target_celex
            for occurrence in external_occurrences
            if not occurrence.is_self_reference
        ]

        nested_in_quote = [
            normalize_article(
                attr(node, "IDENTIFIER")
            )
            for node in article_descendants(
                quote
            )
        ]

        summary = {
            "quote_index":
                index,

            "quote_attributes":
                {
                    etree.QName(name).localname:
                        value
                    for name, value in quote.attrib.items()
                },

            "quote_parent":
                (
                    local_name(quote_parent)
                    if quote_parent is not None
                    else ""
                ),

            "nested_article_ids":
                nested_in_quote,

            "quote_text_prefix":
                quote_text[
                    :1800
                ],

            "immediate_preceding_text":
                preceding_text[
                    -1800:
                ],

            "ancestor_contexts":
                ancestor_contexts,

            "external_targets_in_preceding_context":
                external_targets,

            "external_occurrences_in_preceding_context":
                [
                    occurrence.as_dict()
                    for occurrence in external_occurrences
                    if not occurrence.is_self_reference
                ],
        }

        quote_summaries.append(
            summary
        )

        print()
        print(
            f"[QUOT.S #{index}]"
        )

        print(
            "Parent:",
            summary[
                "quote_parent"
            ],
        )

        print(
            "Nested Articles:",
            nested_in_quote,
        )

        print(
            "Attributes:",
            summary[
                "quote_attributes"
            ],
        )

        print(
            "Immediate preceding text:",
            summary[
                "immediate_preceding_text"
            ],
        )

        print(
            "External targets found in ancestor lead-in:",
            external_targets,
        )

        print(
            "Quote text prefix:",
            summary[
                "quote_text_prefix"
            ],
        )

        print()
        print(
            "Ancestor lead-in contexts:"
        )

        for context in ancestor_contexts:
            print(
                " ",
                context,
            )

    print()
    print("=" * 120)
    print("2. SCOPE-BINDING ASSERTIONS")
    print("=" * 120)

    all_nested_in_quotes = {
        article_id
        for summary in quote_summaries
        for article_id in summary[
            "nested_article_ids"
        ]
    }

    quote_target_sets = [
        set(
            summary[
                "external_targets_in_preceding_context"
            ]
        )
        for summary in quote_summaries
    ]

    emir_visible = any(
        "32012R0648"
        in targets
        for targets in quote_target_sets
    )

    checks = {
        "nested_articles_exact_50a_to_50d":
            set(
                nested_ids
            )
            == {
                "50A",
                "50B",
                "50C",
                "50D",
            },

        "all_nested_articles_inside_quote_scope":
            all_nested_in_quotes
            == {
                "50A",
                "50B",
                "50C",
                "50D",
            },

        "quoted_scope_exists":
            len(
                quote_nodes
            )
            > 0,

        "emir_target_visible_before_quote":
            emir_visible,
    }

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "article_520_nested_ids":
            nested_ids,

        "quote_count":
            len(
                quote_nodes
            ),

        "quote_summaries":
            quote_summaries,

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
    print("3. RESULT")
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
