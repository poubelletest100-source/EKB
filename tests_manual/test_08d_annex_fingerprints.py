from pathlib import Path
import sys
import json
import re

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
# Chargement XML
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
# Chargement JSON
# ============================================================

data = json.loads(
    json_path.read_text(
        encoding="utf-8"
    )
)


# ============================================================
# Normalisation
# ============================================================

def normalize(value):
    """
    Rend les comparaisons plus robustes :
    - minuscules
    - espaces normalisés
    - suppression des espaces parasites
    """

    if value is None:
        return ""

    value = value.lower()

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value.strip()


def compact(value):
    """
    Version encore plus stricte pour tester
    une concaténation FORMEX -> texte JSON.

    On retire tous les espaces afin que :

        Article 4 (1)

    et :

        Article 4(1)

    restent comparables.
    """

    return re.sub(
        r"\s+",
        "",
        normalize(value),
    )


# ============================================================
# Construire le texte global JSON
# ============================================================

json_texts = []

for index, item in enumerate(data):

    text = item.get(
        "text",
        "",
    )

    json_texts.append(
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
            "text": text,
            "normalized": normalize(text),
            "compact": compact(text),
        }
    )


all_json_text = "\n".join(
    item["normalized"]
    for item in json_texts
)

all_json_compact = "".join(
    item["compact"]
    for item in json_texts
)


# ============================================================
# Informations générales JSON
# ============================================================

print("=" * 110)
print("AUDIT ROBUSTE DES ANNEXES FORMEX -> JSON")
print("=" * 110)

print("XML :", main_xml)
print("JSON:", json_path)

print()
print("Nombre d'objets JSON :", len(data))


# ============================================================
# Types de contenu JSON
# ============================================================

content_types = {}

for item in data:

    metadata = item.get(
        "metadata",
        {},
    )

    content_type = metadata.get(
        "content_type",
        "article",
    )

    content_types[content_type] = (
        content_types.get(
            content_type,
            0,
        )
        + 1
    )


print()
print("-" * 110)
print("TYPES DE CONTENU JSON")
print("-" * 110)

for key, count in sorted(
    content_types.items()
):
    print(
        f"{key:<30}",
        count,
    )


# ============================================================
# Récupérer les tableaux d'annexe
# ============================================================

annex_tables = tree.xpath(
    "//CONS.ANNEX//TBL"
)

print()
print("-" * 110)
print("TABLEAUX DANS CONS.ANNEX")
print("-" * 110)

print(
    "Nombre de tableaux :",
    len(annex_tables),
)


# ============================================================
# Fonction de création d'une signature
# ============================================================

def cell_text(cell):

    return " ".join(
        "".join(
            cell.itertext()
        ).split()
    )


def build_signature(
    table,
    start_row,
    number_rows,
):

    rows = table.xpath(
        "./CORPUS/ROW"
    )

    selected_rows = rows[
        start_row:
        start_row + number_rows
    ]

    parts = []

    for row in selected_rows:

        cells = row.xpath(
            "./CELL"
        )

        for cell in cells:

            value = cell_text(
                cell
            )

            if value:
                parts.append(
                    value
                )

    return " ".join(
        parts
    )


# ============================================================
# Définition des empreintes
# ============================================================

tests = []


for table in annex_tables:

    seq = table.get(
        "NO.SEQ"
    )

    rows = table.xpath(
        "./CORPUS/ROW"
    )

    # --------------------------------------------------------
    # Plusieurs signatures réparties dans le tableau.
    # --------------------------------------------------------

    positions = []

    if rows:
        positions.append(
            (
                0,
                min(
                    5,
                    len(rows),
                ),
            )
        )

    if len(rows) > 10:
        positions.append(
            (
                len(rows) // 2,
                min(
                    5,
                    len(rows)
                    - len(rows) // 2,
                ),
            )
        )

    if len(rows) > 5:
        start = max(
            0,
            len(rows) - 5,
        )

        positions.append(
            (
                start,
                len(rows) - start,
            )
        )

    for signature_index, (
        start_row,
        number_rows,
    ) in enumerate(
        positions,
        start=1,
    ):

        signature = build_signature(
            table,
            start_row,
            number_rows,
        )

        tests.append(
            {
                "table": seq,
                "signature_index": (
                    signature_index
                ),
                "start_row": (
                    start_row + 1
                ),
                "number_rows": (
                    number_rows
                ),
                "signature": signature,
            }
        )


# ============================================================
# Recherche des signatures
# ============================================================

print()
print("-" * 110)
print("RECHERCHE DES EMPREINTES")
print("-" * 110)


total_tests = 0
total_found = 0


for test in tests:

    signature = test[
        "signature"
    ]

    if not signature:
        continue

    total_tests += 1

    signature_normalized = normalize(
        signature
    )

    signature_compact = compact(
        signature
    )

    found_normal = (
        signature_normalized
        in all_json_text
    )

    found_compact = (
        signature_compact
        in all_json_compact
    )

    found = (
        found_normal
        or found_compact
    )

    if found:
        total_found += 1

    print()
    print("=" * 110)

    print(
        "TABLE :",
        test["table"],
    )

    print(
        "EMPREINTE :",
        test["signature_index"],
    )

    print(
        "Lignes :",
        test["start_row"],
        "à",
        (
            test["start_row"]
            + test["number_rows"]
            - 1
        ),
    )

    print(
        "Longueur signature :",
        len(signature),
    )

    print(
        "Trouvée normalisée :",
        found_normal,
    )

    print(
        "Trouvée compacte    :",
        found_compact,
    )

    print()
    print("Début signature :")

    print(
        signature[:800]
    )


# ============================================================
# Recherche de correspondances objet par objet
# ============================================================

print()
print()
print("-" * 110)
print("CORRESPONDANCES PAR OBJET JSON")
print("-" * 110)


for test in tests:

    signature = test[
        "signature"
    ]

    if not signature:
        continue

    signature_compact = compact(
        signature
    )

    matches = []

    for item in json_texts:

        if (
            signature_compact
            in item["compact"]
        ):

            matches.append(
                item
            )

    if matches:

        print()
        print(
            "TABLE",
            test["table"],
            "- empreinte",
            test[
                "signature_index"
            ],
        )

        for match in matches:

            print(
                "  index=",
                match["index"],
                "Article_number=",
                match["article"],
                "content_type=",
                match["content_type"],
            )


# ============================================================
# Résumé
# ============================================================

print()
print("=" * 110)
print("RESUME")
print("=" * 110)

print(
    "Nombre total d'empreintes testées :",
    total_tests,
)

print(
    "Empreintes retrouvées dans le JSON :",
    total_found,
)

print(
    "Empreintes absentes du JSON :",
    total_tests - total_found,
)


if total_found == 0:

    print()
    print(
        "CONCLUSION TECHNIQUE : "
        "aucune empreinte longue des tableaux "
        "CONS.ANNEX n'a été retrouvée dans le JSON."
    )

elif total_found == total_tests:

    print()
    print(
        "CONCLUSION TECHNIQUE : "
        "toutes les empreintes testées "
        "sont retrouvées dans le JSON."
    )

else:

    print()
    print(
        "CONCLUSION TECHNIQUE : "
        "présence partielle ou ambiguë ; "
        "analyse complémentaire nécessaire."
    )


print()
print("=" * 110)
print("FIN")
print("=" * 110)