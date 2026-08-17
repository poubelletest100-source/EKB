from pathlib import Path
import sys
from collections import Counter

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

tree = etree.parse(
    str(main_xml),
    parser,
)

tables = tree.xpath("//TBL")


def clean_text(node):
    return " ".join(
        "".join(node.itertext()).split()
    )


def nearest_article(node):
    result = node.xpath(
        "ancestor::ARTICLE[1]"
    )

    if not result:
        return None

    return result[0].get("IDENTIFIER")


print("=" * 100)
print("AUDIT DES TABLEAUX FORMEX")
print("=" * 100)

print("XML :", main_xml)
print("Nombre total de <TBL> :", len(tables))


# ----------------------------------------------------------------------
# Inventaire global des balises présentes à l'intérieur des tableaux
# ----------------------------------------------------------------------

tag_counter = Counter()

attribute_counter = Counter()

for table in tables:

    for element in table.iter():

        if isinstance(element.tag, str):

            tag_counter[element.tag] += 1

            for attr_name in element.attrib:
                attribute_counter[attr_name] += 1


print()
print("-" * 100)
print("BALISES UTILISEES DANS LES TABLEAUX")
print("-" * 100)

for tag, count in tag_counter.most_common():
    print(f"{tag:<30} {count:>8}")


print()
print("-" * 100)
print("ATTRIBUTS UTILISES DANS LES TABLEAUX")
print("-" * 100)

for attr, count in attribute_counter.most_common():
    print(f"{attr:<30} {count:>8}")


# ----------------------------------------------------------------------
# Répartition par article
# ----------------------------------------------------------------------

article_counter = Counter(
    nearest_article(table)
    for table in tables
)

print()
print("-" * 100)
print("TABLEAUX PAR ARTICLE")
print("-" * 100)

for article_id, count in sorted(
    article_counter.items(),
    key=lambda x: str(x[0]),
):
    print(
        f"Article {str(article_id):<10}"
        f"{count:>6} tableau(x)"
    )


# ----------------------------------------------------------------------
# Exemples détaillés
# ----------------------------------------------------------------------

print()
print("-" * 100)
print("DETAIL DES 10 PREMIERS TABLEAUX")
print("-" * 100)


for index, table in enumerate(
    tables[:10],
    start=1,
):

    article_id = nearest_article(
        table
    )

    text = clean_text(table)

    print()
    print("=" * 100)
    print(
        f"TABLEAU #{index}"
    )
    print(
        "Article parent :",
        article_id,
    )

    print(
        "Attributs TBL :",
        dict(table.attrib),
    )

    descendants = Counter(
        element.tag
        for element in table.iter()
        if isinstance(
            element.tag,
            str,
        )
    )

    print()
    print("Balises internes :")

    for tag, count in descendants.most_common():
        print(
            f"  {tag:<25} {count:>6}"
        )

    print()
    print(
        "Longueur texte :",
        len(text),
    )

    print()
    print("Début du contenu :")
    print(
        text[:1000]
    )

    # --------------------------------------------------------------
    # Chercher les éléments ayant des attributs
    # potentiellement liés aux fusions / dimensions
    # --------------------------------------------------------------

    interesting = []

    for element in table.iter():

        if (
            isinstance(element.tag, str)
            and element.attrib
        ):

            interesting.append(
                (
                    element.tag,
                    dict(element.attrib),
                    clean_text(element)[:150],
                )
            )

    print()
    print(
        "Éléments avec attributs :",
        len(interesting),
    )

    for tag, attrs, sample in interesting[:30]:

        print()
        print(
            " ",
            tag,
            attrs,
        )

        if sample:
            print(
                "    texte :",
                sample,
            )


print()
print("=" * 100)
print("FIN AUDIT TABLEAUX FORMEX")
print("=" * 100)