from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import csv
import json
import re
import shlex
import sys

from bs4 import BeautifulSoup
from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from modules import xml_parser


EXPECTED_XML = "CL2013R0575EN0210010.0001.xml"

ORACLE_FILE = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22a"
    / "oracle_articles.json"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22d1c"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

SUMMARY_PATH = (
    OUTPUT_DIR
    / "summary.json"
)

ORACLE_CSV = (
    OUTPUT_DIR
    / "oracle_internal_references.csv"
)

NOTEBOOK_CSV = (
    OUTPUT_DIR
    / "notebook_internal_references.csv"
)

DIFF_CSV = (
    OUTPUT_DIR
    / "internal_reference_diff.csv"
)


print("=" * 120)
print("TEST 22d1c — AUDIT EXACT DES REFERENCES INTERNES NOTEBOOK")
print("=" * 120)


# =============================================================================
# 1. XML
# =============================================================================

candidates = [
    path
    for path in PROJECT_ROOT.rglob(
        EXPECTED_XML
    )
    if path.is_file()
]

if not candidates:
    raise FileNotFoundError(
        EXPECTED_XML
    )

xml_path = candidates[0]

print()
print(
    "XML :",
    xml_path,
)


parser = etree.XMLParser(
    recover=False,
    huge_tree=True,
    remove_blank_text=False,
)

tree = etree.parse(
    str(xml_path),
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


# =============================================================================
# 2. ORACLE ARTICLE STATE
# =============================================================================

oracle_records = json.loads(
    ORACLE_FILE.read_text(
        encoding="utf-8"
    )
)


def article_state(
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


state_by_xml_id = {
    str(
        item[
            "identifier"
        ]
    ).upper():
        article_state(
            item
        )

    for item
    in oracle_records
}


# =============================================================================
# 3. NORMALISATION IDENTIFIER XML -> LABEL JURIDIQUE
#
# 004   -> 4
# 005A  -> 5A
# 092A  -> 92A
# 325AZ -> 325AZ
# =============================================================================

ID_RE = re.compile(
    r"^0*(\d+)([A-Z]*)$",
    re.IGNORECASE,
)


def legal_label(
    xml_identifier,
):

    value = str(
        xml_identifier
        or ""
    ).upper()


    match = ID_RE.fullmatch(
        value
    )


    if not match:
        return value


    number = str(
        int(
            match.group(
                1
            )
        )
    )


    suffix = (
        match.group(
            2
        )
        .upper()
    )


    return (
        number
        + suffix
    )


label_to_xml_ids = defaultdict(
    list
)


for xml_id in (
    state_by_xml_id
):

    label_to_xml_ids[
        legal_label(
            xml_id
        )
    ].append(
        xml_id
    )


label_collisions = {
    label:
        ids

    for label, ids
    in label_to_xml_ids.items()

    if len(
        ids
    ) > 1
}


valid_labels = set(
    label_to_xml_ids
)


active_labels = {
    legal_label(
        xml_id
    )
    for xml_id, state
    in state_by_xml_id.items()
    if state
    == "ACTIVE"
}


print()
print("=" * 120)
print("1. VOCABULAIRE ARTICLE")
print("=" * 120)

print(
    "XML ARTICLE IDs :",
    len(
        state_by_xml_id
    ),
)

print(
    "Labels juridiques uniques :",
    len(
        valid_labels
    ),
)

print(
    "Labels actifs :",
    len(
        active_labels
    ),
)

print(
    "Collisions normalisation :",
    len(
        label_collisions
    ),
)

if label_collisions:
    print(
        label_collisions
    )


# =============================================================================
# 4. PI STATE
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
# 5. XML ACTIVE TEXT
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


xml_active_text = {}


for node in tree.iter():

    if (
        local_name(
            node
        )
        != "ARTICLE"
    ):

        continue


    xml_id = str(
        node.get(
            "IDENTIFIER"
        )
        or ""
    ).upper()


    if (
        state_by_xml_id.get(
            xml_id
        )
        != "ACTIVE"
    ):

        continue


    xml_active_text[
        xml_id
    ] = extract_active_text(
        node
    )


print()
print(
    "XML active texts :",
    len(
        xml_active_text
    ),
)


# =============================================================================
# 6. EKB TEXT
# =============================================================================

xml_content = xml_path.read_text(
    encoding="utf-8"
)


soup = BeautifulSoup(
    xml_content,
    "lxml",
)


ekb_document = xml_parser.RegDocument(
    soup
)


ekb_dump = ekb_document.dump()


ekb_text_by_xml_id = {}


for item in ekb_dump:

    xml_id = str(
        item.get(
            "metadata",
            {}
        ).get(
            "Article_number",
            ""
        )
    ).upper()


    if (
        state_by_xml_id.get(
            xml_id
        )
        != "ACTIVE"
    ):

        continue


    ekb_text_by_xml_id[
        xml_id
    ] = item.get(
        "text",
        ""
    )


print(
    "EKB active texts :",
    len(
        ekb_text_by_xml_id
    ),
)


# =============================================================================
# 7. NOTEBOOK EXACT REGEX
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


def notebook_internal_refs(
    text,
    current_article_label,
):

    text_internal = (
        REGEX_ARTICLE_OF_EXT.sub(
            "",
            text,
        )
    )


    refs = []


    for match in (
        REGEX_ARTICLE_INTERNAL.finditer(
            text_internal
        )
    ):

        num = match.group(
            1
        )


        if num != "0":

            refs.append(
                {
                    "target":
                        num,

                    "start":
                        match.start(),

                    "end":
                        match.end(),

                    "matched_text":
                        match.group(
                            0
                        ),
                }
            )


    # Notebook _remove_self_ref()
    refs = [
        item
        for item in refs
        if item[
            "target"
        ]
        != current_article_label
    ]


    return (
        text_internal,
        refs,
    )


# =============================================================================
# 8. XML-BOUNDED ORACLE CANDIDATES
# =============================================================================

# Important :
# labels déjà normalisés juridiquement, donc 5A au lieu de 005A.

id_alternation = "|".join(
    re.escape(
        value
    )
    for value
    in sorted(
        valid_labels,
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


EXTERNAL_AFTER = re.compile(
    r"""
    \b
    of
    \s+
    (?:
        the
        \s+
    )?
    (?:
        Council
        \s+
        |
        Commission
        \s+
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
    re.IGNORECASE
    | re.VERBOSE,
)


THIS_REGULATION_AFTER = re.compile(
    r"\bof\s+this\s+Regulation\b",
    re.IGNORECASE,
)


def classify_scope(
    text,
    end,
):

    following = text[
        end:
        min(
            len(
                text
            ),
            end + 180,
        )
    ]


    if THIS_REGULATION_AFTER.search(
        following
    ):

        return (
            "INTERNAL_THIS_REGULATION"
        )


    if EXTERNAL_AFTER.search(
        following
    ):

        return (
            "EXPLICIT_EXTERNAL"
        )


    return (
        "INTERNAL_UNQUALIFIED"
    )


oracle_rows = []


for source_xml_id, text in (
    xml_active_text.items()
):

    source_label = legal_label(
        source_xml_id
    )


    for match in (
        ARTICLE_LIST_PATTERN.finditer(
            text
        )
    ):

        expression = match.group(
            "expression"
        )


        scope = classify_scope(
            text,
            match.end(),
        )


        target_labels = [
            id_match.group(
                "id"
            ).upper()

            for id_match
            in ID_IN_EXPRESSION.finditer(
                expression
            )
        ]


        for target_label in target_labels:

            # auto-ref exclue comme dans notebook
            if (
                target_label
                == source_label
            ):

                continue


            target_xml_ids = (
                label_to_xml_ids.get(
                    target_label,
                    []
                )
            )


            target_state = (
                state_by_xml_id.get(
                    target_xml_ids[0],
                    "UNKNOWN",
                )
                if target_xml_ids
                else "UNKNOWN"
            )


            oracle_rows.append(
                {
                    "source_xml_id":
                        source_xml_id,

                    "source_label":
                        source_label,

                    "target_label":
                        target_label,

                    "target_state":
                        target_state,

                    "scope":
                        scope,

                    "full_expression":
                        match.group(
                            0
                        ),

                    "context":
                        text[
                            max(
                                0,
                                match.start()
                                - 120,
                            ):
                            min(
                                len(
                                    text
                                ),
                                match.end()
                                + 220,
                            )
                        ],
                }
            )


# =============================================================================
# 9. HIGH-CONFIDENCE INTERNAL ORACLE
# =============================================================================

internal_oracle_rows = [
    row
    for row
    in oracle_rows
    if row[
        "scope"
    ]
    in {
        "INTERNAL_THIS_REGULATION",
        "INTERNAL_UNQUALIFIED",
    }
]


external_candidate_rows = [
    row
    for row
    in oracle_rows
    if row[
        "scope"
    ]
    == "EXPLICIT_EXTERNAL"
]


oracle_edges = {
    (
        row[
            "source_xml_id"
        ],
        row[
            "target_label"
        ],
    )
    for row
    in internal_oracle_rows
}


print()
print("=" * 120)
print("2. ORACLE INTERNE")
print("=" * 120)

print(
    "Candidate occurrences :",
    len(
        oracle_rows
    ),
)

print(
    "Internal occurrences :",
    len(
        internal_oracle_rows
    ),
)

print(
    "Explicit external occurrences exclues :",
    len(
        external_candidate_rows
    ),
)

print(
    "Internal unique edges :",
    len(
        oracle_edges
    ),
)


# =============================================================================
# 10. NOTEBOOK REAL OUTPUT
# =============================================================================

notebook_rows = []


for source_xml_id, text in (
    ekb_text_by_xml_id.items()
):

    source_label = legal_label(
        source_xml_id
    )


    text_internal, refs = (
        notebook_internal_refs(
            text,
            source_label,
        )
    )


    for item in refs:

        target = item[
            "target"
        ]


        target_exists = (
            target
            in valid_labels
        )


        target_state = "UNKNOWN"


        if target_exists:

            target_xml_ids = (
                label_to_xml_ids[
                    target
                ]
            )

            target_state = (
                state_by_xml_id[
                    target_xml_ids[
                        0
                    ]
                ]
            )


        notebook_rows.append(
            {
                "source_xml_id":
                    source_xml_id,

                "source_label":
                    source_label,

                "target_label":
                    target,

                "target_exists_xml":
                    target_exists,

                "target_state":
                    target_state,

                "matched_text":
                    item[
                        "matched_text"
                    ],

                "context":
                    text_internal[
                        max(
                            0,
                            item[
                                "start"
                            ]
                            - 120,
                        ):
                        min(
                            len(
                                text_internal
                            ),
                            item[
                                "end"
                            ]
                            + 180,
                        )
                    ],
            }
        )


notebook_edges = {
    (
        row[
            "source_xml_id"
        ],
        row[
            "target_label"
        ],
    )
    for row
    in notebook_rows
}


print()
print("=" * 120)
print("3. NOTEBOOK EXACT")
print("=" * 120)

print(
    "Raw occurrences :",
    len(
        notebook_rows
    ),
)

print(
    "Unique edges :",
    len(
        notebook_edges
    ),
)


# =============================================================================
# 11. EDGE COMPARISON
# =============================================================================

tp_edges = sorted(
    oracle_edges
    & notebook_edges
)


fn_edges = sorted(
    oracle_edges
    - notebook_edges
)


fp_edges = sorted(
    notebook_edges
    - oracle_edges
)


plausible_wrong_edges = [
    edge
    for edge in fp_edges
    if edge[
        1
    ] in valid_labels
]


dangling_edges = [
    edge
    for edge in fp_edges
    if edge[
        1
    ] not in valid_labels
]


alphanumeric_oracle_edges = {
    edge
    for edge in oracle_edges
    if re.search(
        r"[A-Z]",
        edge[
            1
        ],
        re.IGNORECASE,
    )
}


alphanumeric_tp = (
    alphanumeric_oracle_edges
    & notebook_edges
)


alphanumeric_fn = (
    alphanumeric_oracle_edges
    - notebook_edges
)


print()
print("=" * 120)
print("4. EDGE METRICS")
print("=" * 120)

print(
    "TP edges :",
    len(
        tp_edges
    ),
)

print(
    "FN edges :",
    len(
        fn_edges
    ),
)

print(
    "FP edges :",
    len(
        fp_edges
    ),
)

print(
    "FP vers ARTICLE existant :",
    len(
        plausible_wrong_edges
    ),
)

print(
    "FP vers cible inexistante :",
    len(
        dangling_edges
    ),
)

print(
    "Oracle alphanumeric edges :",
    len(
        alphanumeric_oracle_edges
    ),
)

print(
    "Alphanumeric TP :",
    len(
        alphanumeric_tp
    ),
)

print(
    "Alphanumeric FN :",
    len(
        alphanumeric_fn
    ),
)


# =============================================================================
# 12. TRUNCATION PAIRS
#
# Cherche explicitement :
# oracle target = 325AZ
# notebook edge = 325
# =============================================================================

truncation_pairs = []


for (
    source_xml_id,
    target_label,
) in sorted(
    alphanumeric_fn
):

    numeric_prefix_match = re.match(
        r"^(\d+)",
        target_label,
    )


    if not numeric_prefix_match:
        continue


    numeric_prefix = (
        numeric_prefix_match.group(
            1
        )
    )


    false_edge = (
        source_xml_id,
        numeric_prefix,
    )


    if false_edge in notebook_edges:

        truncation_pairs.append(
            {
                "source_xml_id":
                    source_xml_id,

                "expected_target":
                    target_label,

                "notebook_target":
                    numeric_prefix,

                "notebook_target_exists":
                    numeric_prefix
                    in valid_labels,

                "notebook_target_state":
                    (
                        state_by_xml_id[
                            label_to_xml_ids[
                                numeric_prefix
                            ][0]
                        ]
                        if numeric_prefix
                        in label_to_xml_ids
                        else "UNKNOWN"
                    ),
            }
        )


print()
print("=" * 120)
print("5. TRONCATURES DEMONTREES")
print("=" * 120)

print(
    "Truncation pairs :",
    len(
        truncation_pairs
    ),
)


for item in (
    truncation_pairs[:50]
):

    print(
        " ",
        "source=",
        item[
            "source_xml_id"
        ],
        "| attendu=",
        item[
            "expected_target"
        ],
        "| notebook=",
        item[
            "notebook_target"
        ],
        "| target_exists=",
        item[
            "notebook_target_exists"
        ],
        "| target_state=",
        item[
            "notebook_target_state"
        ],
    )


# =============================================================================
# 13. WRITE ORACLE CSV
# =============================================================================

oracle_fields = [
    "source_xml_id",
    "source_label",
    "target_label",
    "target_state",
    "scope",
    "full_expression",
    "context",
]


with ORACLE_CSV.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as handle:

    writer = csv.DictWriter(
        handle,
        fieldnames=oracle_fields,
    )

    writer.writeheader()

    writer.writerows(
        oracle_rows
    )


# =============================================================================
# 14. WRITE NOTEBOOK CSV
# =============================================================================

notebook_fields = [
    "source_xml_id",
    "source_label",
    "target_label",
    "target_exists_xml",
    "target_state",
    "matched_text",
    "context",
]


with NOTEBOOK_CSV.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as handle:

    writer = csv.DictWriter(
        handle,
        fieldnames=notebook_fields,
    )

    writer.writeheader()

    writer.writerows(
        notebook_rows
    )


# =============================================================================
# 15. DIFF CSV
# =============================================================================

diff_rows = []


for source, target in tp_edges:

    diff_rows.append(
        {
            "classification":
                "TP",

            "source_xml_id":
                source,

            "target_label":
                target,
        }
    )


for source, target in fn_edges:

    diff_rows.append(
        {
            "classification":
                "FN",

            "source_xml_id":
                source,

            "target_label":
                target,
        }
    )


for source, target in plausible_wrong_edges:

    diff_rows.append(
        {
            "classification":
                "FP_EXISTING_ARTICLE",

            "source_xml_id":
                source,

            "target_label":
                target,
        }
    )


for source, target in dangling_edges:

    diff_rows.append(
        {
            "classification":
                "FP_UNKNOWN_ARTICLE",

            "source_xml_id":
                source,

            "target_label":
                target,
        }
    )


with DIFF_CSV.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as handle:

    writer = csv.DictWriter(
        handle,
        fieldnames=[
            "classification",
            "source_xml_id",
            "target_label",
        ],
    )

    writer.writeheader()

    writer.writerows(
        diff_rows
    )


# =============================================================================
# 16. SUMMARY
# =============================================================================

summary = {
    "vocabulary": {
        "xml_article_ids":
            len(
                state_by_xml_id
            ),

        "legal_labels":
            len(
                valid_labels
            ),

        "active_labels":
            len(
                active_labels
            ),

        "normalization_collisions":
            label_collisions,
    },

    "oracle": {
        "all_candidate_occurrences":
            len(
                oracle_rows
            ),

        "internal_occurrences":
            len(
                internal_oracle_rows
            ),

        "explicit_external_excluded":
            len(
                external_candidate_rows
            ),

        "unique_internal_edges":
            len(
                oracle_edges
            ),

        "alphanumeric_internal_edges":
            len(
                alphanumeric_oracle_edges
            ),
    },

    "notebook": {
        "raw_occurrences":
            len(
                notebook_rows
            ),

        "unique_edges":
            len(
                notebook_edges
            ),
    },

    "comparison": {
        "tp_edges":
            len(
                tp_edges
            ),

        "fn_edges":
            len(
                fn_edges
            ),

        "fp_edges":
            len(
                fp_edges
            ),

        "fp_existing_article":
            len(
                plausible_wrong_edges
            ),

        "fp_unknown_article":
            len(
                dangling_edges
            ),

        "alphanumeric_tp":
            len(
                alphanumeric_tp
            ),

        "alphanumeric_fn":
            len(
                alphanumeric_fn
            ),

        "demonstrated_truncation_pairs":
            truncation_pairs,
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
# 17. ASSERTIONS STRUCTURELLES
# =============================================================================

checks = {
    "xml_articles_790":
        len(
            state_by_xml_id
        )
        == 790,

    "active_articles_737":
        len(
            active_labels
        )
        == 737,

    "xml_active_text_737":
        len(
            xml_active_text
        )
        == 737,

    "ekb_active_text_737":
        len(
            ekb_text_by_xml_id
        )
        == 737,

    "normalization_collision_zero":
        len(
            label_collisions
        )
        == 0,

    "oracle_internal_nonzero":
        len(
            oracle_edges
        )
        > 0,

    "notebook_internal_nonzero":
        len(
            notebook_edges
        )
        > 0,
}


print()
print("=" * 120)
print("6. ASSERTIONS")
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
print("7. OUTPUTS")
print("=" * 120)

print(
    "Summary :",
    SUMMARY_PATH,
)

print(
    "Oracle :",
    ORACLE_CSV,
)

print(
    "Notebook :",
    NOTEBOOK_CSV,
)

print(
    "Diff :",
    DIFF_CSV,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)