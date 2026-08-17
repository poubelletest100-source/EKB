from __future__ import annotations

from collections import Counter
from pathlib import Path
import json


PROJECT_ROOT = Path(__file__).resolve().parents[1]

PAIRING_FILE = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22a2"
    / "pi_pairing_audit.json"
)

ORACLE_FILE = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22a"
    / "oracle_articles.json"
)


print("=" * 120)
print("TEST 22a3 — VALIDATION DEFINITIVE DE LA PORTEE DELETED")
print("=" * 120)


# =============================================================================
# LOAD
# =============================================================================

pairing = json.loads(
    PAIRING_FILE.read_text(
        encoding="utf-8"
    )
)

oracle = json.loads(
    ORACLE_FILE.read_text(
        encoding="utf-8"
    )
)


pairs = pairing["pairs"]

cross_parent = [
    pair
    for pair in pairs
    if not pair["same_parent"]
]

same_parent = [
    pair
    for pair in pairs
    if pair["same_parent"]
]


# =============================================================================
# ACTION DISTRIBUTION
# =============================================================================

cross_actions = Counter(
    str(pair["action"]).upper()
    for pair in cross_parent
)

same_actions = Counter(
    str(pair["action"]).upper()
    for pair in same_parent
)


all_deleted = [
    pair
    for pair in pairs
    if str(
        pair["action"]
    ).upper() == "DELETED"
]


cross_deleted = [
    pair
    for pair in cross_parent
    if str(
        pair["action"]
    ).upper() == "DELETED"
]


same_deleted = [
    pair
    for pair in same_parent
    if str(
        pair["action"]
    ).upper() == "DELETED"
]


print()
print("=" * 120)
print("1. ACTIONS DES COUPLES CROSS-PARENT")
print("=" * 120)

print(
    "Cross-parent total :",
    len(cross_parent),
)

print(
    "Actions :",
    dict(cross_actions),
)


print()
print("=" * 120)
print("2. DELETED")
print("=" * 120)

print(
    "DELETED total :",
    len(all_deleted),
)

print(
    "DELETED same-parent :",
    len(same_deleted),
)

print(
    "DELETED cross-parent :",
    len(cross_deleted),
)


if cross_deleted:

    print()
    print(
        "DELETED CROSS-PARENT :"
    )

    for pair in cross_deleted:

        print(
            pair
        )


# =============================================================================
# ORACLE ARTICLES
# =============================================================================

raw_articles = len(
    oracle
)


deleted_articles = [
    item
    for item in oracle
    if item[
        "ancestor_deleted"
    ]
]


nested_articles = [
    item
    for item in oracle
    if item[
        "nested_in_article"
    ]
]


active_autonomous = [
    item
    for item in oracle
    if (
        not item[
            "ancestor_deleted"
        ]
        and not item[
            "nested_in_article"
        ]
    )
]


print()
print("=" * 120)
print("3. CLASSIFICATION ARTICLE")
print("=" * 120)

print(
    "ARTICLE brut :",
    raw_articles,
)

print(
    "Actifs autonomes :",
    len(
        active_autonomous
    ),
)

print(
    "Sous DELETED :",
    len(
        deleted_articles
    ),
)

print(
    "Imbriqués :",
    len(
        nested_articles
    ),
)


# =============================================================================
# INTERPRETATION
# =============================================================================

deleted_scope_safe = (
    len(all_deleted) == 70
    and len(cross_deleted) == 0
)


full_provenance_local_clone_safe = (
    len(cross_parent) == 0
)


print()
print("=" * 120)
print("4. INTERPRETATION")
print("=" * 120)

print(
    "Oracle ACTIF/DELETED sûr sur ce XML :",
    deleted_scope_safe,
)

print(
    "Clone local suffisant pour provenance complète :",
    full_provenance_local_clone_safe,
)


if deleted_scope_safe:

    print(
        "=> Les 70 zones DELETED sont toutes localement "
        "fermées dans leur parent XML."
    )

    print(
        "=> La classification des ARTICLE selon ancestor_deleted "
        "de T22a reste valide."
    )


if not full_provenance_local_clone_safe:

    print(
        "=> Les REPLACED/INSERTED cross-parent imposent "
        "une pile globale pour un oracle de provenance complet."
    )


# =============================================================================
# ASSERTIONS
# =============================================================================

checks = {
    "cross_parent_36":
        len(cross_parent) == 36,

    "cross_parent_replaced_32":
        cross_actions.get(
            "REPLACED",
            0,
        ) == 32,

    "cross_parent_inserted_4":
        cross_actions.get(
            "INSERTED",
            0,
        ) == 4,

    "cross_parent_deleted_0":
        cross_actions.get(
            "DELETED",
            0,
        ) == 0,

    "deleted_total_70":
        len(all_deleted) == 70,

    "deleted_same_parent_70":
        len(same_deleted) == 70,

    "xml_articles_790":
        raw_articles == 790,

    "active_autonomous_737":
        len(
            active_autonomous
        ) == 737,

    "deleted_articles_49":
        len(
            deleted_articles
        ) == 49,

    "nested_articles_4":
        len(
            nested_articles
        ) == 4,

    "deleted_scope_safe":
        deleted_scope_safe,
}


print()
print("=" * 120)
print("5. ASSERTIONS")
print("=" * 120)


for key, value in checks.items():

    print(
        key,
        "=>",
        "PASS"
        if value
        else "FAIL",
    )


print()
print("=" * 120)

if all(checks.values()):

    print(
        "TEST 22a3 : PASS — oracle ARTICLE ACTIF/DELETED "
        "validé pour le CRR."
    )

else:

    print(
        "TEST 22a3 : ATTENTION — examiner les écarts."
    )

print("=" * 120)
print("FIN")
print("=" * 120)