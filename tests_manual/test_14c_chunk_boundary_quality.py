from pathlib import Path
import sys
import json
import re
import statistics
from collections import Counter


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.chunking as chunking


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


def normalize(value):

    return re.sub(
        r"\s+",
        " ",
        str(value or ""),
    ).strip()


def tokens(value):

    return re.findall(
        r"[A-Za-z0-9]+",
        str(value or "").casefold(),
    )


def longest_token_overlap(
    left,
    right,
    maximum=100,
):

    left_tokens = tokens(left)
    right_tokens = tokens(right)

    maximum = min(
        maximum,
        len(left_tokens),
        len(right_tokens),
    )

    for size in range(
        maximum,
        0,
        -1,
    ):

        if (
            left_tokens[-size:]
            == right_tokens[:size]
        ):
            return size

    return 0


def looks_like_sentence_end(text):

    value = str(text or "").rstrip()

    if not value:
        return False

    return value.endswith(
        (
            ".",
            ";",
            ":",
            "?",
            "!",
        )
    )


def starts_lowercase(text):

    value = normalize(text)

    for char in value:

        if char.isalpha():

            return char.islower()

    return False


def starts_enumeration(text):

    value = normalize(text)

    patterns = [
        r"^\([a-z]+\)",
        r"^\([ivxlcdm]+\)",
        r"^\d+\.",
        r"^[a-z]\)",
        r"^—",
        r"^-",
    ]

    return any(
        re.match(
            pattern,
            value,
            flags=re.IGNORECASE,
        )
        for pattern in patterns
    )


# =====================================================================
# ARTICLES + CHUNKS
# =====================================================================

articles = []

chunks_by_article = {}


for doc in data:

    metadata = doc.get(
        "metadata",
        {}
    )

    article_id = canonical_article(
        metadata.get(
            "Article_number"
        )
    )

    if not article_id:
        continue

    articles.append(
        (
            article_id,
            doc,
        )
    )

    chunks_by_article[
        article_id
    ] = chunking.chunk_document(
        doc
    )


# =====================================================================
# CONFIG SPLITTER
# =====================================================================

print("=" * 120)
print("TEST 14c — QUALITE DES FRONTIERES DE CHUNKS")
print("=" * 120)

print(
    "Articles :",
    len(articles),
)

print(
    "Chunks :",
    sum(
        len(chunks)
        for chunks
        in chunks_by_article.values()
    ),
)

print(
    "chunk_size :",
    config.CHUNK_DICT[
        "chunk_size"
    ],
)

print(
    "chunk_overlap :",
    config.CHUNK_DICT[
        "chunk_overlap"
    ],
)


# =====================================================================
# CHUNKS COURTS
# =====================================================================

tiny_chunks = []

title_only_chunks = []

where_only_chunks = []


for article_id, doc in articles:

    article_title = str(
        doc.get(
            "metadata",
            {}
        ).get(
            "Article_Title",
            ""
        )
    )

    chunks = chunks_by_article[
        article_id
    ]


    for i, chunk in enumerate(chunks):

        text = chunk.get(
            "text",
            ""
        )

        clean = normalize(text)

        if len(text) < 50:

            tiny_chunks.append(
                (
                    article_id,
                    i,
                    len(text),
                    text,
                )
            )


        if clean.casefold() in {
            "where:",
            "where",
        }:

            where_only_chunks.append(
                (
                    article_id,
                    i,
                    text,
                )
            )


        # Chunk contenant uniquement le heading Markdown
        # de l'article, sans corps normatif significatif.
        stripped_heading = re.sub(
            r"^#+\s*",
            "",
            clean,
        )

        if (
            article_title
            and stripped_heading.casefold()
            == article_title.casefold()
        ):

            title_only_chunks.append(
                (
                    article_id,
                    i,
                    text,
                )
            )


print()
print("=" * 120)
print("CHUNKS COURTS / ORPHELINS")
print("=" * 120)

print(
    "Chunks < 50 caractères :",
    len(tiny_chunks),
)

print(
    "Chunks uniquement 'where:' :",
    len(where_only_chunks),
)

print(
    "Chunks uniquement titre article :",
    len(title_only_chunks),
)


# =====================================================================
# CONTEXTE AUTOUR DES TINY CHUNKS
# =====================================================================

print()
print("=" * 120)
print("CONTEXTE DES CHUNKS < 50 CARACTERES")
print("=" * 120)


for (
    article_id,
    index,
    size,
    text,
) in tiny_chunks:

    chunks = chunks_by_article[
        article_id
    ]

    print()
    print("-" * 120)

    print(
        "ARTICLE :",
        article_id,
    )

    print(
        "CHUNK :",
        index,
        "/",
        len(chunks) - 1,
    )

    print(
        "TAILLE :",
        size,
    )

    print(
        "TEXTE :",
        repr(text),
    )


    if index > 0:

        previous = chunks[
            index - 1
        ].get(
            "text",
            ""
        )

        print()
        print(
            "FIN CHUNK PRECEDENT :"
        )

        print(
            repr(
                previous[-500:]
            )
        )


    if index + 1 < len(chunks):

        following = chunks[
            index + 1
        ].get(
            "text",
            ""
        )

        print()
        print(
            "DEBUT CHUNK SUIVANT :"
        )

        print(
            repr(
                following[:500]
            )
        )


# =====================================================================
# FRONTIERES
# =====================================================================

boundary_total = 0

zero_overlap_total = 0

zero_overlap_mid_sentence = 0

zero_overlap_next_lowercase = 0

zero_overlap_enumeration = 0

examples_mid_sentence = []

examples_lowercase = []

overlaps = []


for article_id, chunks in (
    chunks_by_article.items()
):

    for index in range(
        len(chunks) - 1
    ):

        left = chunks[
            index
        ].get(
            "text",
            ""
        )

        right = chunks[
            index + 1
        ].get(
            "text",
            ""
        )


        overlap = longest_token_overlap(
            left,
            right,
        )

        overlaps.append(
            overlap
        )

        boundary_total += 1


        if overlap != 0:
            continue


        zero_overlap_total += 1


        if not looks_like_sentence_end(
            left
        ):

            zero_overlap_mid_sentence += 1

            if (
                len(
                    examples_mid_sentence
                )
                < 40
            ):

                examples_mid_sentence.append(
                    (
                        article_id,
                        index,
                        left[-300:],
                        right[:300],
                    )
                )


        if starts_lowercase(
            right
        ):

            zero_overlap_next_lowercase += 1

            if (
                len(
                    examples_lowercase
                )
                < 40
            ):

                examples_lowercase.append(
                    (
                        article_id,
                        index,
                        left[-300:],
                        right[:300],
                    )
                )


        if starts_enumeration(
            right
        ):

            zero_overlap_enumeration += 1


print()
print("=" * 120)
print("ANALYSE DES FRONTIERES")
print("=" * 120)

print(
    "Frontières totales :",
    boundary_total,
)

print(
    "Frontières sans overlap tokenisé :",
    zero_overlap_total,
)

print(
    "Sans overlap + chunk précédent "
    "ne finit pas par ponctuation forte :",
    zero_overlap_mid_sentence,
)

print(
    "Sans overlap + chunk suivant "
    "commence en minuscule :",
    zero_overlap_next_lowercase,
)

print(
    "Sans overlap + chunk suivant "
    "commence par énumération :",
    zero_overlap_enumeration,
)


# =====================================================================
# EXEMPLES DE COUPURES POTENTIELLES
# =====================================================================

print()
print("=" * 120)
print("EXEMPLES — FRONTIERES SANS OVERLAP / FIN NON PONCTUEE")
print("=" * 120)


for (
    article_id,
    index,
    left,
    right,
) in examples_mid_sentence:

    print()
    print("-" * 120)

    print(
        "Article",
        article_id,
        "frontière",
        index,
        "->",
        index + 1,
    )

    print()
    print(
        "LEFT :",
        repr(left),
    )

    print()
    print(
        "RIGHT:",
        repr(right),
    )


print()
print("=" * 120)
print("EXEMPLES — CHUNK SUIVANT COMMENCE EN MINUSCULE")
print("=" * 120)


for (
    article_id,
    index,
    left,
    right,
) in examples_lowercase:

    print()
    print("-" * 120)

    print(
        "Article",
        article_id,
        "frontière",
        index,
        "->",
        index + 1,
    )

    print()
    print(
        "LEFT :",
        repr(left),
    )

    print()
    print(
        "RIGHT:",
        repr(right),
    )


# =====================================================================
# PRESENCE DU TITRE DANS LE TEXTE DES CHUNKS
# =====================================================================

chunks_total = 0

chunks_with_article_title_text = 0

chunks_without_article_title_text = 0


for article_id, doc in articles:

    title = normalize(
        doc.get(
            "metadata",
            {}
        ).get(
            "Article_Title",
            ""
        )
    )

    chunks = chunks_by_article[
        article_id
    ]


    for chunk in chunks:

        chunks_total += 1

        text = normalize(
            chunk.get(
                "text",
                ""
            )
        )

        if (
            title
            and title.casefold()
            in text.casefold()
        ):

            chunks_with_article_title_text += 1

        else:

            chunks_without_article_title_text += 1


print()
print("=" * 120)
print("IDENTITE ARTICLE DANS LE TEXTE DU CHUNK")
print("=" * 120)

print(
    "Chunks totaux :",
    chunks_total,
)

print(
    "Chunks contenant Article_Title "
    "dans leur texte :",
    chunks_with_article_title_text,
)

print(
    "Chunks sans Article_Title "
    "dans leur texte :",
    chunks_without_article_title_text,
)

print()
print(
    "IMPORTANT : les metadata sont conservées ; "
    "ce compteur ne devient un risque que si "
    "l'embedding/retrieval n'utilise que chunk['text']."
)


# =====================================================================
# ARTICLE 4 — CAS EXTREME
# =====================================================================

print()
print("=" * 120)
print("ARTICLE 4 — CAS EXTREME 88 CHUNKS")
print("=" * 120)


article_4_chunks = chunks_by_article.get(
    "4",
    []
)


print(
    "Nombre chunks :",
    len(article_4_chunks),
)


for i, chunk in enumerate(
    article_4_chunks[:15]
):

    print()
    print(
        "Chunk",
        i,
        "taille",
        len(
            chunk.get(
                "text",
                ""
            )
        ),
    )

    print(
        repr(
            chunk.get(
                "text",
                ""
            )[:400]
        )
    )


# =====================================================================
# RESUME
# =====================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "Tiny chunks :",
    len(tiny_chunks),
)

print(
    "Where-only chunks :",
    len(where_only_chunks),
)

print(
    "Title-only chunks :",
    len(title_only_chunks),
)

print(
    "Frontières sans overlap :",
    zero_overlap_total,
)

print(
    "Coupures potentielles milieu de phrase :",
    zero_overlap_mid_sentence,
)

print(
    "Chunks sans titre article dans texte :",
    chunks_without_article_title_text,
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)