from pathlib import Path
import sys
from xml.etree import ElementTree as ET

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config


doc_dir = (
    config.DATA_PATH
    / config.INPUTS_FOLDER
    / "02013R0575-20260626"
    / "xml"
)

xml_files = sorted(doc_dir.glob("*.xml"))

print("=" * 80)
print("INSPECTION FORMEX")
print("=" * 80)

for xml_path in xml_files:
    print()
    print("-" * 80)
    print("Fichier :", xml_path.name)
    print("Taille  :", xml_path.stat().st_size, "octets")

    raw = xml_path.read_bytes()
    text = raw.decode("utf-8", errors="ignore")

    print()
    print("Début du fichier :")
    print(text[:800])

    print()
    print("Marqueurs principaux :")

    markers = [
        "<DOC",
        "<DOCUMENT",
        "<ARTICLE",
        "<ENACTING.TERMS",
        "<DIVISION",
        "<ANNEX",
        "<TABLE",
        "<TBL",
        "<IMG",
        "<INCL.ELEMENT",
        "<GR.CONSID",
        "<PREAMBLE",
        "<NO.CELEX",
        "<TITLE",
    ]

    upper_text = text.upper()

    for marker in markers:
        print(
            f"{marker:<20}",
            upper_text.count(marker),
        )

    print()
    print("Références .tif :", upper_text.count(".TIF"))

    try:
        root = ET.parse(xml_path).getroot()

        print()
        print("Root tag :", root.tag)

        children = list(root)

        print("Enfants directs :", len(children))

        for child in children[:30]:
            print(" -", child.tag)

    except Exception as exc:
        print()
        print("Erreur ElementTree :", exc)