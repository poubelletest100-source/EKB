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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03i4"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "subparagraph_residual_structure_diagnostic.json"


TARGETS = {
    "270E": None,
    "150": "1",
    "151": "8",
}

ORDINAL_RE = re.compile(
    r"\b(first|second|third|fourth|fifth|last|penultimate)\s+subparagraph\b",
    re.IGNORECASE,
)

PI_ATTR_RE = re.compile(
    r'([A-Za-z0-9_.:-]+)\s*=\s*"([^"]*)"',
)


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group(1)))
        + match.group(2)
    )


def normalize_paragraph(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group(1)))
        + match.group(2)
    )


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


def node_path(node, stop=None) -> str:
    parts = []
    current = node

    while current is not None and current is not stop:
        name = local_name(current)

        if not name:
            if isinstance(current, etree._ProcessingInstruction):
                name = f"PI:{current.target}"
            else:
                name = type(current).__name__

        identifier = attr(
            current,
            "IDENTIFIER",
        ) if isinstance(
            getattr(current, "attrib", None),
            dict,
        ) else ""

        if identifier:
            name = f"{name}[{identifier}]"

        parts.append(name)
        current = current.getparent()

    return "/".join(
        reversed(parts)
    )


def compact(text: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(text or ""),
    ).strip()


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
            attr(
                node,
                "IDENTIFIER",
            )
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


def direct_children(node) -> list[dict]:
    rows = []

    for index, child in enumerate(node):
        if isinstance(
            child,
            etree._ProcessingInstruction,
        ):
            attrs = {
                key.upper(): value
                for key, value in PI_ATTR_RE.findall(
                    str(child.text or "")
                )
            }

            rows.append(
                {
                    "index": index,
                    "kind": "PI",
                    "target": str(child.target or ""),
                    "action": attrs.get("ACTION", "").upper(),
                    "attrs": attrs,
                }
            )
            continue

        rows.append(
            {
                "index": index,
                "kind": "ELEMENT",
                "tag": local_name(child),
                "identifier": attr(
                    child,
                    "IDENTIFIER",
                ),
                "text_prefix": compact(
                    " ".join(
                        child.itertext()
                    )
                )[:180],
            }
        )

    return rows


def all_alinea_rows(node, *, stop_node) -> list[dict]:
    rows = []

    for candidate in node.iterdescendants():
        if local_name(candidate) != "ALINEA":
            continue

        nearest_parag = nearest_ancestor(
            candidate,
            "PARAG",
        )

        if local_name(stop_node) == "PARAG":
            if nearest_parag is not stop_node:
                continue
        elif nearest_ancestor(
            candidate,
            "ARTICLE",
        ) is not stop_node:
            continue

        rows.append(
            {
                "path": node_path(
                    candidate,
                    stop=stop_node,
                ),
                "parent_tag": local_name(
                    candidate.getparent()
                ),
                "text_prefix": compact(
                    " ".join(
                        candidate.itertext()
                    )
                )[:240],
            }
        )

    return rows


def all_pi_rows(node, *, stop_node) -> list[dict]:
    rows = []

    for candidate in node.iter():
        if not isinstance(
            candidate,
            etree._ProcessingInstruction,
        ):
            continue

        if local_name(stop_node) == "PARAG":
            if nearest_ancestor(
                candidate,
                "PARAG",
            ) is not stop_node:
                continue
        elif nearest_ancestor(
            candidate,
            "ARTICLE",
        ) is not stop_node:
            continue

        attrs = {
            key.upper(): value
            for key, value in PI_ATTR_RE.findall(
                str(candidate.text or "")
            )
        }

        rows.append(
            {
                "target": str(candidate.target or ""),
                "action": attrs.get("ACTION", "").upper(),
                "attrs": attrs,
                "parent_tag": local_name(
                    candidate.getparent()
                ) if candidate.getparent() is not None else "",
                "path": node_path(
                    candidate.getparent(),
                    stop=stop_node,
                ) if candidate.getparent() is not None else "",
            }
        )

    return rows


def parse_documents() -> dict[str, dict]:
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


def stage3_reference_samples(
    document: dict,
) -> list[dict]:
    text = str(
        document.get(
            "text",
            "",
        )
    )

    rows = []

    for match in ORDINAL_RE.finditer(text):
        rows.append(
            {
                "matched_text": match.group(0),
                "char_start": match.start(),
                "char_end": match.end(),
                "context": compact(
                    text[
                        max(
                            0,
                            match.start() - 180,
                        ):
                        min(
                            len(text),
                            match.end() + 220,
                        )
                    ]
                ),
            }
        )

    return rows


def main() -> int:
    print("=" * 120)
    print("P1-03I4A - CORRECTED RESIDUAL SUBPARAGRAPH STRUCTURE DIAGNOSTIC")
    print("=" * 120)

    tree = parse_tree()
    articles = article_nodes(tree)
    stage3 = parse_documents()

    total_occurrences = 0
    status_counts = Counter()

    for document in stage3.values():
        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                str(
                    document.get(
                        "text",
                        "",
                    )
                ),
                source_celex="32013R0575",
                source_article=normalize_article(
                    str(
                        document.get(
                            "metadata",
                            {},
                        ).get(
                            "Article_number",
                            "",
                        )
                    )
                ),
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        total_occurrences += len(occurrences)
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
        "Stage3 documents:",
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

    for article_id, paragraph_id in TARGETS.items():
        print()
        print("=" * 120)
        print(
            f"2. ARTICLE {article_id}"
            + (
                f" / PARAGRAPH {paragraph_id}"
                if paragraph_id
                else ""
            )
        )
        print("=" * 120)

        article_node = articles.get(
            article_id
        )

        document = stage3.get(
            article_id
        )

        if article_node is None or document is None:
            diagnostics[article_id] = {
                "found": False,
            }
            print(
                "Missing raw or Stage3 Article."
            )
            continue

        parags = paragraph_nodes(
            article_node
        )

        target_node = (
            parags.get(
                paragraph_id
            )
            if paragraph_id
            else article_node
        )

        article_direct_children = direct_children(
            article_node
        )

        target_direct_children = (
            direct_children(
                target_node
            )
            if target_node is not None
            else []
        )

        article_alineas = all_alinea_rows(
            article_node,
            stop_node=article_node,
        )

        target_alineas = (
            all_alinea_rows(
                target_node,
                stop_node=target_node,
            )
            if target_node is not None
            else []
        )

        article_pis = all_pi_rows(
            article_node,
            stop_node=article_node,
        )

        target_pis = (
            all_pi_rows(
                target_node,
                stop_node=target_node,
            )
            if target_node is not None
            else []
        )

        samples = stage3_reference_samples(
            document
        )

        info = {
            "found": True,
            "paragraph_labels": sorted(
                parags
            ),
            "article_direct_children": article_direct_children,
            "article_alineas": article_alineas,
            "article_pi_count": len(
                article_pis
            ),
            "article_pis": article_pis,
            "target_found": target_node is not None,
            "target_direct_children": target_direct_children,
            "target_alineas": target_alineas,
            "target_pi_count": len(
                target_pis
            ),
            "target_pis": target_pis,
            "stage3_subparagraph_samples": samples,
        }

        diagnostics[article_id] = info

        print(
            "Paragraph labels:",
            info[
                "paragraph_labels"
            ],
        )

        print(
            "Article direct children:",
            info[
                "article_direct_children"
            ],
        )

        print(
            "Article ALINEA count:",
            len(
                info[
                    "article_alineas"
                ]
            ),
        )

        print(
            "Article PI count:",
            info[
                "article_pi_count"
            ],
        )

        if paragraph_id:
            print(
                "Target paragraph found:",
                info[
                    "target_found"
                ],
            )

            print(
                "Target direct children:",
                info[
                    "target_direct_children"
                ],
            )

            print(
                "Target ALINEA count:",
                len(
                    info[
                        "target_alineas"
                    ]
                ),
            )

            print(
                "Target PI count:",
                info[
                    "target_pi_count"
                ],
            )

            print(
                "Target PIs:",
                info[
                    "target_pis"
                ],
            )

        print(
            "Stage3 subparagraph references:",
            info[
                "stage3_subparagraph_samples"
            ],
        )

    article_270e = diagnostics.get(
        "270E",
        {},
    )

    article_150 = diagnostics.get(
        "150",
        {},
    )

    article_151 = diagnostics.get(
        "151",
        {},
    )

    article_270e_unumbered_structure = (
        article_270e.get(
            "found"
        )
        and not article_270e.get(
            "paragraph_labels"
        )
        and len(
            article_270e.get(
                "article_alineas",
                [],
            )
        )
        >= 1
    )

    target_150_deleted_or_replaced = any(
        row.get(
            "action"
        )
        in {
            "DELETED",
            "REPLACED",
        }
        for row in article_150.get(
            "target_pis",
            [],
        )
    )

    target_151_deleted_or_replaced = any(
        row.get(
            "action"
        )
        in {
            "DELETED",
            "REPLACED",
        }
        for row in article_151.get(
            "target_pis",
            [],
        )
    )

    article_150_any_modification = any(
        row.get(
            "action"
        )
        in {
            "DELETED",
            "REPLACED",
            "INSERTED",
        }
        for row in article_150.get(
            "article_pis",
            [],
        )
    )

    article_151_any_modification = any(
        row.get(
            "action"
        )
        in {
            "DELETED",
            "REPLACED",
            "INSERTED",
        }
        for row in article_151.get(
            "article_pis",
            [],
        )
    )

    print()
    print("=" * 120)
    print("3. RESIDUAL DECISION SIGNALS")
    print("=" * 120)

    print(
        "270E has no numbered PARAG and has direct/article ALINEA structure:",
        article_270e_unumbered_structure,
    )

    print(
        "150(1) target contains DELETED/REPLACED PI:",
        target_150_deleted_or_replaced,
    )

    print(
        "151(8) target contains DELETED/REPLACED PI:",
        target_151_deleted_or_replaced,
    )

    print(
        "Article 150 contains any modification PI:",
        article_150_any_modification,
    )

    print(
        "Article 151 contains any modification PI:",
        article_151_any_modification,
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

        "all_three_articles_found":
            all(
                diagnostics.get(
                    article,
                    {},
                ).get(
                    "found"
                )
                for article in TARGETS
            ),

        "150_target_found":
            article_150.get(
                "target_found"
            )
            is True,

        "151_target_found":
            article_151.get(
                "target_found"
            )
            is True,

        "residual_structure_measured":
            all(
                isinstance(
                    diagnostics.get(
                        article,
                        {},
                    ).get(
                        "article_direct_children",
                        [],
                    ),
                    list,
                )
                for article in TARGETS
            ),
    }

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "stage3_documents":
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

        "decision_signals":
            {
                "article_270e_unumbered_structure":
                    article_270e_unumbered_structure,

                "article_150_target_deleted_or_replaced":
                    target_150_deleted_or_replaced,

                "article_151_target_deleted_or_replaced":
                    target_151_deleted_or_replaced,

                "article_150_any_modification":
                    article_150_any_modification,

                "article_151_any_modification":
                    article_151_any_modification,
            },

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
    print("5. RESULT")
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
