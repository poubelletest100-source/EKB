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


# ============================================================
# OUTILS
# ============================================================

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
        "".join(
            node.itertext()
        )
    )


def canonical_article(value):

    if value is None:
        return None

    value = str(value).strip()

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

            value = node_text(
                child
            )

            if value:
                values.append(
                    value
                )

    return normalize(
        " ".join(values)
    )


# ============================================================
# LOAD
# ============================================================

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


# ============================================================
# JSON ARTICLES
# ============================================================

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


# ============================================================
# AUDIT
# ============================================================

xml_articles = tree.xpath(
    "//ENACTING.TERMS//ARTICLE"
)


statuses = Counter()

levels = Counter()

total_expected = 0

articles_matched = 0
articles_all_preserved = 0
articles_with_problem = 0

problems = []

suffixes = Counter()


for article in xml_articles:

    raw_id = article.get(
        "IDENTIFIER"
    )

    identifier = canonical_article(
        raw_id
    )

    metadata = json_articles.get(
        identifier
    )

    # Les 21 cas déjà expliqués.
    if metadata is None:
        continue

    articles_matched += 1

    divisions = article.xpath(
        "ancestor::DIVISION"
    )

    article_ok = True

    for depth, division in enumerate(
        divisions,
        start=1,
    ):

        xml_value = division_title(
            division
        )

        if not xml_value:
            continue

        key = f"level {depth}"

        total_expected += 1
        levels[key] += 1

        json_value = metadata.get(
            key
        )

        if json_value is None:

            statuses[
                "MISSING"
            ] += 1

            article_ok = False

            if len(problems) < 50:
                problems.append(
                    (
                        raw_id,
                        key,
                        xml_value,
                        None,
                        "MISSING",
                    )
                )

            continue


        xml_normal = normalize(
            xml_value
        )

        json_normal = normalize(
            json_value
        )

        xml_compact = compact(
            xml_value
        )

        json_compact = compact(
            json_value
        )


        # ----------------------------------------------------
        # 1. Egalité textuelle exacte
        # ----------------------------------------------------

        if json_normal == xml_normal:

            statuses[
                "EXACT"
            ] += 1

            continue


        # ----------------------------------------------------
        # 2. XML conservé comme préfixe du JSON
        # ----------------------------------------------------

        if (
            json_normal.lower()
            .startswith(
                xml_normal.lower()
            )
        ):

            statuses[
                "PREFIX"
            ] += 1

            suffix = json_normal[
                len(xml_normal):
            ].strip()

            if suffix:
                suffixes[
                    suffix[:200]
                ] += 1

            continue


        # ----------------------------------------------------
        # 3. Même séquence sémantique après compactage
        # ----------------------------------------------------

        if json_compact.startswith(
            xml_compact
        ):

            statuses[
                "COMPACT_PREFIX"
            ] += 1

            continue


        # ----------------------------------------------------
        # 4. XML présent ailleurs dans le JSON
        # ----------------------------------------------------

        if xml_compact in json_compact:

            statuses[
                "CONTAINED"
            ] += 1

            continue


        # ----------------------------------------------------
        # Sinon réellement différent
        # ----------------------------------------------------

        statuses[
            "DIFFERENT"
        ] += 1

        article_ok = False

        if len(problems) < 50:

            problems.append(
                (
                    raw_id,
                    key,
                    xml_value,
                    json_value,
                    "DIFFERENT",
                )
            )


    if article_ok:

        articles_all_preserved += 1

    else:

        articles_with_problem += 1


# ============================================================
# RESULTATS
# ============================================================

print("=" * 120)
print("AUDIT FINAL DE PRESERVATION DE LA HIERARCHIE")
print("=" * 120)

print()
print(
    "Articles JSON :",
    len(json_articles),
)

print(
    "Articles XML appariés :",
    articles_matched,
)

print(
    "Niveaux hiérarchiques testés :",
    total_expected,
)


print()
print("-" * 120)
print("NIVEAUX TESTES")
print("-" * 120)

for key in sorted(
    levels,
    key=lambda value: int(
        value.split()[-1]
    ),
):

    print(
        f"{key:<15}",
        levels[key],
    )


print()
print("-" * 120)
print("STATUTS")
print("-" * 120)

for status, count in (
    statuses.most_common()
):

    print(
        f"{status:<25}",
        count,
    )


preserved = sum(
    statuses[key]
    for key in (
        "EXACT",
        "PREFIX",
        "COMPACT_PREFIX",
        "CONTAINED",
    )
)


print()
print(
    "Niveaux considérés préservés :",
    preserved,
    "/",
    total_expected,
)

if total_expected:

    print(
        "Taux de préservation :",
        f"{preserved / total_expected * 100:.2f} %",
    )


print()
print(
    "Articles avec toute la "
    "hiérarchie préservée :",
    articles_all_preserved,
    "/",
    articles_matched,
)

print(
    "Articles avec problème :",
    articles_with_problem,
)


# ============================================================
# SUFFIXES AJOUTES
# ============================================================

print()
print("=" * 120)
print("SUFFIXES AJOUTES PAR LE JSON")
print("=" * 120)

for suffix, count in (
    suffixes.most_common(30)
):

    print(
        f"{count:>5}",
        repr(suffix),
    )


# ============================================================
# PROBLEMES
# ============================================================

print()
print("=" * 120)
print("DIFFERENCES REELLES")
print("=" * 120)


if not problems:

    print(
        "Aucune différence réelle."
    )

else:

    for (
        article,
        level,
        xml_value,
        json_value,
        status,
    ) in problems:

        print()
        print(
            "Article :",
            article,
        )

        print(
            "Niveau :",
            level,
        )

        print(
            "Statut :",
            status,
        )

        print(
            "XML :",
            xml_value,
        )

        print(
            "JSON:",
            json_value,
        )


print()
print("=" * 120)
print("FIN")
print("=" * 120)