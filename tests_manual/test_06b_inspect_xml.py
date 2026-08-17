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
)

xml_dir = doc_dir / "xml"

files = sorted(xml_dir.glob("*.xml"))

if not files:
    raise FileNotFoundError(f"Aucun XML dans {xml_dir}")

print("=" * 70)
print("INSPECTION XML")
print("=" * 70)

for xml_path in files:
    print()
    print("Fichier :", xml_path)
    print("Taille  :", xml_path.stat().st_size, "octets")

    raw = xml_path.read_bytes()

    print("Début brut :")
    print(raw[:500].decode("utf-8", errors="replace"))

    print()
    print("Analyse XML :")

    try:
        root = ET.parse(xml_path).getroot()

        print("Root tag :", root.tag)

        # quelques enfants directs
        children = list(root)

        print("Enfants directs :", len(children))

        for child in children[:20]:
            print(" -", child.tag)

    except Exception as exc:
        print("Erreur parsing XML :", exc)

    text = raw.decode("utf-8", errors="ignore").lower()

    print()
    print("Marqueurs :")
    print(" <notice              :", "<notice" in text)
    print(" <article             :", "<article" in text)
    print(" <enacting.terms      :", "<enacting.terms" in text)
    print(" <formex              :", "formex" in text)
    print(" manifestation-type   :", "manifestation-type" in text)
    print(" fmx4                 :", "fmx4" in text)
    print(" <annex               :", "<annex" in text)