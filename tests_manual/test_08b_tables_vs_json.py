from pathlib import Path
import sys
import json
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


parser = etree.XMLParser(
    recover=True,
    remove_blank_text=False,
)

tree = etree.parse(
    str(main_xml),
    parser,
)

data = json.loads(
    json_path.read_text(
        encoding="utf-8"
    )
)


def clean_text(node):
    return " ".join(
        "".join(node.itertext()).split()
    )


def nearest_article(node):
    articles = node.xpath(
        "ancestor::ARTICLE[1]"
    )

    if not articles:
        return None

    return articles[0].get(
        "IDENTIFIER"
    )


def find_json_article(article_id):

    if article_id is None:
        return None

    for item in data:

        value = str(
            item.get(
                "metadata",
                {},
            ).get(
                "Article_number",
                "",
            )
        ).strip()

        if value == article_id:
            return item

    return None


def ancestor_chain(node):

    chain = []

    current = node.getparent()

    while current is not None:

        if isinstance(
            current.tag,
            str,
        ):

            identifier = current.get(
                "IDENTIFIER"
            )

            if identifier:
                chain.append(
                    f"{current.tag}"
                    f"[{identifier}]"
                )
            else:
                chain.append(
                    current.tag
                )

        current = current.getparent()

    chain.reverse()

    return " > ".join(chain)


def inspect_table(
    table,
    label,
):

    seq = table.get(
        "NO.SEQ"
    )

    cols = table.get(
        "COLS"
    )

    article_id = nearest_article(
        table
    )

    rows = table.xpath(
        "./CORPUS/ROW"
    )

    all_cells = table.xpath(
        ".//CELL"
    )

    merged_cells = [
        cell
        for cell in all_cells
        if (
            cell.get("ROWSPAN")
            or cell.get("COLSPAN")
        )
    ]

    formula_nodes = table.xpath(
        ".//FORMULA"
    )

    print()
    print("=" * 110)
    print(label)
    print("=" * 110)

    print(
        "NO.SEQ        :",
        seq,
    )

    print(
        "COLS          :",
        cols,
    )

    print(
        "Article parent:",
        article_id,
    )

    print(
        "Nombre ROW    :",
        len(rows),
    )

    print(
        "Nombre CELL   :",
        len(all_cells),
    )

    print(
        "Cellules fusionnées :",
        len(merged_cells),
    )

    print(
        "FORMULA       :",
        len(formula_nodes),
    )

    print()
    print(
        "Chaîne d'ancêtres :"
    )

    print(
        ancestor_chain(table)
    )

    # --------------------------------------------------
    # Structure du tableau
    # --------------------------------------------------

    print()
    print("-" * 110)
    print("STRUCTURE XML DU TABLEAU")
    print("-" * 110)

    for row_index, row in enumerate(
        rows,
        start=1,
    ):

        cells = row.xpath(
            "./CELL"
        )

        print()
        print(
            f"ROW {row_index}"
            f" TYPE={row.get('TYPE')!r}"
        )

        for cell in cells:

            text = clean_text(
                cell
            )

            print(
                "  CELL",
                f"COL={cell.get('COL')!r}",
                f"ROWSPAN={cell.get('ROWSPAN')!r}",
                f"COLSPAN={cell.get('COLSPAN')!r}",
                f"TYPE={cell.get('TYPE')!r}",
            )

            print(
                "       TEXT =",
                text[:300],
            )

    # --------------------------------------------------
    # Formules
    # --------------------------------------------------

    if formula_nodes:

        print()
        print("-" * 110)
        print("FORMULES")
        print("-" * 110)

        for index, formula in enumerate(
            formula_nodes,
            start=1,
        ):

            print()
            print(
                f"FORMULA #{index}"
            )

            print(
                etree.tostring(
                    formula,
                    encoding="unicode",
                )[:3000]
            )

            print()
            print(
                "Texte formule :",
                clean_text(
                    formula
                )[:1000],
            )

    # --------------------------------------------------
    # Comparaison avec JSON
    # --------------------------------------------------

    json_item = find_json_article(
        article_id
    )

    print()
    print("-" * 110)
    print("COMPARAISON JSON")
    print("-" * 110)

    if json_item is None:

        print(
            "Aucun objet JSON article "
            "directement associé."
        )

        return

    json_text = json_item.get(
        "text",
        "",
    )

    print(
        "Longueur texte article JSON :",
        len(json_text),
    )

    # Prend des contenus de cellules suffisamment
    # distinctifs pour vérifier leur présence.
    samples = []

    for cell in all_cells:

        value = clean_text(
            cell
        )

        if (
            len(value) >= 4
            and value not in samples
        ):
            samples.append(
                value
            )

        if len(samples) >= 12:
            break

    found_count = 0

    print()
    print(
        "Recherche de contenus de cellules :"
    )

    for sample in samples:

        found = (
            sample.lower()
            in json_text.lower()
        )

        if found:
            found_count += 1

        print(
            " ",
            "OK     "
            if found
            else "ABSENT ",
            repr(
                sample[:150]
            ),
        )

    print()
    print(
        "Échantillons retrouvés :",
        f"{found_count}/{len(samples)}",
    )

    # --------------------------------------------------
    # Vérification des attributs structurels
    # --------------------------------------------------

    print()
    print(
        "Marqueurs structurels littéraux "
        "dans JSON :"
    )

    for marker in (
        "ROWSPAN",
        "COLSPAN",
        "<CELL",
        "<ROW",
        "<TBL",
    ):

        print(
            f" {marker:<10}:",
            marker.lower()
            in json_text.lower(),
        )

    print()
    print(
        "Début du texte JSON contenant "
        "potentiellement le tableau :"
    )

    # Essaie de retrouver le premier contenu de cellule.
    position = -1

    for sample in samples:

        position = json_text.lower().find(
            sample.lower()
        )

        if position >= 0:
            break

    if position >= 0:

        start = max(
            0,
            position - 500,
        )

        end = min(
            len(json_text),
            position + 2500,
        )

        print(
            json_text[start:end]
        )

    else:
        print(
            "Impossible de localiser "
            "le tableau dans le texte JSON."
        )


tables = tree.xpath(
    "//TBL"
)


# ======================================================
# 1. Premier tableau possédant une fusion
# ======================================================

merged_table = next(
    table
    for table in tables
    if table.xpath(
        ".//CELL[@ROWSPAN or @COLSPAN]"
    )
)


# ======================================================
# 2. Premier tableau contenant une formule
# ======================================================

formula_table = next(
    table
    for table in tables
    if table.xpath(
        ".//FORMULA"
    )
)


# ======================================================
# 3. Tableaux sans article parent
# ======================================================

orphan_tables = [
    table
    for table in tables
    if nearest_article(table)
    is None
]


print("=" * 110)
print(
    "AUDIT TABLEAUX FORMEX → JSON"
)
print("=" * 110)

print(
    "XML :",
    main_xml,
)

print(
    "JSON:",
    json_path,
)


inspect_table(
    merged_table,
    "CAS A — PREMIER TABLEAU AVEC FUSION",
)


if formula_table is not merged_table:

    inspect_table(
        formula_table,
        "CAS B — PREMIER TABLEAU AVEC FORMULE",
    )


for index, table in enumerate(
    orphan_tables,
    start=1,
):

    inspect_table(
        table,
        (
            "CAS C"
            f"{index} — TABLEAU SANS ARTICLE PARENT"
        ),
    )


print()
print("=" * 110)
print("FIN")
print("=" * 110)