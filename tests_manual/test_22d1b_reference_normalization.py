from __future__ import annotations

from collections import Counter
from pathlib import Path
import csv
import json
import re
import shlex

import pandas as pd
from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]

EXPECTED_XML = "CL2013R0575EN0210010.0001.xml"

ORACLE_FILE = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22a"
    / "oracle_articles.json"
)

EXTERNAL_FILE = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22d1"
    / "external_reference_candidates.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22d1b"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

SUMMARY_PATH = (
    OUTPUT_DIR
    / "summary.json"
)

INTERNAL_CSV = (
    OUTPUT_DIR
    / "internal_reference_comparison.csv"
)


print("=" * 120)
print("TEST 22d1b — NORMALISATION EXTERNE + REFERENCES INTERNES BORNEES PAR LE XML")
print("=" * 120)


# =============================================================================
# 1. EXTERNAL REFERENCE LEDGER FROM T22d1
# =============================================================================

df_ext = pd.read_csv(
    EXTERNAL_FILE,
    dtype=str,
)


df_ext[
    "notebook_span_overlap"
] = (
    df_ext[
        "notebook_span_overlap"
    ]
    .astype(str)
    .str.lower()
    .eq("true")
)


notebook_ext = df_ext[
    df_ext[
        "notebook_span_overlap"
    ]
].copy()


print()
print("=" * 120)
print("1. REFERENCES EXTERNES — ORIENTATION")
print("=" * 120)

print(
    "Broad occurrences :",
    len(
        df_ext
    ),
)

print(
    "Notebook overlap occurrences :",
    len(
        notebook_ext
    ),
)


orientation_counts = (
    notebook_ext[
        "orientation"
    ]
    .value_counts(
        dropna=False
    )
    .to_dict()
)


print(
    "Notebook orientations :",
    orientation_counts,
)


# =============================================================================
# 2. TARGETS EXTERNES NORMALISES
# =============================================================================

resolved_broad = (
    df_ext[
        df_ext[
            "year"
        ].notna()
        & df_ext[
            "number"
        ].notna()
    ]
)


resolved_notebook = (
    notebook_ext[
        notebook_ext[
            "year"
        ].notna()
        & notebook_ext[
            "number"
        ].notna()
    ]
)


broad_targets = {
    (
        str(
            row.act_type
        ),
        str(
            row.year
        ),
        str(
            row.number
        ),
    )
    for row
    in resolved_broad.itertuples()
}


notebook_normalized_targets = {
    (
        str(
            row.act_type
        ),
        str(
            row.year
        ),
        str(
            row.number
        ),
    )
    for row
    in resolved_notebook.itertuples()
}


broad_only_targets = sorted(
    broad_targets
    - notebook_normalized_targets
)


print()
print("=" * 120)
print("2. ACTES DISTINCTS NORMALISES")
print("=" * 120)

print(
    "Broad resolved targets :",
    len(
        broad_targets
    ),
)

print(
    "Notebook normalized targets :",
    len(
        notebook_normalized_targets
    ),
)

print(
    "Broad-only resolved targets :",
    len(
        broad_only_targets
    ),
)


for item in broad_only_targets:

    print(
        " ",
        item,
    )


# =============================================================================
# 3. WRONG ORIENTATION NOTEBOOK
# =============================================================================

wrong_orientation_rows = (
    notebook_ext[
        notebook_ext[
            "orientation"
        ]
        == "NUMBER_YEAR"
    ]
)


ambiguous_orientation_rows = (
    notebook_ext[
        notebook_ext[
            "orientation"
        ]
        == "AMBIGUOUS"
    ]
)


print()
print("=" * 120)
print("3. ORIENTATION NOTEBOOK")
print("=" * 120)

print(
    "Correct YEAR_NUMBER occurrences :",
    orientation_counts.get(
        "YEAR_NUMBER",
        0,
    ),
)

print(
    "NUMBER_YEAR mal orientables par le notebook :",
    len(
        wrong_orientation_rows
    ),
)

print(
    "Ambiguous :",
    len(
        ambiguous_orientation_rows
    ),
)


print()
print(
    "Exemples NUMBER_YEAR :"
)


for row in (
    wrong_orientation_rows
    .head(
        20
    )
    .itertuples()
):

    print(
        " ",
        row.source_article,
        "|",
        row.matched_text,
        "| canonique =",
        f"{row.act_type} {row.year}/{row.number}",
    )


# =============================================================================
# 4. LOAD XML + ORACLE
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


oracle = json.loads(
    ORACLE_FILE.read_text(
        encoding="utf-8"
    )
)


def state_of(
    item,
):

    if item[
        "ancestor_deleted"
    ]:

        return "DELETED"

    if item[
        "nested_in_article"
    ]:

        return "NESTED"

    return "ACTIVE"


oracle_state = {
    str(
        item[
            "identifier"
        ]
    ).upper():
        state_of(
            item
        )

    for item
    in oracle
}


valid_ids = set(
    oracle_state
)


active_ids = {
    article_id
    for article_id, state
    in oracle_state.items()
    if state
    == "ACTIVE"
}


alphanumeric_valid_ids = {
    article_id
    for article_id
    in valid_ids
    if re.fullmatch(
        r"\d+[A-Z]+",
        article_id,
        re.IGNORECASE,
    )
}


print()
print("=" * 120)
print("4. ARTICLE IDENTIFIER XML")
print("=" * 120)

print(
    "Valid ARTICLE ids :",
    len(
        valid_ids
    ),
)

print(
    "Active ids :",
    len(
        active_ids
    ),
)

print(
    "Alphanumeric ids :",
    len(
        alphanumeric_valid_ids
    ),
)

print(
    sorted(
        alphanumeric_valid_ids
    ),
)


# =============================================================================
# 5. PI PARSER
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


    return (
        target,
        attrs,
    )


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
# 6. ACTIVE ARTICLE TEXT
# =============================================================================

def extract_active_text(
    article,
):

    state = DeletedState()

    parts = []


    def append(
        text,
    ):

        if (
            text
            and not state.deleted
        ):

            parts.append(
                text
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
                local_name(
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
    ).upper()


    if identifier not in active_ids:

        continue


    active_texts[
        identifier
    ] = extract_active_text(
        node
    )


print()
print(
    "Active texts :",
    len(
        active_texts
    ),
)


# =============================================================================
# 7. EXACT NOTEBOOK REGEXES
# =============================================================================

REGEX_ARTICLE_OF_EXT = re.compile(
    r'Articles?\s+([\d,\s()and/]+?)\s+of\s+'
    r'(?:Regulation|Directive)\s+[^\d]*(\d{2,4})/(\d+)',
    re.IGNORECASE,
)


REGEX_ARTICLE_INTERNAL = re.compile(
    r'\bArticle\s+(\d+)',
    re.IGNORECASE,
)


# =============================================================================
# 8. XML-BOUNDED INTERNAL ARTICLE REFERENCES
#
# Le vocabulaire possible vient directement des IDENTIFIER XML.
#
# On trie par longueur pour que 325AZ soit testé avant 325A / 325.
#
# Le negative lookahead est critique :
#
#     Article 104aReclassification
#
# ne doit PAS devenir une référence 104A, car le caractère suivant
# appartient au titre concaténé.
# =============================================================================

id_alternation = "|".join(
    re.escape(
        value
    )
    for value
    in sorted(
        valid_ids,
        key=lambda value: (
            -len(
                value
            ),
            value,
        ),
    )
)


ID_TOKEN = (
    rf"(?:{id_alternation})"
)


ARTICLE_LIST_PATTERN = re.compile(
    rf"""
    \b
    Articles?
    \s+
    (?P<expression>
        {ID_TOKEN}
        (?:\s*\([^)]*\))?
        (?:
            \s*
            (?:
                ,
                |
                and
                |
                to
            )
            \s*
            (?:Article\s+)?
            {ID_TOKEN}
            (?:\s*\([^)]*\))?
        )*
    )
    (?![A-Za-z0-9])
    """,
    re.IGNORECASE
    | re.VERBOSE,
)


ID_IN_EXPRESSION = re.compile(
    rf"""
    (?<![A-Za-z0-9])
    (?P<id>{ID_TOKEN})
    (?![A-Za-z0-9])
    """,
    re.IGNORECASE
    | re.VERBOSE,
)


internal_rows = []


for source_article, text in (
    active_texts.items()
):

    # Même règle conceptuelle que le notebook :
    # retirer les références externes qu'il reconnaît avant
    # extraction des références internes.
    text_internal = (
        REGEX_ARTICLE_OF_EXT.sub(
            "",
            text,
        )
    )


    for match in (
        ARTICLE_LIST_PATTERN.finditer(
            text_internal
        )
    ):

        full = match.group(
            0
        )

        expression = match.group(
            "expression"
        )


        for id_match in (
            ID_IN_EXPRESSION.finditer(
                expression
            )
        ):

            target = (
                id_match.group(
                    "id"
                )
                .upper()
            )


            # Ce que la regex notebook ferait si elle rencontrait
            # explicitement "Article <target>".
            synthetic = (
                "Article "
                + target
            )


            nb = (
                REGEX_ARTICLE_INTERNAL.search(
                    synthetic
                )
            )


            notebook_capture = (
                nb.group(
                    1
                )
                if nb
                else ""
            )


            target_numeric = (
                re.fullmatch(
                    r"\d+",
                    target,
                )
                is not None
            )


            exact_capture = (
                notebook_capture.upper()
                == target.upper()
            )


            truncated = (
                not target_numeric
                and notebook_capture
                and notebook_capture.upper()
                != target.upper()
            )


            internal_rows.append(
                {
                    "source_article":
                        source_article,

                    "target_article":
                        target,

                    "target_state":
                        oracle_state.get(
                            target,
                            "UNKNOWN",
                        ),

                    "target_numeric":
                        target_numeric,

                    "notebook_capture":
                        notebook_capture,

                    "notebook_exact":
                        exact_capture,

                    "notebook_truncated":
                        truncated,

                    "full_expression":
                        full,

                    "context":
                        text_internal[
                            max(
                                0,
                                match.start()
                                - 120,
                            ):
                            min(
                                len(
                                    text_internal
                                ),
                                match.end()
                                + 180,
                            )
                        ],
                }
            )


# =============================================================================
# 9. INTERNAL RESULTS
# =============================================================================

print()
print("=" * 120)
print("5. REFERENCES INTERNES BORNEES PAR XML")
print("=" * 120)


print(
    "Occurrences valid-ID :",
    len(
        internal_rows
    ),
)


numeric_rows = [
    row
    for row
    in internal_rows
    if row[
        "target_numeric"
    ]
]


alpha_rows = [
    row
    for row
    in internal_rows
    if not row[
        "target_numeric"
    ]
]


truncated_rows = [
    row
    for row
    in internal_rows
    if row[
        "notebook_truncated"
    ]
]


print(
    "Numeric targets :",
    len(
        numeric_rows
    ),
)

print(
    "Alphanumeric targets :",
    len(
        alpha_rows
    ),
)

print(
    "Notebook truncated :",
    len(
        truncated_rows
    ),
)


print(
    "Distinct alphanumeric targets :",
    len(
        {
            row[
                "target_article"
            ]
            for row
            in alpha_rows
        }
    ),
)


print()
print(
    "Exemples tronqués :"
)


for row in (
    truncated_rows[:50]
):

    print(
        " ",
        "source=",
        row[
            "source_article"
        ],
        "| attendu=",
        row[
            "target_article"
        ],
        "| notebook=",
        row[
            "notebook_capture"
        ],
        "| state=",
        row[
            "target_state"
        ],
    )


# =============================================================================
# 10. CHECK HEADER FALSE POSITIVES
# =============================================================================

bad_heading_like = [
    row
    for row
    in internal_rows
    if re.search(
        r"[A-Za-z]{4,}$",
        row[
            "target_article"
        ],
    )
]


print()
print("=" * 120)
print("6. CONTROLE ANTI-HEADING")
print("=" * 120)

print(
    "Heading-like ARTICLE IDs :",
    len(
        bad_heading_like
    ),
)


# =============================================================================
# 11. WRITE INTERNAL CSV
# =============================================================================

fieldnames = [
    "source_article",
    "target_article",
    "target_state",
    "target_numeric",
    "notebook_capture",
    "notebook_exact",
    "notebook_truncated",
    "full_expression",
    "context",
]


with INTERNAL_CSV.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as handle:

    writer = csv.DictWriter(
        handle,
        fieldnames=fieldnames,
    )

    writer.writeheader()

    writer.writerows(
        internal_rows
    )


# =============================================================================
# 12. SUMMARY
# =============================================================================

summary = {
    "external": {
        "broad_occurrences":
            len(
                df_ext
            ),

        "notebook_overlap_occurrences":
            len(
                notebook_ext
            ),

        "notebook_orientation_counts":
            orientation_counts,

        "wrong_number_year_occurrences":
            len(
                wrong_orientation_rows
            ),

        "ambiguous_occurrences":
            len(
                ambiguous_orientation_rows
            ),

        "broad_resolved_targets":
            len(
                broad_targets
            ),

        "notebook_normalized_resolved_targets":
            len(
                notebook_normalized_targets
            ),

        "broad_only_resolved_targets":
            len(
                broad_only_targets
            ),

        "broad_only_targets":
            broad_only_targets,
    },

    "internal": {
        "valid_xml_article_ids":
            len(
                valid_ids
            ),

        "valid_active_article_ids":
            len(
                active_ids
            ),

        "valid_alphanumeric_article_ids":
            sorted(
                alphanumeric_valid_ids
            ),

        "reference_occurrences":
            len(
                internal_rows
            ),

        "numeric_occurrences":
            len(
                numeric_rows
            ),

        "alphanumeric_occurrences":
            len(
                alpha_rows
            ),

        "alphanumeric_distinct_targets":
            sorted(
                {
                    row[
                        "target_article"
                    ]
                    for row
                    in alpha_rows
                }
            ),

        "notebook_truncated_occurrences":
            len(
                truncated_rows
            ),

        "notebook_truncated_distinct_targets":
            sorted(
                {
                    row[
                        "target_article"
                    ]
                    for row
                    in truncated_rows
                }
            ),
    },
}


SUMMARY_PATH.write_text(
    json.dumps(
        summary,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# =============================================================================
# 13. ASSERTIONS
# =============================================================================

checks = {
    "broad_625":
        len(
            df_ext
        )
        == 625,

    "notebook_overlap_308":
        len(
            notebook_ext
        )
        == 308,

    "notebook_year_number_197":
        orientation_counts.get(
            "YEAR_NUMBER",
            0,
        )
        == 197,

    "notebook_number_year_104":
        orientation_counts.get(
            "NUMBER_YEAR",
            0,
        )
        == 104,

    "notebook_ambiguous_7":
        orientation_counts.get(
            "AMBIGUOUS",
            0,
        )
        == 7,

    "broad_targets_48":
        len(
            broad_targets
        )
        == 48,

    "notebook_normalized_targets_30":
        len(
            notebook_normalized_targets
        )
        == 30,

    "broad_only_targets_18":
        len(
            broad_only_targets
        )
        == 18,

    "xml_articles_790":
        len(
            valid_ids
        )
        == 790,

    "active_articles_737":
        len(
            active_ids
        )
        == 737,

    "active_texts_737":
        len(
            active_texts
        )
        == 737,

    "heading_false_positive_zero":
        len(
            bad_heading_like
        )
        == 0,
}


print()
print("=" * 120)
print("7. ASSERTIONS")
print("=" * 120)


for key, value in (
    checks.items()
):

    print(
        key,
        "=>",
        "PASS"
        if value
        else "FAIL",
    )


print()
print("=" * 120)
print("8. OUTPUTS")
print("=" * 120)

print(
    "Summary :",
    SUMMARY_PATH,
)

print(
    "Internal :",
    INTERNAL_CSV,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)