from pathlib import Path
import sys
import json
import re
import statistics
import types
from collections import Counter, defaultdict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config


# =============================================================================
# IMPORT DU MODULE CHUNKING
#
# Baseline :
#     modules.chunking importe historiquement :
#         from langchain.text_splitter import RecursiveCharacterTextSplitter
#
# Le requirements actuel fournit langchain-text-splitters.
#
# On tente d'abord l'import baseline.
# Si celui-ci échoue uniquement à cause de ce chemin historique,
# on crée un shim LOCAL AU HARNAIS.
#
# Aucun fichier EKB_rpc n'est modifié.
# =============================================================================

IMPORT_MODE = "BASELINE"


try:

    import modules.chunking as chunking

except ModuleNotFoundError as exc:

    print("=" * 120)
    print("IMPORT BASELINE CHUNKING EN ECHEC")
    print("=" * 120)

    print(
        "Exception :",
        repr(exc),
    )

    print()
    print(
        "Tentative d'adaptation LOCALE AU TEST "
        "avec langchain_text_splitters..."
    )

    from langchain_text_splitters import (
        RecursiveCharacterTextSplitter,
    )

    fake_langchain = types.ModuleType(
        "langchain"
    )

    fake_text_splitter = types.ModuleType(
        "langchain.text_splitter"
    )

    fake_text_splitter.RecursiveCharacterTextSplitter = (
        RecursiveCharacterTextSplitter
    )

    sys.modules[
        "langchain"
    ] = fake_langchain

    sys.modules[
        "langchain.text_splitter"
    ] = fake_text_splitter

    import modules.chunking as chunking

    IMPORT_MODE = "HARNESS_SHIM"


# =============================================================================
# CONFIGURATION
# =============================================================================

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


CHUNK_SIZE = config.CHUNK_DICT[
    "chunk_size"
]

CHUNK_OVERLAP = config.CHUNK_DICT[
    "chunk_overlap"
]


# =============================================================================
# ARTICLES JURIDIQUEMENT STALE CONFIRMES PAR T12h
# =============================================================================

STALE_ARTICLES = {
    "99",
    "100",
    "101",
    "165",
    "186",
    "187",
    "188",
    "240",
    "241",

    *{
        str(i)
        for i in range(
            362,
            378,
        )
    },

    *{
        str(i)
        for i in range(
            404,
            411,
        )
    },
}


PARTIAL_CONTAMINATION_SIGNATURES = {

    "92A": [
        "Article 45d(4) or 45h(2)",
    ],

    "510": [
        "By 28 June 2025",
        "point (a) of Article 428v",
    ],
}


# =============================================================================
# OUTILS
# =============================================================================

def canonical_article(value):

    value = str(
        value or ""
    ).strip()

    if not value:
        return None

    match = re.fullmatch(
        r"0*(\d+)([A-Za-z]*)",
        value,
    )

    if not match:
        return value.upper()

    return (
        str(
            int(
                match.group(1)
            )
        )
        + match.group(2).upper()
    )


def normalize_text(value):

    return re.sub(
        r"\s+",
        " ",
        str(value or ""),
    ).strip()


def tokenise(value):

    return re.findall(
        r"[A-Za-z0-9]+",
        normalize_text(
            value
        ).casefold(),
    )


def longest_suffix_prefix(
    left,
    right,
    maximum=400,
):

    """
    Longueur du plus grand suffixe de left
    identique au préfixe de right.

    Mesure empirique du recouvrement réellement
    produit par le splitter.
    """

    left = str(left)
    right = str(right)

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


def source_windows(
    text,
    size=12,
):

    """
    Fenêtres lexicales assez petites pour être
    normalement protégées par overlap=200 caractères.
    """

    values = tokenise(
        text
    )

    if len(values) < size:
        return []

    return [
        tuple(
            values[
                i:i + size
            ]
        )
        for i in range(
            0,
            len(values) - size + 1,
            size,
        )
    ]


# =============================================================================
# LOAD
# =============================================================================

data = json.loads(
    json_path.read_text(
        encoding="utf-8"
    )
)


print("=" * 120)
print("AUDIT STAGE 4 — INTEGRITE DU CHUNKING")
print("=" * 120)

print(
    "JSON :",
    json_path,
)

print(
    "Import chunking :",
    IMPORT_MODE,
)

print(
    "CHUNK_SIZE :",
    CHUNK_SIZE,
)

print(
    "CHUNK_OVERLAP :",
    CHUNK_OVERLAP,
)


# =============================================================================
# INVENTAIRE SOURCE
# =============================================================================

article_docs = []

non_article_docs = []


for index, doc in enumerate(
    data
):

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

        non_article_docs.append(
            (
                index,
                doc,
            )
        )


print()
print("=" * 120)
print("SOURCE JSON")
print("=" * 120)

print(
    "Objets JSON totaux :",
    len(data),
)

print(
    "Objets article :",
    len(article_docs),
)

print(
    "Objets non-article :",
    len(non_article_docs),
)


for index, doc in non_article_docs:

    print()
    print(
        "Non-article index",
        index,
    )

    print(
        "metadata =",
        doc.get(
            "metadata",
            {}
        ),
    )

    print(
        "text_length =",
        len(
            doc.get(
                "text",
                ""
            )
        ),
    )


# =============================================================================
# CHUNKING
# =============================================================================

all_chunks = []

chunks_by_article = defaultdict(
    list
)

zero_chunk_articles = []

metadata_errors = []

text_length_errors = []

chunk_size_errors = []

chunk_index_errors = []

source_mutations = []

substring_errors = []

coverage_errors = []

overlaps = []

articles_with_zero_overlap = set()


for source_index, article_id, doc in article_docs:

    original_metadata = dict(
        doc.get(
            "metadata",
            {}
        )
    )

    original_text = doc.get(
        "text",
        ""
    )


    chunks = chunking.chunk_document(
        doc
    )


    if not chunks:

        zero_chunk_articles.append(
            article_id
        )

        continue


    chunks_by_article[
        article_id
    ].extend(
        chunks
    )

    all_chunks.extend(
        chunks
    )


    # -----------------------------------------------------------------
    # Vérifier qu'on n'a pas muté l'article source
    # -----------------------------------------------------------------

    if (
        doc.get(
            "metadata",
            {}
        )
        != original_metadata
    ):

        source_mutations.append(
            article_id
        )


    # -----------------------------------------------------------------
    # Vérifications chunk par chunk
    # -----------------------------------------------------------------

    actual_indexes = []


    for position, chunk in enumerate(
        chunks
    ):

        chunk_text = chunk.get(
            "text",
            ""
        )

        chunk_metadata = chunk.get(
            "metadata",
            {}
        )

        actual_indexes.append(
            chunk_metadata.get(
                "chunk_index"
            )
        )


        # text_length exact
        if (
            chunk.get(
                "text_length"
            )
            != len(
                chunk_text
            )
        ):

            text_length_errors.append(
                (
                    article_id,
                    position,
                )
            )


        # taille maximale
        if (
            len(
                chunk_text
            )
            > CHUNK_SIZE
        ):

            chunk_size_errors.append(
                (
                    article_id,
                    position,
                    len(
                        chunk_text
                    ),
                )
            )


        # héritage metadata
        for key, value in (
            original_metadata.items()
        ):

            if (
                chunk_metadata.get(
                    key
                )
                != value
            ):

                metadata_errors.append(
                    (
                        article_id,
                        position,
                        key,
                        value,
                        chunk_metadata.get(
                            key
                        ),
                    )
                )


        # chunk_index ne doit pas exister
        # dans les metadata source
        unexpected_keys = (
            set(
                chunk_metadata
            )
            - set(
                original_metadata
            )
            - {
                "chunk_index"
            }
        )

        if unexpected_keys:

            metadata_errors.append(
                (
                    article_id,
                    position,
                    "UNEXPECTED_KEYS",
                    None,
                    sorted(
                        unexpected_keys
                    ),
                )
            )


        # Vérification textuelle souple
        #
        # Le splitter peut retirer certains espaces
        # de bord ; on compare donc après normalisation.
        normalized_chunk = normalize_text(
            chunk_text
        )

        normalized_source = normalize_text(
            original_text
        )

        if (
            normalized_chunk
            and normalized_chunk
            not in normalized_source
        ):

            substring_errors.append(
                (
                    article_id,
                    position,
                    normalized_chunk[:200],
                )
            )


    # -----------------------------------------------------------------
    # chunk_index doit être 0..N-1
    # -----------------------------------------------------------------

    expected_indexes = list(
        range(
            len(chunks)
        )
    )


    if (
        actual_indexes
        != expected_indexes
    ):

        chunk_index_errors.append(
            (
                article_id,
                actual_indexes,
                expected_indexes,
            )
        )


    # -----------------------------------------------------------------
    # Mesure des overlaps
    # -----------------------------------------------------------------

    for left, right in zip(
        chunks,
        chunks[1:],
    ):

        overlap = longest_suffix_prefix(
            left.get(
                "text",
                ""
            ),
            right.get(
                "text",
                ""
            ),
            maximum=max(
                400,
                CHUNK_OVERLAP * 2,
            ),
        )

        overlaps.append(
            (
                article_id,
                overlap,
            )
        )

        if overlap == 0:

            articles_with_zero_overlap.add(
                article_id
            )


    # -----------------------------------------------------------------
    # Test de couverture lexicale
    #
    # Chaque fenêtre de 12 tokens du texte source,
    # échantillonnée tous les 12 tokens, doit se retrouver
    # dans au moins un chunk.
    # -----------------------------------------------------------------

    chunk_token_blobs = [
        " ".join(
            tokenise(
                c.get(
                    "text",
                    ""
                )
            )
        )
        for c in chunks
    ]


    missing_windows = []


    for window in source_windows(
        original_text,
        size=12,
    ):

        signature = " ".join(
            window
        )

        if not any(
            signature in chunk_blob
            for chunk_blob
            in chunk_token_blobs
        ):

            missing_windows.append(
                signature
            )


    if missing_windows:

        coverage_errors.append(
            (
                article_id,
                len(
                    missing_windows
                ),
                missing_windows[:5],
            )
        )


# =============================================================================
# STATISTIQUES
# =============================================================================

chunk_lengths = [
    len(
        chunk.get(
            "text",
            ""
        )
    )
    for chunk in all_chunks
]


chunks_per_article = [
    len(chunks)
    for chunks in (
        chunks_by_article.values()
    )
]


overlap_values = [
    value
    for _, value in overlaps
]


print()
print("=" * 120)
print("RESULTATS CHUNKING")
print("=" * 120)

print(
    "Articles sources :",
    len(article_docs),
)

print(
    "Chunks produits :",
    len(all_chunks),
)

print(
    "Articles ayant >= 1 chunk :",
    len(
        chunks_by_article
    ),
)

print(
    "Articles sans chunk :",
    len(
        zero_chunk_articles
    ),
)


if zero_chunk_articles:

    print(
        sorted(
            zero_chunk_articles
        )
    )


if chunk_lengths:

    print()
    print(
        "Longueur chunk min :",
        min(
            chunk_lengths
        ),
    )

    print(
        "Longueur chunk max :",
        max(
            chunk_lengths
        ),
    )

    print(
        "Longueur chunk moyenne :",
        round(
            statistics.mean(
                chunk_lengths
            ),
            2,
        ),
    )

    print(
        "Longueur chunk médiane :",
        statistics.median(
            chunk_lengths
        ),
    )


if chunks_per_article:

    print()
    print(
        "Chunks/article min :",
        min(
            chunks_per_article
        ),
    )

    print(
        "Chunks/article max :",
        max(
            chunks_per_article
        ),
    )

    print(
        "Chunks/article moyen :",
        round(
            statistics.mean(
                chunks_per_article
            ),
            2,
        ),
    )


# =============================================================================
# CONTRAT DE METADONNEES / INTEGRITE
# =============================================================================

print()
print("=" * 120)
print("INTEGRITE")
print("=" * 120)

print(
    "Erreurs text_length :",
    len(
        text_length_errors
    ),
)

print(
    "Chunks > CHUNK_SIZE :",
    len(
        chunk_size_errors
    ),
)

print(
    "Erreurs metadata :",
    len(
        metadata_errors
    ),
)

print(
    "Erreurs chunk_index :",
    len(
        chunk_index_errors
    ),
)

print(
    "Articles source mutés :",
    len(
        source_mutations
    ),
)

print(
    "Chunks non retrouvés dans texte source "
    "après normalisation :",
    len(
        substring_errors
    ),
)

print(
    "Articles avec fenêtres lexicales manquantes :",
    len(
        coverage_errors
    ),
)


if coverage_errors:

    print()
    print(
        "Premiers problèmes de couverture :"
    )

    for item in coverage_errors[:20]:

        print(
            item
        )


# =============================================================================
# OVERLAP REEL
# =============================================================================

print()
print("=" * 120)
print("RECOUVREMENT REEL ENTRE CHUNKS ADJACENTS")
print("=" * 120)

print(
    "Paires adjacentes :",
    len(
        overlap_values
    ),
)


if overlap_values:

    print(
        "Overlap exact min :",
        min(
            overlap_values
        ),
    )

    print(
        "Overlap exact max :",
        max(
            overlap_values
        ),
    )

    print(
        "Overlap exact moyen :",
        round(
            statistics.mean(
                overlap_values
            ),
            2,
        ),
    )

    print(
        "Overlap exact médian :",
        statistics.median(
            overlap_values
        ),
    )

    print(
        "Paires avec overlap exact = 0 :",
        sum(
            1
            for value in overlap_values
            if value == 0
        ),
    )

    print(
        "Articles concernés par overlap exact = 0 :",
        len(
            articles_with_zero_overlap
        ),
    )


# =============================================================================
# REPARTITION DES CHUNKS
# =============================================================================

distribution = Counter(
    len(chunks)
    for chunks in (
        chunks_by_article.values()
    )
)


print()
print("=" * 120)
print("DISTRIBUTION CHUNKS PAR ARTICLE")
print("=" * 120)


for count, articles_count in sorted(
    distribution.items()
):

    print(
        f"{count:>3} chunk(s) :",
        articles_count,
        "article(s)",
    )


# =============================================================================
# PROPAGATION DES ARTICLES ENTIEREMENT STALE
# =============================================================================

stale_chunks = []

stale_articles_found = set()


for article_id in sorted(
    STALE_ARTICLES
):

    chunks = chunks_by_article.get(
        article_id,
        []
    )

    if chunks:

        stale_articles_found.add(
            article_id
        )

        for chunk in chunks:

            stale_chunks.append(
                (
                    article_id,
                    chunk,
                )
            )


print()
print("=" * 120)
print("PROPAGATION DES 32 ARTICLES ENTIEREMENT DELETED")
print("=" * 120)

print(
    "Articles stale attendus :",
    len(
        STALE_ARTICLES
    ),
)

print(
    "Articles stale trouvés dans chunking :",
    len(
        stale_articles_found
    ),
)

print(
    "Chunks issus d'articles stale :",
    len(
        stale_chunks
    ),
)


if all_chunks:

    print(
        "Part des chunks provenant d'articles "
        "entièrement stale :",
        round(
            100
            * len(
                stale_chunks
            )
            / len(
                all_chunks
            ),
            4,
        ),
        "%",
    )


print()
print(
    "Chunks stale par article :"
)


for article_id in sorted(
    stale_articles_found,
    key=lambda x: (
        int(
            re.match(
                r"\d+",
                x,
            ).group()
        ),
        x,
    ),
):

    print(
        f"Article {article_id:<5} :",
        len(
            chunks_by_article[
                article_id
            ]
        ),
        "chunk(s)",
    )


# =============================================================================
# PROPAGATION DES CONTAMINATIONS PARTIELLES
# =============================================================================

print()
print("=" * 120)
print("CONTAMINATIONS PARTIELLES 92A / 510")
print("=" * 120)


for article_id, signatures in (
    PARTIAL_CONTAMINATION_SIGNATURES.items()
):

    chunks = chunks_by_article.get(
        article_id,
        []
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


    for signature in signatures:

        matches = []

        for chunk in chunks:

            if (
                signature.casefold()
                in chunk.get(
                    "text",
                    ""
                ).casefold()
            ):

                matches.append(
                    chunk.get(
                        "metadata",
                        {}
                    ).get(
                        "chunk_index"
                    )
                )


        print(
            repr(
                signature
            ),
            "-> chunks",
            matches,
        )


# =============================================================================
# EXEMPLES DE METADONNEES
# =============================================================================

print()
print("=" * 120)
print("EXEMPLES DE CHUNKS")
print("=" * 120)


sample_articles = [
    "1",
    "92A",
    "114",
    "510",
]


for article_id in sample_articles:

    chunks = chunks_by_article.get(
        article_id,
        []
    )

    if not chunks:
        continue

    print()
    print("-" * 120)

    print(
        "ARTICLE",
        article_id,
        "-",
        len(chunks),
        "chunk(s)",
    )


    for chunk in chunks[:3]:

        metadata = chunk.get(
            "metadata",
            {}
        )

        print()
        print(
            "chunk_index :",
            metadata.get(
                "chunk_index"
            ),
        )

        print(
            "text_length :",
            chunk.get(
                "text_length"
            ),
        )

        print(
            "Article_number :",
            metadata.get(
                "Article_number"
            ),
        )

        print(
            "Article_Title :",
            metadata.get(
                "Article_Title"
            ),
        )

        print(
            "CELEX :",
            metadata.get(
                "CELEX"
            ),
        )

        print(
            "source :",
            metadata.get(
                "source"
            ),
        )

        print(
            "text preview :",
            repr(
                chunk.get(
                    "text",
                    ""
                )[:300]
            ),
        )


# =============================================================================
# RESUME
# =============================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "Import mode :",
    IMPORT_MODE,
)

print(
    "Articles :",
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
    "Erreurs de taille :",
    len(
        chunk_size_errors
    ),
)

print(
    "Erreurs metadata :",
    len(
        metadata_errors
    ),
)

print(
    "Erreurs index :",
    len(
        chunk_index_errors
    ),
)

print(
    "Erreurs couverture :",
    len(
        coverage_errors
    ),
)

print(
    "Articles stale chunkés :",
    len(
        stale_articles_found
    ),
)

print(
    "Chunks stale :",
    len(
        stale_chunks
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)