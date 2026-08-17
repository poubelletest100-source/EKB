from pathlib import Path
import sys
import json
import re
from collections import Counter, defaultdict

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


# ============================================================================
# OUTILS
# ============================================================================

def normalize(value):
    if value is None:
        return ""

    return re.sub(
        r"\s+",
        " ",
        str(value),
    ).strip()


def compact(value):
    return re.sub(
        r"\s+",
        "",
        normalize(value).lower(),
    )


def node_text(node):
    return normalize(
        "".join(
            node.itertext()
        )
    )


def article_identifier(article):
    return article.get(
        "IDENTIFIER"
    )


def division_title(division):
    """
    Cherche uniquement les titres propres à cette DIVISION,
    sans récupérer les titres des DIVISION imbriquées.
    """

    candidates = []

    for child in division:

        if not isinstance(
            child.tag,
            str,
        ):
            continue

        if child.tag in {
            "TITLE",
            "TI",
            "STI",
        }:

            text = node_text(
                child
            )

            if text:
                candidates.append(
                    text
                )

    return normalize(
        " ".join(
            candidates
        )
    )


def division_label(division):

    parts = []

    for attr in (
        "TYPE",
        "IDENTIFIER",
        "NO.SEQ",
    ):

        value = division.get(
            attr
        )

        if value:
            parts.append(
                f"{attr}={value}"
            )

    title = division_title(
        division
    )

    if title:
        parts.append(
            f"TITLE={title}"
        )

    return " | ".join(parts)


def division_chain(article):

    divisions = article.xpath(
        "ancestor::DIVISION"
    )

    return [
        division_label(
            division
        )
        for division in divisions
    ]


# ============================================================================
# CHARGEMENT
# ============================================================================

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


print("=" * 120)
print("AUDIT HIERARCHIE FORMEX -> JSON")
print("=" * 120)

print("XML :", main_xml)
print("JSON:", json_path)


# ============================================================================
# JSON ARTICLES
# ============================================================================

json_articles = {}

metadata_keys = Counter()


for index, item in enumerate(
    data
):

    metadata = item.get(
        "metadata",
        {}
    )

    for key in metadata:
        metadata_keys[
            key
        ] += 1

    if metadata.get(
        "content_type"
    ) != "article":
        continue

    number = metadata.get(
        "Article_number"
    )

    if number:

        json_articles[
            str(number)
        ] = {
            "index": index,
            "item": item,
            "metadata": metadata,
            "text": item.get(
                "text",
                ""
            ),
        }


print()
print(
    "Articles JSON :",
    len(json_articles),
)


print()
print("-" * 120)
print("CLES DE METADATA JSON")
print("-" * 120)

for key, count in metadata_keys.most_common():

    print(
        f"{key:<40}",
        count,
    )


# ============================================================================
# DIVISIONS XML
# ============================================================================

divisions = tree.xpath(
    "//ENACTING.TERMS//DIVISION"
)

articles = tree.xpath(
    "//ENACTING.TERMS//ARTICLE"
)


print()
print("-" * 120)
print("STRUCTURE XML")
print("-" * 120)

print(
    "DIVISION :",
    len(divisions),
)

print(
    "ARTICLE :",
    len(articles),
)


# ============================================================================
# ATTRIBUTS DES DIVISIONS
# ============================================================================

division_attribute_names = Counter()
division_types = Counter()


for division in divisions:

    for key, value in (
        division.attrib.items()
    ):

        division_attribute_names[
            key
        ] += 1

    division_type = division.get(
        "TYPE",
        "<sans TYPE>"
    )

    division_types[
        division_type
    ] += 1


print()
print("-" * 120)
print("TYPES DE DIVISION")
print("-" * 120)

for key, count in (
    division_types.most_common()
):

    print(
        f"{key:<40}",
        count,
    )


print()
print("-" * 120)
print("ATTRIBUTS DES DIVISIONS")
print("-" * 120)

for key, count in (
    division_attribute_names.most_common()
):

    print(
        f"{key:<40}",
        count,
    )


# ============================================================================
# EXEMPLES DE DIVISIONS
# ============================================================================

print()
print("-" * 120)
print("40 PREMIERES DIVISIONS")
print("-" * 120)


for index, division in enumerate(
    divisions[:40],
    start=1,
):

    print()
    print(
        f"DIVISION #{index}"
    )

    print(
        "Attributs :",
        dict(
            division.attrib
        ),
    )

    print(
        "Titre propre :",
        division_title(
            division
        ),
    )


# ============================================================================
# CHAINE HIERARCHIQUE DES ARTICLES
# ============================================================================

print()
print("=" * 120)
print("HIERARCHIE DES ARTICLES")
print("=" * 120)


article_chains = {}


for article in articles:

    identifier = article_identifier(
        article
    )

    if not identifier:
        continue

    article_chains[
        identifier
    ] = division_chain(
        article
    )


# quelques articles répartis dans le document
sample_positions = []

if articles:

    candidate_positions = [
        0,
        len(articles) // 4,
        len(articles) // 2,
        (len(articles) * 3) // 4,
        len(articles) - 1,
    ]

    seen = set()

    for pos in candidate_positions:

        if (
            pos >= 0
            and pos < len(articles)
            and pos not in seen
        ):
            seen.add(
                pos
            )

            sample_positions.append(
                pos
            )


for pos in sample_positions:

    article = articles[
        pos
    ]

    identifier = article_identifier(
        article
    )

    print()
    print("-" * 120)

    print(
        "ARTICLE XML :",
        identifier,
    )

    chain = division_chain(
        article
    )

    if not chain:

        print(
            "Aucune DIVISION ancêtre."
        )

    else:

        for depth, level in enumerate(
            chain,
            start=1,
        ):

            print(
                f"  Niveau {depth}:",
                level,
            )

    json_obj = json_articles.get(
        str(identifier)
    )

    if json_obj:

        print()
        print(
            "Metadata JSON :"
        )

        for key, value in (
            json_obj[
                "metadata"
            ].items()
        ):

            print(
                f"  {key} = {value}"
            )

    else:

        print()
        print(
            "Aucun objet JSON autonome "
            "pour cet identifiant."
        )


# ============================================================================
# TEST : TITRES DE DIVISION DANS LES METADATA JSON
# ============================================================================

print()
print("=" * 120)
print("PRESERVATION DES TITRES DE HIERARCHIE DANS LES METADATA JSON")
print("=" * 120)


articles_tested = 0
articles_with_hierarchy = 0
articles_all_titles_found = 0
articles_partial = 0
articles_none = 0


examples_missing = []


for article in articles:

    identifier = article_identifier(
        article
    )

    if not identifier:
        continue

    json_obj = json_articles.get(
        str(identifier)
    )

    # Les articles supprimés ou imbriqués ne sont pas
    # autonomes dans le JSON : déjà audités auparavant.
    if not json_obj:
        continue

    articles_tested += 1

    ancestor_divisions = article.xpath(
        "ancestor::DIVISION"
    )

    titles = []

    for division in ancestor_divisions:

        title = division_title(
            division
        )

        if title:
            titles.append(
                title
            )

    if not titles:
        continue

    articles_with_hierarchy += 1

    metadata_blob = compact(
        json.dumps(
            json_obj[
                "metadata"
            ],
            ensure_ascii=False,
            sort_keys=True,
        )
    )

    found = []
    missing = []

    for title in titles:

        if compact(
            title
        ) in metadata_blob:

            found.append(
                title
            )

        else:

            missing.append(
                title
            )

    if not missing:

        articles_all_titles_found += 1

    elif found:

        articles_partial += 1

        if len(
            examples_missing
        ) < 20:

            examples_missing.append(
                (
                    identifier,
                    found,
                    missing,
                    json_obj[
                        "metadata"
                    ],
                )
            )

    else:

        articles_none += 1

        if len(
            examples_missing
        ) < 20:

            examples_missing.append(
                (
                    identifier,
                    found,
                    missing,
                    json_obj[
                        "metadata"
                    ],
                )
            )


print(
    "Articles JSON testés :",
    articles_tested,
)

print(
    "Articles ayant au moins "
    "un titre de DIVISION :",
    articles_with_hierarchy,
)

print(
    "Tous les titres retrouvés :",
    articles_all_titles_found,
)

print(
    "Présence partielle :",
    articles_partial,
)

print(
    "Aucun titre retrouvé :",
    articles_none,
)


print()
print("-" * 120)
print("EXEMPLES DE HIERARCHIE MANQUANTE/PARTIELLE")
print("-" * 120)


for (
    identifier,
    found,
    missing,
    metadata,
) in examples_missing:

    print()
    print(
        "Article :",
        identifier,
    )

    print(
        "Titres retrouvés :",
        found,
    )

    print(
        "Titres manquants :",
        missing,
    )

    print(
        "Metadata JSON :",
        metadata,
    )


# ============================================================================
# TEXTE DE ENACTING.TERMS SITUE HORS ARTICLE
# ============================================================================

print()
print("=" * 120)
print("TEXTE ENACTING.TERMS HORS ARTICLE")
print("=" * 120)


text_nodes = tree.xpath(
    "//ENACTING.TERMS//text()["
    "not(ancestor::ARTICLE)"
    "]"
)


substantive = []

parent_tags = Counter()


for text_node in text_nodes:

    value = normalize(
        str(
            text_node
        )
    )

    if not value:
        continue

    parent = text_node.getparent()

    parent_tag = (
        parent.tag
        if parent is not None
        and isinstance(
            parent.tag,
            str,
        )
        else "<inconnu>"
    )

    parent_tags[
        parent_tag
    ] += 1

    substantive.append(
        (
            parent_tag,
            value,
        )
    )


print(
    "Nœuds texte substantiels "
    "hors ARTICLE :",
    len(substantive),
)

print(
    "Longueur cumulée :",
    sum(
        len(value)
        for _, value
        in substantive
    ),
)


print()
print(
    "Parents des textes "
    "hors ARTICLE :"
)

for tag, count in (
    parent_tags.most_common()
):

    print(
        f"{tag:<40}",
        count,
    )


print()
print("-" * 120)
print("100 PREMIERS TEXTES HORS ARTICLE")
print("-" * 120)


for index, (
    parent_tag,
    value,
) in enumerate(
    substantive[:100],
    start=1,
):

    print(
        f"{index:03d}",
        f"[{parent_tag}]",
        value[:500],
    )


# ============================================================================
# RESUME
# ============================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "DIVISION XML :",
    len(divisions),
)

print(
    "ARTICLE XML :",
    len(articles),
)

print(
    "Articles JSON autonomes :",
    len(json_articles),
)

print(
    "Articles avec hiérarchie :",
    articles_with_hierarchy,
)

print(
    "Hiérarchie complètement "
    "retrouvée dans metadata :",
    articles_all_titles_found,
)

print(
    "Hiérarchie partiellement "
    "retrouvée :",
    articles_partial,
)

print(
    "Hiérarchie non retrouvée :",
    articles_none,
)

print(
    "Nœuds texte hors ARTICLE :",
    len(substantive),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)