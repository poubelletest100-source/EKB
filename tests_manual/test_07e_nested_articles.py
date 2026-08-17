from pathlib import Path
import sys
import json

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config


REG_ID = "02013R0575-20260626"

json_path = (
    config.DATA_PATH
    / config.INPUTS_FOLDER
    / REG_ID
    / "json"
    / f"{REG_ID}.json"
)

data = json.loads(
    json_path.read_text(encoding="utf-8")
)

article_520 = None

for item in data:
    article_number = str(
        item.get("metadata", {}).get(
            "Article_number",
            "",
        )
    ).strip()

    if article_number == "520":
        article_520 = item
        break


print("=" * 100)
print("AUDIT DES ARTICLES IMBRIQUES DANS ARTICLE 520")
print("=" * 100)

if article_520 is None:
    raise RuntimeError(
        "Article 520 absent du JSON"
    )


text = article_520.get("text", "")

print()
print("Article_number :", article_520["metadata"].get("Article_number"))
print("Longueur texte :", len(text))

print()
print("Début de l'article 520 :")
print(text[:1000])


phrases = {
    "050A": "Calculation of KCCP",
    "050B": "General rules for the calculation of KCCP",
    "050C": "Reporting of information",
    "050D": "Calculation of specific items to be reported by the CCP",
}


print()
print("-" * 100)
print("RECHERCHE DES ARTICLES IMBRIQUES")
print("-" * 100)


for article_id, phrase in phrases.items():

    position = text.lower().find(
        phrase.lower()
    )

    found = position >= 0

    print()
    print(
        f"ARTICLE {article_id}:",
        "TROUVÉ" if found else "ABSENT",
    )

    print("Phrase :", phrase)

    if found:

        start = max(
            0,
            position - 150,
        )

        end = min(
            len(text),
            position + len(phrase) + 350,
        )

        print()
        print("Extrait :")
        print(text[start:end])


print()
print("=" * 100)
print("FIN")
print("=" * 100)