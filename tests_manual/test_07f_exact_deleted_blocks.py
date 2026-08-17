from pathlib import Path
import sys
import re

from lxml import etree

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config


REG_ID = "02013R0575-20260626"

xml_dir = (
    config.DATA_PATH
    / config.INPUTS_FOLDER
    / REG_ID
    / "xml"
)

main_xml = next(
    p for p in xml_dir.glob("*.xml")
    if not p.name.endswith(".doc.xml")
)


TARGETS = [
    "012",
    "015",
    "016",
    "017",
    "095",
    "096",
    "097",
    "098",
    "155",
    "167",
    "202",
    "217",
    "225",
    "388",
    "430B",
    "467",
    "496",
]


# Articles témoins connus comme présents dans le JSON.
CONTROLS = [
    "049",
    "050",
    "051",
    "052",
    "520",
]


parser = etree.XMLParser(
    recover=True,
    remove_blank_text=False,
)

tree = etree.parse(
    str(main_xml),
    parser,
)


def parse_pi_attributes(text):
    """
    Transforme par exemple :

    ID="O123"
    IDREF="C123"
    ACTION="DELETED"

    en dictionnaire Python.
    """

    if not text:
        return {}

    result = {}

    pattern = re.compile(
        r'([A-Z0-9_.]+)\s*=\s*"([^"]*)"'
    )

    for key, value in pattern.findall(text):
        result[key] = value

    return result


def describe_node(node):

    if isinstance(
        node,
        etree._ProcessingInstruction,
    ):
        return (
            f"PI {node.target} "
            f"{node.text}"
        )

    if isinstance(node.tag, str):

        identifier = node.get(
            "IDENTIFIER"
        )

        if identifier:
            return (
                f"<{node.tag} "
                f"IDENTIFIER={identifier!r}>"
            )

        return f"<{node.tag}>"

    return repr(node)


def find_deleted_ranges(parent):
    """
    Analyse les enfants directs d'un parent.

    Retourne les intervalles correspondant
    exactement à :

        CLG.MDFO ACTION=DELETED
             ...
        CLG.MDFC

    en appariant :
        O.IDREF == C.ID
        C.IDREF == O.ID
    """

    children = list(parent)

    open_deleted = {}

    ranges = []

    for index, child in enumerate(children):

        if not isinstance(
            child,
            etree._ProcessingInstruction,
        ):
            continue

        attrs = parse_pi_attributes(
            child.text
        )

        # --------------------------------------------------
        # OUVERTURE
        # --------------------------------------------------

        if child.target == "CLG.MDFO":

            if attrs.get("ACTION") != "DELETED":
                continue

            open_id = attrs.get("ID")
            expected_close_id = attrs.get(
                "IDREF"
            )

            if not open_id:
                continue

            open_deleted[open_id] = {
                "open_index": index,
                "open_id": open_id,
                "expected_close_id": (
                    expected_close_id
                ),
                "open_pi": child,
                "attrs": attrs,
            }

        # --------------------------------------------------
        # FERMETURE
        # --------------------------------------------------

        elif child.target == "CLG.MDFC":

            close_id = attrs.get("ID")
            referenced_open_id = attrs.get(
                "IDREF"
            )

            if not referenced_open_id:
                continue

            opening = open_deleted.get(
                referenced_open_id
            )

            if not opening:
                continue

            # Vérification croisée :
            #
            # ouverture:
            # ID=O...
            # IDREF=C...
            #
            # fermeture:
            # ID=C...
            # IDREF=O...

            expected_close_id = opening.get(
                "expected_close_id"
            )

            if (
                expected_close_id
                and close_id
                and expected_close_id
                != close_id
            ):
                continue

            ranges.append(
                {
                    **opening,
                    "close_index": index,
                    "close_id": close_id,
                    "close_pi": child,
                }
            )

            del open_deleted[
                referenced_open_id
            ]

    return ranges


def find_deleted_context(article):
    """
    Vérifie l'article lui-même puis chacun
    de ses ancêtres.

    À chaque niveau :
    - regarde le parent ;
    - trouve les blocs DELETED exacts ;
    - vérifie si le nœud courant se trouve
      strictement entre l'ouverture et
      la fermeture correspondantes.
    """

    matches = []

    current = article
    level = 0

    while current is not None:

        parent = current.getparent()

        if parent is None:
            break

        children = list(parent)

        try:
            current_index = children.index(
                current
            )
        except ValueError:
            current = parent
            level += 1
            continue

        deleted_ranges = (
            find_deleted_ranges(parent)
        )

        for deleted_range in deleted_ranges:

            open_index = deleted_range[
                "open_index"
            ]

            close_index = deleted_range[
                "close_index"
            ]

            if (
                open_index
                < current_index
                < close_index
            ):

                matches.append(
                    {
                        "level": level,
                        "node": current,
                        "parent": parent,
                        **deleted_range,
                    }
                )

        current = parent
        level += 1

    return matches


def inspect(article_id):

    result = tree.xpath(
        f'//ARTICLE[@IDENTIFIER="{article_id}"]'
    )

    print()
    print("=" * 100)
    print("ARTICLE", article_id)
    print("=" * 100)

    if not result:
        print("ARTICLE INTROUVABLE")
        return False

    article = result[0]

    matches = find_deleted_context(
        article
    )

    print(
        "Bloc DELETED exact trouvé :",
        bool(matches),
    )

    print(
        "Nombre de blocs DELETED englobants :",
        len(matches),
    )

    for i, match in enumerate(
        matches,
        start=1,
    ):

        attrs = match["attrs"]

        print()
        print(
            f"Bloc supprimé #{i}"
        )

        print(
            "  Niveau ancêtre :",
            match["level"],
        )

        print(
            "  Nœud englobé :",
            describe_node(
                match["node"]
            ),
        )

        print(
            "  Parent :",
            describe_node(
                match["parent"]
            ),
        )

        print(
            "  Open ID :",
            match["open_id"],
        )

        print(
            "  Close ID :",
            match["close_id"],
        )

        print(
            "  ACTIVE.DOC :",
            attrs.get("ACTIVE.DOC"),
        )

        print(
            "  ACTIVE.LOC :",
            attrs.get("ACTIVE.LOC"),
        )

        print(
            "  LEVEL :",
            attrs.get("LEVEL"),
        )

        print(
            "  COMMAND :",
            attrs.get("COMMAND"),
        )

        print()
        print(
            "  Ouverture :",
            describe_node(
                match["open_pi"]
            ),
        )

        print(
            "  Fermeture :",
            describe_node(
                match["close_pi"]
            ),
        )

    return bool(matches)


print("=" * 100)
print("AUDIT EXACT DES BLOCS ACTION=DELETED")
print("=" * 100)

print(
    "XML :",
    main_xml,
)


print()
print("# 17 ARTICLES ABSENTS DU JSON")


target_results = {}

for article_id in TARGETS:

    target_results[
        article_id
    ] = inspect(
        article_id
    )


print()
print()
print("# ARTICLES TEMOINS PRESENTS DANS LE JSON")


control_results = {}

for article_id in CONTROLS:

    control_results[
        article_id
    ] = inspect(
        article_id
    )


print()
print("=" * 100)
print("RESUME")
print("=" * 100)


deleted_targets = [
    article_id
    for article_id, result
    in target_results.items()
    if result
]

not_deleted_targets = [
    article_id
    for article_id, result
    in target_results.items()
    if not result
]

false_positive_controls = [
    article_id
    for article_id, result
    in control_results.items()
    if result
]


print()
print(
    "Articles absents réellement dans "
    "un bloc DELETED :",
    len(deleted_targets),
)

print(
    deleted_targets
)


print()
print(
    "Articles absents NON expliqués "
    "par un bloc DELETED :",
    len(not_deleted_targets),
)

print(
    not_deleted_targets
)


print()
print(
    "Articles témoins présents mais "
    "détectés comme DELETED :",
    len(false_positive_controls),
)

print(
    false_positive_controls
)


print()
print("=" * 100)

if (
    len(deleted_targets) == len(TARGETS)
    and not false_positive_controls
):
    print(
        "RESULTAT : "
        "les 17 exclusions sont expliquées "
        "exactement par les blocs FORMEX "
        "ACTION=DELETED."
    )

elif false_positive_controls:
    print(
        "RESULTAT : "
        "la méthode détecte encore "
        "des faux positifs."
    )

else:
    print(
        "RESULTAT : "
        "certaines exclusions restent "
        "à expliquer."
    )

print("=" * 100)