from __future__ import annotations

from collections import Counter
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

from modules import chunking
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
    / "test_22d1"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

SUMMARY_PATH = (
    OUTPUT_DIR
    / "summary.json"
)

EXTERNAL_CSV = (
    OUTPUT_DIR
    / "external_reference_candidates.csv"
)

SPECIAL_CSV = (
    OUTPUT_DIR
    / "special_article_reference_cases.csv"
)


print("=" * 120)
print("TEST 22d1 — EKB vs NOTEBOOK vs SCANNER LARGE SUR XML ACTIF")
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
# 2. ORACLE ACTIF
# =============================================================================

oracle = json.loads(
    ORACLE_FILE.read_text(
        encoding="utf-8"
    )
)


active_ids = {
    str(
        item[
            "identifier"
        ]
    )
    for item in oracle
    if (
        not item[
            "ancestor_deleted"
        ]
        and not item[
            "nested_in_article"
        ]
    )
}


print(
    "Articles actifs :",
    len(
        active_ids
    ),
)


# =============================================================================
# 3. PI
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
# 4. TEXTE ACTIF XML
#
# On conserve ici le texte de l'article, titres compris.
# NOTE reste exclu pour rester comparable au scope EKB/notebook.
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


            name = local_name(
                child
            )


            if name == "NOTE":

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


    article_id = str(
        node.get(
            "IDENTIFIER"
        )
        or ""
    )


    if article_id not in active_ids:

        continue


    xml_active_text[
        article_id
    ] = extract_active_text(
        node
    )


print(
    "Textes XML actifs :",
    len(
        xml_active_text
    ),
)


# =============================================================================
# 5. TEXTE EKB RUNTIME
# =============================================================================

xml_content = xml_path.read_text(
    encoding="utf-8"
)

soup = BeautifulSoup(
    xml_content,
    "lxml",
)

ekb_doc = xml_parser.RegDocument(
    soup
)

ekb_dump = ekb_doc.dump()


ekb_text = {
    str(
        item.get(
            "metadata",
            {}
        ).get(
            "Article_number",
            ""
        )
    ):
        item.get(
            "text",
            ""
        )

    for item in ekb_dump

    if str(
        item.get(
            "metadata",
            {}
        ).get(
            "Article_number",
            ""
        )
    ) in active_ids
}


print(
    "Textes EKB actifs :",
    len(
        ekb_text
    ),
)


# =============================================================================
# 6. EKB CELEX REGEX
# =============================================================================

ekb_celex_occurrences = []

for article_id, text in (
    ekb_text.items()
):

    for match in (
        chunking
        ._CELEX_REGEX
        .finditer(
            text
        )
    ):

        ekb_celex_occurrences.append(
            {
                "article_id":
                    article_id,

                "value":
                    match.group(
                        1
                    ).upper(),

                "context":
                    text[
                        max(
                            0,
                            match.start()
                            - 100,
                        ):
                        match.end()
                        + 100
                    ],
            }
        )


print()
print("=" * 120)
print("1. EKB CELEX")
print("=" * 120)

print(
    "Occurrences :",
    len(
        ekb_celex_occurrences
    ),
)

print(
    "CELEX distincts :",
    len(
        {
            item[
                "value"
            ]
            for item
            in ekb_celex_occurrences
        }
    ),
)


# =============================================================================
# 7. NOTEBOOK — REGEX EXACTE DU PDF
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


def notebook_external(
    text,
):

    out = []


    for match in (
        REGEX_ARTICLE_OF_EXT
        .finditer(
            text
        )
    ):

        article_expression = (
            match.group(
                1
            )
        )

        year = (
            match.group(
                2
            )
        )

        number = (
            match.group(
                3
            )
        )


        # Le pattern ne capture pas Regulation vs Directive
        # dans un groupe. On le relit depuis le match complet.
        full = match.group(
            0
        )


        if re.search(
            r"\bDirective\b",
            full,
            re.IGNORECASE,
        ):

            act_type = "Directive"

        else:

            act_type = "Regulation"


        out.append(
            {
                "start":
                    match.start(),

                "end":
                    match.end(),

                "full":
                    full,

                "article_expression":
                    article_expression,

                "act_type":
                    act_type,

                "year":
                    year,

                "number":
                    number,
            }
        )


    return out


notebook_ext_active = []


for article_id, text in (
    xml_active_text.items()
):

    for item in notebook_external(
        text
    ):

        notebook_ext_active.append(
            {
                "source_article":
                    article_id,

                **item,
            }
        )


notebook_ext_ekb = []


for article_id, text in (
    ekb_text.items()
):

    for item in notebook_external(
        text
    ):

        notebook_ext_ekb.append(
            {
                "source_article":
                    article_id,

                **item,
            }
        )


print()
print("=" * 120)
print("2. NOTEBOOK REGEX EXTERNE")
print("=" * 120)

print(
    "Matches sur XML actif :",
    len(
        notebook_ext_active
    ),
)

print(
    "Matches sur texte EKB :",
    len(
        notebook_ext_ekb
    ),
)


notebook_targets = {
    (
        item[
            "act_type"
        ],
        item[
            "year"
        ],
        item[
            "number"
        ],
    )
    for item
    in notebook_ext_active
}


print(
    "Actes distincts XML actif :",
    len(
        notebook_targets
    ),
)


# =============================================================================
# 8. SCANNER LARGE — ACTES EXTERNES
#
# Ce scanner n'est PAS déclaré oracle.
# Il sert à générer un univers de candidats plus large que le notebook.
# =============================================================================

ACT_REFERENCE = re.compile(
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
    (?:
        \(
            (?:
                EU
                |
                EC
                |
                EEC
                |
                Euratom
            )
        \)
        \s*
    )?
    (?:
        No
        \s*
    )?
    (?P<a>\d{1,4})
    /
    (?P<b>\d{1,4})
    (?:
        /
        (?P<suffix>[A-Z]+)
    )?
    """,
    re.IGNORECASE
    | re.VERBOSE,
)


def canonical_act(
    match,
):

    act_type = (
        match.group(
            "type"
        ).capitalize()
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


    # Forme year/number
    if 1900 <= a <= 2100:

        year = a
        number = b

        orientation = (
            "YEAR_NUMBER"
        )


    # Forme No number/year
    elif 1900 <= b <= 2100:

        year = b
        number = a

        orientation = (
            "NUMBER_YEAR"
        )


    else:

        year = None
        number = None

        orientation = (
            "AMBIGUOUS"
        )


    return {
        "act_type":
            act_type,

        "year":
            year,

        "number":
            number,

        "orientation":
            orientation,

        "suffix":
            (
                match.group(
                    "suffix"
                )
                or ""
            ),
    }


broad_candidates = []


for article_id, text in (
    xml_active_text.items()
):

    for match in (
        ACT_REFERENCE
        .finditer(
            text
        )
    ):

        canonical = canonical_act(
            match
        )


        context_start = max(
            0,
            match.start()
            - 180,
        )

        context_end = min(
            len(
                text
            ),
            match.end()
            + 180,
        )


        broad_candidates.append(
            {
                "source_article":
                    article_id,

                "start":
                    match.start(),

                "end":
                    match.end(),

                "matched_text":
                    match.group(
                        0
                    ),

                **canonical,

                "context":
                    text[
                        context_start:
                        context_end
                    ],
            }
        )


broad_targets = {
    (
        item[
            "act_type"
        ],
        item[
            "year"
        ],
        item[
            "number"
        ],
    )
    for item
    in broad_candidates

    if item[
        "year"
    ]
    is not None
}


print()
print("=" * 120)
print("3. SCANNER LARGE DES ACTES")
print("=" * 120)

print(
    "Occurrences candidates :",
    len(
        broad_candidates
    ),
)

print(
    "Actes distincts candidats :",
    len(
        broad_targets
    ),
)


print(
    "Par type :",
    dict(
        Counter(
            item[
                "act_type"
            ]
            for item
            in broad_candidates
        )
    ),
)


# =============================================================================
# 9. COUVERTURE NOTEBOOK SUR L'UNIVERS LARGE
# =============================================================================

notebook_act_keys = {
    (
        item[
            "act_type"
        ],
        int(
            item[
                "year"
            ]
        ),
        int(
            item[
                "number"
            ]
        ),
    )
    for item
    in notebook_ext_active
}


broad_act_keys = {
    (
        item[
            "act_type"
        ],
        int(
            item[
                "year"
            ]
        ),
        int(
            item[
                "number"
            ]
        ),
    )
    for item
    in broad_candidates

    if item[
        "year"
    ]
    is not None
}


acts_seen_by_both = sorted(
    broad_act_keys
    & notebook_act_keys
)


acts_only_broad = sorted(
    broad_act_keys
    - notebook_act_keys
)


acts_only_notebook = sorted(
    notebook_act_keys
    - broad_act_keys
)


print()
print("=" * 120)
print("4. COMPARAISON ACTES DISTINCTS")
print("=" * 120)

print(
    "Broad ∩ Notebook :",
    len(
        acts_seen_by_both
    ),
)

print(
    "Broad seulement :",
    len(
        acts_only_broad
    ),
)

print(
    "Notebook seulement :",
    len(
        acts_only_notebook
    ),
)


print()
print(
    "Premiers actes broad seulement :"
)

for item in (
    acts_only_broad[:50]
):

    print(
        " ",
        item
    )


# =============================================================================
# 10. CAS "to Regulation/Directive/Decision"
# =============================================================================

TO_EXTERNAL = re.compile(
    r"""
    \b
    Articles?
    \s+
    (?P<articles>
        [0-9A-Za-z(),\s./-]+?
    )
    \s+
    to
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
    re.IGNORECASE
    | re.VERBOSE,
)


to_cases = []


for article_id, text in (
    xml_active_text.items()
):

    for match in (
        TO_EXTERNAL
        .finditer(
            text
        )
    ):

        to_cases.append(
            {
                "source_article":
                    article_id,

                "full":
                    match.group(
                        0
                    ),

                "context":
                    text[
                        max(
                            0,
                            match.start()
                            - 100,
                        ):
                        min(
                            len(
                                text
                            ),
                            match.end()
                            + 150,
                        )
                    ],
            }
        )


print()
print("=" * 120)
print('5. CONNECTEUR "to"')
print("=" * 120)

print(
    "Occurrences Article... to Regulation/Directive/Decision :",
    len(
        to_cases
    ),
)


# =============================================================================
# 11. THIS REGULATION
# =============================================================================

THIS_REGULATION = re.compile(
    r"\bArticles?\s+([0-9A-Za-z(),\s./-]+?)\s+of\s+this\s+Regulation\b",
    re.IGNORECASE,
)


this_reg_cases = []


for article_id, text in (
    xml_active_text.items()
):

    for match in (
        THIS_REGULATION
        .finditer(
            text
        )
    ):

        this_reg_cases.append(
            {
                "source_article":
                    article_id,

                "full":
                    match.group(
                        0
                    ),
            }
        )


print()
print("=" * 120)
print('6. "of this Regulation"')
print("=" * 120)

print(
    "Occurrences :",
    len(
        this_reg_cases
    ),
)


# =============================================================================
# 12. ARTICLE ALPHANUMERIQUE
#
# Important pour 92a, 325az, 449a, etc.
# La regex notebook (\d+) tronque ces identifiants.
# =============================================================================

ALPHANUM_ARTICLE = re.compile(
    r"\bArticle\s+(\d+[A-Za-z]+)\b",
    re.IGNORECASE,
)


alphanumeric_cases = []


for article_id, text in (
    xml_active_text.items()
):

    for match in (
        ALPHANUM_ARTICLE
        .finditer(
            text
        )
    ):

        notebook_match = (
            REGEX_ARTICLE_INTERNAL
            .search(
                match.group(
                    0
                )
            )
        )


        notebook_value = (
            notebook_match.group(
                1
            )
            if notebook_match
            else ""
        )


        alphanumeric_cases.append(
            {
                "source_article":
                    article_id,

                "reference":
                    match.group(
                        1
                    ),

                "notebook_numeric_capture":
                    notebook_value,

                "full":
                    match.group(
                        0
                    ),

                "context":
                    text[
                        max(
                            0,
                            match.start()
                            - 100,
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


distinct_alphanumeric_refs = sorted(
    {
        item[
            "reference"
        ].upper()
        for item
        in alphanumeric_cases
    }
)


print()
print("=" * 120)
print("7. REFERENCES ARTICLE ALPHANUMERIQUES")
print("=" * 120)

print(
    "Occurrences :",
    len(
        alphanumeric_cases
    ),
)

print(
    "Identifiants distincts :",
    len(
        distinct_alphanumeric_refs
    ),
)

print(
    distinct_alphanumeric_refs
)


# =============================================================================
# 13. WRITE EXTERNAL CSV
# =============================================================================

notebook_spans_by_article = {}


for item in notebook_ext_active:

    notebook_spans_by_article.setdefault(
        item[
            "source_article"
        ],
        []
    ).append(
        (
            item[
                "start"
            ],
            item[
                "end"
            ],
        )
    )


external_rows = []


for item in broad_candidates:

    spans = notebook_spans_by_article.get(
        item[
            "source_article"
        ],
        [],
    )


    covered_by_notebook_span = any(
        not (
            item[
                "end"
            ]
            <= start
            or item[
                "start"
            ]
            >= end
        )
        for start, end
        in spans
    )


    external_rows.append(
        {
            **item,

            "notebook_span_overlap":
                covered_by_notebook_span,
        }
    )


with EXTERNAL_CSV.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as handle:

    writer = csv.DictWriter(
        handle,
        fieldnames=[
            "source_article",
            "start",
            "end",
            "matched_text",
            "act_type",
            "year",
            "number",
            "orientation",
            "suffix",
            "notebook_span_overlap",
            "context",
        ],
    )

    writer.writeheader()

    writer.writerows(
        external_rows
    )


# =============================================================================
# 14. WRITE SPECIAL CASE CSV
# =============================================================================

special_rows = []


for item in to_cases:

    special_rows.append(
        {
            "category":
                "ARTICLE_TO_ACT",

            **item,
        }
    )


for item in this_reg_cases:

    special_rows.append(
        {
            "category":
                "ARTICLE_OF_THIS_REGULATION",

            **item,

            "context":
                "",
        }
    )


for item in alphanumeric_cases:

    special_rows.append(
        {
            "category":
                "ALPHANUMERIC_ARTICLE",

            **item,
        }
    )


all_special_fields = [
    "category",
    "source_article",
    "reference",
    "notebook_numeric_capture",
    "full",
    "context",
]


with SPECIAL_CSV.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as handle:

    writer = csv.DictWriter(
        handle,
        fieldnames=all_special_fields,
        extrasaction="ignore",
    )

    writer.writeheader()

    writer.writerows(
        special_rows
    )


# =============================================================================
# 15. SUMMARY
# =============================================================================

summary = {
    "xml":
        str(
            xml_path
        ),

    "active_articles":
        len(
            active_ids
        ),

    "ekb": {
        "explicit_celex_occurrences":
            len(
                ekb_celex_occurrences
            ),

        "explicit_celex_distinct":
            len(
                {
                    item[
                        "value"
                    ]
                    for item
                    in ekb_celex_occurrences
                }
            ),
    },

    "notebook": {
        "external_matches_xml_active":
            len(
                notebook_ext_active
            ),

        "external_matches_ekb":
            len(
                notebook_ext_ekb
            ),

        "distinct_targets":
            len(
                notebook_act_keys
            ),
    },

    "broad_scanner": {
        "occurrences":
            len(
                broad_candidates
            ),

        "distinct_targets":
            len(
                broad_act_keys
            ),

        "by_type":
            dict(
                Counter(
                    item[
                        "act_type"
                    ]
                    for item
                    in broad_candidates
                )
            ),
    },

    "comparison": {
        "acts_seen_by_both":
            acts_seen_by_both,

        "acts_only_broad":
            acts_only_broad,

        "acts_only_notebook":
            acts_only_notebook,
    },

    "special_cases": {
        "article_to_act_count":
            len(
                to_cases
            ),

        "of_this_regulation_count":
            len(
                this_reg_cases
            ),

        "alphanumeric_article_occurrences":
            len(
                alphanumeric_cases
            ),

        "alphanumeric_article_distinct":
            distinct_alphanumeric_refs,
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
# 16. ASSERTIONS
# =============================================================================

checks = {
    "active_737":
        len(
            active_ids
        )
        == 737,

    "xml_active_737":
        len(
            xml_active_text
        )
        == 737,

    "ekb_active_737":
        len(
            ekb_text
        )
        == 737,

    "ekb_celex_zero":
        len(
            ekb_celex_occurrences
        )
        == 0,

    "broad_external_nonzero":
        len(
            broad_candidates
        )
        > 0,

    "alphanumeric_refs_nonzero":
        len(
            alphanumeric_cases
        )
        > 0,
}


print()
print("=" * 120)
print("8. ASSERTIONS")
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
print("9. OUTPUTS")
print("=" * 120)

print(
    "Summary :",
    SUMMARY_PATH,
)

print(
    "External :",
    EXTERNAL_CSV,
)

print(
    "Special :",
    SPECIAL_CSV,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)