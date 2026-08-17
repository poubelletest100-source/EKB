from pathlib import Path
import sys
import json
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

json_path = (
    base_dir
    / "json"
    / f"{REG_ID}.json"
)


# ======================================================================
# OUTILS
# ======================================================================

def normalize(value):
    if value is None:
        return ""

    return re.sub(
        r"\s+",
        " ",
        value,
    ).strip()


def compact(value):
    return re.sub(
        r"\s+",
        "",
        normalize(value).lower(),
    )


def node_text(node):
    return normalize(
        "".join(
            node.itertext()
        )
    )


# ======================================================================
# CHARGEMENT XML
# ======================================================================

parser = etree.XMLParser(
    recover=True,
    remove_blank_text=False,
)

tree = etree.parse(
    str(main_xml),
    parser,
)


# ======================================================================
# CHARGEMENT JSON
# ======================================================================

data = json.loads(
    json_path.read_text(
        encoding="utf-8"
    )
)


json_objects = []

for index, item in enumerate(data):

    metadata = item.get(
        "metadata",
        {},
    )

    text = item.get(
        "text",
        "",
    )

    json_objects.append(
        {
            "index": index,
            "article": metadata.get(
                "Article_number"
            ),
            "content_type": metadata.get(
                "content_type",
                "article",
            ),
            "text": text,
            "compact": compact(text),
        }
    )


# ======================================================================
# CONS.ANNEX
# ======================================================================

annexes = tree.xpath(
    "//CONS.ANNEX"
)


print("=" * 110)
print("AUDIT EXHAUSTIF CONS.ANNEX")
print("=" * 110)

print("XML :", main_xml)
print("JSON:", json_path)

print()
print(
    "Nombre de CONS.ANNEX :",
    len(annexes),
)


# ======================================================================
# INVENTAIRE GLOBAL
# ======================================================================

global_tags = Counter()
global_attributes = Counter()

total_all_text = 0
total_non_table_text = 0


for annex in annexes:

    for element in annex.iter():

        if not isinstance(
            element.tag,
            str,
        ):
            continue

        global_tags[
            element.tag
        ] += 1

        for attr in element.attrib:
            global_attributes[
                attr
            ] += 1


print()
print("-" * 110)
print("BALISES DANS CONS.ANNEX")
print("-" * 110)

for tag, count in global_tags.most_common():

    print(
        f"{tag:<35}",
        count,
    )


print()
print("-" * 110)
print("ATTRIBUTS DANS CONS.ANNEX")
print("-" * 110)

for attr, count in global_attributes.most_common():

    print(
        f"{attr:<35}",
        count,
    )


# ======================================================================
# AUDIT ANNEXE PAR ANNEXE
# ======================================================================

for annex_index, annex in enumerate(
    annexes,
    start=1,
):

    print()
    print("=" * 110)
    print(
        f"CONS.ANNEX #{annex_index}"
    )
    print("=" * 110)

    print(
        "Attributs :",
        dict(annex.attrib),
    )

    # ------------------------------------------------------------------
    # Enfants directs
    # ------------------------------------------------------------------

    direct_children = [
        child
        for child in annex
        if isinstance(
            child.tag,
            str,
        )
    ]

    print()
    print(
        "Enfants directs :"
    )

    for child in direct_children:

        print(
            "  -",
            child.tag,
            dict(child.attrib),
        )

    # ------------------------------------------------------------------
    # Titres possibles
    # ------------------------------------------------------------------

    title_nodes = annex.xpath(
        ".//TITLE | .//TI | .//STI"
    )

    print()
    print(
        "Titres / TI / STI :",
        len(title_nodes),
    )

    for node in title_nodes[:30]:

        text = node_text(
            node
        )

        if text:

            print(
                "  -",
                node.tag,
                ":",
                text[:500],
            )

    # ------------------------------------------------------------------
    # Statistiques principales
    # ------------------------------------------------------------------

    tables = annex.xpath(
        ".//TBL"
    )

    formulas = annex.xpath(
        ".//FORMULA"
    )

    inclusions = annex.xpath(
        ".//INCL.ELEMENT"
    )

    articles = annex.xpath(
        ".//ARTICLE"
    )

    divisions = annex.xpath(
        ".//DIVISION"
    )

    paragraphs = annex.xpath(
        ".//P | .//PARAG | .//ALINEA"
    )

    lists = annex.xpath(
        ".//LIST"
    )

    print()
    print("Statistiques :")

    print(
        "  TBL          :",
        len(tables),
    )

    print(
        "  FORMULA      :",
        len(formulas),
    )

    print(
        "  INCL.ELEMENT :",
        len(inclusions),
    )

    print(
        "  ARTICLE      :",
        len(articles),
    )

    print(
        "  DIVISION     :",
        len(divisions),
    )

    print(
        "  P/PARAG/etc. :",
        len(paragraphs),
    )

    print(
        "  LIST         :",
        len(lists),
    )

    # ------------------------------------------------------------------
    # Texte total
    # ------------------------------------------------------------------

    full_text = node_text(
        annex
    )

    total_all_text += len(
        full_text
    )

    print()
    print(
        "Longueur texte total :",
        len(full_text),
    )

    print()
    print(
        "Début texte total :"
    )

    print(
        full_text[:1500]
    )

    # ------------------------------------------------------------------
    # Texte HORS TBL
    #
    # Important :
    # les text() situés sous un TBL sont explicitement exclus.
    # ------------------------------------------------------------------

    non_table_text_nodes = annex.xpath(
        ".//text()[not(ancestor::TBL)]"
    )

    non_table_text = normalize(
        " ".join(
            str(value)
            for value
            in non_table_text_nodes
        )
    )

    total_non_table_text += len(
        non_table_text
    )

    print()
    print(
        "Longueur texte hors TBL :",
        len(non_table_text),
    )

    print()
    print(
        "Début texte hors TBL :"
    )

    print(
        non_table_text[:2000]
    )

    # ------------------------------------------------------------------
    # Construire des empreintes sur le texte NON TABULAIRE
    # ------------------------------------------------------------------

    if len(non_table_text) < 100:

        print()
        print(
            "Pas assez de texte hors tableaux "
            "pour créer des empreintes robustes."
        )

        continue

    # Taille raisonnable pour éviter
    # les collisions lexicales.
    window = 300

    positions = [
        (
            "DEBUT",
            0,
        ),
    ]

    if len(non_table_text) > (
        window * 3
    ):

        middle = (
            len(non_table_text)
            // 2
        )

        positions.append(
            (
                "MILIEU",
                max(
                    0,
                    middle
                    - window // 2,
                ),
            )
        )

    if len(non_table_text) > window:

        positions.append(
            (
                "FIN",
                max(
                    0,
                    len(non_table_text)
                    - window,
                ),
            )
        )

    print()
    print("-" * 110)
    print(
        "EMPREINTES TEXTE HORS TABLEAUX"
    )
    print("-" * 110)

    for label, start in positions:

        signature = (
            non_table_text[
                start:start + window
            ]
        )

        signature_compact = compact(
            signature
        )

        matches = []

        for obj in json_objects:

            if (
                signature_compact
                and signature_compact
                in obj["compact"]
            ):

                matches.append(
                    obj
                )

        print()
        print(
            "Empreinte :",
            label,
        )

        print(
            "Longueur :",
            len(signature),
        )

        print(
            "Correspondances JSON :",
            len(matches),
        )

        print()
        print(
            "Signature :"
        )

        print(
            signature
        )

        if matches:

            print()
            print(
                "Objets correspondants :"
            )

            for match in matches[:20]:

                print(
                    "  index=",
                    match["index"],
                    "Article=",
                    match["article"],
                    "content_type=",
                    match["content_type"],
                )


# ======================================================================
# RESUME GLOBAL
# ======================================================================

print()
print("=" * 110)
print("RESUME GLOBAL")
print("=" * 110)

print(
    "CONS.ANNEX :",
    len(annexes),
)

print(
    "Texte total dans CONS.ANNEX :",
    total_all_text,
    "caractères",
)

print(
    "Texte hors tableaux :",
    total_non_table_text,
    "caractères",
)

print(
    "Texte contenu dans/associé aux tableaux :",
    total_all_text
    - total_non_table_text,
    "caractères environ",
)

print()
print("=" * 110)
print("FIN")
print("=" * 110)