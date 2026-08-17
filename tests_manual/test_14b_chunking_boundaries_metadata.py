from pathlib import Path
import sys
import json
import math
import re
import statistics
from collections import Counter, defaultdict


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

    # Le préambule synthétique n'est PAS un article.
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


def values_equal(left, right):

    """
    Egalité robuste pour metadata.

    NaN != NaN en Python :
    on les considère ici équivalents puisque
    chunk_document ne transforme pas la valeur.
    """

    try:

        if (
            isinstance(left, float)
            and math.isnan(left)
            and isinstance(right, float)
            and math.isnan(right)
        ):

            return True

    except TypeError:
        pass

    return left == right


def longest_token_overlap(
    left,
    right,
    maximum=100,
):

    left_tokens = tokenize(
        left
    )

    right_tokens = tokenize(
        right
    )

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


# =====================================================================
# CLASSIFICATION SOURCE
# =====================================================================

article_docs = []

other_docs = []


for index, doc in enumerate(data):

    metadata = doc.get(
        "metadata",
        {}
    )

    article_id = canonical_article(
        metadata.get(
            "Article_number"
        )
    )

    if article_id:

        article_docs.append(
            (
                index,
                article_id,
                doc,
            )
        )

    else:

        other_docs.append(
            (
                index,
                doc,
            )
        )


print("=" * 120)
print("TEST 14b — METADATA ET FRONTIERES DU CHUNKING")
print("=" * 120)

print(
    "Objets JSON :",
    len(data),
)

print(
    "Vrais articles :",
    len(article_docs),
)

print(
    "Objets non article :",
    len(other_docs),
)


for index, doc in other_docs:

    print()
    print(
        "NON ARTICLE",
        index,
    )

    print(
        "Article_number :",
        doc.get(
            "metadata",
            {}
        ).get(
            "Article_number"
        ),
    )

    print(
        "text length :",
        len(
            doc.get(
                "text",
                ""
            )
        ),
    )


# =====================================================================
# CHUNKING
# =====================================================================

chunks_by_article = {}

all_chunks = []

metadata_mismatches_raw = []

metadata_mismatches_robust = []

token_overlaps = []

zero_token_overlap = []

chunk_lengths = []


for _, article_id, doc in article_docs:

    chunks = chunking.chunk_document(
        doc
    )

    chunks_by_article[
        article_id
    ] = chunks

    all_chunks.extend(
        chunks
    )

    source_metadata = doc.get(
        "metadata",
        {}
    )


    for chunk in chunks:

        chunk_lengths.append(
            len(
                chunk.get(
                    "text",
                    ""
                )
            )
        )

        chunk_metadata = chunk.get(
            "metadata",
            {}
        )


        for key, source_value in (
            source_metadata.items()
        ):

            chunk_value = (
                chunk_metadata.get(
                    key
                )
            )


            # Comparaison Python brute
            if (
                source_value
                != chunk_value
            ):

                metadata_mismatches_raw.append(
                    {
                        "article": article_id,
                        "chunk_index": (
                            chunk_metadata.get(
                                "chunk_index"
                            )
                        ),
                        "key": key,
                        "source_value": (
                            source_value
                        ),
                        "chunk_value": (
                            chunk_value
                        ),
                        "source_type": (
                            type(
                                source_value
                            ).__name__
                        ),
                        "chunk_type": (
                            type(
                                chunk_value
                            ).__name__
                        ),
                    }
                )


            # Comparaison robuste
            if not values_equal(
                source_value,
                chunk_value,
            ):

                metadata_mismatches_robust.append(
                    {
                        "article": article_id,
                        "chunk_index": (
                            chunk_metadata.get(
                                "chunk_index"
                            )
                        ),
                        "key": key,
                        "source_value": (
                            source_value
                        ),
                        "chunk_value": (
                            chunk_value
                        ),
                    }
                )


    # -----------------------------------------------------------------
    # OVERLAP TOKENISE
    # -----------------------------------------------------------------

    for left, right in zip(
        chunks,
        chunks[1:],
    ):

        overlap = longest_token_overlap(
            left.get(
                "text",
                ""
            ),
            right.get(
                "text",
                ""
            ),
            maximum=100,
        )

        token_overlaps.append(
            overlap
        )

        if overlap == 0:

            zero_token_overlap.append(
                article_id
            )


# =====================================================================
# METADATA
# =====================================================================

print()
print("=" * 120)
print("METADATA")
print("=" * 120)

print(
    "Chunks :",
    len(all_chunks),
)

print(
    "Mismatches comparaison Python brute :",
    len(
        metadata_mismatches_raw
    ),
)

print(
    "Mismatches après égalité robuste :",
    len(
        metadata_mismatches_robust
    ),
)


print()
print(
    "Premiers mismatches bruts :"
)


for item in (
    metadata_mismatches_raw[:30]
):

    print()
    print(item)


if metadata_mismatches_raw:

    keys = Counter(
        item["key"]
        for item
        in metadata_mismatches_raw
    )

    print()
    print(
        "Mismatches par clé :"
    )

    for key, count in (
        keys.most_common()
    ):

        print(
            key,
            count,
        )


# =====================================================================
# OVERLAP TOKENISE
# =====================================================================

print()
print("=" * 120)
print("OVERLAP TOKENISE")
print("=" * 120)

print(
    "Paires adjacentes :",
    len(
        token_overlaps
    ),
)


if token_overlaps:

    print(
        "Overlap tokens min :",
        min(
            token_overlaps
        ),
    )

    print(
        "Overlap tokens max :",
        max(
            token_overlaps
        ),
    )

    print(
        "Overlap tokens moyen :",
        round(
            statistics.mean(
                token_overlaps
            ),
            2,
        ),
    )

    print(
        "Overlap tokens médian :",
        statistics.median(
            token_overlaps
        ),
    )

    print(
        "Paires sans aucun token commun "
        "suffixe/préfixe :",
        sum(
            1
            for value
            in token_overlaps
            if value == 0
        ),
    )

    print(
        "Articles concernés :",
        len(
            set(
                zero_token_overlap
            )
        ),
    )


distribution = Counter(
    token_overlaps
)


print()
print(
    "Distribution overlap 0..20 tokens :"
)


for value in range(
    0,
    21,
):

    if distribution[
        value
    ]:

        print(
            f"{value:>2} token(s) :",
            distribution[
                value
            ],
        )


# =====================================================================
# COUVERTURE DES TOKENS
#
# Ce contrôle ne demande PAS qu'un n-gram traverse une frontière.
# Il vérifie seulement qu'aucun vocabulaire/token source
# ne disparaît complètement du résultat chunké.
# =====================================================================

articles_with_missing_token_counts = []

missing_token_details = []


for _, article_id, doc in article_docs:

    source_counter = Counter(
        tokenize(
            doc.get(
                "text",
                ""
            )
        )
    )

    chunks_counter = Counter()


    for chunk in chunks_by_article[
        article_id
    ]:

        chunks_counter.update(
            tokenize(
                chunk.get(
                    "text",
                    ""
                )
            )
        )


    missing = {}


    for token, count in (
        source_counter.items()
    ):

        # L'overlap peut augmenter le nombre
        # d'occurrences dans les chunks.
        if (
            chunks_counter[
                token
            ]
            < count
        ):

            missing[
                token
            ] = (
                count,
                chunks_counter[
                    token
                ],
            )


    if missing:

        articles_with_missing_token_counts.append(
            article_id
        )

        missing_token_details.append(
            (
                article_id,
                list(
                    missing.items()
                )[:20],
            )
        )


print()
print("=" * 120)
print("COUVERTURE TOKEN")
print("=" * 120)

print(
    "Articles pour lesquels le total "
    "d'au moins un token source diminue :",
    len(
        articles_with_missing_token_counts
    ),
)


for item in (
    missing_token_details[:20]
):

    print(item)


# =====================================================================
# FRONTIERES DE CONTEXTE
#
# On compte les bigrammes/trigrammes/12-grammes source
# qui ne se retrouvent jamais dans un chunk.
#
# Ce n'est PAS une perte de texte :
# c'est une mesure de fragmentation inter-chunks.
# =====================================================================

def missing_ngram_count(
    source_text,
    chunks,
    n,
):

    source_tokens = tokenize(
        source_text
    )

    if len(
        source_tokens
    ) < n:

        return 0, 0


    chunk_ngrams = set()


    for chunk in chunks:

        values = tokenize(
            chunk.get(
                "text",
                ""
            )
        )

        for i in range(
            len(values) - n + 1
        ):

            chunk_ngrams.add(
                tuple(
                    values[
                        i:i + n
                    ]
                )
            )


    total = 0
    missing = 0


    for i in range(
        len(source_tokens) - n + 1
    ):

        total += 1

        value = tuple(
            source_tokens[
                i:i + n
            ]
        )

        if value not in chunk_ngrams:

            missing += 1


    return total, missing


ngram_stats = {
    2: [0, 0],
    5: [0, 0],
    12: [0, 0],
}

articles_with_missing_ngram = {
    2: set(),
    5: set(),
    12: set(),
}


for _, article_id, doc in article_docs:

    chunks = chunks_by_article[
        article_id
    ]

    for n in (
        2,
        5,
        12,
    ):

        total, missing = (
            missing_ngram_count(
                doc.get(
                    "text",
                    ""
                ),
                chunks,
                n,
            )
        )

        ngram_stats[n][0] += total
        ngram_stats[n][1] += missing

        if missing:

            articles_with_missing_ngram[
                n
            ].add(
                article_id
            )


print()
print("=" * 120)
print("FRAGMENTATION AUX FRONTIERES")
print("=" * 120)


for n in (
    2,
    5,
    12,
):

    total, missing = (
        ngram_stats[n]
    )

    print()
    print(
        f"{n}-grammes source :",
        total,
    )

    print(
        f"{n}-grammes non présents "
        "intégralement dans un chunk :",
        missing,
    )

    print(
        "Articles concernés :",
        len(
            articles_with_missing_ngram[
                n
            ]
        ),
    )


# =====================================================================
# ARTICLES LES PLUS FRAGMENTES
# =====================================================================

ranking = sorted(
    (
        (
            article_id,
            len(chunks),
            sum(
                len(
                    chunk.get(
                        "text",
                        ""
                    )
                )
                for chunk
                in chunks
            ),
        )
        for article_id, chunks
        in chunks_by_article.items()
    ),
    key=lambda item: (
        item[1],
        item[2],
    ),
    reverse=True,
)


print()
print("=" * 120)
print("TOP ARTICLES PAR NOMBRE DE CHUNKS")
print("=" * 120)


for (
    article_id,
    chunk_count,
    total_chunk_chars,
) in ranking[:20]:

    source_doc = next(
        doc
        for _, aid, doc
        in article_docs
        if aid == article_id
    )

    print(
        f"Article {article_id:<6}",
        f"chunks={chunk_count:<4}",
        f"source_chars={len(source_doc.get('text', '')):<8}",
        f"chunk_chars_total={total_chunk_chars}",
    )


# =====================================================================
# PETITS CHUNKS
# =====================================================================

tiny_chunks = []


for article_id, chunks in (
    chunks_by_article.items()
):

    for chunk in chunks:

        size = len(
            chunk.get(
                "text",
                ""
            )
        )

        if size < 50:

            tiny_chunks.append(
                (
                    article_id,
                    chunk.get(
                        "metadata",
                        {}
                    ).get(
                        "chunk_index"
                    ),
                    size,
                    chunk.get(
                        "text",
                        "",
                    ),
                )
            )


print()
print("=" * 120)
print("CHUNKS < 50 CARACTERES")
print("=" * 120)

print(
    "Nombre :",
    len(
        tiny_chunks
    ),
)


for item in tiny_chunks[:50]:

    print()
    print(
        "Article :",
        item[0],
        "chunk :",
        item[1],
        "taille :",
        item[2],
    )

    print(
        repr(
            item[3]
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
    "Vrais articles :",
    len(
        article_docs
    ),
)

print(
    "Chunks :",
    len(
        all_chunks
    ),
)

print(
    "Metadata mismatch robuste :",
    len(
        metadata_mismatches_robust
    ),
)

print(
    "Articles avec déficit de tokens :",
    len(
        articles_with_missing_token_counts
    ),
)

print(
    "Paires sans overlap tokenisé :",
    sum(
        1
        for value
        in token_overlaps
        if value == 0
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)