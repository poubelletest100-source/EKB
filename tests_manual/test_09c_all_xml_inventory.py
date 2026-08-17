from pathlib import Path
import sys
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


print("=" * 120)
print("INVENTAIRE EXHAUSTIF DE TOUS LES XML DU PACKAGE FORMEX")
print("=" * 120)

print("Dossier :", xml_dir)


xml_files = sorted(
    xml_dir.glob("*.xml")
)


print()
print(
    "Nombre total de fichiers XML :",
    len(xml_files),
)


parser = etree.XMLParser(
    recover=True,
    remove_blank_text=False,
)


global_roots = Counter()


for index, xml_path in enumerate(
    xml_files,
    start=1,
):

    print()
    print("=" * 120)
    print(
        f"XML #{index} : {xml_path.name}"
    )
    print("=" * 120)

    print(
        "Taille :",
        xml_path.stat().st_size,
        "octets",
    )

    try:

        tree = etree.parse(
            str(xml_path),
            parser,
        )

    except Exception as exc:

        print(
            "ERREUR PARSING :",
            repr(exc),
        )

        continue


    root = tree.getroot()

    root_name = (
        root.tag
        if isinstance(
            root.tag,
            str,
        )
        else str(
            root.tag
        )
    )

    global_roots[
        root_name
    ] += 1


    print(
        "Racine :",
        root_name,
    )

    print(
        "Attributs racine :",
        dict(
            root.attrib
        ),
    )


    # --------------------------------------------------------
    # Enfants directs
    # --------------------------------------------------------

    direct_children = [
        child.tag
        for child in root
        if isinstance(
            child.tag,
            str,
        )
    ]

    print()
    print(
        "Enfants directs :",
        direct_children[:50],
    )


    # --------------------------------------------------------
    # Balises importantes
    # --------------------------------------------------------

    important_tags = [
        "DOC",
        "CONS.ACT",
        "CONS.DOC",
        "ENACTING.TERMS",
        "ARTICLE",
        "DIVISION",
        "PREAMBLE",
        "PREAMBLE.INIT",
        "PREAMBLE.FINAL",
        "CONS.ANNEX",
        "ANNEX",
        "TBL",
        "FORMULA",
        "INCL.ELEMENT",
        "RECITAL",
        "CONSIDERANT",
        "GR.CONSID",
    ]


    print()
    print(
        "Comptages structuraux :"
    )

    for tag in important_tags:

        count = len(
            tree.xpath(
                f"//{tag}"
            )
        )

        if count:

            print(
                f"  {tag:<25}",
                count,
            )


    # --------------------------------------------------------
    # Recherche textuelle WHEREAS
    # --------------------------------------------------------

    whereas_count = 0

    for node in root.iter():

        if not isinstance(
            node.tag,
            str,
        ):
            continue

        text = " ".join(
            "".join(
                node.itertext()
            ).split()
        )

        if (
            text
            and "whereas"
            in text.lower()
        ):

            whereas_count += 1


    print(
        "  WHEREAS text nodes       ",
        whereas_count,
    )


    # --------------------------------------------------------
    # Longueur du texte
    # --------------------------------------------------------

    full_text = " ".join(
        "".join(
            root.itertext()
        ).split()
    )

    print()
    print(
        "Longueur texte total :",
        len(full_text),
    )

    print()
    print(
        "Début du texte :"
    )

    print(
        full_text[:1500]
    )


    # --------------------------------------------------------
    # Références externes ou fichiers
    # --------------------------------------------------------

    references = []

    for node in root.iter():

        if not isinstance(
            node.tag,
            str,
        ):
            continue

        for key, value in (
            node.attrib.items()
        ):

            lower = value.lower()

            if (
                ".xml" in lower
                or ".tif" in lower
                or ".pdf" in lower
                or ".html" in lower
            ):

                references.append(
                    (
                        node.tag,
                        key,
                        value,
                    )
                )


    if references:

        print()
        print(
            "Références de fichiers :"
        )

        for ref in references[:100]:

            print(
                " ",
                ref,
            )


print()
print("=" * 120)
print("RESUME GLOBAL")
print("=" * 120)

print(
    "Nombre XML :",
    len(xml_files),
)

print()
print(
    "Racines rencontrées :"
)

for root_name, count in (
    global_roots.most_common()
):

    print(
        f"{root_name:<40}",
        count,
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)