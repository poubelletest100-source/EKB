from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses
import modules.legal_references as legal_references
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03i3"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "subparagraph_safe_anchor_refinement.json"


ORDINAL_WORDS = (
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "ninth",
    "tenth",
    "eleventh",
    "twelfth",
    "last",
    "penultimate",
)

ORDINAL_PATTERN = "|".join(
    ORDINAL_WORDS
)

ORDINAL_NUMBER = {
    "FIRST": 1,
    "SECOND": 2,
    "THIRD": 3,
    "FOURTH": 4,
    "FIFTH": 5,
    "SIXTH": 6,
    "SEVENTH": 7,
    "EIGHTH": 8,
    "NINTH": 9,
    "TENTH": 10,
    "ELEVENTH": 11,
    "TWELFTH": 12,
}


SUBPARAGRAPH_RE = re.compile(
    r"\bsubparagraphs?\b",
    re.IGNORECASE,
)

ORDINAL_BEFORE_RE = re.compile(
    rf"""
    (?:
        the
        \s+
    )?
    (?P<ordinal>{ORDINAL_PATTERN})
    \s+
    $
    """,
    re.IGNORECASE | re.VERBOSE,
)

BACKWARD_ARTICLE_RE = re.compile(
    rf"""
    Article
    \s+
    (?P<article>\d+[A-Za-z]?)
    (?:
        \(
            (?P<paragraph>\d+[A-Za-z]?)
        \)
    )?
    \s*
    ,
    \s*
    (?:
        the
        \s+
    )?
    (?P<ordinal>{ORDINAL_PATTERN})
    \s+
    $
    """,
    re.IGNORECASE | re.VERBOSE,
)

BACKWARD_PARAGRAPH_RE = re.compile(
    rf"""
    paragraph
    \s+
    (?P<paragraph>\d+[A-Za-z]?)
    \s*
    ,
    \s*
    (?:
        the
        \s+
    )?
    (?P<ordinal>{ORDINAL_PATTERN})
    \s+
    $
    """,
    re.IGNORECASE | re.VERBOSE,
)

FORWARD_PARAGRAPH_RE = re.compile(
    r"""
    ^
    \s+
    of
    \s+
    paragraph
    \s+
    (?P<paragraph>\d+[A-Za-z]?)
    (?:
        \s+
        of
        \s+
        (?:
            (?P<this_article>this\s+Article)
            |
            (?P<that_article>that\s+Article)
            |
            Article
            \s+
            (?P<article>\d+[A-Za-z]?)
        )
    )?
    """,
    re.IGNORECASE | re.VERBOSE,
)

FORWARD_THIS_PARAGRAPH_RE = re.compile(
    r"^\s+of\s+this\s+paragraph\b",
    re.IGNORECASE,
)

FORWARD_THAT_PARAGRAPH_RE = re.compile(
    r"^\s+of\s+that\s+paragraph\b",
    re.IGNORECASE,
)

FORWARD_ARTICLE_RE = re.compile(
    r"""
    ^
    \s+
    of
    \s+
    Article
    \s+
    (?P<article>\d+[A-Za-z]?)
    (?:
        \(
            (?P<paragraph>\d+[A-Za-z]?)
        \)
    )?
    """,
    re.IGNORECASE | re.VERBOSE,
)

FORWARD_THIS_ARTICLE_RE = re.compile(
    r"^\s+of\s+this\s+Article\b",
    re.IGNORECASE,
)

FORWARD_THAT_ARTICLE_RE = re.compile(
    r"^\s+of\s+that\s+Article\b",
    re.IGNORECASE,
)

DEICTIC_BEFORE_RE = re.compile(
    r"""
    (?P<deictic>
        this
        |
        that
        |
        previous
        |
        preceding
        |
        following
        |
        above
        |
        below
    )
    \s+
    $
    """,
    re.IGNORECASE | re.VERBOSE,
)

DIRECT_EXTERNAL_TAIL_RE = re.compile(
    r"""
    ^
    (?P<bridge>
        \s*
        (?:
            ,
            \s*
            point
            \s*
            \(
                [A-Za-z0-9ivxlcdm]+
            \)
        )?
        \s*
        ,
        ?
        \s*
        of
        \s+
    )
    (?P<act_word>
        Regulation
        |
        Directive
        |
        Decision
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

PI_ATTR_RE = re.compile(
    r'([A-Za-z0-9_.:-]+)\s*=\s*"([^"]*)"',
)


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group(1)))
        + match.group(2)
    )


def normalize_paragraph(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group(1)))
        + match.group(2)
    )


def local_name(node) -> str:
    if not isinstance(
        getattr(node, "tag", None),
        str,
    ):
        return ""

    return etree.QName(
        node
    ).localname.upper()


def attr(node, wanted: str) -> str:
    wanted_upper = wanted.upper()

    for raw_name, value in node.attrib.items():
        try:
            name = etree.QName(
                raw_name
            ).localname.upper()
        except ValueError:
            name = str(raw_name).upper()

        if name == wanted_upper:
            return str(value)

    return ""


def nearest_ancestor(
    node,
    wanted: str,
):
    wanted_upper = wanted.upper()
    current = node.getparent()

    while current is not None:
        if local_name(
            current
        ) == wanted_upper:
            return current

        current = current.getparent()

    return None


def paragraph_label(
    parag_node,
) -> str:
    for node in parag_node.iterdescendants():
        if local_name(
            node
        ) != "NO.PARAG":
            continue

        if nearest_ancestor(
            node,
            "PARAG",
        ) is not parag_node:
            continue

        raw = " ".join(
            node.itertext()
        ).strip()

        match = re.fullmatch(
            r"\s*(\d+[A-Za-z]?)\s*[.)]?\s*",
            raw,
            re.IGNORECASE,
        )

        if match is not None:
            return normalize_paragraph(
                match.group(
                    1
                )
            )

    identifier = attr(
        parag_node,
        "IDENTIFIER",
    )

    match = re.fullmatch(
        r"[0-9A-Za-z]+\.(\d+[A-Za-z]?)",
        identifier,
        re.IGNORECASE,
    )

    if match is not None:
        return normalize_paragraph(
            match.group(
                1
            )
        )

    return ""


def parse_raw_tree():
    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_blank_text=False,
    )

    return etree.parse(
        str(CRR_XML),
        parser,
    )


def raw_article_nodes(
    tree,
) -> dict[str, object]:
    result = {}

    for node in tree.getroot().iter():
        if local_name(
            node
        ) != "ARTICLE":
            continue

        article = normalize_article(
            attr(
                node,
                "IDENTIFIER",
            )
        )

        if article:
            result[
                article
            ] = node

    return result


def raw_paragraph_nodes(
    article_node,
) -> dict[str, object]:
    result = {}

    for node in article_node.iterdescendants():
        if local_name(
            node
        ) != "PARAG":
            continue

        if nearest_ancestor(
            node,
            "ARTICLE",
        ) is not article_node:
            continue

        label = paragraph_label(
            node
        )

        if label:
            result[
                label
            ] = node

    return result


def direct_alinea_count(
    node,
) -> int:
    return sum(
        1
        for child in node
        if local_name(
            child
        )
        == "ALINEA"
    )


def ordinal_exists(
    ordinal: str,
    count: int,
) -> bool | None:
    name = str(
        ordinal or ""
    ).upper()

    if name in ORDINAL_NUMBER:
        return count >= ORDINAL_NUMBER[
            name
        ]

    if name == "LAST":
        return count >= 1

    if name == "PENULTIMATE":
        return count >= 2

    return None


def parse_documents() -> list[dict]:
    xml_text = CRR_XML.read_text(
        encoding="utf-8"
    )

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )

        soup = BeautifulSoup(
            xml_text,
            "lxml",
        )

    return xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()


def compact(text: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(text or ""),
    ).strip()


def normalize_with_mapping(
    text: str,
) -> tuple[str, list[int]]:
    chars = []
    original_to_normalized = [
        0
    ] * (
        len(text)
        + 1
    )

    in_space = False

    for index, char in enumerate(
        text
    ):
        original_to_normalized[
            index
        ] = len(
            chars
        )

        if char.isspace():
            if chars and not in_space:
                chars.append(
                    " "
                )
                in_space = True
            continue

        chars.append(
            char
        )
        in_space = False

    original_to_normalized[
        len(text)
    ] = len(
        chars
    )

    return (
        "".join(
            chars
        ).strip(),
        original_to_normalized,
    )


def raw_paragraph_probe(
    paragraph_node,
) -> str:
    text = compact(
        " ".join(
            paragraph_node.itertext()
        )
    )

    label = paragraph_label(
        paragraph_node
    )

    if label:
        text = re.sub(
            rf"^\s*{re.escape(label)}\s*[.)]?\s*",
            "",
            text,
            count=1,
            flags=re.IGNORECASE,
        )

    return text[
        :140
    ]


def map_paragraph_starts(
    stage3_text: str,
    paragraph_nodes: dict[str, object],
) -> tuple[dict[str, int], list[dict]]:
    normalized_stage3, _ = normalize_with_mapping(
        stage3_text
    )

    starts = {}
    failures = []

    search_from = 0

    for label, node in paragraph_nodes.items():
        probe = raw_paragraph_probe(
            node
        )

        probe_lengths = [
            120,
            90,
            70,
            50,
            35,
        ]

        found = -1
        used_probe = ""

        for size in probe_lengths:
            candidate = compact(
                probe[
                    :size
                ]
            )

            if len(
                candidate
            ) < 20:
                continue

            position = normalized_stage3.find(
                candidate,
                search_from,
            )

            if position < 0:
                position = normalized_stage3.find(
                    candidate
                )

            if position >= 0:
                found = position
                used_probe = candidate
                break

        if found < 0:
            failures.append(
                {
                    "paragraph":
                        label,

                    "probe":
                        probe,
                }
            )
            continue

        starts[
            label
        ] = found

        search_from = found + max(
            1,
            len(
                used_probe
            )
            // 2,
        )

    return (
        starts,
        failures,
    )


def containing_paragraph_from_starts(
    stage3_text: str,
    mention_start: int,
    starts: dict[str, int],
) -> str:
    normalized_stage3, mapping = normalize_with_mapping(
        stage3_text
    )

    del normalized_stage3

    normalized_position = mapping[
        mention_start
    ]

    eligible = [
        (
            position,
            label,
        )
        for label, position in starts.items()
        if position
        <= normalized_position
    ]

    if not eligible:
        return ""

    return max(
        eligible
    )[
        1
    ]


def direct_external_target(
    text: str,
    *,
    source_article: str,
    mention_end: int,
) -> dict:
    tail = text[
        mention_end:
        min(
            len(text),
            mention_end
            + 220,
        )
    ]

    bridge = DIRECT_EXTERNAL_TAIL_RE.match(
        tail
    )

    if bridge is None:
        return {}

    search_start = mention_end + bridge.start(
        "act_word"
    )

    search_end = min(
        len(text),
        search_start
        + 150,
    )

    window = text[
        search_start:
        search_end
    ]

    occurrences = (
        legal_references.extract_reference_occurrences(
            window,
            source_celex="32013R0575",
            source_article=source_article,
        )
    )

    candidates = [
        occurrence
        for occurrence in occurrences
        if not occurrence.is_self_reference
    ]

    if not candidates:
        return {}

    candidate = min(
        candidates,
        key=lambda occurrence:
            occurrence.char_start,
    )

    return {
        "target_celex":
            candidate.target.celex,

        "matched_text":
            candidate.matched_text,

        "char_start":
            search_start
            + candidate.char_start,

        "char_end":
            search_start
            + candidate.char_end,
    }


def parse_pi_attrs(
    text: str,
) -> dict[str, str]:
    return {
        key.upper():
            value
        for key, value in PI_ATTR_RE.findall(
            str(text or "")
        )
    }


def paragraph_event_stream(
    paragraph_node,
) -> list[dict]:
    events = []

    for node in paragraph_node.iter():
        if node is paragraph_node:
            continue

        nearest_parag = nearest_ancestor(
            node,
            "PARAG",
        )

        if nearest_parag is not paragraph_node:
            continue

        if isinstance(
            node,
            etree._ProcessingInstruction,
        ):
            attrs = parse_pi_attrs(
                str(
                    node.text or ""
                )
            )

            events.append(
                {
                    "kind":
                        "PI",

                    "target":
                        str(
                            node.target or ""
                        ),

                    "action":
                        attrs.get(
                            "ACTION",
                            "",
                        ).upper(),

                    "attrs":
                        attrs,
                }
            )
            continue

        if (
            isinstance(
                getattr(
                    node,
                    "tag",
                    None,
                ),
                str,
            )
            and nearest_ancestor(
                node,
                "ALINEA",
            )
            is None
            and local_name(
                node
            )
            == "ALINEA"
        ):
            events.append(
                {
                    "kind":
                        "ALINEA",

                    "text_prefix":
                        compact(
                            " ".join(
                                node.itertext()
                            )
                        )[
                            :180
                        ],
                }
            )

    return events


def main() -> int:
    print("=" * 120)
    print("P1-03I3 - SAFE SUBPARAGRAPH ANCHOR REFINEMENT")
    print("=" * 120)

    tree = parse_raw_tree()

    raw_articles = raw_article_nodes(
        tree
    )

    documents = parse_documents()

    articles = [
        document
        for document in documents
        if str(
            document.get(
                "metadata",
                {},
            ).get(
                "content_type",
                "article",
            )
        ).casefold()
        == "article"
    ]

    total_occurrences = 0
    status_counts = Counter()

    rows = []

    paragraph_mapping_failures = []

    for document in articles:
        source_article = normalize_article(
            str(
                document.get(
                    "metadata",
                    {},
                ).get(
                    "Article_number",
                    "",
                )
            )
        )

        text = str(
            document.get(
                "text",
                "",
            )
        )

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=source_article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        total_occurrences += len(
            occurrences
        )

        status_counts.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

        raw_article = raw_articles.get(
            source_article
        )

        paragraph_nodes = (
            raw_paragraph_nodes(
                raw_article
            )
            if raw_article is not None
            else {}
        )

        starts, map_failures = map_paragraph_starts(
            text,
            paragraph_nodes,
        )

        if map_failures:
            paragraph_mapping_failures.append(
                {
                    "source_article":
                        source_article,

                    "failures":
                        map_failures,
                }
            )

        for match in SUBPARAGRAPH_RE.finditer(
            text
        ):
            before = text[
                max(
                    0,
                    match.start()
                    - 180,
                ):
                match.start()
            ]

            after = text[
                match.end():
                min(
                    len(text),
                    match.end()
                    + 260,
                )
            ]

            ordinal_match = ORDINAL_BEFORE_RE.search(
                before
            )

            deictic_match = DEICTIC_BEFORE_RE.search(
                before
            )

            row = {
                "source_article":
                    source_article,

                "matched_text":
                    match.group(
                        0
                    ),

                "char_start":
                    match.start(),

                "char_end":
                    match.end(),

                "ordinal":
                    (
                        ordinal_match.group(
                            "ordinal"
                        ).upper()
                        if ordinal_match is not None
                        else ""
                    ),

                "classification":
                    "",

                "target_article":
                    "",

                "target_paragraph":
                    "",

                "external_target_celex":
                    "",

                "containing_paragraph":
                    "",

                "raw_target_alinea_count":
                    None,

                "ordinal_target_exists":
                    None,

                "context":
                    compact(
                        text[
                            max(
                                0,
                                match.start()
                                - 180,
                            ):
                            min(
                                len(text),
                                match.end()
                                + 180,
                            )
                        ]
                    ),
            }

            backward_article = BACKWARD_ARTICLE_RE.search(
                before
            )

            backward_paragraph = BACKWARD_PARAGRAPH_RE.search(
                before
            )

            if backward_article is not None:
                row[
                    "classification"
                ] = "SAFE_BACKWARD_ARTICLE"

                row[
                    "ordinal"
                ] = backward_article.group(
                    "ordinal"
                ).upper()

                row[
                    "target_article"
                ] = normalize_article(
                    backward_article.group(
                        "article"
                    )
                )

                row[
                    "target_paragraph"
                ] = normalize_paragraph(
                    backward_article.group(
                        "paragraph"
                    )
                    or ""
                )

                external = direct_external_target(
                    text,
                    source_article=source_article,
                    mention_end=match.end(),
                )

                row[
                    "external_target_celex"
                ] = external.get(
                    "target_celex",
                    ""
                )

            elif backward_paragraph is not None:
                row[
                    "classification"
                ] = "SAFE_BACKWARD_PARAGRAPH"

                row[
                    "ordinal"
                ] = backward_paragraph.group(
                    "ordinal"
                ).upper()

                row[
                    "target_article"
                ] = source_article

                row[
                    "target_paragraph"
                ] = normalize_paragraph(
                    backward_paragraph.group(
                        "paragraph"
                    )
                )

            elif ordinal_match is not None:
                forward_paragraph = FORWARD_PARAGRAPH_RE.match(
                    after
                )

                forward_article = FORWARD_ARTICLE_RE.match(
                    after
                )

                if forward_paragraph is not None:
                    if forward_paragraph.group(
                        "that_article"
                    ):
                        row[
                            "classification"
                        ] = "UNRESOLVED_PARAGRAPH_OF_THAT_ARTICLE"

                    else:
                        row[
                            "classification"
                        ] = "SAFE_FORWARD_PARAGRAPH"

                        row[
                            "target_article"
                        ] = (
                            normalize_article(
                                forward_paragraph.group(
                                    "article"
                                )
                            )
                            if forward_paragraph.group(
                                "article"
                            )
                            else source_article
                        )

                        row[
                            "target_paragraph"
                        ] = normalize_paragraph(
                            forward_paragraph.group(
                                "paragraph"
                            )
                        )

                        external = direct_external_target(
                            text,
                            source_article=source_article,
                            mention_end=match.end()
                            + forward_paragraph.end(),
                        )

                        row[
                            "external_target_celex"
                        ] = external.get(
                            "target_celex",
                            ""
                        )

                elif FORWARD_THIS_PARAGRAPH_RE.match(
                    after
                ):
                    row[
                        "classification"
                    ] = "SAFE_THIS_PARAGRAPH"

                    row[
                        "target_article"
                    ] = source_article

                    containing = containing_paragraph_from_starts(
                        text,
                        match.start(),
                        starts,
                    )

                    row[
                        "containing_paragraph"
                    ] = containing

                    row[
                        "target_paragraph"
                    ] = containing

                elif FORWARD_THAT_PARAGRAPH_RE.match(
                    after
                ):
                    row[
                        "classification"
                    ] = "UNRESOLVED_THAT_PARAGRAPH"

                elif forward_article is not None:
                    row[
                        "classification"
                    ] = "SAFE_FORWARD_ARTICLE"

                    row[
                        "target_article"
                    ] = normalize_article(
                        forward_article.group(
                            "article"
                        )
                    )

                    row[
                        "target_paragraph"
                    ] = normalize_paragraph(
                        forward_article.group(
                            "paragraph"
                        )
                        or ""
                    )

                    external = direct_external_target(
                        text,
                        source_article=source_article,
                        mention_end=match.end()
                        + forward_article.end(),
                    )

                    row[
                        "external_target_celex"
                    ] = external.get(
                        "target_celex",
                        ""
                    )

                elif FORWARD_THIS_ARTICLE_RE.match(
                    after
                ):
                    row[
                        "classification"
                    ] = "UNRESOLVED_THIS_ARTICLE_CONTEXT"

                elif FORWARD_THAT_ARTICLE_RE.match(
                    after
                ):
                    row[
                        "classification"
                    ] = "UNRESOLVED_THAT_ARTICLE"

                else:
                    row[
                        "classification"
                    ] = "ORDINAL_CONTEXT_DEPENDENT"

            elif deictic_match is not None:
                row[
                    "classification"
                ] = "DEICTIC_CONTEXT_DEPENDENT"

            elif match.group(
                0
            ).casefold() == "subparagraphs":
                row[
                    "classification"
                ] = "PLURAL_CONTEXT_DEPENDENT"

            else:
                row[
                    "classification"
                ] = "GENERIC_CONTEXT_DEPENDENT"

            if (
                row[
                    "classification"
                ].startswith(
                    "SAFE_"
                )
                and not row[
                    "external_target_celex"
                ]
                and row[
                    "target_article"
                ]
            ):
                target_article_node = raw_articles.get(
                    row[
                        "target_article"
                    ]
                )

                target_node = None

                if target_article_node is not None:
                    if row[
                        "target_paragraph"
                    ]:
                        target_node = raw_paragraph_nodes(
                            target_article_node
                        ).get(
                            row[
                                "target_paragraph"
                            ]
                        )
                    else:
                        target_node = target_article_node

                if target_node is not None:
                    count = direct_alinea_count(
                        target_node
                    )

                    row[
                        "raw_target_alinea_count"
                    ] = count

                    row[
                        "ordinal_target_exists"
                    ] = ordinal_exists(
                        row[
                            "ordinal"
                        ],
                        count,
                    )

            rows.append(
                row
            )

    classification_counts = Counter(
        row[
            "classification"
        ]
        for row in rows
    )

    safe_rows = [
        row
        for row in rows
        if row[
            "classification"
        ].startswith(
            "SAFE_"
        )
    ]

    external_safe_rows = [
        row
        for row in safe_rows
        if row[
            "external_target_celex"
        ]
    ]

    internal_safe_rows = [
        row
        for row in safe_rows
        if not row[
            "external_target_celex"
        ]
    ]

    internal_safe_with_target = [
        row
        for row in internal_safe_rows
        if row[
            "target_article"
        ]
        and row[
            "target_paragraph"
        ]
    ]

    internal_safe_valid = [
        row
        for row in internal_safe_with_target
        if row[
            "ordinal_target_exists"
        ]
        is True
    ]

    internal_safe_ordinal_missing = [
        row
        for row in internal_safe_with_target
        if row[
            "ordinal_target_exists"
        ]
        is False
    ]

    this_paragraph_rows = [
        row
        for row in rows
        if row[
            "classification"
        ]
        == "SAFE_THIS_PARAGRAPH"
    ]

    this_paragraph_unmapped = [
        row
        for row in this_paragraph_rows
        if not row[
            "target_paragraph"
        ]
    ]

    article_255_rows = [
        row
        for row in rows
        if (
            row[
                "source_article"
            ]
            == "255"
            and "third subparagraph of paragraph 5 of this Article"
            in row[
                "context"
            ]
        )
    ]

    external_distribution = Counter(
        row[
            "external_target_celex"
        ]
        for row in external_safe_rows
    )

    deletion_diagnostics = []

    for article, paragraph in (
        (
            "150",
            "1",
        ),
        (
            "151",
            "8",
        ),
    ):
        article_node = raw_articles.get(
            article
        )

        paragraph_node = (
            raw_paragraph_nodes(
                article_node
            ).get(
                paragraph
            )
            if article_node is not None
            else None
        )

        if paragraph_node is None:
            deletion_diagnostics.append(
                {
                    "article":
                        article,

                    "paragraph":
                        paragraph,

                    "found":
                        False,
                }
            )
            continue

        events = paragraph_event_stream(
            paragraph_node
        )

        deletion_diagnostics.append(
            {
                "article":
                    article,

                "paragraph":
                    paragraph,

                "found":
                    True,

                "visible_alinea_count":
                    direct_alinea_count(
                        paragraph_node
                    ),

                "events":
                    events,

                "deleted_pi_count":
                    sum(
                        1
                        for event in events
                        if (
                            event[
                                "kind"
                            ]
                            == "PI"
                            and event[
                                "action"
                            ]
                            == "DELETED"
                        )
                    ),
            }
        )

    print("=" * 120)
    print("P1-03I3 - SAFE SUBPARAGRAPH ANCHOR REFINEMENT")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. BASELINE")
    print("=" * 120)

    print(
        "Documents:",
        len(
            documents
        ),
    )

    print(
        "Articles:",
        len(
            articles
        ),
    )

    print(
        "Occurrences:",
        total_occurrences,
    )

    print(
        "Status counts:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. REFINED SAFE/UNRESOLVED PARTITION")
    print("=" * 120)

    print(
        "Subparagraph mentions:",
        len(
            rows
        ),
    )

    print(
        "Classification counts:",
        dict(
            sorted(
                classification_counts.items()
            )
        ),
    )

    print(
        "Safe anchor rows:",
        len(
            safe_rows
        ),
    )

    print(
        "Safe internal rows:",
        len(
            internal_safe_rows
        ),
    )

    print(
        "Safe external rows:",
        len(
            external_safe_rows
        ),
    )

    print(
        "External CELEX distribution:",
        dict(
            sorted(
                external_distribution.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. THIS-PARAGRAPH CONTAINING-PARAGRAPH ORACLE")
    print("=" * 120)

    print(
        "this paragraph rows:",
        len(
            this_paragraph_rows
        ),
    )

    print(
        "this paragraph rows mapped to containing paragraph:",
        len(
            this_paragraph_rows
        )
        - len(
            this_paragraph_unmapped
        ),
    )

    print(
        "this paragraph rows unmapped:",
        len(
            this_paragraph_unmapped
        ),
    )

    print(
        "Articles with raw paragraph probe mapping failures:",
        len(
            paragraph_mapping_failures
        ),
    )

    if this_paragraph_unmapped:
        print(
            "Unmapped samples:",
            this_paragraph_unmapped[
                :15
            ],
        )

    print()
    print("=" * 120)
    print("4. INTERNAL TARGET VALIDATION")
    print("=" * 120)

    print(
        "Safe internal rows with Article+paragraph target:",
        len(
            internal_safe_with_target
        ),
    )

    print(
        "Ordinal exists in active ALINEA structure:",
        len(
            internal_safe_valid
        ),
    )

    print(
        "Ordinal absent from active ALINEA structure:",
        len(
            internal_safe_ordinal_missing
        ),
    )

    print(
        "Ordinal-missing samples:"
    )

    for row in internal_safe_ordinal_missing[
        :20
    ]:
        print(
            row
        )

    print()
    print("=" * 120)
    print("5. EXTERNAL BINDING CHECK")
    print("=" * 120)

    print(
        "Article 255 candidate rows:",
        article_255_rows,
    )

    print(
        "Safe external samples:"
    )

    for row in external_safe_rows[
        :15
    ]:
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],

                "classification":
                    row[
                        "classification"
                    ],

                "ordinal":
                    row[
                        "ordinal"
                    ],

                "target_article":
                    row[
                        "target_article"
                    ],

                "target_paragraph":
                    row[
                        "target_paragraph"
                    ],

                "external_target_celex":
                    row[
                        "external_target_celex"
                    ],

                "context":
                    row[
                        "context"
                    ],
            }
        )

    print()
    print("=" * 120)
    print("6. DELETED-SUBPARAGRAPH DIAGNOSTICS")
    print("=" * 120)

    for row in deletion_diagnostics:
        print(
            row
        )

    checks = {
        "documents_738":
            len(
                documents
            )
            == 738,

        "articles_737":
            len(
                articles
            )
            == 737,

        "occurrences_4857":
            total_occurrences
            == 4857,

        "status_distribution_exact":
            status_counts
            == Counter(
                {
                    legal_addresses.EXTERNAL_ACT:
                        476,
                    legal_addresses.RESOLVED:
                        4368,
                    legal_addresses.UNRESOLVED:
                        13,
                }
            ),

        "subparagraph_mentions_512":
            len(
                rows
            )
            == 512,

        "classification_partition_exact":
            sum(
                classification_counts.values()
            )
            == len(
                rows
            ),

        "article_255_not_external":
            bool(
                article_255_rows
            )
            and all(
                not row[
                    "external_target_celex"
                ]
                for row in article_255_rows
            ),

        "this_paragraph_mapping_measured":
            bool(
                this_paragraph_rows
            ),
    }

    print()
    print("=" * 120)
    print("7. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "documents":
            len(
                documents
            ),

        "articles":
            len(
                articles
            ),

        "occurrences":
            total_occurrences,

        "status_counts":
            dict(
                sorted(
                    status_counts.items()
                )
            ),

        "subparagraph_mentions":
            len(
                rows
            ),

        "classification_counts":
            dict(
                sorted(
                    classification_counts.items()
                )
            ),

        "safe_rows":
            len(
                safe_rows
            ),

        "internal_safe_rows":
            len(
                internal_safe_rows
            ),

        "external_safe_rows":
            len(
                external_safe_rows
            ),

        "external_distribution":
            dict(
                sorted(
                    external_distribution.items()
                )
            ),

        "this_paragraph_rows":
            len(
                this_paragraph_rows
            ),

        "this_paragraph_unmapped":
            len(
                this_paragraph_unmapped
            ),

        "paragraph_mapping_failures":
            paragraph_mapping_failures,

        "internal_safe_with_target":
            len(
                internal_safe_with_target
            ),

        "internal_safe_valid":
            len(
                internal_safe_valid
            ),

        "internal_safe_ordinal_missing":
            len(
                internal_safe_ordinal_missing
            ),

        "article_255_rows":
            article_255_rows,

        "deletion_diagnostics":
            deletion_diagnostics,

        "rows":
            rows,

        "checks":
            checks,

        "overall_green":
            overall,

        "production_code_modified":
            False,

        "network_used":
            False,
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("8. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Overall diagnostic:",
        "GREEN"
        if overall
        else "RED",
    )

    print(
        "Production code modified: False"
    )

    print(
        "Network used: False"
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
