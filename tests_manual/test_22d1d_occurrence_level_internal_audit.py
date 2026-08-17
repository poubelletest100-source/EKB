from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import csv
import json
import re
import shlex

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]

XML_NAME = "CL2013R0575EN0210010.0001.xml"

ORACLE_FILE = (
    ROOT
    / "tests_manual"
    / "test_22a"
    / "oracle_articles.json"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_22d1d"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

CSV_PATH = OUT_DIR / "occurrence_audit.csv"
SUMMARY_PATH = OUT_DIR / "summary.json"


print("=" * 120)
print("TEST 22d1d — OCCURRENCE-LEVEL INTERNAL REFERENCE AUDIT")
print("=" * 120)


# =============================================================================
# XML
# =============================================================================

xml_candidates = [
    p
    for p in ROOT.rglob(XML_NAME)
    if p.is_file()
]

if not xml_candidates:
    raise FileNotFoundError(XML_NAME)

xml_path = xml_candidates[0]

parser = etree.XMLParser(
    recover=False,
    huge_tree=True,
    remove_blank_text=False,
)

tree = etree.parse(
    str(xml_path),
    parser,
)


def lname(node):

    if not isinstance(
        node.tag,
        str,
    ):
        return ""

    return (
        node.tag
        .rsplit("}", 1)[-1]
        .upper()
    )


# =============================================================================
# ARTICLE INVENTORY
# =============================================================================

oracle = json.loads(
    ORACLE_FILE.read_text(
        encoding="utf-8"
    )
)


def xml_state(item):

    if item["ancestor_deleted"]:
        return "DELETED"

    if item["nested_in_article"]:
        return "NESTED"

    return "ACTIVE"


state_by_xml_id = {
    str(
        x["identifier"]
    ).upper():
        xml_state(x)

    for x in oracle
}


ID_RE = re.compile(
    r"^0*(\d+)([A-Z]*)$",
    re.I,
)


def legal_label(xml_id):

    value = str(
        xml_id
    ).upper()

    m = ID_RE.fullmatch(
        value
    )

    if not m:
        return value

    return (
        str(
            int(m.group(1))
        )
        + m.group(2).upper()
    )


label_to_xml = defaultdict(list)

for xml_id in state_by_xml_id:

    label_to_xml[
        legal_label(xml_id)
    ].append(
        xml_id
    )


collisions = {
    k: v
    for k, v
    in label_to_xml.items()
    if len(v) > 1
}

valid_labels = set(
    label_to_xml
)


def state_for_label(label):

    ids = label_to_xml.get(
        label,
        [],
    )

    if not ids:
        return "UNKNOWN"

    return state_by_xml_id[
        ids[0]
    ]


print()
print(
    "XML ARTICLE IDs :",
    len(state_by_xml_id),
)

print(
    "Legal labels :",
    len(valid_labels),
)

print(
    "Collisions :",
    collisions,
)


# =============================================================================
# PI STATE
# =============================================================================

def parse_pi(node):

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

        k, v = token.split(
            "=",
            1,
        )

        attrs[
            k.strip().upper()
        ] = (
            v.strip()
            .strip("\"'")
        )

    return target, attrs


class PiState:

    def __init__(self):

        self.frames = []


    @property
    def deleted(self):

        return any(
            str(
                f.get(
                    "ACTION",
                    "",
                )
            ).upper()
            == "DELETED"

            for f
            in self.frames
        )


    def consume(self, node):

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

        for i in range(
            len(self.frames) - 1,
            -1,
            -1,
        ):

            opening = self.frames[i]

            if (
                (
                    close_ref
                    and opening.get("ID")
                    == close_ref
                )
                or
                (
                    close_id
                    and opening.get("IDREF")
                    == close_id
                )
            ):

                self.frames.pop(i)
                return


# =============================================================================
# ACTIVE XML TEXT
# =============================================================================

def active_text(article):

    state = PiState()

    parts = []


    def append(value):

        if (
            value
            and not state.deleted
        ):
            parts.append(value)


    def walk(node):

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

            # Même scope que précédemment.
            if lname(child) == "NOTE":

                append(
                    child.tail
                )

                continue

            walk(child)

            append(
                child.tail
            )


    walk(article)

    return "".join(parts)


texts = {}


for node in tree.iter():

    if lname(node) != "ARTICLE":
        continue

    xml_id = str(
        node.get(
            "IDENTIFIER"
        )
        or ""
    ).upper()

    if (
        state_by_xml_id.get(xml_id)
        != "ACTIVE"
    ):
        continue

    texts[
        xml_id
    ] = active_text(node)


print(
    "Active texts :",
    len(texts),
)


# =============================================================================
# VOCABULARY-BOUNDED CITATION GRAMMAR
# =============================================================================

alternation = "|".join(
    re.escape(x)
    for x
    in sorted(
        valid_labels,
        key=lambda x: (
            -len(x),
            x,
        ),
    )
)

ID_TOKEN = rf"(?:{alternation})"

QUALIFIER = r"(?:\s*\([^()]*\))*"

SEPARATOR = r"""
(?:
      \s*,\s*(?:and|or)\s+
    | \s*,\s*
    | \s+(?:and|or|to)\s+
)
"""

ARTICLE_EXPRESSION = re.compile(
    rf"""
    \b
    (?P<prefix>Articles?)
    \s+
    (?P<expression>
        {ID_TOKEN}
        {QUALIFIER}
        (?:
            {SEPARATOR}
            (?:Articles?\s+)?
            {ID_TOKEN}
            {QUALIFIER}
        )*
    )
    (?![A-Za-z0-9])
    """,
    re.I | re.X,
)

ID_INSIDE = re.compile(
    rf"""
    (?<![A-Za-z0-9])
    (?P<id>{ID_TOKEN})
    (?![A-Za-z0-9])
    """,
    re.I | re.X,
)


def parenthesis_spans(text):

    return [
        (
            m.start(),
            m.end(),
        )
        for m
        in re.finditer(
            r"\([^()]*\)",
            text,
        )
    ]


def inside_parentheses(
    position,
    spans,
):

    return any(
        start
        <= position
        < end

        for start, end
        in spans
    )


# =============================================================================
# SCOPE CLASSIFICATION
# =============================================================================

THIS_REG = re.compile(
    r"\bof\s+this\s+Regulation\b",
    re.I,
)

EXTERNAL_AFTER = re.compile(
    r"""
    \bof\s+
    (?:
        that\s+
        |
        the\s+
    )?
    (?:
        European\s+Parliament\s+and\s+of\s+the\s+Council\s+
        |
        Council\s+
        |
        Commission\s+
    )?
    (?:Regulation|Directive|Decision)
    \b
    """,
    re.I | re.X,
)

THEREOF = re.compile(
    r"\bthereof\b",
    re.I,
)

ACT_BEFORE = re.compile(
    r"""
    \b
    (?:Regulation|Directive|Decision)
    \s*
    (?:\([^)]+\)\s*)?
    (?:No\s*)?
    \d{1,4}
    /
    \d{1,4}
    """,
    re.I | re.X,
)

ANAPHORIC_BEFORE = re.compile(
    r"\b(?:that|the)\s+(?:Regulation|Directive|Decision)\b",
    re.I,
)


def local_before(
    text,
    start,
    size=220,
):

    value = text[
        max(
            0,
            start - size,
        ):
        start
    ]

    cut = max(
        value.rfind(";"),
        value.rfind("."),
        value.rfind("\n"),
    )

    if cut >= 0:
        value = value[
            cut + 1:
        ]

    return value


def local_after(
    text,
    end,
    size=220,
):

    value = text[
        end:
        min(
            len(text),
            end + size,
        )
    ]

    cuts = [
        p
        for p in (
            value.find(";"),
            value.find("."),
            value.find("\n"),
        )
        if p >= 0
    ]

    if cuts:

        value = value[
            :min(cuts)
        ]

    return value


def classify_scope(
    text,
    start,
    end,
):

    before = local_before(
        text,
        start,
    )

    after = local_after(
        text,
        end,
    )

    if THIS_REG.search(
        after
    ):

        return (
            "INTERNAL_THIS_REGULATION",
            before,
            after,
        )

    if EXTERNAL_AFTER.search(
        after
    ):

        return (
            "EXTERNAL_AFTER",
            before,
            after,
        )

    if THEREOF.search(
        after
    ):

        return (
            "AMBIGUOUS_THEREOF",
            before,
            after,
        )

    if (
        ACT_BEFORE.search(
            before
        )
        or ANAPHORIC_BEFORE.search(
            before
        )
    ):

        return (
            "EXTERNAL_CONTEXT_BEFORE",
            before,
            after,
        )

    return (
        "INTERNAL_UNQUALIFIED",
        before,
        after,
    )


# =============================================================================
# EXACT NOTEBOOK REGEX
# =============================================================================

NB_EXTERNAL = re.compile(
    r'Articles?\s+([\d,\s()and/]+?)\s+of\s+'
    r'(?:Regulation|Directive)\s+[^\d]*(\d{2,4})/(\d+)',
    re.I,
)

NB_INTERNAL = re.compile(
    r"\bArticle\s+(\d+)",
    re.I,
)


def notebook_matches_preserving_offsets(
    text,
):

    chars = list(text)

    external_spans = []


    for match in NB_EXTERNAL.finditer(
        text
    ):

        external_spans.append(
            (
                match.start(),
                match.end(),
            )
        )

        chars[
            match.start():
            match.end()
        ] = (
            " "
            * (
                match.end()
                - match.start()
            )
        )


    blanked = "".join(
        chars
    )


    matches = []


    for match in NB_INTERNAL.finditer(
        blanked
    ):

        matches.append(
            {
                "match_start":
                    match.start(),

                "target_start":
                    match.start(1),

                "target":
                    match.group(1),

                "matched_text":
                    match.group(0),
            }
        )


    return (
        external_spans,
        matches,
    )


# =============================================================================
# OCCURRENCE-LEVEL AUDIT
# =============================================================================

rows = []


for source_xml_id, text in (
    texts.items()
):

    source_label = legal_label(
        source_xml_id
    )

    _, nb_matches = (
        notebook_matches_preserving_offsets(
            text
        )
    )


    nb_by_target_start = {
        item[
            "target_start"
        ]:
            item

        for item
        in nb_matches
    }


    for citation in (
        ARTICLE_EXPRESSION.finditer(
            text
        )
    ):

        expression = citation.group(
            "expression"
        )

        expr_abs_start = citation.start(
            "expression"
        )

        parentheses = (
            parenthesis_spans(
                expression
            )
        )


        scope, before, after = (
            classify_scope(
                text,
                citation.start(),
                citation.end(),
            )
        )


        for target_match in (
            ID_INSIDE.finditer(
                expression
            )
        ):

            # -------------------------------------------------------------
            # CRITICAL FIX:
            # Article 94(3) -> 94 only.
            # -------------------------------------------------------------

            if inside_parentheses(
                target_match.start(),
                parentheses,
            ):
                continue


            target = (
                target_match.group(
                    "id"
                )
                .upper()
            )


            target_abs_start = (
                expr_abs_start
                + target_match.start()
            )


            target_state = (
                state_for_label(
                    target
                )
            )


            self_reference = (
                target
                == source_label
            )


            nb_match = (
                nb_by_target_start.get(
                    target_abs_start
                )
            )


            nb_raw_target = (
                nb_match[
                    "target"
                ]
                if nb_match
                else ""
            )


            # Faithful notebook _remove_self_ref().
            nb_emitted = (
                nb_raw_target
                if (
                    nb_raw_target
                    and nb_raw_target
                    != source_label
                )
                else ""
            )


            numeric_prefix_match = re.match(
                r"^\d+",
                target,
            )


            numeric_prefix = (
                numeric_prefix_match.group(0)
                if numeric_prefix_match
                else ""
            )


            if not nb_match:

                nb_class = "MISSED"


            elif (
                nb_raw_target.upper()
                == target.upper()
            ):

                if self_reference:

                    nb_class = (
                        "SELF_SUPPRESSED"
                        if not nb_emitted
                        else "SELF_WRONGLY_EMITTED"
                    )

                else:

                    nb_class = "EXACT"


            elif (
                re.search(
                    r"[A-Z]",
                    target,
                    re.I,
                )
                and nb_raw_target
                == numeric_prefix
            ):

                nb_class = (
                    "TRUNCATED_SAME_OCCURRENCE"
                )


            else:

                nb_class = "WRONG_OTHER"


            rows.append(
                {
                    "source_xml_id":
                        source_xml_id,

                    "source_label":
                        source_label,

                    "citation_prefix":
                        citation.group(
                            "prefix"
                        ),

                    "target":
                        target,

                    "target_state":
                        target_state,

                    "self_reference":
                        self_reference,

                    "scope":
                        scope,

                    "target_offset":
                        target_abs_start,

                    "notebook_raw_target":
                        nb_raw_target,

                    "notebook_emitted_target":
                        nb_emitted,

                    "notebook_class":
                        nb_class,

                    "full_citation":
                        citation.group(0),

                    "before":
                        before,

                    "after":
                        after,
                }
            )


# =============================================================================
# CORE HIGH-CONFIDENCE INTERNAL SET
# =============================================================================

internal_scopes = {
    "INTERNAL_THIS_REGULATION",
    "INTERNAL_UNQUALIFIED",
}


core = [
    row
    for row
    in rows
    if (
        row[
            "scope"
        ]
        in internal_scopes
        and row[
            "target_state"
        ]
        == "ACTIVE"
        and not row[
            "self_reference"
        ]
    )
]


self_refs = [
    row
    for row
    in rows
    if (
        row[
            "scope"
        ]
        in internal_scopes
        and row[
            "target_state"
        ]
        == "ACTIVE"
        and row[
            "self_reference"
        ]
    )
]


external = [
    row
    for row
    in rows
    if row[
        "scope"
    ].startswith(
        "EXTERNAL"
    )
]


ambiguous = [
    row
    for row
    in rows
    if row[
        "scope"
    ].startswith(
        "AMBIGUOUS"
    )
]


core_counts = Counter(
    row[
        "notebook_class"
    ]
    for row
    in core
)


alpha_core = [
    row
    for row
    in core
    if re.search(
        r"[A-Z]",
        row[
            "target"
        ],
        re.I,
    )
]


alpha_counts = Counter(
    row[
        "notebook_class"
    ]
    for row
    in alpha_core
)


dangerous_truncations = [
    row
    for row
    in core
    if (
        row[
            "notebook_class"
        ]
        == "TRUNCATED_SAME_OCCURRENCE"
        and row[
            "notebook_emitted_target"
        ]
        in valid_labels
        and state_for_label(
            row[
                "notebook_emitted_target"
            ]
        )
        == "ACTIVE"
    )
]


bad_self_refs = [
    row
    for row
    in self_refs
    if row[
        "notebook_emitted_target"
    ]
]


external_emitted = [
    row
    for row
    in external
    if row[
        "notebook_emitted_target"
    ]
]


print()
print("=" * 120)
print("RESULTATS OCCURRENCE-LEVEL")
print("=" * 120)

print(
    "All citation target occurrences :",
    len(rows),
)

print(
    "Core active internal non-self :",
    len(core),
)

print(
    "Core classifications :",
    dict(core_counts),
)

print()
print(
    "Alphanumeric core occurrences :",
    len(alpha_core),
)

print(
    "Alphanumeric classifications :",
    dict(alpha_counts),
)

print()
print(
    "Dangerous same-occurrence truncations "
    "vers autre ARTICLE actif :",
    len(
        dangerous_truncations
    ),
)

print(
    "Wrongly emitted self references :",
    len(
        bad_self_refs
    ),
)

print(
    "External occurrences emitted as internal :",
    len(
        external_emitted
    ),
)

print(
    "Ambiguous occurrences :",
    len(
        ambiguous
    ),
)


print()
print(
    "Premières troncatures dangereuses :"
)

for row in dangerous_truncations[:40]:

    print(
        " ",
        row[
            "source_xml_id"
        ],
        "| expected=",
        row[
            "target"
        ],
        "| notebook=",
        row[
            "notebook_emitted_target"
        ],
        "|",
        row[
            "full_citation"
        ],
    )


# =============================================================================
# EDGE-LEVEL SECONDARY VIEW
# =============================================================================

oracle_edges = {
    (
        row[
            "source_xml_id"
        ],
        row[
            "target"
        ],
    )
    for row
    in core
}


notebook_exact_edges = {
    (
        row[
            "source_xml_id"
        ],
        row[
            "notebook_emitted_target"
        ],
    )
    for row
    in core
    if row[
        "notebook_emitted_target"
    ]
}


exact_edge_tp = {
    edge
    for edge
    in oracle_edges
    if edge
    in notebook_exact_edges
}


print()
print(
    "Core oracle unique edges :",
    len(
        oracle_edges
    ),
)

print(
    "Exact notebook edge overlap :",
    len(
        exact_edge_tp
    ),
)


# =============================================================================
# WRITE CSV
# =============================================================================

fields = [
    "source_xml_id",
    "source_label",
    "citation_prefix",
    "target",
    "target_state",
    "self_reference",
    "scope",
    "target_offset",
    "notebook_raw_target",
    "notebook_emitted_target",
    "notebook_class",
    "full_citation",
    "before",
    "after",
]


with CSV_PATH.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=fields,
    )

    writer.writeheader()
    writer.writerows(rows)


# =============================================================================
# SUMMARY
# =============================================================================

summary = {
    "vocabulary": {
        "xml_ids":
            len(
                state_by_xml_id
            ),

        "legal_labels":
            len(
                valid_labels
            ),

        "collisions":
            collisions,
    },

    "all_occurrences":
        len(
            rows
        ),

    "scope_counts":
        dict(
            Counter(
                row[
                    "scope"
                ]
                for row
                in rows
            )
        ),

    "core_active_internal_non_self": {
        "occurrences":
            len(
                core
            ),

        "unique_edges":
            len(
                oracle_edges
            ),

        "classifications":
            dict(
                core_counts
            ),
    },

    "alphanumeric_core": {
        "occurrences":
            len(
                alpha_core
            ),

        "unique_edges":
            len(
                {
                    (
                        row[
                            "source_xml_id"
                        ],
                        row[
                            "target"
                        ],
                    )
                    for row
                    in alpha_core
                }
            ),

        "classifications":
            dict(
                alpha_counts
            ),
    },

    "risk": {
        "dangerous_same_occurrence_truncations_to_active_article":
            len(
                dangerous_truncations
            ),

        "wrongly_emitted_self_references":
            len(
                bad_self_refs
            ),

        "external_occurrences_emitted_as_internal":
            len(
                external_emitted
            ),
    },

    "ambiguous_occurrences":
        len(
            ambiguous
        ),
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
# ASSERTIONS
# =============================================================================

checks = {
    "xml_790":
        len(
            state_by_xml_id
        )
        == 790,

    "labels_790":
        len(
            valid_labels
        )
        == 790,

    "collisions_zero":
        len(
            collisions
        )
        == 0,

    "active_texts_737":
        len(
            texts
        )
        == 737,

    "core_nonzero":
        len(
            core
        )
        > 0,

    # Fundamental sanity check:
    # aucun target extrait ne doit être un numéro de paragraphe
    # qui n'est pas lui-même dans la citation d'articles.
    "all_targets_valid_xml_labels":
        all(
            row[
                "target"
            ]
            in valid_labels
            for row
            in rows
        ),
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
    CSV_PATH
)

print(
    SUMMARY_PATH
)

print("=" * 120)
print("FIN")
print("=" * 120)