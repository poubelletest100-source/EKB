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


# =====================================================================
# NORMALISATION
# =====================================================================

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
        r"[a-z0-9]+",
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


def token_string(values):

    return " ".join(
        values
    )


# =====================================================================
# PROCESSING INSTRUCTIONS
# =====================================================================

def is_pi(node):

    return isinstance(
        node,
        etree._ProcessingInstruction,
    )


def pi_target(node):

    return (
        getattr(
            node,
            "target",
            "",
        )
        or ""
    ).upper()


def pi_payload(node):

    return (
        getattr(
            node,
            "text",
            "",
        )
        or ""
    )


def pi_action(node):

    if not is_pi(node):
        return None

    if pi_target(node) != "CLG.MDFO":
        return None

    match = re.search(
        r"""
        ACTION
        \s*=\s*
        ["']?
        ([A-Za-z0-9_.-]+)
        ["']?
        """,
        pi_payload(node),
        flags=re.IGNORECASE | re.VERBOSE,
    )

    if not match:
        return None

    return match.group(1).upper()


# =====================================================================
# EXTRACTION ACTIVE + DELETED
# =====================================================================

class ArticleState:

    def __init__(self):

        self.action_stack = []

        self.active_fragments = []

        self.current_deleted = None

        self.deleted_regions = []


    def is_deleted(self):

        return (
            "DELETED"
            in self.action_stack
        )


def append_text(
    state,
    value,
):

    if not value:
        return

    value = str(value)

    if not value.strip():
        return


    if state.is_deleted():

        if state.current_deleted is None:

            state.current_deleted = []

        state.current_deleted.append(
            value
        )

    else:

        state.active_fragments.append(
            value
        )


def finalize_deleted_region(state):

    if state.current_deleted is None:
        return

    value = " ".join(
        fragment.strip()
        for fragment
        in state.current_deleted
        if fragment.strip()
    ).strip()

    if value:

        state.deleted_regions.append(
            value
        )

    state.current_deleted = None


def walk(node, state):

    append_text(
        state,
        node.text,
    )


    for child in node:

        # -------------------------------------------------------------
        # PROCESSING INSTRUCTION
        # -------------------------------------------------------------

        if is_pi(child):

            target = pi_target(
                child
            )

            if target == "CLG.MDFO":

                action = (
                    pi_action(child)
                    or "<UNKNOWN>"
                )

                was_deleted = (
                    state.is_deleted()
                )

                state.action_stack.append(
                    action
                )

                now_deleted = (
                    state.is_deleted()
                )

                # Entrée dans une zone DELETED
                if (
                    not was_deleted
                    and now_deleted
                ):

                    state.current_deleted = []


            elif target == "CLG.MDFC":

                was_deleted = (
                    state.is_deleted()
                )

                if state.action_stack:

                    state.action_stack.pop()

                now_deleted = (
                    state.is_deleted()
                )

                # Sortie de la zone DELETED
                if (
                    was_deleted
                    and not now_deleted
                ):

                    finalize_deleted_region(
                        state
                    )


            # Le tail est après la PI.
            append_text(
                state,
                child.tail,
            )

            continue


        # -------------------------------------------------------------
        # ELEMENT XML NORMAL
        # -------------------------------------------------------------

        if isinstance(
            child.tag,
            str,
        ):

            walk(
                child,
                state,
            )


        append_text(
            state,
            child.tail,
        )


def extract_article(article):

    state = ArticleState()

    walk(
        article,
        state,
    )

    finalize_deleted_region(
        state
    )

    active_text = " ".join(
        fragment.strip()
        for fragment
        in state.active_fragments
        if fragment.strip()
    ).strip()

    return (
        active_text,
        state.deleted_regions,
    )


# =====================================================================
# SIGNATURES ROBUSTES
# =====================================================================

WINDOW_SIZE = 20
MIN_REGION_TOKENS = 12


def make_windows(region_tokens):

    """
    Jusqu'à 3 empreintes par région :
    début, milieu, fin.
    """

    count = len(
        region_tokens
    )

    if count < MIN_REGION_TOKENS:

        return []


    size = min(
        WINDOW_SIZE,
        count,
    )


    starts = [
        0
    ]


    if count > (
        size * 2
    ):

        starts.append(
            max(
                0,
                count // 2
                - size // 2,
            )
        )


    if count > size:

        starts.append(
            count - size
        )


    result = []

    seen = set()


    for start in starts:

        window = tuple(
            region_tokens[
                start:start + size
            ]
        )

        if window in seen:
            continue

        seen.add(
            window
        )

        result.append(
            window
        )


    return result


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
    ] = item.get(
        "text",
        ""
    )


# =====================================================================
# INVENTAIRE GLOBAL DES ACTIONS CLG.MDFO
# =====================================================================

action_counter = Counter()

all_open_pi = tree.xpath(
    "//processing-instruction('CLG.MDFO')"
)


for pi in all_open_pi:

    action_counter[
        pi_action(pi)
        or "<UNKNOWN>"
    ] += 1


print("=" * 120)
print("AUDIT DE FUITE DES TEXTES DELETED FORMEX -> JSON")
print("=" * 120)

print("XML :", main_xml)
print("JSON:", json_path)

print()
print(
    "CLG.MDFO total :",
    len(all_open_pi),
)

print()
print(
    "Actions CLG.MDFO :"
)

for action, count in (
    action_counter.most_common()
):

    print(
        f"{action:<30}",
        count,
    )


# =====================================================================
# AUDIT DES ARTICLES
# =====================================================================

xml_articles = tree.xpath(
    "//ENACTING.TERMS//ARTICLE"
)


articles_with_json = 0
articles_with_deleted = 0

regions_total = 0
regions_short = 0

signatures_total = 0

signatures_absent = 0

signatures_found_but_active = 0
signatures_strong_leak = 0

strong_leaks = []
ambiguous_matches = []

deleted_token_total = 0


for article in xml_articles:

    raw_identifier = article.get(
        "IDENTIFIER"
    )

    identifier = canonical_article(
        raw_identifier
    )

    json_text = json_articles.get(
        identifier
    )


    # Articles supprimés ou imbriqués :
    # déjà traités séparément.
    if json_text is None:
        continue


    articles_with_json += 1


    (
        active_text,
        deleted_regions,
    ) = extract_article(
        article
    )


    if not deleted_regions:
        continue


    articles_with_deleted += 1


    active_tokens = tokenize(
        active_text
    )

    json_tokens = tokenize(
        json_text
    )


    active_blob = token_string(
        active_tokens
    )

    json_blob = token_string(
        json_tokens
    )


    for region_index, region in enumerate(
        deleted_regions,
        start=1,
    ):

        regions_total += 1


        region_tokens = tokenize(
            region
        )

        deleted_token_total += len(
            region_tokens
        )


        windows = make_windows(
            region_tokens
        )


        if not windows:

            regions_short += 1
            continue


        for window_index, window in enumerate(
            windows,
            start=1,
        ):

            signatures_total += 1

            signature = token_string(
                window
            )


            found_json = (
                signature
                in json_blob
            )

            found_active = (
                signature
                in active_blob
            )


            # --------------------------------------------------------
            # Cas normal : texte supprimé absent du JSON
            # --------------------------------------------------------

            if not found_json:

                signatures_absent += 1
                continue


            # --------------------------------------------------------
            # Signature également présente dans le texte actif :
            # ambiguë, pas une preuve de fuite.
            # --------------------------------------------------------

            if found_active:

                signatures_found_but_active += 1

                if len(
                    ambiguous_matches
                ) < 30:

                    ambiguous_matches.append(
                        {
                            "article": raw_identifier,
                            "region": region_index,
                            "window": window_index,
                            "signature": signature,
                        }
                    )

                continue


            # --------------------------------------------------------
            # Signature supprimée retrouvée dans JSON mais
            # absente du texte actif :
            # candidat de fuite fort.
            # --------------------------------------------------------

            signatures_strong_leak += 1


            if len(
                strong_leaks
            ) < 100:

                strong_leaks.append(
                    {
                        "article": raw_identifier,
                        "region": region_index,
                        "window": window_index,
                        "region_tokens": len(
                            region_tokens
                        ),
                        "signature": signature,
                        "deleted_text": region,
                    }
                )


# =====================================================================
# RESULTATS
# =====================================================================

print()
print("=" * 120)
print("RESULTATS")
print("=" * 120)

print(
    "ARTICLE XML brut :",
    len(xml_articles),
)

print(
    "Articles JSON analysés :",
    articles_with_json,
)

print(
    "Articles JSON contenant au moins "
    "une zone DELETED dans le XML :",
    articles_with_deleted,
)

print()
print(
    "Régions DELETED détectées :",
    regions_total,
)

print(
    "Régions trop courtes "
    "pour empreinte robuste :",
    regions_short,
)

print(
    "Tokens situés dans zones DELETED :",
    deleted_token_total,
)

print()
print(
    "Empreintes robustes testées :",
    signatures_total,
)

print(
    "Empreintes absentes du JSON :",
    signatures_absent,
)

print(
    "Empreintes retrouvées mais "
    "également présentes dans texte actif :",
    signatures_found_but_active,
)

print(
    "Empreintes candidates de FUITE FORTE :",
    signatures_strong_leak,
)


if signatures_total:

    safe_count = (
        signatures_absent
        + signatures_found_but_active
    )

    print()
    print(
        "Empreintes sans preuve de fuite :",
        safe_count,
        "/",
        signatures_total,
    )


# =====================================================================
# CANDIDATS DE FUITE
# =====================================================================

print()
print("=" * 120)
print("CANDIDATS DE FUITE FORTE")
print("=" * 120)


if not strong_leaks:

    print(
        "Aucun candidat de fuite forte."
    )

else:

    for leak in strong_leaks:

        print()
        print("-" * 120)

        print(
            "Article :",
            leak[
                "article"
            ],
        )

        print(
            "Région DELETED :",
            leak[
                "region"
            ],
        )

        print(
            "Fenêtre :",
            leak[
                "window"
            ],
        )

        print(
            "Taille région :",
            leak[
                "region_tokens"
            ],
            "tokens",
        )

        print()
        print(
            "Signature trouvée dans JSON :"
        )

        print(
            leak[
                "signature"
            ]
        )

        print()
        print(
            "Début du texte DELETED :"
        )

        print(
            leak[
                "deleted_text"
            ][:1500]
        )


# =====================================================================
# MATCHES AMBIGUS
# =====================================================================

print()
print("=" * 120)
print("MATCHES AMBIGUS")
print("=" * 120)

print(
    "Nombre total :",
    signatures_found_but_active,
)


for match in ambiguous_matches:

    print()
    print(
        "Article",
        match[
            "article"
        ],
        "- région",
        match[
            "region"
        ],
        "- fenêtre",
        match[
            "window"
        ],
    )

    print(
        match[
            "signature"
        ]
    )


# =====================================================================
# RESUME
# =====================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "Articles JSON analysés :",
    articles_with_json,
)

print(
    "Articles avec DELETED :",
    articles_with_deleted,
)

print(
    "Régions DELETED :",
    regions_total,
)

print(
    "Empreintes testées :",
    signatures_total,
)

print(
    "Fuites fortes potentielles :",
    signatures_strong_leak,
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)