from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
import shlex
import sys

from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


EXPECTED_XML = "CL2013R0575EN0210010.0001.xml"


print("=" * 120)
print("TEST 22a2 — AUDIT EXHAUSTIF CLG.MDFO / CLG.MDFC")
print("=" * 120)


# =============================================================================
# 1. LOCALISER LE XML
# =============================================================================

candidates = [
    p
    for p in PROJECT_ROOT.rglob(EXPECTED_XML)
    if p.is_file()
]


if not candidates:
    raise FileNotFoundError(
        f"{EXPECTED_XML} introuvable"
    )


xml_path = candidates[0]


print()
print(
    "XML :",
    xml_path,
)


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


# =============================================================================
# 3. PARSE PI SANS REGEX
# =============================================================================

def parse_pi(
    node,
):

    target = (
        getattr(
            node,
            "target",
            "",
        )
        or ""
    ).upper()


    raw = (
        getattr(
            node,
            "text",
            "",
        )
        or ""
    )


    try:

        tokens = shlex.split(
            raw.replace(
                "\r",
                " ",
            ).replace(
                "\n",
                " ",
            ),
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
        ] = (
            value
            .strip()
            .strip("\"'")
        )


    return (
        target,
        attrs,
        raw,
    )


# =============================================================================
# 4. INVENTAIRE GLOBAL DES PI
# =============================================================================

pi_nodes = tree.xpath(
    "//processing-instruction()"
)


print()
print("=" * 120)
print("INVENTAIRE PI")
print("=" * 120)

print(
    "Toutes PI :",
    len(pi_nodes),
)


target_counts = Counter()
action_counts = Counter()


for node in pi_nodes:

    target, attrs, _ = parse_pi(
        node
    )

    target_counts[
        target
    ] += 1

    action = attrs.get(
        "ACTION"
    )

    if action:

        action_counts[
            action.upper()
        ] += 1


print(
    "Targets :",
    dict(
        target_counts
    ),
)

print(
    "Actions :",
    dict(
        action_counts
    ),
)


# =============================================================================
# 5. VALIDITÉ DES ATTRIBUTS
# =============================================================================

malformed_open = []
malformed_close = []


for index, node in enumerate(
    pi_nodes,
    start=1,
):

    target, attrs, raw = parse_pi(
        node
    )


    if target == "CLG.MDFO":

        missing = [
            key
            for key in (
                "ID",
                "IDREF",
                "ACTION",
            )
            if not attrs.get(
                key
            )
        ]

        if missing:

            malformed_open.append(
                {
                    "index":
                        index,
                    "missing":
                        missing,
                    "attrs":
                        attrs,
                    "raw":
                        raw,
                }
            )


    elif target == "CLG.MDFC":

        missing = [
            key
            for key in (
                "ID",
                "IDREF",
            )
            if not attrs.get(
                key
            )
        ]

        if missing:

            malformed_close.append(
                {
                    "index":
                        index,
                    "missing":
                        missing,
                    "attrs":
                        attrs,
                    "raw":
                        raw,
                }
            )


print()
print("=" * 120)
print("VALIDITÉ ATTRIBUTS")
print("=" * 120)

print(
    "MDFO malformés :",
    len(
        malformed_open
    ),
)

print(
    "MDFC malformés :",
    len(
        malformed_close
    ),
)


# =============================================================================
# 6. UNICITÉ DES IDs
# =============================================================================

open_ids = Counter()
open_refs = Counter()

close_ids = Counter()
close_refs = Counter()


for node in pi_nodes:

    target, attrs, _ = parse_pi(
        node
    )


    if target == "CLG.MDFO":

        if attrs.get(
            "ID"
        ):
            open_ids[
                attrs["ID"]
            ] += 1

        if attrs.get(
            "IDREF"
        ):
            open_refs[
                attrs["IDREF"]
            ] += 1


    elif target == "CLG.MDFC":

        if attrs.get(
            "ID"
        ):
            close_ids[
                attrs["ID"]
            ] += 1

        if attrs.get(
            "IDREF"
        ):
            close_refs[
                attrs["IDREF"]
            ] += 1


duplicate_open_ids = {
    k: v
    for k, v
    in open_ids.items()
    if v > 1
}


duplicate_open_refs = {
    k: v
    for k, v
    in open_refs.items()
    if v > 1
}


print()
print("=" * 120)
print("UNICITÉ")
print("=" * 120)

print(
    "IDs ouverture uniques :",
    len(
        open_ids
    ),
)

print(
    "IDREF ouverture uniques :",
    len(
        open_refs
    ),
)

print(
    "Duplicate open IDs :",
    len(
        duplicate_open_ids
    ),
)

print(
    "Duplicate open IDREFs :",
    len(
        duplicate_open_refs
    ),
)


# =============================================================================
# 7. APPARIEMENT EN ORDRE DOCUMENTAIRE
# =============================================================================

stack = []

pairs = []

unmatched_closes = []

non_lifo_pairs = []

max_stack_depth = 0


for index, node in enumerate(
    pi_nodes,
    start=1,
):

    target, attrs, raw = parse_pi(
        node
    )


    if target == "CLG.MDFO":

        frame = {
            "pi_index":
                index,
            "node":
                node,
            "attrs":
                attrs,
            "raw":
                raw,
        }


        stack.append(
            frame
        )


        max_stack_depth = max(
            max_stack_depth,
            len(
                stack
            ),
        )


        continue


    if target != "CLG.MDFC":

        # PAGE et autres PI
        continue


    close_id = attrs.get(
        "ID"
    )

    close_ref = attrs.get(
        "IDREF"
    )


    match_index = None


    for i in range(
        len(stack) - 1,
        -1,
        -1,
    ):

        opening = stack[i][
            "attrs"
        ]

        opening_id = opening.get(
            "ID"
        )

        opening_ref = opening.get(
            "IDREF"
        )


        if (
            (
                close_ref
                and opening_id
                == close_ref
            )
            or
            (
                close_id
                and opening_ref
                == close_id
            )
        ):

            match_index = i
            break


    if match_index is None:

        unmatched_closes.append(
            {
                "pi_index":
                    index,
                "attrs":
                    attrs,
                "raw":
                    raw,
            }
        )

        continue


    strict_lifo = (
        match_index
        == len(stack) - 1
    )


    if not strict_lifo:

        non_lifo_pairs.append(
            {
                "close_index":
                    index,
                "matched_stack_index":
                    match_index,
                "stack_depth":
                    len(stack),
                "close":
                    attrs,
                "opening":
                    stack[
                        match_index
                    ][
                        "attrs"
                    ],
            }
        )


    opening_frame = stack.pop(
        match_index
    )


    opening_node = (
        opening_frame[
            "node"
        ]
    )


    opening_parent = (
        opening_node.getparent()
    )

    closing_parent = (
        node.getparent()
    )


    same_parent = (
        opening_parent
        is closing_parent
    )


    pairs.append(
        {
            "opening_pi_index":
                opening_frame[
                    "pi_index"
                ],

            "closing_pi_index":
                index,

            "open_id":
                opening_frame[
                    "attrs"
                ].get(
                    "ID"
                ),

            "open_idref":
                opening_frame[
                    "attrs"
                ].get(
                    "IDREF"
                ),

            "close_id":
                close_id,

            "close_idref":
                close_ref,

            "action":
                opening_frame[
                    "attrs"
                ].get(
                    "ACTION"
                ),

            "strict_lifo":
                strict_lifo,

            "same_parent":
                same_parent,

            "opening_parent_path":
                (
                    tree.getpath(
                        opening_parent
                    )
                    if opening_parent
                    is not None
                    else None
                ),

            "closing_parent_path":
                (
                    tree.getpath(
                        closing_parent
                    )
                    if closing_parent
                    is not None
                    else None
                ),
        }
    )


dangling_opens = [
    {
        "pi_index":
            frame[
                "pi_index"
            ],
        "attrs":
            frame[
                "attrs"
            ],
        "raw":
            frame[
                "raw"
            ],
    }
    for frame in stack
]


print()
print("=" * 120)
print("APPARIEMENT")
print("=" * 120)

print(
    "Paires formées :",
    len(
        pairs
    ),
)

print(
    "Fermetures sans ouverture :",
    len(
        unmatched_closes
    ),
)

print(
    "Ouvertures sans fermeture :",
    len(
        dangling_opens
    ),
)

print(
    "Paires non-LIFO :",
    len(
        non_lifo_pairs
    ),
)

print(
    "Profondeur maximale pile :",
    max_stack_depth,
)


# =============================================================================
# 8. PORTÉE PARENTALE
# =============================================================================

same_parent_pairs = [
    pair
    for pair in pairs
    if pair[
        "same_parent"
    ]
]


cross_parent_pairs = [
    pair
    for pair in pairs
    if not pair[
        "same_parent"
    ]
]


print()
print("=" * 120)
print("PORTÉE XML DES COUPLES")
print("=" * 120)

print(
    "Même parent XML :",
    len(
        same_parent_pairs
    ),
)

print(
    "Parents différents :",
    len(
        cross_parent_pairs
    ),
)


if cross_parent_pairs:

    print()
    print(
        "Exemples cross-parent :"
    )

    for pair in (
        cross_parent_pairs[:20]
    ):

        print(
            pair
        )


# =============================================================================
# 9. APPARIEMENT DES IDs
# =============================================================================

id_relation_counts = Counter()


for pair in pairs:

    relation = []


    if (
        pair[
            "open_id"
        ]
        == pair[
            "close_idref"
        ]
    ):
        relation.append(
            "OPEN_ID_EQ_CLOSE_IDREF"
        )


    if (
        pair[
            "open_idref"
        ]
        == pair[
            "close_id"
        ]
    ):
        relation.append(
            "OPEN_IDREF_EQ_CLOSE_ID"
        )


    id_relation_counts[
        "+".join(
            relation
        )
        or "NO_RELATION"
    ] += 1


print()
print("=" * 120)
print("RELATIONS ID / IDREF")
print("=" * 120)

print(
    dict(
        id_relation_counts
    )
)


# =============================================================================
# 10. ACTIONS PAR PAIRES
# =============================================================================

pair_actions = Counter(
    str(
        pair[
            "action"
        ]
        or ""
    ).upper()
    for pair in pairs
)


print()
print("=" * 120)
print("ACTIONS DES PAIRES")
print("=" * 120)

print(
    dict(
        pair_actions
    )
)


# =============================================================================
# 11. IMPACT SUR LA VALIDITÉ DE L'ORACLE 22a
# =============================================================================

oracle_scope_safe = (
    len(
        cross_parent_pairs
    )
    == 0
)


pairing_integrity = (
    len(
        pairs
    )
    == 1096
    and len(
        unmatched_closes
    )
    == 0
    and len(
        dangling_opens
    )
    == 0
    and len(
        non_lifo_pairs
    )
    == 0
)


print()
print("=" * 120)
print("VALIDITÉ DE L'HYPOTHÈSE T22a")
print("=" * 120)

print(
    "Pairing integrity :",
    pairing_integrity,
)

print(
    "Toutes les paires dans le même parent XML :",
    oracle_scope_safe,
)


if oracle_scope_safe:

    print(
        "=> Le clonage d'état par élément utilisé dans T22a "
        "est compatible avec la portée observée des PI."
    )

else:

    print(
        "=> ATTENTION : des modifications traversent des frontières "
        "de parents XML. L'oracle T22a doit être renforcé avant usage "
        "comme vérité textuelle complète."
    )


# =============================================================================
# 12. OUTPUT JSON
# =============================================================================

output_dir = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22a2"
)


output_dir.mkdir(
    parents=True,
    exist_ok=True,
)


output_path = (
    output_dir
    / "pi_pairing_audit.json"
)


output = {
    "xml":
        str(
            xml_path
        ),

    "counts": {
        "all_pi":
            len(
                pi_nodes
            ),

        "targets":
            dict(
                target_counts
            ),

        "actions":
            dict(
                action_counts
            ),

        "pairs":
            len(
                pairs
            ),

        "unmatched_closes":
            len(
                unmatched_closes
            ),

        "dangling_opens":
            len(
                dangling_opens
            ),

        "non_lifo":
            len(
                non_lifo_pairs
            ),

        "same_parent":
            len(
                same_parent_pairs
            ),

        "cross_parent":
            len(
                cross_parent_pairs
            ),

        "max_stack_depth":
            max_stack_depth,
    },

    "id_relations":
        dict(
            id_relation_counts
        ),

    "pair_actions":
        dict(
            pair_actions
        ),

    "malformed_open":
        malformed_open,

    "malformed_close":
        malformed_close,

    "unmatched_closes":
        unmatched_closes,

    "dangling_opens":
        dangling_opens,

    "non_lifo_pairs":
        non_lifo_pairs,

    "cross_parent_pairs":
        cross_parent_pairs,

    "pairs":
        pairs,
}


output_path.write_text(
    json.dumps(
        output,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# =============================================================================
# 13. ASSERTIONS
# =============================================================================

checks = {
    "mdfo_1096":
        target_counts.get(
            "CLG.MDFO",
            0
        )
        == 1096,

    "mdfc_1096":
        target_counts.get(
            "CLG.MDFC",
            0
        )
        == 1096,

    "page_894":
        target_counts.get(
            "PAGE",
            0
        )
        == 894,

    "pairs_1096":
        len(
            pairs
        )
        == 1096,

    "unmatched_closes_zero":
        len(
            unmatched_closes
        )
        == 0,

    "dangling_opens_zero":
        len(
            dangling_opens
        )
        == 0,

    "non_lifo_zero":
        len(
            non_lifo_pairs
        )
        == 0,

    "malformed_open_zero":
        len(
            malformed_open
        )
        == 0,

    "malformed_close_zero":
        len(
            malformed_close
        )
        == 0,

    "all_pairs_same_parent":
        len(
            cross_parent_pairs
        )
        == 0,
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
print(
    "Output :",
    output_path,
)


print()
print("=" * 120)

if all(
    checks.values()
):

    print(
        "TEST 22a2 : PASS — structure PI parfaitement appariée ; "
        "oracle T22a validé pour poursuivre la comparaison."
    )

else:

    print(
        "TEST 22a2 : ATTENTION — une hypothèse structurelle doit être "
        "examinée avant de considérer T22a comme oracle définitif."
    )

print("=" * 120)
print("FIN")
print("=" * 120)