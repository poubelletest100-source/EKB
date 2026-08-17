from __future__ import annotations

from collections import Counter
from pathlib import Path
from statistics import median
import inspect
import json
import math
import re
import sys
import warnings

import pandas as pd
from bs4 import BeautifulSoup

try:
    from bs4 import XMLParsedAsHTMLWarning

    warnings.filterwarnings(
        "ignore",
        category=XMLParsedAsHTMLWarning,
    )
except Exception:
    pass


# =============================================================================
# PROJECT / RUNTIME
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT),
)

import modules.xml_parser as rkb_xml_parser
import modules.chunking as rkb_chunking


XML_NAME = "CL2013R0575EN0210010.0001.xml"

ORACLE_PATH = (
    ROOT
    / "tests_manual"
    / "test_22a"
    / "oracle_articles.json"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_24a2"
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
    / "article_before_after.csv"
)

CHUNK_CSV = (
    OUT_DIR
    / "corrected_chunks_audit.csv"
)

REMOVED_CSV = (
    OUT_DIR
    / "removed_stale_articles.csv"
)


print("=" * 120)
print("TEST 24a2 - SERIALISATION RKB PRODUCTION-LIKE AVEC ETAT DELETED CORRIGE")
print("=" * 120)


# =============================================================================
# 1. RUNTIME
# =============================================================================

print()
print("=" * 120)
print("1. RUNTIME")
print("=" * 120)

print(
    "xml_parser :",
    inspect.getfile(
        rkb_xml_parser
    ),
)

print(
    "chunking :",
    inspect.getfile(
        rkb_chunking
    ),
)

print(
    "chunk_document signature :",
    inspect.signature(
        rkb_chunking.chunk_document
    ),
)


# =============================================================================
# 2. LOCATE FROZEN CRR XML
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


xml_candidates.sort(
    key=lambda path: (
        "input_before_fullrun_20260814_2005"
        not in str(path),
        len(str(path)),
        str(path),
    )
)


XML_PATH = xml_candidates[0]

PACKAGE_DIR = (
    XML_PATH
    .parent
    .parent
)


print(
    "XML selected :",
    XML_PATH,
)

print(
    "Package dir :",
    PACKAGE_DIR,
)


# =============================================================================
# 3. LOCATE CURRENT STAGE3 JSON
# =============================================================================

JSON_DIR = (
    PACKAGE_DIR
    / "json"
)


preferred_stage3 = (
    JSON_DIR
    / f"{PACKAGE_DIR.name}.json"
)


if preferred_stage3.exists():

    STAGE3_PATH = preferred_stage3

else:

    stage3_candidates = sorted(
        path
        for path
        in JSON_DIR.glob(
            "*.json"
        )
        if (
            path.is_file()
            and not path.name.lower().endswith(
                "_chunked.json"
            )
        )
    )


    if not stage3_candidates:

        raise FileNotFoundError(
            f"Aucun JSON Stage3 dans {JSON_DIR}"
        )


    STAGE3_PATH = (
        stage3_candidates[0]
    )


print(
    "Current Stage3 :",
    STAGE3_PATH,
)


current_stage3 = json.loads(
    STAGE3_PATH.read_text(
        encoding="utf-8"
    )
)


if not isinstance(
    current_stage3,
    list,
):

    raise RuntimeError(
        "Le Stage3 courant n'est pas une liste."
    )


print(
    "Current Stage3 objects :",
    len(
        current_stage3
    ),
)


# =============================================================================
# 4. ORACLE
# =============================================================================

if not ORACLE_PATH.exists():

    raise FileNotFoundError(
        ORACLE_PATH
    )


oracle = json.loads(
    ORACLE_PATH.read_text(
        encoding="utf-8"
    )
)


LABEL_RE = re.compile(
    r"^0*(\d+)([A-Z]*)$",
    re.I,
)


def article_label(
    value,
):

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


def oracle_state(
    row,
):

    if row.get(
        "ancestor_deleted"
    ):

        return "DELETED"


    if row.get(
        "nested_in_article"
    ):

        return "NESTED"


    return "ACTIVE"


oracle_state_by_article = {}


for row in oracle:

    label = article_label(
        row.get(
            "identifier",
            ""
        )
    )


    state = oracle_state(
        row
    )


    # In this CRR oracle each autonomous/nested identity is expected
    # to be classifiable deterministically.

    if label:

        oracle_state_by_article[
            label
        ] = state


active_article_set = {
    label
    for label, state
    in oracle_state_by_article.items()
    if state == "ACTIVE"
}


deleted_article_set = {
    label
    for label, state
    in oracle_state_by_article.items()
    if state == "DELETED"
}


nested_article_set = {
    label
    for label, state
    in oracle_state_by_article.items()
    if state == "NESTED"
}


print()
print("=" * 120)
print("2. ORACLE")
print("=" * 120)

print(
    "ACTIVE :",
    len(
        active_article_set
    ),
)

print(
    "DELETED :",
    len(
        deleted_article_set
    ),
)

print(
    "NESTED :",
    len(
        nested_article_set
    ),
)


# =============================================================================
# 5. RAW FORMEX PI STACK
#
# This is NOT production code.
#
# We remove DELETED regions from the raw XML stream before handing the
# resulting XML back to the unchanged RKB parser.
#
# Therefore:
#   - selection ACTIVE/DELETED is corrected by the harness;
#   - formatting/serialization is still performed by the current RKB classes.
# =============================================================================

PI_RE = re.compile(
    r"""
    <\?
    (?P<target>[A-Za-z0-9_.:-]+)
    (?P<body>.*?)
    \?>
    """,
    re.I | re.S | re.X,
)


PI_ATTR_RE = re.compile(
    r"""
    ([A-Za-z0-9_.:-]+)
    \s*=\s*
    ["']
    (.*?)
    ["']
    """,
    re.S | re.X,
)


def pi_attrs(
    body,
):

    return {
        key.upper():
            value

        for key, value
        in PI_ATTR_RE.findall(
            body
        )
    }


class RawModificationState:

    def __init__(
        self,
    ):

        self.stack = []

        self.opens = 0
        self.closes = 0
        self.unmatched_closes = 0

        self.deleted_opens = 0
        self.replaced_opens = 0
        self.inserted_opens = 0

        self.max_depth = 0


    @property
    def suppressed(
        self,
    ):

        return any(
            str(
                frame.get(
                    "ACTION",
                    ""
                )
            ).upper()
            == "DELETED"

            for frame
            in self.stack
        )


    def consume(
        self,
        target,
        attrs,
    ):

        target = str(
            target
        ).upper()


        if target == "CLG.MDFO":

            self.opens += 1

            action = str(
                attrs.get(
                    "ACTION",
                    ""
                )
            ).upper()


            if action == "DELETED":

                self.deleted_opens += 1

            elif action == "REPLACED":

                self.replaced_opens += 1

            elif action == "INSERTED":

                self.inserted_opens += 1


            self.stack.append(
                dict(
                    attrs
                )
            )


            self.max_depth = max(
                self.max_depth,
                len(
                    self.stack
                ),
            )


            return


        if target != "CLG.MDFC":

            # PAGE and other processing instructions are neutral
            # for legal modification state.
            return


        self.closes += 1


        close_id = attrs.get(
            "ID"
        )

        close_ref = attrs.get(
            "IDREF"
        )


        for index in range(
            len(
                self.stack
            )
            - 1,
            -1,
            -1,
        ):

            opening = (
                self.stack[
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

                self.stack.pop(
                    index
                )

                return


        self.unmatched_closes += 1


def strip_deleted_regions(
    xml_text,
):

    state = (
        RawModificationState()
    )


    output = []

    position = 0

    removed_chars = 0
    kept_chars = 0

    pi_count = 0


    for match in PI_RE.finditer(
        xml_text
    ):

        segment = xml_text[
            position:
            match.start()
        ]


        if state.suppressed:

            removed_chars += len(
                segment
            )

        else:

            output.append(
                segment
            )

            kept_chars += len(
                segment
            )


        target = (
            match.group(
                "target"
            )
            or ""
        )


        body = (
            match.group(
                "body"
            )
            or ""
        )


        attrs = (
            pi_attrs(
                body
            )
        )


        state.consume(
            target,
            attrs,
        )


        pi_count += 1


        # Deliberately do not copy any PI.
        #
        # RKB does not serialize PI text into output. Removing all PI after
        # legal selection also prevents the current boolean state logic from
        # reinterpreting them incorrectly.

        position = (
            match.end()
        )


    tail = xml_text[
        position:
    ]


    if state.suppressed:

        removed_chars += len(
            tail
        )

    else:

        output.append(
            tail
        )

        kept_chars += len(
            tail
        )


    cleaned = "".join(
        output
    )


    stats = {
        "pi_count":
            pi_count,

        "mdfo":
            state.opens,

        "mdfc":
            state.closes,

        "deleted_opens":
            state.deleted_opens,

        "replaced_opens":
            state.replaced_opens,

        "inserted_opens":
            state.inserted_opens,

        "max_depth":
            state.max_depth,

        "unmatched_closes":
            state.unmatched_closes,

        "final_stack_depth":
            len(
                state.stack
            ),

        "removed_chars":
            removed_chars,

        "kept_chars":
            kept_chars,

        "cleaned_chars":
            len(
                cleaned
            ),
    }


    return (
        cleaned,
        stats,
    )


raw_xml = XML_PATH.read_text(
    encoding="utf-8"
)


cleaned_xml, pi_stats = (
    strip_deleted_regions(
        raw_xml
    )
)


print()
print("=" * 120)
print("3. RAW PI FILTER")
print("=" * 120)

for key, value in (
    pi_stats.items()
):

    print(
        key,
        ":",
        value,
    )


# =============================================================================
# 6. CALL THE ACTUAL RKB PARSER CLASSES
# =============================================================================

def make_reg_document(
    xml_text,
):

    # Intentionally use exactly the same BeautifulSoup parser family
    # as current xml_parser.from_xml_to_json(): "lxml".
    soup = BeautifulSoup(
        xml_text,
        "lxml",
    )


    try:

        return (
            rkb_xml_parser.RegDocument(
                soup,
                source_file=XML_PATH.name,
            )
        )

    except TypeError:

        return (
            rkb_xml_parser.RegDocument(
                soup
            )
        )


def production_process_dump(
    docs,
):

    processed = []


    for item in docs:

        temp = {
            **item
        }


        metadata = dict(
            temp.get(
                "metadata",
                {}
            )
        )


        # Reproduce from_xml_to_json post-processing.
        id_value = (
            rkb_xml_parser
            .create_id(
                metadata,
                sep=" > ",
            )
        )


        temp[
            "metadata"
        ] = {
            "id":
                id_value,

            **metadata,
        }


        processed.append(
            temp
        )


    return processed


original_runtime_document = (
    make_reg_document(
        raw_xml
    )
)


original_runtime_docs = (
    production_process_dump(
        original_runtime_document.dump()
    )
)


corrected_runtime_document = (
    make_reg_document(
        cleaned_xml
    )
)


corrected_runtime_docs = (
    production_process_dump(
        corrected_runtime_document.dump()
    )
)


print()
print("=" * 120)
print("4. RKB PARSER OUTPUTS")
print("=" * 120)

print(
    "Original runtime docs :",
    len(
        original_runtime_docs
    ),
)

print(
    "Corrected-simulation docs :",
    len(
        corrected_runtime_docs
    ),
)


# =============================================================================
# 7. ARTICLE EXTRACTION
# =============================================================================

def doc_article_label(
    doc,
):

    metadata = doc.get(
        "metadata",
        {}
    )


    if not isinstance(
        metadata,
        dict,
    ):

        return ""


    raw = metadata.get(
        "Article_number",
        ""
    )


    label = article_label(
        raw
    )


    if (
        label
        in oracle_state_by_article
    ):

        return label


    return ""


def article_map(
    docs,
):

    result = {}

    duplicates = []


    for doc in docs:

        label = (
            doc_article_label(
                doc
            )
        )


        if not label:

            continue


        if label in result:

            duplicates.append(
                label
            )


        result[
            label
        ] = doc


    return (
        result,
        duplicates,
    )


current_stage3_articles, current_duplicates = (
    article_map(
        current_stage3
    )
)


original_runtime_articles, original_duplicates = (
    article_map(
        original_runtime_docs
    )
)


corrected_articles, corrected_duplicates = (
    article_map(
        corrected_runtime_docs
    )
)


print()
print("=" * 120)
print("5. ARTICLE COUNTS")
print("=" * 120)

print(
    "Current Stage3 article objects :",
    len(
        current_stage3_articles
    ),
)

print(
    "Original runtime article objects :",
    len(
        original_runtime_articles
    ),
)

print(
    "Corrected simulation article objects :",
    len(
        corrected_articles
    ),
)

print(
    "Current duplicates :",
    current_duplicates,
)

print(
    "Original runtime duplicates :",
    original_duplicates,
)

print(
    "Corrected duplicates :",
    corrected_duplicates,
)


corrected_active_present = (
    set(
        corrected_articles
    )
    & active_article_set
)


corrected_deleted_present = (
    set(
        corrected_articles
    )
    & deleted_article_set
)


corrected_nested_promoted = (
    set(
        corrected_articles
    )
    & nested_article_set
)


corrected_active_missing = (
    active_article_set
    - set(
        corrected_articles
    )
)


print()
print(
    "Corrected active present :",
    len(
        corrected_active_present
    ),
)

print(
    "Corrected active missing :",
    len(
        corrected_active_missing
    ),
    sorted(
        corrected_active_missing
    ),
)

print(
    "Corrected DELETED present :",
    len(
        corrected_deleted_present
    ),
    sorted(
        corrected_deleted_present
    ),
)

print(
    "Corrected NESTED promoted :",
    len(
        corrected_nested_promoted
    ),
    sorted(
        corrected_nested_promoted
    ),
)


# =============================================================================
# 8. VERIFY THAT ORIGINAL RUNTIME REPRODUCES CURRENT STAGE3
# =============================================================================

common_current_runtime = (
    set(
        current_stage3_articles
    )
    & set(
        original_runtime_articles
    )
)


runtime_stage3_exact = []

runtime_stage3_different = []


for label in sorted(
    common_current_runtime
):

    stage3_text = str(
        current_stage3_articles[
            label
        ].get(
            "text",
            ""
        )
    )


    runtime_text = str(
        original_runtime_articles[
            label
        ].get(
            "text",
            ""
        )
    )


    if (
        stage3_text
        == runtime_text
    ):

        runtime_stage3_exact.append(
            label
        )

    else:

        runtime_stage3_different.append(
            label
        )


print()
print("=" * 120)
print("6. ORIGINAL RUNTIME vs CURRENT STAGE3")
print("=" * 120)

print(
    "Common articles :",
    len(
        common_current_runtime
    ),
)

print(
    "Exact text :",
    len(
        runtime_stage3_exact
    ),
)

print(
    "Different text :",
    len(
        runtime_stage3_different
    ),
)

if runtime_stage3_different:

    print(
        "Different values :",
        runtime_stage3_different[
            :50
        ],
    )


# =============================================================================
# 9. TEXT COMPARISON BEFORE / AFTER DELETED FIX
# =============================================================================

def normalize_ws(
    text,
):

    return " ".join(
        str(
            text
            or ""
        ).split()
    )


def normalize_alnum(
    text,
):

    return "".join(
        char.casefold()
        for char
        in str(
            text
            or ""
        )
        if char.isalnum()
    )


article_rows = []


active_exact_same = 0
active_ws_same = 0
active_alnum_same = 0
active_changed = []


for label in sorted(
    active_article_set,
    key=lambda value: (
        int(
            re.match(
                r"\d+",
                value,
            ).group(0)
        ),
        value,
    ),
):

    before_doc = (
        original_runtime_articles.get(
            label
        )
    )


    after_doc = (
        corrected_articles.get(
            label
        )
    )


    before_text = (
        str(
            before_doc.get(
                "text",
                ""
            )
        )
        if before_doc
        else ""
    )


    after_text = (
        str(
            after_doc.get(
                "text",
                ""
            )
        )
        if after_doc
        else ""
    )


    exact_same = (
        before_text
        == after_text
    )


    ws_same = (
        normalize_ws(
            before_text
        )
        == normalize_ws(
            after_text
        )
    )


    alnum_same = (
        normalize_alnum(
            before_text
        )
        == normalize_alnum(
            after_text
        )
    )


    if exact_same:

        active_exact_same += 1


    if ws_same:

        active_ws_same += 1


    if alnum_same:

        active_alnum_same += 1


    if not exact_same:

        active_changed.append(
            label
        )


    article_rows.append(
        {
            "article":
                label,

            "oracle_state":
                "ACTIVE",

            "before_present":
                before_doc
                is not None,

            "after_present":
                after_doc
                is not None,

            "before_chars":
                len(
                    before_text
                ),

            "after_chars":
                len(
                    after_text
                ),

            "char_delta_after_minus_before":
                (
                    len(
                        after_text
                    )
                    - len(
                        before_text
                    )
                ),

            "exact_same":
                exact_same,

            "whitespace_normalized_same":
                ws_same,

            "alnum_same":
                alnum_same,
        }
    )


print()
print("=" * 120)
print("7. ACTIVE ARTICLE TEXT BEFORE / AFTER")
print("=" * 120)

print(
    "Active articles :",
    len(
        active_article_set
    ),
)

print(
    "Exact same :",
    active_exact_same,
)

print(
    "Whitespace-normalized same :",
    active_ws_same,
)

print(
    "Alnum same :",
    active_alnum_same,
)

print(
    "Changed active articles :",
    len(
        active_changed
    ),
    active_changed,
)


# =============================================================================
# 10. STALE DELETED ARTICLES
# =============================================================================

stale_original = (
    set(
        original_runtime_articles
    )
    & deleted_article_set
)


removed_stale = (
    stale_original
    - set(
        corrected_articles
    )
)


still_stale = (
    stale_original
    & set(
        corrected_articles
    )
)


removed_rows = []


for label in sorted(
    stale_original,
    key=lambda value: (
        int(
            re.match(
                r"\d+",
                value,
            ).group(0)
        ),
        value,
    ),
):

    original_doc = (
        original_runtime_articles[
            label
        ]
    )


    removed_rows.append(
        {
            "article":
                label,

            "original_text_chars":
                len(
                    str(
                        original_doc.get(
                            "text",
                            ""
                        )
                    )
                ),

            "present_after_fix":
                label
                in corrected_articles,
        }
    )


removed_df = pd.DataFrame(
    removed_rows
)


removed_df.to_csv(
    REMOVED_CSV,
    index=False,
    encoding="utf-8-sig",
)


print()
print("=" * 120)
print("8. STALE DELETED ARTICLES")
print("=" * 120)

print(
    "Stale in original runtime :",
    len(
        stale_original
    ),
)

print(
    "Removed by simulation :",
    len(
        removed_stale
    ),
)

print(
    "Still present after simulation :",
    len(
        still_stale
    ),
    sorted(
        still_stale
    ),
)


# =============================================================================
# 11. TARGETED DELETED SIGNATURES
# =============================================================================

KNOWN_SIGNATURES = {
    "92A": [
        "Article 45d(4) or 45h(2)",
    ],

    "510": [
        "By 28 June 2025",
        "Article 428v",
    ],
}


signature_results = []


print()
print("=" * 120)
print("9. KNOWN DELETED SIGNATURES")
print("=" * 120)


for article, signatures in (
    KNOWN_SIGNATURES.items()
):

    before_text = str(
        original_runtime_articles.get(
            article,
            {}
        ).get(
            "text",
            ""
        )
    )


    after_text = str(
        corrected_articles.get(
            article,
            {}
        ).get(
            "text",
            ""
        )
    )


    for signature in signatures:

        before_present = (
            signature
            in before_text
        )

        after_present = (
            signature
            in after_text
        )


        result = {
            "article":
                article,

            "signature":
                signature,

            "before_present":
                before_present,

            "after_present":
                after_present,
        }


        signature_results.append(
            result
        )


        print(
            article,
            "|",
            repr(
                signature
            ),
            "| before=",
            before_present,
            "| after=",
            after_present,
        )


# =============================================================================
# 12. CHUNK HELPERS
# =============================================================================

def chunk_docs(
    docs,
):

    chunks = []


    for doc in docs:

        chunks.extend(
            rkb_chunking
            .chunk_document(
                doc
            )
        )


    return chunks


def chunk_article_map(
    article_docs,
):

    result = {}


    for label, doc in (
        article_docs.items()
    ):

        result[
            label
        ] = (
            rkb_chunking
            .chunk_document(
                doc
            )
        )


    return result


# =============================================================================
# 13. FULL CURRENT / ORIGINAL / CORRECTED CHUNK COUNTS
# =============================================================================

current_stage3_chunks = (
    chunk_docs(
        current_stage3
    )
)


original_runtime_chunks = (
    chunk_docs(
        original_runtime_docs
    )
)


corrected_runtime_chunks = (
    chunk_docs(
        corrected_runtime_docs
    )
)


original_article_chunks = (
    chunk_article_map(
        original_runtime_articles
    )
)


corrected_article_chunks = (
    chunk_article_map(
        corrected_articles
    )
)


print()
print("=" * 120)
print("10. FULL CHUNK COUNTS")
print("=" * 120)

print(
    "Current Stage3 -> chunks :",
    len(
        current_stage3_chunks
    ),
)

print(
    "Original runtime -> chunks :",
    len(
        original_runtime_chunks
    ),
)

print(
    "Corrected simulation -> chunks :",
    len(
        corrected_runtime_chunks
    ),
)

print(
    "Full chunk delta :",
    (
        len(
            corrected_runtime_chunks
        )
        - len(
            original_runtime_chunks
        )
    ),
)


# =============================================================================
# 14. CHUNK DELTA DECOMPOSITION
# =============================================================================

stale_chunk_count = sum(
    len(
        original_article_chunks.get(
            label,
            []
        )
    )
    for label
    in stale_original
)


original_active_chunk_count = sum(
    len(
        original_article_chunks.get(
            label,
            []
        )
    )
    for label
    in active_article_set
)


corrected_active_chunk_count = sum(
    len(
        corrected_article_chunks.get(
            label,
            []
        )
    )
    for label
    in active_article_set
)


active_chunk_delta = (
    corrected_active_chunk_count
    - original_active_chunk_count
)


print()
print("=" * 120)
print("11. CHUNK DELTA DECOMPOSITION")
print("=" * 120)

print(
    "Chunks from stale DELETED articles before fix :",
    stale_chunk_count,
)

print(
    "Active article chunks before fix :",
    original_active_chunk_count,
)

print(
    "Active article chunks after fix :",
    corrected_active_chunk_count,
)

print(
    "Active chunk delta :",
    active_chunk_delta,
)


# =============================================================================
# 15. TARGET ARTICLES 92A / 510 CHUNK COUNTS
# =============================================================================

target_chunk_results = {}


print()
print("=" * 120)
print("12. TARGET ARTICLES 92A / 510")
print("=" * 120)


for label in [
    "92A",
    "510",
]:

    before_chunks = (
        original_article_chunks.get(
            label,
            []
        )
    )


    after_chunks = (
        corrected_article_chunks.get(
            label,
            []
        )
    )


    target_chunk_results[
        label
    ] = {
        "before_chunks":
            len(
                before_chunks
            ),

        "after_chunks":
            len(
                after_chunks
            ),

        "delta":
            (
                len(
                    after_chunks
                )
                - len(
                    before_chunks
                )
            ),
    }


    print(
        label,
        "| before chunks=",
        len(
            before_chunks
        ),
        "| after chunks=",
        len(
            after_chunks
        ),
        "| delta=",
        (
            len(
                after_chunks
            )
            - len(
                before_chunks
            )
        ),
    )


# =============================================================================
# 16. SIGNATURES INSIDE CHUNKS
# =============================================================================

chunk_signature_results = []


print()
print("=" * 120)
print("13. DELETED SIGNATURES INSIDE CHUNKS")
print("=" * 120)


for article, signatures in (
    KNOWN_SIGNATURES.items()
):

    before_chunks = (
        original_article_chunks.get(
            article,
            []
        )
    )


    after_chunks = (
        corrected_article_chunks.get(
            article,
            []
        )
    )


    for signature in signatures:

        before_hits = sum(
            1
            for chunk
            in before_chunks
            if signature
            in str(
                chunk.get(
                    "text",
                    ""
                )
            )
        )


        after_hits = sum(
            1
            for chunk
            in after_chunks
            if signature
            in str(
                chunk.get(
                    "text",
                    ""
                )
            )
        )


        chunk_signature_results.append(
            {
                "article":
                    article,

                "signature":
                    signature,

                "before_chunk_hits":
                    before_hits,

                "after_chunk_hits":
                    after_hits,
            }
        )


        print(
            article,
            "|",
            repr(
                signature
            ),
            "| before chunk hits=",
            before_hits,
            "| after chunk hits=",
            after_hits,
        )


# =============================================================================
# 17. ALIGN CORRECTED CHUNKS TO CORRECTED RKB-LIKE ARTICLE TEXT
# =============================================================================

def align_chunks(
    source,
    chunks,
):

    results = []

    previous_start = 0


    for chunk in chunks:

        text = str(
            chunk.get(
                "text",
                ""
            )
        )


        if not text:

            results.append(
                {
                    "aligned":
                        False,

                    "start":
                        None,

                    "end":
                        None,
                }
            )

            continue


        start = source.find(
            text,
            previous_start,
        )


        if start < 0:

            # repeated content fallback
            start = source.find(
                text
            )


        if start < 0:

            results.append(
                {
                    "aligned":
                        False,

                    "start":
                        None,

                    "end":
                        None,
                }
            )

            continue


        end = (
            start
            + len(
                text
            )
        )


        results.append(
            {
                "aligned":
                    True,

                "start":
                    start,

                "end":
                    end,
            }
        )


        previous_start = (
            start
        )


    return results


corrected_chunk_rows = []

corrected_lengths = []

corrected_overlaps = []

corrected_duplicated_chars = 0
corrected_uncovered_chars = 0
corrected_uncovered_nonspace_chars = 0

aligned_chunks = 0
unaligned_chunks = 0

boundaries = 0
positive_overlap_boundaries = 0
zero_overlap_boundaries = 0
gap_boundaries = 0


for label in sorted(
    active_article_set,
    key=lambda value: (
        int(
            re.match(
                r"\d+",
                value,
            ).group(0)
        ),
        value,
    ),
):

    doc = (
        corrected_articles.get(
            label
        )
    )


    if doc is None:

        continue


    source = str(
        doc.get(
            "text",
            ""
        )
    )


    chunks = (
        corrected_article_chunks.get(
            label,
            []
        )
    )


    alignment = (
        align_chunks(
            source,
            chunks,
        )
    )


    coverage = [
        0
    ] * len(
        source
    )


    previous_aligned = None


    for index, (
        chunk,
        aligned,
    ) in enumerate(
        zip(
            chunks,
            alignment,
        )
    ):

        chunk_text = str(
            chunk.get(
                "text",
                ""
            )
        )


        corrected_lengths.append(
            len(
                chunk_text
            )
        )


        overlap_previous = None
        gap_previous = None


        if aligned[
            "aligned"
        ]:

            aligned_chunks += 1


            start = aligned[
                "start"
            ]

            end = aligned[
                "end"
            ]


            for pos in range(
                start,
                end,
            ):

                coverage[
                    pos
                ] += 1


            if (
                previous_aligned
                is not None
                and previous_aligned[
                    "aligned"
                ]
            ):

                boundaries += 1


                delta = (
                    previous_aligned[
                        "end"
                    ]
                    - start
                )


                if delta > 0:

                    overlap_previous = (
                        delta
                    )

                    gap_previous = 0

                    corrected_overlaps.append(
                        delta
                    )

                    positive_overlap_boundaries += 1


                elif delta == 0:

                    overlap_previous = 0
                    gap_previous = 0

                    corrected_overlaps.append(
                        0
                    )

                    zero_overlap_boundaries += 1


                else:

                    overlap_previous = 0

                    gap_previous = (
                        -delta
                    )

                    corrected_overlaps.append(
                        0
                    )

                    gap_boundaries += 1


        else:

            unaligned_chunks += 1


        metadata = (
            chunk.get(
                "metadata",
                {}
            )
        )


        corrected_chunk_rows.append(
            {
                "article":
                    label,

                "chunk_index":
                    metadata.get(
                        "chunk_index",
                        ""
                    ),

                "chunk_total":
                    metadata.get(
                        "chunk_total",
                        ""
                    ),

                "chunk_length":
                    len(
                        chunk_text
                    ),

                "aligned":
                    aligned[
                        "aligned"
                    ],

                "source_start":
                    (
                        aligned[
                            "start"
                        ]
                        if aligned[
                            "aligned"
                        ]
                        else ""
                    ),

                "source_end":
                    (
                        aligned[
                            "end"
                        ]
                        if aligned[
                            "aligned"
                        ]
                        else ""
                    ),

                "overlap_previous":
                    (
                        overlap_previous
                        if overlap_previous
                        is not None
                        else ""
                    ),

                "gap_previous":
                    (
                        gap_previous
                        if gap_previous
                        is not None
                        else ""
                    ),

                "text_preview":
                    chunk_text[
                        :300
                    ],
            }
        )


        previous_aligned = (
            aligned
        )


    covered = sum(
        1
        for value
        in coverage
        if value > 0
    )


    uncovered = (
        len(
            source
        )
        - covered
    )


    uncovered_nonspace = sum(
        1
        for pos, value
        in enumerate(
            coverage
        )
        if (
            value == 0
            and not source[
                pos
            ].isspace()
        )
    )


    interval_total = sum(
        value
        for value
        in coverage
    )


    duplicated = (
        interval_total
        - covered
    )


    corrected_uncovered_chars += (
        uncovered
    )


    corrected_uncovered_nonspace_chars += (
        uncovered_nonspace
    )


    corrected_duplicated_chars += (
        duplicated
    )


corrected_chunk_df = pd.DataFrame(
    corrected_chunk_rows
)


corrected_chunk_df.to_csv(
    CHUNK_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 18. ARTICLE CHUNK DELTAS
# =============================================================================

article_df = pd.DataFrame(
    article_rows
)


before_chunk_counts = {
    label:
        len(
            original_article_chunks.get(
                label,
                []
            )
        )

    for label
    in active_article_set
}


after_chunk_counts = {
    label:
        len(
            corrected_article_chunks.get(
                label,
                []
            )
        )

    for label
    in active_article_set
}


article_df[
    "before_chunks"
] = (
    article_df[
        "article"
    ].map(
        before_chunk_counts
    )
)


article_df[
    "after_chunks"
] = (
    article_df[
        "article"
    ].map(
        after_chunk_counts
    )
)


article_df[
    "chunk_delta_after_minus_before"
] = (
    article_df[
        "after_chunks"
    ]
    - article_df[
        "before_chunks"
    ]
)


article_df.to_csv(
    ARTICLE_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 19. PRODUCTION-LIKE CHUNK DISTRIBUTION
# =============================================================================

def percentile(
    values,
    p,
):

    if not values:

        return 0


    values = sorted(
        values
    )


    if len(
        values
    ) == 1:

        return values[
            0
        ]


    position = (
        (
            len(
                values
            )
            - 1
        )
        * p
    )


    low = math.floor(
        position
    )

    high = math.ceil(
        position
    )


    if low == high:

        return values[
            low
        ]


    weight = (
        position
        - low
    )


    return (
        values[
            low
        ]
        * (
            1
            - weight
        )
        +
        values[
            high
        ]
        * weight
    )


corrected_active_chars = sum(
    len(
        str(
            corrected_articles[
                label
            ].get(
                "text",
                ""
            )
        )
    )
    for label
    in active_article_set
    if label
    in corrected_articles
)


corrected_active_nonspace = sum(
    sum(
        1
        for char
        in str(
            corrected_articles[
                label
            ].get(
                "text",
                ""
            )
        )
        if not char.isspace()
    )
    for label
    in active_article_set
    if label
    in corrected_articles
)


duplication_percent = (
    100.0
    * corrected_duplicated_chars
    / corrected_active_chars
    if corrected_active_chars
    else 0.0
)


raw_coverage_percent = (
    100.0
    * (
        corrected_active_chars
        - corrected_uncovered_chars
    )
    / corrected_active_chars
    if corrected_active_chars
    else 100.0
)


nonspace_coverage_percent = (
    100.0
    * (
        corrected_active_nonspace
        - corrected_uncovered_nonspace_chars
    )
    / corrected_active_nonspace
    if corrected_active_nonspace
    else 100.0
)


print()
print("=" * 120)
print("14. CORRECTED PRODUCTION-LIKE CHUNK QUALITY")
print("=" * 120)

print(
    "Corrected active chunks :",
    corrected_active_chunk_count,
)

print(
    "Chunk length min :",
    min(
        corrected_lengths
    )
    if corrected_lengths
    else 0,
)

print(
    "Chunk length median :",
    median(
        corrected_lengths
    )
    if corrected_lengths
    else 0,
)

print(
    "Chunk length p95 :",
    round(
        percentile(
            corrected_lengths,
            0.95,
        ),
        2,
    )
    if corrected_lengths
    else 0,
)

print(
    "Chunk length max :",
    max(
        corrected_lengths
    )
    if corrected_lengths
    else 0,
)

print(
    "Aligned chunks :",
    aligned_chunks,
)

print(
    "Unaligned chunks :",
    unaligned_chunks,
)

print(
    "Uncovered raw chars :",
    corrected_uncovered_chars,
)

print(
    "Uncovered non-space chars :",
    corrected_uncovered_nonspace_chars,
)

print(
    "Raw coverage % :",
    round(
        raw_coverage_percent,
        4,
    ),
)

print(
    "Non-space coverage % :",
    round(
        nonspace_coverage_percent,
        4,
    ),
)

print(
    "Duplicated chars :",
    corrected_duplicated_chars,
)

print(
    "Duplication inflation % :",
    round(
        duplication_percent,
        4,
    ),
)

print(
    "Measured boundaries :",
    boundaries,
)

print(
    "Positive overlap boundaries :",
    positive_overlap_boundaries,
)

print(
    "Zero overlap boundaries :",
    zero_overlap_boundaries,
)

print(
    "Gap boundaries :",
    gap_boundaries,
)


if corrected_overlaps:

    print(
        "Overlap median :",
        median(
            corrected_overlaps
        ),
    )

    print(
        "Overlap p95 :",
        round(
            percentile(
                corrected_overlaps,
                0.95,
            ),
            2,
        ),
    )


# =============================================================================
# 20. BIGGEST ARTICLE CHANGES
# =============================================================================

print()
print("=" * 120)
print("15. ACTIVE ARTICLES CHANGED BY DELETED FIX")
print("=" * 120)


changed_df = (
    article_df[
        article_df[
            "exact_same"
        ]
        == False
    ]
    .copy()
    .sort_values(
        by=[
            "char_delta_after_minus_before",
            "article",
        ],
        ascending=[
            True,
            True,
        ],
    )
)


if len(
    changed_df
):

    print(
        changed_df[
            [
                "article",
                "before_chars",
                "after_chars",
                "char_delta_after_minus_before",
                "before_chunks",
                "after_chunks",
                "chunk_delta_after_minus_before",
                "alnum_same",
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


CORRECTED_FULL_CHUNKS_JSON = (
    OUT_DIR
    / "corrected_active_chunks_full.json"
)


corrected_full_chunks = []


for label in sorted(
    active_article_set,
    key=lambda value: (
        int(
            re.match(
                r"\d+",
                value,
            ).group(0)
        ),
        value,
    ),
):

    for chunk in (
        corrected_article_chunks.get(
            label,
            []
        )
    ):

        corrected_full_chunks.append(
            chunk
        )


CORRECTED_FULL_CHUNKS_JSON.write_text(
    json.dumps(
        corrected_full_chunks,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


print(
    "Full corrected chunks :",
    CORRECTED_FULL_CHUNKS_JSON,
)

# =============================================================================
# 21. SUMMARY
# =============================================================================

summary = {
    "runtime": {
        "xml_parser":
            inspect.getfile(
                rkb_xml_parser
            ),

        "chunking":
            inspect.getfile(
                rkb_chunking
            ),

        "chunk_document_signature":
            str(
                inspect.signature(
                    rkb_chunking
                    .chunk_document
                )
            ),
    },

    "input": {
        "xml":
            str(
                XML_PATH
            ),

        "stage3":
            str(
                STAGE3_PATH
            ),

        "stage3_objects":
            len(
                current_stage3
            ),
    },

    "oracle": {
        "active":
            len(
                active_article_set
            ),

        "deleted":
            len(
                deleted_article_set
            ),

        "nested":
            len(
                nested_article_set
            ),
    },

    "pi_filter": {
        **pi_stats,
    },

    "parser_reproduction": {
        "current_stage3_article_objects":
            len(
                current_stage3_articles
            ),

        "original_runtime_article_objects":
            len(
                original_runtime_articles
            ),

        "common_articles":
            len(
                common_current_runtime
            ),

        "exact_text_matches":
            len(
                runtime_stage3_exact
            ),

        "text_differences":
            len(
                runtime_stage3_different
            ),

        "text_difference_values":
            runtime_stage3_different,
    },

    "corrected_parser_simulation": {
        "all_docs":
            len(
                corrected_runtime_docs
            ),

        "article_objects":
            len(
                corrected_articles
            ),

        "active_present":
            len(
                corrected_active_present
            ),

        "active_missing":
            sorted(
                corrected_active_missing
            ),

        "deleted_present":
            sorted(
                corrected_deleted_present
            ),

        "nested_promoted":
            sorted(
                corrected_nested_promoted
            ),

        "stale_original":
            sorted(
                stale_original
            ),

        "stale_removed":
            sorted(
                removed_stale
            ),

        "stale_still_present":
            sorted(
                still_stale
            ),

        "active_exact_same":
            active_exact_same,

        "active_ws_same":
            active_ws_same,

        "active_alnum_same":
            active_alnum_same,

        "active_changed":
            active_changed,
    },

    "full_chunk_counts": {
        "current_stage3":
            len(
                current_stage3_chunks
            ),

        "original_runtime":
            len(
                original_runtime_chunks
            ),

        "corrected_simulation":
            len(
                corrected_runtime_chunks
            ),

        "delta_corrected_minus_original":
            (
                len(
                    corrected_runtime_chunks
                )
                - len(
                    original_runtime_chunks
                )
            ),
    },

    "chunk_delta_decomposition": {
        "stale_deleted_article_chunks_before":
            stale_chunk_count,

        "active_chunks_before":
            original_active_chunk_count,

        "active_chunks_after":
            corrected_active_chunk_count,

        "active_chunk_delta":
            active_chunk_delta,

        "target_articles":
            target_chunk_results,
    },

    "known_deleted_signatures": {
        "text":
            signature_results,

        "chunks":
            chunk_signature_results,
    },

    "corrected_active_chunk_quality": {
        "chunks":
            corrected_active_chunk_count,

        "aligned":
            aligned_chunks,

        "unaligned":
            unaligned_chunks,

        "raw_chars":
            corrected_active_chars,

        "raw_uncovered_chars":
            corrected_uncovered_chars,

        "nonspace_chars":
            corrected_active_nonspace,

        "uncovered_nonspace_chars":
            corrected_uncovered_nonspace_chars,

        "raw_coverage_percent":
            raw_coverage_percent,

        "nonspace_coverage_percent":
            nonspace_coverage_percent,

        "duplicated_chars":
            corrected_duplicated_chars,

        "duplication_inflation_percent":
            duplication_percent,

        "boundaries":
            boundaries,

        "positive_overlap_boundaries":
            positive_overlap_boundaries,

        "zero_overlap_boundaries":
            zero_overlap_boundaries,

        "gap_boundaries":
            gap_boundaries,

        "chunk_length_min":
            (
                min(
                    corrected_lengths
                )
                if corrected_lengths
                else 0
            ),

        "chunk_length_median":
            (
                median(
                    corrected_lengths
                )
                if corrected_lengths
                else 0
            ),

        "chunk_length_p95":
            (
                percentile(
                    corrected_lengths,
                    0.95,
                )
                if corrected_lengths
                else 0
            ),

        "chunk_length_max":
            (
                max(
                    corrected_lengths
                )
                if corrected_lengths
                else 0
            ),

        "overlap_median":
            (
                median(
                    corrected_overlaps
                )
                if corrected_overlaps
                else 0
            ),

        "overlap_p95":
            (
                percentile(
                    corrected_overlaps,
                    0.95,
                )
                if corrected_overlaps
                else 0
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
# 22. STRUCTURAL ASSERTIONS
#
# Existing oracle facts are allowed here.
# No expected future chunk KPI is hard-coded.
# =============================================================================

signature_text_removed = all(
    row[
        "before_present"
    ]
    and not row[
        "after_present"
    ]

    for row
    in signature_results
)


signature_chunks_removed = all(
    (
        row[
            "before_chunk_hits"
        ]
        > 0
    )
    and
    (
        row[
            "after_chunk_hits"
        ]
        == 0
    )

    for row
    in chunk_signature_results
)


checks = {
    "oracle_active_737":
        len(
            active_article_set
        )
        == 737,

    "pi_pairs_balanced":
        (
            pi_stats[
                "mdfo"
            ]
            == pi_stats[
                "mdfc"
            ]
        ),

    "pi_no_unmatched_close":
        pi_stats[
            "unmatched_closes"
        ]
        == 0,

    "pi_final_stack_empty":
        pi_stats[
            "final_stack_depth"
        ]
        == 0,

    "current_stage3_articles_nonzero":
        len(
            current_stage3_articles
        )
        > 0,

    "runtime_original_articles_nonzero":
        len(
            original_runtime_articles
        )
        > 0,

    "runtime_reproduction_same_article_set":
        set(
            original_runtime_articles
        )
        == set(
            current_stage3_articles
        ),

    "runtime_reproduction_exact_article_text":
        (
            len(
                runtime_stage3_different
            )
            == 0
            and
            len(
                runtime_stage3_exact
            )
            == len(
                current_stage3_articles
            )
        ),

    "corrected_active_complete":
        set(
            corrected_articles
        )
        .issuperset(
            active_article_set
        ),

    "corrected_no_active_missing":
        len(
            corrected_active_missing
        )
        == 0,

    "corrected_no_deleted_articles":
        len(
            corrected_deleted_present
        )
        == 0,

    "corrected_no_nested_promotion":
        len(
            corrected_nested_promoted
        )
        == 0,

    "all_original_stale_removed":
        len(
            still_stale
        )
        == 0,

    "known_deleted_signatures_removed_from_text":
        signature_text_removed,

    "known_deleted_signatures_removed_from_chunks":
        signature_chunks_removed,

    "corrected_chunks_all_aligned":
        unaligned_chunks
        == 0,

    "corrected_no_nonspace_loss":
        corrected_uncovered_nonspace_chars
        == 0,

    "corrected_no_chunk_gaps":
        gap_boundaries
        == 0,
}


print()
print("=" * 120)
print("16. ASSERTIONS")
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
    "Article before/after :",
    ARTICLE_CSV,
)

print(
    "Corrected chunk audit :",
    CHUNK_CSV,
)

print(
    "Removed stale articles :",
    REMOVED_CSV,
)

print("=" * 120)
print("FIN")
print("=" * 120)