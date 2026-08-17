from pathlib import Path
import sys
import json
import re
from collections import Counter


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

    value = str(value or "").strip()

    if not value:
        return None

    if value.upper().startswith("PREAMBLE"):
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
# LOAD RAW XML
# =====================================================================

xml = main_xml.read_text(
    encoding="utf-8",
    errors="replace",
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
# PROCESSING INSTRUCTIONS
# =====================================================================

PI_RE = re.compile(
    r"""
    <\?
    (CLG\.MDFO|CLG\.MDFC)
    \s*
    (.*?)
    \?>
    """,
    flags=(
        re.DOTALL
        | re.VERBOSE
        | re.IGNORECASE
    ),
)


events = []

for match in PI_RE.finditer(xml):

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


# =====================================================================
# INTERVALLES DELETED EXACTS
# =====================================================================

deleted_intervals = []


for index, opening in enumerate(
    events
):

    if opening["target"] != "CLG.MDFO":
        continue

    action = (
        opening["attrs"]
        .get("ACTION", "")
        .upper()
    )

    if action != "DELETED":
        continue

    open_id = (
        opening["attrs"]
        .get("ID")
    )

    close_id = (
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

        candidate_id = (
            candidate["attrs"]
            .get("ID")
        )

        candidate_ref = (
            candidate["attrs"]
            .get("IDREF")
        )

        if (
            close_id
            and candidate_id
            == close_id
        ):
            closing = candidate
            break

        if (
            open_id
            and candidate_ref
            == open_id
        ):
            closing = candidate
            break


    if closing is None:

        print(
            "WARNING fermeture introuvable :",
            open_id,
        )

        continue


    deleted_intervals.append(
        {
            "id": open_id,
            "active_doc": (
                opening["attrs"]
                .get("ACTIVE.DOC")
            ),
            "active_loc": (
                opening["attrs"]
                .get("ACTIVE.LOC")
            ),
            "start": opening["start"],
            "end": closing["end"],
        }
    )


# =====================================================================
# ARTICLES : PARSE AVEC PILE POUR GERER 050A-D IMBRIQUES
# =====================================================================

ARTICLE_TOKEN_RE = re.compile(
    r"""
    <
    (?:
        ARTICLE
        \b
        (?P<attrs>[^>]*)
        >
        |
        /ARTICLE\s*>
    )
    """,
    flags=(
        re.IGNORECASE
        | re.DOTALL
        | re.VERBOSE
    ),
)


article_stack = []

articles = []


for match in ARTICLE_TOKEN_RE.finditer(
    xml
):

    token = match.group(0)

    is_close = bool(
        re.match(
            r"<\s*/ARTICLE",
            token,
            flags=re.IGNORECASE,
        )
    )


    # -----------------------------------------------------------------
    # FERMETURE
    # -----------------------------------------------------------------

    if is_close:

        if not article_stack:

            print(
                "WARNING fermeture ARTICLE sans ouverture",
                match.start(),
            )

            continue


        opened = article_stack.pop()

        opened["end"] = match.end()

        articles.append(
            opened
        )

        continue


    # -----------------------------------------------------------------
    # OUVERTURE
    # -----------------------------------------------------------------

    attrs_text = (
        match.group("attrs")
        or ""
    )


    id_match = re.search(
        r"""
        \bIDENTIFIER
        \s*=\s*
        ["']
        ([^"']+)
        ["']
        """,
        attrs_text,
        flags=(
            re.IGNORECASE
            | re.VERBOSE
        ),
    )


    raw_identifier = (
        id_match.group(1)
        if id_match
        else None
    )


    parent_article = (
        article_stack[-1][
            "raw_identifier"
        ]
        if article_stack
        else None
    )


    article_stack.append(
        {
            "raw_identifier": (
                raw_identifier
            ),
            "identifier": (
                canonical_article(
                    raw_identifier
                )
            ),
            "start": match.start(),
            "open_end": match.end(),
            "end": None,
            "parent_article": (
                parent_article
            ),
        }
    )


# =====================================================================
# CLASSIFICATION
# =====================================================================

status_counter = Counter()

active_autonomous = []

deleted_articles = []

deleted_present_json = []

deleted_absent_json = []

nested_articles = []

active_missing_json = []


for article in articles:

    identifier = article[
        "identifier"
    ]

    if not identifier:
        continue


    containing_deleted = [
        interval
        for interval
        in deleted_intervals
        if (
            interval["start"]
            < article["start"]
            and interval["end"]
            > article["end"]
        )
    ]


    # -----------------------------------------------------------------
    # ARTICLE DANS UNE ZONE DELETED
    # -----------------------------------------------------------------

    if containing_deleted:

        status_counter[
            "DELETED"
        ] += 1

        deleted_articles.append(
            identifier
        )


        if identifier in json_articles:

            deleted_present_json.append(
                identifier
            )

        else:

            deleted_absent_json.append(
                identifier
            )

        continue


    # -----------------------------------------------------------------
    # ARTICLE IMBRIQUE DANS UN AUTRE ARTICLE
    # -----------------------------------------------------------------

    if article[
        "parent_article"
    ]:

        status_counter[
            "NESTED"
        ] += 1

        nested_articles.append(
            identifier
        )

        continue


    # -----------------------------------------------------------------
    # ARTICLE AUTONOME ACTIF
    # -----------------------------------------------------------------

    status_counter[
        "ACTIVE_AUTONOMOUS"
    ] += 1

    active_autonomous.append(
        identifier
    )


    if identifier not in json_articles:

        active_missing_json.append(
            identifier
        )


# =====================================================================
# JSON STALE / VALIDES
# =====================================================================

deleted_present_set = set(
    deleted_present_json
)

active_set = set(
    active_autonomous
)

json_active = (
    json_articles
    & active_set
)

json_stale = (
    json_articles
    & deleted_present_set
)

json_unclassified = (
    json_articles
    - active_set
    - deleted_present_set
)


# =====================================================================
# OUTPUT
# =====================================================================

print("=" * 120)
print("CLASSIFICATION GLOBALE DES ARTICLES SELON ETAT JURIDIQUE FORMEX")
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
print("INVENTAIRE")
print("=" * 120)

print(
    "Zones DELETED exactes :",
    len(
        deleted_intervals
    ),
)

print(
    "ARTICLE XML trouvés :",
    len(
        articles
    ),
)

print(
    "Articles JSON :",
    len(
        json_articles
    ),
)


print()
print("=" * 120)
print("CLASSIFICATION XML")
print("=" * 120)

print(
    "Articles autonomes actifs :",
    status_counter[
        "ACTIVE_AUTONOMOUS"
    ],
)

print(
    "Articles entièrement dans DELETED :",
    status_counter[
        "DELETED"
    ],
)

print(
    "Articles imbriqués dans ARTICLE :",
    status_counter[
        "NESTED"
    ],
)


print()
print(
    "TOTAL :",
    (
        status_counter[
            "ACTIVE_AUTONOMOUS"
        ]
        + status_counter[
            "DELETED"
        ]
        + status_counter[
            "NESTED"
        ]
    ),
)


print()
print("=" * 120)
print("ARTICLES DELETED")
print("=" * 120)

print(
    "DELETED total :",
    len(
        deleted_articles
    ),
)

print(
    "DELETED présents dans JSON :",
    len(
        deleted_present_json
    ),
)

print(
    "DELETED absents du JSON :",
    len(
        deleted_absent_json
    ),
)


print()
print(
    "DELETED PRESENTS JSON :"
)

print(
    sorted(
        deleted_present_json
    )
)


print()
print(
    "DELETED ABSENTS JSON :"
)

print(
    sorted(
        deleted_absent_json
    )
)


print()
print("=" * 120)
print("ARTICLES IMBRIQUES")
print("=" * 120)

print(
    sorted(
        nested_articles
    )
)


print()
print("=" * 120)
print("ARTICLES ACTIFS")
print("=" * 120)

print(
    "Actifs autonomes XML :",
    len(
        active_set
    ),
)

print(
    "Actifs présents JSON :",
    len(
        json_active
    ),
)

print(
    "Actifs absents JSON :",
    len(
        active_missing_json
    ),
)


if active_missing_json:

    print(
        sorted(
            active_missing_json
        )
    )


print()
print("=" * 120)
print("ETAT DU JSON")
print("=" * 120)

print(
    "Articles JSON correspondant "
    "à des articles actifs :",
    len(
        json_active
    ),
)

print(
    "Articles JSON correspondant "
    "à des articles entièrement DELETED :",
    len(
        json_stale
    ),
)

print(
    "Articles JSON non classés :",
    len(
        json_unclassified
    ),
)


if json_unclassified:

    print(
        sorted(
            json_unclassified
        )
    )


print()
print("=" * 120)
print("ATTENDU SI NOTRE HYPOTHESE EST CORRECTE")
print("=" * 120)

print(
    """
ARTICLE XML                      : 790

DELETED total                   : 42
    dont filtrés correctement   : 17
    dont présents à tort JSON   : 25

NESTED quotation                : 4

ACTIVE autonomes                : 744

JSON actuel                     : 769
    actifs                      : 744
    stale / DELETED             : 25

Actifs manquants                : 0
"""
)


print("=" * 120)
print("FIN")
print("=" * 120)