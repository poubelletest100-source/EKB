from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import json
import re

import pandas as pd


# =============================================================================
# PATHS
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

INPUT_JSON = (
    ROOT
    / "tests_manual"
    / "test_24a2"
    / "corrected_active_chunks_full.json"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_24b"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

SUMMARY_JSON = (
    OUT_DIR
    / "summary.json"
)

CHUNK_CSV = (
    OUT_DIR
    / "semantic_chunk_audit.csv"
)

CANDIDATE_CSV = (
    OUT_DIR
    / "semantic_orphan_candidates.csv"
)

ARTICLE_CSV = (
    OUT_DIR
    / "article_semantic_summary.csv"
)


print("=" * 120)
print("TEST 24b - AUDIT DES CHUNKS SEMANTIQUEMENT ORPHELINS / DEPENDANTS DU CONTEXTE")
print("=" * 120)


# =============================================================================
# 1. LOAD
# =============================================================================

if not INPUT_JSON.exists():

    raise FileNotFoundError(
        INPUT_JSON
    )


chunks = json.loads(
    INPUT_JSON.read_text(
        encoding="utf-8"
    )
)


if not isinstance(
    chunks,
    list,
):

    raise RuntimeError(
        "Le fichier d'entrée n'est pas une liste JSON."
    )


print()
print("=" * 120)
print("1. INPUT")
print("=" * 120)

print(
    "Input :",
    INPUT_JSON,
)

print(
    "Chunks :",
    len(
        chunks
    ),
)


# =============================================================================
# 2. HELPERS
# =============================================================================

def norm_ws(
    value,
):

    return " ".join(
        str(
            value
            or ""
        ).split()
    )


def norm_case(
    value,
):

    return (
        norm_ws(
            value
        )
        .casefold()
    )


def word_count(
    value,
):

    return len(
        re.findall(
            r"\b[\w’'-]+\b",
            str(
                value
                or ""
            ),
            flags=re.UNICODE,
        )
    )


ARTICLE_HEADING_RE = re.compile(
    r"""
    ^
    \s*
    \#{1,6}
    \s+
    Article
    \s+
    [^\r\n]+
    \s*
    $
    """,
    re.I | re.X,
)


CONNECTOR_ONLY_RE = re.compile(
    r"""
    ^
    \s*
    (?:
        where
        |
        and
        |
        or
    )
    \s*
    :
    \s*
    $
    """,
    re.I | re.X,
)


NUMBERED_PARAGRAPH_RE = re.compile(
    r"""
    ^
    \s*
    \d+[A-Za-z]*
    \.
    \s+
    """,
    re.X,
)


POINT_MARKER_RE = re.compile(
    r"""
    ^
    \s*
    \(
    (?:
        \d+[A-Za-z]*
        |
        [A-Za-z]
        |
        [ivxlcdm]+
    )
    \)
    """,
    re.I | re.X,
)


TABLE_RE = re.compile(
    r"""
    (?:
        ^
        |
        \n
    )
    \s*
    Table
    \s*
    \d+
    \b
    """,
    re.I | re.X,
)


WHERE_RE = re.compile(
    r"""
    (?:
        ^
        |
        \n
    )
    \s*
    where
    \s*
    :
    """,
    re.I | re.X,
)


FORMULA_VAR_RE = re.compile(
    r"""
    (?:
        ^
        |
        \n
    )
    \s*
    [A-Za-zΑ-Ωα-ωδγρ]+
    [A-Za-z0-9Α-Ωα-ωδγρ,._-]*
    \s*
    =
    """,
    re.X,
)


def first_alpha(
    value,
):

    for char in str(
        value
        or ""
    ):

        if char.isalpha():

            return char


    return ""


def is_title_only(
    text,
):

    return bool(
        ARTICLE_HEADING_RE.fullmatch(
            str(
                text
                or ""
            ).strip()
        )
    )


def is_connector_only(
    text,
):

    return bool(
        CONNECTOR_ONLY_RE.fullmatch(
            str(
                text
                or ""
            ).strip()
        )
    )


def is_structural_intro(
    text,
):

    value = str(
        text
        or ""
    ).strip()


    # Deliberately conservative:
    # a short chunk ending with ":" normally introduces material
    # that is expected to follow in another chunk.

    return (
        len(
            value
        )
        <= 150
        and value.endswith(
            ":"
        )
        and not is_title_only(
            value
        )
        and not is_connector_only(
            value
        )
    )


def starts_with_explicit_legal_anchor(
    text,
):

    value = str(
        text
        or ""
    ).lstrip()


    if not value:

        return False


    if ARTICLE_HEADING_RE.match(
        value
    ):

        return True


    if NUMBERED_PARAGRAPH_RE.match(
        value
    ):

        return True


    if POINT_MARKER_RE.match(
        value
    ):

        return True


    return False


def starts_lowercase_without_anchor(
    text,
):

    value = str(
        text
        or ""
    ).lstrip()


    if not value:

        return False


    if starts_with_explicit_legal_anchor(
        value
    ):

        return False


    if re.match(
        r"^where\s*:",
        value,
        flags=re.I,
    ):

        return False


    # Formula / variable definitions are a different structural family.
    if FORMULA_VAR_RE.match(
        value
    ):

        return False


    char = first_alpha(
        value
    )


    return bool(
        char
        and char.islower()
    )


def longest_exact_overlap(
    previous_text,
    current_text,
    max_size=250,
):

    previous_text = str(
        previous_text
        or ""
    )


    current_text = str(
        current_text
        or ""
    )


    maximum = min(
        len(
            previous_text
        ),
        len(
            current_text
        ),
        max_size,
    )


    for size in range(
        maximum,
        0,
        -1,
    ):

        if (
            previous_text[
                -size:
            ]
            ==
            current_text[
                :size
            ]
        ):

            return size


    return 0


def prefix_repeated_in_previous(
    previous_text,
    current_text,
    size=60,
):

    previous_text = str(
        previous_text
        or ""
    )


    current_text = str(
        current_text
        or ""
    ).lstrip()


    if (
        not previous_text
        or not current_text
    ):

        return False


    prefix = current_text[
        :min(
            size,
            len(
                current_text
            ),
        )
    ]


    return (
        prefix
        in previous_text
    )


# =============================================================================
# 3. BUILD ARTICLE / CHUNK INDEX
# =============================================================================

article_chunks = defaultdict(
    dict
)


invalid_metadata = []

duplicate_indexes = []


for global_index, chunk in enumerate(
    chunks
):

    if not isinstance(
        chunk,
        dict,
    ):

        invalid_metadata.append(
            global_index
        )

        continue


    metadata = chunk.get(
        "metadata",
        {}
    )


    if not isinstance(
        metadata,
        dict,
    ):

        invalid_metadata.append(
            global_index
        )

        continue


    article = str(
        metadata.get(
            "Article_number",
            ""
        )
    ).strip()


    try:

        chunk_index = int(
            metadata.get(
                "chunk_index"
            )
        )

    except Exception:

        invalid_metadata.append(
            global_index
        )

        continue


    if (
        chunk_index
        in article_chunks[
            article
        ]
    ):

        duplicate_indexes.append(
            (
                article,
                chunk_index,
            )
        )


    article_chunks[
        article
    ][
        chunk_index
    ] = chunk


print()
print(
    "Articles represented :",
    len(
        article_chunks
    ),
)

print(
    "Invalid metadata rows :",
    len(
        invalid_metadata
    ),
)

print(
    "Duplicate article/chunk_index :",
    len(
        duplicate_indexes
    ),
)


# =============================================================================
# 4. CHUNK CLASSIFICATION
# =============================================================================

def semantic_class(
    text,
):

    value = str(
        text
        or ""
    ).strip()


    if is_title_only(
        value
    ):

        return (
            "TITLE_ONLY"
        )


    if is_connector_only(
        value
    ):

        return (
            "CONNECTOR_ONLY"
        )


    if is_structural_intro(
        value
    ):

        return (
            "STRUCTURAL_INTRO"
        )


    if len(
        value
    ) < 100:

        return (
            "SHORT_SUBSTANTIVE"
        )


    if len(
        value
    ) < 200:

        return (
            "SHORT_FRAGMENT"
        )


    return (
        "NORMAL"
    )


audit_rows = []


for article, indexed in (
    article_chunks.items()
):

    for chunk_index in sorted(
        indexed
    ):

        chunk = (
            indexed[
                chunk_index
            ]
        )


        metadata = chunk.get(
            "metadata",
            {}
        )


        text = str(
            chunk.get(
                "text",
                ""
            )
            or ""
        )


        title = str(
            metadata.get(
                "Article_Title",
                ""
            )
            or ""
        )


        previous_chunk = (
            indexed.get(
                chunk_index
                - 1
            )
        )


        next_chunk = (
            indexed.get(
                chunk_index
                + 1
            )
        )


        previous_text = (
            str(
                previous_chunk.get(
                    "text",
                    ""
                )
            )
            if previous_chunk
            else ""
        )


        next_text = (
            str(
                next_chunk.get(
                    "text",
                    ""
                )
            )
            if next_chunk
            else ""
        )


        category = (
            semantic_class(
                text
            )
        )


        title_present = (
            bool(
                title
            )
            and (
                norm_case(
                    title
                )
                in norm_case(
                    text
                )
            )
        )


        lower_start = (
            starts_lowercase_without_anchor(
                text
            )
        )


        exact_overlap = (
            longest_exact_overlap(
                previous_text,
                text,
            )
            if previous_chunk
            else 0
        )


        prefix_in_previous = (
            prefix_repeated_in_previous(
                previous_text,
                text,
            )
            if previous_chunk
            else False
        )


        starts_numbered_paragraph = bool(
            NUMBERED_PARAGRAPH_RE.match(
                text.lstrip()
            )
        )


        starts_point_marker = bool(
            POINT_MARKER_RE.match(
                text.lstrip()
            )
        )


        table_signal = bool(
            TABLE_RE.search(
                text
            )
        )


        where_signal = bool(
            WHERE_RE.search(
                text
            )
        )


        formula_signal = bool(
            FORMULA_VAR_RE.search(
                text
            )
        )


        # ---------------------------------------------------------------------
        # Candidate families
        #
        # HARD_ORPHAN is deliberately very narrow.
        #
        # CONTEXT_DEPENDENT is diagnostic, not a verdict that the chunk
        # is unusable for RAG.
        # ---------------------------------------------------------------------

        hard_orphan = (
            category
            in {
                "TITLE_ONLY",
                "CONNECTOR_ONLY",
            }
        )


        unanchored_continuation = (
            lower_start
            and not prefix_in_previous
        )


        context_dependent = (
            hard_orphan
            or category
            == "STRUCTURAL_INTRO"
            or unanchored_continuation
        )


        audit_rows.append(
            {
                "article":
                    article,

                "chunk_index":
                    chunk_index,

                "chunk_total":
                    metadata.get(
                        "chunk_total",
                        "",
                    ),

                "chars":
                    len(
                        text.strip()
                    ),

                "words":
                    word_count(
                        text
                    ),

                "semantic_class":
                    category,

                "title_in_text":
                    title_present,

                "is_title_only":
                    category
                    == "TITLE_ONLY",

                "is_connector_only":
                    category
                    == "CONNECTOR_ONLY",

                "is_structural_intro":
                    category
                    == "STRUCTURAL_INTRO",

                "starts_numbered_paragraph":
                    starts_numbered_paragraph,

                "starts_point_marker":
                    starts_point_marker,

                "starts_lowercase_without_anchor":
                    lower_start,

                "prefix_60_repeated_in_previous":
                    prefix_in_previous,

                "exact_overlap_with_previous":
                    exact_overlap,

                "table_signal":
                    table_signal,

                "where_signal":
                    where_signal,

                "formula_signal":
                    formula_signal,

                "previous_exists":
                    previous_chunk
                    is not None,

                "next_exists":
                    next_chunk
                    is not None,

                "previous_chars":
                    len(
                        previous_text
                    ),

                "next_chars":
                    len(
                        next_text
                    ),

                "hard_orphan_candidate":
                    hard_orphan,

                "unanchored_continuation_candidate":
                    unanchored_continuation,

                "context_dependent_candidate":
                    context_dependent,

                "article_title":
                    title,

                "text":
                    text,

                "previous_preview":
                    previous_text[
                        -300:
                    ],

                "next_preview":
                    next_text[
                        :300
                    ],
            }
        )


audit_df = pd.DataFrame(
    audit_rows
)


audit_df.to_csv(
    CHUNK_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 5. GLOBAL CLASSIFICATION
# =============================================================================

class_counts = (
    audit_df[
        "semantic_class"
    ]
    .value_counts()
    .to_dict()
)


hard_orphan_count = int(
    audit_df[
        "hard_orphan_candidate"
    ].sum()
)


context_dependent_count = int(
    audit_df[
        "context_dependent_candidate"
    ].sum()
)


unanchored_count = int(
    audit_df[
        "unanchored_continuation_candidate"
    ].sum()
)


lowercase_count = int(
    audit_df[
        "starts_lowercase_without_anchor"
    ].sum()
)


lowercase_rescued_count = int(
    (
        audit_df[
            "starts_lowercase_without_anchor"
        ]
        &
        audit_df[
            "prefix_60_repeated_in_previous"
        ]
    ).sum()
)


title_in_text_count = int(
    audit_df[
        "title_in_text"
    ].sum()
)


table_signal_count = int(
    audit_df[
        "table_signal"
    ].sum()
)


where_signal_count = int(
    audit_df[
        "where_signal"
    ].sum()
)


formula_signal_count = int(
    audit_df[
        "formula_signal"
    ].sum()
)


print()
print("=" * 120)
print("2. SEMANTIC CLASSIFICATION")
print("=" * 120)

print(
    "Class counts :",
    class_counts,
)

print(
    "Hard orphan candidates :",
    hard_orphan_count,
)

print(
    "Context-dependent candidates :",
    context_dependent_count,
)

print(
    "Unanchored continuation candidates :",
    unanchored_count,
)


# =============================================================================
# 6. TITLE PROPAGATION
# =============================================================================

print()
print("=" * 120)
print("3. ARTICLE TITLE PROPAGATION")
print("=" * 120)

print(
    "Chunks containing Article_Title in text :",
    title_in_text_count,
    "/",
    len(
        audit_df
    ),
)


article_rows = []


for article, group in (
    audit_df.groupby(
        "article",
        sort=False,
    )
):

    group = (
        group
        .sort_values(
            "chunk_index"
        )
    )


    article_rows.append(
        {
            "article":
                article,

            "chunks":
                len(
                    group
                ),

            "title_chunks":
                int(
                    group[
                        "title_in_text"
                    ].sum()
                ),

            "title_only_chunks":
                int(
                    group[
                        "is_title_only"
                    ].sum()
                ),

            "connector_only_chunks":
                int(
                    group[
                        "is_connector_only"
                    ].sum()
                ),

            "structural_intro_chunks":
                int(
                    group[
                        "is_structural_intro"
                    ].sum()
                ),

            "hard_orphan_candidates":
                int(
                    group[
                        "hard_orphan_candidate"
                    ].sum()
                ),

            "context_dependent_candidates":
                int(
                    group[
                        "context_dependent_candidate"
                    ].sum()
                ),

            "unanchored_continuations":
                int(
                    group[
                        "unanchored_continuation_candidate"
                    ].sum()
                ),

            "chunks_lt_100":
                int(
                    (
                        group[
                            "chars"
                        ]
                        < 100
                    ).sum()
                ),

            "chunks_lt_200":
                int(
                    (
                        group[
                            "chars"
                        ]
                        < 200
                    ).sum()
                ),

            "table_signal_chunks":
                int(
                    group[
                        "table_signal"
                    ].sum()
                ),

            "where_signal_chunks":
                int(
                    group[
                        "where_signal"
                    ].sum()
                ),

            "formula_signal_chunks":
                int(
                    group[
                        "formula_signal"
                    ].sum()
                ),

            "article_title":
                group.iloc[
                    0
                ][
                    "article_title"
                ],
        }
    )


article_df = pd.DataFrame(
    article_rows
)


article_df.to_csv(
    ARTICLE_CSV,
    index=False,
    encoding="utf-8-sig",
)


multi_article_df = (
    article_df[
        article_df[
            "chunks"
        ]
        > 1
    ]
)


multi_articles = len(
    multi_article_df
)


multi_articles_with_title_only = int(
    (
        multi_article_df[
            "title_only_chunks"
        ]
        > 0
    ).sum()
)


print(
    "Articles :",
    len(
        article_df
    ),
)

print(
    "Multi-chunk articles :",
    multi_articles,
)

print(
    "Multi-chunk articles with a title-only chunk :",
    multi_articles_with_title_only,
)


title_chunk_distribution = (
    article_df[
        "title_chunks"
    ]
    .value_counts()
    .sort_index()
    .to_dict()
)


print(
    "Title chunks/article distribution :",
    title_chunk_distribution,
)


# =============================================================================
# 7. LOWERCASE / CONTINUATION STARTS
# =============================================================================

print()
print("=" * 120)
print("4. CONTINUATION STARTS")
print("=" * 120)

print(
    "Lowercase starts without explicit legal anchor :",
    lowercase_count,
)

print(
    "Of those, prefix repeated in previous chunk :",
    lowercase_rescued_count,
)

print(
    "Lowercase start NOT rescued by previous prefix :",
    unanchored_count,
)


unanchored_df = (
    audit_df[
        audit_df[
            "unanchored_continuation_candidate"
        ]
    ]
)


if len(
    unanchored_df
):

    print()
    print(
        unanchored_df[
            [
                "article",
                "chunk_index",
                "chars",
                "exact_overlap_with_previous",
                "text",
            ]
        ]
        .head(
            50
        )
        .to_string(
            index=False
        )
    )


# =============================================================================
# 8. HARD ORPHAN EXAMPLES
# =============================================================================

print()
print("=" * 120)
print("5. HARD ORPHAN CANDIDATES")
print("=" * 120)


hard_df = (
    audit_df[
        audit_df[
            "hard_orphan_candidate"
        ]
    ]
)


if len(
    hard_df
):

    print(
        hard_df[
            [
                "article",
                "chunk_index",
                "chunk_total",
                "chars",
                "semantic_class",
                "text",
                "next_preview",
            ]
        ]
        .to_string(
            index=False
        )
    )


else:

    print(
        "NONE"
    )


# =============================================================================
# 9. STRUCTURAL INTRO EXAMPLES
# =============================================================================

print()
print("=" * 120)
print("6. STRUCTURAL INTRO CANDIDATES")
print("=" * 120)


intro_df = (
    audit_df[
        audit_df[
            "semantic_class"
        ]
        == "STRUCTURAL_INTRO"
    ]
)


if len(
    intro_df
):

    print(
        intro_df[
            [
                "article",
                "chunk_index",
                "chars",
                "text",
                "next_preview",
            ]
        ]
        .head(
            60
        )
        .to_string(
            index=False
        )
    )


else:

    print(
        "NONE"
    )


# =============================================================================
# 10. TABLE / FORMULA / WHERE SIGNALS
# =============================================================================

print()
print("=" * 120)
print("7. STRUCTURED-CONTENT SIGNALS")
print("=" * 120)

print(
    "Chunks with TABLE signal :",
    table_signal_count,
)

print(
    "Chunks with WHERE signal :",
    where_signal_count,
)

print(
    "Chunks with formula-variable signal :",
    formula_signal_count,
)


table_df = (
    audit_df[
        audit_df[
            "table_signal"
        ]
    ]
)


if len(
    table_df
):

    print()
    print(
        "TABLE-LIKE EXAMPLES:"
    )

    print(
        table_df[
            [
                "article",
                "chunk_index",
                "chars",
                "text",
            ]
        ]
        .head(
            30
        )
        .to_string(
            index=False
        )
    )


# =============================================================================
# 11. SMALLEST CHUNKS
# =============================================================================

print()
print("=" * 120)
print("8. SMALLEST CHUNKS")
print("=" * 120)


smallest_df = (
    audit_df
    .sort_values(
        by=[
            "chars",
            "article",
            "chunk_index",
        ]
    )
    .head(
        80
    )
)


print(
    smallest_df[
        [
            "article",
            "chunk_index",
            "chars",
            "semantic_class",
            "title_in_text",
            "hard_orphan_candidate",
            "text",
        ]
    ]
    .to_string(
        index=False
    )
)


# =============================================================================
# 12. CANDIDATE LEDGER
# =============================================================================

candidate_df = (
    audit_df[
        audit_df[
            "context_dependent_candidate"
        ]
        |
        audit_df[
            "table_signal"
        ]
    ]
    .copy()
)


candidate_df = (
    candidate_df
    .sort_values(
        by=[
            "hard_orphan_candidate",
            "unanchored_continuation_candidate",
            "chars",
        ],
        ascending=[
            False,
            False,
            True,
        ],
    )
)


candidate_df.to_csv(
    CANDIDATE_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 13. CHUNK INDEX CONSISTENCY
# =============================================================================

index_consistent_articles = 0

chunk_total_consistent_articles = 0


for article, indexed in (
    article_chunks.items()
):

    indexes = sorted(
        indexed
    )


    expected_indexes = list(
        range(
            len(
                indexes
            )
        )
    )


    if indexes == expected_indexes:

        index_consistent_articles += 1


    totals = {
        int(
            chunk.get(
                "metadata",
                {}
            ).get(
                "chunk_total"
            )
        )
        for chunk
        in indexed.values()
    }


    if totals == {
        len(
            indexed
        )
    }:

        chunk_total_consistent_articles += 1


# =============================================================================
# 14. SUMMARY
# =============================================================================

summary = {
    "input": {
        "file":
            str(
                INPUT_JSON
            ),

        "chunks":
            len(
                audit_df
            ),

        "articles":
            len(
                article_df
            ),
    },

    "semantic_classes": {
        **{
            str(
                key
            ):
                int(
                    value
                )
            for key, value
            in class_counts.items()
        },
    },

    "orphan_candidates": {
        "hard":
            hard_orphan_count,

        "context_dependent":
            context_dependent_count,

        "unanchored_continuations":
            unanchored_count,
    },

    "title_propagation": {
        "chunks_with_title_in_text":
            title_in_text_count,

        "chunks_without_title_in_text":
            (
                len(
                    audit_df
                )
                - title_in_text_count
            ),

        "title_chunk_distribution_per_article":
            {
                str(
                    key
                ):
                    int(
                        value
                    )
                for key, value
                in title_chunk_distribution.items()
            },

        "multi_chunk_articles":
            multi_articles,

        "multi_chunk_articles_with_title_only_chunk":
            multi_articles_with_title_only,
    },

    "continuations": {
        "lowercase_without_explicit_anchor":
            lowercase_count,

        "prefix_repeated_in_previous":
            lowercase_rescued_count,

        "not_rescued_by_previous_prefix":
            unanchored_count,
    },

    "structured_content_signals": {
        "table":
            table_signal_count,

        "where":
            where_signal_count,

        "formula_variable":
            formula_signal_count,
    },

    "index_consistency": {
        "articles":
            len(
                article_df
            ),

        "chunk_index_consistent_articles":
            index_consistent_articles,

        "chunk_total_consistent_articles":
            chunk_total_consistent_articles,
    },
}


SUMMARY_JSON.write_text(
    json.dumps(
        summary,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# =============================================================================
# 15. STRUCTURAL ASSERTIONS ONLY
#
# No expected semantic KPI is imposed.
# =============================================================================

checks = {
    "input_nonzero":
        len(
            chunks
        )
        > 0,

    "all_chunks_audited":
        len(
            audit_df
        )
        == len(
            chunks
        ),

    "articles_nonzero":
        len(
            article_df
        )
        > 0,

    "no_invalid_metadata":
        len(
            invalid_metadata
        )
        == 0,

    "no_duplicate_article_chunk_indexes":
        len(
            duplicate_indexes
        )
        == 0,

    "chunk_index_consistent_all_articles":
        index_consistent_articles
        == len(
            article_df
        ),

    "chunk_total_consistent_all_articles":
        chunk_total_consistent_articles
        == len(
            article_df
        ),

    "semantic_classification_complete":
        sum(
            class_counts.values()
        )
        == len(
            audit_df
        ),

    "hard_orphans_subset_context_dependent":
        hard_orphan_count
        <= context_dependent_count,

    "candidate_rows_nonnegative":
        len(
            candidate_df
        )
        >= hard_orphan_count,
}


print()
print("=" * 120)
print("9. ASSERTIONS")
print("=" * 120)


for name, ok in checks.items():

    print(
        name,
        "=>",
        "PASS"
        if ok
        else "FAIL",
    )


print()
print("=" * 120)
print("OUTPUTS")
print("=" * 120)

print(
    "Summary :",
    SUMMARY_JSON,
)

print(
    "Chunk semantic audit :",
    CHUNK_CSV,
)

print(
    "Candidate ledger :",
    CANDIDATE_CSV,
)

print(
    "Article summary :",
    ARTICLE_CSV,
)

print("=" * 120)
print("FIN")
print("=" * 120)