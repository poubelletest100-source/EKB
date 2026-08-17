from __future__ import annotations

from collections import Counter
from pathlib import Path
import inspect
import json
import statistics
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.xml_parser as xml_parser


print("=" * 120)
print("TEST 20b v2 — INTEGRITE DES IDs RUNTIME REELS — CRR")
print("=" * 120)


JSON_PATH = (
    PROJECT_ROOT
    / "data"
    / "input"
    / "02013R0575-20260626"
    / "json"
    / "02013R0575-20260626.json"
)


# =============================================================================
# CHARGEMENT
# =============================================================================

print()
print("JSON :", JSON_PATH)
print("Existe :", JSON_PATH.is_file())

if not JSON_PATH.is_file():
    raise FileNotFoundError(JSON_PATH)


with JSON_PATH.open(
    "r",
    encoding="utf-8",
) as handle:
    objects = json.load(handle)


print(
    "Nombre objets JSON :",
    len(objects),
)


# =============================================================================
# STRUCTURE REELLE
# =============================================================================

print()
print("=" * 120)
print("STRUCTURE REELLE")
print("=" * 120)


root_keys = Counter()
metadata_keys = Counter()

invalid_envelopes = []


for index, item in enumerate(objects):

    if not isinstance(item, dict):
        invalid_envelopes.append(
            (index, "root_not_dict")
        )
        continue

    root_keys.update(
        item.keys()
    )

    metadata = item.get(
        "metadata"
    )

    if not isinstance(metadata, dict):
        invalid_envelopes.append(
            (index, "metadata_not_dict")
        )
        continue

    metadata_keys.update(
        metadata.keys()
    )


print(
    "Clés racine :",
    sorted(root_keys),
)

print(
    "Clés metadata :",
    sorted(metadata_keys),
)

print(
    "Enveloppes invalides :",
    len(invalid_envelopes),
)


# =============================================================================
# IDs RUNTIME STOCKES
# =============================================================================

print()
print("=" * 120)
print("IDs RUNTIME STOCKES")
print("=" * 120)


records = []


for index, item in enumerate(objects):

    if not isinstance(item, dict):
        continue

    metadata = item.get("metadata")

    if not isinstance(metadata, dict):
        continue

    stored_id = metadata.get("id")

    article_number = (
        metadata.get("Article_number")
        or metadata.get("article_number")
        or ""
    )

    article_title = (
        metadata.get("Article_Title")
        or metadata.get("article_title")
        or ""
    )

    text = item.get(
        "text",
        "",
    )

    records.append(
        {
            "index": index,
            "metadata": metadata,
            "stored_id": stored_id,
            "article_number": article_number,
            "article_title": article_title,
            "text": text,
        }
    )


missing_ids = [
    record
    for record in records
    if record["stored_id"] in (None, "")
]


actual_ids = [
    record["stored_id"]
    for record in records
    if record["stored_id"] not in (None, "")
]


counter = Counter(
    actual_ids
)


duplicates = {
    value: count
    for value, count in counter.items()
    if count > 1
}


print(
    "Objets exploitables :",
    len(records),
)

print(
    "IDs présents :",
    len(actual_ids),
)

print(
    "IDs manquants :",
    len(missing_ids),
)

print(
    "IDs uniques :",
    len(counter),
)

print(
    "Collisions distinctes :",
    len(duplicates),
)

print(
    "Collision détectée :",
    bool(duplicates),
)


if duplicates:

    print()
    print("EXEMPLES COLLISIONS")

    for collision_id, count in list(
        duplicates.items()
    )[:10]:

        print()
        print(
            "Occurrences :",
            count,
        )

        print(
            "ID :",
            collision_id,
        )

        for record in records:

            if record["stored_id"] == collision_id:

                print(
                    "  index=",
                    record["index"],
                    "article=",
                    record["article_number"],
                    "title=",
                    record["article_title"],
                )


# =============================================================================
# LONGUEUR DES VRAIS IDs
# =============================================================================

print()
print("=" * 120)
print("LONGUEUR DES VRAIS IDs")
print("=" * 120)


lengths = [
    len(value)
    for value in actual_ids
]


if lengths:

    print(
        "Minimum :",
        min(lengths),
    )

    print(
        "Maximum :",
        max(lengths),
    )

    print(
        "Moyenne :",
        round(
            statistics.mean(lengths),
            2,
        ),
    )

    print(
        "Médiane :",
        statistics.median(lengths),
    )


    longest = sorted(
        [
            record
            for record in records
            if record["stored_id"]
        ],
        key=lambda r: len(r["stored_id"]),
        reverse=True,
    )[:10]


    print()
    print("10 IDs LES PLUS LONGS")


    for record in longest:

        print()
        print(
            "Article :",
            record["article_number"],
        )

        print(
            "Titre :",
            record["article_title"],
        )

        print(
            "Longueur :",
            len(record["stored_id"]),
        )

        print(
            "ID :",
            record["stored_id"],
        )


# =============================================================================
# LE TEXTE RACINE EST-IL DANS L'ID ?
# =============================================================================

print()
print("=" * 120)
print("PARTICIPATION OBSERVABLE DU TEXTE RACINE")
print("=" * 120)


non_empty_text = 0
full_text_inside_id = 0


for record in records:

    text = record["text"]
    stored_id = record["stored_id"]

    if not isinstance(text, str):
        continue

    if not text:
        continue

    non_empty_text += 1

    if (
        stored_id
        and text in stored_id
    ):
        full_text_inside_id += 1


print(
    "Objets avec text non vide :",
    non_empty_text,
)

print(
    "Texte complet présent dans stored_id :",
    full_text_inside_id,
)


# =============================================================================
# SEPARATEUR DANS LES METADONNEES
# =============================================================================

print()
print("=" * 120)
print('SEPARATEUR " > " DANS LES METADONNEES')
print("=" * 120)


separator_metadata = []


for record in records:

    metadata = record["metadata"]

    for key, value in metadata.items():

        if key == "id":
            continue

        if (
            isinstance(value, str)
            and " > " in value
        ):

            separator_metadata.append(
                {
                    "index": record["index"],
                    "article": record["article_number"],
                    "key": key,
                    "value": value,
                }
            )


print(
    "Occurrences metadata :",
    len(separator_metadata),
)

print(
    "Objets concernés :",
    len(
        {
            item["index"]
            for item in separator_metadata
        }
    ),
)


for item in separator_metadata[:20]:

    print()
    print(
        "Index :",
        item["index"],
    )

    print(
        "Article :",
        item["article"],
    )

    print(
        "Champ :",
        item["key"],
    )

    print(
        "Valeur :",
        item["value"][:1000],
    )


# =============================================================================
# RECOMPOSITION DEPUIS METADATA FINALE
# =============================================================================

print()
print("=" * 120)
print("RECOMPOSITION DEPUIS metadata SANS id")
print("=" * 120)


recomposition_matches = 0
recomposition_mismatches = []


for record in records:

    stored_id = record["stored_id"]

    if not stored_id:
        continue

    metadata_without_id = {
        key: value
        for key, value in record["metadata"].items()
        if key != "id"
    }


    try:

        recomposed = (
            xml_parser.create_id(
                metadata_without_id
            )
        )

    except Exception as exc:

        recomposition_mismatches.append(
            {
                "index": record["index"],
                "article": record["article_number"],
                "stored": stored_id,
                "recomposed": None,
                "error": repr(exc),
            }
        )

        continue


    if recomposed == stored_id:

        recomposition_matches += 1

    else:

        recomposition_mismatches.append(
            {
                "index": record["index"],
                "article": record["article_number"],
                "stored": stored_id,
                "recomposed": recomposed,
                "error": None,
            }
        )


print(
    "Recompositions identiques :",
    recomposition_matches,
)

print(
    "Recompositions différentes :",
    len(recomposition_mismatches),
)


for item in recomposition_mismatches[:10]:

    print()
    print(
        "Index :",
        item["index"],
    )

    print(
        "Article :",
        item["article"],
    )

    print(
        "Stored :",
        item["stored"],
    )

    print(
        "Recomposed :",
        item["recomposed"],
    )

    print(
        "Erreur :",
        item["error"],
    )


# =============================================================================
# CALL SITES create_id DANS LE MODULE RUNTIME
# =============================================================================

print()
print("=" * 120)
print("CALL SITES create_id() DANS xml_parser.py")
print("=" * 120)


try:

    module_source = inspect.getsource(
        xml_parser
    )

    source_lines = module_source.splitlines()

    for number, line in enumerate(
        source_lines,
        start=1,
    ):

        if (
            "create_id(" in line
            and not line.lstrip().startswith(
                "def create_id"
            )
        ):

            start = max(
                0,
                number - 4,
            )

            end = min(
                len(source_lines),
                number + 4,
            )

            print()
            print(
                f"--- autour ligne source {number} ---"
            )

            for i in range(
                start,
                end,
            ):

                print(
                    f"{i + 1:04d}:",
                    source_lines[i],
                )

except Exception as exc:

    print(
        "Source module indisponible :",
        repr(exc),
    )


# =============================================================================
# SYNTHESE
# =============================================================================

print()
print("=" * 120)
print("SYNTHESE TEST 20b v2")
print("=" * 120)


print(
    "objets_json :",
    len(objects),
)

print(
    "ids_present :",
    len(actual_ids),
)

print(
    "ids_missing :",
    len(missing_ids),
)

print(
    "ids_uniques :",
    len(counter),
)

print(
    "collisions :",
    len(duplicates),
)

print(
    "min_length :",
    min(lengths)
    if lengths
    else None,
)

print(
    "max_length :",
    max(lengths)
    if lengths
    else None,
)

print(
    "separator_metadata_occurrences :",
    len(separator_metadata),
)

print(
    "root_text_non_empty :",
    non_empty_text,
)

print(
    "full_root_text_inside_id :",
    full_text_inside_id,
)

print(
    "recomposition_matches :",
    recomposition_matches,
)

print(
    "recomposition_mismatches :",
    len(recomposition_mismatches),
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)