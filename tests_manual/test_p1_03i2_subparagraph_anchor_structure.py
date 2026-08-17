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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03i2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "subparagraph_anchor_structure_inventory.json"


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

POINT_OF_ORDINAL_RE = re.compile(
    rf"""
    point
    \s*
    \(
        (?P<point>[A-Za-z0-9ivxlcdm]+)
    \)
    \s+
    of
    \s+
    (?:
        the
        \s+
    )?
    (?P<ordinal>{ORDINAL_PATTERN})
    \s+
    subparagraph
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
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


def raw_structure_index(
    tree,
) -> dict[str, dict]:
    result = {}

    for article_node in tree.getroot().iter():
        if local_name(
            article_node
        ) != "ARTICLE":
            continue

        article_id = normalize_article(
            attr(
                article_node,
                "IDENTIFIER",
            )
        )

        if not article_id:
            continue

        direct_article_alineas = [
            child
            for child in article_node
            if local_name(
                child
            )
            == "ALINEA"
        ]

        paragraphs = {}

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

            if not label:
                continue

            alineas = [
                child
                for child in node
                if local_name(
                    child
                )
                == "ALINEA"
            ]

            paragraphs[
                label
            ] = {
                "identifier":
                    attr(
                        node,
                        "IDENTIFIER",
                    ),

                "direct_alinea_count":
                    len(
                        alineas
                    ),

                "direct_child_tags":
                    [
                        local_name(
                            child
                        )
                        for child in node
                        if isinstance(
                            getattr(
                                child,
                                "tag",
                                None,
                            ),
                            str,
                        )
                    ],
            }

        result[
            article_id
        ] = {
            "direct_article_alinea_count":
                len(
                    direct_article_alineas
                ),

            "paragraphs":
                paragraphs,
        }

    return result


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


def context(
    text: str,
    start: int,
    end: int,
    radius: int = 190,
) -> str:
    return compact(
        text[
            max(0, start - radius):
            min(len(text), end + radius)
        ]
    )


def containing_scopes(
    legal_scopes: list[dict],
    *,
    start: int,
    end: int,
) -> list[dict]:
    result = []

    for scope in legal_scopes:
        scope_start = scope.get(
            "char_start"
        )

        scope_end = scope.get(
            "char_end"
        )

        if (
            isinstance(
                scope_start,
                int,
            )
            and isinstance(
                scope_end,
                int,
            )
            and scope_start
            <= start
            and end
            <= scope_end
        ):
            result.append(
                scope
            )

    return result


def nearest_external_reference(
    text: str,
    *,
    source_article: str,
    search_start: int,
    search_end: int,
) -> dict:
    window_start = max(
        0,
        search_start,
    )

    window_end = min(
        len(text),
        search_end,
    )

    window = text[
        window_start:
        window_end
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

    occurrence = min(
        candidates,
        key=lambda item: item.char_start,
    )

    return {
        "target_celex":
            occurrence.target.celex,

        "matched_text":
            occurrence.matched_text,

        "char_start":
            window_start
            + occurrence.char_start,

        "char_end":
            window_start
            + occurrence.char_end,
    }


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


def classify_mention(
    text: str,
    match: re.Match[str],
    *,
    source_article: str,
) -> dict:
    before = text[
        max(
            0,
            match.start()
            - 160,
        ):
        match.start()
    ]

    after = text[
        match.end():
        min(
            len(text),
            match.end()
            + 240,
        )
    ]

    backward_article = BACKWARD_ARTICLE_RE.search(
        before
    )

    if backward_article is not None:
        article = normalize_article(
            backward_article.group(
                "article"
            )
        )

        paragraph = normalize_paragraph(
            backward_article.group(
                "paragraph"
            )
            or ""
        )

        external = nearest_external_reference(
            text,
            source_article=source_article,
            search_start=match.end(),
            search_end=match.end() + 150,
        )

        return {
            "classification":
                "BACKWARD_ARTICLE",

            "ordinal":
                backward_article.group(
                    "ordinal"
                ).upper(),

            "target_article":
                article,

            "target_paragraph":
                paragraph,

            "external_target_celex":
                external.get(
                    "target_celex",
                    "",
                ),
        }

    backward_paragraph = BACKWARD_PARAGRAPH_RE.search(
        before
    )

    if backward_paragraph is not None:
        return {
            "classification":
                "BACKWARD_PARAGRAPH",

            "ordinal":
                backward_paragraph.group(
                    "ordinal"
                ).upper(),

            "target_article":
                source_article,

            "target_paragraph":
                normalize_paragraph(
                    backward_paragraph.group(
                        "paragraph"
                    )
                ),

            "external_target_celex":
                "",
        }

    ordinal_match = ORDINAL_BEFORE_RE.search(
        before
    )

    if ordinal_match is None:
        deictic = DEICTIC_BEFORE_RE.search(
            before
        )

        if deictic is not None:
            return {
                "classification":
                    "DEICTIC",

                "ordinal":
                    "",

                "deictic":
                    deictic.group(
                        "deictic"
                    ).upper(),

                "target_article":
                    "",

                "target_paragraph":
                    "",

                "external_target_celex":
                    "",
            }

        return {
            "classification":
                (
                    "PLURAL_GENERIC"
                    if match.group(
                        0
                    ).casefold()
                    == "subparagraphs"
                    else "GENERIC"
                ),

            "ordinal":
                "",

            "target_article":
                "",

            "target_paragraph":
                "",

            "external_target_celex":
                "",
        }

    ordinal = ordinal_match.group(
        "ordinal"
    ).upper()

    paragraph_match = FORWARD_PARAGRAPH_RE.match(
        after
    )

    if paragraph_match is not None:
        explicit_article = paragraph_match.group(
            "article"
        )

        if explicit_article:
            target_article = normalize_article(
                explicit_article
            )

            classification = "FORWARD_PARAGRAPH_OF_ARTICLE"

        elif paragraph_match.group(
            "that_article"
        ):
            target_article = ""
            classification = "FORWARD_PARAGRAPH_OF_THAT_ARTICLE"

        else:
            target_article = source_article
            classification = (
                "FORWARD_PARAGRAPH_OF_THIS_ARTICLE"
                if paragraph_match.group(
                    "this_article"
                )
                else "FORWARD_PARAGRAPH_LOCAL"
            )

        external = nearest_external_reference(
            text,
            source_article=source_article,
            search_start=match.end()
            + paragraph_match.end(),
            search_end=match.end()
            + paragraph_match.end()
            + 150,
        )

        return {
            "classification":
                classification,

            "ordinal":
                ordinal,

            "target_article":
                target_article,

            "target_paragraph":
                normalize_paragraph(
                    paragraph_match.group(
                        "paragraph"
                    )
                ),

            "external_target_celex":
                external.get(
                    "target_celex",
                    "",
                ),
        }

    if FORWARD_THIS_PARAGRAPH_RE.match(
        after
    ):
        return {
            "classification":
                "FORWARD_THIS_PARAGRAPH",

            "ordinal":
                ordinal,

            "target_article":
                source_article,

            "target_paragraph":
                "",

            "external_target_celex":
                "",
        }

    if FORWARD_THAT_PARAGRAPH_RE.match(
        after
    ):
        return {
            "classification":
                "FORWARD_THAT_PARAGRAPH",

            "ordinal":
                ordinal,

            "target_article":
                "",

            "target_paragraph":
                "",

            "external_target_celex":
                "",
        }

    article_match = FORWARD_ARTICLE_RE.match(
        after
    )

    if article_match is not None:
        target_article = normalize_article(
            article_match.group(
                "article"
            )
        )

        target_paragraph = normalize_paragraph(
            article_match.group(
                "paragraph"
            )
            or ""
        )

        external = nearest_external_reference(
            text,
            source_article=source_article,
            search_start=match.end()
            + article_match.end(),
            search_end=match.end()
            + article_match.end()
            + 180,
        )

        return {
            "classification":
                "FORWARD_ARTICLE",

            "ordinal":
                ordinal,

            "target_article":
                target_article,

            "target_paragraph":
                target_paragraph,

            "external_target_celex":
                external.get(
                    "target_celex",
                    "",
                ),
        }

    if FORWARD_THIS_ARTICLE_RE.match(
        after
    ):
        return {
            "classification":
                "FORWARD_THIS_ARTICLE",

            "ordinal":
                ordinal,

            "target_article":
                source_article,

            "target_paragraph":
                "",

            "external_target_celex":
                "",
        }

    if FORWARD_THAT_ARTICLE_RE.match(
        after
    ):
        return {
            "classification":
                "FORWARD_THAT_ARTICLE",

            "ordinal":
                ordinal,

            "target_article":
                "",

            "target_paragraph":
                "",

            "external_target_celex":
                "",
        }

    return {
        "classification":
            "ORDINAL_UNQUALIFIED",

        "ordinal":
            ordinal,

        "target_article":
            "",

        "target_paragraph":
            "",

        "external_target_celex":
            "",
    }


def add_raw_target_validation(
    row: dict,
    raw_index: dict[str, dict],
) -> None:
    external_celex = row.get(
        "external_target_celex",
        "",
    )

    if external_celex:
        row[
            "raw_target_validation"
        ] = "EXTERNAL_ACT_NOT_IN_CURRENT_FORMEX"

        row[
            "raw_target_alinea_count"
        ] = None

        row[
            "ordinal_target_exists"
        ] = None
        return

    article = row.get(
        "target_article",
        "",
    )

    paragraph = row.get(
        "target_paragraph",
        "",
    )

    ordinal = row.get(
        "ordinal",
        "",
    )

    if not article:
        row[
            "raw_target_validation"
        ] = "TARGET_ARTICLE_UNRESOLVED"

        row[
            "raw_target_alinea_count"
        ] = None

        row[
            "ordinal_target_exists"
        ] = None
        return

    article_data = raw_index.get(
        article
    )

    if article_data is None:
        row[
            "raw_target_validation"
        ] = "TARGET_ARTICLE_NOT_FOUND"

        row[
            "raw_target_alinea_count"
        ] = None

        row[
            "ordinal_target_exists"
        ] = None
        return

    if paragraph:
        paragraph_data = article_data[
            "paragraphs"
        ].get(
            paragraph
        )

        if paragraph_data is None:
            row[
                "raw_target_validation"
            ] = "TARGET_PARAGRAPH_NOT_FOUND"

            row[
                "raw_target_alinea_count"
            ] = None

            row[
                "ordinal_target_exists"
            ] = None
            return

        count = paragraph_data[
            "direct_alinea_count"
        ]

        row[
            "raw_target_validation"
        ] = "PARAGRAPH_TARGET_FOUND"

        row[
            "raw_target_alinea_count"
        ] = count

        row[
            "ordinal_target_exists"
        ] = ordinal_exists(
            ordinal,
            count,
        )
        return

    count = article_data[
        "direct_article_alinea_count"
    ]

    row[
        "raw_target_validation"
    ] = "ARTICLE_LEVEL_TARGET_FOUND"

    row[
        "raw_target_alinea_count"
    ] = count

    row[
        "ordinal_target_exists"
    ] = ordinal_exists(
        ordinal,
        count,
    )


def main() -> int:
    print("=" * 120)
    print("P1-03I2 - SUBPARAGRAPH ANCHOR GRAMMAR + FORMEX TARGET STRUCTURE")
    print("=" * 120)

    raw_tree = parse_raw_tree()

    raw_index = raw_structure_index(
        raw_tree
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

    rows = []

    total_occurrences = 0
    status_counts = Counter()

    point_composites = []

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

        legal_scopes = document.get(
            "legal_scopes",
            [],
        )

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=source_article,
                legal_scopes=legal_scopes,
            )
        )

        total_occurrences += len(
            occurrences
        )

        status_counts.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

        for match in SUBPARAGRAPH_RE.finditer(
            text
        ):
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

                **classify_mention(
                    text,
                    match,
                    source_article=source_article,
                ),

                "inside_legal_scope":
                    bool(
                        containing_scopes(
                            legal_scopes,
                            start=match.start(),
                            end=match.end(),
                        )
                    ),

                "context":
                    context(
                        text,
                        match.start(),
                        match.end(),
                    ),
            }

            add_raw_target_validation(
                row,
                raw_index,
            )

            rows.append(
                row
            )

        for match in POINT_OF_ORDINAL_RE.finditer(
            text
        ):
            point_composites.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "point":
                        match.group(
                            "point"
                        ),

                    "ordinal":
                        match.group(
                            "ordinal"
                        ).upper(),

                    "context":
                        context(
                            text,
                            match.start(),
                            match.end(),
                        ),
                }
            )

    classification_counts = Counter(
        row[
            "classification"
        ]
        for row in rows
    )

    validation_counts = Counter(
        row[
            "raw_target_validation"
        ]
        for row in rows
    )

    explicit_anchor_rows = [
        row
        for row in rows
        if row[
            "classification"
        ]
        in {
            "BACKWARD_ARTICLE",
            "BACKWARD_PARAGRAPH",
            "FORWARD_PARAGRAPH_LOCAL",
            "FORWARD_PARAGRAPH_OF_THIS_ARTICLE",
            "FORWARD_PARAGRAPH_OF_ARTICLE",
            "FORWARD_ARTICLE",
            "FORWARD_THIS_ARTICLE",
        }
    ]

    internal_explicit_rows = [
        row
        for row in explicit_anchor_rows
        if not row[
            "external_target_celex"
        ]
        and row[
            "target_article"
        ]
    ]

    validated_internal_rows = [
        row
        for row in internal_explicit_rows
        if row[
            "raw_target_validation"
        ]
        in {
            "PARAGRAPH_TARGET_FOUND",
            "ARTICLE_LEVEL_TARGET_FOUND",
        }
    ]

    ordinal_exists_true = [
        row
        for row in validated_internal_rows
        if row[
            "ordinal_target_exists"
        ]
        is True
    ]

    ordinal_exists_false = [
        row
        for row in validated_internal_rows
        if row[
            "ordinal_target_exists"
        ]
        is False
    ]

    external_rows = [
        row
        for row in rows
        if row[
            "external_target_celex"
        ]
    ]

    unresolved_anchor_rows = [
        row
        for row in rows
        if row[
            "classification"
        ]
        in {
            "FORWARD_THIS_PARAGRAPH",
            "FORWARD_THAT_PARAGRAPH",
            "FORWARD_PARAGRAPH_OF_THAT_ARTICLE",
            "FORWARD_THAT_ARTICLE",
            "ORDINAL_UNQUALIFIED",
            "DEICTIC",
            "GENERIC",
            "PLURAL_GENERIC",
        }
    ]

    scope_rows = [
        row
        for row in rows
        if row[
            "inside_legal_scope"
        ]
    ]

    raw_paragraph_alinea_distribution = Counter()
    raw_article_alinea_distribution = Counter()

    for article_data in raw_index.values():
        raw_article_alinea_distribution[
            article_data[
                "direct_article_alinea_count"
            ]
        ] += 1

        for paragraph_data in article_data[
            "paragraphs"
        ].values():
            raw_paragraph_alinea_distribution[
                paragraph_data[
                    "direct_alinea_count"
                ]
            ] += 1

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
        "Legal-address occurrences:",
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

    print(
        "Raw ARTICLE IDs:",
        len(
            raw_index
        ),
    )

    print()
    print("=" * 120)
    print("2. FORMEX SUBPARAGRAPH STRUCTURE")
    print("=" * 120)

    print(
        "Direct ALINEA count distribution under PARAG:",
        dict(
            sorted(
                raw_paragraph_alinea_distribution.items()
            )
        ),
    )

    print(
        "Direct ALINEA count distribution under ARTICLE:",
        dict(
            sorted(
                raw_article_alinea_distribution.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. REFINED ANCHOR CLASSIFICATION")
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
        "Explicit-anchor rows:",
        len(
            explicit_anchor_rows
        ),
    )

    print(
        "Internal explicit-anchor rows:",
        len(
            internal_explicit_rows
        ),
    )

    print(
        "External-act contextual rows:",
        len(
            external_rows
        ),
    )

    print(
        "Unresolved/context-dependent rows:",
        len(
            unresolved_anchor_rows
        ),
    )

    print(
        "Mentions inside legal_scopes:",
        len(
            scope_rows
        ),
    )

    print()
    print("=" * 120)
    print("4. RAW TARGET VALIDATION")
    print("=" * 120)

    print(
        "Validation counts:",
        dict(
            sorted(
                validation_counts.items()
            )
        ),
    )

    print(
        "Internal explicit targets found in FORMEX:",
        len(
            validated_internal_rows
        ),
        "/",
        len(
            internal_explicit_rows
        ),
    )

    print(
        "Ordinal exists in target ALINEA structure:",
        len(
            ordinal_exists_true
        ),
    )

    print(
        "Ordinal exceeds current target ALINEA count:",
        len(
            ordinal_exists_false
        ),
    )

    print()
    print("=" * 120)
    print("5. REPRESENTATIVE REFINED SAMPLES")
    print("=" * 120)

    for classification in sorted(
        classification_counts
    ):
        print()
        print(
            f"[{classification}] count={classification_counts[classification]}"
        )

        samples = [
            row
            for row in rows
            if row[
                "classification"
            ]
            == classification
        ][
            :6
        ]

        for row in samples:
            print(
                {
                    "source_article":
                        row[
                            "source_article"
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

                    "raw_target_validation":
                        row[
                            "raw_target_validation"
                        ],

                    "raw_target_alinea_count":
                        row[
                            "raw_target_alinea_count"
                        ],

                    "ordinal_target_exists":
                        row[
                            "ordinal_target_exists"
                        ],

                    "inside_legal_scope":
                        row[
                            "inside_legal_scope"
                        ],

                    "context":
                        row[
                            "context"
                        ],
                }
            )

    print()
    print("=" * 120)
    print("6. ORDINAL-TARGET FAILURES / EXTERNAL EXAMPLES")
    print("=" * 120)

    print(
        "Ordinal exceeds ALINEA count samples:"
    )

    for row in ordinal_exists_false[
        :20
    ]:
        print(
            row
        )

    print()
    print(
        "External-act contextual samples:"
    )

    for row in external_rows[
        :20
    ]:
        print(
            {
                "source_article":
                    row[
                        "source_article"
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
    print("7. POINT / SUBPARAGRAPH COMPOSITES")
    print("=" * 120)

    print(
        "point (...) of ordinal subparagraph:",
        len(
            point_composites
        ),
    )

    for row in point_composites[
        :12
    ]:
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

        "raw_articles_790":
            len(
                raw_index
            )
            == 790,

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

        "raw_target_validation_partition_exact":
            sum(
                validation_counts.values()
            )
            == len(
                rows
            ),
    }

    print()
    print("=" * 120)
    print("8. ASSERTIONS")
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

        "legal_address_occurrences":
            total_occurrences,

        "status_counts":
            dict(
                sorted(
                    status_counts.items()
                )
            ),

        "raw_articles":
            len(
                raw_index
            ),

        "raw_paragraph_alinea_distribution":
            dict(
                sorted(
                    raw_paragraph_alinea_distribution.items()
                )
            ),

        "raw_article_alinea_distribution":
            dict(
                sorted(
                    raw_article_alinea_distribution.items()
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

        "validation_counts":
            dict(
                sorted(
                    validation_counts.items()
                )
            ),

        "explicit_anchor_rows":
            len(
                explicit_anchor_rows
            ),

        "internal_explicit_anchor_rows":
            len(
                internal_explicit_rows
            ),

        "validated_internal_rows":
            len(
                validated_internal_rows
            ),

        "ordinal_exists_true":
            len(
                ordinal_exists_true
            ),

        "ordinal_exists_false":
            len(
                ordinal_exists_false
            ),

        "external_rows":
            len(
                external_rows
            ),

        "unresolved_context_dependent_rows":
            len(
                unresolved_anchor_rows
            ),

        "scope_rows":
            len(
                scope_rows
            ),

        "point_composites":
            point_composites,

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
    print("9. RESULT")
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
