from pathlib import Path
import sys
import json
import re
from collections import Counter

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


# =====================================================================
# OUTILS
# =====================================================================

def canonical_article(value):

    value = str(
        value or ""
    ).strip()

    if not value:
        return None

    if value.upper().startswith(
        "PREAMBLE"
    ):
        return None

    match = re.fullmatch(
        r"0*(\d+)([A-Za-z]*)",
        value,
    )

    if not match:
        return value.upper()

    return (
        str(int(match.group(1)))
        + match.group(2).upper()
    )


def parse_attrs(payload):

    return {
        key.upper(): value
        for key, value in re.findall(
            r'([A-Za-z0-9_.-]+)\s*=\s*["\'](.*?)["\']',
            payload or "",
        )
    }


# =====================================================================
# LOAD
# =====================================================================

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


json_articles = set()

for item in data:

    metadata = item.get(
        "metadata",
        {}
    )

    identifier = canonical_article(
        metadata.get(
            "Article_number"
        )
    )

    if identifier:

        json_articles.add(
            identifier
        )


# =====================================================================
# PI REGEX
# =====================================================================

PI_RE = re.compile(
    r"""
    <\?
    (CLG\.MDFO|CLG\.MDFC)
    \s*
    (.*?)
    \?>
    """,
    flags=re.DOTALL | re.VERBOSE,
)


# =====================================================================
# AUDIT
# =====================================================================

deleted_total = 0

deleted_with_division = 0

articles_inside_deleted_division = []

articles_present_json = []

details = []


# Nous inspectons les DIVISION du ENACTING.TERMS
divisions = tree.xpath(
    "//ENACTING.TERMS//DIVISION"
)


for root_division in divisions:

    division_xml = etree.tostring(
        root_division,
        encoding="unicode",
    )


    events = []

    for match in PI_RE.finditer(
        division_xml
    ):

        events.append(
            {
                "target": (
                    match.group(1).upper()
                ),
                "attrs": parse_attrs(
                    match.group(2)
                ),
                "start": match.start(),
                "end": match.end(),
            }
        )


    intervals = []


    for index, opening in enumerate(
        events
    ):

        if (
            opening["target"]
            != "CLG.MDFO"
        ):
            continue


        action = (
            opening["attrs"]
            .get(
                "ACTION",
                "",
            )
            .upper()
        )


        if action != "DELETED":
            continue


        open_id = (
            opening["attrs"]
            .get("ID")
        )

        expected_close = (
            opening["attrs"]
            .get("IDREF")
        )


        closing = None


        for candidate in events[
            index + 1:
        ]:

            if (
                candidate["target"]
                != "CLG.MDFC"
            ):
                continue


            if (
                expected_close
                and candidate[
                    "attrs"
                ].get("ID")
                == expected_close
            ):

                closing = candidate
                break


            if (
                open_id
                and candidate[
                    "attrs"
                ].get("IDREF")
                == open_id
            ):

                closing = candidate
                break


        if closing is None:
            continue


        deleted_total += 1


        fragment = division_xml[
            opening["end"]:
            closing["start"]
        ]


        # -------------------------------------------------------------
        # Y a-t-il une vraie DIVISION dans cette zone supprimée ?
        # -------------------------------------------------------------

        if not re.search(
            r"<\s*DIVISION\b",
            fragment,
            flags=re.IGNORECASE,
        ):

            continue


        deleted_with_division += 1


        # -------------------------------------------------------------
        # Extraire tous les ARTICLE présents dans la zone DELETED
        # -------------------------------------------------------------

        raw_article_ids = re.findall(
            r"""
            <\s*ARTICLE\b
            [^>]*?
            \bIDENTIFIER
            \s*=\s*
            ["']
            ([^"']+)
            ["']
            """,
            fragment,
            flags=re.IGNORECASE
            | re.DOTALL
            | re.VERBOSE,
        )


        normalized_ids = []

        for raw_id in raw_article_ids:

            identifier = canonical_article(
                raw_id
            )

            if identifier:

                normalized_ids.append(
                    identifier
                )

                articles_inside_deleted_division.append(
                    identifier
                )


        present = [
            identifier
            for identifier in normalized_ids
            if identifier in json_articles
        ]


        articles_present_json.extend(
            present
        )


        details.append(
            {
                "deleted_id": open_id,
                "active_doc": (
                    opening[
                        "attrs"
                    ].get(
                        "ACTIVE.DOC"
                    )
                ),
                "active_loc": (
                    opening[
                        "attrs"
                    ].get(
                        "ACTIVE.LOC"
                    )
                ),
                "articles": normalized_ids,
                "present": present,
                "fragment": fragment,
            }
        )


# =====================================================================
# DEDOUBLONNAGE
# =====================================================================

articles_inside_unique = sorted(
    set(
        articles_inside_deleted_division
    )
)

articles_present_unique = sorted(
    set(
        articles_present_json
    )
)


# =====================================================================
# RESULTATS
# =====================================================================

print("=" * 120)
print("AUDIT REEL DES DIVISIONS SITUEES DANS DELETED")
print("=" * 120)

print(
    "XML :",
    main_xml,
)

print(
    "JSON:",
    json_path,
)


print()
print("=" * 120)
print("RESUME GLOBAL")
print("=" * 120)

print(
    "Zones DELETED analysées dans DIVISION :",
    deleted_total,
)

print(
    "Zones DELETED contenant une DIVISION :",
    deleted_with_division,
)

print(
    "Articles trouvés dans ces zones :",
    len(
        articles_inside_deleted_division
    ),
)

print(
    "Articles uniques dans ces zones :",
    len(
        articles_inside_unique
    ),
)

print(
    "Articles de ces zones présents JSON :",
    len(
        articles_present_unique
    ),
)


print()
print(
    "Articles uniques trouvés :"
)

print(
    articles_inside_unique
)


print()
print(
    "Articles présents dans JSON :"
)

print(
    articles_present_unique
)


# =====================================================================
# DETAIL
# =====================================================================

print()
print("=" * 120)
print("DETAIL DES ZONES DELETED AVEC DIVISION")
print("=" * 120)


if not details:

    print(
        "Aucune zone DELETED contenant DIVISION."
    )


for index, item in enumerate(
    details,
    start=1,
):

    print()
    print("-" * 120)

    print(
        "CAS :",
        index,
    )

    print(
        "DELETED ID :",
        item[
            "deleted_id"
        ],
    )

    print(
        "ACTIVE.DOC :",
        item[
            "active_doc"
        ],
    )

    print(
        "ACTIVE.LOC :",
        item[
            "active_loc"
        ],
    )

    print(
        "Articles trouvés :",
        item[
            "articles"
        ],
    )

    print(
        "Articles présents JSON :",
        item[
            "present"
        ],
    )


    if item[
        "present"
    ]:

        print()
        print(
            "STATUT : CONTAMINATION POTENTIELLE"
        )

    else:

        print()
        print(
            "STATUT : AUCUN ARTICLE RETROUVE"
        )


    print()
    print(
        "Début fragment XML :"
    )

    print(
        re.sub(
            r"\s+",
            " ",
            item[
                "fragment"
            ],
        )[:3000]
    )


# =====================================================================
# COMPTAGE
# =====================================================================

print()
print("=" * 120)
print("FREQUENCE DES ARTICLES RETROUVES")
print("=" * 120)

counter = Counter(
    articles_present_json
)

for article, count in (
    counter.most_common()
):

    print(
        article,
        count,
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)