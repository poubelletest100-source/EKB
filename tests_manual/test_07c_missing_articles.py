from pathlib import Path
import sys

from lxml import etree

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config


REG_ID = "02013R0575-20260626"

xml_dir = (
    config.DATA_PATH
    / config.INPUTS_FOLDER
    / REG_ID
    / "xml"
)

main_xml = next(
    p for p in xml_dir.glob("*.xml")
    if not p.name.endswith(".doc.xml")
)

missing_ids = [
    "012",
    "015",
    "016",
    "017",
    "050A",
    "050B",
    "050C",
    "050D",
    "095",
    "096",
    "097",
    "098",
    "155",
    "167",
    "202",
    "217",
    "225",
    "388",
    "430B",
    "467",
    "496",
]


parser = etree.XMLParser(
    recover=True,
    remove_blank_text=False,
)

tree = etree.parse(str(main_xml), parser)


def describe_node(node):
    if isinstance(node, etree._ProcessingInstruction):
        return f"PI target={node.target!r} text={node.text!r}"

    if isinstance(node.tag, str):
        identifier = node.get("IDENTIFIER")
        suffix = f" IDENTIFIER={identifier!r}" if identifier else ""
        return f"<{node.tag}>{suffix}"

    return repr(node)


print("=" * 100)
print("AUDIT DES 21 ARTICLES ABSENTS DU JSON")
print("=" * 100)
print("XML :", main_xml)
print()


deleted_count = 0
non_deleted_count = 0


for article_id in missing_ids:

    nodes = tree.xpath(
        f'//ARTICLE[@IDENTIFIER="{article_id}"]'
    )

    print()
    print("=" * 100)
    print("ARTICLE", article_id)
    print("=" * 100)

    if not nodes:
        print("ARTICLE INTROUVABLE DANS LE XML")
        continue

    article = nodes[0]

    # ----------------------------------------------------------
    # Titre
    # ----------------------------------------------------------

    title_nodes = article.xpath("./TI.ART")

    if title_nodes:
        title = " ".join(
            "".join(title_nodes[0].itertext()).split()
        )
    else:
        title = ""

    print("Titre :", title)

    # ----------------------------------------------------------
    # Texte
    # ----------------------------------------------------------

    article_text = " ".join(
        "".join(article.itertext()).split()
    )

    print("Longueur texte :", len(article_text))

    if article_text:
        print(
            "Début texte :",
            article_text[:250],
        )

    # ----------------------------------------------------------
    # Processing Instructions DANS l'article
    # ----------------------------------------------------------

    inner_pis = article.xpath(
        ".//processing-instruction()"
    )

    print()
    print(
        "Processing Instructions dans l'article :",
        len(inner_pis),
    )

    for pi in inner_pis:
        print(
            "  -",
            f"target={pi.target!r}",
            f"text={pi.text!r}",
        )

    # ----------------------------------------------------------
    # Siblings précédents / suivants
    # ----------------------------------------------------------

    parent = article.getparent()

    siblings = list(parent)
    index = siblings.index(article)

    previous_nodes = siblings[
        max(0, index - 5):index
    ]

    next_nodes = siblings[
        index + 1:index + 6
    ]

    print()
    print("5 siblings précédents :")

    if previous_nodes:
        for node in previous_nodes:
            print("  -", describe_node(node))
    else:
        print("  aucun")

    print()
    print("5 siblings suivants :")

    if next_nodes:
        for node in next_nodes:
            print("  -", describe_node(node))
    else:
        print("  aucun")

    # ----------------------------------------------------------
    # Recherche locale ACTION=DELETED
    # ----------------------------------------------------------

    context_nodes = (
        previous_nodes
        + [article]
        + next_nodes
    )

    context_xml = "\n".join(
        etree.tostring(
            node,
            encoding="unicode",
        )
        for node in context_nodes
    )

    is_deleted_context = (
        'ACTION="DELETED"' in context_xml
        or "ACTION='DELETED'" in context_xml
    )

    print()
    print(
        'ACTION="DELETED" dans le contexte :',
        is_deleted_context,
    )

    if is_deleted_context:
        deleted_count += 1
    else:
        non_deleted_count += 1


print()
print("=" * 100)
print("RESUME")
print("=" * 100)

print(
    "Articles avec ACTION=DELETED dans le contexte :",
    deleted_count,
)

print(
    "Articles sans ACTION=DELETED dans le contexte :",
    non_deleted_count,
)