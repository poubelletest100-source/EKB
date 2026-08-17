from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
import re

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

INPUT = (
    ROOT
    / "tests_manual"
    / "test_22d1d"
    / "occurrence_audit.csv"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_22d1e"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

CSV_OUT = (
    OUT_DIR
    / "scope_resolved.csv"
)

JSON_OUT = (
    OUT_DIR
    / "summary.json"
)


print("=" * 120)
print("TEST 22d1e — RESOLUTION DU SCOPE DES REFERENCES")
print("=" * 120)


df = pd.read_csv(
    INPUT,
    dtype=str,
).fillna("")


# =============================================================================
# MARKERS
# =============================================================================

PATTERNS = [
    (
        "INTERNAL_THIS_REGULATION",
        re.compile(
            r"\bof\s+this\s+Regulation\b",
            re.I,
        ),
    ),

    (
        "EXTERNAL_ANAPHORIC",
        re.compile(
            r"\bof\s+(?:that|the)\s+"
            r"(?:Regulation|Directive|Decision)\b",
            re.I,
        ),
    ),

    (
        "EXTERNAL_EXPLICIT",
        re.compile(
            r"""
            \bof\s+
            (?:
                Council\s+
                |
                Commission\s+
            )?
            (?:
                Regulation
                |
                Directive
                |
                Decision
            )
            \b
            """,
            re.I | re.X,
        ),
    ),

    (
        "AMBIGUOUS_THEREOF",
        re.compile(
            r"\bthereof\b",
            re.I,
        ),
    ),
]


ACT_RE = re.compile(
    r"""
    \b
    (?P<type>
        Regulation
        |
        Directive
        |
        Decision
    )
    \s*
    (?:\([^)]+\)\s*)?
    (?:No\s*)?
    (?P<a>\d{1,4})
    /
    (?P<b>\d{1,4})
    (?:/[A-Z]+)?
    """,
    re.I | re.X,
)


def canonical_act(
    value,
):

    match = ACT_RE.search(
        value
    )

    if not match:
        return None


    act_type = (
        match.group(
            "type"
        )
        .capitalize()
    )

    a = int(
        match.group(
            "a"
        )
    )

    b = int(
        match.group(
            "b"
        )
    )


    if 1900 <= a <= 2100:

        year = a
        number = b

    elif 1900 <= b <= 2100:

        year = b
        number = a

    else:

        return (
            act_type,
            None,
            None,
        )


    return (
        act_type,
        year,
        number,
    )


def is_current_crr(
    act,
):

    return (
        act
        == (
            "Regulation",
            2013,
            575,
        )
    )


# =============================================================================
# NEAREST QUALIFIER
# =============================================================================

def nearest_marker(
    after,
):

    candidates = []


    for marker_type, pattern in (
        PATTERNS
    ):

        match = pattern.search(
            after
        )

        if match:

            candidates.append(
                (
                    match.start(),
                    marker_type,
                    match.group(0),
                )
            )


    if not candidates:

        return None


    return min(
        candidates,
        key=lambda value:
            value[0],
    )


# =============================================================================
# FINAL CLASSIFICATION
# =============================================================================

def resolve_scope(
    row,
):

    after = str(
        row[
            "after"
        ]
    )

    before = str(
        row[
            "before"
        ]
    )


    nearest = nearest_marker(
        after
    )


    if nearest:

        position, marker_type, marker = (
            nearest
        )


        # -------------------------------------------------------------
        # Explicit Regulation / Directive / Decision
        # -------------------------------------------------------------

        if marker_type == "EXTERNAL_EXPLICIT":

            local_after = after[
                position:
                position + 160
            ]


            act = canonical_act(
                local_after
            )


            if (
                act is not None
                and is_current_crr(
                    act
                )
            ):

                return (
                    "INTERNAL_CURRENT_CRR_EXPLICIT",
                    marker,
                    str(
                        act
                    ),
                )


            return (
                "EXTERNAL_EXPLICIT",
                marker,
                str(
                    act
                ),
            )


        # -------------------------------------------------------------
        # this Regulation
        # -------------------------------------------------------------

        if (
            marker_type
            == "INTERNAL_THIS_REGULATION"
        ):

            return (
                "INTERNAL_THIS_REGULATION",
                marker,
                "",
            )


        # -------------------------------------------------------------
        # that/the Regulation/Directive/Decision
        #
        # On ne devine PAS l'antécédent.
        # -------------------------------------------------------------

        if (
            marker_type
            == "EXTERNAL_ANAPHORIC"
        ):

            return (
                "AMBIGUOUS_ANAPHORIC_ACT",
                marker,
                "",
            )


        if (
            marker_type
            == "AMBIGUOUS_THEREOF"
        ):

            return (
                "AMBIGUOUS_THEREOF",
                marker,
                "",
            )


    # -----------------------------------------------------------------
    # Pas de qualificatif après la citation.
    #
    # INTERNAL_UNQUALIFIED est conservé.
    #
    # EXTERNAL_CONTEXT_BEFORE n'est PAS automatiquement déclaré
    # externe : ce test antérieur était trop large.
    # On le met en REVIEW.
    # -----------------------------------------------------------------

    original = str(
        row[
            "scope"
        ]
    )


    if (
        original
        == "INTERNAL_UNQUALIFIED"
    ):

        return (
            "INTERNAL_UNQUALIFIED",
            "",
            "",
        )


    if (
        original
        == "EXTERNAL_CONTEXT_BEFORE"
    ):

        return (
            "REVIEW_CONTEXT_BEFORE",
            "",
            "",
        )


    if (
        original
        == "AMBIGUOUS_THEREOF"
    ):

        return (
            "AMBIGUOUS_THEREOF",
            "",
            "",
        )


    return (
        "REVIEW_NO_LOCAL_QUALIFIER",
        "",
        "",
    )


resolved = df.apply(
    resolve_scope,
    axis=1,
)


df[
    "resolved_scope"
] = [
    value[0]
    for value
    in resolved
]


df[
    "nearest_marker"
] = [
    value[1]
    for value
    in resolved
]


df[
    "resolved_act"
] = [
    value[2]
    for value
    in resolved
]


# =============================================================================
# HIGH-CONFIDENCE INTERNAL
# =============================================================================

INTERNAL_SCOPES = {
    "INTERNAL_UNQUALIFIED",
    "INTERNAL_THIS_REGULATION",
    "INTERNAL_CURRENT_CRR_EXPLICIT",
}


core = df[
    df[
        "resolved_scope"
    ].isin(
        INTERNAL_SCOPES
    )
    & (
        df[
            "target_state"
        ]
        == "ACTIVE"
    )
    & (
        df[
            "self_reference"
        ]
        == "False"
    )
].copy()


core_counts = (
    core[
        "notebook_class"
    ]
    .value_counts()
    .to_dict()
)


alpha = core[
    core[
        "target"
    ].str.contains(
        r"[A-Z]",
        regex=True,
        na=False,
    )
].copy()


alpha_counts = (
    alpha[
        "notebook_class"
    ]
    .value_counts()
    .to_dict()
)


dangerous_alpha = alpha[
    alpha[
        "notebook_class"
    ]
    == "TRUNCATED_SAME_OCCURRENCE"
].copy()


# Pour rester conservateur ici,
# on garde comme "dangerous" celles déjà démontrées
# par T22d1d via émission d'une cible numérique non vide.
dangerous_alpha = dangerous_alpha[
    dangerous_alpha[
        "notebook_emitted_target"
    ]
    != ""
]


# =============================================================================
# EXTERNAL FALSE INTERNAL
# =============================================================================

external = df[
    df[
        "resolved_scope"
    ]
    == "EXTERNAL_EXPLICIT"
].copy()


external_emitted = external[
    external[
        "notebook_emitted_target"
    ]
    != ""
]


# =============================================================================
# DIFF ORIGINAL → RESOLVED
# =============================================================================

changed = df[
    df[
        "scope"
    ]
    != df[
        "resolved_scope"
    ]
]


print()
print("=" * 120)
print("1. RESOLVED SCOPE")
print("=" * 120)

print(
    dict(
        Counter(
            df[
                "resolved_scope"
            ]
        )
    )
)


print()
print(
    "Scope changed rows :",
    len(
        changed
    ),
)


print()
print("=" * 120)
print("2. HIGH-CONFIDENCE INTERNAL CORE")
print("=" * 120)

print(
    "Occurrences :",
    len(
        core
    ),
)

print(
    "Classifications :",
    core_counts,
)


print()
print(
    "Alphanumeric occurrences :",
    len(
        alpha
    ),
)

print(
    "Alphanumeric classifications :",
    alpha_counts,
)


print()
print("=" * 120)
print("3. EXTERNAL EXPLICIT EMITTED AS INTERNAL")
print("=" * 120)

print(
    "Explicit external occurrences :",
    len(
        external
    ),
)

print(
    "Emitted by notebook internal regex :",
    len(
        external_emitted
    ),
)


print()
print("=" * 120)
print("4. REVIEW / AMBIGUOUS")
print("=" * 120)


review_counts = (
    df[
        df[
            "resolved_scope"
        ].str.startswith(
            (
                "REVIEW",
                "AMBIGUOUS",
            )
        )
    ][
        "resolved_scope"
    ]
    .value_counts()
    .to_dict()
)


print(
    review_counts
)


# =============================================================================
# WRITE
# =============================================================================

df.to_csv(
    CSV_OUT,
    index=False,
    encoding="utf-8-sig",
)


summary = {
    "scope_counts":
        dict(
            Counter(
                df[
                    "resolved_scope"
                ]
            )
        ),

    "scope_changed_rows":
        len(
            changed
        ),

    "high_confidence_internal": {
        "occurrences":
            len(
                core
            ),

        "classifications":
            core_counts,
    },

    "alphanumeric": {
        "occurrences":
            len(
                alpha
            ),

        "classifications":
            alpha_counts,
    },

    "external_explicit": {
        "occurrences":
            len(
                external
            ),

        "emitted_as_internal":
            len(
                external_emitted
            ),
    },

    "review_counts":
        review_counts,
}


JSON_OUT.write_text(
    json.dumps(
        summary,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# =============================================================================
# ASSERTIONS
# =============================================================================

checks = {
    "rows_3516":
        len(
            df
        )
        == 3516,

    "alpha_605_preserved":
        len(
            alpha
        )
        == 605,

    "alpha_exact_zero":
        alpha_counts.get(
            "EXACT",
            0,
        )
        == 0,

    "alpha_truncated_463":
        alpha_counts.get(
            "TRUNCATED_SAME_OCCURRENCE",
            0,
        )
        == 463,

    "alpha_missed_142":
        alpha_counts.get(
            "MISSED",
            0,
        )
        == 142,
}


print()
print("=" * 120)
print("5. ASSERTIONS")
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
    CSV_OUT
)

print(
    JSON_OUT
)

print("=" * 120)
print("FIN")
print("=" * 120)