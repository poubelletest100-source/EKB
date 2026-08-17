from pathlib import Path
import sys
import json
import re
from collections import Counter

from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.chunking as chunking
import modules.confluencer as confluencer


REG_ID = "02013R0575-20260626"

base_dir = (
    Path(config.DATA_PATH)
    / config.INPUTS_FOLDER
    / REG_ID
)

json_path = (
    base_dir
    / "json"
    / f"{REG_ID}.json"
)


data = json.loads(
    json_path.read_text(
        encoding="utf-8"
    )
)


# =============================================================================
# OUTILS
# =============================================================================

def canonical_article(value):

    value = str(value or "").strip()

    if not value:
        return None

    if value.upper().startswith(
        "PREAMBLE:"
    ):
        return None

    match = re.fullmatch(
        r"0*(\d+)([A-Za-z]*)",
        value,
    )

    if not match:
        return None

    return (
        str(int(match.group(1)))
        + match.group(2).upper()
    )


def tokenize(value):

    return re.findall(
        r"[A-Za-z0-9]+",
        str(value or "").casefold(),
    )


def xml_parse_error(body):

    """
    Confluence storage est basé sur du XML/XHTML.
    On encapsule donc le fragment dans une racine XML
    et on effectue un parsing STRICT.
    """

    wrapped = (
        "<root>"
        + body
        + "</root>"
    )

    try:

        etree.fromstring(
            wrapped.encode(
                "utf-8"
            )
        )

        return None

    except Exception as exc:

        return str(exc)


# =============================================================================
# ARTICLES
# =============================================================================

articles = []


for doc in data:

    article_id = canonical_article(
        doc.get(
            "metadata",
            {}
        ).get(
            "Article_number"
        )
    )

    if article_id:

        articles.append(
            (
                article_id,
                doc,
            )
        )


print("=" * 120)
print("TEST 15a — INTEGRITE DU BODY CONFLUENCE")
print("=" * 120)

print(
    "Articles :",
    len(articles),
)


# =============================================================================
# AUDIT GLOBAL
# =============================================================================

all_chunks = []

bodies = {}

xml_invalid = []

chunks_with_lt = []

chunks_with_ampersand = []

chunks_with_markdown_heading = []

raw_ampersand_examples = []

raw_lt_examples = []

total_source_tokens = 0

total_published_tokens = 0


for article_id, doc in articles:

    chunks = chunking.chunk_document(
        doc
    )

    all_chunks.extend(
        chunks
    )


    # -------------------------------------------------------------------------
    # Appel de la VRAIE fonction Confluence
    # -------------------------------------------------------------------------

    body = confluencer._build_article_body(
        chunks
    )

    bodies[
        article_id
    ] = body


    # -------------------------------------------------------------------------
    # Parsing XML strict du body généré
    # -------------------------------------------------------------------------

    error = xml_parse_error(
        body
    )

    if error:

        xml_invalid.append(
            (
                article_id,
                error,
            )
        )


    # -------------------------------------------------------------------------
    # Comparaison volumétrique
    #
    # On applique le même clean_html_entities que _build_article_body,
    # mais sans les balises HTML générées.
    # -------------------------------------------------------------------------

    source_tokens = tokenize(
        doc.get(
            "text",
            ""
        )
    )

    published_plain = "\n\n".join(
        confluencer.clean_html_entities(
            chunk.get(
                "text",
                ""
            )
        )
        for chunk in chunks
    )

    published_tokens = tokenize(
        published_plain
    )


    total_source_tokens += len(
        source_tokens
    )

    total_published_tokens += len(
        published_tokens
    )


    # -------------------------------------------------------------------------
    # Inspection caractères dangereux
    # -------------------------------------------------------------------------

    for chunk in chunks:

        chunk_index = (
            chunk.get(
                "metadata",
                {}
            ).get(
                "chunk_index"
            )
        )

        raw = chunk.get(
            "text",
            ""
        )

        cleaned = (
            confluencer.clean_html_entities(
                raw
            )
        )


        if "<" in cleaned:

            chunks_with_lt.append(
                (
                    article_id,
                    chunk_index,
                )
            )

            if len(
                raw_lt_examples
            ) < 30:

                pos = cleaned.find(
                    "<"
                )

                raw_lt_examples.append(
                    (
                        article_id,
                        chunk_index,
                        cleaned[
                            max(
                                0,
                                pos - 100
                            ):
                            pos + 200
                        ],
                    )
                )


        if "&" in cleaned:

            chunks_with_ampersand.append(
                (
                    article_id,
                    chunk_index,
                )
            )

            if len(
                raw_ampersand_examples
            ) < 30:

                pos = cleaned.find(
                    "&"
                )

                raw_ampersand_examples.append(
                    (
                        article_id,
                        chunk_index,
                        cleaned[
                            max(
                                0,
                                pos - 100
                            ):
                            pos + 200
                        ],
                    )
                )


        if re.match(
            r"^#{1,6}\s+",
            raw.lstrip(),
        ):

            chunks_with_markdown_heading.append(
                (
                    article_id,
                    chunk_index,
                    raw.splitlines()[0],
                )
            )


# =============================================================================
# BILAN VOLUME / DUPLICATION
# =============================================================================

print()
print("=" * 120)
print("DUPLICATION DANS LE CONTENU DESTINE A CONFLUENCE")
print("=" * 120)

print(
    "Tokens articles source :",
    total_source_tokens,
)

print(
    "Tokens concaténés par le rendu Confluence :",
    total_published_tokens,
)

print(
    "Excédent :",
    (
        total_published_tokens
        - total_source_tokens
    ),
)


if total_source_tokens:

    print(
        "Survolume :",
        round(
            100
            * (
                total_published_tokens
                - total_source_tokens
            )
            / total_source_tokens,
            4,
        ),
        "%",
    )


# =============================================================================
# VALIDITE XML
# =============================================================================

print()
print("=" * 120)
print("VALIDITE XML DU STORAGE GENERE")
print("=" * 120)

print(
    "Articles dont le body échoue "
    "au parsing XML strict :",
    len(
        xml_invalid
    ),
)


for item in (
    xml_invalid[:50]
):

    print()
    print(
        "Article :",
        item[0],
    )

    print(
        "Erreur :",
        item[1],
    )


# =============================================================================
# CARACTERES POTENTIELLEMENT DANGEREUX
# =============================================================================

print()
print("=" * 120)
print("CARACTERES BRUTS DANS LES CHUNKS")
print("=" * 120)

print(
    "Chunks contenant '<' après clean_html_entities :",
    len(
        chunks_with_lt
    ),
)

print(
    "Articles concernés :",
    len(
        {
            article
            for article, _
            in chunks_with_lt
        }
    ),
)

print(
    "Chunks contenant '&' après clean_html_entities :",
    len(
        chunks_with_ampersand
    ),
)

print(
    "Articles concernés :",
    len(
        {
            article
            for article, _
            in chunks_with_ampersand
        }
    ),
)


print()
print("-" * 120)
print("EXEMPLES AVEC '<'")
print("-" * 120)


for item in raw_lt_examples:

    print()
    print(
        "Article",
        item[0],
        "chunk",
        item[1],
    )

    print(
        repr(
            item[2]
        )
    )


print()
print("-" * 120)
print("EXEMPLES AVEC '&'")
print("-" * 120)


for item in raw_ampersand_examples:

    print()
    print(
        "Article",
        item[0],
        "chunk",
        item[1],
    )

    print(
        repr(
            item[2]
        )
    )


# =============================================================================
# MARKDOWN DANS LE STORAGE
# =============================================================================

print()
print("=" * 120)
print("HEADINGS MARKDOWN INJECTES DANS <p>")
print("=" * 120)

print(
    "Chunks commençant par # / ## / ### ... :",
    len(
        chunks_with_markdown_heading
    ),
)

print(
    "Articles concernés :",
    len(
        {
            article
            for article, _, _
            in chunks_with_markdown_heading
        }
    ),
)


for item in (
    chunks_with_markdown_heading[:30]
):

    print(
        item
    )


# =============================================================================
# EXEMPLES BODY
# =============================================================================

print()
print("=" * 120)
print("EXEMPLES DE BODY CONFLUENCE")
print("=" * 120)


for article_id in [
    "1",
    "2",
    "4",
    "92A",
    "269A",
    "325W",
    "510",
]:

    body = bodies.get(
        article_id
    )

    if body is None:
        continue

    print()
    print("-" * 120)

    print(
        "ARTICLE",
        article_id,
    )

    print(
        "BODY length :",
        len(body),
    )

    print()

    print(
        body[:2000]
    )


# =============================================================================
# DUPLICATION EXPLICITE — ARTICLE 2
# =============================================================================

print()
print("=" * 120)
print("EXEMPLE EXPLICITE DE DUPLICATION")
print("=" * 120)


article_2_body = bodies.get(
    "2",
    "",
)


signature = (
    "3. For the purpose of ensuring compliance "
    "with the requirements concerning own funds "
    "and eligible liabilities"
)


print(
    "Signature Article 2 recherchée :",
    repr(
        signature
    ),
)

print(
    "Nombre d'occurrences dans body :",
    article_2_body.count(
        signature
    ),
)


# =============================================================================
# ORDRE ACTUEL
# =============================================================================

print()
print("=" * 120)
print("ORDRE DES CHUNKS — ARTEFACT ACTUEL")
print("=" * 120)


grouped = (
    confluencer._group_chunks_by_article(
        all_chunks
    )
)


order_errors = []


for article_id, chunks in (
    grouped.items()
):

    indexes = [
        chunk.get(
            "metadata",
            {}
        ).get(
            "chunk_index"
        )
        for chunk in chunks
    ]

    if indexes != list(
        range(
            len(indexes)
        )
    ):

        order_errors.append(
            (
                article_id,
                indexes,
            )
        )


print(
    "Articles avec ordre incorrect "
    "dans l'entrée actuelle :",
    len(
        order_errors
    ),
)


# =============================================================================
# TEST SYNTHETIQUE : _group_chunks_by_article TRIE-T-IL ?
# =============================================================================

print()
print("=" * 120)
print("ROBUSTESSE DU TRI — TEST SYNTHETIQUE")
print("=" * 120)


article_4_doc = next(
    doc
    for article_id, doc
    in articles
    if article_id == "4"
)

article_4_chunks = (
    chunking.chunk_document(
        article_4_doc
    )
)


reversed_chunks = list(
    reversed(
        article_4_chunks
    )
)


grouped_reversed = (
    confluencer._group_chunks_by_article(
        reversed_chunks
    )
)


result_indexes = [
    chunk.get(
        "metadata",
        {}
    ).get(
        "chunk_index"
    )
    for chunk
    in grouped_reversed[
        article_4_doc[
            "metadata"
        ][
            "Article_number"
        ]
    ]
]


print(
    "Premiers chunk_index après entrée inversée :",
    result_indexes[:20],
)

print(
    "Tri automatique effectué :",
    (
        result_indexes
        == sorted(
            result_indexes
        )
    ),
)

print()
print(
    "NOTE : si False, cela ne signifie pas "
    "que l'artefact actuel est mal ordonné. "
    "Cela signifie seulement que Confluence "
    "dépend de l'ordre physique du JSON."
)


# =============================================================================
# RESUME
# =============================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "Articles :",
    len(articles),
)

print(
    "Chunks :",
    len(all_chunks),
)

print(
    "Survolume tokens :",
    (
        total_published_tokens
        - total_source_tokens
    ),
)

print(
    "Bodies XML invalides :",
    len(
        xml_invalid
    ),
)

print(
    "Chunks avec '<' :",
    len(
        chunks_with_lt
    ),
)

print(
    "Chunks avec '&' :",
    len(
        chunks_with_ampersand
    ),
)

print(
    "Chunks avec heading Markdown :",
    len(
        chunks_with_markdown_heading
    ),
)

print(
    "Ordres incorrects actuels :",
    len(
        order_errors
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)