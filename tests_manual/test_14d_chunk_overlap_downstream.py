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


def tokenize(value):

    return re.findall(
        r"[A-Za-z0-9]+",
        str(value or "").casefold(),
    )


def longest_exact_overlap(
    left,
    right,
    maximum=500,
):

    left = str(left or "")
    right = str(right or "")

    maximum = min(
        maximum,
        len(left),
        len(right),
    )

    for size in range(
        maximum,
        0,
        -1,
    ):

        if (
            left[-size:]
            == right[:size]
        ):

            return size

    return 0


def longest_token_overlap(
    left,
    right,
    maximum=100,
):

    left = tokenize(left)
    right = tokenize(right)

    maximum = min(
        maximum,
        len(left),
        len(right),
    )

    for size in range(
        maximum,
        0,
        -1,
    ):

        if (
            left[-size:]
            == right[:size]
        ):

            return size

    return 0


# =====================================================================
# ARTICLES
# =====================================================================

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
print("TEST 14d — IMPACT AVAL DES OVERLAPS")
print("=" * 120)

print(
    "Articles :",
    len(articles),
)


# =====================================================================
# AUDIT
# =====================================================================

total_chunks = 0
total_boundaries = 0

boundaries_with_char_overlap = 0
boundaries_with_token_overlap = 0

total_exact_overlap_chars = 0
total_overlap_tokens = 0

articles_with_duplication = []

duplication_stats = []

examples = []


for article_id, doc in articles:

    source_text = doc.get(
        "text",
        ""
    )

    chunks = chunking.chunk_document(
        doc
    )

    total_chunks += len(
        chunks
    )


    source_tokens = tokenize(
        source_text
    )

    chunk_tokens = []


    for chunk in chunks:

        chunk_tokens.extend(
            tokenize(
                chunk.get(
                    "text",
                    ""
                )
            )
        )


    # -------------------------------------------------------------
    # Excédent lexical dans tous les chunks.
    #
    # Si le chunking conserve tous les tokens, tout excédent
    # correspond principalement à des tokens répétés par overlap.
    # -------------------------------------------------------------

    excess_tokens = (
        len(chunk_tokens)
        - len(source_tokens)
    )


    # -------------------------------------------------------------
    # Compteurs par token, pour distinguer duplication / perte
    # -------------------------------------------------------------

    source_counter = Counter(
        source_tokens
    )

    chunks_counter = Counter(
        chunk_tokens
    )


    missing_occurrences = sum(
        max(
            source_counter[token]
            - chunks_counter[token],
            0,
        )
        for token
        in source_counter
    )


    duplicated_occurrences = sum(
        max(
            chunks_counter[token]
            - source_counter[token],
            0,
        )
        for token
        in chunks_counter
    )


    # -------------------------------------------------------------
    # Frontières
    # -------------------------------------------------------------

    article_char_overlap = 0
    article_token_overlap = 0
    article_overlap_boundaries = 0


    for index, (
        left,
        right,
    ) in enumerate(
        zip(
            chunks,
            chunks[1:],
        )
    ):

        total_boundaries += 1

        left_text = left.get(
            "text",
            ""
        )

        right_text = right.get(
            "text",
            ""
        )


        char_overlap = (
            longest_exact_overlap(
                left_text,
                right_text,
            )
        )

        token_overlap = (
            longest_token_overlap(
                left_text,
                right_text,
            )
        )


        if char_overlap:

            boundaries_with_char_overlap += 1

            total_exact_overlap_chars += (
                char_overlap
            )


        if token_overlap:

            boundaries_with_token_overlap += 1

            total_overlap_tokens += (
                token_overlap
            )

            article_overlap_boundaries += 1
            article_token_overlap += (
                token_overlap
            )


        article_char_overlap += (
            char_overlap
        )


        if (
            token_overlap
            and len(examples) < 30
        ):

            examples.append(
                {
                    "article": article_id,
                    "boundary": (
                        f"{index}->{index + 1}"
                    ),
                    "char_overlap": (
                        char_overlap
                    ),
                    "token_overlap": (
                        token_overlap
                    ),
                    "left_end": (
                        left_text[-400:]
                    ),
                    "right_start": (
                        right_text[:400]
                    ),
                }
            )


    if (
        excess_tokens > 0
        or duplicated_occurrences > 0
    ):

        articles_with_duplication.append(
            article_id
        )


    duplication_stats.append(
        {
            "article": article_id,
            "chunks": len(chunks),
            "source_tokens": (
                len(source_tokens)
            ),
            "chunk_tokens": (
                len(chunk_tokens)
            ),
            "excess_tokens": (
                excess_tokens
            ),
            "duplicated_occurrences": (
                duplicated_occurrences
            ),
            "missing_occurrences": (
                missing_occurrences
            ),
            "overlap_boundaries": (
                article_overlap_boundaries
            ),
            "token_overlap_sum": (
                article_token_overlap
            ),
            "char_overlap_sum": (
                article_char_overlap
            ),
        }
    )


# =====================================================================
# GLOBAL
# =====================================================================

total_source_tokens = sum(
    item[
        "source_tokens"
    ]
    for item
    in duplication_stats
)

total_chunk_tokens = sum(
    item[
        "chunk_tokens"
    ]
    for item
    in duplication_stats
)

total_excess_tokens = sum(
    item[
        "excess_tokens"
    ]
    for item
    in duplication_stats
)

total_duplicate_occurrences = sum(
    item[
        "duplicated_occurrences"
    ]
    for item
    in duplication_stats
)

total_missing_occurrences = sum(
    item[
        "missing_occurrences"
    ]
    for item
    in duplication_stats
)


print()
print("=" * 120)
print("BILAN GLOBAL")
print("=" * 120)

print(
    "Chunks :",
    total_chunks,
)

print(
    "Frontières :",
    total_boundaries,
)

print(
    "Frontières avec overlap caractère exact :",
    boundaries_with_char_overlap,
)

print(
    "Frontières avec overlap tokenisé :",
    boundaries_with_token_overlap,
)

print(
    "Somme overlaps caractères :",
    total_exact_overlap_chars,
)

print(
    "Somme overlaps tokens :",
    total_overlap_tokens,
)


print()
print(
    "Tokens source :",
    total_source_tokens,
)

print(
    "Tokens cumulés dans chunks :",
    total_chunk_tokens,
)

print(
    "Excédent brut tokens chunks-source :",
    total_excess_tokens,
)

print(
    "Occurrences token dupliquées :",
    total_duplicate_occurrences,
)

print(
    "Occurrences token manquantes :",
    total_missing_occurrences,
)

print(
    "Articles avec duplication lexicale :",
    len(
        set(
            articles_with_duplication
        )
    ),
)


if total_source_tokens:

    print(
        "Survolume lexical dû aux chunks :",
        round(
            100
            * total_excess_tokens
            / total_source_tokens,
            4,
        ),
        "%",
    )


# =====================================================================
# TOP DUPLICATIONS
# =====================================================================

ranking = sorted(
    duplication_stats,
    key=lambda item: (
        item[
            "duplicated_occurrences"
        ],
        item[
            "chunks"
        ],
    ),
    reverse=True,
)


print()
print("=" * 120)
print("TOP ARTICLES — DUPLICATION")
print("=" * 120)


for item in ranking[:30]:

    print(
        f"Article {item['article']:<6}",
        f"chunks={item['chunks']:<3}",
        f"source_tokens={item['source_tokens']:<6}",
        f"chunk_tokens={item['chunk_tokens']:<6}",
        f"dup={item['duplicated_occurrences']:<5}",
        f"missing={item['missing_occurrences']:<3}",
        f"boundaries_overlap={item['overlap_boundaries']}",
    )


# =====================================================================
# EXEMPLES D'OVERLAP
# =====================================================================

print()
print("=" * 120)
print("EXEMPLES D'OVERLAP REEL")
print("=" * 120)


for item in examples:

    print()
    print("-" * 120)

    print(
        "Article :",
        item[
            "article"
        ],
    )

    print(
        "Frontière :",
        item[
            "boundary"
        ],
    )

    print(
        "Overlap caractères :",
        item[
            "char_overlap"
        ],
    )

    print(
        "Overlap tokens :",
        item[
            "token_overlap"
        ],
    )

    print()

    print(
        "FIN LEFT :"
    )

    print(
        repr(
            item[
                "left_end"
            ]
        )
    )

    print()

    print(
        "DEBUT RIGHT :"
    )

    print(
        repr(
            item[
                "right_start"
            ]
        )
    )


# =====================================================================
# SIMULATION DU COMPORTEMENT CONFLUENCE
#
# _build_article_body() met chaque chunk complet dans un <p>.
# On mesure donc ici ce que contient la séquence de chunks avant HTML.
# =====================================================================

print()
print("=" * 120)
print("SIMULATION CONCATENATION AVAL")
print("=" * 120)


sample_articles = [
    "4",
    "92A",
    "114",
    "269A",
    "325W",
    "510",
]


for article_id in sample_articles:

    found = next(
        (
            doc
            for aid, doc
            in articles
            if aid == article_id
        ),
        None,
    )

    if found is None:
        continue


    chunks = chunking.chunk_document(
        found
    )

    concatenated = "\n\n".join(
        chunk.get(
            "text",
            ""
        )
        for chunk in chunks
    )


    source_token_count = len(
        tokenize(
            found.get(
                "text",
                ""
            )
        )
    )

    concat_token_count = len(
        tokenize(
            concatenated
        )
    )


    print()
    print(
        "Article",
        article_id,
    )

    print(
        "Chunks :",
        len(chunks),
    )

    print(
        "Tokens source :",
        source_token_count,
    )

    print(
        "Tokens concaténés :",
        concat_token_count,
    )

    print(
        "Excédent :",
        (
            concat_token_count
            - source_token_count
        ),
    )


# =====================================================================
# ORDRE
# =====================================================================

print()
print("=" * 120)
print("ORDRE DES CHUNKS")
print("=" * 120)

order_errors = []


for article_id, doc in articles:

    chunks = chunking.chunk_document(
        doc
    )

    indexes = [
        chunk.get(
            "metadata",
            {}
        ).get(
            "chunk_index"
        )
        for chunk in chunks
    ]

    expected = list(
        range(
            len(chunks)
        )
    )

    if indexes != expected:

        order_errors.append(
            (
                article_id,
                indexes,
            )
        )


print(
    "Articles avec ordre chunk_index incorrect :",
    len(
        order_errors
    ),
)


# =====================================================================
# RESUME
# =====================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "Articles avec duplication :",
    len(
        set(
            articles_with_duplication
        )
    ),
)

print(
    "Occurrences dupliquées :",
    total_duplicate_occurrences,
)

print(
    "Occurrences manquantes :",
    total_missing_occurrences,
)

print(
    "Ordres incorrects :",
    len(
        order_errors
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)