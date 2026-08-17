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

parser = etree.XMLParser(
    recover=True,
    remove_blank_text=False,
)

tree = etree.parse(str(main_xml), parser)


TARGETS = [
    "050A",
    "050B",
    "050C",
    "050D",
]

# Articles témoins qui, eux, sont présents dans le JSON
CONTROLS = [
    "049",
    "050",
    "051",
    "052",
]


def short_text(node, max_len=100):
    if not isinstance(node.tag, str):
        return ""

    text = " ".join(
        "".join(node.itertext()).split()
    )

    if len(text) > max_len:
        text = text[:max_len] + "..."

    return text


def describe(node):
    if isinstance(node, etree._ProcessingInstruction):
        return (
            f"PI target={node.target!r} "
            f"text={node.text!r}"
        )

    if not isinstance(node.tag, str):
        return repr(node)

    attrs = []

    for key in (
        "IDENTIFIER",
        "TYPE",
        "LEVEL",
        "FILE",
        "ID",
    ):
        value = node.get(key)

        if value:
            attrs.append(f"{key}={value!r}")

    suffix = (
        " " + " ".join(attrs)
        if attrs
        else ""
    )

    return f"<{node.tag}>{suffix}"


def print_ancestor_chain(article):

    print()
    print("CHAINE DES ANCETRES :")

    chain = []

    node = article

    while node is not None:
        chain.append(node)
        node = node.getparent()

    chain.reverse()

    for depth, node in enumerate(chain):
        if isinstance(node.tag, str):
            print(
                "  " * depth
                + describe(node)
            )


def print_parent_context(node):

    parent = node.getparent()

    if parent is None:
        return

    children = list(parent)

    try:
        index = children.index(node)
    except ValueError:
        return

    before = children[
        max(0, index - 10):index
    ]

    after = children[
        index + 1:index + 11
    ]

    print()
    print(
        "Parent immédiat :",
        describe(parent),
    )

    print()
    print("10 siblings précédents :")

    for sibling in before:
        print("  -", describe(sibling))

    print()
    print("10 siblings suivants :")

    for sibling in after:
        print("  -", describe(sibling))


def inspect_article(article_id):

    result = tree.xpath(
        f'//ARTICLE[@IDENTIFIER="{article_id}"]'
    )

    print()
    print("=" * 100)
    print("ARTICLE", article_id)
    print("=" * 100)

    if not result:
        print("INTROUVABLE")
        return

    article = result[0]

    print(
        "Titre / texte :",
        short_text(article, 180),
    )

    print_ancestor_chain(article)

    print_parent_context(article)

    # ------------------------------------------------------
    # Inspecter chaque niveau parent
    # ------------------------------------------------------

    print()
    print("CONTEXTE AUX NIVEAUX SUPERIEURS :")

    ancestor = article.getparent()
    level = 1

    while ancestor is not None:

        parent = ancestor.getparent()

        if parent is None:
            break

        siblings = list(parent)

        try:
            index = siblings.index(ancestor)
        except ValueError:
            ancestor = parent
            level += 1
            continue

        before = siblings[
            max(0, index - 5):index
        ]

        after = siblings[
            index + 1:index + 6
        ]

        print()
        print(
            f"Niveau {level}:",
            describe(ancestor),
        )

        deleted_pis = []

        for node in before + after:
            if isinstance(
                node,
                etree._ProcessingInstruction,
            ):
                if (
                    'ACTION="DELETED"' in (node.text or "")
                ):
                    deleted_pis.append(node)

        print(
            "  ACTION=DELETED à proximité :",
            len(deleted_pis),
        )

        for pi in deleted_pis:
            print(
                "   -",
                describe(pi),
            )

        ancestor = parent
        level += 1


print("=" * 100)
print("AUDIT STRUCTUREL ARTICLES FORMEX")
print("=" * 100)
print("XML :", main_xml)


print()
print("# ARTICLES MANQUANTS")

for article_id in TARGETS:
    inspect_article(article_id)


print()
print()
print("# ARTICLES TEMOINS PRESENTS DANS LE JSON")

for article_id in CONTROLS:
    inspect_article(article_id)