from __future__ import annotations

from collections import Counter
from pathlib import Path
from statistics import median
import inspect
import json
import math
import re
import shlex
import sys

import pandas as pd
from lxml import etree


# =============================================================================
# PATHS / CONSTANTS
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT),
)

import modules.chunking as rkb_chunking


XML_NAME = (
    "CL2013R0575EN0210010.0001.xml"
)

ORACLE_PATH = (
    ROOT
    / "tests_manual"
    / "test_22a"
    / "oracle_articles.json"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_24a"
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
    / "article_chunk_summary.csv"
)

CHUNK_CSV = (
    OUT_DIR
    / "canonical_chunks_audit.csv"
)

BOUNDARY_CSV = (
    OUT_DIR
    / "chunk_boundary_audit.csv"
)


CANONICAL_CELEX = (
    "02013R0575-20260626"
)


print("=" * 120)
print("TEST 24a - AUDIT DU CHUNKING RKB SUR TEXTE ACTIF CANONIQUE")
print("=" * 120)


# =============================================================================
# 1. RKB RUNTIME CONTRACT
# =============================================================================

print()
print("=" * 120)
print("1. CONTRAT RUNTIME DU CHUNKER RKB")
print("=" * 120)


required_attrs = [
    "chunk_document",
]


missing_attrs = [
    name
    for name
    in required_attrs
    if not hasattr(
        rkb_chunking,
        name,
    )
]


if missing_attrs:

    raise RuntimeError(
        "Attributs runtime manquants : "
        + ", ".join(
            missing_attrs
        )
    )


chunking_module_path = Path(
    inspect.getfile(
        rkb_chunking
    )
)


chunk_function_source = (
    inspect.getsource(
        rkb_chunking
        .chunk_document
    )
)


module_source = (
    inspect.getsource(
        rkb_chunking
    )
)


print(
    "chunking module :",
    chunking_module_path,
)


print(
    "chunk_document signature :",
    inspect.signature(
        rkb_chunking
        .chunk_document
    ),
)


uses_recursive_splitter = (
    "RecursiveCharacterTextSplitter"
    in module_source
)


print(
    "Uses RecursiveCharacterTextSplitter :",
    uses_recursive_splitter,
)


def first_int_setting(
    source,
    name,
):

    match = re.search(
        rf"""
        \b{name}\b
        \s*=\s*
        (?P<value>\d+)
        """,
        source,
        re.I | re.X,
    )


    if not match:

        return None


    return int(
        match.group(
            "value"
        )
    )


detected_chunk_size = (
    first_int_setting(
        module_source,
        "chunk_size",
    )
)


detected_chunk_overlap = (
    first_int_setting(
        module_source,
        "chunk_overlap",
    )
)


print(
    "Detected chunk_size :",
    detected_chunk_size,
)

print(
    "Detected chunk_overlap :",
    detected_chunk_overlap,
)


# =============================================================================
# 2. ORACLE ARTICLE STATES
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


state_counts = Counter(
    state_by_xml_id.values()
)


print()
print("=" * 120)
print("2. ORACLE ARTICLE")
print("=" * 120)

print(
    "Article states :",
    dict(
        state_counts
    ),
)


# =============================================================================
# 3. ARTICLE LABEL NORMALISATION
# =============================================================================

LABEL_RE = re.compile(
    r"^0*(\d+)([A-Z]*)$",
    re.I,
)


def legal_label(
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


# =============================================================================
# 4. LOCATE XML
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
# 5. FORMEX MODIFICATION STACK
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

        target, attrs = (
            parse_pi(
                node
            )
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
# 6. EXTRACT CANONICAL ACTIVE TEXT
# =============================================================================

def extract_active_text(
    article,
):

    state = (
        ModificationState()
    )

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


            # Same conservative scope as the previous oracle tests.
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
    "Canonical active articles :",
    len(
        active_texts
    ),
)


empty_articles = [
    xml_id
    for xml_id, text
    in active_texts.items()
    if not text
]


print(
    "Empty canonical article texts :",
    len(
        empty_articles
    ),
)


canonical_chars = sum(
    len(
        text
    )
    for text
    in active_texts.values()
)


canonical_nonspace_chars = sum(
    sum(
        1
        for char
        in text
        if not char.isspace()
    )
    for text
    in active_texts.values()
)


print(
    "Canonical raw characters :",
    canonical_chars,
)

print(
    "Canonical non-space characters :",
    canonical_nonspace_chars,
)


# =============================================================================
# 7. REFERENCE SPANS FOR BOUNDARY DIAGNOSTICS
#
# These are NOT production extractors and NOT a legal oracle.
# They only identify obvious citation spans to check whether a chunk boundary
# lands in the middle of them.
# =============================================================================

INTERNAL_REF_RE = re.compile(
    r"""
    \b
    Articles?
    \s+
    \d+[A-Za-z]*
    (?:
        \s*
        \([^)]*\)
    )*
    (?:
        \s*
        (?:
            ,
            |
            and
            |
            or
            |
            to
        )
        \s*
        \d+[A-Za-z]*
        (?:
            \s*
            \([^)]*\)
        )*
    )*
    """,
    re.I | re.X,
)


EXTERNAL_ACT_RE = re.compile(
    r"""
    \b
    (?:
        Regulation
        |
        Directive
        |
        Decision
    )
    \s*
    (?:\([^)]+\)\s*)?
    (?:No\s*)?
    \d{2,4}
    /
    \d{1,4}
    (?:
        /
        [A-Z]+
    )?
    """,
    re.I | re.X,
)


def citation_spans(
    text,
):

    spans = []


    for match in (
        INTERNAL_REF_RE.finditer(
            text
        )
    ):

        spans.append(
            (
                match.start(),
                match.end(),
                "INTERNAL_ARTICLE_REF",
                match.group(0),
            )
        )


    for match in (
        EXTERNAL_ACT_RE.finditer(
            text
        )
    ):

        spans.append(
            (
                match.start(),
                match.end(),
                "EXTERNAL_ACT_REF",
                match.group(0),
            )
        )


    return spans


# =============================================================================
# 8. ALIGN CHUNKS BACK TO SOURCE TEXT
# =============================================================================

def align_chunks(
    source,
    chunks,
):

    """
    Greedy monotonic exact alignment.

    LangChain chunks should normally be exact substrings of the source,
    possibly with leading/trailing whitespace stripped.

    We measure failures instead of assuming none.
    """

    results = []

    previous_start = 0


    for index, chunk_text in enumerate(
        chunks
    ):

        if chunk_text == "":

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
            chunk_text,
            previous_start,
        )


        if start < 0:

            # Diagnostic fallback:
            # look from the beginning in case repeated content caused
            # the greedy strategy to miss a legitimate occurrence.

            fallback = source.find(
                chunk_text
            )


            if fallback >= 0:

                start = fallback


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
                chunk_text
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


        # Chunks can overlap, so the next chunk can start before the
        # previous chunk ended. It should however not normally start
        # before the previous chunk's start.

        previous_start = start


    return results


# =============================================================================
# 9. CHARACTER COVERAGE
# =============================================================================

def coverage_metrics(
    source,
    aligned_rows,
):

    if not source:

        return {
            "covered_chars":
                0,

            "uncovered_chars":
                0,

            "uncovered_nonspace_chars":
                0,

            "duplicated_chars":
                0,

            "coverage_percent":
                100.0,

            "nonspace_coverage_percent":
                100.0,
        }


    coverage = [
        0
    ] * len(
        source
    )


    total_interval_chars = 0


    for row in aligned_rows:

        if not row[
            "aligned"
        ]:

            continue


        start = row[
            "start"
        ]

        end = row[
            "end"
        ]


        total_interval_chars += (
            end
            - start
        )


        for pos in range(
            start,
            end,
        ):

            coverage[
                pos
            ] += 1


    covered_chars = sum(
        1
        for value
        in coverage
        if value > 0
    )


    uncovered_chars = (
        len(
            source
        )
        - covered_chars
    )


    uncovered_nonspace_chars = sum(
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


    source_nonspace = sum(
        1
        for char
        in source
        if not char.isspace()
    )


    covered_nonspace = (
        source_nonspace
        - uncovered_nonspace_chars
    )


    duplicated_chars = (
        total_interval_chars
        - covered_chars
    )


    coverage_percent = (
        100.0
        * covered_chars
        / len(
            source
        )
        if source
        else 100.0
    )


    nonspace_coverage_percent = (
        100.0
        * covered_nonspace
        / source_nonspace
        if source_nonspace
        else 100.0
    )


    return {
        "covered_chars":
            covered_chars,

        "uncovered_chars":
            uncovered_chars,

        "uncovered_nonspace_chars":
            uncovered_nonspace_chars,

        "duplicated_chars":
            duplicated_chars,

        "coverage_percent":
            coverage_percent,

        "nonspace_coverage_percent":
            nonspace_coverage_percent,
    }


# =============================================================================
# 10. BOUNDARY CLASSIFICATION
# =============================================================================

def boundary_class(
    source,
    end,
):

    if end is None:

        return (
            "UNALIGNED"
        )


    if end >= len(
        source
    ):

        return (
            "ARTICLE_END"
        )


    before = source[
        end - 1
    ] if end > 0 else ""


    after = source[
        end
    ] if end < len(
        source
    ) else ""


    # Exact middle of an alphanumeric token.
    if (
        before
        and after
        and before.isalnum()
        and after.isalnum()
    ):

        return (
            "MID_WORD"
        )


    # Search last non-space character before the boundary.
    left = end - 1


    while (
        left >= 0
        and source[
            left
        ].isspace()
    ):

        left -= 1


    last_nonspace = (
        source[
            left
        ]
        if left >= 0
        else ""
    )


    # Detect explicit paragraph/newline structure around boundary.
    neighborhood = source[
        max(
            0,
            end - 3,
        ):
        min(
            len(
                source
            ),
            end + 3,
        )
    ]


    if (
        "\n\n"
        in neighborhood
    ):

        return (
            "PARAGRAPH_BOUNDARY"
        )


    if (
        "\n"
        in neighborhood
    ):

        return (
            "LINE_BOUNDARY"
        )


    if last_nonspace in {
        ".",
        "?",
        "!",
    }:

        return (
            "SENTENCE_BOUNDARY"
        )


    if last_nonspace in {
        ";",
        ":",
    }:

        return (
            "CLAUSE_BOUNDARY"
        )


    if (
        before.isspace()
        or after.isspace()
    ):

        return (
            "WHITESPACE_BOUNDARY"
        )


    return (
        "OTHER_BOUNDARY"
    )


def boundary_citation_hits(
    end,
    spans,
):

    if end is None:

        return []


    hits = []


    for (
        start,
        stop,
        kind,
        text,
    ) in spans:

        if (
            start
            < end
            < stop
        ):

            hits.append(
                (
                    kind,
                    text,
                )
            )


    return hits


# =============================================================================
# 11. PERCENTILE HELPER
# =============================================================================

def percentile(
    values,
    p,
):

    if not values:

        return 0


    ordered = sorted(
        values
    )


    if len(
        ordered
    ) == 1:

        return ordered[
            0
        ]


    position = (
        (
            len(
                ordered
            )
            - 1
        )
        * p
    )


    lower = math.floor(
        position
    )

    upper = math.ceil(
        position
    )


    if lower == upper:

        return ordered[
            lower
        ]


    fraction = (
        position
        - lower
    )


    return (
        ordered[
            lower
        ]
        * (
            1
            - fraction
        )
        +
        ordered[
            upper
        ]
        * fraction
    )


# =============================================================================
# 12. CANONICAL CHUNKING
# =============================================================================

article_rows = []

chunk_rows = []

boundary_rows = []


all_chunk_lengths = []

all_overlaps = []

all_positive_overlaps = []

all_gaps = []


total_chunks = 0

total_boundaries = 0

total_aligned_chunks = 0

total_unaligned_chunks = 0

total_uncovered_chars = 0

total_uncovered_nonspace_chars = 0

total_duplicated_chars = 0

deterministic_articles = 0

metadata_preserved_chunks = 0

metadata_failed_chunks = 0

chunk_total_coherent_articles = 0

chunk_index_coherent_articles = 0

articles_with_citation_split = 0

citation_split_boundaries = 0


sorted_articles = sorted(
    active_texts.items(),
    key=lambda item:
        (
            int(
                re.match(
                    r"\d+",
                    legal_label(
                        item[0]
                    ),
                ).group(0)
            )
            if re.match(
                r"\d+",
                legal_label(
                    item[0]
                ),
            )
            else 10**9,

            legal_label(
                item[0]
            ),
        ),
)


for xml_id, source_text in (
    sorted_articles
):

    article_label = (
        legal_label(
            xml_id
        )
    )


    canonical_metadata = {
        "document":
            "CRR_CANONICAL_T24A",

        "celex":
            CANONICAL_CELEX,

        "source":
            str(
                xml_path
            ),

        "id":
            f"CANONICAL_ARTICLE_{article_label}",

        "Article_number":
            article_label,

        "Article_Title":
            f"Article {article_label}",

        "level 1":
            "CANONICAL",

        "level 2":
            "",

        "no.oj":
            "",
    }


    canonical_doc = {
        "text":
            source_text,

        "metadata":
            canonical_metadata,
    }


    chunks_first = (
        rkb_chunking
        .chunk_document(
            canonical_doc
        )
    )


    chunks_second = (
        rkb_chunking
        .chunk_document(
            canonical_doc
        )
    )


    deterministic = (
        chunks_first
        == chunks_second
    )


    if deterministic:

        deterministic_articles += 1


    chunk_texts = [
        str(
            chunk.get(
                "text",
                ""
            )
            or ""
        )

        for chunk
        in chunks_first
    ]


    chunk_lengths = [
        len(
            text
        )
        for text
        in chunk_texts
    ]


    total_chunks += len(
        chunks_first
    )


    all_chunk_lengths.extend(
        chunk_lengths
    )


    alignment = (
        align_chunks(
            source_text,
            chunk_texts,
        )
    )


    aligned_count = sum(
        1
        for row
        in alignment
        if row[
            "aligned"
        ]
    )


    unaligned_count = (
        len(
            alignment
        )
        - aligned_count
    )


    total_aligned_chunks += (
        aligned_count
    )

    total_unaligned_chunks += (
        unaligned_count
    )


    coverage = (
        coverage_metrics(
            source_text,
            alignment,
        )
    )


    total_uncovered_chars += (
        coverage[
            "uncovered_chars"
        ]
    )


    total_uncovered_nonspace_chars += (
        coverage[
            "uncovered_nonspace_chars"
        ]
    )


    total_duplicated_chars += (
        coverage[
            "duplicated_chars"
        ]
    )


    citation_spans_for_article = (
        citation_spans(
            source_text
        )
    )


    article_citation_split_count = 0


    previous_aligned = None


    for chunk_position, (
        chunk,
        chunk_text,
        aligned,
    ) in enumerate(
        zip(
            chunks_first,
            chunk_texts,
            alignment,
        )
    ):

        metadata = (
            chunk.get(
                "metadata",
                {}
            )
        )


        if not isinstance(
            metadata,
            dict,
        ):

            metadata = {}


        metadata_preserved = (
            str(
                metadata.get(
                    "Article_number",
                    ""
                )
            )
            == article_label
            and
            str(
                metadata.get(
                    "celex",
                    ""
                )
            )
            == CANONICAL_CELEX
            and
            str(
                metadata.get(
                    "id",
                    ""
                )
            )
            == (
                f"CANONICAL_ARTICLE_"
                f"{article_label}"
            )
        )


        if metadata_preserved:

            metadata_preserved_chunks += 1

        else:

            metadata_failed_chunks += 1


        overlap_prev = None
        gap_prev = None


        if (
            previous_aligned is not None
            and aligned[
                "aligned"
            ]
            and previous_aligned[
                "aligned"
            ]
        ):

            previous_end = (
                previous_aligned[
                    "end"
                ]
            )

            current_start = (
                aligned[
                    "start"
                ]
            )


            delta = (
                previous_end
                - current_start
            )


            if delta >= 0:

                overlap_prev = (
                    delta
                )

                gap_prev = 0


                all_overlaps.append(
                    delta
                )


                if delta > 0:

                    all_positive_overlaps.append(
                        delta
                    )


            else:

                overlap_prev = 0

                gap_prev = (
                    -delta
                )


                all_overlaps.append(
                    0
                )

                all_gaps.append(
                    -delta
                )


        boundary = (
            boundary_class(
                source_text,
                aligned[
                    "end"
                ]
                if aligned[
                    "aligned"
                ]
                else None,
            )
        )


        citation_hits = (
            boundary_citation_hits(
                aligned[
                    "end"
                ]
                if aligned[
                    "aligned"
                ]
                else None,
                citation_spans_for_article,
            )
        )


        if citation_hits:

            article_citation_split_count += 1

            citation_split_boundaries += 1


        chunk_rows.append(
            {
                "article":
                    article_label,

                "xml_identifier":
                    xml_id,

                "chunk_position":
                    chunk_position,

                "chunk_index_metadata":
                    metadata.get(
                        "chunk_index",
                        "",
                    ),

                "chunk_total_metadata":
                    metadata.get(
                        "chunk_total",
                        "",
                    ),

                "chunk_length":
                    len(
                        chunk_text
                    ),

                "text_length_field":
                    chunk.get(
                        "text_length",
                        "",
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

                "overlap_with_previous":
                    (
                        overlap_prev
                        if overlap_prev
                        is not None
                        else ""
                    ),

                "gap_from_previous":
                    (
                        gap_prev
                        if gap_prev
                        is not None
                        else ""
                    ),

                "boundary_class":
                    boundary,

                "citation_split":
                    bool(
                        citation_hits
                    ),

                "citation_split_types":
                    "|".join(
                        sorted(
                            {
                                kind
                                for kind, _
                                in citation_hits
                            }
                        )
                    ),

                "citation_split_examples":
                    " || ".join(
                        text
                        for _, text
                        in citation_hits
                    )[
                        :1000
                    ],

                "metadata_preserved":
                    metadata_preserved,

                "text_preview":
                    chunk_text[
                        :300
                    ],
            }
        )


        if (
            chunk_position
            < len(
                chunks_first
            )
            - 1
        ):

            total_boundaries += 1


            boundary_rows.append(
                {
                    "article":
                        article_label,

                    "boundary_after_chunk":
                        chunk_position,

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

                    "boundary_class":
                        boundary,

                    "citation_split":
                        bool(
                            citation_hits
                        ),

                    "citation_split_types":
                        "|".join(
                            sorted(
                                {
                                    kind
                                    for kind, _
                                    in citation_hits
                                }
                            )
                        ),

                    "citation_examples":
                        " || ".join(
                            text
                            for _, text
                            in citation_hits
                        )[
                            :1000
                        ],

                    "chunk_length":
                        len(
                            chunk_text
                        ),
                }
            )


        previous_aligned = (
            aligned
        )


    if (
        article_citation_split_count
        > 0
    ):

        articles_with_citation_split += 1


    # -------------------------------------------------------------------------
    # Metadata chunk_total consistency
    # -------------------------------------------------------------------------

    chunk_totals = [
        chunk.get(
            "metadata",
            {}
        ).get(
            "chunk_total"
        )

        for chunk
        in chunks_first

        if isinstance(
            chunk.get(
                "metadata",
                {}
            ),
            dict,
        )
    ]


    valid_chunk_totals = [
        value
        for value
        in chunk_totals
        if value is not None
    ]


    chunk_total_coherent = bool(
        chunks_first
    )


    if chunks_first:

        if (
            len(
                valid_chunk_totals
            )
            != len(
                chunks_first
            )
        ):

            chunk_total_coherent = False


        else:

            try:

                normalized_totals = {
                    int(
                        value
                    )
                    for value
                    in valid_chunk_totals
                }


                chunk_total_coherent = (
                    normalized_totals
                    == {
                        len(
                            chunks_first
                        )
                    }
                )


            except Exception:

                chunk_total_coherent = False


    if chunk_total_coherent:

        chunk_total_coherent_articles += 1


    # -------------------------------------------------------------------------
    # chunk_index consistency
    #
    # We do not assume zero-based or one-based.
    # We only require unique monotonically consecutive indexes.
    # -------------------------------------------------------------------------

    chunk_indexes = [
        chunk.get(
            "metadata",
            {}
        ).get(
            "chunk_index"
        )

        for chunk
        in chunks_first

        if isinstance(
            chunk.get(
                "metadata",
                {}
            ),
            dict,
        )
    ]


    chunk_index_coherent = bool(
        chunks_first
    )


    if chunks_first:

        if (
            len(
                chunk_indexes
            )
            != len(
                chunks_first
            )
            or any(
                value is None
                for value
                in chunk_indexes
            )
        ):

            chunk_index_coherent = False


        else:

            try:

                normalized_indexes = [
                    int(
                        value
                    )
                    for value
                    in chunk_indexes
                ]


                if (
                    len(
                        set(
                            normalized_indexes
                        )
                    )
                    != len(
                        normalized_indexes
                    )
                ):

                    chunk_index_coherent = False


                elif len(
                    normalized_indexes
                ) > 1:

                    differences = [
                        right
                        - left

                        for left, right
                        in zip(
                            normalized_indexes,
                            normalized_indexes[
                                1:
                            ],
                        )
                    ]


                    chunk_index_coherent = all(
                        value == 1
                        for value
                        in differences
                    )


            except Exception:

                chunk_index_coherent = False


    if chunk_index_coherent:

        chunk_index_coherent_articles += 1


    article_rows.append(
        {
            "article":
                article_label,

            "xml_identifier":
                xml_id,

            "source_chars":
                len(
                    source_text
                ),

            "source_nonspace_chars":
                sum(
                    1
                    for char
                    in source_text
                    if not char.isspace()
                ),

            "chunks":
                len(
                    chunks_first
                ),

            "min_chunk_length":
                min(
                    chunk_lengths
                )
                if chunk_lengths
                else 0,

            "median_chunk_length":
                median(
                    chunk_lengths
                )
                if chunk_lengths
                else 0,

            "max_chunk_length":
                max(
                    chunk_lengths
                )
                if chunk_lengths
                else 0,

            "aligned_chunks":
                aligned_count,

            "unaligned_chunks":
                unaligned_count,

            "covered_chars":
                coverage[
                    "covered_chars"
                ],

            "uncovered_chars":
                coverage[
                    "uncovered_chars"
                ],

            "uncovered_nonspace_chars":
                coverage[
                    "uncovered_nonspace_chars"
                ],

            "duplicated_chars":
                coverage[
                    "duplicated_chars"
                ],

            "coverage_percent":
                coverage[
                    "coverage_percent"
                ],

            "nonspace_coverage_percent":
                coverage[
                    "nonspace_coverage_percent"
                ],

            "deterministic":
                deterministic,

            "chunk_total_coherent":
                chunk_total_coherent,

            "chunk_index_coherent":
                chunk_index_coherent,

            "citation_spans_detected":
                len(
                    citation_spans_for_article
                ),

            "citation_split_boundaries":
                article_citation_split_count,
        }
    )


# =============================================================================
# 13. DATAFRAMES
# =============================================================================

article_df = pd.DataFrame(
    article_rows
)

chunk_df = pd.DataFrame(
    chunk_rows
)

boundary_df = pd.DataFrame(
    boundary_rows
)


article_df.to_csv(
    ARTICLE_CSV,
    index=False,
    encoding="utf-8-sig",
)


chunk_df.to_csv(
    CHUNK_CSV,
    index=False,
    encoding="utf-8-sig",
)


boundary_df.to_csv(
    BOUNDARY_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 14. GLOBAL DISTRIBUTIONS
# =============================================================================

boundary_class_counts = (
    boundary_df[
        "boundary_class"
    ]
    .value_counts()
    .to_dict()
    if len(
        boundary_df
    )
    else {}
)


chunks_per_article = (
    article_df[
        "chunks"
    ].tolist()
)


articles_with_one_chunk = int(
    (
        article_df[
            "chunks"
        ]
        == 1
    ).sum()
)


articles_with_multiple_chunks = int(
    (
        article_df[
            "chunks"
        ]
        > 1
    ).sum()
)


chunks_lt_50 = sum(
    1
    for value
    in all_chunk_lengths
    if value < 50
)


chunks_lt_100 = sum(
    1
    for value
    in all_chunk_lengths
    if value < 100
)


chunks_lt_200 = sum(
    1
    for value
    in all_chunk_lengths
    if value < 200
)


chunks_gt_detected_size = (
    sum(
        1
        for value
        in all_chunk_lengths
        if (
            detected_chunk_size
            is not None
            and value
            > detected_chunk_size
        )
    )
    if detected_chunk_size
    is not None
    else None
)


zero_overlap_boundaries = sum(
    1
    for value
    in all_overlaps
    if value == 0
)


positive_overlap_boundaries = sum(
    1
    for value
    in all_overlaps
    if value > 0
)


overlap_boundaries_total = len(
    all_overlaps
)


gap_boundaries = len(
    all_gaps
)


average_overlap = (
    sum(
        all_overlaps
    )
    / len(
        all_overlaps
    )
    if all_overlaps
    else 0.0
)


median_overlap = (
    median(
        all_overlaps
    )
    if all_overlaps
    else 0.0
)


median_positive_overlap = (
    median(
        all_positive_overlaps
    )
    if all_positive_overlaps
    else 0.0
)


p95_overlap = (
    percentile(
        all_overlaps,
        0.95,
    )
    if all_overlaps
    else 0.0
)


# =============================================================================
# 15. PRINT GLOBAL SUMMARY
# =============================================================================

print()
print("=" * 120)
print("3. CHUNK COUNTS")
print("=" * 120)

print(
    "Canonical articles :",
    len(
        article_df
    ),
)

print(
    "Total chunks :",
    total_chunks,
)

print(
    "Articles with one chunk :",
    articles_with_one_chunk,
)

print(
    "Articles with multiple chunks :",
    articles_with_multiple_chunks,
)

print(
    "Chunks/article min :",
    min(
        chunks_per_article
    )
    if chunks_per_article
    else 0,
)

print(
    "Chunks/article median :",
    median(
        chunks_per_article
    )
    if chunks_per_article
    else 0,
)

print(
    "Chunks/article p95 :",
    round(
        percentile(
            chunks_per_article,
            0.95,
        ),
        2,
    )
    if chunks_per_article
    else 0,
)

print(
    "Chunks/article max :",
    max(
        chunks_per_article
    )
    if chunks_per_article
    else 0,
)


print()
print("=" * 120)
print("4. CHUNK LENGTH DISTRIBUTION")
print("=" * 120)

print(
    "Chunk length min :",
    min(
        all_chunk_lengths
    )
    if all_chunk_lengths
    else 0,
)

print(
    "Chunk length median :",
    median(
        all_chunk_lengths
    )
    if all_chunk_lengths
    else 0,
)

print(
    "Chunk length p95 :",
    round(
        percentile(
            all_chunk_lengths,
            0.95,
        ),
        2,
    )
    if all_chunk_lengths
    else 0,
)

print(
    "Chunk length max :",
    max(
        all_chunk_lengths
    )
    if all_chunk_lengths
    else 0,
)

print(
    "Chunks < 50 chars :",
    chunks_lt_50,
)

print(
    "Chunks < 100 chars :",
    chunks_lt_100,
)

print(
    "Chunks < 200 chars :",
    chunks_lt_200,
)


if (
    chunks_gt_detected_size
    is not None
):

    print(
        "Chunks > detected chunk_size :",
        chunks_gt_detected_size,
    )


print()
print("=" * 120)
print("5. EXACT SOURCE ALIGNMENT / COVERAGE")
print("=" * 120)

print(
    "Aligned chunks :",
    total_aligned_chunks,
)

print(
    "Unaligned chunks :",
    total_unaligned_chunks,
)

print(
    "Canonical raw chars :",
    canonical_chars,
)

print(
    "Uncovered raw chars :",
    total_uncovered_chars,
)

print(
    "Uncovered NON-SPACE chars :",
    total_uncovered_nonspace_chars,
)

print(
    "Duplicated chars due to overlap :",
    total_duplicated_chars,
)


raw_global_coverage = (
    100.0
    * (
        canonical_chars
        - total_uncovered_chars
    )
    / canonical_chars
    if canonical_chars
    else 100.0
)


nonspace_global_coverage = (
    100.0
    * (
        canonical_nonspace_chars
        - total_uncovered_nonspace_chars
    )
    / canonical_nonspace_chars
    if canonical_nonspace_chars
    else 100.0
)


duplication_inflation = (
    100.0
    * total_duplicated_chars
    / canonical_chars
    if canonical_chars
    else 0.0
)


print(
    "Raw character coverage % :",
    round(
        raw_global_coverage,
        4,
    ),
)

print(
    "Non-space character coverage % :",
    round(
        nonspace_global_coverage,
        4,
    ),
)

print(
    "Duplication inflation % :",
    round(
        duplication_inflation,
        4,
    ),
)


print()
print("=" * 120)
print("6. ACTUAL OVERLAP BETWEEN CONSECUTIVE CHUNKS")
print("=" * 120)

print(
    "Measured boundaries :",
    overlap_boundaries_total,
)

print(
    "Positive-overlap boundaries :",
    positive_overlap_boundaries,
)

print(
    "Zero-overlap boundaries :",
    zero_overlap_boundaries,
)

print(
    "Gap boundaries :",
    gap_boundaries,
)

print(
    "Average overlap chars :",
    round(
        average_overlap,
        2,
    ),
)

print(
    "Median overlap chars :",
    median_overlap,
)

print(
    "Median POSITIVE overlap chars :",
    median_positive_overlap,
)

print(
    "P95 overlap chars :",
    round(
        p95_overlap,
        2,
    ),
)


if overlap_boundaries_total:

    print(
        "Zero-overlap % :",
        round(
            100.0
            * zero_overlap_boundaries
            / overlap_boundaries_total,
            2,
        ),
    )

    print(
        "Positive-overlap % :",
        round(
            100.0
            * positive_overlap_boundaries
            / overlap_boundaries_total,
            2,
        ),
    )


print()
print("=" * 120)
print("7. BOUNDARY QUALITY")
print("=" * 120)

print(
    "Boundary classes :",
    boundary_class_counts,
)

print(
    "Citation split boundaries :",
    citation_split_boundaries,
)

print(
    "Articles with >=1 citation split :",
    articles_with_citation_split,
)


if total_boundaries:

    print(
        "Citation split boundary % :",
        round(
            100.0
            * citation_split_boundaries
            / total_boundaries,
            4,
        ),
    )


print()
print("=" * 120)
print("8. METADATA / DETERMINISM")
print("=" * 120)

print(
    "Deterministic articles :",
    deterministic_articles,
    "/",
    len(
        article_df
    ),
)

print(
    "chunk_total coherent articles :",
    chunk_total_coherent_articles,
    "/",
    len(
        article_df
    ),
)

print(
    "chunk_index coherent articles :",
    chunk_index_coherent_articles,
    "/",
    len(
        article_df
    ),
)

print(
    "Metadata-preserved chunks :",
    metadata_preserved_chunks,
)

print(
    "Metadata-failed chunks :",
    metadata_failed_chunks,
)


# =============================================================================
# 16. TOP ARTICLES
# =============================================================================

print()
print("=" * 120)
print("9. TOP ARTICLES BY CHUNK COUNT")
print("=" * 120)


top_articles = (
    article_df
    .sort_values(
        by=[
            "chunks",
            "source_chars",
        ],
        ascending=[
            False,
            False,
        ],
    )
    .head(
        30
    )
)


print(
    top_articles[
        [
            "article",
            "source_chars",
            "chunks",
            "min_chunk_length",
            "median_chunk_length",
            "max_chunk_length",
            "duplicated_chars",
            "coverage_percent",
            "citation_split_boundaries",
        ]
    ]
    .to_string(
        index=False
    )
)


# =============================================================================
# 17. SMALLEST CHUNKS
# =============================================================================

print()
print("=" * 120)
print("10. SMALLEST CHUNKS")
print("=" * 120)


smallest_chunks = (
    chunk_df
    .sort_values(
        by=[
            "chunk_length",
            "article",
            "chunk_position",
        ],
        ascending=[
            True,
            True,
            True,
        ],
    )
    .head(
        50
    )
)


print(
    smallest_chunks[
        [
            "article",
            "chunk_position",
            "chunk_length",
            "boundary_class",
            "text_preview",
        ]
    ]
    .to_string(
        index=False
    )
)


# =============================================================================
# 18. CITATION SPLIT EXAMPLES
# =============================================================================

print()
print("=" * 120)
print("11. CITATION SPLIT EXAMPLES")
print("=" * 120)


citation_split_df = (
    boundary_df[
        boundary_df[
            "citation_split"
        ]
        == True
    ]
)


if len(
    citation_split_df
):

    print(
        citation_split_df[
            [
                "article",
                "boundary_after_chunk",
                "boundary_class",
                "citation_split_types",
                "citation_examples",
            ]
        ]
        .head(
            60
        )
        .to_string(
            index=False
        )
    )


else:

    print(
        "NONE"
    )


# =============================================================================
# 19. SUMMARY JSON
# =============================================================================

summary = {
    "runtime": {
        "chunking_module":
            str(
                chunking_module_path
            ),

        "chunk_document_signature":
            str(
                inspect.signature(
                    rkb_chunking
                    .chunk_document
                )
            ),

        "uses_recursive_character_text_splitter":
            uses_recursive_splitter,

        "detected_chunk_size":
            detected_chunk_size,

        "detected_chunk_overlap":
            detected_chunk_overlap,
    },

    "canonical_input": {
        "xml":
            str(
                xml_path
            ),

        "article_state_counts":
            dict(
                state_counts
            ),

        "active_articles":
            len(
                active_texts
            ),

        "empty_active_articles":
            len(
                empty_articles
            ),

        "raw_characters":
            canonical_chars,

        "nonspace_characters":
            canonical_nonspace_chars,
    },

    "chunk_counts": {
        "total":
            total_chunks,

        "articles_one_chunk":
            articles_with_one_chunk,

        "articles_multiple_chunks":
            articles_with_multiple_chunks,

        "per_article_min":
            min(
                chunks_per_article
            )
            if chunks_per_article
            else 0,

        "per_article_median":
            median(
                chunks_per_article
            )
            if chunks_per_article
            else 0,

        "per_article_p95":
            percentile(
                chunks_per_article,
                0.95,
            )
            if chunks_per_article
            else 0,

        "per_article_max":
            max(
                chunks_per_article
            )
            if chunks_per_article
            else 0,
    },

    "chunk_lengths": {
        "min":
            min(
                all_chunk_lengths
            )
            if all_chunk_lengths
            else 0,

        "median":
            median(
                all_chunk_lengths
            )
            if all_chunk_lengths
            else 0,

        "p95":
            percentile(
                all_chunk_lengths,
                0.95,
            )
            if all_chunk_lengths
            else 0,

        "max":
            max(
                all_chunk_lengths
            )
            if all_chunk_lengths
            else 0,

        "lt_50":
            chunks_lt_50,

        "lt_100":
            chunks_lt_100,

        "lt_200":
            chunks_lt_200,

        "gt_detected_chunk_size":
            chunks_gt_detected_size,
    },

    "alignment_and_coverage": {
        "aligned_chunks":
            total_aligned_chunks,

        "unaligned_chunks":
            total_unaligned_chunks,

        "raw_uncovered_chars":
            total_uncovered_chars,

        "uncovered_nonspace_chars":
            total_uncovered_nonspace_chars,

        "duplicated_chars":
            total_duplicated_chars,

        "raw_coverage_percent":
            raw_global_coverage,

        "nonspace_coverage_percent":
            nonspace_global_coverage,

        "duplication_inflation_percent":
            duplication_inflation,
    },

    "overlap": {
        "measured_boundaries":
            overlap_boundaries_total,

        "positive_overlap_boundaries":
            positive_overlap_boundaries,

        "zero_overlap_boundaries":
            zero_overlap_boundaries,

        "gap_boundaries":
            gap_boundaries,

        "average_chars":
            average_overlap,

        "median_chars":
            median_overlap,

        "median_positive_chars":
            median_positive_overlap,

        "p95_chars":
            p95_overlap,

        "zero_overlap_percent":
            (
                100.0
                * zero_overlap_boundaries
                / overlap_boundaries_total
                if overlap_boundaries_total
                else 0.0
            ),

        "positive_overlap_percent":
            (
                100.0
                * positive_overlap_boundaries
                / overlap_boundaries_total
                if overlap_boundaries_total
                else 0.0
            ),
    },

    "boundaries": {
        "total":
            total_boundaries,

        "class_counts":
            boundary_class_counts,

        "citation_split_boundaries":
            citation_split_boundaries,

        "articles_with_citation_split":
            articles_with_citation_split,

        "citation_split_percent":
            (
                100.0
                * citation_split_boundaries
                / total_boundaries
                if total_boundaries
                else 0.0
            ),
    },

    "metadata_and_determinism": {
        "deterministic_articles":
            deterministic_articles,

        "articles_total":
            len(
                article_df
            ),

        "chunk_total_coherent_articles":
            chunk_total_coherent_articles,

        "chunk_index_coherent_articles":
            chunk_index_coherent_articles,

        "metadata_preserved_chunks":
            metadata_preserved_chunks,

        "metadata_failed_chunks":
            metadata_failed_chunks,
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
# 20. STRUCTURAL ASSERTIONS ONLY
#
# Important:
# no expected chunk count / overlap percentage / quality KPI is imposed.
# Those are precisely what this test is measuring.
# =============================================================================

checks = {
    "active_articles_737":
        len(
            active_texts
        )
        == 737,

    "canonical_input_nonzero":
        canonical_chars
        > 0,

    "all_active_articles_chunked":
        len(
            article_df
        )
        == len(
            active_texts
        )
        and all(
            value > 0
            for value
            in article_df[
                "chunks"
            ]
        ),

    "chunk_rows_equal_total":
        len(
            chunk_df
        )
        == total_chunks,

    "boundary_rows_consistent":
        len(
            boundary_df
        )
        == sum(
            max(
                0,
                int(
                    value
                )
                - 1,
            )
            for value
            in article_df[
                "chunks"
            ]
        ),

    "determinism_classification_complete":
        (
            deterministic_articles
            <= len(
                article_df
            )
        ),

    "metadata_classification_complete":
        (
            metadata_preserved_chunks
            + metadata_failed_chunks
        )
        == total_chunks,

    "alignment_classification_complete":
        (
            total_aligned_chunks
            + total_unaligned_chunks
        )
        == total_chunks,

    "citation_split_subset_boundaries":
        citation_split_boundaries
        <= total_boundaries,
}


print()
print("=" * 120)
print("12. ASSERTIONS")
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
    "Article summary :",
    ARTICLE_CSV,
)

print(
    "Chunk audit :",
    CHUNK_CSV,
)

print(
    "Boundary audit :",
    BOUNDARY_CSV,
)

print("=" * 120)
print("FIN")
print("=" * 120)