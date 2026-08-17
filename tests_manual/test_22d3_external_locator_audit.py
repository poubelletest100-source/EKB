from __future__ import annotations

from collections import Counter
from pathlib import Path
import csv
import json
import re
import shlex

import pandas as pd
from lxml import etree


ROOT = Path(__file__).resolve().parents[1]

XML_NAME = "CL2013R0575EN0210010.0001.xml"

ORACLE_FILE = (
    ROOT
    / "tests_manual"
    / "test_22a"
    / "oracle_articles.json"
)

INPUT = (
    ROOT
    / "tests_manual"
    / "test_22d2"
    / "external_occurrence_audit.csv"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_22d3"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

AUDIT_CSV = (
    OUT_DIR
    / "external_locator_audit.csv"
)

EXCLUDED_CSV = (
    OUT_DIR
    / "external_locator_excluded.csv"
)

SUMMARY_JSON = (
    OUT_DIR
    / "summary.json"
)


print("=" * 120)
print("TEST 22d3 — AUDIT DES LOCALISATEURS DANS LES ACTES EXTERNES")
print("=" * 120)


# =============================================================================
# 1. LOAD EXTERNAL OCCURRENCES
# =============================================================================

df = pd.read_csv(
    INPUT,
    dtype=str,
).fillna("")


print()
print(
    "External act occurrences :",
    len(df),
)


# =============================================================================
# 2. XML + ARTICLE STATE
# =============================================================================

xml_candidates = [
    p
    for p
    in ROOT.rglob(XML_NAME)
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


def article_state(item):

    if item[
        "ancestor_deleted"
    ]:
        return "DELETED"

    if item[
        "nested_in_article"
    ]:
        return "NESTED"

    return "ACTIVE"


state_by_id = {
    str(
        item[
            "identifier"
        ]
    ).upper():
        article_state(
            item
        )

    for item
    in oracle
}


# =============================================================================
# 3. PI STATE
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

    def __init__(self):

        self.frames = []


    @property
    def deleted(self):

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


        for index in range(
            len(self.frames) - 1,
            -1,
            -1,
        ):

            opening = self.frames[
                index
            ]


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
# 4. ACTIVE TEXT
#
# Exactement le même principe que T22d1 pour préserver les offsets.
# =============================================================================

def extract_active_text(article):

    state = DeletedState()

    parts = []


    def append(value):

        if (
            value
            and not state.deleted
        ):
            parts.append(
                value
            )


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


            if lname(
                child
            ) == "NOTE":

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

    if lname(
        node
    ) != "ARTICLE":
        continue


    article_id = str(
        node.get(
            "IDENTIFIER"
        )
        or ""
    ).upper()


    if (
        state_by_id.get(
            article_id
        )
        != "ACTIVE"
    ):
        continue


    active_texts[
        article_id
    ] = extract_active_text(
        node
    )


print(
    "Active article texts :",
    len(active_texts),
)


# =============================================================================
# 5. EXACT NOTEBOOK EXTERNAL REGEX
# =============================================================================

NB_EXTERNAL = re.compile(
    r'Articles?\s+([\d,\s()and/]+?)\s+of\s+'
    r'(?:Regulation|Directive)\s+[^\d]*(\d{2,4})/(\d+)',
    re.IGNORECASE,
)


def notebook_articles(match):

    raw = match.group(
        1
    )

    cleaned = re.sub(
        r"\([^)]*\)",
        "",
        raw,
    )

    numbers = re.findall(
        r"\b(\d+)\b",
        cleaned,
    )

    return [
        value
        for value
        in numbers
        if value != "0"
    ]


# =============================================================================
# 6. HIGH-CONFIDENCE DIRECT LOCATOR
# =============================================================================

CONNECTOR_RE = re.compile(
    r"""
    (?P<connector>
        \b(?:of|to)
        \s+
        (?:
            Council\s+
            |
            Commission\s+
        )?
    )
    $
    """,
    re.IGNORECASE
    | re.VERBOSE,
)


ARTICLE_WORD_RE = re.compile(
    r"\bArticles?\b",
    re.IGNORECASE,
)


SUBDIVISION_WORD_RE = re.compile(
    r"""
    \b
    (?:
        point
        |
        points
        |
        paragraph
        |
        paragraphs
        |
        subparagraph
        |
        subparagraphs
        |
        sentence
        |
        sentences
        |
        letter
        |
        letters
    )
    \b
    """,
    re.IGNORECASE
    | re.VERBOSE,
)


ARTICLE_ID_RE = re.compile(
    r"""
    (?<![A-Za-z0-9])
    (?P<id>\d+[A-Za-z]*)
    (?![A-Za-z0-9])
    """,
    re.IGNORECASE
    | re.VERBOSE,
)


def remove_parentheses(value):

    previous = None

    current = value


    while (
        current
        != previous
    ):

        previous = current

        current = re.sub(
            r"\([^()]*\)",
            "",
            current,
        )


    return current


def parse_locator(
    text,
    act_start,
):

    window_start = max(
        0,
        act_start - 450,
    )


    prefix = text[
        window_start:
        act_start
    ]


    connector_match = (
        CONNECTOR_RE.search(
            prefix
        )
    )


    if not connector_match:

        return None, (
            "NO_DIRECT_OF_TO_CONNECTOR"
        )


    before_connector = prefix[
        :connector_match.start()
    ]


    article_matches = list(
        ARTICLE_WORD_RE.finditer(
            before_connector
        )
    )


    if not article_matches:

        return None, (
            "NO_ARTICLE_BEFORE_ACT"
        )


    article_match = (
        article_matches[-1]
    )


    segment = before_connector[
        article_match.start():
    ]


    # High-confidence only:
    # no sentence/clause boundary inside locator.
    if (
        ";" in segment
        or "\n" in segment
        or len(segment) > 320
    ):

        return None, (
            "LOCATOR_TOO_FAR_OR_CROSS_CLAUSE"
        )


    # Reject if another external act name occurs between
    # Article... and the current act.
    after_article_word = segment[
        len(
            article_match.group(0)
        ):
    ]


    if re.search(
        r"\b(?:Regulation|Directive|Decision)\b",
        after_article_word,
        re.IGNORECASE,
    ):

        return None, (
            "OTHER_ACT_INSIDE_LOCATOR"
        )


    locator_body = (
        after_article_word
        .strip()
    )


    subdivision_present = bool(
        "(" in locator_body
        or SUBDIVISION_WORD_RE.search(
            locator_body
        )
    )


    # For article-number comparison only,
    # discard point/paragraph/etc. after the Article number.
    subdivision_word = (
        SUBDIVISION_WORD_RE.search(
            locator_body
        )
    )


    article_number_zone = (
        locator_body[
            :subdivision_word.start()
        ]
        if subdivision_word
        else locator_body
    )


    article_number_zone = (
        remove_parentheses(
            article_number_zone
        )
    )


    ids = [
        match.group(
            "id"
        ).upper()

        for match
        in ARTICLE_ID_RE.finditer(
            article_number_zone
        )
    ]


    if not ids:

        return None, (
            "NO_ARTICLE_ID_PARSED"
        )


    # Check that after removing IDs and legal list connectors,
    # nothing unexpected remains.
    residual = (
        ARTICLE_ID_RE.sub(
            " ",
            article_number_zone,
        )
    )


    residual = re.sub(
        r"\b(?:and|or|to)\b",
        " ",
        residual,
        flags=re.IGNORECASE,
    )


    residual = re.sub(
        r"[,/\-–—]",
        " ",
        residual,
    )


    if residual.strip():

        return None, (
            "UNEXPECTED_LOCATOR_TEXT"
        )


    if re.search(
        r"\bto\b",
        article_number_zone,
        re.IGNORECASE,
    ):

        kind = "RANGE"


    elif len(ids) > 1:

        kind = "LIST"


    else:

        kind = "SINGLE"


    return {
        "full_locator":
            segment.strip(),

        "connector":
            connector_match.group(
                "connector"
            ).strip(),

        "locator_kind":
            kind,

        "expected_articles":
            ids,

        "subdivision_present":
            subdivision_present,

        "raw_article_number_zone":
            article_number_zone.strip(),
    }, ""


# =============================================================================
# 7. AUDIT
# =============================================================================

audit_rows = []

excluded_rows = []

offset_mismatches = []


for row in df.itertuples():

    source_article = str(
        row.source_article
    ).upper()


    text = active_texts.get(
        source_article,
        "",
    )


    if not text:

        excluded_rows.append(
            {
                "source_article":
                    source_article,

                "matched_text":
                    row.matched_text,

                "reason":
                    "SOURCE_ARTICLE_NOT_ACTIVE",
            }
        )

        continue


    start = int(
        row.start
    )

    end = int(
        row.end
    )


    actual = text[
        start:end
    ]


    if (
        actual
        != row.matched_text
    ):

        offset_mismatches.append(
            {
                "source_article":
                    source_article,

                "start":
                    start,

                "expected":
                    row.matched_text,

                "actual":
                    actual,
            }
        )

        excluded_rows.append(
            {
                "source_article":
                    source_article,

                "matched_text":
                    row.matched_text,

                "reason":
                    "OFFSET_MISMATCH",
            }
        )

        continue


    locator, exclusion_reason = (
        parse_locator(
            text,
            start,
        )
    )


    if locator is None:

        excluded_rows.append(
            {
                "source_article":
                    source_article,

                "matched_text":
                    row.matched_text,

                "reason":
                    exclusion_reason,

                "context":
                    row.context,
            }
        )

        continue


    notebook_match = None


    for match in NB_EXTERNAL.finditer(
        text
    ):

        if (
            match.start()
            <= start
            < match.end()
        ):

            notebook_match = match

            break


    if notebook_match:

        nb_articles = (
            notebook_articles(
                notebook_match
            )
        )

    else:

        nb_articles = []


    expected = locator[
        "expected_articles"
    ]


    expected_numeric_prefix = [
        re.match(
            r"^\d+",
            value,
        ).group(0)

        for value
        in expected
    ]


    has_alpha = any(
        re.search(
            r"[A-Z]",
            value,
        )
        for value
        in expected
    )


    if notebook_match is None:

        locator_status = (
            "NO_NOTEBOOK_MATCH"
        )


    elif (
        locator[
            "locator_kind"
        ]
        == "RANGE"
    ):

        # Even if endpoints happened to match,
        # a list of endpoints is not range semantics.
        locator_status = (
            "RANGE_SEMANTICS_LOST"
        )


    elif (
        nb_articles
        == expected
    ):

        locator_status = (
            "EXACT_ARTICLE_SET"
        )


    elif (
        has_alpha
        and nb_articles
        == expected_numeric_prefix
    ):

        locator_status = (
            "TRUNCATED_ARTICLE_SUFFIX"
        )


    elif (
        nb_articles
        and set(
            nb_articles
        ).issubset(
            set(
                expected
            )
        )
    ):

        locator_status = (
            "PARTIAL_ARTICLE_SET"
        )


    else:

        locator_status = (
            "WRONG_ARTICLE_SET"
        )


    audit_rows.append(
        {
            "source_article":
                source_article,

            "act_text":
                row.matched_text,

            "act_identity":
                row.identity_key,

            "act_notebook_status":
                row.notebook_status,

            "full_locator":
                locator[
                    "full_locator"
                ],

            "connector":
                locator[
                    "connector"
                ],

            "locator_kind":
                locator[
                    "locator_kind"
                ],

            "subdivision_present":
                locator[
                    "subdivision_present"
                ],

            "expected_articles":
                "|".join(
                    expected
                ),

            "notebook_articles":
                "|".join(
                    nb_articles
                ),

            "notebook_match":
                notebook_match is not None,

            "locator_status":
                locator_status,

            "context":
                row.context,
        }
    )


# =============================================================================
# 8. METRICS
# =============================================================================

audit_df = pd.DataFrame(
    audit_rows
)


excluded_df = pd.DataFrame(
    excluded_rows
)


status_counts = (
    audit_df[
        "locator_status"
    ]
    .value_counts()
    .to_dict()
    if len(
        audit_df
    )
    else {}
)


kind_counts = (
    audit_df[
        "locator_kind"
    ]
    .value_counts()
    .to_dict()
    if len(
        audit_df
    )
    else {}
)


subdivision_count = (
    int(
        (
            audit_df[
                "subdivision_present"
            ]
            == True
        ).sum()
    )
    if len(
        audit_df
    )
    else 0
)


notebook_match_count = (
    int(
        (
            audit_df[
                "notebook_match"
            ]
            == True
        ).sum()
    )
    if len(
        audit_df
    )
    else 0
)


exclusion_counts = (
    excluded_df[
        "reason"
    ]
    .value_counts()
    .to_dict()
    if len(
        excluded_df
    )
    else {}
)


print()
print("=" * 120)
print("HIGH-CONFIDENCE LOCATORS")
print("=" * 120)

print(
    "Accepted :",
    len(
        audit_df
    ),
)

print(
    "Excluded :",
    len(
        excluded_df
    ),
)

print(
    "Offset mismatches :",
    len(
        offset_mismatches
    ),
)


print()
print(
    "Locator kinds :",
    kind_counts,
)

print(
    "Notebook status :",
    status_counts,
)

print(
    "Notebook regex matched :",
    notebook_match_count,
)

print(
    "Subdivision-bearing locators :",
    subdivision_count,
)


print()
print("=" * 120)
print("EXCLUSION REASONS")
print("=" * 120)

print(
    exclusion_counts
)


print()
print("=" * 120)
print("EXAMPLES OF NON-EXACT LOCATORS")
print("=" * 120)


if len(
    audit_df
):

    non_exact = audit_df[
        audit_df[
            "locator_status"
        ]
        != "EXACT_ARTICLE_SET"
    ]


    print(
        non_exact[
            [
                "source_article",
                "act_text",
                "full_locator",
                "expected_articles",
                "notebook_articles",
                "locator_status",
            ]
        ]
        .head(
            80
        )
        .to_string(
            index=False
        )
    )


# =============================================================================
# 9. WRITE
# =============================================================================

audit_df.to_csv(
    AUDIT_CSV,
    index=False,
    encoding="utf-8-sig",
)


excluded_df.to_csv(
    EXCLUDED_CSV,
    index=False,
    encoding="utf-8-sig",
)


summary = {
    "source_external_occurrences":
        len(
            df
        ),

    "offset_mismatches":
        len(
            offset_mismatches
        ),

    "high_confidence_locators": {
        "count":
            len(
                audit_df
            ),

        "locator_kind_counts":
            kind_counts,

        "locator_status_counts":
            status_counts,

        "notebook_match_count":
            notebook_match_count,

        "subdivision_bearing_count":
            subdivision_count,
    },

    "excluded": {
        "count":
            len(
                excluded_df
            ),

        "reason_counts":
            exclusion_counts,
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
# 10. ASSERTIONS — STRUCTURAL ONLY
# =============================================================================

checks = {
    "source_occurrences_625":
        len(
            df
        )
        == 625,

    "active_articles_737":
        len(
            active_texts
        )
        == 737,

    "offset_mismatches_zero":
        len(
            offset_mismatches
        )
        == 0,

    "high_confidence_nonzero":
        len(
            audit_df
        )
        > 0,

    "all_expected_articles_nonempty":
        all(
            bool(
                value
            )
            for value
            in audit_df[
                "expected_articles"
            ]
        )
        if len(
            audit_df
        )
        else False,

    "classification_complete":
        sum(
            status_counts.values()
        )
        == len(
            audit_df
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
    AUDIT_CSV
)

print(
    EXCLUDED_CSV
)

print(
    SUMMARY_JSON
)

print("=" * 120)
print("FIN")
print("=" * 120)