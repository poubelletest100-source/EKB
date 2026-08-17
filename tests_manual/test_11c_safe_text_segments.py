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

def unicode_normalize(value):

    return unicodedata.normalize(
        "NFKC",
        str(value or ""),
    )


def tokens(value):

    value = unicode_normalize(
        value
    ).casefold()

    return re.findall(
        r"[a-z0-9]+",
        value,
    )


def compact_tokens(values):

    return "".join(values)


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


# =====================================================================
# EXCLUSIONS FONCTIONNELLES / AUDITS SEPARES
# =====================================================================

EXCLUDED_EXACT = {
    # Déjà validés au Test 11a
    "TI.ART",
    "STI.ART",

    # Audit séparé
    "TBL",

    # Hors scope fonctionnel
    "FORMULA",
    "INCL.ELEMENT",
    "LIST",
}


def is_excluded_tag(tag):

    if not isinstance(
        tag,
        str,
    ):
        return False

    upper = tag.upper()

    if upper in EXCLUDED_EXACT:
        return True

    if (
        "NOTE" in upper
        or "FOOT" in upper
    ):
        return True

    if (
        "QUOT" in upper
        or "QUOTE" in upper
    ):
        return True

    if upper in {
        "IND",
        "SUP",
        "SUB",
        "SUPERSCRIPT",
        "SUBSCRIPT",
    }:
        return True

    return False


# =====================================================================
# PROCESSING INSTRUCTIONS DE CONSOLIDATION
# =====================================================================

def is_processing_instruction(node):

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


def pi_text(node):

    return (
        getattr(
            node,
            "text",
            "",
        )
        or ""
    )


def is_deleted_open_pi(node):

    if not is_processing_instruction(
        node
    ):
        return False

    if pi_target(node) != "CLG.MDFO":
        return False

    return bool(
        re.search(
            r"""
            ACTION
            \s*=\s*
            ["']?
            DELETED
            ["']?
            """,
            pi_text(node),
            flags=re.IGNORECASE | re.VERBOSE,
        )
    )


def is_deleted_close_pi(node):

    return (
        is_processing_instruction(node)
        and pi_target(node)
        == "CLG.MDFC"
    )


# =====================================================================
# CONSTRUCTION DES SEGMENTS SURS
# =====================================================================

class State:

    def __init__(self):
        self.deleted_depth = 0
        self.current = []
        self.runs = []


def flush(state):

    if not state.current:
        return

    value = " ".join(
        str(part).strip()
        for part in state.current
        if str(part).strip()
    ).strip()

    state.current = []

    if value:
        state.runs.append(
            value
        )


def append_text(
    state,
    value,
    emit,
):

    if (
        emit
        and state.deleted_depth == 0
        and value
        and str(value).strip()
    ):
        state.current.append(
            str(value)
        )


def walk(
    node,
    state,
    emit=True,
):

    # -------------------------------------------------------------
    # Texte d'ouverture du nœud
    # -------------------------------------------------------------

    append_text(
        state,
        node.text,
        emit,
    )


    for child in node:

        # ---------------------------------------------------------
        # Processing instruction
        # ---------------------------------------------------------

        if is_processing_instruction(
            child
        ):

            # Ne jamais faire traverser un segment
            # à une frontière de modification.
            flush(
                state
            )

            if is_deleted_open_pi(
                child
            ):

                state.deleted_depth += 1

            elif is_deleted_close_pi(
                child
            ):

                if state.deleted_depth > 0:
                    state.deleted_depth -= 1

            # Le tail d'une PI se trouve après la PI.
            append_text(
                state,
                child.tail,
                emit,
            )

            continue


        # ---------------------------------------------------------
        # Commentaire/autre nœud spécial
        # ---------------------------------------------------------

        if not isinstance(
            child.tag,
            str,
        ):

            flush(
                state
            )

            append_text(
                state,
                child.tail,
                emit,
            )

            continue


        # ---------------------------------------------------------
        # Sous-arbre exclu
        # ---------------------------------------------------------

        child_is_excluded = (
            is_excluded_tag(
                child.tag
            )
        )

        if child_is_excluded:

            flush(
                state
            )

            # On traverse quand même pour détecter d'éventuelles
            # processing instructions de consolidation, mais
            # sans émettre de texte.
            walk(
                child,
                state,
                emit=False,
            )

            flush(
                state
            )

            # Le tail appartient au parent, donc redevient auditable.
            append_text(
                state,
                child.tail,
                emit,
            )

            continue


        # ---------------------------------------------------------
        # Sous-arbre normal
        # ---------------------------------------------------------

        walk(
            child,
            state,
            emit=emit,
        )

        append_text(
            state,
            child.tail,
            emit,
        )


def safe_runs(article):

    state = State()

    walk(
        article,
        state,
        emit=True,
    )

    flush(
        state
    )

    return state.runs


# =====================================================================
# CREATION DE FENETRES
# =====================================================================

WINDOW_SIZE = 20
MIN_TOKENS = 5


def windows_from_run(run):

    run_tokens = tokens(
        run
    )

    if len(run_tokens) < MIN_TOKENS:
        return [], len(run_tokens)

    result = []

    index = 0

    while index < len(
        run_tokens
    ):

        window = run_tokens[
            index:index + WINDOW_SIZE
        ]

        if len(window) >= MIN_TOKENS:

            result.append(
                window
            )

        index += WINDOW_SIZE

    covered_tokens = sum(
        len(window)
        for window in result
    )

    skipped = (
        len(run_tokens)
        - covered_tokens
    )

    return result, skipped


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
# JSON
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
    ] = {
        "metadata": metadata,
        "text": item.get(
            "text",
            ""
        ),
    }


# =====================================================================
# XML
# =====================================================================

xml_articles = tree.xpath(
    "//ENACTING.TERMS//ARTICLE"
)


print("=" * 120)
print("AUDIT DU TEXTE ORDINAIRE PAR SEGMENTS SURS")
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
# AUDIT
# =====================================================================

matched_articles = 0

article_pass = 0
article_fail = 0
article_no_segment = 0

runs_total = 0

windows_total = 0
windows_found = 0
windows_missing = 0

tokens_tested = 0
tokens_skipped_short = 0

failures = []

pi_counter = Counter()


# Statistique globale des PI
for pi in tree.xpath(
    "//processing-instruction()"
):

    pi_counter[
        pi_target(pi)
    ] += 1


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

    # 17 deleted + 4 nested quotation déjà expliqués.
    if json_obj is None:
        continue

    matched_articles += 1

    article_runs = safe_runs(
        article
    )

    runs_total += len(
        article_runs
    )

    article_windows = []

    for run_index, run in enumerate(
        article_runs,
        start=1,
    ):

        run_windows, skipped = (
            windows_from_run(
                run
            )
        )

        tokens_skipped_short += skipped

        for window_index, window in enumerate(
            run_windows,
            start=1,
        ):

            article_windows.append(
                (
                    run_index,
                    window_index,
                    window,
                    run,
                )
            )


    if not article_windows:

        article_no_segment += 1
        continue


    json_token_list = tokens(
        json_obj["text"]
    )

    json_compact = compact_tokens(
        json_token_list
    )


    # Recherche dans l'ordre.
    cursor = 0

    article_ok = True


    for (
        run_index,
        window_index,
        window,
        run_text,
    ) in article_windows:

        signature = compact_tokens(
            window
        )

        windows_total += 1
        tokens_tested += len(
            window
        )

        position = json_compact.find(
            signature,
            cursor,
        )

        if position >= 0:

            windows_found += 1

            cursor = (
                position
                + len(signature)
            )

        else:

            windows_missing += 1
            article_ok = False

            if len(failures) < 100:

                failures.append(
                    {
                        "article": raw_identifier,
                        "run": run_index,
                        "window": window_index,
                        "tokens": window,
                        "run_text": run_text,
                        "cursor": cursor,
                    }
                )


    if article_ok:

        article_pass += 1

    else:

        article_fail += 1


# =====================================================================
# RESULTATS
# =====================================================================

print()
print("=" * 120)
print("PROCESSING INSTRUCTIONS")
print("=" * 120)

for target, count in (
    pi_counter.most_common()
):

    print(
        f"{target:<30}",
        count,
    )


print()
print("=" * 120)
print("RESULTATS")
print("=" * 120)

print(
    "Articles appariés :",
    matched_articles,
)

print(
    "Articles entièrement conformes :",
    article_pass,
)

print(
    "Articles avec au moins "
    "un segment absent :",
    article_fail,
)

print(
    "Articles sans segment testable :",
    article_no_segment,
)

print()
print(
    "Segments/runs sûrs :",
    runs_total,
)

print(
    "Fenêtres testées :",
    windows_total,
)

print(
    "Fenêtres retrouvées :",
    windows_found,
)

print(
    "Fenêtres absentes :",
    windows_missing,
)


if windows_total:

    print(
        "Taux fenêtres retrouvées :",
        f"{windows_found / windows_total * 100:.4f} %",
    )


print()
print(
    "Tokens testés :",
    tokens_tested,
)

print(
    "Tokens non testés car "
    "segment trop court :",
    tokens_skipped_short,
)


# =====================================================================
# ECHECS
# =====================================================================

print()
print("=" * 120)
print("DETAIL DES SEGMENTS ABSENTS")
print("=" * 120)


if not failures:

    print(
        "Aucun segment absent."
    )

else:

    for failure in failures:

        print()
        print("-" * 120)

        print(
            "Article :",
            failure[
                "article"
            ],
        )

        print(
            "Run :",
            failure[
                "run"
            ],
        )

        print(
            "Fenêtre :",
            failure[
                "window"
            ],
        )

        print(
            "Signature :"
        )

        print(
            " ".join(
                failure[
                    "tokens"
                ]
            )
        )

        print()
        print(
            "Contexte du run XML :"
        )

        print(
            failure[
                "run_text"
            ][:1500]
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
    "Articles JSON :",
    len(json_articles),
)

print(
    "Articles appariés :",
    matched_articles,
)

print(
    "Articles conformes :",
    article_pass,
)

print(
    "Articles non conformes :",
    article_fail,
)

print(
    "Fenêtres testées :",
    windows_total,
)

print(
    "Fenêtres retrouvées :",
    windows_found,
)

print(
    "Fenêtres absentes :",
    windows_missing,
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)