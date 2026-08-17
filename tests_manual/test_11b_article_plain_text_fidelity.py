from pathlib import Path
import sys
import json
import re
import unicodedata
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


# ======================================================================
# NORMALISATION
# ======================================================================

def normalize_unicode(value):

    return unicodedata.normalize(
        "NFKC",
        str(value or ""),
    )


def tokenize(value):

    value = normalize_unicode(
        value
    ).casefold()

    return re.findall(
        r"[a-z0-9]+(?:['’][a-z0-9]+)?",
        value,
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


# ======================================================================
# ELEMENTS VOLONTAIREMENT NON AUDITES ICI
# ======================================================================

EXCLUDED_EXACT = {
    # titre de l'article :
    # déjà validé par Test 11a
    "TI.ART",
    "STI.ART",

    # testé séparément
    "TBL",

    # exclusions fonctionnelles
    "FORMULA",
    "INCL.ELEMENT",
    "LIST",
}


def excluded_tag(tag):

    if not isinstance(
        tag,
        str,
    ):
        return False

    upper = tag.upper()

    if upper in EXCLUDED_EXACT:
        return True

    # Notes / footnotes
    if (
        "NOTE" in upper
        or "FOOT" in upper
    ):
        return True

    # Citations / quotations
    if (
        "QUOT" in upper
        or "QUOTE" in upper
    ):
        return True

    # Indices / exposants
    if upper in {
        "IND",
        "SUP",
        "SUB",
        "SUPERSCRIPT",
        "SUBSCRIPT",
    }:
        return True

    return False


# ======================================================================
# EXTRACTION DU TEXTE ACTIF
#
# Les CLG.MDFO ACTION=DELETED ... CLG.MDFC sont ignorés.
# ======================================================================

class ExtractionState:

    def __init__(self):
        self.deleted_depth = 0


def is_deleted_open(node):

    if not isinstance(
        node.tag,
        str,
    ):
        return False

    if node.tag.upper() != "CLG.MDFO":
        return False

    action = (
        node.get("ACTION")
        or ""
    ).upper()

    return action == "DELETED"


def is_deleted_close(node):

    if not isinstance(
        node.tag,
        str,
    ):
        return False

    return (
        node.tag.upper()
        == "CLG.MDFC"
    )


def collect_active_text(node, state, output):

    if not isinstance(
        node.tag,
        str,
    ):
        return

    # Sous-arbre volontairement exclu.
    if excluded_tag(
        node.tag
    ):
        return

    # Texte au début de l'élément.
    if (
        state.deleted_depth == 0
        and node.text
    ):
        output.append(
            node.text
        )

    for child in node:

        # --------------------------------------------------------------
        # Ouverture d'une zone supprimée
        # --------------------------------------------------------------

        if is_deleted_open(
            child
        ):

            state.deleted_depth += 1

        # --------------------------------------------------------------
        # Fermeture d'une zone supprimée
        # --------------------------------------------------------------

        elif is_deleted_close(
            child
        ):

            if state.deleted_depth > 0:
                state.deleted_depth -= 1

        # --------------------------------------------------------------
        # Elément normal
        # --------------------------------------------------------------

        else:

            # Même lorsqu'on est dans une zone supprimée,
            # on parcourt les descendants pour pouvoir rencontrer
            # un éventuel marqueur CLG.MDFC.
            collect_active_text(
                child,
                state,
                output,
            )

        # --------------------------------------------------------------
        # TAIL
        #
        # Important :
        # le tail se situe APRES l'élément enfant.
        # --------------------------------------------------------------

        if (
            state.deleted_depth == 0
            and child.tail
        ):
            output.append(
                child.tail
            )


def article_plain_text(article):

    state = ExtractionState()

    fragments = []

    collect_active_text(
        article,
        state,
        fragments,
    )

    return " ".join(
        fragment.strip()
        for fragment in fragments
        if fragment
        and fragment.strip()
    )


# ======================================================================
# TEST DE SOUS-SEQUENCE
#
# On ne demande pas l'égalité intégrale :
# le JSON peut contenir des éléments volontairement hors audit
# entre deux segments du texte ordinaire.
#
# On exige en revanche que tous les tokens du texte audité XML
# existent dans le JSON, dans le même ordre.
# ======================================================================

def subsequence_check(
    source_tokens,
    target_tokens,
):

    source_index = 0
    target_index = 0

    while (
        source_index < len(source_tokens)
        and target_index < len(target_tokens)
    ):

        if (
            source_tokens[source_index]
            == target_tokens[target_index]
        ):

            source_index += 1

        target_index += 1

    return (
        source_index
        == len(source_tokens),
        source_index,
    )


# ======================================================================
# LOAD
# ======================================================================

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


# ======================================================================
# JSON ARTICLES
# ======================================================================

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
    ] = {
        "metadata": metadata,
        "text": item.get(
            "text",
            ""
        ),
    }


# ======================================================================
# XML ARTICLES
# ======================================================================

xml_articles = tree.xpath(
    "//ENACTING.TERMS//ARTICLE"
)


print("=" * 120)
print("AUDIT FIDELITE DU CORPS TEXTUEL ORDINAIRE FORMEX -> JSON")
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


# ======================================================================
# AUDIT
# ======================================================================

matched = 0
passed = 0
failed = 0
empty_source = 0

source_token_total = 0
json_token_total = 0

failure_details = []

token_sizes = []


for article in xml_articles:

    raw_identifier = article.get(
        "IDENTIFIER"
    )

    identifier = canonical_article(
        raw_identifier
    )

    json_obj = json_articles.get(
        identifier
    )

    # 17 deleted + 4 nested quotations :
    # déjà expliqués.
    if json_obj is None:
        continue

    matched += 1


    # ------------------------------------------------------------------
    # XML dans le périmètre de ce test
    # ------------------------------------------------------------------

    source_text = article_plain_text(
        article
    )

    source_tokens = tokenize(
        source_text
    )


    # ------------------------------------------------------------------
    # JSON
    # ------------------------------------------------------------------

    json_text = json_obj[
        "text"
    ]

    target_tokens = tokenize(
        json_text
    )


    source_token_total += len(
        source_tokens
    )

    json_token_total += len(
        target_tokens
    )

    token_sizes.append(
        (
            raw_identifier,
            len(source_tokens),
            len(target_tokens),
        )
    )


    if not source_tokens:

        empty_source += 1
        continue


    ok, matched_source_tokens = (
        subsequence_check(
            source_tokens,
            target_tokens,
        )
    )


    if ok:

        passed += 1

    else:

        failed += 1

        missing_index = (
            matched_source_tokens
        )

        before_start = max(
            0,
            missing_index - 20,
        )

        after_end = min(
            len(source_tokens),
            missing_index + 40,
        )

        source_context = " ".join(
            source_tokens[
                before_start:after_end
            ]
        )


        # Derniers tokens JSON pour diagnostic
        target_tail = " ".join(
            target_tokens[-80:]
        )


        failure_details.append(
            {
                "article": raw_identifier,
                "source_tokens": len(
                    source_tokens
                ),
                "json_tokens": len(
                    target_tokens
                ),
                "matched_before_failure": (
                    matched_source_tokens
                ),
                "first_missing_token": (
                    source_tokens[
                        missing_index
                    ]
                    if missing_index
                    < len(source_tokens)
                    else None
                ),
                "source_context": (
                    source_context
                ),
                "json_tail": (
                    target_tail
                ),
            }
        )


# ======================================================================
# RESULTATS
# ======================================================================

print()
print("=" * 120)
print("RESULTATS")
print("=" * 120)

print(
    "Articles appariés :",
    matched,
)

print(
    "Articles avec texte auditable vide :",
    empty_source,
)

print(
    "Articles conformes :",
    passed,
)

print(
    "Articles non conformes :",
    failed,
)


audited = (
    passed
    + failed
)

if audited:

    print(
        "Taux articles conformes :",
        f"{passed / audited * 100:.2f} %",
    )


print()
print(
    "Tokens XML audités :",
    source_token_total,
)

print(
    "Tokens JSON :",
    json_token_total,
)


# ======================================================================
# DISTRIBUTION
# ======================================================================

print()
print("=" * 120)
print("ARTICLES LES PLUS LONGS DANS LE PERIMETRE TESTE")
print("=" * 120)


for (
    article,
    source_count,
    json_count,
) in sorted(
    token_sizes,
    key=lambda item: item[1],
    reverse=True,
)[:20]:

    print(
        f"Article {article:<10}",
        f"XML={source_count:<8}",
        f"JSON={json_count:<8}",
    )


# ======================================================================
# ECHECS
# ======================================================================

print()
print("=" * 120)
print("DETAIL DES ECHECS")
print("=" * 120)


if not failure_details:

    print(
        "Aucun échec."
    )

else:

    for detail in (
        failure_details[:50]
    ):

        print()
        print("-" * 120)

        print(
            "Article :",
            detail[
                "article"
            ],
        )

        print(
            "Tokens XML audités :",
            detail[
                "source_tokens"
            ],
        )

        print(
            "Tokens JSON :",
            detail[
                "json_tokens"
            ],
        )

        print(
            "Tokens XML appariés "
            "avant premier échec :",
            detail[
                "matched_before_failure"
            ],
        )

        print(
            "Premier token XML "
            "non apparié :",
            detail[
                "first_missing_token"
            ],
        )

        print()
        print(
            "Contexte XML :"
        )

        print(
            detail[
                "source_context"
            ]
        )

        print()
        print(
            "Fin du JSON :"
        )

        print(
            detail[
                "json_tail"
            ]
        )


# ======================================================================
# RESUME
# ======================================================================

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
    "Articles conformes :",
    passed,
)

print(
    "Articles non conformes :",
    failed,
)

print(
    "Articles texte vide :",
    empty_source,
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)