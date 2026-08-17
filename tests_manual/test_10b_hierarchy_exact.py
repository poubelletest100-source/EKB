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
# NORMALISATION
# =====================================================================

def text(node):
    return " ".join(
        "".join(node.itertext()).split()
    )


def semantic_normalize(value):
    """
    Ignore espaces, ponctuation, >, tirets, etc.
    pour comparer la valeur sémantique du titre.
    """
    return re.sub(
        r"[^a-z0-9]+",
        "",
        str(value or "").lower(),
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

    number = str(
        int(match.group(1))
    )

    suffix = match.group(2).upper()

    return number + suffix


def division_title(division):

    values = []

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

            value = text(child)

            if value:
                values.append(value)

    return " ".join(values).strip()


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

for index, item in enumerate(data):

    metadata = item.get(
        "metadata",
        {}
    )

    article_number = canonical_article(
        metadata.get(
            "Article_number"
        )
    )

    if article_number is None:
        continue

    json_articles[
        article_number
    ] = {
        "index": index,
        "metadata": metadata,
        "text": item.get(
            "text",
            ""
        ),
    }


print("=" * 120)
print("AUDIT EXACT HIERARCHIE FORMEX -> JSON")
print("=" * 120)

print(
    "Articles JSON détectés :",
    len(json_articles),
)


# =====================================================================
# XML ARTICLES
# =====================================================================

xml_articles = tree.xpath(
    "//ENACTING.TERMS//ARTICLE"
)


matched_articles = 0
unmatched_xml_articles = []

articles_with_levels = 0

all_levels_correct = 0
partial_levels = 0
no_level_correct = 0

level_expected = Counter()
level_present = Counter()
level_correct = Counter()
level_missing = Counter()
level_different = Counter()

problems = []


for article in xml_articles:

    raw_identifier = article.get(
        "IDENTIFIER"
    )

    identifier = canonical_article(
        raw_identifier
    )

    if identifier is None:
        continue

    json_obj = json_articles.get(
        identifier
    )

    # deleted / nested quote articles already audited separately
    if json_obj is None:

        unmatched_xml_articles.append(
            raw_identifier
        )

        continue

    matched_articles += 1

    divisions = article.xpath(
        "ancestor::DIVISION"
    )

    xml_levels = []

    for division in divisions:

        title_value = division_title(
            division
        )

        if title_value:
            xml_levels.append(
                title_value
            )

    if not xml_levels:
        continue

    articles_with_levels += 1

    metadata = json_obj[
        "metadata"
    ]

    correct_for_article = 0
    expected_for_article = 0

    article_problem = []

    for depth, xml_value in enumerate(
        xml_levels,
        start=1,
    ):

        key = f"level {depth}"

        expected_for_article += 1
        level_expected[key] += 1

        json_value = metadata.get(
            key
        )

        if json_value is None:

            level_missing[key] += 1

            article_problem.append(
                (
                    key,
                    xml_value,
                    None,
                    "MISSING",
                )
            )

            continue

        level_present[key] += 1

        xml_norm = semantic_normalize(
            xml_value
        )

        json_norm = semantic_normalize(
            json_value
        )

        if xml_norm == json_norm:

            level_correct[key] += 1
            correct_for_article += 1

        else:

            level_different[key] += 1

            article_problem.append(
                (
                    key,
                    xml_value,
                    json_value,
                    "DIFFERENT",
                )
            )

    if correct_for_article == expected_for_article:

        all_levels_correct += 1

    elif correct_for_article == 0:

        no_level_correct += 1

    else:

        partial_levels += 1

    if (
        article_problem
        and len(problems) < 30
    ):

        problems.append(
            (
                raw_identifier,
                article_problem,
                metadata,
            )
        )


# =====================================================================
# RESULTATS PAR NIVEAU
# =====================================================================

print()
print("-" * 120)
print("RESULTATS PAR NIVEAU")
print("-" * 120)

all_level_keys = sorted(
    level_expected.keys(),
    key=lambda x: int(
        x.split()[-1]
    ),
)


for key in all_level_keys:

    print()
    print(key)

    print(
        "  attendu    :",
        level_expected[key],
    )

    print(
        "  présent    :",
        level_present[key],
    )

    print(
        "  identique  :",
        level_correct[key],
    )

    print(
        "  absent     :",
        level_missing[key],
    )

    print(
        "  différent  :",
        level_different[key],
    )


# =====================================================================
# EXEMPLES CORRECTS
# =====================================================================

print()
print("=" * 120)
print("EXEMPLES DE METADATA JSON")
print("=" * 120)


sample_ids = [
    "1",
    "114",
    "163",
    "259",
    "325O",
    "428O",
    "520",
    "521",
]


for identifier in sample_ids:

    obj = json_articles.get(
        canonical_article(
            identifier
        )
    )

    if not obj:
        continue

    print()
    print(
        "Article",
        identifier,
    )

    metadata = obj[
        "metadata"
    ]

    for key in [
        "level 1",
        "level 2",
        "level 3",
        "level 4",
        "level 5",
        "Article_number",
        "Article_Title",
    ]:

        if key in metadata:

            print(
                f"  {key:<15}:",
                metadata[key],
            )


# =====================================================================
# PROBLEMES
# =====================================================================

print()
print("=" * 120)
print("EXEMPLES DE DIFFERENCES")
print("=" * 120)


for identifier, differences, metadata in problems:

    print()
    print(
        "Article :",
        identifier,
    )

    for (
        key,
        xml_value,
        json_value,
        status,
    ) in differences:

        print(
            f"  {key} [{status}]"
        )

        print(
            "    XML :",
            xml_value,
        )

        print(
            "    JSON:",
            json_value,
        )


# =====================================================================
# RESUME
# =====================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "ARTICLE XML brut :",
    len(xml_articles),
)

print(
    "Articles JSON détectés :",
    len(json_articles),
)

print(
    "Articles XML appariés au JSON :",
    matched_articles,
)

print(
    "Articles XML sans objet JSON :",
    len(unmatched_xml_articles),
)

print(
    "Articles appariés avec hiérarchie :",
    articles_with_levels,
)

print(
    "Hiérarchie entièrement correcte :",
    all_levels_correct,
)

print(
    "Hiérarchie partiellement correcte :",
    partial_levels,
)

print(
    "Aucun niveau correct :",
    no_level_correct,
)

print()
print(
    "Identifiants XML sans objet JSON :"
)

print(
    unmatched_xml_articles
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)