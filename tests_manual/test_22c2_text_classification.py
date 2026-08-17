from __future__ import annotations

from collections import Counter
from pathlib import Path
import json

import pandas as pd
from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]

CSV_FILE = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22c"
    / "article_text_comparison.csv"
)

DIFF_FILE = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22c"
    / "differences.json"
)

EXPECTED_XML = "CL2013R0575EN0210010.0001.xml"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22c2"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "text_classification.json"
)


print("=" * 120)
print("TEST 22c2 — CLASSIFICATION FINALE TEXTE / LEAK / PI")
print("=" * 120)


# =============================================================================
# 1. LOAD
# =============================================================================

df = pd.read_csv(
    CSV_FILE,
    dtype={
        "article_id": str,
    },
)

details = json.loads(
    DIFF_FILE.read_text(
        encoding="utf-8"
    )
)


print()
print(
    "Rows :",
    len(df),
)


# =============================================================================
# 2. LEAK CANDIDATES
# =============================================================================

leak_candidates = df[
    df[
        "deleted_leak_max_score"
    ].fillna(0) > 0
].copy()


true_leaks = leak_candidates[
    leak_candidates[
        "status"
    ]
    == "LEXICAL_DIFFERENCE"
]


window_false_positives = leak_candidates[
    leak_candidates[
        "status"
    ]
    != "LEXICAL_DIFFERENCE"
]


print()
print("=" * 120)
print("1. DELETED LEAK CLASSIFICATION")
print("=" * 120)

print(
    "Candidates :",
    len(leak_candidates),
)

print(
    "Confirmed lexical leaks :",
    len(true_leaks),
)

print(
    true_leaks[
        [
            "article_id",
            "deleted_leak_max_score",
            "known_deleted_signatures",
        ]
    ].to_string(
        index=False
    )
)


print()
print(
    "Window false positives :",
    len(window_false_positives),
)

print(
    window_false_positives[
        [
            "article_id",
            "status",
            "deleted_leak_max_score",
        ]
    ].to_string(
        index=False
    )
)


# =============================================================================
# 3. FINAL OPEN FRAMES
# =============================================================================

unclosed = {}


for item in details:

    frames = item.get(
        "final_open_frames",
        [],
    )

    if not frames:
        continue

    unclosed[
        item[
            "article_id"
        ]
    ] = frames


print()
print("=" * 120)
print("2. FRAMES PI NON FERMEES AU NIVEAU ARTICLE")
print("=" * 120)


for article_id, frames in sorted(
    unclosed.items()
):

    print()
    print(
        article_id
    )

    for frame in frames:

        print(
            "  ACTION=",
            frame.get(
                "ACTION"
            ),
            "| ID=",
            frame.get(
                "ID"
            ),
            "| IDREF=",
            frame.get(
                "IDREF"
            ),
        )


unclosed_actions = Counter(
    str(
        frame.get(
            "ACTION",
            "",
        )
    ).upper()

    for frames in unclosed.values()
    for frame in frames
)


unclosed_deleted = [
    (
        article_id,
        frame,
    )

    for article_id, frames
    in unclosed.items()

    for frame in frames

    if str(
        frame.get(
            "ACTION",
            "",
        )
    ).upper()
    == "DELETED"
]


print()
print(
    "Actions :",
    dict(
        unclosed_actions
    ),
)

print(
    "Unclosed DELETED :",
    len(
        unclosed_deleted
    ),
)


# =============================================================================
# 4. MATCH_ALNUM_ONLY
# =============================================================================

alnum_only_ids = set(
    df.loc[
        df[
            "status"
        ]
        == "MATCH_ALNUM_ONLY",
        "article_id",
    ].astype(str)
)


print()
print("=" * 120)
print("3. MATCH_ALNUM_ONLY")
print("=" * 120)

print(
    "Articles :",
    len(
        alnum_only_ids
    ),
)


# =============================================================================
# 5. XML
# =============================================================================

candidates = [
    path
    for path
    in PROJECT_ROOT.rglob(
        EXPECTED_XML
    )
    if path.is_file()
]


if not candidates:

    raise FileNotFoundError(
        EXPECTED_XML
    )


xml_path = candidates[0]


parser = etree.XMLParser(
    recover=False,
    huge_tree=True,
    remove_blank_text=False,
)


tree = etree.parse(
    str(
        xml_path
    ),
    parser,
)


def local_name(
    node,
):

    if not isinstance(
        node.tag,
        str,
    ):
        return ""

    return (
        node.tag
        .rsplit(
            "}",
            1,
        )[-1]
        .upper()
    )


xml_articles = {}


for node in tree.iter():

    if (
        local_name(
            node
        )
        != "ARTICLE"
    ):
        continue

    identifier = str(
        node.get(
            "IDENTIFIER"
        )
        or ""
    )

    if identifier:

        xml_articles[
            identifier
        ] = node


# =============================================================================
# 6. QUOTATION / INLINE TAG DIAGNOSTIC
# =============================================================================

quot_articles = set()

inline_tag_counts = Counter()

article_inline_tags = {}


for article_id in sorted(
    alnum_only_ids
):

    article = xml_articles.get(
        article_id
    )

    if article is None:
        continue


    tags = Counter()


    for node in article.iter():

        if not isinstance(
            node.tag,
            str,
        ):
            continue


        name = local_name(
            node
        )


        # Tags particulièrement susceptibles
        # de modifier la représentation textuelle.
        if (
            name.startswith(
                "QUOT"
            )
            or name in {
                "HT",
                "FT",
                "SUP",
                "SUB",
            }
        ):

            tags[
                name
            ] += 1

            inline_tag_counts[
                name
            ] += 1


            if name in {
                "QUOT.START",
                "QUOT.END",
            }:

                quot_articles.add(
                    article_id
                )


    article_inline_tags[
        article_id
    ] = dict(
        tags
    )


print()
print(
    "MATCH_ALNUM_ONLY avec QUOT.START/END :",
    len(
        quot_articles
    ),
)

print(
    "Inline tag totals :",
    dict(
        inline_tag_counts
    ),
)


without_quotes = sorted(
    alnum_only_ids
    - quot_articles
)


print()
print(
    "MATCH_ALNUM_ONLY sans QUOT.START/END :",
    len(
        without_quotes
    ),
)

print(
    without_quotes
)


# =============================================================================
# 7. STATUS COUNTS
# =============================================================================

status_counts = (
    df[
        "status"
    ]
    .value_counts()
    .to_dict()
)


print()
print("=" * 120)
print("4. STATUS")
print("=" * 120)

print(
    status_counts
)


# =============================================================================
# 8. ASSERTIONS
# =============================================================================

true_leak_ids = sorted(
    true_leaks[
        "article_id"
    ].astype(str)
)


false_positive_ids = sorted(
    window_false_positives[
        "article_id"
    ].astype(str)
)


checks = {
    "articles_737":
        len(df)
        == 737,

    "match_alnum_only_97":
        status_counts.get(
            "MATCH_ALNUM_ONLY",
            0,
        )
        == 97,

    "lexical_difference_2":
        status_counts.get(
            "LEXICAL_DIFFERENCE",
            0,
        )
        == 2,

    "leak_candidates_9":
        len(
            leak_candidates
        )
        == 9,

    "confirmed_leaks_2":
        true_leak_ids
        == [
            "092A",
            "510",
        ],

    "window_false_positives_7":
        len(
            false_positive_ids
        )
        == 7,

    "unclosed_articles_4":
        sorted(
            unclosed
        )
        == [
            "132A",
            "383A",
            "432",
            "449A",
        ],

    "unclosed_deleted_zero":
        len(
            unclosed_deleted
        )
        == 0,
}


print()
print("=" * 120)
print("5. ASSERTIONS")
print("=" * 120)


for key, value in checks.items():

    print(
        key,
        "=>",
        "PASS"
        if value
        else "FAIL",
    )


# =============================================================================
# 9. OUTPUT
# =============================================================================

payload = {
    "status_counts":
        status_counts,

    "confirmed_deleted_leaks":
        true_leak_ids,

    "window_false_positive_candidates":
        false_positive_ids,

    "unclosed_frames":
        unclosed,

    "unclosed_action_counts":
        dict(
            unclosed_actions
        ),

    "unclosed_deleted_count":
        len(
            unclosed_deleted
        ),

    "match_alnum_only": {
        "count":
            len(
                alnum_only_ids
            ),

        "with_quot_tags":
            len(
                quot_articles
            ),

        "without_quot_tags":
            without_quotes,

        "inline_tag_counts":
            dict(
                inline_tag_counts
            ),

        "article_inline_tags":
            article_inline_tags,
    },

    "checks":
        checks,
}


OUTPUT_JSON.write_text(
    json.dumps(
        payload,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


print()
print(
    "Output :",
    OUTPUT_JSON,
)


print()
print("=" * 120)

if all(
    checks.values()
):

    print(
        "TEST 22c2 : PASS — classification textuelle "
        "et oracle DELETED réconciliés."
    )

else:

    print(
        "TEST 22c2 : ATTENTION — examiner les assertions."
    )

print("=" * 120)
print("FIN")
print("=" * 120)