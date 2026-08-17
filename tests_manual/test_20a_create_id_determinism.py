from __future__ import annotations

from pathlib import Path
import copy
import inspect
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.xml_parser as xml_parser


print("=" * 120)
print("TEST 20a — DETERMINISME create_id / ORDRE DES METADONNEES")
print("=" * 120)


print()
print("=" * 120)
print("SIGNATURE ET SOURCE RUNTIME")
print("=" * 120)

print(
    "Signature :",
    inspect.signature(
        xml_parser.create_id
    ),
)

try:
    print(
        inspect.getsource(
            xml_parser.create_id
        )
    )
except Exception as exc:
    print(
        "Source indisponible :",
        repr(exc),
    )


BASE = {
    "CELEX": "02013R0575-20260626",
    "Article_number": "4",
    "Article_Title": "Definitions",
    "Level_1": "PART ONE",
    "Level_2": "TITLE I",
    "Text": "Synthetic deterministic test content.",
}


def make_reordered(source: dict) -> dict:
    keys = list(source.keys())

    return {
        key: source[key]
        for key in reversed(keys)
    }


def call_create_id(data: dict):
    """
    Appelle create_id selon sa vraie signature runtime.
    Le paramètre sep est optionnel : on laisse le runtime
    utiliser sa valeur par défaut.
    """

    return xml_parser.create_id(data)

cases = []

# =============================================================================
# A — MEME DICT, APPELS REPETES
# =============================================================================

print()
print("=" * 120)
print("A — MEME OBJET, APPELS REPETES")
print("=" * 120)

ids_same_object = [
    call_create_id(
        copy.deepcopy(BASE)
    )
    for _ in range(10)
]

print(
    "IDs :",
    ids_same_object,
)

print(
    "Tous identiques :",
    len(set(ids_same_object)) == 1,
)

cases.append(
    (
        "repeated_same_content",
        len(set(ids_same_object)) == 1,
    )
)


# =============================================================================
# B — MEMES VALEURS, ORDRE D'INSERTION INVERSE
# =============================================================================

print()
print("=" * 120)
print("B — MEMES VALEURS, ORDRE DES CLES INVERSE")
print("=" * 120)

normal = dict(BASE)
reordered = make_reordered(BASE)

print(
    "Ordre normal :",
    list(normal.keys()),
)

print(
    "Ordre inverse :",
    list(reordered.keys()),
)

id_normal = call_create_id(normal)
id_reordered = call_create_id(reordered)

print(
    "ID normal :",
    id_normal,
)

print(
    "ID inverse :",
    id_reordered,
)

print(
    "IDs identiques :",
    id_normal == id_reordered,
)

cases.append(
    (
        "insertion_order_independent",
        id_normal == id_reordered,
    )
)


# =============================================================================
# C — COPIE RECONSTRUITE
# =============================================================================

print()
print("=" * 120)
print("C — DICT RECONSTRUIT INDEPENDAMMENT")
print("=" * 120)

rebuilt = {
    "CELEX": "02013R0575-20260626",
    "Article_number": "4",
    "Article_Title": "Definitions",
    "Level_1": "PART ONE",
    "Level_2": "TITLE I",
    "Text": "Synthetic deterministic test content.",
}

id_rebuilt = call_create_id(rebuilt)

print(
    "ID base :",
    id_normal,
)

print(
    "ID rebuilt :",
    id_rebuilt,
)

print(
    "IDs identiques :",
    id_normal == id_rebuilt,
)

cases.append(
    (
        "reconstructed_same_content",
        id_normal == id_rebuilt,
    )
)


# =============================================================================
# D — MODIFICATION D'UN CHAMP DE CONTENU
# =============================================================================

print()
print("=" * 120)
print("D — MODIFICATION DU TEXTE")
print("=" * 120)

changed_text = dict(BASE)
changed_text["Text"] = (
    "Synthetic deterministic test content CHANGED."
)

id_changed_text = call_create_id(
    changed_text
)

print(
    "ID base :",
    id_normal,
)

print(
    "ID texte modifié :",
    id_changed_text,
)

print(
    "ID change :",
    id_normal != id_changed_text,
)

cases.append(
    (
        "text_change_changes_id",
        id_normal != id_changed_text,
    )
)


# =============================================================================
# E — AJOUT D'UNE METADONNEE
# =============================================================================

print()
print("=" * 120)
print("E — AJOUT D'UNE METADONNEE")
print("=" * 120)

extra_metadata = dict(BASE)

extra_metadata[
    "Diagnostic_only_metadata"
] = "X"

id_extra_metadata = call_create_id(
    extra_metadata
)

print(
    "ID base :",
    id_normal,
)

print(
    "ID avec metadata supplémentaire :",
    id_extra_metadata,
)

print(
    "ID change :",
    id_normal != id_extra_metadata,
)


# =============================================================================
# F — METADONNEE VIDE
# =============================================================================

print()
print("=" * 120)
print("F — AJOUT D'UNE METADONNEE VIDE")
print("=" * 120)

empty_metadata = dict(BASE)

empty_metadata[
    "Diagnostic_empty"
] = ""

id_empty_metadata = call_create_id(
    empty_metadata
)

print(
    "ID base :",
    id_normal,
)

print(
    "ID avec metadata vide :",
    id_empty_metadata,
)

print(
    "ID change :",
    id_normal != id_empty_metadata,
)


# =============================================================================
# SYNTHESE
# =============================================================================

print()
print("=" * 120)
print("SYNTHESE TEST 20a")
print("=" * 120)

for name, result in cases:
    print(
        name,
        ":",
        result,
    )

print()
print(
    "Ordre des clés influence create_id :",
    id_normal != id_reordered,
)

print(
    "Metadata supplémentaire influence create_id :",
    id_normal != id_extra_metadata,
)

print(
    "Metadata vide influence create_id :",
    id_normal != id_empty_metadata,
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)