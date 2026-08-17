from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
import shlex
import sys

from lxml import etree
from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from modules import xml_parser


print("=" * 120)
print("TEST 22a — XML FORMEX BRUT COMME ORACLE vs PARSER EKB_RPC")
print("=" * 120)


# =============================================================================
# 1. LOCALISER LE XML CRR PRINCIPAL
# =============================================================================

EXPECTED = "CL2013R0575EN0210010.0001.xml"


candidates = [
    p
    for p in PROJECT_ROOT.rglob(EXPECTED)
    if p.is_file()
]


if not candidates:

    # fallback : tout XML FORMEX ressemblant au CRR
    candidates = [
        p
        for p in PROJECT_ROOT.rglob("CL2013R0575*.xml")
        if p.is_file()
        and not p.name.lower().endswith(".doc.xml")
    ]


print()
print("=" * 120)
print("XML CANDIDATS")
print("=" * 120)


for p in candidates:
    print(p)


if not candidates:
    raise FileNotFoundError(
        "Impossible de trouver le XML FORMEX principal du CRR."
    )


xml_path = candidates[0]

print()
print("XML utilisé :", xml_path)


# =============================================================================
# 2. PARSE XML NATIF
# =============================================================================

parser = etree.XMLParser(
    recover=False,
    huge_tree=True,
    remove_blank_text=False,
)

tree = etree.parse(
    str(xml_path),
    parser,
)

root = tree.getroot()


def local_name(node) -> str:
    if not isinstance(node.tag, str):
        return ""

    if "}" in node.tag:
        return node.tag.rsplit("}", 1)[1].upper()

    return node.tag.upper()


print()
print("=" * 120)
print("STRUCTURE XML BRUTE")
print("=" * 120)

print(
    "Root :",
    local_name(root),
)


# =============================================================================
# 3. PROCESSING INSTRUCTIONS — SANS REGEX
# =============================================================================

def parse_pi(node):

    target = (
        getattr(node, "target", "")
        or ""
    ).upper()

    raw = (
        getattr(node, "text", "")
        or ""
    )

    # shlex respecte les valeurs entre guillemets.
    # Exemple :
    # ID="O1" IDREF="C1" ACTION="DELETED"
    try:
        tokens = shlex.split(
            raw.replace("\r", " ").replace("\n", " "),
            posix=True,
        )
    except Exception:
        tokens = raw.split()

    attrs = {}

    for token in tokens:

        if "=" not in token:
            continue

        key, value = token.split(
            "=",
            1,
        )

        attrs[
            key.strip().upper()
        ] = value.strip().strip(
            "\"'"
        )

    return target, attrs


class ModificationState:

    def __init__(
        self,
        frames=None,
    ):

        self.frames = list(
            frames or []
        )


    def clone(self):

        return ModificationState(
            [
                dict(frame)
                for frame in self.frames
            ]
        )


    @property
    def deleted(self):

        return any(
            str(
                frame.get(
                    "ACTION",
                    "",
                )
            ).upper()
            == "DELETED"
            for frame in self.frames
        )


    def consume(
        self,
        node,
    ):

        target, attrs = parse_pi(
            node
        )

        if target == "CLG.MDFO":

            self.frames.append(
                attrs
            )

            return


        if target != "CLG.MDFC":

            # PAGE ou toute autre PI :
            # aucun changement d'état juridique.
            return


        close_id = attrs.get(
            "ID"
        )

        close_ref = attrs.get(
            "IDREF"
        )


        # FORMEX est normalement correctement imbriqué.
        # On cherche depuis le sommet de pile.
        for i in range(
            len(self.frames) - 1,
            -1,
            -1,
        ):

            opening = self.frames[i]

            opening_id = opening.get(
                "ID"
            )

            opening_ref = opening.get(
                "IDREF"
            )


            if (
                (
                    close_ref
                    and opening_id == close_ref
                )
                or
                (
                    close_id
                    and opening_ref == close_id
                )
            ):

                self.frames.pop(i)
                return


# =============================================================================
# 4. INVENTAIRE ORACLE
# =============================================================================

oracle_articles = []


def walk(
    element,
    state: ModificationState,
    article_ancestors=(),
):

    local_state = state.clone()


    for child in element:

        # ---------------------------------------------------------------------
        # Processing Instruction
        # ---------------------------------------------------------------------

        if isinstance(
            child,
            etree._ProcessingInstruction,
        ):

            local_state.consume(
                child
            )

            continue


        if not isinstance(
            child.tag,
            str,
        ):
            continue


        name = local_name(
            child
        )


        # ---------------------------------------------------------------------
        # ARTICLE
        # ---------------------------------------------------------------------

        if name == "ARTICLE":

            identifier = (
                child.get(
                    "IDENTIFIER"
                )
                or child.get(
                    "identifier"
                )
                or ""
            )


            record = {
                "identifier":
                    identifier,
                "ancestor_deleted":
                    local_state.deleted,
                "nested_in_article":
                    bool(
                        article_ancestors
                    ),
                "article_ancestors":
                    list(
                        article_ancestors
                    ),
                "open_frames":
                    [
                        dict(frame)
                        for frame
                        in local_state.frames
                    ],
            }


            oracle_articles.append(
                record
            )


            walk(
                child,
                local_state,
                article_ancestors=(
                    *article_ancestors,
                    identifier,
                ),
            )

            continue


        # ---------------------------------------------------------------------
        # STRUCTURE ORDINAIRE
        # ---------------------------------------------------------------------

        walk(
            child,
            local_state,
            article_ancestors=article_ancestors,
        )


walk(
    root,
    ModificationState(),
)


# =============================================================================
# 5. CLASSIFICATION
# =============================================================================

raw_count = len(
    oracle_articles
)


active_autonomous = [
    item
    for item in oracle_articles
    if (
        not item[
            "ancestor_deleted"
        ]
        and not item[
            "nested_in_article"
        ]
    )
]


fully_deleted = [
    item
    for item in oracle_articles
    if item[
        "ancestor_deleted"
    ]
]


nested_articles = [
    item
    for item in oracle_articles
    if item[
        "nested_in_article"
    ]
]


print()
print("=" * 120)
print("ORACLE XML")
print("=" * 120)

print(
    "ARTICLE XML brut :",
    raw_count,
)

print(
    "Articles autonomes actifs :",
    len(
        active_autonomous
    ),
)

print(
    "Articles sous DELETED ancestral :",
    len(
        fully_deleted
    ),
)

print(
    "Articles imbriqués dans ARTICLE :",
    len(
        nested_articles
    ),
)


print()
print(
    "Articles entièrement DELETED :"
)

print(
    [
        x[
            "identifier"
        ]
        for x in fully_deleted
    ]
)


print()
print(
    "Articles imbriqués :"
)

for item in nested_articles:

    print(
        item[
            "identifier"
        ],
        "dans",
        item[
            "article_ancestors"
        ],
    )


# =============================================================================
# 6. EXÉCUTER LE PARSER EKB_RPC DIRECTEMENT SUR LE MÊME XML
# =============================================================================

xml_content = xml_path.read_text(
    encoding="utf-8",
)


# On reproduit exactement le mode runtime actuel.
soup = BeautifulSoup(
    xml_content,
    "lxml",
)


ekb_doc = xml_parser.RegDocument(
    soup
)


ekb_dump = ekb_doc.dump()


ekb_articles = [
    item
    for item in ekb_dump
    if item.get(
        "metadata",
        {},
    ).get(
        "Article_number"
    )
]


ekb_numbers = [
    str(
        item[
            "metadata"
        ].get(
            "Article_number",
            "",
        )
    )
    for item in ekb_articles
]


ekb_set = set(
    ekb_numbers
)


oracle_active_set = {
    str(
        item[
            "identifier"
        ]
    )
    for item in active_autonomous
}


oracle_deleted_set = {
    str(
        item[
            "identifier"
        ]
    )
    for item in fully_deleted
}


oracle_nested_set = {
    str(
        item[
            "identifier"
        ]
    )
    for item in nested_articles
}


print()
print("=" * 120)
print("EKB_RPC")
print("=" * 120)

print(
    "Objets Article EKB :",
    len(
        ekb_articles
    ),
)

print(
    "Numéros uniques :",
    len(
        ekb_set
    ),
)


# =============================================================================
# 7. DIFF XML ORACLE ↔ EKB
# =============================================================================

missing_active = sorted(
    oracle_active_set
    - ekb_set
)


stale_deleted_present = sorted(
    oracle_deleted_set
    & ekb_set
)


nested_promoted = sorted(
    oracle_nested_set
    & ekb_set
)


ekb_unknown = sorted(
    ekb_set
    - oracle_active_set
    - oracle_deleted_set
    - oracle_nested_set
)


print()
print("=" * 120)
print("DIFF XML ORACLE ↔ EKB_RPC")
print("=" * 120)


print(
    "Active XML absents EKB :",
    len(
        missing_active
    ),
)

print(
    missing_active
)


print()
print(
    "DELETED XML présents EKB :",
    len(
        stale_deleted_present
    ),
)

print(
    stale_deleted_present
)


print()
print(
    "Nested XML promus EKB :",
    len(
        nested_promoted
    ),
)

print(
    nested_promoted
)


print()
print(
    "Objets EKB non classés XML :",
    len(
        ekb_unknown
    ),
)

print(
    ekb_unknown
)


# =============================================================================
# 8. DÉTECTER LES DOUBLONS ARTICLE_NUMBER
# =============================================================================

counts = Counter(
    ekb_numbers
)


duplicates = {
    key: value
    for key, value
    in counts.items()
    if value > 1
}


print()
print("=" * 120)
print("DOUBLONS EKB")
print("=" * 120)

print(
    "Nombre identifiants dupliqués :",
    len(
        duplicates
    ),
)

for key, count in sorted(
    duplicates.items()
):

    print(
        key,
        "=>",
        count,
    )


# =============================================================================
# 9. PI STATISTICS
# =============================================================================

pi_counts = Counter()
action_counts = Counter()


for node in tree.iter():

    for child in node:

        if isinstance(
            child,
            etree._ProcessingInstruction,
        ):

            target, attrs = parse_pi(
                child
            )

            pi_counts[
                target
            ] += 1

            if attrs.get(
                "ACTION"
            ):

                action_counts[
                    attrs[
                        "ACTION"
                    ].upper()
                ] += 1


print()
print("=" * 120)
print("PROCESSING INSTRUCTIONS")
print("=" * 120)

print(
    "Targets :",
    dict(
        pi_counts
    ),
)

print(
    "Actions :",
    dict(
        action_counts
    ),
)


# =============================================================================
# 10. SAUVEGARDE DU LEDGER
# =============================================================================

output_dir = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22a"
)

output_dir.mkdir(
    parents=True,
    exist_ok=True,
)


oracle_path = (
    output_dir
    / "oracle_articles.json"
)


oracle_path.write_text(
    json.dumps(
        oracle_articles,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


ekb_path = (
    output_dir
    / "ekb_articles.json"
)


ekb_path.write_text(
    json.dumps(
        ekb_articles,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


diff_path = (
    output_dir
    / "diff.json"
)


diff_payload = {
    "xml_path":
        str(
            xml_path
        ),

    "oracle": {
        "raw_articles":
            raw_count,

        "active_autonomous":
            len(
                active_autonomous
            ),

        "fully_deleted":
            len(
                fully_deleted
            ),

        "nested_articles":
            len(
                nested_articles
            ),
    },

    "ekb": {
        "articles":
            len(
                ekb_articles
            ),

        "unique_numbers":
            len(
                ekb_set
            ),
    },

    "diff": {
        "missing_active":
            missing_active,

        "stale_deleted_present":
            stale_deleted_present,

        "nested_promoted":
            nested_promoted,

        "ekb_unknown":
            ekb_unknown,

        "duplicates":
            duplicates,
    },

    "processing_instructions": {
        "targets":
            dict(
                pi_counts
            ),

        "actions":
            dict(
                action_counts
            ),
    },
}


diff_path.write_text(
    json.dumps(
        diff_payload,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# =============================================================================
# 11. ASSERTIONS DE RÉFÉRENCE CRR CONNUES
# =============================================================================

checks = {
    "xml_raw_articles_790":
        raw_count == 790,

    "xml_active_autonomous_737":
        len(
            active_autonomous
        )
        == 737,

    "xml_fully_deleted_49":
        len(
            fully_deleted
        )
        == 49,

    "xml_nested_articles_4":
        len(
            nested_articles
        )
        == 4,

    "ekb_missing_active_zero":
        len(
            missing_active
        )
        == 0,

    "ekb_stale_deleted_expected_32":
        len(
            stale_deleted_present
        )
        == 32,
}


print()
print("=" * 120)
print("ASSERTIONS")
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
print("OUTPUTS")
print("=" * 120)

print(
    "Oracle :",
    oracle_path,
)

print(
    "EKB :",
    ekb_path,
)

print(
    "Diff :",
    diff_path,
)


print()
print("=" * 120)

if all(
    checks.values()
):

    print(
        "TEST 22a : PASS — l'oracle XML retrouve "
        "les invariants connus et reproduit le défaut EKB."
    )

else:

    print(
        "TEST 22a : ATTENTION — l'oracle XML produit "
        "un résultat différent des invariants précédents. "
        "Il faut examiner cela avant toute comparaison notebook."
    )

print("=" * 120)
print("FIN")
print("=" * 120)