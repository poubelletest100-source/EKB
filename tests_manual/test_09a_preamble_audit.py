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


# ============================================================
# OUTILS
# ============================================================

def normalize(text):
    if text is None:
        return ""

    return re.sub(
        r"\s+",
        " ",
        text,
    ).strip()


def compact(text):
    return re.sub(
        r"\s+",
        "",
        normalize(text).lower(),
    )


def node_text(node):
    return normalize(
        "".join(
            node.itertext()
        )
    )


def ancestor_chain(node):
    chain = []

    current = node.getparent()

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


# ============================================================
# CHARGEMENT XML
# ============================================================

parser = etree.XMLParser(
    recover=True,
    remove_blank_text=False,
)

tree = etree.parse(
    str(main_xml),
    parser,
)


# ============================================================
# CHARGEMENT JSON
# ============================================================

data = json.loads(
    json_path.read_text(
        encoding="utf-8"
    )
)

preamble_objects = [
    item
    for item in data
    if item.get(
        "metadata",
        {},
    ).get(
        "content_type"
    ) == "preamble"
]


print("=" * 110)
print("AUDIT FORMEX -> JSON DU PREAMBULE")
print("=" * 110)

print("XML :", main_xml)
print("JSON:", json_path)

print()
print(
    "Nombre d'objets JSON total :",
    len(data),
)

print(
    "Nombre d'objets JSON preamble :",
    len(preamble_objects),
)


# ============================================================
# PREAMBLES XML
# ============================================================

preambles = tree.xpath(
    "//PREAMBLE"
)

print()
print(
    "Nombre de balises <PREAMBLE> XML :",
    len(preambles),
)


# ============================================================
# INVENTAIRE GLOBAL DES BALISES
# ============================================================

tag_counter = Counter()
attribute_counter = Counter()

for preamble in preambles:

    for node in preamble.iter():

        if not isinstance(
            node.tag,
            str,
        ):
            continue

        tag_counter[
            node.tag
        ] += 1

        for attr in node.attrib:
            attribute_counter[
                attr
            ] += 1


print()
print("-" * 110)
print("BALISES DANS LES PREAMBLES")
print("-" * 110)

for tag, count in tag_counter.most_common():

    print(
        f"{tag:<35}",
        count,
    )


print()
print("-" * 110)
print("ATTRIBUTS DANS LES PREAMBLES")
print("-" * 110)

for attr, count in attribute_counter.most_common():

    print(
        f"{attr:<35}",
        count,
    )


# ============================================================
# DETAIL DES 3 PREAMBLES
# ============================================================

xml_texts = []

for index, preamble in enumerate(
    preambles,
    start=1,
):

    text = node_text(
        preamble
    )

    xml_texts.append(
        text
    )

    print()
    print("=" * 110)
    print(
        f"PREAMBLE XML #{index}"
    )
    print("=" * 110)

    print(
        "Chaîne d'ancêtres :",
        ancestor_chain(
            preamble
        ),
    )

    print(
        "Attributs :",
        dict(
            preamble.attrib
        ),
    )

    print(
        "Longueur texte :",
        len(text),
    )

    print()

    direct_children = [
        child
        for child in preamble
        if isinstance(
            child.tag,
            str,
        )
    ]

    print(
        "Enfants directs :"
    )

    for child in direct_children:

        child_text = node_text(
            child
        )

        print(
            "  -",
            child.tag,
            dict(
                child.attrib
            ),
            ":",
            child_text[:300],
        )

    print()
    print(
        "Début du texte :"
    )

    print(
        text[:2000]
    )


# ============================================================
# OBJET JSON PREAMBLE
# ============================================================

if not preamble_objects:

    print()
    print("=" * 110)
    print(
        "AUCUN OBJET JSON PREAMBLE"
    )
    print("=" * 110)

    raise SystemExit(0)


if len(preamble_objects) > 1:

    print()
    print(
        "ATTENTION : plusieurs objets "
        "JSON preamble trouvés."
    )


json_preamble = preamble_objects[0]

json_text = json_preamble.get(
    "text",
    "",
)

json_metadata = json_preamble.get(
    "metadata",
    {},
)


print()
print("=" * 110)
print("OBJET JSON PREAMBLE")
print("=" * 110)

print(
    "Metadata :"
)

for key, value in json_metadata.items():

    print(
        " ",
        key,
        "=",
        value,
    )


print()
print(
    "Longueur texte JSON :",
    len(json_text),
)

print()
print(
    "Début texte JSON :"
)

print(
    json_text[:3000]
)


# ============================================================
# COMPARAISON DES PREAMBLES XML AVEC JSON
# ============================================================

print()
print("=" * 110)
print(
    "COMPARAISON XML -> JSON"
)
print("=" * 110)


json_compact = compact(
    json_text
)


for index, xml_text in enumerate(
    xml_texts,
    start=1,
):

    print()
    print("-" * 110)
    print(
        f"PREAMBLE XML #{index}"
    )
    print("-" * 110)

    if not xml_text:

        print(
            "Aucun texte XML."
        )

        continue

    xml_compact = compact(
        xml_text
    )

    full_found = (
        xml_compact
        in json_compact
    )

    print(
        "Texte XML complet retrouvé :",
        full_found,
    )

    print(
        "Longueur XML :",
        len(xml_text),
    )

    # --------------------------------------------------------
    # Empreintes début / milieu / fin
    # --------------------------------------------------------

    window = min(
        300,
        len(xml_text),
    )

    positions = [
        (
            "DEBUT",
            0,
        )
    ]

    if len(xml_text) > (
        window * 2
    ):

        positions.append(
            (
                "MILIEU",
                max(
                    0,
                    len(xml_text) // 2
                    - window // 2,
                ),
            )
        )

    if len(xml_text) > window:

        positions.append(
            (
                "FIN",
                len(xml_text) - window,
            )
        )

    for label, start in positions:

        signature = xml_text[
            start:start + window
        ]

        found = (
            compact(signature)
            in json_compact
        )

        print()
        print(
            "Empreinte :",
            label,
        )

        print(
            "Trouvée :",
            found,
        )

        print(
            "Signature :"
        )

        print(
            signature
        )


# ============================================================
# RECHERCHE DES CONSIDERANTS
# ============================================================

print()
print("=" * 110)
print("AUDIT DES CONSIDERANTS")
print("=" * 110)


# Plusieurs noms peuvent être utilisés en FORMEX.
candidate_tags = [
    "CONSIDERANT",
    "RECITAL",
    "GR.CONSID",
    "CONSID",
]

for tag in candidate_tags:

    nodes = tree.xpath(
        f"//PREAMBLE//{tag}"
    )

    if nodes:

        print()
        print(
            f"{tag} :",
            len(nodes),
        )


# ------------------------------------------------------------
# Détection plus générique :
# nœuds contenant un NO.P et du texte.
# ------------------------------------------------------------

numbered_nodes = tree.xpath(
    "//PREAMBLE//*[NO.P]"
)

print()
print(
    "Nœuds contenant NO.P :",
    len(numbered_nodes),
)


numbered_samples = []

for node in numbered_nodes:

    number_nodes = node.xpath(
        "./NO.P"
    )

    if not number_nodes:
        continue

    number = node_text(
        number_nodes[0]
    )

    text = node_text(
        node
    )

    if not number or not text:
        continue

    numbered_samples.append(
        (
            number,
            text,
        )
    )


print(
    "Nœuds numérotés exploitables :",
    len(numbered_samples),
)


print()
print(
    "20 premiers éléments numérotés :"
)

for number, text in numbered_samples[:20]:

    print()
    print(
        "Numéro :",
        number,
    )

    print(
        "Texte :",
        text[:500],
    )


# ============================================================
# TEST DE PRESENCE DES ELEMENTS NUMEROTES
# ============================================================

print()
print("-" * 110)
print(
    "PRESENCE DES ELEMENTS NUMEROTES DANS JSON"
)
print("-" * 110)


found_numbered = 0
missing_numbered = []


for number, text in numbered_samples:

    # Utiliser une partie suffisamment distinctive
    # sans exiger tout le considérant.
    normalized_text = normalize(
        text
    )

    if len(normalized_text) > 250:

        signature = normalized_text[
            :250
        ]

    else:

        signature = normalized_text

    found = (
        compact(signature)
        in json_compact
    )

    if found:

        found_numbered += 1

    else:

        missing_numbered.append(
            (
                number,
                signature,
            )
        )


print(
    "Éléments numérotés retrouvés :",
    found_numbered,
    "/",
    len(numbered_samples),
)

print(
    "Éléments numérotés absents :",
    len(missing_numbered),
)


for number, signature in (
    missing_numbered[:30]
):

    print()
    print(
        "ABSENT numéro :",
        number,
    )

    print(
        signature[:500]
    )


# ============================================================
# RESUME
# ============================================================

print()
print("=" * 110)
print("RESUME")
print("=" * 110)

print(
    "PREAMBLE XML :",
    len(preambles),
)

print(
    "Objets JSON preamble :",
    len(preamble_objects),
)

print(
    "Longueurs XML :",
    [
        len(text)
        for text in xml_texts
    ],
)

print(
    "Longueur JSON preamble :",
    len(json_text),
)

print(
    "Éléments numérotés XML :",
    len(numbered_samples),
)

print(
    "Éléments numérotés retrouvés :",
    found_numbered,
)

print(
    "Éléments numérotés absents :",
    len(missing_numbered),
)

print()
print("=" * 110)
print("FIN")
print("=" * 110)