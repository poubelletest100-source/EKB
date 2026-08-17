from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
import re

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

NATURAL_CSV = (
    ROOT
    / "tests_manual"
    / "test_23a"
    / "natural_act_mentions.csv"
)

RTS_XLSX = (
    ROOT
    / "data"
    / "RTS_links.xlsx"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_23b"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

TARGET_CSV = (
    OUT_DIR
    / "stage1_vs_body_targets.csv"
)

OCCURRENCE_CSV = (
    OUT_DIR
    / "body_occurrence_coverage.csv"
)

SUMMARY_JSON = (
    OUT_DIR
    / "summary.json"
)


ROOT_CELEX = "32013R0575"


print("=" * 120)
print("TEST 23b - STAGE1 CRR VS REFERENCES DU CORPS JURIDIQUE")
print("=" * 120)


# =============================================================================
# 1. INPUTS
# =============================================================================

if not NATURAL_CSV.exists():
    raise FileNotFoundError(
        NATURAL_CSV
    )

if not RTS_XLSX.exists():
    raise FileNotFoundError(
        RTS_XLSX
    )


natural = pd.read_csv(
    NATURAL_CSV,
    dtype=str,
).fillna("")


rts = pd.read_excel(
    RTS_XLSX,
    engine="openpyxl",
    dtype=str,
).fillna("")


print()
print("Natural rows :", len(natural))
print("RTS rows :", len(rts))
print("RTS columns :", list(rts.columns))


# =============================================================================
# 2. NORMALISATION CELEX
# =============================================================================

TYPE_TO_CODE = {
    "Regulation": "R",
    "Directive": "L",
    "Decision": "D",
}


def modern_celex(
    act_type: str,
    year: str,
    number: str,
) -> str:

    code = TYPE_TO_CODE.get(
        act_type
    )

    if not code:
        return ""

    if not year or not number:
        return ""

    try:
        y = int(float(year))
        n = int(float(number))
    except Exception:
        return ""

    return (
        f"3{y:04d}"
        f"{code}"
        f"{n:04d}"
    )


LEGACY_RE = re.compile(
    r"""
    ^
    (?P<type>
        Regulation
        |
        Directive
        |
        Decision
    )
    \|LEGACY\|
    (?P<yy>\d{2})
    /
    (?P<number>\d+)
    /
    (?P<suffix>[A-Z]+)
    $
    """,
    re.I | re.X,
)


def legacy_identity_to_celex(
    identity: str,
) -> str:

    match = LEGACY_RE.fullmatch(
        identity
    )

    if not match:
        return ""

    act_type = (
        match.group(
            "type"
        ).capitalize()
    )

    code = TYPE_TO_CODE.get(
        act_type
    )

    if not code:
        return ""

    yy = int(
        match.group(
            "yy"
        )
    )

    # All legacy references observed here are 20th century.
    year = 1900 + yy

    number = int(
        match.group(
            "number"
        )
    )

    return (
        f"3{year:04d}"
        f"{code}"
        f"{number:04d}"
    )


def natural_row_celex(
    row,
) -> str:

    if str(
        row.get(
            "legacy",
            ""
        )
    ).lower() == "true":

        return legacy_identity_to_celex(
            str(
                row.get(
                    "identity",
                    ""
                )
            )
        )

    return modern_celex(
        str(
            row.get(
                "act_type",
                ""
            )
        ),
        str(
            row.get(
                "year",
                ""
            )
        ),
        str(
            row.get(
                "number",
                ""
            )
        ),
    )


natural[
    "target_celex"
] = natural.apply(
    natural_row_celex,
    axis=1,
)


# =============================================================================
# 3. EXCLUDE CURRENT CRR SELF-MENTIONS
# =============================================================================

body_external = natural[
    natural[
        "target_celex"
    ]
    != ROOT_CELEX
].copy()


body_target_set = {
    value
    for value
    in body_external[
        "target_celex"
    ]
    if value
}


print()
print("=" * 120)
print("1. BODY REFERENCE INVENTORY")
print("=" * 120)

print(
    "External body occurrences :",
    len(
        body_external
    ),
)

print(
    "External body distinct CELEX :",
    len(
        body_target_set
    ),
)


body_type_counts = (
    body_external[
        "act_type"
    ]
    .value_counts()
    .to_dict()
)


print(
    "By act type :",
    body_type_counts,
)


# =============================================================================
# 4. CRR STAGE1 DIRECT RELATED TARGETS
# =============================================================================

required_cols = {
    "CELEX",
    "Related_to_CELEX",
}


missing_cols = (
    required_cols
    - set(
        rts.columns
    )
)


if missing_cols:

    raise RuntimeError(
        "Colonnes RTS manquantes : "
        + ", ".join(
            sorted(
                missing_cols
            )
        )
    )


def normalize_celex_cell(
    value,
) -> str:

    value = str(
        value
        or ""
    ).strip().upper()

    value = re.sub(
        r"\.0$",
        "",
        value,
    )

    return value


rts[
    "_source_celex"
] = rts[
    "CELEX"
].map(
    normalize_celex_cell
)


rts[
    "_related_celex"
] = rts[
    "Related_to_CELEX"
].map(
    normalize_celex_cell
)


crr_rows = rts[
    rts[
        "_source_celex"
    ]
    == ROOT_CELEX
].copy()


stage1_target_set = {
    value
    for value
    in crr_rows[
        "_related_celex"
    ]
    if value
}


print()
print("=" * 120)
print("2. STAGE1 CRR")
print("=" * 120)

print(
    "CRR RTS rows :",
    len(
        crr_rows
    ),
)

print(
    "CRR Stage1 distinct Related_to_CELEX :",
    len(
        stage1_target_set
    ),
)


# =============================================================================
# 5. SET COMPARISON
# =============================================================================

intersection = (
    body_target_set
    & stage1_target_set
)

body_only = (
    body_target_set
    - stage1_target_set
)

stage1_only = (
    stage1_target_set
    - body_target_set
)


print()
print("=" * 120)
print("3. SET COMPARISON")
print("=" * 120)

print(
    "Body targets :",
    len(
        body_target_set
    ),
)

print(
    "Stage1 targets :",
    len(
        stage1_target_set
    ),
)

print(
    "Intersection :",
    len(
        intersection
    ),
)

print(
    "Body-only :",
    len(
        body_only
    ),
)

print(
    "Stage1-only :",
    len(
        stage1_only
    ),
)


body_target_coverage = (
    100.0
    * len(
        intersection
    )
    / len(
        body_target_set
    )
    if body_target_set
    else 0.0
)


print(
    "Body target coverage by Stage1 % :",
    round(
        body_target_coverage,
        2,
    ),
)


# =============================================================================
# 6. OCCURRENCE COVERAGE
# =============================================================================

body_external[
    "covered_by_stage1"
] = (
    body_external[
        "target_celex"
    ].isin(
        stage1_target_set
    )
)


covered_occurrences = int(
    body_external[
        "covered_by_stage1"
    ].sum()
)


occurrence_coverage = (
    100.0
    * covered_occurrences
    / len(
        body_external
    )
    if len(
        body_external
    )
    else 0.0
)


print()
print(
    "Body occurrences covered by Stage1 :",
    covered_occurrences,
    "/",
    len(
        body_external
    ),
)

print(
    "Body occurrence coverage % :",
    round(
        occurrence_coverage,
        2,
    ),
)


# =============================================================================
# 7. TARGET LEDGER
# =============================================================================

all_targets = sorted(
    body_target_set
    | stage1_target_set
)


target_rows = []


for celex in all_targets:

    body_rows = body_external[
        body_external[
            "target_celex"
        ]
        == celex
    ]


    stage_rows = crr_rows[
        crr_rows[
            "_related_celex"
        ]
        == celex
    ]


    if (
        celex
        in intersection
    ):

        relation_class = (
            "BOTH"
        )

    elif (
        celex
        in body_target_set
    ):

        relation_class = (
            "BODY_ONLY"
        )

    else:

        relation_class = (
            "STAGE1_ONLY"
        )


    target_rows.append(
        {
            "target_celex":
                celex,

            "relation_class":
                relation_class,

            "body_occurrences":
                len(
                    body_rows
                ),

            "body_source_articles":
                body_rows[
                    "source_article"
                ].nunique()
                if len(
                    body_rows
                )
                else 0,

            "body_example":
                (
                    body_rows.iloc[0][
                        "matched_text"
                    ]
                    if len(
                        body_rows
                    )
                    else ""
                ),

            "stage1_occurrences":
                len(
                    stage_rows
                ),

            "stage1_example_url":
                (
                    stage_rows.iloc[0][
                        "Related_to_URL"
                    ]
                    if (
                        len(
                            stage_rows
                        )
                        and "Related_to_URL"
                        in stage_rows.columns
                    )
                    else ""
                ),
        }
    )


target_df = pd.DataFrame(
    target_rows
)


target_df.to_csv(
    TARGET_CSV,
    index=False,
    encoding="utf-8-sig",
)


body_external.to_csv(
    OCCURRENCE_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 8. PRINT IMPORTANT DIFFERENCES
# =============================================================================

print()
print("=" * 120)
print("4. BODY-ONLY TARGETS")
print("=" * 120)


for celex in sorted(
    body_only
):

    rows = body_external[
        body_external[
            "target_celex"
        ]
        == celex
    ]

    example = (
        rows.iloc[0][
            "matched_text"
        ]
        if len(
            rows
        )
        else ""
    )

    print(
        " ",
        celex,
        "| occurrences=",
        len(
            rows
        ),
        "|",
        example,
    )


print()
print("=" * 120)
print("5. INTERSECTION")
print("=" * 120)


for celex in sorted(
    intersection
):

    body_rows = body_external[
        body_external[
            "target_celex"
        ]
        == celex
    ]

    stage_rows = crr_rows[
        crr_rows[
            "_related_celex"
        ]
        == celex
    ]

    print(
        " ",
        celex,
        "| body=",
        len(
            body_rows
        ),
        "| stage1=",
        len(
            stage_rows
        ),
    )


# =============================================================================
# 9. SUMMARY
# =============================================================================

summary = {
    "root_celex":
        ROOT_CELEX,

    "body_external": {
        "occurrences":
            len(
                body_external
            ),

        "distinct_targets":
            len(
                body_target_set
            ),

        "act_type_counts":
            body_type_counts,
    },

    "stage1_crr": {
        "rows":
            len(
                crr_rows
            ),

        "distinct_related_targets":
            len(
                stage1_target_set
            ),
    },

    "comparison": {
        "intersection_targets":
            len(
                intersection
            ),

        "body_only_targets":
            len(
                body_only
            ),

        "stage1_only_targets":
            len(
                stage1_only
            ),

        "body_target_coverage_by_stage1_percent":
            body_target_coverage,

        "body_occurrences_covered_by_stage1":
            covered_occurrences,

        "body_occurrence_coverage_by_stage1_percent":
            occurrence_coverage,

        "intersection_values":
            sorted(
                intersection
            ),

        "body_only_values":
            sorted(
                body_only
            ),

        "stage1_only_values":
            sorted(
                stage1_only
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
# 10. ASSERTIONS
# =============================================================================

checks = {
    "natural_input_nonzero":
        len(
            natural
        )
        > 0,

    "rts_input_nonzero":
        len(
            rts
        )
        > 0,

    "crr_stage1_rows_nonzero":
        len(
            crr_rows
        )
        > 0,

    "body_external_nonzero":
        len(
            body_external
        )
        > 0,

    "body_targets_nonzero":
        len(
            body_target_set
        )
        > 0,

    "classification_complete":
        (
            len(
                intersection
            )
            + len(
                body_only
            )
        )
        == len(
            body_target_set
        ),
}


print()
print("=" * 120)
print("6. ASSERTIONS")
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
    "Target ledger :",
    TARGET_CSV,
)

print(
    "Occurrence ledger :",
    OCCURRENCE_CSV,
)

print("=" * 120)
print("FIN")
print("=" * 120)