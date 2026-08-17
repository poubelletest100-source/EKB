from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
import re
import shlex

import pandas as pd
from lxml import etree


ROOT = Path(__file__).resolve().parents[1]

INPUT = (
    ROOT
    / "tests_manual"
    / "test_22d1e"
    / "scope_resolved.csv"
)

XML_NAME = "CL2013R0575EN0210010.0001.xml"

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_22d1f"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

CSV_OUT = (
    OUT_DIR
    / "final_scope_resolution.csv"
)

JSON_OUT = (
    OUT_DIR
    / "summary.json"
)


print("=" * 120)
print("TEST 22d1f — ADJUDICATION FINALE DES SCOPES AMBIGUS")
print("=" * 120)


df = pd.read_csv(
    INPUT,
    dtype=str,
).fillna("")


# =============================================================================
# 1. XML
# =============================================================================

xml_candidates = [
    p
    for p
    in ROOT.rglob(
        XML_NAME
    )
    if p.is_file()
]


if not xml_candidates:

    raise FileNotFoundError(
        XML_NAME
    )


xml_path = xml_candidates[0]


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


def lname(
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


# =============================================================================
# 2. PI DELETED STATE
# =============================================================================

def parse_pi(
    node,
):

    target = (
        getattr(
            node,
            "target",
            "",
        )
        or ""
    ).upper()


    raw = (
        getattr(
            node,
            "text",
            "",
        )
        or ""
    )


    try:

        tokens = shlex.split(
            raw.replace(
                "\r",
                " ",
            ).replace(
                "\n",
                " ",
            ),
            posix=True,
        )

    except Exception:

        tokens = raw.split()


    attrs = {}


    for token in tokens:

        if "=" not in token:
            continue

        key, value = token.split(
            "=",
            1,
        )

        attrs[
            key.strip().upper()
        ] = (
            value
            .strip()
            .strip("\"'")
        )


    return target, attrs


class DeletedState:

    def __init__(
        self,
    ):

        self.frames = []


    @property
    def deleted(
        self,
    ):

        return any(
            str(
                frame.get(
                    "ACTION",
                    "",
                )
            ).upper()
            == "DELETED"

            for frame
            in self.frames
        )


    def consume(
        self,
        node,
    ):

        target, attrs = parse_pi(
            node
        )


        if target == "CLG.MDFO":

            self.frames.append(
                attrs
            )

            return


        if target != "CLG.MDFC":

            return


        close_id = attrs.get(
            "ID"
        )

        close_ref = attrs.get(
            "IDREF"
        )


        for index in range(
            len(
                self.frames
            )
            - 1,
            -1,
            -1,
        ):

            opening = (
                self.frames[
                    index
                ]
            )


            if (
                (
                    close_ref
                    and opening.get(
                        "ID"
                    )
                    == close_ref
                )
                or
                (
                    close_id
                    and opening.get(
                        "IDREF"
                    )
                    == close_id
                )
            ):

                self.frames.pop(
                    index
                )

                return


# =============================================================================
# 3. ACTIVE TEXT
# =============================================================================

def extract_active_text(
    article,
):

    state = DeletedState()

    parts = []


    def append(
        value,
    ):

        if (
            value
            and not state.deleted
        ):

            parts.append(
                value
            )


    def walk(
        node,
    ):

        append(
            node.text
        )


        for child in node:

            if isinstance(
                child,
                etree._ProcessingInstruction,
            ):

                state.consume(
                    child
                )

                append(
                    child.tail
                )

                continue


            if not isinstance(
                child.tag,
                str,
            ):

                append(
                    child.tail
                )

                continue


            if (
                lname(
                    child
                )
                == "NOTE"
            ):

                append(
                    child.tail
                )

                continue


            walk(
                child
            )

            append(
                child.tail
            )


    walk(
        article
    )


    return "".join(
        parts
    )


active_texts = {}


for node in tree.iter():

    if (
        lname(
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
    ).upper()


    active_texts[
        identifier
    ] = extract_active_text(
        node
    )


# =============================================================================
# 4. ACT IDENTITIES
# =============================================================================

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


ANAPHORIC_RE = re.compile(
    r"""
    \bof\s+
    (?:that|the)
    \s+
    (?P<type>
        Regulation
        |
        Directive
        |
        Decision
    )
    \b
    """,
    re.I | re.X,
)


THIS_REG_RE = re.compile(
    r"\bthis\s+Regulation\b",
    re.I,
)


def canonical_act(
    match,
):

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


    if (
        1900
        <= a
        <= 2100
    ):

        year = a
        number = b


    elif (
        1900
        <= b
        <= 2100
    ):

        year = b
        number = a


    else:

        # Anciennes directives :
        # on conserve au moins l'identité brute.
        year = None
        number = None


    return (
        act_type,
        year,
        number,
        match.group(0),
    )


def is_crr(
    act,
):

    if act is None:
        return False


    return (
        act[0]
        == "Regulation"
        and act[1]
        == 2013
        and act[2]
        == 575
    )


# =============================================================================
# 5. NEAREST ANTECEDENT
# =============================================================================

def nearest_explicit_act(
    text,
    position,
    wanted_type,
    window=5000,
):

    start = max(
        0,
        position
        - window,
    )


    fragment = text[
        start:
        position
    ]


    candidates = []


    for match in ACT_RE.finditer(
        fragment
    ):

        act = canonical_act(
            match
        )


        if (
            act[0].lower()
            != wanted_type.lower()
        ):

            continue


        candidates.append(
            (
                match.end(),
                act,
            )
        )


    if not candidates:

        return None


    return max(
        candidates,
        key=lambda value:
            value[0],
    )[1]


# =============================================================================
# 6. FINAL RESOLUTION
# =============================================================================

FINAL_INTERNAL = {
    "INTERNAL_UNQUALIFIED",
    "INTERNAL_THIS_REGULATION",
    "INTERNAL_CURRENT_CRR_EXPLICIT",
}


def resolve_final(
    row,
):

    scope = str(
        row[
            "resolved_scope"
        ]
    )


    if scope not in {
        "AMBIGUOUS_ANAPHORIC_ACT",
        "REVIEW_CONTEXT_BEFORE",
        "AMBIGUOUS_THEREOF",
    }:

        return (
            scope,
            "",
            "",
        )


    source_id = str(
        row[
            "source_xml_id"
        ]
    ).upper()


    text = active_texts.get(
        source_id,
        "",
    )


    try:

        target_offset = int(
            row[
                "target_offset"
            ]
        )

    except Exception:

        return (
            "REVIEW_BAD_OFFSET",
            "",
            "",
        )


    after = str(
        row[
            "after"
        ]
    )


    # -----------------------------------------------------------------
    # REVIEW_CONTEXT_BEFORE
    #
    # Aucun qualificatif local après la citation.
    # L'ancien classement venait seulement d'un acte trouvé AVANT,
    # ce qui s'est révélé trop large.
    # -----------------------------------------------------------------

    if (
        scope
        == "REVIEW_CONTEXT_BEFORE"
    ):

        return (
            "INTERNAL_UNQUALIFIED_FINAL",
            "",
            "no_post_qualifier",
        )


    # -----------------------------------------------------------------
    # THEREOF
    #
    # On ne lie "thereof" à l'Article que s'il est immédiatement après.
    # -----------------------------------------------------------------

    if (
        scope
        == "AMBIGUOUS_THEREOF"
    ):

        thereof_pos = (
            after.lower()
            .find(
                "thereof"
            )
        )


        if (
            thereof_pos
            < 0
            or thereof_pos
            > 15
        ):

            return (
                "INTERNAL_UNQUALIFIED_FINAL",
                "",
                "thereof_not_attached_to_citation",
            )


        # Immediate "thereof":
        # cherche l'acte explicite précédent le plus proche.
        antecedent = nearest_explicit_act(
            text,
            target_offset,
            "Regulation",
        )


        before_fragment = text[
            max(
                0,
                target_offset
                - 400,
            ):
            target_offset
        ]


        if THIS_REG_RE.search(
            before_fragment
        ):

            return (
                "INTERNAL_THIS_REGULATION_FINAL",
                "",
                "immediate_thereof_after_this_regulation",
            )


        if antecedent:

            if is_crr(
                antecedent
            ):

                return (
                    "INTERNAL_CURRENT_CRR_FINAL",
                    str(
                        antecedent
                    ),
                    "immediate_thereof_crr",
                )


            return (
                "EXTERNAL_THEREOF_FINAL",
                str(
                    antecedent
                ),
                "immediate_thereof_external_act",
            )


        return (
            "REVIEW_THEREOF_NO_ANTECEDENT",
            "",
            "",
        )


    # -----------------------------------------------------------------
    # ANAPHORIC ACT
    # -----------------------------------------------------------------

    anaphoric = ANAPHORIC_RE.search(
        after
    )


    if not anaphoric:

        return (
            "REVIEW_ANAPHORIC_PATTERN_NOT_FOUND",
            "",
            "",
        )


    wanted_type = (
        anaphoric.group(
            "type"
        )
        .capitalize()
    )


    antecedent = nearest_explicit_act(
        text,
        target_offset,
        wanted_type,
    )


    if antecedent is None:

        return (
            "REVIEW_ANAPHORIC_NO_ANTECEDENT",
            "",
            wanted_type,
        )


    if is_crr(
        antecedent
    ):

        return (
            "INTERNAL_CURRENT_CRR_ANAPHORIC_FINAL",
            str(
                antecedent
            ),
            wanted_type,
        )


    return (
        "EXTERNAL_ANAPHORIC_FINAL",
        str(
            antecedent
        ),
        wanted_type,
    )


resolved = df.apply(
    resolve_final,
    axis=1,
)


df[
    "final_scope"
] = [
    value[0]
    for value
    in resolved
]


df[
    "final_antecedent"
] = [
    value[1]
    for value
    in resolved
]


df[
    "final_reason"
] = [
    value[2]
    for value
    in resolved
]


# =============================================================================
# 7. FINAL INTERNAL CORE
# =============================================================================

FINAL_INTERNAL_SCOPES = {
    "INTERNAL_UNQUALIFIED",
    "INTERNAL_THIS_REGULATION",
    "INTERNAL_CURRENT_CRR_EXPLICIT",

    "INTERNAL_UNQUALIFIED_FINAL",
    "INTERNAL_THIS_REGULATION_FINAL",
    "INTERNAL_CURRENT_CRR_FINAL",
    "INTERNAL_CURRENT_CRR_ANAPHORIC_FINAL",
}


core = df[
    df[
        "final_scope"
    ].isin(
        FINAL_INTERNAL_SCOPES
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
]


alpha_counts = (
    alpha[
        "notebook_class"
    ]
    .value_counts()
    .to_dict()
)


remaining_review = df[
    df[
        "final_scope"
    ].str.startswith(
        "REVIEW"
    )
]


final_scope_counts = (
    df[
        "final_scope"
    ]
    .value_counts()
    .to_dict()
)


print()
print("=" * 120)
print("FINAL SCOPE")
print("=" * 120)

print(
    final_scope_counts
)


print()
print(
    "Remaining REVIEW :",
    len(
        remaining_review
    ),
)


if len(
    remaining_review
):

    print(
        remaining_review[
            [
                "source_xml_id",
                "full_citation",
                "target",
                "resolved_scope",
                "final_scope",
                "before",
                "after",
            ]
        ].to_string(
            index=False
        )
    )


print()
print("=" * 120)
print("FINAL INTERNAL CORE")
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
    "Alphanumeric :",
    len(
        alpha
    ),
)

print(
    "Alphanumeric classifications :",
    alpha_counts,
)


# =============================================================================
# 8. OUTPUT
# =============================================================================

df.to_csv(
    CSV_OUT,
    index=False,
    encoding="utf-8-sig",
)


summary = {
    "final_scope_counts":
        final_scope_counts,

    "remaining_review":
        len(
            remaining_review
        ),

    "final_internal_core": {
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
# 9. ASSERTIONS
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
print("ASSERTIONS")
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