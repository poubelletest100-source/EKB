from __future__ import annotations

from collections import Counter
from pathlib import Path
import csv
import json
import re

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

INPUT = (
    ROOT
    / "tests_manual"
    / "test_22d1"
    / "external_reference_candidates.csv"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_22d2"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

OCC_CSV = (
    OUT_DIR
    / "external_occurrence_audit.csv"
)

TARGET_CSV = (
    OUT_DIR
    / "external_target_audit.csv"
)

SUMMARY_JSON = (
    OUT_DIR
    / "summary.json"
)


print("=" * 120)
print("TEST 22d2 — AUDIT DES REFERENCES EXTERNES")
print("=" * 120)


# =============================================================================
# 1. LOAD
# =============================================================================

df = pd.read_csv(
    INPUT,
    dtype=str,
).fillna("")


df[
    "notebook_overlap"
] = (
    df[
        "notebook_span_overlap"
    ]
    .str.lower()
    .eq("true")
)


print()
print(
    "Occurrences candidates :",
    len(df),
)


# =============================================================================
# 2. EXPLICIT IDENTITY
# =============================================================================

RAW_PAIR_RE = re.compile(
    r"""
    \b
    (?P<type>
        Regulation
        |
        Directive
        |
        Decision
    )
    \b
    .*?
    (?P<a>\d{2,4})
    /
    (?P<b>\d{1,4})
    (?:
        /
        (?P<suffix>[A-Z]+)
    )?
    """,
    re.I | re.X,
)


def explicit_identity(
    row,
):

    act_type = str(
        row[
            "act_type"
        ]
    )


    year = str(
        row[
            "year"
        ]
    )


    number = str(
        row[
            "number"
        ]
    )


    if (
        year
        and number
    ):

        return (
            f"{act_type}|"
            f"{year}|"
            f"{number}"
        )


    text = str(
        row[
            "matched_text"
        ]
    )


    match = RAW_PAIR_RE.search(
        text
    )


    if not match:

        return (
            f"{act_type}|RAW|"
            f"{text}"
        )


    suffix = (
        match.group(
            "suffix"
        )
        or ""
    ).upper()


    return (
        f"{act_type}|RAW|"
        f"{match.group('a')}/"
        f"{match.group('b')}|"
        f"{suffix}"
    )


df[
    "identity_key"
] = df.apply(
    explicit_identity,
    axis=1,
)


# =============================================================================
# 3. OCCURRENCE STATUS
# =============================================================================

def occurrence_status(
    row,
):

    if not row[
        "notebook_overlap"
    ]:

        return "MISSED"


    orientation = str(
        row[
            "orientation"
        ]
    )


    if (
        orientation
        == "YEAR_NUMBER"
    ):

        return "EXACT_IDENTITY"


    if (
        orientation
        == "NUMBER_YEAR"
    ):

        return (
            "REVERSED_YEAR_NUMBER"
        )


    return (
        "LEGACY_PARTIAL_IDENTITY"
    )


df[
    "notebook_status"
] = df.apply(
    occurrence_status,
    axis=1,
)


# =============================================================================
# 4. DIAGNOSTIC DES MISSES
#
# Ce champ est un diagnostic heuristique,
# PAS un oracle juridique.
# =============================================================================

def miss_reason(
    row,
):

    if (
        row[
            "notebook_status"
        ]
        != "MISSED"
    ):

        return ""


    if (
        str(
            row[
                "act_type"
            ]
        ).lower()
        == "decision"
    ):

        return (
            "DECISION_UNSUPPORTED"
        )


    context = str(
        row[
            "context"
        ]
    )

    matched = str(
        row[
            "matched_text"
        ]
    )


    position = context.find(
        matched
    )


    if position < 0:

        before = context[
            :250
        ]

    else:

        before = context[
            max(
                0,
                position - 250,
            ):
            position
        ]


    before_lower = (
        before.lower()
    )


    # Exemple :
    # Articles 10 to 14 of Reg 1093/2010,
    # of Reg 1094/2010 and of Reg 1095/2010.
    if re.search(
        r"(?:,\s*|and\s+)of\s*$",
        before,
        re.I,
    ):

        return (
            "CHAINED_ACT_AFTER_FIRST"
        )


    # Une référence Article existe juste avant,
    # mais le locator contient des mots/points/lettres
    # incompatibles avec la regex notebook.
    #
    # Ex :
    # Article 1(1), points (a) to (d), of Directive ...
    if (
        re.search(
            r"\bArticles?\b",
            before,
            re.I,
        )
        and re.search(
            r"\bof\s*$",
            before,
            re.I,
        )
    ):

        return (
            "COMPLEX_ARTICLE_LOCATOR"
        )


    if re.search(
        r"\bArticles?\b",
        before,
        re.I,
    ):

        return (
            "ARTICLE_CONTEXT_NOT_MATCHED"
        )


    return (
        "DIRECT_ACT_MENTION"
    )


df[
    "miss_reason"
] = df.apply(
    miss_reason,
    axis=1,
)


# =============================================================================
# 5. TARGET-LEVEL STATUS
# =============================================================================

target_rows = []


for identity, group in (
    df.groupby(
        "identity_key",
        sort=True,
    )
):

    statuses = set(
        group[
            "notebook_status"
        ]
    )


    if (
        "EXACT_IDENTITY"
        in statuses
    ):

        target_status = (
            "EXACT_TARGET_SEEN"
        )


    elif (
        "REVERSED_YEAR_NUMBER"
        in statuses
    ):

        target_status = (
            "WRONG_ORIENTATION_ONLY"
        )


    elif (
        "LEGACY_PARTIAL_IDENTITY"
        in statuses
    ):

        target_status = (
            "LEGACY_PARTIAL_TARGET_SEEN"
        )


    else:

        target_status = (
            "MISSED_TARGET"
        )


    first = group.iloc[0]


    target_rows.append(
        {
            "identity_key":
                identity,

            "act_type":
                first[
                    "act_type"
                ],

            "year":
                first[
                    "year"
                ],

            "number":
                first[
                    "number"
                ],

            "example":
                first[
                    "matched_text"
                ],

            "occurrences":
                len(
                    group
                ),

            "exact_occurrences":
                int(
                    (
                        group[
                            "notebook_status"
                        ]
                        == "EXACT_IDENTITY"
                    ).sum()
                ),

            "reversed_occurrences":
                int(
                    (
                        group[
                            "notebook_status"
                        ]
                        == "REVERSED_YEAR_NUMBER"
                    ).sum()
                ),

            "legacy_partial_occurrences":
                int(
                    (
                        group[
                            "notebook_status"
                        ]
                        == "LEGACY_PARTIAL_IDENTITY"
                    ).sum()
                ),

            "missed_occurrences":
                int(
                    (
                        group[
                            "notebook_status"
                        ]
                        == "MISSED"
                    ).sum()
                ),

            "target_status":
                target_status,
        }
    )


targets = pd.DataFrame(
    target_rows
)


# =============================================================================
# 6. COUNTS
# =============================================================================

occurrence_counts = (
    df[
        "notebook_status"
    ]
    .value_counts()
    .to_dict()
)


target_counts = (
    targets[
        "target_status"
    ]
    .value_counts()
    .to_dict()
)


miss_reason_counts = (
    df.loc[
        df[
            "notebook_status"
        ]
        == "MISSED",
        "miss_reason",
    ]
    .value_counts()
    .to_dict()
)


modern_resolved = df[
    (
        df[
            "year"
        ]
        != ""
    )
    & (
        df[
            "number"
        ]
        != ""
    )
]


modern_target_count = (
    modern_resolved[
        "identity_key"
    ]
    .nunique()
)


legacy = df[
    (
        df[
            "year"
        ]
        == ""
    )
    | (
        df[
            "number"
        ]
        == ""
    )
]


legacy_target_count = (
    legacy[
        "identity_key"
    ]
    .nunique()
)


print()
print("=" * 120)
print("1. OCCURRENCE LEVEL")
print("=" * 120)

print(
    occurrence_counts
)


print()
print(
    "Miss reasons :",
    miss_reason_counts,
)


print()
print("=" * 120)
print("2. TARGET LEVEL")
print("=" * 120)

print(
    "Explicit identities :",
    targets[
        "identity_key"
    ].nunique(),
)

print(
    "Modern resolved identities :",
    modern_target_count,
)

print(
    "Legacy identities :",
    legacy_target_count,
)

print(
    "Target status :",
    target_counts,
)


# =============================================================================
# 7. MISSED TARGETS
# =============================================================================

print()
print("=" * 120)
print("3. TARGETS JAMAIS VUS")
print("=" * 120)


missed_targets = (
    targets[
        targets[
            "target_status"
        ]
        == "MISSED_TARGET"
    ]
    .copy()
)


for row in (
    missed_targets
    .itertuples()
):

    print(
        " ",
        row.example,
        "| occurrences=",
        row.occurrences,
    )


print()
print("=" * 120)
print("4. TARGETS VUS UNIQUEMENT AVEC ORIENTATION FAUSSE")
print("=" * 120)


wrong_targets = (
    targets[
        targets[
            "target_status"
        ]
        == "WRONG_ORIENTATION_ONLY"
    ]
)


for row in (
    wrong_targets
    .itertuples()
):

    print(
        " ",
        row.example,
        "| reversed=",
        row.reversed_occurrences,
    )


# =============================================================================
# 8. OUTPUTS
# =============================================================================

df.to_csv(
    OCC_CSV,
    index=False,
    encoding="utf-8-sig",
)


targets.to_csv(
    TARGET_CSV,
    index=False,
    encoding="utf-8-sig",
)


summary = {
    "occurrences": {
        "total":
            len(
                df
            ),

        "counts":
            occurrence_counts,

        "miss_reason_counts":
            miss_reason_counts,
    },

    "targets": {
        "total_explicit_identities":
            int(
                targets[
                    "identity_key"
                ].nunique()
            ),

        "modern_resolved":
            int(
                modern_target_count
            ),

        "legacy":
            int(
                legacy_target_count
            ),

        "status_counts":
            target_counts,

        "missed_targets":
            missed_targets[
                [
                    "identity_key",
                    "example",
                    "occurrences",
                ]
            ].to_dict(
                "records"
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
# 9. ASSERTIONS
# =============================================================================

checks = {
    "occurrences_625":
        len(
            df
        )
        == 625,

    "exact_occurrences_197":
        occurrence_counts.get(
            "EXACT_IDENTITY",
            0,
        )
        == 197,

    "reversed_occurrences_104":
        occurrence_counts.get(
            "REVERSED_YEAR_NUMBER",
            0,
        )
        == 104,

    "legacy_partial_occurrences_7":
        occurrence_counts.get(
            "LEGACY_PARTIAL_IDENTITY",
            0,
        )
        == 7,

    "missed_occurrences_317":
        occurrence_counts.get(
            "MISSED",
            0,
        )
        == 317,

    "explicit_identities_52":
        targets[
            "identity_key"
        ].nunique()
        == 52,

    "modern_targets_48":
        modern_target_count
        == 48,

    "legacy_targets_4":
        legacy_target_count
        == 4,

    "exact_targets_20":
        target_counts.get(
            "EXACT_TARGET_SEEN",
            0,
        )
        == 20,

    "wrong_orientation_targets_10":
        target_counts.get(
            "WRONG_ORIENTATION_ONLY",
            0,
        )
        == 10,

    "legacy_partial_targets_1":
        target_counts.get(
            "LEGACY_PARTIAL_TARGET_SEEN",
            0,
        )
        == 1,

    "missed_targets_21":
        target_counts.get(
            "MISSED_TARGET",
            0,
        )
        == 21,
}


print()
print("=" * 120)
print("5. ASSERTIONS")
print("=" * 120)


for name, ok in (
    checks.items()
):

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
    OCC_CSV
)

print(
    TARGET_CSV
)

print(
    SUMMARY_JSON
)

print("=" * 120)
print("FIN")
print("=" * 120)