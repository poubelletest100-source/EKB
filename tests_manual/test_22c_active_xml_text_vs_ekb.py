from __future__ import annotations

from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from unicodedata import normalize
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
    / "test_22c"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

CSV_PATH = (
    OUTPUT_DIR
    / "article_text_comparison.csv"
)

JSON_PATH = (
    OUTPUT_DIR
    / "summary.json"
)

DETAIL_PATH = (
    OUTPUT_DIR
    / "differences.json"
)


print("=" * 120)
print("TEST 22c — TEXTE ACTIF XML ORACLE vs EKB_RPC")
print("=" * 120)


# =============================================================================
# 1. XML SOURCE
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


print()
print(
    "XML :",
    xml_path,
)


xml_content = xml_path.read_text(
    encoding="utf-8"
)


# =============================================================================
# 2. ORACLE ARTICLE STATE
# =============================================================================

oracle_records = json.loads(
    ORACLE_FILE.read_text(
        encoding="utf-8"
    )
)


def oracle_state(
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


oracle_by_id = {
    str(
        item[
            "identifier"
        ]
    ): {
        **item,
        "state":
            oracle_state(
                item
            ),
    }
    for item in oracle_records
}


active_ids = {
    article_id
    for article_id, item
    in oracle_by_id.items()
    if item[
        "state"
    ]
    == "ACTIVE"
}


print()
print(
    "Active autonomous articles :",
    len(
        active_ids
    ),
)


# =============================================================================
# 3. LXML
# =============================================================================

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


xml_articles = {}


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
        or node.get(
            "identifier"
        )
        or ""
    )


    if identifier:

        xml_articles[
            identifier
        ] = node


print(
    "XML ARTICLE nodes :",
    len(
        xml_articles
    ),
)


# =============================================================================
# 4. PARSE PROCESSING INSTRUCTION SANS REGEX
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


# =============================================================================
# 5. ETAT DE MODIFICATION
# =============================================================================

class ModificationStack:

    def __init__(
        self,
    ):

        self.frames = []

        self.deleted_regions = []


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
            for frame in self.frames
        )


    def active_deleted_frames(
        self,
    ):

        return [
            frame
            for frame in self.frames
            if str(
                frame.get(
                    "ACTION",
                    "",
                )
            ).upper()
            == "DELETED"
        ]


    def open(
        self,
        attrs,
    ):

        frame = {
            **attrs,
            "_buffer": [],
        }

        self.frames.append(
            frame
        )


    def close(
        self,
        attrs,
    ):

        close_id = attrs.get(
            "ID"
        )

        close_ref = attrs.get(
            "IDREF"
        )


        match_index = None


        for i in range(
            len(
                self.frames
            )
            - 1,
            -1,
            -1,
        ):

            opening = (
                self.frames[i]
            )

            opening_id = (
                opening.get(
                    "ID"
                )
            )

            opening_ref = (
                opening.get(
                    "IDREF"
                )
            )


            if (
                (
                    close_ref
                    and opening_id
                    == close_ref
                )
                or
                (
                    close_id
                    and opening_ref
                    == close_id
                )
            ):

                match_index = i
                break


        if match_index is None:

            return


        frame = self.frames.pop(
            match_index
        )


        if (
            str(
                frame.get(
                    "ACTION",
                    "",
                )
            ).upper()
            == "DELETED"
        ):

            self.deleted_regions.append(
                "".join(
                    frame[
                        "_buffer"
                    ]
                )
            )


    def consume_pi(
        self,
        node,
    ):

        target, attrs = parse_pi(
            node
        )


        if target == "CLG.MDFO":

            self.open(
                attrs
            )

        elif target == "CLG.MDFC":

            self.close(
                attrs
            )

        # PAGE = neutre


    def append_deleted_buffer(
        self,
        text,
    ):

        for frame in (
            self.active_deleted_frames()
        ):

            frame[
                "_buffer"
            ].append(
                text
            )


# =============================================================================
# 6. EXTRACTION XML ACTIF / DELETED
# =============================================================================

SKIP_TAGS = {
    "NOTE",
}


def extract_xml_article(
    article_node,
):

    stack = (
        ModificationStack()
    )

    active_parts = []
    deleted_parts = []
    raw_parts = []


    root_article = (
        article_node
    )


    def append_text(
        text,
    ):

        if not text:
            return


        raw_parts.append(
            text
        )


        if stack.deleted:

            deleted_parts.append(
                text
            )

            stack.append_deleted_buffer(
                text
            )

        else:

            active_parts.append(
                text
            )


    def walk(
        element,
        is_root_article=False,
    ):

        # Texte propre de l'élément.
        append_text(
            element.text
        )


        for child in element:

            # -----------------------------------------------------------------
            # Processing Instruction
            # -----------------------------------------------------------------

            if isinstance(
                child,
                etree._ProcessingInstruction,
            ):

                stack.consume_pi(
                    child
                )

                # Le tail est situé APRES la PI.
                append_text(
                    child.tail
                )

                continue


            if not isinstance(
                child.tag,
                str,
            ):

                append_text(
                    child.tail
                )

                continue


            name = local_name(
                child
            )


            # -----------------------------------------------------------------
            # TI.ART / STI.ART du TOP ARTICLE
            #
            # Les titres sont déjà rendus séparément par Article.__str__.
            # Un ARTICLE imbriqué reste en revanche du contenu du parent,
            # comme dans GenericTag.
            # -----------------------------------------------------------------

            if (
                is_root_article
                and name
                in {
                    "TI.ART",
                    "STI.ART",
                }
            ):

                append_text(
                    child.tail
                )

                continue


            # -----------------------------------------------------------------
            # NOTE volontairement exclu par GenericTag
            # -----------------------------------------------------------------

            if (
                name
                in SKIP_TAGS
            ):

                append_text(
                    child.tail
                )

                continue


            # -----------------------------------------------------------------
            # Descente
            # -----------------------------------------------------------------

            walk(
                child,
                is_root_article=False,
            )


            # Le tail appartient au parent, après le child.
            append_text(
                child.tail
            )


    walk(
        root_article,
        is_root_article=True,
    )


    return {
        "active":
            "".join(
                active_parts
            ),

        "deleted":
            "".join(
                deleted_parts
            ),

        "raw":
            "".join(
                raw_parts
            ),

        "deleted_regions":
            [
                value
                for value
                in stack.deleted_regions
                if value
            ],

        "final_open_frames":
            [
                {
                    key:
                        value
                    for key, value
                    in frame.items()
                    if key != "_buffer"
                }
                for frame
                in stack.frames
            ],
    }


# =============================================================================
# 7. EKB PARSER — MEME XML
# =============================================================================

soup = BeautifulSoup(
    xml_content,
    "lxml",
)


ekb_doc = (
    xml_parser
    .RegDocument(
        soup
    )
)


ekb_dump = (
    ekb_doc.dump()
)


ekb_by_id = {
    str(
        item[
            "metadata"
        ].get(
            "Article_number",
            "",
        )
    ):
        item

    for item in ekb_dump

    if (
        item.get(
            "metadata",
            {},
        ).get(
            "Article_number"
        )
        and str(
            item[
                "metadata"
            ].get(
                "Article_number"
            )
        )
        != "PREAMBLE"
    )
}


print()
print(
    "EKB ARTICLE objects :",
    len(
        ekb_by_id
    ),
)


# =============================================================================
# 8. NORMALISATIONS
# =============================================================================

def remove_heading(
    text,
):

    text = str(
        text
        or ""
    )


    match = re.search(
        r"\r?\n",
        text
    )


    if not match:

        return ""


    return text[
        match.end():
    ]


def normalize_ws(
    value,
):

    value = normalize(
        "NFC",
        str(
            value
            or ""
        ),
    )

    value = value.replace(
        "\xa0",
        " ",
    )

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value.strip()


def no_whitespace(
    value,
):

    value = normalize_ws(
        value
    )

    return re.sub(
        r"\s+",
        "",
        value,
    )


def alnum_only(
    value,
):

    value = normalize(
        "NFC",
        str(
            value
            or ""
        ),
    )

    return "".join(
        ch.lower()
        for ch in value
        if ch.isalnum()
    )


# =============================================================================
# 9. DETECTION DE FUITE DELETED
# =============================================================================

def region_windows(
    value,
    size=60,
    stride=30,
):

    compact = alnum_only(
        value
    )


    if len(
        compact
    ) < 20:

        return []


    if len(
        compact
    ) <= size:

        return [
            compact
        ]


    windows = []


    for start in range(
        0,
        len(
            compact
        )
        - size
        + 1,
        stride,
    ):

        windows.append(
            compact[
                start:
                start + size
            ]
        )


    last = compact[
        -size:
    ]


    if (
        not windows
        or windows[-1]
        != last
    ):

        windows.append(
            last
        )


    return windows


def deleted_leak_score(
    deleted_regions,
    ekb_body,
):

    ekb_compact = (
        alnum_only(
            ekb_body
        )
    )


    region_scores = []


    for region in (
        deleted_regions
    ):

        windows = region_windows(
            region
        )


        if not windows:
            continue


        found = sum(
            window
            in ekb_compact
            for window in windows
        )


        score = (
            found
            / len(
                windows
            )
        )


        region_scores.append(
            {
                "length":
                    len(
                        alnum_only(
                            region
                        )
                    ),

                "windows":
                    len(
                        windows
                    ),

                "found":
                    found,

                "score":
                    score,

                "sample":
                    normalize_ws(
                        region
                    )[:300],
            }
        )


    if not region_scores:

        return (
            0.0,
            [],
        )


    return (
        max(
            item[
                "score"
            ]
            for item in region_scores
        ),
        region_scores,
    )


# =============================================================================
# 10. ARTICLE-BY-ARTICLE
# =============================================================================

rows = []

details = []

comparison_counts = Counter()


known_signatures = {
    "092A": [
        "Article 45d(4) or 45h(2)",
    ],

    "510": [
        "By 28 June 2025",
        "Article 428v",
    ],
}


for article_id in sorted(
    active_ids
):

    xml_node = (
        xml_articles.get(
            article_id
        )
    )


    ekb_item = (
        ekb_by_id.get(
            article_id
        )
    )


    if (
        xml_node is None
        or ekb_item is None
    ):

        rows.append(
            {
                "article_id":
                    article_id,

                "status":
                    "MISSING_NODE_OR_EKB",
            }
        )

        comparison_counts[
            "MISSING_NODE_OR_EKB"
        ] += 1

        continue


    extracted = (
        extract_xml_article(
            xml_node
        )
    )


    xml_active = (
        extracted[
            "active"
        ]
    )

    xml_deleted = (
        extracted[
            "deleted"
        ]
    )

    xml_raw = (
        extracted[
            "raw"
        ]
    )


    ekb_full = (
        ekb_item.get(
            "text",
            ""
        )
    )


    ekb_body = remove_heading(
        ekb_full
    )


    ws_same = (
        normalize_ws(
            xml_active
        )
        == normalize_ws(
            ekb_body
        )
    )


    no_ws_same = (
        no_whitespace(
            xml_active
        )
        == no_whitespace(
            ekb_body
        )
    )


    alnum_same = (
        alnum_only(
            xml_active
        )
        == alnum_only(
            ekb_body
        )
    )


    raw_alnum_same = (
        alnum_only(
            xml_raw
        )
        == alnum_only(
            ekb_body
        )
    )


    sequence_ratio = (
        SequenceMatcher(
            None,
            alnum_only(
                xml_active
            ),
            alnum_only(
                ekb_body
            ),
            autojunk=False,
        ).ratio()
    )


    leak_score, region_scores = (
        deleted_leak_score(
            extracted[
                "deleted_regions"
            ],
            ekb_body,
        )
    )


    signature_hits = []


    for signature in (
        known_signatures.get(
            article_id,
            []
        )
    ):

        if (
            normalize_ws(
                signature
            )
            in normalize_ws(
                ekb_body
            )
        ):

            signature_hits.append(
                signature
            )


    if ws_same:

        status = (
            "MATCH_WHITESPACE_NORMALIZED"
        )

    elif no_ws_same:

        status = (
            "MATCH_IGNORING_WHITESPACE"
        )

    elif alnum_same:

        status = (
            "MATCH_ALNUM_ONLY"
        )

    else:

        status = (
            "LEXICAL_DIFFERENCE"
        )


    comparison_counts[
        status
    ] += 1


    if leak_score > 0:

        comparison_counts[
            "DELETED_LEAK_CANDIDATE"
        ] += 1


    if signature_hits:

        comparison_counts[
            "KNOWN_DELETED_SIGNATURE"
        ] += 1


    row = {
        "article_id":
            article_id,

        "status":
            status,

        "xml_active_length":
            len(
                xml_active
            ),

        "xml_deleted_length":
            len(
                xml_deleted
            ),

        "xml_raw_length":
            len(
                xml_raw
            ),

        "ekb_body_length":
            len(
                ekb_body
            ),

        "ws_same":
            ws_same,

        "no_whitespace_same":
            no_ws_same,

        "alnum_same":
            alnum_same,

        "raw_alnum_same":
            raw_alnum_same,

        "sequence_ratio":
            round(
                sequence_ratio,
                8,
            ),

        "deleted_regions":
            len(
                extracted[
                    "deleted_regions"
                ]
            ),

        "deleted_leak_max_score":
            round(
                leak_score,
                6,
            ),

        "known_deleted_signatures":
            " | ".join(
                signature_hits
            ),

        "final_open_frames":
            len(
                extracted[
                    "final_open_frames"
                ]
            ),
    }


    rows.append(
        row
    )


    if (
        status
        == "LEXICAL_DIFFERENCE"
        or leak_score > 0
        or signature_hits
        or extracted[
            "final_open_frames"
        ]
    ):

        details.append(
            {
                **row,

                "xml_active_preview":
                    normalize_ws(
                        xml_active
                    )[:1500],

                "xml_deleted_preview":
                    normalize_ws(
                        xml_deleted
                    )[:1500],

                "ekb_body_preview":
                    normalize_ws(
                        ekb_body
                    )[:1500],

                "deleted_region_scores":
                    region_scores,

                "final_open_frames":
                    extracted[
                        "final_open_frames"
                    ],
            }
        )


# =============================================================================
# 11. CSV
# =============================================================================

fieldnames = [
    "article_id",
    "status",

    "xml_active_length",
    "xml_deleted_length",
    "xml_raw_length",
    "ekb_body_length",

    "ws_same",
    "no_whitespace_same",
    "alnum_same",
    "raw_alnum_same",

    "sequence_ratio",

    "deleted_regions",
    "deleted_leak_max_score",

    "known_deleted_signatures",

    "final_open_frames",
]


with CSV_PATH.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=fieldnames,
    )

    writer.writeheader()

    for row in rows:

        writer.writerow(
            {
                key:
                    row.get(
                        key,
                        ""
                    )
                for key in fieldnames
            }
        )


# =============================================================================
# 12. SUMMARY
# =============================================================================

lexical_differences = [
    row[
        "article_id"
    ]
    for row in rows
    if row.get(
        "status"
    )
    == "LEXICAL_DIFFERENCE"
]


deleted_leak_candidates = [
    row[
        "article_id"
    ]
    for row in rows
    if float(
        row.get(
            "deleted_leak_max_score",
            0,
        )
        or 0
    )
    > 0
]


known_signature_articles = [
    row[
        "article_id"
    ]
    for row in rows
    if row.get(
        "known_deleted_signatures"
    )
]


unclosed_state_articles = [
    row[
        "article_id"
    ]
    for row in rows
    if int(
        row.get(
            "final_open_frames",
            0,
        )
        or 0
    )
    > 0
]


summary = {
    "xml":
        str(
            xml_path
        ),

    "active_articles_expected":
        len(
            active_ids
        ),

    "active_articles_tested":
        len(
            rows
        ),

    "status_counts":
        dict(
            comparison_counts
        ),

    "lexical_difference_count":
        len(
            lexical_differences
        ),

    "lexical_difference_articles":
        lexical_differences,

    "deleted_leak_candidate_count":
        len(
            deleted_leak_candidates
        ),

    "deleted_leak_candidate_articles":
        deleted_leak_candidates,

    "known_deleted_signature_articles":
        known_signature_articles,

    "unclosed_state_articles":
        unclosed_state_articles,
}


JSON_PATH.write_text(
    json.dumps(
        summary,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


DETAIL_PATH.write_text(
    json.dumps(
        details,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# =============================================================================
# 13. CONSOLE
# =============================================================================

print()
print("=" * 120)
print("RESULTATS")
print("=" * 120)

print(
    "Articles actifs attendus :",
    len(
        active_ids
    ),
)

print(
    "Articles testés :",
    len(
        rows
    ),
)

print(
    "Status counts :",
    dict(
        comparison_counts
    ),
)

print(
    "Lexical differences :",
    len(
        lexical_differences
    ),
)

print(
    lexical_differences[
        :100
    ],
)

print(
    "Deleted leak candidates :",
    len(
        deleted_leak_candidates
    ),
)

print(
    deleted_leak_candidates[
        :100
    ],
)

print(
    "Known deleted signatures :",
    known_signature_articles,
)

print(
    "Articles avec état PI non fermé :",
    unclosed_state_articles,
)


# =============================================================================
# 14. CAS CIBLES
# =============================================================================

print()
print("=" * 120)
print("CAS CIBLES 092A / 510")
print("=" * 120)


for article_id in [
    "092A",
    "510",
]:

    row = next(
        (
            item
            for item in rows
            if item.get(
                "article_id"
            )
            == article_id
        ),
        None,
    )


    print()
    print(
        article_id,
        "=>",
        row,
    )


# =============================================================================
# 15. ASSERTIONS NON CONTROVERSEES
# =============================================================================

checks = {
    "active_737":
        len(
            active_ids
        )
        == 737,

    "tested_737":
        len(
            rows
        )
        == 737,

    "ekb_contains_all_active":
        all(
            article_id
            in ekb_by_id
            for article_id
            in active_ids
        ),

    "xml_contains_all_active":
        all(
            article_id
            in xml_articles
            for article_id
            in active_ids
        ),

    "pi_state_closed_for_all":
        len(
            unclosed_state_articles
        )
        == 0,
}


print()
print("=" * 120)
print("ASSERTIONS")
print("=" * 120)


for key, value in checks.items():

    print(
        key,
        "=>",
        "PASS"
        if value
        else "FAIL",
    )


print()
print("=" * 120)
print("OUTPUTS")
print("=" * 120)

print(
    "CSV :",
    CSV_PATH,
)

print(
    "Summary :",
    JSON_PATH,
)

print(
    "Differences :",
    DETAIL_PATH,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)