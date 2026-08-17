from pathlib import Path
import sys
import re
from collections import Counter

from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config


REG_ID = "02013R0575-20260626"

base_dir = (
    config.DATA_PATH
    / config.INPUTS_FOLDER
    / REG_ID
)

xml_dir = base_dir / "xml"

main_xml = next(
    p for p in xml_dir.glob("*.xml")
    if not p.name.endswith(".doc.xml")
)


parser = etree.XMLParser(
    recover=True,
    remove_blank_text=False,
)

tree = etree.parse(
    str(main_xml),
    parser,
)

root = tree.getroot()


def normalize(text):
    return re.sub(
        r"\s+",
        " ",
        text or "",
    ).strip()


def node_text(node):
    return normalize(
        "".join(
            node.itertext()
        )
    )


def ancestor_chain(node):

    chain = []

    current = node

    while current is not None:

        if isinstance(
            current.tag,
            str,
        ):
            chain.append(
                current.tag
            )

        current = current.getparent()

    chain.reverse()

    return " > ".join(chain)


print("=" * 110)
print("RECHERCHE GLOBALE DES CONSIDERANTS / RECITALS")
print("=" * 110)

print("XML :", main_xml)


# ======================================================================
# 1. Chercher les noms de balises susceptibles de représenter
#    des considérants.
# ======================================================================

tag_counter = Counter()

for node in root.iter():

    if isinstance(
        node.tag,
        str,
    ):
        tag_counter[
            node.tag
        ] += 1


print()
print("-" * 110)
print("BALISES CONTENANT DES MOTS CLES")
print("-" * 110)

keywords = (
    "PREAMBLE",
    "RECITAL",
    "CONSID",
    "WHEREAS",
)

matching_tags = []

for tag, count in sorted(
    tag_counter.items()
):

    upper_tag = tag.upper()

    if any(
        keyword in upper_tag
        for keyword in keywords
    ):

        matching_tags.append(
            (
                tag,
                count,
            )
        )

        print(
            f"{tag:<40}",
            count,
        )


if not matching_tags:
    print(
        "Aucune balise correspondante."
    )


# ======================================================================
# 2. Recherche textuelle de "Whereas"
# ======================================================================

print()
print("-" * 110)
print('RECHERCHE DU TEXTE "WHEREAS"')
print("-" * 110)


whereas_nodes = []

for node in root.iter():

    if not isinstance(
        node.tag,
        str,
    ):
        continue

    text = node_text(
        node
    )

    if (
        text
        and "whereas" in text.lower()
    ):

        whereas_nodes.append(
            node
        )


print(
    "Nœuds contenant 'whereas' :",
    len(whereas_nodes),
)


# Éviter d'imprimer tous les ancêtres qui contiennent
# mécaniquement le même texte.
seen_texts = set()

shown = 0

for node in whereas_nodes:

    text = node_text(
        node
    )

    key = text[:500].lower()

    if key in seen_texts:
        continue

    seen_texts.add(
        key
    )

    print()
    print(
        "Balise :",
        node.tag,
    )

    print(
        "Ancêtres :",
        ancestor_chain(
            node
        ),
    )

    print(
        "Texte :",
        text[:1500],
    )

    shown += 1

    if shown >= 20:
        break


# ======================================================================
# 3. Chercher des motifs classiques de considérants :
#       (1)
#       (2)
#       ...
#
# On cherche surtout en dehors de ENACTING.TERMS pour éviter
# de confondre les paragraphes d'articles.
# ======================================================================

print()
print("-" * 110)
print("ELEMENTS NUMEROTES HORS ENACTING.TERMS")
print("-" * 110)


numbered_candidates = []

for node in root.iter():

    if not isinstance(
        node.tag,
        str,
    ):
        continue

    # Exclure les articles normatifs.
    if node.xpath(
        "ancestor-or-self::ENACTING.TERMS"
    ):
        continue

    no_p = node.xpath(
        "./NO.P"
    )

    if not no_p:
        continue

    number = node_text(
        no_p[0]
    )

    text = node_text(
        node
    )

    if (
        number
        and text
    ):
        numbered_candidates.append(
            (
                node,
                number,
                text,
            )
        )


print(
    "Éléments numérotés hors ENACTING.TERMS :",
    len(numbered_candidates),
)


for index, (
    node,
    number,
    text,
) in enumerate(
    numbered_candidates[:50],
    start=1,
):

    print()
    print(
        f"#{index}",
        "Balise=",
        node.tag,
        "Numéro=",
        repr(number),
    )

    print(
        "Ancêtres :",
        ancestor_chain(
            node
        ),
    )

    print(
        "Texte :",
        text[:1000],
    )


# ======================================================================
# 4. Texte existant AVANT ENACTING.TERMS
# ======================================================================

print()
print("-" * 110)
print("TEXTE HORS ENACTING.TERMS ET HORS CONS.ANNEX")
print("-" * 110)


text_nodes = root.xpath(
    ".//text()["
    "not(ancestor::ENACTING.TERMS)"
    " and "
    "not(ancestor::CONS.ANNEX)"
    "]"
)

outside_text = normalize(
    " ".join(
        str(value)
        for value in text_nodes
    )
)


print(
    "Longueur texte :",
    len(outside_text),
)

print()
print(
    "Début :"
)

print(
    outside_text[:5000]
)


# ======================================================================
# RESUME
# ======================================================================

print()
print("=" * 110)
print("RESUME")
print("=" * 110)

print(
    "Balises liées au préambule/recitals :",
    len(matching_tags),
)

print(
    "Nœuds contenant 'whereas' :",
    len(whereas_nodes),
)

print(
    "Éléments numérotés hors ENACTING.TERMS :",
    len(numbered_candidates),
)

print(
    "Longueur texte hors ENACTING.TERMS "
    "et hors CONS.ANNEX :",
    len(outside_text),
)

print()
print("=" * 110)
print("FIN")
print("=" * 110)