from __future__ import annotations

from collections import Counter
from pathlib import Path
import inspect
import json
import re
import sys
import warnings

import pandas as pd
from bs4 import BeautifulSoup
from lxml import etree


# =============================================================================
# PROJECT / RUNTIME
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT),
)

import modules.xml_parser as rkb_xml_parser


try:
    from bs4 import XMLParsedAsHTMLWarning

    warnings.filterwarnings(
        "ignore",
        category=XMLParsedAsHTMLWarning,
    )
except Exception:
    pass


XML_NAME = (
    "CL2013R0575EN0210010.0001.xml"
)


OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_24d"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


SUMMARY_JSON = (
    OUT_DIR
    / "summary.json"
)

TABLE_CSV = (
    OUT_DIR
    / "table_fidelity_audit.csv"
)

TABLE_CELL_CSV = (
    OUT_DIR
    / "table_cells.csv"
)

FORMULA_CSV = (
    OUT_DIR
    / "formula_fidelity_audit.csv"
)

FORMULA_MARKUP_CSV = (
    OUT_DIR
    / "formula_markup_inventory.csv"
)

ARTICLE_CSV = (
    OUT_DIR
    / "article_rich_structure_summary.csv"
)


print("=" * 120)
print("TEST 24d - FORMEX TABLES / FORMULAS FIDELITY AUDIT")
print("=" * 120)


# =============================================================================
# 1. LOCATE FROZEN XML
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


XML_PATH = (
    xml_candidates[0]
)


print()
print("=" * 120)
print("1. INPUT / RUNTIME")
print("=" * 120)

print(
    "XML :",
    XML_PATH,
)

print(
    "xml_parser runtime :",
    inspect.getfile(
        rkb_xml_parser
    ),
)


raw_xml = (
    XML_PATH.read_text(
        encoding="utf-8"
    )
)


# =============================================================================
# 2. GENERIC HELPERS
# =============================================================================

def lname(
    node,
):

    if not isinstance(
        getattr(
            node,
            "tag",
            None,
        ),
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


def compact(
    value,
):

    """
    Remove all whitespace.

    Useful for checking whether RKB retained the textual sequence even if
    formatting/newlines/tabs have changed.
    """

    return re.sub(
        r"\s+",
        "",
        str(
            value
            or ""
        ),
    )


def normalize_ws(
    value,
):

    return " ".join(
        str(
            value
            or ""
        ).split()
    )


ARTICLE_RE = re.compile(
    r"^0*(\d+)([A-Z]*)$",
    re.I,
)


def normalize_article(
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


    match = (
        ARTICLE_RE.fullmatch(
            value
        )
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


def element_text(
    node,
):

    return "".join(
        node.itertext()
    )


def xml_preview(
    node,
    limit=1500,
):

    value = etree.tostring(
        node,
        encoding="unicode",
        with_tail=False,
    )


    return value[
        :limit
    ]


# =============================================================================
# 3. RAW MODIFICATION STACK
#
# Same principle as T24a2:
#
# remove all regions that are inside an open ACTION=DELETED scope.
#
# This remains diagnostic/test code only.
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
        self.deleted_opens = 0
        self.replaced_opens = 0
        self.inserted_opens = 0

        self.unmatched_closes = 0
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

            # PAGE and all other processing instructions are neutral.
            return


        self.closes += 1


        close_id = (
            attrs.get(
                "ID"
            )
        )

        close_ref = (
            attrs.get(
                "IDREF"
            )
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

        # Do not retain any processing instruction.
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

        "cleaned_chars":
            len(
                cleaned
            ),
    }


    return (
        cleaned,
        stats,
    )


cleaned_xml, pi_stats = (
    strip_deleted_regions(
        raw_xml
    )
)


print()
print("=" * 120)
print("2. ACTIVE-STATE FILTER")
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
# 4. PARSE RAW AND ACTIVE XML WITH LXML
# =============================================================================

lxml_parser = etree.XMLParser(
    recover=False,
    huge_tree=True,
    resolve_entities=False,
    no_network=True,
    remove_blank_text=False,
)


raw_root = etree.fromstring(
    raw_xml.encode(
        "utf-8"
    ),
    parser=lxml_parser,
)


active_root = etree.fromstring(
    cleaned_xml.encode(
        "utf-8"
    ),
    parser=etree.XMLParser(
        recover=False,
        huge_tree=True,
        resolve_entities=False,
        no_network=True,
        remove_blank_text=False,
    ),
)


def count_tag(
    root,
    tag_name,
):

    tag_name = (
        tag_name.upper()
    )


    return sum(
        1
        for node
        in root.iter()
        if lname(
            node
        )
        == tag_name
    )


raw_counts = {
    "ARTICLE":
        count_tag(
            raw_root,
            "ARTICLE",
        ),

    "TBL":
        count_tag(
            raw_root,
            "TBL",
        ),

    "ROW":
        count_tag(
            raw_root,
            "ROW",
        ),

    "CELL":
        count_tag(
            raw_root,
            "CELL",
        ),

    "FORMULA":
        count_tag(
            raw_root,
            "FORMULA",
        ),

    "FORMULA.S":
        count_tag(
            raw_root,
            "FORMULA.S",
        ),
}


active_counts = {
    "ARTICLE":
        count_tag(
            active_root,
            "ARTICLE",
        ),

    "TBL":
        count_tag(
            active_root,
            "TBL",
        ),

    "ROW":
        count_tag(
            active_root,
            "ROW",
        ),

    "CELL":
        count_tag(
            active_root,
            "CELL",
        ),

    "FORMULA":
        count_tag(
            active_root,
            "FORMULA",
        ),

    "FORMULA.S":
        count_tag(
            active_root,
            "FORMULA.S",
        ),
}


print()
print("=" * 120)
print("3. RAW vs ACTIVE STRUCTURAL INVENTORY")
print("=" * 120)

print(
    "RAW :",
    raw_counts,
)

print(
    "ACTIVE :",
    active_counts,
)


# =============================================================================
# 5. RKB PRODUCTION-LIKE SERIALISATION OF CLEAN ACTIVE XML
#
# We use the actual current RegDocument implementation.
#
# Legal selection was fixed only by the test harness before this step.
# =============================================================================

def make_reg_document(
    xml_text,
):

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


active_document = (
    make_reg_document(
        cleaned_xml
    )
)


active_docs = (
    production_process_dump(
        active_document.dump()
    )
)


def article_map(
    docs,
):

    result = {}


    for doc in docs:

        metadata = doc.get(
            "metadata",
            {}
        )


        if not isinstance(
            metadata,
            dict,
        ):

            continue


        label = normalize_article(
            metadata.get(
                "Article_number",
                ""
            )
        )


        if not label:

            continue


        result[
            label
        ] = doc


    return result


rkb_articles = (
    article_map(
        active_docs
    )
)


print()
print("=" * 120)
print("4. RKB ACTIVE PRODUCTION-LIKE OUTPUT")
print("=" * 120)

print(
    "All docs :",
    len(
        active_docs
    ),
)

print(
    "Article docs :",
    len(
        rkb_articles
    ),
)


# =============================================================================
# 6. MAP RICH STRUCTURES TO THE RKB AUTONOMOUS ARTICLE
#
# Important:
#
# Article 520 contains nested quoted ARTICLE 50A-50D.
#
# RKB does not promote these nested articles. Their content belongs to the
# outer autonomous Article 520.
#
# Therefore select the OUTERMOST ARTICLE ancestor.
# =============================================================================

def autonomous_article_for_node(
    node,
):

    article_ancestors = []


    current = (
        node.getparent()
    )


    while current is not None:

        if lname(
            current
        ) == "ARTICLE":

            article_ancestors.append(
                current
            )


        current = (
            current.getparent()
        )


    if not article_ancestors:

        return ""


    outermost = (
        article_ancestors[
            -1
        ]
    )


    return normalize_article(
        outermost.get(
            "IDENTIFIER",
            ""
        )
    )


# =============================================================================
# 7. TABLE HELPERS
# =============================================================================

def descendants_by_name(
    node,
    tag_name,
):

    tag_name = (
        tag_name.upper()
    )


    return [
        child
        for child
        in node.iter()
        if lname(
            child
        )
        == tag_name
    ]


def table_rows(
    tbl,
):

    return descendants_by_name(
        tbl,
        "ROW",
    )


def row_cells(
    row,
):

    return [
        child
        for child
        in row
        if lname(
            child
        )
        == "CELL"
    ]


def cell_span_value(
    cell,
    attr,
):

    value = (
        cell.get(
            attr
        )
        or ""
    )


    try:

        return int(
            value
        )

    except Exception:

        return (
            1
            if not value
            else None
        )


def explicit_table_matrix(
    tbl,
):

    """
    Diagnostic representation.

    This does NOT attempt to expand ROWSPAN/COLSPAN.
    It simply preserves row order and CELL metadata.

    Example:
        r1: c1='Credit quality step' | c2='1' | ...
        r2: c1='Risk weight'        | c2='0 %' | ...
    """

    lines = []


    for row_index, row in enumerate(
        table_rows(
            tbl
        ),
        start=1,
    ):

        cells = (
            row_cells(
                row
            )
        )


        rendered = []


        for physical_index, cell in enumerate(
            cells,
            start=1,
        ):

            col = (
                cell.get(
                    "COL"
                )
                or str(
                    physical_index
                )
            )


            rowspan = (
                cell.get(
                    "ROWSPAN"
                )
                or "1"
            )


            colspan = (
                cell.get(
                    "COLSPAN"
                )
                or "1"
            )


            value = (
                normalize_ws(
                    element_text(
                        cell
                    )
                )
            )


            rendered.append(
                (
                    f"c{col}"
                    f"[rspan={rowspan},cspan={colspan}]"
                    f"={value!r}"
                )
            )


        lines.append(
            (
                f"r{row_index}: "
                + " | ".join(
                    rendered
                )
            )
        )


    return "\n".join(
        lines
    )


# =============================================================================
# 8. TABLE AUDIT
# =============================================================================

table_rows_output = []

table_cell_rows = []


active_tables = [
    node
    for node
    in active_root.iter()
    if lname(
        node
    )
    == "TBL"
]


for table_index, tbl in enumerate(
    active_tables,
    start=1,
):

    article = (
        autonomous_article_for_node(
            tbl
        )
    )


    rows = (
        table_rows(
            tbl
        )
    )


    cells = (
        descendants_by_name(
            tbl,
            "CELL",
        )
    )


    xml_text = (
        element_text(
            tbl
        )
    )


    xml_compact = (
        compact(
            xml_text
        )
    )


    rkb_text = str(
        rkb_articles.get(
            article,
            {}
        ).get(
            "text",
            ""
        )
    )


    rkb_compact = (
        compact(
            rkb_text
        )
    )


    table_text_found = bool(
        xml_compact
        and xml_compact
        in rkb_compact
    )


    header_rows = sum(
        1
        for row
        in rows
        if str(
            row.get(
                "TYPE",
                ""
            )
        ).upper()
        == "HEADER"
    )


    header_cells = sum(
        1
        for cell
        in cells
        if str(
            cell.get(
                "TYPE",
                ""
            )
        ).upper()
        == "HEADER"
    )


    rowspan_cells = sum(
        1
        for cell
        in cells
        if cell.get(
            "ROWSPAN"
        )
    )


    colspan_cells = sum(
        1
        for cell
        in cells
        if cell.get(
            "COLSPAN"
        )
    )


    rowspans_gt_1 = sum(
        1
        for cell
        in cells
        if (
            cell_span_value(
                cell,
                "ROWSPAN",
            )
            not in {
                None,
                1,
            }
        )
    )


    colspans_gt_1 = sum(
        1
        for cell
        in cells
        if (
            cell_span_value(
                cell,
                "COLSPAN",
            )
            not in {
                None,
                1,
            }
        )
    )


    declared_cols_raw = (
        tbl.get(
            "COLS"
        )
        or ""
    )


    try:

        declared_cols = int(
            declared_cols_raw
        )

    except Exception:

        declared_cols = None


    cell_texts = [
        normalize_ws(
            element_text(
                cell
            )
        )
        for cell
        in cells
    ]


    nonempty_cell_texts = [
        value
        for value
        in cell_texts
        if value
    ]


    cell_values_found = sum(
        1
        for value
        in nonempty_cell_texts
        if compact(
            value
        )
        in rkb_compact
    )


    all_nonempty_cells_found = (
        cell_values_found
        == len(
            nonempty_cell_texts
        )
    )


    # Explicit structure fields are not carried in Article text+metadata.
    # We still inspect metadata dynamically rather than only assuming this.

    rkb_metadata = (
        rkb_articles.get(
            article,
            {}
        ).get(
            "metadata",
            {}
        )
    )


    metadata_keys_upper = {
        str(
            key
        ).upper()
        for key
        in (
            rkb_metadata.keys()
            if isinstance(
                rkb_metadata,
                dict,
            )
            else []
        )
    }


    structure_metadata_keys = sorted(
        key
        for key
        in metadata_keys_upper
        if any(
            token in key
            for token
            in {
                "TABLE",
                "TBL",
                "ROW",
                "CELL",
                "COLSPAN",
                "ROWSPAN",
            }
        )
    )


    table_rows_output.append(
        {
            "table_index":
                table_index,

            "article":
                article,

            "no_seq":
                tbl.get(
                    "NO.SEQ",
                    "",
                ),

            "declared_cols":
                (
                    declared_cols
                    if declared_cols
                    is not None
                    else ""
                ),

            "rows":
                len(
                    rows
                ),

            "cells":
                len(
                    cells
                ),

            "header_rows":
                header_rows,

            "header_cells":
                header_cells,

            "cells_with_rowspan_attr":
                rowspan_cells,

            "cells_with_colspan_attr":
                colspan_cells,

            "rowspan_gt_1":
                rowspans_gt_1,

            "colspan_gt_1":
                colspans_gt_1,

            "has_merged_cells":
                (
                    rowspans_gt_1
                    > 0
                    or colspans_gt_1
                    > 0
                ),

            "xml_text_chars":
                len(
                    xml_text
                ),

            "xml_compact_chars":
                len(
                    xml_compact
                ),

            "nonempty_cells":
                len(
                    nonempty_cell_texts
                ),

            "cell_values_found_in_rkb":
                cell_values_found,

            "all_nonempty_cell_values_found":
                all_nonempty_cells_found,

            "whole_compact_table_text_found":
                table_text_found,

            "explicit_table_structure_metadata_keys":
                "|".join(
                    structure_metadata_keys
                ),

            "explicit_table_structure_in_metadata":
                bool(
                    structure_metadata_keys
                ),

            "xml_text_preview":
                normalize_ws(
                    xml_text
                )[
                    :1000
                ],

            "structured_matrix_preview":
                explicit_table_matrix(
                    tbl
                )[
                    :2500
                ],

            "xml_preview":
                xml_preview(
                    tbl,
                    limit=2500,
                ),
        }
    )


    for row_index, row in enumerate(
        rows,
        start=1,
    ):

        direct_cells = (
            row_cells(
                row
            )
        )


        for physical_cell_index, cell in enumerate(
            direct_cells,
            start=1,
        ):

            value = (
                normalize_ws(
                    element_text(
                        cell
                    )
                )
            )


            table_cell_rows.append(
                {
                    "table_index":
                        table_index,

                    "article":
                        article,

                    "table_no_seq":
                        tbl.get(
                            "NO.SEQ",
                            "",
                        ),

                    "row_index":
                        row_index,

                    "row_type":
                        row.get(
                            "TYPE",
                            "",
                        ),

                    "physical_cell_index":
                        physical_cell_index,

                    "col":
                        cell.get(
                            "COL",
                            "",
                        ),

                    "cell_type":
                        cell.get(
                            "TYPE",
                            "",
                        ),

                    "rowspan":
                        cell.get(
                            "ROWSPAN",
                            "",
                        ),

                    "colspan":
                        cell.get(
                            "COLSPAN",
                            "",
                        ),

                    "text":
                        value,

                    "text_compact":
                        compact(
                            value
                        ),

                    "text_found_in_rkb_article":
                        (
                            bool(
                                value
                            )
                            and compact(
                                value
                            )
                            in rkb_compact
                        ),
                }
            )


table_df = pd.DataFrame(
    table_rows_output
)


table_cell_df = pd.DataFrame(
    table_cell_rows
)


table_df.to_csv(
    TABLE_CSV,
    index=False,
    encoding="utf-8-sig",
)


table_cell_df.to_csv(
    TABLE_CELL_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 9. FORMULA HELPERS
# =============================================================================

FORMULA_TAGS = {
    "FORMULA",
    "FORMULA.S",
}


# These tags are important because their semantics are not fully represented
# by concatenating descendant text.
SEMANTIC_FORMULA_TAGS = {
    "OP.CMP",
    "OP.MATH",
    "FRACTION",
    "DIVIDEND",
    "DIVISOR",
    "SUM",
    "UNDER",
    "OVER",
    "IND",
    "EXPONENT",
    "ROOT",
    "SQRT",
    "INTEGRAL",
    "PRODUCT",
}


def formula_nodes(
    root,
):

    return [
        node
        for node
        in root.iter()
        if lname(
            node
        )
        in FORMULA_TAGS
    ]


def formula_markup_inventory(
    formula,
):

    counter = Counter()


    for child in formula.iter():

        if child is formula:

            continue


        tag = (
            lname(
                child
            )
        )


        if tag:

            counter[
                tag
            ] += 1


    return counter


def formula_semantic_features(
    formula,
):

    tags = (
        formula_markup_inventory(
            formula
        )
    )


    op_cmp = sum(
        1
        for child
        in formula.iter()
        if lname(
            child
        )
        == "OP.CMP"
    )


    op_math = sum(
        1
        for child
        in formula.iter()
        if lname(
            child
        )
        == "OP.MATH"
    )


    fraction = sum(
        1
        for child
        in formula.iter()
        if lname(
            child
        )
        == "FRACTION"
    )


    over = sum(
        1
        for child
        in formula.iter()
        if lname(
            child
        )
        == "OVER"
    )


    sum_nodes = sum(
        1
        for child
        in formula.iter()
        if lname(
            child
        )
        == "SUM"
    )


    ind = sum(
        1
        for child
        in formula.iter()
        if lname(
            child
        )
        == "IND"
    )


    exponent = sum(
        1
        for child
        in formula.iter()
        if lname(
            child
        )
        == "EXPONENT"
    )


    ht_sub = sum(
        1
        for child
        in formula.iter()
        if (
            lname(
                child
            )
            == "HT"
            and str(
                child.get(
                    "TYPE",
                    ""
                )
            ).upper()
            == "SUB"
        )
    )


    ht_sup = sum(
        1
        for child
        in formula.iter()
        if (
            lname(
                child
            )
            == "HT"
            and str(
                child.get(
                    "TYPE",
                    ""
                )
            ).upper()
            == "SUP"
        )
    )


    expr_typed = sum(
        1
        for child
        in formula.iter()
        if (
            lname(
                child
            )
            == "EXPR"
            and child.get(
                "TYPE"
            )
        )
    )


    purely_structural = (
        op_cmp
        + op_math
        + fraction
        + over
        + sum_nodes
        + ind
        + exponent
        + ht_sub
        + ht_sup
        + expr_typed
    )


    return {
        "op_cmp":
            op_cmp,

        "op_math":
            op_math,

        "fraction":
            fraction,

        "over":
            over,

        "sum":
            sum_nodes,

        "ind":
            ind,

        "exponent":
            exponent,

        "ht_sub":
            ht_sub,

        "ht_sup":
            ht_sup,

        "typed_expr":
            expr_typed,

        "semantic_structure_nodes":
            purely_structural,

        "has_semantic_structure":
            purely_structural
            > 0,

        "all_markup":
            tags,
    }


def formula_operator_types(
    formula,
    tag_name,
):

    values = []


    for node in formula.iter():

        if lname(
            node
        ) != tag_name:

            continue


        values.append(
            str(
                node.get(
                    "TYPE",
                    ""
                )
            )
        )


    return values


# =============================================================================
# 10. FORMULA AUDIT
# =============================================================================

formula_rows_output = []

formula_markup_global = Counter()

formula_tag_counter = Counter()


active_formula_nodes = (
    formula_nodes(
        active_root
    )
)


for formula_index, formula in enumerate(
    active_formula_nodes,
    start=1,
):

    article = (
        autonomous_article_for_node(
            formula
        )
    )


    formula_tag = (
        lname(
            formula
        )
    )


    formula_tag_counter[
        formula_tag
    ] += 1


    xml_text = (
        element_text(
            formula
        )
    )


    xml_compact = (
        compact(
            xml_text
        )
    )


    rkb_text = str(
        rkb_articles.get(
            article,
            {}
        ).get(
            "text",
            ""
        )
    )


    rkb_compact = (
        compact(
            rkb_text
        )
    )


    features = (
        formula_semantic_features(
            formula
        )
    )


    for tag, count in (
        features[
            "all_markup"
        ].items()
    ):

        formula_markup_global[
            tag
        ] += count


    visible_text_found = (
        bool(
            xml_compact
        )
        and xml_compact
        in rkb_compact
    )


    formula_is_textless = (
        not bool(
            xml_compact
        )
    )


    op_cmp_types = (
        formula_operator_types(
            formula,
            "OP.CMP",
        )
    )


    op_math_types = (
        formula_operator_types(
            formula,
            "OP.MATH",
        )
    )


    # If a formula contains semantic markup nodes, plain recursive text cannot
    # preserve the complete mathematical structure unless a dedicated renderer
    # interprets those nodes.
    #
    # Current RKB output is article text+metadata and has no formula AST.

    rkb_metadata = (
        rkb_articles.get(
            article,
            {}
        ).get(
            "metadata",
            {}
        )
    )


    metadata_keys_upper = {
        str(
            key
        ).upper()
        for key
        in (
            rkb_metadata.keys()
            if isinstance(
                rkb_metadata,
                dict,
            )
            else []
        )
    }


    formula_metadata_keys = sorted(
        key
        for key
        in metadata_keys_upper
        if any(
            token in key
            for token
            in {
                "FORMULA",
                "MATH",
                "EXPR",
                "OPERATOR",
                "SUBSCRIPT",
                "SUPERSCRIPT",
            }
        )
    )


    formula_rows_output.append(
        {
            "formula_index":
                formula_index,

            "article":
                article,

            "formula_tag":
                formula_tag,

            "formula_type":
                formula.get(
                    "TYPE",
                    "",
                ),

            "xml_text_chars":
                len(
                    xml_text
                ),

            "xml_compact_chars":
                len(
                    xml_compact
                ),

            "textless_formula":
                formula_is_textless,

            "visible_descendant_text_found_in_rkb":
                visible_text_found,

            "has_semantic_structure":
                features[
                    "has_semantic_structure"
                ],

            "semantic_structure_nodes":
                features[
                    "semantic_structure_nodes"
                ],

            "op_cmp":
                features[
                    "op_cmp"
                ],

            "op_cmp_types":
                "|".join(
                    op_cmp_types
                ),

            "op_math":
                features[
                    "op_math"
                ],

            "op_math_types":
                "|".join(
                    op_math_types
                ),

            "fraction":
                features[
                    "fraction"
                ],

            "over":
                features[
                    "over"
                ],

            "sum":
                features[
                    "sum"
                ],

            "ind":
                features[
                    "ind"
                ],

            "exponent":
                features[
                    "exponent"
                ],

            "ht_sub":
                features[
                    "ht_sub"
                ],

            "ht_sup":
                features[
                    "ht_sup"
                ],

            "typed_expr":
                features[
                    "typed_expr"
                ],

            "explicit_formula_structure_metadata":
                bool(
                    formula_metadata_keys
                ),

            "formula_structure_metadata_keys":
                "|".join(
                    formula_metadata_keys
                ),

            "xml_text_preview":
                normalize_ws(
                    xml_text
                )[
                    :1000
                ],

            "xml_preview":
                xml_preview(
                    formula,
                    limit=2500,
                ),
        }
    )


formula_df = pd.DataFrame(
    formula_rows_output
)


formula_df.to_csv(
    FORMULA_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 11. GLOBAL FORMULA MARKUP INVENTORY
# =============================================================================

formula_markup_rows = []


for tag, count in (
    formula_markup_global
    .most_common()
):

    formula_markup_rows.append(
        {
            "tag":
                tag,

            "count":
                count,

            "semantic_interest":
                tag
                in SEMANTIC_FORMULA_TAGS,
        }
    )


formula_markup_df = pd.DataFrame(
    formula_markup_rows
)


formula_markup_df.to_csv(
    FORMULA_MARKUP_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 12. ARTICLE-LEVEL SUMMARY
# =============================================================================

articles_with_tables = Counter(
    row[
        "article"
    ]
    for row
    in table_rows_output
)


articles_with_formulas = Counter(
    row[
        "article"
    ]
    for row
    in formula_rows_output
)


all_rich_articles = sorted(
    set(
        articles_with_tables
    )
    |
    set(
        articles_with_formulas
    )
)


article_rows_output = []


for article in (
    all_rich_articles
):

    article_tables = (
        table_df[
            table_df[
                "article"
            ]
            == article
        ]
        if len(
            table_df
        )
        else pd.DataFrame()
    )


    article_formulas = (
        formula_df[
            formula_df[
                "article"
            ]
            == article
        ]
        if len(
            formula_df
        )
        else pd.DataFrame()
    )


    article_rows_output.append(
        {
            "article":
                article,

            "tables":
                int(
                    articles_with_tables.get(
                        article,
                        0,
                    )
                ),

            "formulas":
                int(
                    articles_with_formulas.get(
                        article,
                        0,
                    )
                ),

            "tables_with_merged_cells":
                (
                    int(
                        article_tables[
                            "has_merged_cells"
                        ].sum()
                    )
                    if len(
                        article_tables
                    )
                    else 0
                ),

            "tables_whole_text_found":
                (
                    int(
                        article_tables[
                            "whole_compact_table_text_found"
                        ].sum()
                    )
                    if len(
                        article_tables
                    )
                    else 0
                ),

            "formulas_with_semantic_structure":
                (
                    int(
                        article_formulas[
                            "has_semantic_structure"
                        ].sum()
                    )
                    if len(
                        article_formulas
                    )
                    else 0
                ),

            "formula_visible_text_found":
                (
                    int(
                        article_formulas[
                            "visible_descendant_text_found_in_rkb"
                        ].sum()
                    )
                    if len(
                        article_formulas
                    )
                    else 0
                ),
        }
    )


article_df = pd.DataFrame(
    article_rows_output
)


article_df.to_csv(
    ARTICLE_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 13. TABLE GLOBAL METRICS
# =============================================================================

tables_total = len(
    table_df
)


tables_whole_text_found = (
    int(
        table_df[
            "whole_compact_table_text_found"
        ].sum()
    )
    if tables_total
    else 0
)


tables_all_cells_found = (
    int(
        table_df[
            "all_nonempty_cell_values_found"
        ].sum()
    )
    if tables_total
    else 0
)


tables_with_merged_cells = (
    int(
        table_df[
            "has_merged_cells"
        ].sum()
    )
    if tables_total
    else 0
)


tables_with_explicit_structure_metadata = (
    int(
        table_df[
            "explicit_table_structure_in_metadata"
        ].sum()
    )
    if tables_total
    else 0
)


active_cells_total = (
    int(
        table_df[
            "cells"
        ].sum()
    )
    if tables_total
    else 0
)


active_rows_total = (
    int(
        table_df[
            "rows"
        ].sum()
    )
    if tables_total
    else 0
)


active_rowspan_gt_1 = (
    int(
        table_df[
            "rowspan_gt_1"
        ].sum()
    )
    if tables_total
    else 0
)


active_colspan_gt_1 = (
    int(
        table_df[
            "colspan_gt_1"
        ].sum()
    )
    if tables_total
    else 0
)


# =============================================================================
# 14. FORMULA GLOBAL METRICS
# =============================================================================

formulas_total = len(
    formula_df
)


formulas_text_found = (
    int(
        formula_df[
            "visible_descendant_text_found_in_rkb"
        ].sum()
    )
    if formulas_total
    else 0
)


formulas_textless = (
    int(
        formula_df[
            "textless_formula"
        ].sum()
    )
    if formulas_total
    else 0
)


formulas_semantic = (
    int(
        formula_df[
            "has_semantic_structure"
        ].sum()
    )
    if formulas_total
    else 0
)


formulas_explicit_metadata = (
    int(
        formula_df[
            "explicit_formula_structure_metadata"
        ].sum()
    )
    if formulas_total
    else 0
)


total_op_cmp = (
    int(
        formula_df[
            "op_cmp"
        ].sum()
    )
    if formulas_total
    else 0
)


total_op_math = (
    int(
        formula_df[
            "op_math"
        ].sum()
    )
    if formulas_total
    else 0
)


total_fraction = (
    int(
        formula_df[
            "fraction"
        ].sum()
    )
    if formulas_total
    else 0
)


total_sum = (
    int(
        formula_df[
            "sum"
        ].sum()
    )
    if formulas_total
    else 0
)


total_ind = (
    int(
        formula_df[
            "ind"
        ].sum()
    )
    if formulas_total
    else 0
)


total_exponent = (
    int(
        formula_df[
            "exponent"
        ].sum()
    )
    if formulas_total
    else 0
)


# =============================================================================
# 15. PRINT TABLE RESULTS
# =============================================================================

print()
print("=" * 120)
print("5. ACTIVE TABLE FIDELITY")
print("=" * 120)

print(
    "Active tables :",
    tables_total,
)

print(
    "Rows :",
    active_rows_total,
)

print(
    "Cells :",
    active_cells_total,
)

print(
    "Tables with merged cells :",
    tables_with_merged_cells,
)

print(
    "ROWSPAN > 1 cells :",
    active_rowspan_gt_1,
)

print(
    "COLSPAN > 1 cells :",
    active_colspan_gt_1,
)

print(
    "Whole compact table text found in RKB :",
    tables_whole_text_found,
    "/",
    tables_total,
)

print(
    "All non-empty cell values individually found :",
    tables_all_cells_found,
    "/",
    tables_total,
)

print(
    "Tables with explicit structural metadata in RKB :",
    tables_with_explicit_structure_metadata,
    "/",
    tables_total,
)


# =============================================================================
# 16. TABLE EXAMPLES
# =============================================================================

print()
print("=" * 120)
print("6. TABLE EXAMPLES")
print("=" * 120)


preferred_table_articles = [
    "114",
    "121",
    "325BC",
]


printed_indexes = set()


for preferred_article in (
    preferred_table_articles
):

    subset = (
        table_df[
            table_df[
                "article"
            ]
            == preferred_article
        ]
    )


    if not len(
        subset
    ):

        continue


    row = (
        subset.iloc[
            0
        ]
    )


    printed_indexes.add(
        int(
            row[
                "table_index"
            ]
        )
    )


    print()
    print("-" * 120)

    print(
        "TABLE",
        int(
            row[
                "table_index"
            ]
        ),
        "| Article",
        row[
            "article"
        ],
        "| NO.SEQ",
        row[
            "no_seq"
        ],
    )

    print(
        "Rows=",
        row[
            "rows"
        ],
        "| Cells=",
        row[
            "cells"
        ],
        "| Declared cols=",
        row[
            "declared_cols"
        ],
        "| merged=",
        row[
            "has_merged_cells"
        ],
    )

    print()
    print(
        "XML FLAT TEXT:"
    )

    print(
        row[
            "xml_text_preview"
        ]
    )

    print()
    print(
        "STRUCTURED CELL MAP:"
    )

    print(
        row[
            "structured_matrix_preview"
        ]
    )


# Add one merged-cell example if not already shown.

merged_subset = (
    table_df[
        table_df[
            "has_merged_cells"
        ]
        == True
    ]
)


if len(
    merged_subset
):

    row = (
        merged_subset.iloc[
            0
        ]
    )


    if int(
        row[
            "table_index"
        ]
    ) not in printed_indexes:

        print()
        print("-" * 120)

        print(
            "MERGED TABLE EXAMPLE",
            "| table",
            int(
                row[
                    "table_index"
                ]
            ),
            "| Article",
            row[
                "article"
            ],
        )

        print()

        print(
            row[
                "structured_matrix_preview"
            ]
        )


# =============================================================================
# 17. PRINT FORMULA RESULTS
# =============================================================================

print()
print("=" * 120)
print("7. ACTIVE FORMULA FIDELITY")
print("=" * 120)

print(
    "Formula-like nodes :",
    formulas_total,
)

print(
    "Breakdown :",
    dict(
        formula_tag_counter
    ),
)

print(
    "Textless formulas :",
    formulas_textless,
)

print(
    "Visible descendant text found in RKB :",
    formulas_text_found,
    "/",
    formulas_total,
)

print(
    "Formulas containing semantic structure :",
    formulas_semantic,
    "/",
    formulas_total,
)

print(
    "Formula structure explicitly stored in RKB metadata :",
    formulas_explicit_metadata,
    "/",
    formulas_total,
)

print()
print(
    "OP.CMP nodes :",
    total_op_cmp,
)

print(
    "OP.MATH nodes :",
    total_op_math,
)

print(
    "FRACTION nodes :",
    total_fraction,
)

print(
    "SUM nodes :",
    total_sum,
)

print(
    "IND nodes :",
    total_ind,
)

print(
    "EXPONENT nodes :",
    total_exponent,
)


# =============================================================================
# 18. FORMULA MARKUP INVENTORY
# =============================================================================

print()
print("=" * 120)
print("8. FORMULA MARKUP INVENTORY")
print("=" * 120)


if len(
    formula_markup_df
):

    print(
        formula_markup_df
        .head(
            50
        )
        .to_string(
            index=False
        )
    )


# =============================================================================
# 19. MOST STRUCTURALLY COMPLEX FORMULAS
# =============================================================================

print()
print("=" * 120)
print("9. MOST STRUCTURALLY COMPLEX FORMULAS")
print("=" * 120)


if formulas_total:

    complex_formulas = (
        formula_df
        .sort_values(
            by=[
                "semantic_structure_nodes",
                "xml_compact_chars",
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
        complex_formulas[
            [
                "formula_index",
                "article",
                "formula_tag",
                "formula_type",
                "xml_compact_chars",
                "visible_descendant_text_found_in_rkb",
                "semantic_structure_nodes",
                "op_cmp",
                "op_math",
                "fraction",
                "sum",
                "ind",
                "exponent",
                "xml_text_preview",
            ]
        ]
        .to_string(
            index=False
        )
    )


# =============================================================================
# 20. OPERATOR-BEARING EXAMPLES
# =============================================================================

print()
print("=" * 120)
print("10. OPERATOR / FRACTION EXAMPLES")
print("=" * 120)


operator_formula_df = (
    formula_df[
        (
            formula_df[
                "op_cmp"
            ]
            > 0
        )
        |
        (
            formula_df[
                "op_math"
            ]
            > 0
        )
        |
        (
            formula_df[
                "fraction"
            ]
            > 0
        )
        |
        (
            formula_df[
                "sum"
            ]
            > 0
        )
    ]
)


if len(
    operator_formula_df
):

    for _, row in (
        operator_formula_df
        .head(
            20
        )
        .iterrows()
    ):

        print()
        print("-" * 120)

        print(
            "Formula",
            row[
                "formula_index"
            ],
            "| Article",
            row[
                "article"
            ],
            "| tag",
            row[
                "formula_tag"
            ],
            "| type",
            row[
                "formula_type"
            ],
        )

        print(
            "OP.CMP=",
            row[
                "op_cmp_types"
            ],
            "| OP.MATH=",
            row[
                "op_math_types"
            ],
        )

        print()
        print(
            "VISIBLE XML TEXT:"
        )

        print(
            row[
                "xml_text_preview"
            ]
        )

        print()
        print(
            "XML:"
        )

        print(
            row[
                "xml_preview"
            ]
        )


else:

    print(
        "NONE"
    )


# =============================================================================
# 21. SUMMARY JSON
# =============================================================================

summary = {
    "runtime": {
        "xml_parser":
            inspect.getfile(
                rkb_xml_parser
            ),
    },

    "input": {
        "xml":
            str(
                XML_PATH
            ),
    },

    "pi_filter": {
        **pi_stats,
    },

    "raw_inventory": {
        **raw_counts,
    },

    "active_inventory": {
        **active_counts,
    },

    "rkb_active_output": {
        "all_docs":
            len(
                active_docs
            ),

        "article_docs":
            len(
                rkb_articles
            ),
    },

    "tables": {
        "active_tables":
            tables_total,

        "rows":
            active_rows_total,

        "cells":
            active_cells_total,

        "tables_with_merged_cells":
            tables_with_merged_cells,

        "rowspan_gt_1_cells":
            active_rowspan_gt_1,

        "colspan_gt_1_cells":
            active_colspan_gt_1,

        "whole_compact_text_found_in_rkb":
            tables_whole_text_found,

        "all_nonempty_cell_values_found":
            tables_all_cells_found,

        "explicit_structure_metadata":
            tables_with_explicit_structure_metadata,
    },

    "formulas": {
        "formula_like_nodes":
            formulas_total,

        "tag_breakdown":
            dict(
                formula_tag_counter
            ),

        "textless":
            formulas_textless,

        "visible_descendant_text_found_in_rkb":
            formulas_text_found,

        "with_semantic_structure":
            formulas_semantic,

        "explicit_structure_metadata":
            formulas_explicit_metadata,

        "op_cmp_nodes":
            total_op_cmp,

        "op_math_nodes":
            total_op_math,

        "fraction_nodes":
            total_fraction,

        "sum_nodes":
            total_sum,

        "ind_nodes":
            total_ind,

        "exponent_nodes":
            total_exponent,
    },

    "formula_markup_inventory": {
        str(
            row[
                "tag"
            ]
        ):
            int(
                row[
                    "count"
                ]
            )

        for _, row
        in formula_markup_df.iterrows()
    },

    "articles_with_rich_content": {
        "count":
            len(
                article_df
            ),

        "with_tables":
            len(
                articles_with_tables
            ),

        "with_formulas":
            len(
                articles_with_formulas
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
# 22. ASSERTIONS
#
# Existing structural baselines are checked, but we deliberately do NOT assert
# that rich structure should already be preserved.
#
# Those are exactly the metrics under audit.
# =============================================================================

checks = {
    "raw_xml_nonzero":
        len(
            raw_xml
        )
        > 0,

    "pi_pairs_balanced":
        pi_stats[
            "mdfo"
        ]
        == pi_stats[
            "mdfc"
        ],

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

    "raw_articles_nonzero":
        raw_counts[
            "ARTICLE"
        ]
        > 0,

    "active_articles_nonzero":
        active_counts[
            "ARTICLE"
        ]
        > 0,

    "rkb_articles_nonzero":
        len(
            rkb_articles
        )
        > 0,

    "active_tables_nonzero":
        tables_total
        > 0,

    "active_table_rows_nonzero":
        active_rows_total
        > 0,

    "active_table_cells_nonzero":
        active_cells_total
        > 0,

    "active_formula_nodes_nonzero":
        formulas_total
        > 0,

    "table_rows_reconciled":
        active_rows_total
        == sum(
            len(
                table_rows(
                    tbl
                )
            )
            for tbl
            in active_tables
        ),

    "table_cells_reconciled":
        active_cells_total
        == sum(
            len(
                descendants_by_name(
                    tbl,
                    "CELL",
                )
            )
            for tbl
            in active_tables
        ),

    "formula_rows_reconciled":
        len(
            formula_df
        )
        == formulas_total,

    "table_rows_output_reconciled":
        len(
            table_df
        )
        == tables_total,

    "article_summary_nonzero":
        len(
            article_df
        )
        > 0,
}


print()
print("=" * 120)
print("11. ASSERTIONS")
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
    "Summary :",
    SUMMARY_JSON,
)

print(
    "Table fidelity :",
    TABLE_CSV,
)

print(
    "Table cells :",
    TABLE_CELL_CSV,
)

print(
    "Formula fidelity :",
    FORMULA_CSV,
)

print(
    "Formula markup :",
    FORMULA_MARKUP_CSV,
)

print(
    "Article rich summary :",
    ARTICLE_CSV,
)

print("=" * 120)
print("FIN")
print("=" * 120)