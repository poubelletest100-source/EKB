from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import html
import inspect
import json
import re
import sys

import pandas as pd


# =============================================================================
# PATHS
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT),
)

import modules.confluencer as rkb_confluencer


CHUNKS_JSON = (
    ROOT
    / "tests_manual"
    / "test_24a2"
    / "corrected_active_chunks_full.json"
)

CHUNK_AUDIT_CSV = (
    ROOT
    / "tests_manual"
    / "test_24a2"
    / "corrected_chunks_audit.csv"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_24c"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

SUMMARY_JSON = (
    OUT_DIR
    / "summary.json"
)

ARTICLE_CSV = (
    OUT_DIR
    / "confluence_article_reconstruction.csv"
)

OVERLAP_CSV = (
    OUT_DIR
    / "confluence_overlap_duplicates.csv"
)

DIAGNOSTIC_CSV = (
    OUT_DIR
    / "naive_overlap_diagnostic.csv"
)


print("=" * 120)
print("TEST 24c - RECONSTRUCTION CONFLUENCE / DUPLICATION DES OVERLAPS")
print("=" * 120)


# =============================================================================
# 1. RUNTIME
# =============================================================================

if not hasattr(
    rkb_confluencer,
    "_build_article_body",
):

    raise RuntimeError(
        "_build_article_body absent du runtime."
    )


runtime_function = (
    rkb_confluencer
    ._build_article_body
)


runtime_source = (
    inspect.getsource(
        runtime_function
    )
)


print()
print("=" * 120)
print("1. RUNTIME CONFLUENCER")
print("=" * 120)

print(
    "Module :",
    inspect.getfile(
        rkb_confluencer
    ),
)

print(
    "_build_article_body signature :",
    inspect.signature(
        runtime_function
    ),
)

print()
print(
    runtime_source
)


# =============================================================================
# 2. LOAD INPUTS
# =============================================================================

if not CHUNKS_JSON.exists():

    raise FileNotFoundError(
        CHUNKS_JSON
    )


if not CHUNK_AUDIT_CSV.exists():

    raise FileNotFoundError(
        CHUNK_AUDIT_CSV
    )


chunks = json.loads(
    CHUNKS_JSON.read_text(
        encoding="utf-8"
    )
)


audit = pd.read_csv(
    CHUNK_AUDIT_CSV,
    dtype={
        "article": str,
    },
)


print()
print("=" * 120)
print("2. INPUT")
print("=" * 120)

print(
    "Chunks :",
    len(
        chunks
    ),
)

print(
    "Audit rows :",
    len(
        audit
    ),
)


# =============================================================================
# 3. ARTICLE NORMALISATION
# =============================================================================

ARTICLE_RE = re.compile(
    r"^0*(\d+)([A-Z]*)$",
    re.I,
)


def normalize_article(
    value,
):

    value = str(
        value
        or ""
    ).strip().upper()


    match = ARTICLE_RE.fullmatch(
        value
    )


    if not match:

        return value


    return (
        str(
            int(
                match.group(1)
            )
        )
        + match.group(2).upper()
    )


# =============================================================================
# 4. GROUP CHUNKS
# =============================================================================

article_chunks = defaultdict(
    list
)


for chunk in chunks:

    metadata = chunk.get(
        "metadata",
        {}
    )


    article = normalize_article(
        metadata.get(
            "Article_number",
            ""
        )
    )


    article_chunks[
        article
    ].append(
        chunk
    )


for article in article_chunks:

    article_chunks[
        article
    ].sort(
        key=lambda chunk:
            int(
                chunk.get(
                    "metadata",
                    {}
                ).get(
                    "chunk_index",
                    0,
                )
            )
    )


print(
    "Articles grouped :",
    len(
        article_chunks
    ),
)


# =============================================================================
# 5. INDEPENDENT REPLAY OF _build_article_body
# =============================================================================

def independent_build_article_body(
    chunks_for_article,
):

    parts = []


    for chunk in sorted(
        chunks_for_article,
        key=lambda c:
            int(
                c.get(
                    "metadata",
                    {}
                ).get(
                    "chunk_index",
                    0,
                )
            ),
    ):

        text = html.escape(
            str(
                chunk.get(
                    "text",
                    ""
                )
            )
        )


        parts.append(
            f"<p>{text.replace(chr(10), '<br/>')}</p>"
        )


    return "\n".join(
        parts
    )


# =============================================================================
# 6. DIAGNOSTIC STRING OVERLAP
#
# IMPORTANT:
# This function is diagnostic only.
#
# It can produce false positives when the end of one chunk and the beginning
# of the next happen to contain the same small token, e.g.:
#
#   previous ends with "2."
#   current starts with "2."
#
# This does NOT prove that the characters correspond to the same source span.
#
# The source-position overlap measured by T24a2 is the oracle used for KPIs.
# =============================================================================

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


# =============================================================================
# 7. HARD-ORPHAN HELPERS
# =============================================================================

TITLE_ONLY_RE = re.compile(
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


def is_title_only(
    text,
):

    return bool(
        TITLE_ONLY_RE.fullmatch(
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


# =============================================================================
# 8. T24a2 SOURCE-OVERLAP ORACLE
#
# corrected_chunks_audit.csv contains overlap_previous measured through source
# alignment in T24a2.
#
# This is more reliable than suffix/prefix equality.
# =============================================================================

audit_lookup = {}


for _, row in audit.iterrows():

    article = normalize_article(
        row[
            "article"
        ]
    )


    index = int(
        row[
            "chunk_index"
        ]
    )


    overlap = row.get(
        "overlap_previous",
        0,
    )


    if pd.isna(
        overlap
    ):

        overlap = 0


    audit_lookup[
        (
            article,
            index,
        )
    ] = int(
        overlap
    )


# =============================================================================
# 9. ARTICLE RECONSTRUCTION
# =============================================================================

article_rows = []

overlap_rows = []

diagnostic_rows = []


runtime_replay_exact = 0

total_chunk_text_chars = 0

total_source_overlap_chars = 0

total_positive_source_overlap_boundaries = 0

total_boundaries = 0


pages_with_source_overlap = 0

pages_with_title_only_chunk = 0

pages_with_connector_only_chunk = 0


hard_orphan_chunks = 0

hard_orphans_with_sibling_context = 0


naive_overlap_differences = []

false_positive_string_matches = 0

other_overlap_differences = 0


positive_source_overlap_prefix_mismatches = []


for article, article_group in sorted(
    article_chunks.items()
):

    runtime_body = (
        runtime_function(
            article_group
        )
    )


    independent_body = (
        independent_build_article_body(
            article_group
        )
    )


    body_exact = (
        runtime_body
        == independent_body
    )


    if body_exact:

        runtime_replay_exact += 1


    article_payload_chars = sum(
        len(
            str(
                chunk.get(
                    "text",
                    ""
                )
            )
        )
        for chunk
        in article_group
    )


    total_chunk_text_chars += (
        article_payload_chars
    )


    article_overlap_chars = 0

    article_overlap_boundaries = 0


    article_title_only = 0

    article_connector_only = 0


    for index, chunk in enumerate(
        article_group
    ):

        text = str(
            chunk.get(
                "text",
                ""
            )
        )


        if is_title_only(
            text
        ):

            article_title_only += 1

            hard_orphan_chunks += 1


            if len(
                article_group
            ) > 1:

                hard_orphans_with_sibling_context += 1


        if is_connector_only(
            text
        ):

            article_connector_only += 1

            hard_orphan_chunks += 1


            if len(
                article_group
            ) > 1:

                hard_orphans_with_sibling_context += 1


        if index == 0:

            continue


        total_boundaries += 1


        previous_text = str(
            article_group[
                index - 1
            ].get(
                "text",
                ""
            )
        )


        # ---------------------------------------------------------------------
        # SOURCE-POSITION ORACLE FROM T24a2
        # ---------------------------------------------------------------------

        source_overlap = (
            audit_lookup.get(
                (
                    article,
                    index,
                ),
                0,
            )
        )


        # ---------------------------------------------------------------------
        # NAIVE STRING OVERLAP
        #
        # Diagnostic only.
        # ---------------------------------------------------------------------

        naive_string_overlap = (
            longest_exact_overlap(
                previous_text,
                text,
                max_size=250,
            )
        )


        classification = (
            "MATCH"
        )


        if (
            naive_string_overlap
            != source_overlap
        ):

            if (
                source_overlap == 0
                and naive_string_overlap > 0
            ):

                classification = (
                    "FALSE_POSITIVE_STRING_MATCH"
                )

                false_positive_string_matches += 1


            else:

                classification = (
                    "OTHER_DIFFERENCE"
                )

                other_overlap_differences += 1


            diagnostic = {
                "article":
                    article,

                "chunk_index":
                    index,

                "naive_string_overlap":
                    naive_string_overlap,

                "source_overlap":
                    source_overlap,

                "classification":
                    classification,

                "previous_suffix_preview":
                    previous_text[
                        -100:
                    ],

                "current_prefix_preview":
                    text[
                        :100
                    ],
            }


            naive_overlap_differences.append(
                diagnostic
            )


            diagnostic_rows.append(
                diagnostic
            )


        # ---------------------------------------------------------------------
        # VERIFY POSITIVE SOURCE OVERLAPS
        #
        # If T24a2 says overlap=N, then the last N chars of the previous chunk
        # must equal the first N chars of the current chunk.
        # ---------------------------------------------------------------------

        if source_overlap > 0:

            previous_suffix = (
                previous_text[
                    -source_overlap:
                ]
            )


            current_prefix = (
                text[
                    :source_overlap
                ]
            )


            if (
                previous_suffix
                != current_prefix
            ):

                positive_source_overlap_prefix_mismatches.append(
                    {
                        "article":
                            article,

                        "chunk_index":
                            index,

                        "source_overlap":
                            source_overlap,

                        "previous_suffix":
                            previous_suffix,

                        "current_prefix":
                            current_prefix,
                    }
                )


        # ---------------------------------------------------------------------
        # IMPORTANT
        #
        # KPI overlap = source_overlap from T24a2.
        # ---------------------------------------------------------------------

        overlap = (
            source_overlap
        )


        if overlap > 0:

            total_positive_source_overlap_boundaries += 1

            article_overlap_boundaries += 1


            total_source_overlap_chars += (
                overlap
            )

            article_overlap_chars += (
                overlap
            )


            repeated_text = (
                text[
                    :overlap
                ]
            )


            overlap_rows.append(
                {
                    "article":
                        article,

                    "previous_chunk_index":
                        index - 1,

                    "current_chunk_index":
                        index,

                    "overlap_chars":
                        overlap,

                    "naive_string_overlap":
                        naive_string_overlap,

                    "repeated_text":
                        repeated_text,

                    "repeated_preview":
                        repeated_text[
                            :500
                        ],
                }
            )


    if article_overlap_chars > 0:

        pages_with_source_overlap += 1


    if article_title_only > 0:

        pages_with_title_only_chunk += 1


    if article_connector_only > 0:

        pages_with_connector_only_chunk += 1


    deoverlapped_payload = (
        article_payload_chars
        - article_overlap_chars
    )


    duplication_inflation = (
        100.0
        * article_overlap_chars
        / deoverlapped_payload

        if deoverlapped_payload
        else 0.0
    )


    article_rows.append(
        {
            "article":
                article,

            "chunks":
                len(
                    article_group
                ),

            "runtime_body_matches_independent_replay":
                body_exact,

            "chunk_text_chars":
                article_payload_chars,

            "positive_overlap_boundaries":
                article_overlap_boundaries,

            "duplicated_overlap_chars":
                article_overlap_chars,

            "deoverlapped_payload_chars":
                deoverlapped_payload,

            "duplication_inflation_percent":
                duplication_inflation,

            "title_only_chunks":
                article_title_only,

            "connector_only_chunks":
                article_connector_only,

            "html_body_chars":
                len(
                    runtime_body
                ),
        }
    )


article_df = pd.DataFrame(
    article_rows
)


overlap_df = pd.DataFrame(
    overlap_rows
)


diagnostic_df = pd.DataFrame(
    diagnostic_rows
)


article_df.to_csv(
    ARTICLE_CSV,
    index=False,
    encoding="utf-8-sig",
)


overlap_df.to_csv(
    OVERLAP_CSV,
    index=False,
    encoding="utf-8-sig",
)


diagnostic_df.to_csv(
    DIAGNOSTIC_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 10. GLOBAL METRICS
# =============================================================================

deoverlapped_payload_chars = (
    total_chunk_text_chars
    - total_source_overlap_chars
)


global_duplication_inflation = (
    100.0
    * total_source_overlap_chars
    / deoverlapped_payload_chars

    if deoverlapped_payload_chars
    else 0.0
)


multi_chunk_pages = int(
    (
        article_df[
            "chunks"
        ]
        > 1
    ).sum()
)


pages_with_overlap_percent = (
    100.0
    * pages_with_source_overlap
    / len(
        article_df
    )

    if len(
        article_df
    )
    else 0.0
)


multi_pages_with_overlap_percent = (
    100.0
    * pages_with_source_overlap
    / multi_chunk_pages

    if multi_chunk_pages
    else 0.0
)


print()
print("=" * 120)
print("3. CONFLUENCE ARTICLE RECONSTRUCTION")
print("=" * 120)

print(
    "Article pages :",
    len(
        article_df
    ),
)

print(
    "Multi-chunk pages :",
    multi_chunk_pages,
)

print(
    "Runtime body == independent replay :",
    runtime_replay_exact,
    "/",
    len(
        article_df
    ),
)


print()
print("=" * 120)
print("4. SOURCE-POSITION OVERLAP REPUBLISHED BY CONFLUENCE")
print("=" * 120)

print(
    "Chunk text payload chars :",
    total_chunk_text_chars,
)

print(
    "Source-overlap duplicated chars :",
    total_source_overlap_chars,
)

print(
    "De-overlapped payload chars :",
    deoverlapped_payload_chars,
)

print(
    "Duplication inflation % :",
    round(
        global_duplication_inflation,
        4,
    ),
)

print(
    "Total boundaries :",
    total_boundaries,
)

print(
    "Positive source-overlap boundaries :",
    total_positive_source_overlap_boundaries,
)

print(
    "Pages with >=1 source overlap :",
    pages_with_source_overlap,
    "/",
    len(
        article_df
    ),
    "(",
    round(
        pages_with_overlap_percent,
        2,
    ),
    "% )",
)

print(
    "Affected multi-chunk pages :",
    pages_with_source_overlap,
    "/",
    multi_chunk_pages,
    "(",
    round(
        multi_pages_with_overlap_percent,
        2,
    ),
    "% )",
)


# =============================================================================
# 11. T24b HARD ORPHANS AT PAGE LEVEL
# =============================================================================

print()
print("=" * 120)
print("5. T24b HARD ORPHANS AT PAGE LEVEL")
print("=" * 120)

print(
    "Hard orphan chunks :",
    hard_orphan_chunks,
)

print(
    "Hard orphan chunks with sibling context on same page :",
    hard_orphans_with_sibling_context,
)

print(
    "Pages with title-only chunk :",
    pages_with_title_only_chunk,
)

print(
    "Pages with connector-only chunk :",
    pages_with_connector_only_chunk,
)


# =============================================================================
# 12. NAIVE STRING OVERLAP DIAGNOSTIC
# =============================================================================

print()
print("=" * 120)
print("6. NAIVE STRING OVERLAP DIAGNOSTIC")
print("=" * 120)

print(
    "Naive/source overlap differences :",
    len(
        naive_overlap_differences
    ),
)

print(
    "False-positive string matches :",
    false_positive_string_matches,
)

print(
    "Other differences :",
    other_overlap_differences,
)

print(
    "Positive source-overlap prefix mismatches :",
    len(
        positive_source_overlap_prefix_mismatches
    ),
)


if naive_overlap_differences:

    print()

    diagnostic_print_df = (
        pd.DataFrame(
            naive_overlap_differences
        )
    )


    print(
        diagnostic_print_df[
            [
                "article",
                "chunk_index",
                "naive_string_overlap",
                "source_overlap",
                "classification",
                "previous_suffix_preview",
                "current_prefix_preview",
            ]
        ]
        .head(
            80
        )
        .to_string(
            index=False
        )
    )


# =============================================================================
# 13. MOST AFFECTED ARTICLES
# =============================================================================

print()
print("=" * 120)
print("7. MOST DUPLICATED ARTICLE PAGES")
print("=" * 120)


top_articles = (
    article_df
    .sort_values(
        by=[
            "duplicated_overlap_chars",
            "chunks",
        ],
        ascending=[
            False,
            False,
        ],
    )
    .head(
        40
    )
)


print(
    top_articles[
        [
            "article",
            "chunks",
            "positive_overlap_boundaries",
            "duplicated_overlap_chars",
            "deoverlapped_payload_chars",
            "duplication_inflation_percent",
        ]
    ]
    .to_string(
        index=False
    )
)


# =============================================================================
# 14. LARGEST TRUE DUPLICATED SEGMENTS
# =============================================================================

print()
print("=" * 120)
print("8. LARGEST TRUE DUPLICATED SEGMENTS")
print("=" * 120)


if len(
    overlap_df
):

    top_overlap = (
        overlap_df
        .sort_values(
            by=[
                "overlap_chars",
                "article",
                "current_chunk_index",
            ],
            ascending=[
                False,
                True,
                True,
            ],
        )
        .head(
            40
        )
    )


    print(
        top_overlap[
            [
                "article",
                "previous_chunk_index",
                "current_chunk_index",
                "overlap_chars",
                "repeated_preview",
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
# 15. SUMMARY
# =============================================================================

summary = {
    "runtime": {
        "module":
            inspect.getfile(
                rkb_confluencer
            ),

        "build_article_body_signature":
            str(
                inspect.signature(
                    runtime_function
                )
            ),
    },

    "input": {
        "chunks":
            len(
                chunks
            ),

        "articles":
            len(
                article_df
            ),

        "multi_chunk_articles":
            multi_chunk_pages,
    },

    "reconstruction": {
        "runtime_exact_independent_replay":
            runtime_replay_exact,

        "articles_total":
            len(
                article_df
            ),
    },

    "source_overlap_republication": {
        "chunk_text_payload_chars":
            int(
                total_chunk_text_chars
            ),

        "duplicated_overlap_chars":
            int(
                total_source_overlap_chars
            ),

        "deoverlapped_payload_chars":
            int(
                deoverlapped_payload_chars
            ),

        "duplication_inflation_percent":
            global_duplication_inflation,

        "boundaries":
            int(
                total_boundaries
            ),

        "positive_overlap_boundaries":
            int(
                total_positive_source_overlap_boundaries
            ),

        "pages_with_overlap":
            int(
                pages_with_source_overlap
            ),

        "pages_with_overlap_percent":
            pages_with_overlap_percent,

        "multi_chunk_pages_with_overlap_percent":
            multi_pages_with_overlap_percent,
    },

    "t24b_page_context": {
        "hard_orphan_chunks":
            int(
                hard_orphan_chunks
            ),

        "hard_orphans_with_sibling_context":
            int(
                hard_orphans_with_sibling_context
            ),

        "pages_with_title_only_chunk":
            int(
                pages_with_title_only_chunk
            ),

        "pages_with_connector_only_chunk":
            int(
                pages_with_connector_only_chunk
            ),
    },

    "naive_overlap_diagnostic": {
        "differences":
            len(
                naive_overlap_differences
            ),

        "false_positive_string_matches":
            int(
                false_positive_string_matches
            ),

        "other_differences":
            int(
                other_overlap_differences
            ),

        "positive_source_overlap_prefix_mismatches":
            len(
                positive_source_overlap_prefix_mismatches
            ),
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
# 16. ASSERTIONS
#
# Structural assertions only.
#
# IMPORTANT:
# - naive string overlap differences are diagnostic and do NOT cause failure;
# - source-position overlap from T24a2 is the KPI oracle.
# =============================================================================

checks = {
    "input_chunks_nonzero":
        len(
            chunks
        )
        > 0,

    "articles_nonzero":
        len(
            article_df
        )
        > 0,

    "all_chunks_grouped":
        sum(
            len(
                values
            )
            for values
            in article_chunks.values()
        )
        == len(
            chunks
        ),

    "runtime_replay_exact_all_articles":
        runtime_replay_exact
        == len(
            article_df
        ),

    "source_overlap_rows_consistent":
        len(
            overlap_df
        )
        == total_positive_source_overlap_boundaries,

    "all_positive_source_overlaps_are_real_chunk_prefixes":
        len(
            positive_source_overlap_prefix_mismatches
        )
        == 0,

    "duplicated_chars_nonnegative":
        total_source_overlap_chars
        >= 0,

    "hard_orphan_context_classification_complete":
        hard_orphans_with_sibling_context
        <= hard_orphan_chunks,

    "naive_overlap_diagnostic_classified":
        (
            false_positive_string_matches
            + other_overlap_differences
        )
        == len(
            naive_overlap_differences
        ),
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
    "Article reconstruction :",
    ARTICLE_CSV,
)

print(
    "True overlap duplicates :",
    OVERLAP_CSV,
)

print(
    "Naive overlap diagnostic :",
    DIAGNOSTIC_CSV,
)

print("=" * 120)
print("FIN")
print("=" * 120)