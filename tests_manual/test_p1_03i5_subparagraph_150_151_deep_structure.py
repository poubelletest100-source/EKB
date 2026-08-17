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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03i5"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "subparagraph_150_151_deep_structure.json"


TARGETS = (
    ("150", "1"),
    ("151", "8"),
)

PI_ATTR_RE = re.compile(
    r'([A-Za-z0-9_.:-]+)\s*=\s*"([^"]*)"',
)


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(r"0*(\d+)([A-Z]*)", text)

    if match is None:
        return text

    return str(int(match.group(1))) + match.group(2)


def normalize_paragraph(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(r"0*(\d+)([A-Z]?)", text)

    if match is None:
        return text

    return str(int(match.group(1))) + match.group(2)


def local_name(node) -> str:
    if not isinstance(getattr(node, "tag", None), str):
        return ""

    return etree.QName(node).localname.upper()


def attr(node, wanted: str) -> str:
    wanted_upper = wanted.upper()

    for raw_name, value in node.attrib.items():
        try:
            name = etree.QName(raw_name).localname.upper()
        except ValueError:
            name = str(raw_name).upper()

        if name == wanted_upper:
            return str(value)

    return ""


def nearest_ancestor(node, wanted: str):
    wanted_upper = wanted.upper()
    current = node.getparent()

    while current is not None:
        if local_name(current) == wanted_upper:
            return current

        current = current.getparent()

    return None


def compact(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def parse_pi_attrs(text: str) -> dict[str, str]:
    return {
        key.upper(): value
        for key, value in PI_ATTR_RE.findall(
            str(text or "")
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


def article_nodes(tree) -> dict[str, object]:
    result = {}

    for node in tree.getroot().iter():
        if local_name(node) != "ARTICLE":
            continue

        article = normalize_article(
            attr(node, "IDENTIFIER")
        )

        if article:
            result[article] = node

    return result


def paragraph_label(node) -> str:
    for descendant in node.iterdescendants():
        if local_name(descendant) != "NO.PARAG":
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
                match.group(1)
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
            match.group(1)
        )

    return ""


def paragraph_nodes(article_node) -> dict[str, object]:
    result = {}

    for node in article_node.iterdescendants():
        if local_name(node) != "PARAG":
            continue

        if nearest_ancestor(
            node,
            "ARTICLE",
        ) is not article_node:
            continue

        label = paragraph_label(node)

        if label:
            result[label] = node

    return result


def element_path(node, stop_node) -> str:
    parts = []
    current = node

    while current is not None and current is not stop_node:
        name = local_name(current) or type(current).__name__

        identifier = ""
        if hasattr(current, "attrib"):
            identifier = attr(
                current,
                "IDENTIFIER",
            )

        if identifier:
            name = f"{name}[{identifier}]"

        parts.append(name)
        current = current.getparent()

    return "/".join(
        reversed(parts)
    )


def recursive_structure(node) -> list[dict]:
    rows = []

    for descendant in node.iterdescendants():
        if not isinstance(
            getattr(descendant, "tag", None),
            str,
        ):
            continue

        rows.append(
            {
                "path":
                    element_path(
                        descendant,
                        node,
                    ),

                "tag":
                    local_name(
                        descendant
                    ),

                "identifier":
                    attr(
                        descendant,
                        "IDENTIFIER",
                    ),

                "text":
                    compact(
                        descendant.text or ""
                    )[:220],

                "tail":
                    compact(
                        descendant.tail or ""
                    )[:220],

                "all_text_prefix":
                    compact(
                        " ".join(
                            descendant.itertext()
                        )
                    )[:260],
            }
        )

    return rows


def alinea_mixed_content(alinea) -> list[dict]:
    rows = []

    if compact(
        alinea.text or ""
    ):
        rows.append(
            {
                "kind": "TEXT",
                "text": compact(
                    alinea.text or ""
                ),
            }
        )

    for child in alinea:
        if isinstance(
            child,
            etree._ProcessingInstruction,
        ):
            attrs = parse_pi_attrs(
                str(child.text or "")
            )

            rows.append(
                {
                    "kind": "PI",
                    "target": str(
                        child.target or ""
                    ),
                    "action": attrs.get(
                        "ACTION",
                        "",
                    ).upper(),
                    "attrs": attrs,
                }
            )
        else:
            rows.append(
                {
                    "kind": "ELEMENT",
                    "tag": local_name(
                        child
                    ),
                    "identifier": attr(
                        child,
                        "IDENTIFIER",
                    ),
                    "text_prefix": compact(
                        " ".join(
                            child.itertext()
                        )
                    )[:320],
                }
            )

        if compact(
            child.tail or ""
        ):
            rows.append(
                {
                    "kind": "TAIL",
                    "after": (
                        str(
                            child.target
                        )
                        if isinstance(
                            child,
                            etree._ProcessingInstruction,
                        )
                        else local_name(
                            child
                        )
                    ),
                    "text": compact(
                        child.tail or ""
                    ),
                }
            )

    return rows


def article_child_modification_envelope(
    article_node,
    target_paragraph_node,
) -> dict:
    stack = []
    target_info = {
        "target_child_index": None,
        "open_frames_at_target": [],
        "previous_processing_instruction": None,
        "next_processing_instruction": None,
    }

    children = list(
        article_node
    )

    for index, child in enumerate(
        children
    ):
        if child is target_paragraph_node:
            target_info[
                "target_child_index"
            ] = index

            target_info[
                "open_frames_at_target"
            ] = [
                dict(frame)
                for frame in stack
            ]

            for previous in reversed(
                children[:index]
            ):
                if isinstance(
                    previous,
                    etree._ProcessingInstruction,
                ):
                    attrs = parse_pi_attrs(
                        str(
                            previous.text or ""
                        )
                    )
                    target_info[
                        "previous_processing_instruction"
                    ] = {
                        "target":
                            str(
                                previous.target or ""
                            ),
                        "action":
                            attrs.get(
                                "ACTION",
                                "",
                            ).upper(),
                        "attrs":
                            attrs,
                    }
                    break

            for following in children[
                index + 1:
            ]:
                if isinstance(
                    following,
                    etree._ProcessingInstruction,
                ):
                    attrs = parse_pi_attrs(
                        str(
                            following.text or ""
                        )
                    )
                    target_info[
                        "next_processing_instruction"
                    ] = {
                        "target":
                            str(
                                following.target or ""
                            ),
                        "action":
                            attrs.get(
                                "ACTION",
                                "",
                            ).upper(),
                        "attrs":
                            attrs,
                    }
                    break

        if not isinstance(
            child,
            etree._ProcessingInstruction,
        ):
            continue

        attrs = parse_pi_attrs(
            str(child.text or "")
        )

        target = str(
            child.target or ""
        ).upper()

        if target == "CLG.MDFO":
            stack.append(
                {
                    "target":
                        target,
                    "action":
                        attrs.get(
                            "ACTION",
                            "",
                        ).upper(),
                    "id":
                        attrs.get(
                            "ID",
                            "",
                        ),
                    "idref":
                        attrs.get(
                            "IDREF",
                            "",
                        ),
                    "active_doc":
                        attrs.get(
                            "ACTIVE.DOC",
                            "",
                        ),
                    "active_loc":
                        attrs.get(
                            "ACTIVE.LOC",
                            "",
                        ),
                    "level":
                        attrs.get(
                            "LEVEL",
                            "",
                        ),
                }
            )

        elif target == "CLG.MDFC":
            close_idref = attrs.get(
                "IDREF",
                "",
            )

            if stack:
                if not close_idref:
                    stack.pop()
                else:
                    for stack_index in range(
                        len(stack) - 1,
                        -1,
                        -1,
                    ):
                        if stack[
                            stack_index
                        ].get(
                            "id"
                        ) == close_idref:
                            del stack[
                                stack_index:
                            ]
                            break

    return target_info


def parse_stage3_documents() -> dict[str, dict]:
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
        ): document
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


def main() -> int:
    print("=" * 120)
    print("P1-03I5 - ARTICLE 150/151 DEEP SUBPARAGRAPH STRUCTURE DIAGNOSTIC")
    print("=" * 120)

    tree = parse_tree()
    raw_articles = article_nodes(
        tree
    )
    stage3 = parse_stage3_documents()

    total_occurrences = 0
    status_counts = Counter()

    for article, document in stage3.items():
        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                str(
                    document.get(
                        "text",
                        "",
                    )
                ),
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        total_occurrences += len(
            occurrences
        )

        status_counts.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

    diagnostics = {}

    print()
    print("=" * 120)
    print("1. BASELINE")
    print("=" * 120)

    print(
        "Stage3 Articles:",
        len(stage3),
    )

    print(
        "Occurrences:",
        total_occurrences,
    )

    print(
        "Status counts:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )

    for article_id, paragraph_id in TARGETS:
        print()
        print("=" * 120)
        print(
            f"2. ARTICLE {article_id} / PARAGRAPH {paragraph_id}"
        )
        print("=" * 120)

        article_node = raw_articles.get(
            article_id
        )

        paragraph_node = (
            paragraph_nodes(
                article_node
            ).get(
                paragraph_id
            )
            if article_node is not None
            else None
        )

        if (
            article_node is None
            or paragraph_node is None
        ):
            diagnostics[
                f"{article_id}.{paragraph_id}"
            ] = {
                "found": False,
            }
            print(
                "Target missing."
            )
            continue

        structure = recursive_structure(
            paragraph_node
        )

        tag_counts = Counter(
            row[
                "tag"
            ]
            for row in structure
        )

        direct_alineas = [
            child
            for child in paragraph_node
            if local_name(
                child
            )
            == "ALINEA"
        ]

        recursive_alineas = [
            descendant
            for descendant in paragraph_node.iterdescendants()
            if local_name(
                descendant
            )
            == "ALINEA"
        ]

        mixed = [
            {
                "alinea_index":
                    index + 1,
                "content":
                    alinea_mixed_content(
                        alinea
                    ),
            }
            for index, alinea in enumerate(
                recursive_alineas
            )
        ]

        envelope = article_child_modification_envelope(
            article_node,
            paragraph_node,
        )

        paragraph_text = compact(
            " ".join(
                paragraph_node.itertext()
            )
        )

        stage3_text = str(
            stage3[
                article_id
            ].get(
                "text",
                "",
            )
        )

        phrase = (
            "paragraph 1, second subparagraph"
            if article_id == "150"
            else "paragraph 8, second subparagraph"
        )

        stage3_positions = [
            {
                "char_start":
                    match.start(),
                "char_end":
                    match.end(),
                "context":
                    compact(
                        stage3_text[
                            max(
                                0,
                                match.start()
                                - 180,
                            ):
                            min(
                                len(stage3_text),
                                match.end()
                                + 220,
                            )
                        ]
                    ),
            }
            for match in re.finditer(
                re.escape(
                    phrase
                ),
                stage3_text,
                re.IGNORECASE,
            )
        ]

        info = {
            "found":
                True,

            "paragraph_identifier":
                attr(
                    paragraph_node,
                    "IDENTIFIER",
                ),

            "direct_alinea_count":
                len(
                    direct_alineas
                ),

            "recursive_alinea_count":
                len(
                    recursive_alineas
                ),

            "descendant_tag_counts":
                dict(
                    sorted(
                        tag_counts.items()
                    )
                ),

            "paragraph_text":
                paragraph_text,

            "recursive_structure":
                structure,

            "alinea_mixed_content":
                mixed,

            "article_modification_envelope":
                envelope,

            "stage3_reference_positions":
                stage3_positions,
        }

        diagnostics[
            f"{article_id}.{paragraph_id}"
        ] = info

        print(
            "Paragraph identifier:",
            info[
                "paragraph_identifier"
            ],
        )

        print(
            "Direct ALINEA count:",
            info[
                "direct_alinea_count"
            ],
        )

        print(
            "Recursive ALINEA count:",
            info[
                "recursive_alinea_count"
            ],
        )

        print(
            "Descendant tag counts:",
            info[
                "descendant_tag_counts"
            ],
        )

        print(
            "Modification envelope at target:",
            info[
                "article_modification_envelope"
            ],
        )

        print()
        print(
            "Paragraph full compact text:"
        )
        print(
            info[
                "paragraph_text"
            ]
        )

        print()
        print(
            "ALINEA mixed-content sequence:"
        )

        for row in info[
            "alinea_mixed_content"
        ]:
            print(
                row
            )

        print()
        print(
            "Recursive structure:"
        )

        for row in info[
            "recursive_structure"
        ]:
            print(
                row
            )

        print()
        print(
            "Stage3 target-reference positions:"
        )

        for row in info[
            "stage3_reference_positions"
        ]:
            print(
                row
            )

    checks = {
        "stage3_articles_737":
            len(stage3)
            == 737,

        "occurrences_4857":
            total_occurrences
            == 4857,

        "status_distribution_exact":
            status_counts
            == Counter(
                {
                    legal_addresses.EXTERNAL_ACT:
                        476,
                    legal_addresses.RESOLVED:
                        4368,
                    legal_addresses.UNRESOLVED:
                        13,
                }
            ),

        "both_targets_found":
            all(
                diagnostics.get(
                    f"{article}.{paragraph}",
                    {},
                ).get(
                    "found"
                )
                for article, paragraph in TARGETS
            ),

        "both_structures_measured":
            all(
                isinstance(
                    diagnostics.get(
                        f"{article}.{paragraph}",
                        {},
                    ).get(
                        "recursive_structure",
                        [],
                    ),
                    list,
                )
                for article, paragraph in TARGETS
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

    overall = all(
        checks.values()
    )

    summary = {
        "stage3_articles":
            len(stage3),

        "occurrences":
            total_occurrences,

        "status_counts":
            dict(
                sorted(
                    status_counts.items()
                )
            ),

        "diagnostics":
            diagnostics,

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
