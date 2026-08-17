from __future__ import annotations

from collections import Counter
from pathlib import Path
import csv
import inspect
import json
import re
import shlex
import sys

from lxml import etree


# =============================================================================
# PATHS
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT),
)

import modules.chunking as rkb_chunking


OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_23a"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


SUMMARY_JSON = (
    OUT_DIR
    / "summary.json"
)

NATURAL_CSV = (
    OUT_DIR
    / "natural_act_mentions.csv"
)

CELEX_CSV = (
    OUT_DIR
    / "rkb_celex_mentions.csv"
)


XML_NAME = (
    "CL2013R0575EN0210010.0001.xml"
)

ORACLE_PATH = (
    ROOT
    / "tests_manual"
    / "test_22a"
    / "oracle_articles.json"
)


print("=" * 120)
print("TEST 23a - AUDIT BASELINE DES REFERENCES RKB")
print("=" * 120)


# =============================================================================
# 1. RUNTIME CONTRACT
# =============================================================================

print()
print("=" * 120)
print("1. CONTRAT RUNTIME RKB")
print("=" * 120)


chunking_module_path = Path(
    inspect.getfile(
        rkb_chunking
    )
)


print(
    "chunking module :",
    chunking_module_path,
)


required_runtime_attrs = [
    "_CELEX_REGEX",
    "_parse_celex_string",
    "extract_external_references",
    "chunk_document",
]


runtime_attr_presence = {
    name: hasattr(
        rkb_chunking,
        name,
    )
    for name
    in required_runtime_attrs
}


print(
    "Required runtime attrs :",
    runtime_attr_presence,
)


missing_runtime_attrs = [
    name
    for name, present
    in runtime_attr_presence.items()
    if not present
]


if missing_runtime_attrs:

    raise RuntimeError(
        "Attributs RKB runtime manquants : "
        + ", ".join(
            missing_runtime_attrs
        )
    )


rkb_celex_regex = (
    rkb_chunking
    ._CELEX_REGEX
)


rkb_pattern = (
    rkb_celex_regex
    .pattern
)


print(
    "RKB _CELEX_REGEX :",
    repr(
        rkb_pattern
    ),
)


# Current runtime uses _CODE_TO_TYPE.
# Historical versions may have used another name.
# We introspect rather than assume.

type_map_name = None
rkb_type_map = {}


if hasattr(
    rkb_chunking,
    "_CODE_TO_TYPE",
):

    type_map_name = (
        "_CODE_TO_TYPE"
    )

    rkb_type_map = dict(
        getattr(
            rkb_chunking,
            "_CODE_TO_TYPE",
        )
    )


elif hasattr(
    rkb_chunking,
    "_REGULATION_TYPE_MAP",
):

    type_map_name = (
        "_REGULATION_TYPE_MAP"
    )

    rkb_type_map = dict(
        getattr(
            rkb_chunking,
            "_REGULATION_TYPE_MAP",
        )
    )


print(
    "RKB type map name :",
    type_map_name,
)

print(
    "RKB type map :",
    rkb_type_map,
)


# Show exact runtime parser behavior on representative CELEX values.

runtime_parse_samples = {}


for sample in [
    "32013R0575",
    "32013L0036",
    "32021D1753",
]:

    try:

        runtime_parse_samples[
            sample
        ] = (
            rkb_chunking
            ._parse_celex_string(
                sample
            )
        )

    except Exception as exc:

        runtime_parse_samples[
            sample
        ] = (
            "ERROR",
            repr(
                exc
            ),
        )


print(
    "RKB parse samples :",
    runtime_parse_samples,
)


module_source = inspect.getsource(
    rkb_chunking
)


# Diagnostic only:
# do not conclude from the name alone.
has_internal_parser = bool(
    re.search(
        r"""
        def\s+
        (?:
            extract_
            |
            parse_
            |
            process_
        )
        [A-Za-z0-9_]*
        internal
        """,
        module_source,
        re.I | re.X,
    )
)


has_links_literal = bool(
    re.search(
        r"""
        ["']
        links
        ["']
        \s*:
        """,
        module_source,
        re.I | re.X,
    )
)


has_references_literal = bool(
    re.search(
        r"""
        ["']
        references
        ["']
        \s*:
        """,
        module_source,
        re.I | re.X,
    )
)


print(
    "Internal-reference function name detected :",
    has_internal_parser,
)

print(
    "'links' field generation detected :",
    has_links_literal,
)

print(
    "'references' field generation detected :",
    has_references_literal,
)


# =============================================================================
# 2. ARTICLE ORACLE
# =============================================================================

if not ORACLE_PATH.exists():

    raise FileNotFoundError(
        f"Oracle T22a introuvable : {ORACLE_PATH}"
    )


oracle = json.loads(
    ORACLE_PATH.read_text(
        encoding="utf-8"
    )
)


def oracle_state(
    row: dict,
) -> str:

    if row.get(
        "ancestor_deleted"
    ):

        return "DELETED"


    if row.get(
        "nested_in_article"
    ):

        return "NESTED"


    return "ACTIVE"


state_by_xml_id = {
    str(
        row[
            "identifier"
        ]
    ).upper():
        oracle_state(
            row
        )

    for row
    in oracle
}


LABEL_RE = re.compile(
    r"^0*(\d+)([A-Z]*)$",
    re.I,
)


def legal_label(
    value: object,
) -> str:

    value = str(
        value
        or ""
    ).strip().upper()


    value = re.sub(
        r"^ARTICLE\s+",
        "",
        value,
        flags=re.I,
    )


    match = LABEL_RE.fullmatch(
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


state_by_label = {}


for xml_id, state in (
    state_by_xml_id.items()
):

    state_by_label[
        legal_label(
            xml_id
        )
    ] = state


xml_state_counts = Counter(
    state_by_xml_id.values()
)


print()
print("=" * 120)
print("2. ORACLE ARTICLE")
print("=" * 120)


print(
    "XML ARTICLE IDs :",
    len(
        state_by_xml_id
    ),
)

print(
    "Article states :",
    dict(
        xml_state_counts
    ),
)


# =============================================================================
# 3. LOCATE XML
# =============================================================================

xml_candidates = [
    path
    for path
    in ROOT.rglob(
        XML_NAME
    )
    if path.is_file()
]


if not xml_candidates:

    raise FileNotFoundError(
        XML_NAME
    )


# Prefer the frozen pre-fullrun package used by previous audits.

xml_candidates.sort(
    key=lambda path:
        (
            "input_before_fullrun_20260814_2005"
            not in str(
                path
            ),

            len(
                str(
                    path
                )
            ),

            str(
                path
            ),
        )
)


xml_path = (
    xml_candidates[0]
)


print()
print(
    "XML selected :",
    xml_path,
)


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
) -> str:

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
# 4. FORMEX MODIFICATION STATE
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
            value.strip()
            .strip("\"'")
        )


    return target, attrs


class ModificationState:

    def __init__(
        self,
    ):

        self.frames = []


    @property
    def deleted(
        self,
    ) -> bool:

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
    ) -> None:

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


            matches = (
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
            )


            if matches:

                self.frames.pop(
                    index
                )

                return


# =============================================================================
# 5. ACTIVE XML TEXT
# =============================================================================

def extract_active_text(
    article,
) -> str:

    state = ModificationState()

    parts = []


    def append(
        value,
    ) -> None:

        if (
            value
            and not state.deleted
        ):

            parts.append(
                value
            )


    def walk(
        node,
    ) -> None:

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


            # Same scope as the previous independent XML oracle.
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


    active_texts[
        xml_id
    ] = extract_active_text(
        node
    )


print()
print(
    "Active XML article texts :",
    len(
        active_texts
    ),
)


# =============================================================================
# 6. LOCATE THE RKB STAGE-3 JSON
# =============================================================================

def is_stage3_payload(
    payload,
) -> tuple[
    bool,
    int,
]:

    if not isinstance(
        payload,
        list,
    ):

        return (
            False,
            0,
        )


    docs = [
        item
        for item
        in payload
        if (
            isinstance(
                item,
                dict,
            )
            and "text"
            in item
            and "metadata"
            in item
        )
    ]


    return (
        len(
            docs
        )
        >= 700,
        len(
            docs
        ),
    )


json_candidates = []


preferred_roots = [
    (
        ROOT
        / "data"
        / "input_before_fullrun_20260814_2005"
        / "02013R0575-20260626"
    ),

    (
        ROOT
        / "data"
        / "input"
        / "02013R0575-20260626"
    ),

    (
        ROOT
        / "data"
        / "input"
        / "32013R0575"
    ),

    (
        ROOT
        / "data"
    ),
]


seen_json_paths = set()


for base in preferred_roots:

    if not base.exists():
        continue


    for path in base.rglob(
        "*.json"
    ):

        resolved = path.resolve()


        if resolved in seen_json_paths:

            continue


        seen_json_paths.add(
            resolved
        )


        if (
            "_chunked"
            in path.name.lower()
        ):

            continue


        if (
            "test_"
            in str(
                path
            ).lower()
            and "tests_manual"
            in str(
                path
            ).lower()
        ):

            continue


        try:

            payload = json.loads(
                path.read_text(
                    encoding="utf-8"
                )
            )

        except Exception:

            continue


        valid, doc_count = (
            is_stage3_payload(
                payload
            )
        )


        if not valid:

            continue


        json_candidates.append(
            (
                path,
                payload,
                doc_count,
            )
        )


if not json_candidates:

    raise RuntimeError(
        "Impossible de trouver le JSON Stage-3 CRR."
    )


json_candidates.sort(
    key=lambda item:
        (
            "input_before_fullrun_20260814_2005"
            not in str(
                item[0]
            ),

            "02013R0575-20260626"
            not in str(
                item[0]
            ),

            -item[2],

            len(
                str(
                    item[0]
                )
            ),
        )
)


json_path, rkb_docs, rkb_doc_count = (
    json_candidates[0]
)


print()
print("=" * 120)
print("3. RKB STAGE-3 INPUT")
print("=" * 120)


print(
    "RKB Stage-3 JSON :",
    json_path,
)

print(
    "RKB objects :",
    len(
        rkb_docs
    ),
)

print(
    "Objects with text+metadata :",
    rkb_doc_count,
)


# =============================================================================
# 7. EXECUTE REAL RKB REFERENCE EXTRACTION
# =============================================================================

rkb_refs = (
    rkb_chunking
    .extract_external_references(
        json_path
    )
)


print()
print("=" * 120)
print("4. RKB REAL REFERENCE EXTRACTION")
print("=" * 120)


print(
    "RKB discovered target tuples :",
    len(
        rkb_refs
    ),
)


for ref in sorted(
    rkb_refs,
    key=lambda value:
        (
            str(
                value[0]
            ),
            int(
                value[1]
            ),
            int(
                value[2]
            ),
        ),
):

    print(
        " ",
        ref,
    )


# =============================================================================
# 8. MANUAL REPLAY OF THE EXACT RKB REGEX
# =============================================================================

manual_rkb_refs = set()

json_celex_rows = []


ARTICLE_METADATA_KEYS = [
    "Article_number",
    "article_number",
    "Article",
    "article",
    "ARTICLE",
    "article_id",
    "Article_id",
    "identifier",
    "IDENTIFIER",
]


def metadata_article(
    doc: dict,
) -> str:

    metadata = doc.get(
        "metadata",
        {}
    )


    if not isinstance(
        metadata,
        dict,
    ):

        return ""


    for key in ARTICLE_METADATA_KEYS:

        value = metadata.get(
            key
        )


        if (
            value is not None
            and str(
                value
            ).strip()
        ):

            return str(
                value
            )


    # Diagnostic fallback:
    # find any key containing "article".

    for key, value in (
        metadata.items()
    ):

        if (
            "article"
            in str(
                key
            ).lower()
            and value is not None
            and str(
                value
            ).strip()
        ):

            return str(
                value
            )


    return ""


for doc_index, doc in enumerate(
    rkb_docs
):

    if not isinstance(
        doc,
        dict,
    ):

        continue


    text = str(
        doc.get(
            "text",
            ""
        )
        or ""
    )


    article_raw = (
        metadata_article(
            doc
        )
    )


    article_label = (
        legal_label(
            article_raw
        )
    )


    article_state_value = (
        state_by_label.get(
            article_label,
            "NON_ARTICLE_OR_UNKNOWN",
        )
    )


    for match in (
        rkb_celex_regex.finditer(
            text
        )
    ):

        # Runtime regex has one capture group with the CELEX.
        celex = (
            match.group(1)
            .upper()
        )


        parsed = (
            rkb_chunking
            ._parse_celex_string(
                celex
            )
        )


        if parsed is not None:

            manual_rkb_refs.add(
                parsed
            )


        json_celex_rows.append(
            {
                "view":
                    "RKB_JSON",

                "doc_index":
                    doc_index,

                "source_article_raw":
                    article_raw,

                "source_article":
                    article_label,

                "article_state":
                    article_state_value,

                "celex":
                    celex,

                "supported_by_rkb":
                    True,

                "start":
                    match.start(),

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
                            + 120,
                        )
                    ],
            }
        )


print()
print(
    "Manual exact-regex target tuples :",
    len(
        manual_rkb_refs
    ),
)

print(
    "Function == manual replay :",
    rkb_refs
    == manual_rkb_refs,
)


# =============================================================================
# 9. LITERAL CELEX IN ACTIVE XML
# =============================================================================

# Independent broad CELEX inventory.
# It deliberately accepts any act-type letter A-Z at this stage.
# RKB support is evaluated separately.

BROAD_CELEX_RE = re.compile(
    r"""
    (?<![A-Za-z0-9])
    (?:CELEX:)?
    (?P<celex>
        3\d{4}[A-Z]\d+
    )
    (?![A-Za-z0-9])
    """,
    re.I | re.X,
)


active_celex_rows = []


for xml_id, text in (
    active_texts.items()
):

    source_label = (
        legal_label(
            xml_id
        )
    )


    for match in (
        BROAD_CELEX_RE.finditer(
            text
        )
    ):

        celex = (
            match.group(
                "celex"
            )
            .upper()
        )


        supported = bool(
            rkb_celex_regex.fullmatch(
                celex
            )
        )


        parsed_by_rkb = None


        if supported:

            try:

                parsed_by_rkb = (
                    rkb_chunking
                    ._parse_celex_string(
                        celex
                    )
                )

            except Exception:

                parsed_by_rkb = None


        active_celex_rows.append(
            {
                "view":
                    "ACTIVE_XML",

                "doc_index":
                    "",

                "source_article_raw":
                    xml_id,

                "source_article":
                    source_label,

                "article_state":
                    "ACTIVE",

                "celex":
                    celex,

                "supported_by_rkb":
                    supported,

                "start":
                    match.start(),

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
                            + 120,
                        )
                    ],
            }
        )


active_literal_celex_set = {
    row[
        "celex"
    ]
    for row
    in active_celex_rows
}


active_literal_supported_set = {
    row[
        "celex"
    ]
    for row
    in active_celex_rows
    if row[
        "supported_by_rkb"
    ]
}


# =============================================================================
# 10. NATURAL ACT MENTION INVENTORY
# =============================================================================

# Independent inventory only.
# This does not represent production logic and does not become the oracle
# for article-level legal references.
#
# It answers one narrower question:
# how many explicit named acts occur naturally in active legal text?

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


def canonical_identity(
    match,
):

    act_type = (
        match.group(
            "type"
        )
        .capitalize()
    )


    a_raw = (
        match.group(
            "a"
        )
    )

    b_raw = (
        match.group(
            "b"
        )
    )


    a = int(
        a_raw
    )

    b = int(
        b_raw
    )


    suffix = (
        match.group(
            "suffix"
        )
        or ""
    ).upper()


    # Modern year/number form.
    if (
        1900
        <= a
        <= 2100
    ):

        year = a
        number = b

        identity = (
            f"{act_type}|"
            f"{year}|"
            f"{number}"
        )


        return {
            "identity":
                identity,

            "act_type":
                act_type,

            "year":
                year,

            "number":
                number,

            "legacy":
                False,

            "suffix":
                suffix,
        }


    # Number/year form.
    if (
        1900
        <= b
        <= 2100
    ):

        year = b
        number = a

        identity = (
            f"{act_type}|"
            f"{year}|"
            f"{number}"
        )


        return {
            "identity":
                identity,

            "act_type":
                act_type,

            "year":
                year,

            "number":
                number,

            "legacy":
                False,

            "suffix":
                suffix,
        }


    # Legacy identity where two-digit year / old format
    # cannot be safely canonicalized to modern year-number here.

    identity = (
        f"{act_type}|LEGACY|"
        f"{a_raw}/{b_raw}"
    )


    if suffix:

        identity += (
            f"/{suffix}"
        )


    return {
        "identity":
            identity,

        "act_type":
            act_type,

        "year":
            None,

        "number":
            None,

        "legacy":
            True,

        "suffix":
            suffix,
    }


def normalize_runtime_doc_type(
    value: object,
) -> str:

    text = str(
        value
        or ""
    ).strip()


    mapping = {
        "reg":
            "Regulation",

        "regulation":
            "Regulation",

        "r":
            "Regulation",

        "dir":
            "Directive",

        "directive":
            "Directive",

        "l":
            "Directive",

        "dec":
            "Decision",

        "decision":
            "Decision",

        "d":
            "Decision",
    }


    return mapping.get(
        text.lower(),
        text,
    )


def rkb_tuple_identity(
    value,
) -> str:

    doc_type, year, number = (
        value
    )


    act_type = (
        normalize_runtime_doc_type(
            doc_type
        )
    )


    return (
        f"{act_type}|"
        f"{int(year)}|"
        f"{int(number)}"
    )


rkb_identity_set = {
    rkb_tuple_identity(
        ref
    )
    for ref
    in rkb_refs
}


natural_rows = []


for xml_id, text in (
    active_texts.items()
):

    source_label = (
        legal_label(
            xml_id
        )
    )


    for match in (
        ACT_RE.finditer(
            text
        )
    ):

        identity_data = (
            canonical_identity(
                match
            )
        )


        identity = (
            identity_data[
                "identity"
            ]
        )


        natural_rows.append(
            {
                "source_article":
                    source_label,

                "matched_text":
                    match.group(0),

                "act_type":
                    identity_data[
                        "act_type"
                    ],

                "year":
                    (
                        identity_data[
                            "year"
                        ]
                        if identity_data[
                            "year"
                        ]
                        is not None
                        else ""
                    ),

                "number":
                    (
                        identity_data[
                            "number"
                        ]
                        if identity_data[
                            "number"
                        ]
                        is not None
                        else ""
                    ),

                "legacy":
                    identity_data[
                        "legacy"
                    ],

                "suffix":
                    identity_data[
                        "suffix"
                    ],

                "identity":
                    identity,

                "start":
                    match.start(),

                "rkb_target_discovered_global":
                    (
                        identity
                        in rkb_identity_set
                    ),

                "context":
                    text[
                        max(
                            0,
                            match.start()
                            - 140,
                        ):
                        min(
                            len(
                                text
                            ),
                            match.end()
                            + 140,
                        )
                    ],
            }
        )


# =============================================================================
# 11. METRICS
# =============================================================================

natural_identity_set = {
    row[
        "identity"
    ]
    for row
    in natural_rows
}


modern_natural_identity_set = {
    row[
        "identity"
    ]
    for row
    in natural_rows
    if not row[
        "legacy"
    ]
}


legacy_natural_identity_set = {
    row[
        "identity"
    ]
    for row
    in natural_rows
    if row[
        "legacy"
    ]
}


target_intersection = (
    modern_natural_identity_set
    & rkb_identity_set
)


rkb_only_target_set = (
    rkb_identity_set
    - modern_natural_identity_set
)


natural_not_rkb_target_set = (
    modern_natural_identity_set
    - rkb_identity_set
)


natural_type_counts = Counter(
    row[
        "act_type"
    ]
    for row
    in natural_rows
)


active_celex_type_letters = Counter(
    row[
        "celex"
    ][5]
    for row
    in active_celex_rows
)


rkb_json_state_counts = Counter(
    row[
        "article_state"
    ]
    for row
    in json_celex_rows
)


stale_rkb_celex = [
    row
    for row
    in json_celex_rows
    if row[
        "article_state"
    ]
    == "DELETED"
]


unknown_source_rkb_celex = [
    row
    for row
    in json_celex_rows
    if row[
        "article_state"
    ]
    == "NON_ARTICLE_OR_UNKNOWN"
]


print()
print("=" * 120)
print("5. ACTIVE XML - NATURAL ACT MENTIONS")
print("=" * 120)


print(
    "Natural act occurrences :",
    len(
        natural_rows
    ),
)

print(
    "Natural distinct identities :",
    len(
        natural_identity_set
    ),
)

print(
    "Modern distinct identities :",
    len(
        modern_natural_identity_set
    ),
)

print(
    "Legacy distinct identities :",
    len(
        legacy_natural_identity_set
    ),
)

print(
    "Natural occurrences by type :",
    dict(
        natural_type_counts
    ),
)


print()
print("=" * 120)
print("6. ACTIVE XML - LITERAL CELEX")
print("=" * 120)


print(
    "Literal CELEX occurrences :",
    len(
        active_celex_rows
    ),
)

print(
    "Literal CELEX distinct :",
    len(
        active_literal_celex_set
    ),
)

print(
    "Literal CELEX supported by RKB distinct :",
    len(
        active_literal_supported_set
    ),
)

print(
    "CELEX type letters :",
    dict(
        active_celex_type_letters
    ),
)


if active_literal_celex_set:

    print()
    print(
        "Literal CELEX values in active XML :"
    )

    for celex in sorted(
        active_literal_celex_set
    ):

        print(
            " ",
            celex,
        )


print()
print("=" * 120)
print("7. RKB TARGET COVERAGE")
print("=" * 120)


print(
    "RKB discovered targets :",
    len(
        rkb_identity_set
    ),
)

print(
    "Natural modern targets :",
    len(
        modern_natural_identity_set
    ),
)

print(
    "Natural modern targets also discovered by RKB :",
    len(
        target_intersection
    ),
)


if modern_natural_identity_set:

    target_coverage_percent = (
        100.0
        * len(
            target_intersection
        )
        / len(
            modern_natural_identity_set
        )
    )

else:

    target_coverage_percent = (
        0.0
    )


print(
    "Natural target coverage percent :",
    round(
        target_coverage_percent,
        2,
    ),
)


print()
print(
    "Natural modern targets NOT discovered by RKB :"
)


for identity in sorted(
    natural_not_rkb_target_set
):

    print(
        " ",
        identity,
    )


print()
print(
    "RKB discovered targets NOT present in natural modern inventory :"
)


for identity in sorted(
    rkb_only_target_set
):

    print(
        " ",
        identity,
    )


print()
print("=" * 120)
print("8. RKB JSON CELEX PROVENANCE")
print("=" * 120)


print(
    "RKB JSON literal CELEX occurrences :",
    len(
        json_celex_rows
    ),
)

print(
    "Source article states :",
    dict(
        rkb_json_state_counts
    ),
)

print(
    "CELEX occurrences from DELETED article objects :",
    len(
        stale_rkb_celex
    ),
)

print(
    "CELEX occurrences from NON_ARTICLE_OR_UNKNOWN :",
    len(
        unknown_source_rkb_celex
    ),
)


if stale_rkb_celex:

    print()
    print(
        "Examples from DELETED article objects :"
    )


    for row in (
        stale_rkb_celex[
            :30
        ]
    ):

        print(
            " ",
            row[
                "source_article"
            ],
            "|",
            row[
                "celex"
            ],
            "|",
            repr(
                row[
                    "context"
                ][
                    :180
                ]
            ),
        )


# =============================================================================
# 12. STAGE-4 CHUNK CONTRACT
# =============================================================================

sample_doc = next(
    (
        doc
        for doc
        in rkb_docs
        if (
            isinstance(
                doc,
                dict,
            )
            and str(
                doc.get(
                    "text",
                    ""
                )
            ).strip()
        )
    ),
    None,
)


if sample_doc is None:

    raise RuntimeError(
        "Aucun document RKB avec texte non vide."
    )


sample_chunks = (
    rkb_chunking
    .chunk_document(
        sample_doc
    )
)


chunk_keys = (
    sorted(
        sample_chunks[0].keys()
    )
    if sample_chunks
    else []
)


metadata_keys = (
    sorted(
        sample_chunks[0]
        .get(
            "metadata",
            {}
        )
        .keys()
    )
    if sample_chunks
    else []
)


print()
print("=" * 120)
print("9. STAGE-4 CHUNK CONTRACT")
print("=" * 120)


print(
    "Sample chunks :",
    len(
        sample_chunks
    ),
)

print(
    "Chunk top-level keys :",
    chunk_keys,
)

print(
    "Chunk metadata keys :",
    metadata_keys,
)

print(
    "Has links key :",
    "links"
    in chunk_keys,
)

print(
    "Has references key :",
    "references"
    in chunk_keys,
)


# =============================================================================
# 13. WRITE NATURAL ACT CSV
# =============================================================================

natural_fields = [
    "source_article",
    "matched_text",
    "act_type",
    "year",
    "number",
    "legacy",
    "suffix",
    "identity",
    "start",
    "rkb_target_discovered_global",
    "context",
]


with NATURAL_CSV.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as handle:

    writer = csv.DictWriter(
        handle,
        fieldnames=natural_fields,
    )


    writer.writeheader()

    writer.writerows(
        natural_rows
    )


# =============================================================================
# 14. WRITE CELEX CSV
# =============================================================================

celex_rows = (
    active_celex_rows
    + json_celex_rows
)


celex_fields = [
    "view",
    "doc_index",
    "source_article_raw",
    "source_article",
    "article_state",
    "celex",
    "supported_by_rkb",
    "start",
    "context",
]


with CELEX_CSV.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as handle:

    writer = csv.DictWriter(
        handle,
        fieldnames=celex_fields,
    )


    writer.writeheader()

    writer.writerows(
        celex_rows
    )


# =============================================================================
# 15. SUMMARY
# =============================================================================

summary = {
    "runtime_contract": {
        "chunking_module":
            str(
                chunking_module_path
            ),

        "celex_regex":
            rkb_pattern,

        "type_map_name":
            type_map_name,

        "type_map":
            rkb_type_map,

        "required_attrs":
            runtime_attr_presence,

        "parse_samples":
            {
                key:
                    (
                        list(
                            value
                        )
                        if (
                            isinstance(
                                value,
                                tuple,
                            )
                            and len(
                                value
                            )
                            == 3
                        )
                        else str(
                            value
                        )
                    )

                for key, value
                in runtime_parse_samples.items()
            },

        "internal_function_name_detected":
            has_internal_parser,

        "links_field_generation_detected":
            has_links_literal,

        "references_field_generation_detected":
            has_references_literal,

        "sample_chunk_keys":
            chunk_keys,

        "sample_chunk_metadata_keys":
            metadata_keys,

        "sample_chunk_has_links":
            (
                "links"
                in chunk_keys
            ),

        "sample_chunk_has_references":
            (
                "references"
                in chunk_keys
            ),
    },

    "xml_oracle": {
        "path":
            str(
                xml_path
            ),

        "xml_article_ids":
            len(
                state_by_xml_id
            ),

        "article_state_counts":
            dict(
                xml_state_counts
            ),

        "active_article_texts":
            len(
                active_texts
            ),
    },

    "rkb_stage3": {
        "json_path":
            str(
                json_path
            ),

        "objects":
            len(
                rkb_docs
            ),

        "objects_with_text_metadata":
            rkb_doc_count,

        "actual_rkb_reference_tuples":
            [
                [
                    str(
                        item[0]
                    ),
                    int(
                        item[1]
                    ),
                    int(
                        item[2]
                    ),
                ]

                for item
                in sorted(
                    rkb_refs,
                    key=lambda value:
                        (
                            str(
                                value[0]
                            ),
                            int(
                                value[1]
                            ),
                            int(
                                value[2]
                            ),
                        ),
                )
            ],

        "manual_replay_equals_function":
            (
                rkb_refs
                == manual_rkb_refs
            ),

        "literal_celex_occurrences":
            len(
                json_celex_rows
            ),

        "literal_celex_state_counts":
            dict(
                rkb_json_state_counts
            ),

        "deleted_source_celex_occurrences":
            len(
                stale_rkb_celex
            ),

        "unknown_source_celex_occurrences":
            len(
                unknown_source_rkb_celex
            ),
    },

    "active_xml_literal_celex": {
        "occurrences":
            len(
                active_celex_rows
            ),

        "distinct":
            len(
                active_literal_celex_set
            ),

        "supported_distinct":
            len(
                active_literal_supported_set
            ),

        "type_letters":
            dict(
                active_celex_type_letters
            ),

        "values":
            sorted(
                active_literal_celex_set
            ),
    },

    "natural_act_inventory": {
        "occurrences":
            len(
                natural_rows
            ),

        "distinct_identities":
            len(
                natural_identity_set
            ),

        "modern_distinct_identities":
            len(
                modern_natural_identity_set
            ),

        "legacy_distinct_identities":
            len(
                legacy_natural_identity_set
            ),

        "occurrence_type_counts":
            dict(
                natural_type_counts
            ),
    },

    "coverage": {
        "rkb_discovered_targets":
            len(
                rkb_identity_set
            ),

        "natural_modern_targets":
            len(
                modern_natural_identity_set
            ),

        "intersection":
            len(
                target_intersection
            ),

        "target_coverage_percent":
            target_coverage_percent,

        "natural_targets_not_discovered":
            sorted(
                natural_not_rkb_target_set
            ),

        "rkb_targets_not_in_natural_inventory":
            sorted(
                rkb_only_target_set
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
# Only structural / self-consistency assertions.
# No expected reference count is hard-coded before seeing the result.
# =============================================================================

checks = {
    "runtime_required_attrs_present":
        not missing_runtime_attrs,

    "active_articles_737":
        len(
            active_texts
        )
        == 737,

    "rkb_stage3_nonzero":
        len(
            rkb_docs
        )
        > 0,

    "actual_function_equals_manual_same_regex":
        (
            rkb_refs
            == manual_rkb_refs
        ),

    "natural_inventory_nonzero":
        len(
            natural_rows
        )
        > 0,

    "natural_targets_nonzero":
        len(
            natural_identity_set
        )
        > 0,

    "sample_chunk_nonzero":
        len(
            sample_chunks
        )
        > 0,
}


print()
print("=" * 120)
print("10. ASSERTIONS")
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
print("11. OUTPUTS")
print("=" * 120)


print(
    "Summary :",
    SUMMARY_JSON,
)

print(
    "Natural mentions :",
    NATURAL_CSV,
)

print(
    "CELEX mentions :",
    CELEX_CSV,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)