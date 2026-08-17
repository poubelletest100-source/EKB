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
    json_path.read_text(
        encoding="utf-8"
    )
)


# Phrases très distinctives extraites des 2 tableaux d'annexe
samples = {
    "ANNEX_TABLE_0078_HEADER": "Bucket",
    "ANNEX_TABLE_0078_TEXT": (
        "Credit derivatives and general guarantees of indebtedness"
    ),
    "ANNEX_TABLE_0079_HEADER_1": "This Regulation",
    "ANNEX_TABLE_0079_HEADER_2": "Directive 2006/48/EC",
    "ANNEX_TABLE_0079_HEADER_3": "Directive 2006/49/EC",
    "ANNEX_TABLE_0079_SAMPLE": (
        "Point (1) of Article 4(1)"
    ),
}


print("=" * 100)
print("AUDIT PRESENCE DES ANNEXES DANS LE JSON")
print("=" * 100)

print("JSON :", json_path)
print("Nombre d'objets JSON :", len(data))


for label, phrase in samples.items():

    matches = []

    for index, item in enumerate(data):

        text = item.get(
            "text",
            "",
        )

        if phrase.lower() in text.lower():

            matches.append(
                {
                    "index": index,
                    "article": item.get(
                        "metadata",
                        {},
                    ).get(
                        "Article_number"
                    ),
                    "content_type": item.get(
                        "metadata",
                        {},
                    ).get(
                        "content_type",
                        "article",
                    ),
                }
            )

    print()
    print("-" * 100)
    print(label)
    print("-" * 100)

    print("Phrase :", phrase)
    print("Nombre de correspondances :", len(matches))

    for match in matches[:20]:
        print(
            "  index=",
            match["index"],
            "Article_number=",
            match["article"],
            "content_type=",
            match["content_type"],
        )


print()
print("=" * 100)
print("FIN")
print("=" * 100)