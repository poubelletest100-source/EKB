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
EXPECTED_CELEX = "32013R0575"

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

def normalize(value):
    return re.sub(
        r"\s+",
        " ",
        str(value or ""),
    ).strip()


def compact(value):
    return re.sub(
        r"[^a-z0-9]+",
        "",
        normalize(value).lower(),
    )


def node_text(node):
    return normalize(
        "".join(node.itertext())
    )


def canonical_article(value):

    if value is None:
        return None

    value = str(value).strip()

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


def direct_text(article, tag):

    nodes = article.xpath(
        f"./{tag}"
    )

    if not nodes:
        return ""

    return node_text(
        nodes[0]
    )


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


# =====================================================================
# JSON ARTICLES
# =====================================================================

json_articles = {}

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

    if identifier is None:
        continue

    json_articles[
        identifier
    ] = metadata


# =====================================================================
# XML ARTICLES
# =====================================================================

xml_articles = tree.xpath(
    "//ENACTING.TERMS//ARTICLE"
)


print("=" * 120)
print("AUDIT IDENTITE / TITRES DES ARTICLES FORMEX -> JSON")
print("=" * 120)

print("XML :", main_xml)
print("JSON:", json_path)

print()
print(
    "ARTICLE XML brut :",
    len(xml_articles),
)

print(
    "Articles JSON :",
    len(json_articles),
)


# =====================================================================
# INVENTAIRE DES BALISES DE TITRE
# =====================================================================

title_tags = Counter()

for article in xml_articles:

    for child in article:

        if not isinstance(
            child.tag,
            str,
        ):
            continue

        if (
            "TI" in child.tag.upper()
            or "TITLE" in child.tag.upper()
            or "STI" in child.tag.upper()
        ):

            title_tags[
                child.tag
            ] += 1


print()
print("-" * 120)
print("BALISES DE TITRE DIRECTES SOUS ARTICLE")
print("-" * 120)

for tag, count in (
    title_tags.most_common()
):

    print(
        f"{tag:<40}",
        count,
    )


# =====================================================================
# AUDIT
# =====================================================================

matched = 0
unmatched = []

identifier_ok = 0
identifier_problem = []

title_status = Counter()

celex_status = Counter()
source_status = Counter()

oj_values = Counter()

examples_title_problem = []


for article in xml_articles:

    raw_identifier = article.get(
        "IDENTIFIER"
    )

    identifier = canonical_article(
        raw_identifier
    )

    metadata = json_articles.get(
        identifier
    )

    # 21 cas déjà expliqués :
    # 17 deleted + 4 nested quotation.
    if metadata is None:

        unmatched.append(
            raw_identifier
        )

        continue

    matched += 1


    # -----------------------------------------------------------------
    # NUMERO ARTICLE
    # -----------------------------------------------------------------

    json_number = metadata.get(
        "Article_number"
    )

    if (
        canonical_article(
            json_number
        )
        == identifier
    ):

        identifier_ok += 1

    else:

        identifier_problem.append(
            (
                raw_identifier,
                json_number,
            )
        )


    # -----------------------------------------------------------------
    # TITRE XML
    #
    # FORMEX utilise normalement TI.ART + STI.ART.
    # On inventorie aussi le cas où l'un des deux manquerait.
    # -----------------------------------------------------------------

    ti = direct_text(
        article,
        "TI.ART",
    )

    sti = direct_text(
        article,
        "STI.ART",
    )

    json_title = normalize(
        metadata.get(
            "Article_Title"
        )
    )


    # Construire plusieurs représentations légitimes.
    candidates = []

    if ti and sti:

        candidates.extend(
            [
                f"{ti} : {sti}",
                f"{ti} {sti}",
                ti + sti,
            ]
        )

    elif ti:

        candidates.append(
            ti
        )

    elif sti:

        candidates.append(
            sti
        )


    # -------------------------------------------------------------
    # Classification du titre
    # -------------------------------------------------------------

    if not candidates:

        title_status[
            "NO_XML_TITLE"
        ] += 1

    elif any(
        normalize(candidate)
        == json_title
        for candidate in candidates
    ):

        title_status[
            "EXACT"
        ] += 1

    elif any(
        compact(candidate)
        == compact(json_title)
        for candidate in candidates
    ):

        title_status[
            "SEMANTIC_EXACT"
        ] += 1

    elif (
        ti
        and compact(ti)
        in compact(json_title)
        and (
            not sti
            or compact(sti)
            in compact(json_title)
        )
    ):

        title_status[
            "ALL_COMPONENTS_PRESENT"
        ] += 1

    else:

        title_status[
            "DIFFERENT"
        ] += 1

        if len(
            examples_title_problem
        ) < 30:

            examples_title_problem.append(
                (
                    raw_identifier,
                    ti,
                    sti,
                    json_title,
                )
            )


    # -----------------------------------------------------------------
    # CELEX
    # -----------------------------------------------------------------

    celex = normalize(
        metadata.get(
            "celex"
        )
    )

    if celex == EXPECTED_CELEX:

        celex_status[
            "OK"
        ] += 1

    else:

        celex_status[
            "DIFFERENT"
        ] += 1


    # -----------------------------------------------------------------
    # SOURCE
    # -----------------------------------------------------------------

    source = normalize(
        metadata.get(
            "source"
        )
    )

    if source == main_xml.name:

        source_status[
            "OK"
        ] += 1

    else:

        source_status[
            "DIFFERENT"
        ] += 1


    # -----------------------------------------------------------------
    # OJ
    # -----------------------------------------------------------------

    oj_values[
        str(
            metadata.get(
                "no.oj"
            )
        )
    ] += 1


# =====================================================================
# RESULTATS
# =====================================================================

print()
print("=" * 120)
print("APPARIEMENT")
print("=" * 120)

print(
    "Articles XML appariés :",
    matched,
)

print(
    "Articles XML sans objet JSON :",
    len(unmatched),
)

print(
    "Identifiants sans objet JSON :"
)

print(
    unmatched
)


print()
print("=" * 120)
print("NUMEROS D'ARTICLE")
print("=" * 120)

print(
    "Numéros correctement appariés :",
    identifier_ok,
    "/",
    matched,
)

print(
    "Problèmes :",
    len(identifier_problem),
)


for problem in identifier_problem[:30]:

    print(
        " ",
        problem,
    )


print()
print("=" * 120)
print("TITRES")
print("=" * 120)

for status, count in (
    title_status.most_common()
):

    print(
        f"{status:<30}",
        count,
    )


preserved_titles = sum(
    title_status[key]
    for key in (
        "EXACT",
        "SEMANTIC_EXACT",
        "ALL_COMPONENTS_PRESENT",
    )
)


print()
print(
    "Titres considérés préservés :",
    preserved_titles,
    "/",
    matched,
)


print()
print("-" * 120)
print("EXEMPLES DE TITRES DIFFERENTS")
print("-" * 120)

if not examples_title_problem:

    print(
        "Aucun."
    )

else:

    for (
        identifier,
        ti,
        sti,
        json_title,
    ) in examples_title_problem:

        print()
        print(
            "Article :",
            identifier,
        )

        print(
            "TI.ART :",
            ti,
        )

        print(
            "STI.ART:",
            sti,
        )

        print(
            "JSON   :",
            json_title,
        )


print()
print("=" * 120)
print("CELEX")
print("=" * 120)

for status, count in (
    celex_status.most_common()
):

    print(
        f"{status:<30}",
        count,
    )


print()
print("=" * 120)
print("SOURCE")
print("=" * 120)

for status, count in (
    source_status.most_common()
):

    print(
        f"{status:<30}",
        count,
    )


print()
print("=" * 120)
print("NO.OJ")
print("=" * 120)

for value, count in (
    oj_values.most_common()
):

    print(
        repr(value),
        count,
    )


# =====================================================================
# EXEMPLES
# =====================================================================

print()
print("=" * 120)
print("EXEMPLES")
print("=" * 120)


for identifier in [
    "1",
    "114",
    "163",
    "259",
    "325O",
    "428O",
    "520",
    "521",
]:

    metadata = json_articles.get(
        identifier
    )

    if not metadata:
        continue

    print()
    print(
        "Article",
        identifier,
    )

    print(
        " Article_number :",
        metadata.get(
            "Article_number"
        ),
    )

    print(
        " Article_Title  :",
        metadata.get(
            "Article_Title"
        ),
    )

    print(
        " celex          :",
        metadata.get(
            "celex"
        ),
    )

    print(
        " no.oj          :",
        metadata.get(
            "no.oj"
        ),
    )

    print(
        " source         :",
        metadata.get(
            "source"
        ),
    )


print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "ARTICLE XML brut :",
    len(xml_articles),
)

print(
    "Articles JSON :",
    len(json_articles),
)

print(
    "Articles appariés :",
    matched,
)

print(
    "Numéros corrects :",
    identifier_ok,
)

print(
    "Titres préservés :",
    preserved_titles,
)

print(
    "CELEX correct :",
    celex_status[
        "OK"
    ],
)

print(
    "Source correcte :",
    source_status[
        "OK"
    ],
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)