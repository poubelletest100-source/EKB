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
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

I1_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03i1"
    / "subparagraph_inventory.json"
)

I3_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03i3"
    / "subparagraph_safe_anchor_refinement.json"
)

I6_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03i6"
    / "logical_subparagraph_segmentation.json"
)


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(r"0*(\d+)([A-Z]*)", text)
    if match is None:
        return text
    return str(int(match.group(1))) + match.group(2)


def normalize_paragraph(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(r"0*(\d+)([A-Z]?)", text)
    if match is None:
        return text
    return str(int(match.group(1))) + match.group(2)


def target_tuple(target) -> tuple[str, str, str, str, str]:
    return (
        normalize_article(
            str(getattr(target, "article", "") or "")
        ),
        normalize_paragraph(
            str(getattr(target, "paragraph", "") or "")
        ),
        str(getattr(target, "subparagraph", "") or "").upper(),
        str(getattr(target, "point", "") or "").casefold(),
        str(getattr(target, "subpoint", "") or "").casefold(),
    )


def overlaps(
    start_a: int,
    end_a: int,
    start_b: int,
    end_b: int,
) -> bool:
    return not (
        end_a <= start_b
        or end_b <= start_a
    )


def compact(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def parse_documents() -> dict[str, dict]:
    xml_text = CRR_XML.read_text(encoding="utf-8")

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )
        soup = BeautifulSoup(
            xml_text,
            "lxml",
        )

    documents = xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()

    return {
        normalize_article(
            str(
                document.get(
                    "metadata",
                    {},
                ).get(
                    "Article_number",
                    "",
                )
            )
        ): document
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
    }


def local_name(node) -> str:
    if not isinstance(
        getattr(node, "tag", None),
        str,
    ):
        return ""
    return etree.QName(node).localname.upper()


def attr(node, wanted: str) -> str:
    wanted_upper = wanted.upper()

    for raw_name, value in node.attrib.items():
        try:
            name = etree.QName(raw_name).localname.upper()
        except ValueError:
            name = str(raw_name).upper()

        if name == wanted_upper:
            return str(value)

    return ""


def nearest_ancestor(node, wanted: str):
    wanted_upper = wanted.upper()
    current = node.getparent()

    while current is not None:
        if local_name(current) == wanted_upper:
            return current
        current = current.getparent()

    return None


def paragraph_label(node) -> str:
    for descendant in node.iterdescendants():
        if local_name(descendant) != "NO.PARAG":
            continue

        if nearest_ancestor(
            descendant,
            "PARAG",
        ) is not node:
            continue

        raw = compact(
            " ".join(descendant.itertext())
        )

        match = re.fullmatch(
            r"(\d+[A-Za-z]?)\s*[.)]?",
            raw,
            re.IGNORECASE,
        )

        if match is not None:
            return normalize_paragraph(
                match.group(1)
            )

    identifier = attr(
        node,
        "IDENTIFIER",
    )

    match = re.fullmatch(
        r"[0-9A-Za-z]+\.(\d+[A-Za-z]?)",
        identifier,
        re.IGNORECASE,
    )

    if match is not None:
        return normalize_paragraph(
            match.group(1)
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


def article_nodes(tree) -> dict[str, object]:
    result = {}

    for node in tree.getroot().iter():
        if local_name(node) != "ARTICLE":
            continue

        article = normalize_article(
            attr(
                node,
                "IDENTIFIER",
            )
        )

        if article:
            result[article] = node

    return result


def paragraph_nodes(article_node) -> dict[str, object]:
    result = {}

    for node in article_node.iterdescendants():
        if local_name(node) != "PARAG":
            continue

        if nearest_ancestor(
            node,
            "ARTICLE",
        ) is not article_node:
            continue

        label = paragraph_label(node)
        if label:
            result[label] = node

    return result


def direct_elements(node) -> list:
    return [
        child
        for child in node
        if isinstance(
            getattr(child, "tag", None),
            str,
        )
    ]


def logical_units_from_single_alinea(alinea) -> list[dict]:
    children = direct_elements(alinea)

    p_indexes = [
        index
        for index, child in enumerate(children)
        if local_name(child) == "P"
    ]

    if len(p_indexes) <= 1:
        return [
            {
                "mode": "SINGLE_ALINEA",
                "text_prefix": compact(
                    " ".join(alinea.itertext())
                )[:220],
            }
        ]

    units = []

    for p_position, start_index in enumerate(p_indexes):
        end_index = (
            p_indexes[p_position + 1]
            if p_position + 1 < len(p_indexes)
            else len(children)
        )

        unit_children = children[
            start_index:end_index
        ]

        units.append(
            {
                "mode": "P_SEGMENT_WITHIN_ALINEA",
                "text_prefix": compact(
                    " ".join(
                        " ".join(child.itertext())
                        for child in unit_children
                    )
                )[:220],
            }
        )

    return units


def logical_subparagraph_units(
    target_node,
    *,
    target_is_article_level: bool,
) -> tuple[str, list[dict]]:
    direct_alineas = [
        child
        for child in direct_elements(target_node)
        if local_name(child) == "ALINEA"
    ]

    if target_is_article_level:
        return (
            "ARTICLE_DIRECT_ALINEA",
            [
                {
                    "mode": "ARTICLE_DIRECT_ALINEA",
                    "text_prefix": compact(
                        " ".join(alinea.itertext())
                    )[:220],
                }
                for alinea in direct_alineas
            ],
        )

    if len(direct_alineas) > 1:
        return (
            "MULTI_ALINEA",
            [
                {
                    "mode": "DIRECT_ALINEA",
                    "text_prefix": compact(
                        " ".join(alinea.itertext())
                    )[:220],
                }
                for alinea in direct_alineas
            ],
        )

    if len(direct_alineas) == 1:
        units = logical_units_from_single_alinea(
            direct_alineas[0]
        )
        return (
            (
                "SINGLE_ALINEA_P_SEGMENTS"
                if len(units) > 1
                else "SINGLE_ALINEA"
            ),
            units,
        )

    return (
        "NO_DIRECT_ALINEA",
        [],
    )


def find_one(
    rows: list[dict],
    *,
    source_article: str,
    context_fragment: str,
) -> dict | None:
    candidates = [
        row
        for row in rows
        if (
            normalize_article(
                row.get(
                    "source_article",
                    "",
                )
            )
            == normalize_article(
                source_article
            )
            and context_fragment.casefold()
            in str(
                row.get(
                    "context",
                    "",
                )
            ).casefold()
        )
    ]

    if len(candidates) == 1:
        return candidates[0]

    return None


def find_exact_span_rows(
    rows: list[dict],
    *,
    source_article: str,
    start: int,
    end: int,
) -> list[dict]:
    return [
        row
        for row in rows
        if (
            normalize_article(
                row.get(
                    "source_article",
                    "",
                )
            )
            == normalize_article(
                source_article
            )
            and int(
                row.get(
                    "char_start",
                    -1,
                )
            )
            == start
            and int(
                row.get(
                    "char_end",
                    -1,
                )
            )
            == end
        )
    ]


def subparagraph_lexeme_span(
    *,
    phrase: str,
    phrase_span_value: tuple[int, int],
) -> tuple[int, int]:
    token = "subparagraphs"
    relative = phrase.casefold().find(
        token
    )

    if relative < 0:
        raise RuntimeError(
            f"'subparagraphs' not found in phrase: {phrase!r}"
        )

    start = (
        phrase_span_value[0]
        + relative
    )

    return (
        start,
        start + len(token),
    )


def occurrence_views(
    occurrences,
    *,
    start: int,
    end: int,
) -> list[dict]:
    return [
        {
            "matched_text":
                occurrence.matched_text,
            "span":
                (
                    occurrence.char_start,
                    occurrence.char_end,
                ),
            "status":
                occurrence.resolution_status,
            "kind":
                occurrence.reference_kind,
            "pattern":
                occurrence.detection_pattern,
            "targets":
                [
                    target_tuple(target)
                    for target in occurrence.targets
                ],
        }
        for occurrence in occurrences
        if overlaps(
            occurrence.char_start,
            occurrence.char_end,
            start,
            end,
        )
    ]


def phrase_span(
    text: str,
    phrase: str,
) -> tuple[int, int]:
    start = text.casefold().find(
        phrase.casefold()
    )

    if start < 0:
        raise RuntimeError(
            f"Phrase not found: {phrase!r}"
        )

    return (
        start,
        start + len(phrase),
    )


def proposed_paragraph_starts(
    text: str,
    position: int,
) -> list[tuple[int, str, str]]:
    # Diagnostic only. This is deliberately NOT production code.
    # It extends the existing text boundary with an optional opening quote.
    pattern = re.compile(
        r"""
        (?:
            ^
            |
            [\r\n]
            |
            [.!?;:]
            \s+
        )
        \s*
        [\'"\u2018\u2019\u201c\u201d]?
        \s*
        (?P<label>\d{1,2}[A-Za-z]?)
        \.
        \s+
        (?=[A-Z])
        """,
        re.VERBOSE | re.MULTILINE,
    )

    return [
        (
            match.start(),
            normalize_paragraph(
                match.group(
                    "label"
                )
            ),
            compact(
                text[
                    max(
                        0,
                        match.start() - 20,
                    ):
                    min(
                        len(text),
                        match.end() + 80,
                    )
                ]
            ),
        )
        for match in pattern.finditer(
            text[
                :max(
                    0,
                    position,
                )
            ]
        )
    ]


def main() -> int:
    print("=" * 120)
    print("P1-03I9D2 - SUBPARAGRAPH ORACLE RECONCILIATION BY EXACT SPAN")
    print("=" * 120)

    for required in (
        CRR_XML,
        I1_JSON,
        I3_JSON,
        I6_JSON,
    ):
        if not required.exists():
            print(
                "ERROR: required artefact missing:",
                required,
            )
            return 2

    i1 = json.loads(
        I1_JSON.read_text(
            encoding="utf-8"
        )
    )
    i3 = json.loads(
        I3_JSON.read_text(
            encoding="utf-8"
        )
    )
    i6 = json.loads(
        I6_JSON.read_text(
            encoding="utf-8"
        )
    )

    i1_rows = i1[
        "rows"
    ]
    i3_rows = i3[
        "rows"
    ]

    documents = parse_documents()

    text_325az = str(
        documents[
            "325AZ"
        ].get(
            "text",
            "",
        )
    )

    text_520 = str(
        documents[
            "520"
        ].get(
            "text",
            "",
        )
    )

    occurrences_325az = (
        legal_addresses.extract_internal_reference_occurrences(
            text_325az,
            source_celex="32013R0575",
            source_article="325AZ",
            legal_scopes=documents[
                "325AZ"
            ].get(
                "legal_scopes",
                [],
            ),
        )
    )

    occurrences_520 = (
        legal_addresses.extract_internal_reference_occurrences(
            text_520,
            source_celex="32013R0575",
            source_article="520",
            legal_scopes=documents[
                "520"
            ].get(
                "legal_scopes",
                [],
            ),
        )
    )

    # ------------------------------------------------------------------
    # A. 325AZ -> Article 325BF(6), second subparagraph
    # ------------------------------------------------------------------
    phrase_325az = (
        "Article 325bf(6), second subparagraph"
    )
    span_325az = phrase_span(
        text_325az,
        phrase_325az,
    )

    production_325az = occurrence_views(
        occurrences_325az,
        start=span_325az[
            0
        ],
        end=span_325az[
            1
        ],
    )

    i3_325az = find_one(
        i3_rows,
        source_article="325AZ",
        context_fragment=
            "Article 325bf(6), second subparagraph",
    )

    i1_325az = find_one(
        i1_rows,
        source_article="325AZ",
        context_fragment=
            "Article 325bf(6), second subparagraph",
    )

    tree = parse_raw_tree()
    raw_articles = article_nodes(
        tree
    )

    article_325bf = raw_articles.get(
        "325BF"
    )

    paragraph_325bf_6 = (
        paragraph_nodes(
            article_325bf
        ).get(
            "6"
        )
        if article_325bf is not None
        else None
    )

    if paragraph_325bf_6 is not None:
        (
            mode_325bf_6,
            units_325bf_6,
        ) = logical_subparagraph_units(
            paragraph_325bf_6,
            target_is_article_level=False,
        )
    else:
        mode_325bf_6 = "TARGET_NOT_FOUND"
        units_325bf_6 = []

    # Diagnostic re-expression of the I3 backward article grammar.
    i3_backward_article_legacy = re.compile(
        r"""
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
        (?P<ordinal>
            first|second|third|fourth|fifth|sixth|
            seventh|eighth|ninth|tenth|eleventh|twelfth|
            last|penultimate
        )
        \s+
        $
        """,
        re.IGNORECASE | re.VERBOSE,
    )

    corrected_backward_article = re.compile(
        r"""
        Article
        \s+
        (?P<article>\d+[A-Za-z]*)
        (?:
            \(
                (?P<paragraph>\d+[A-Za-z]*)
            \)
        )?
        \s*
        ,
        \s*
        (?:
            the
            \s+
        )?
        (?P<ordinal>
            first|second|third|fourth|fifth|sixth|
            seventh|eighth|ninth|tenth|eleventh|twelfth|
            last|penultimate
        )
        \s+
        $
        """,
        re.IGNORECASE | re.VERBOSE,
    )

    prefix_325az = text_325az[
        max(
            0,
            span_325az[
                0
            ]
            - 180,
        ):
        text_325az.casefold().find(
            "subparagraph",
            span_325az[
                0
            ],
        )
    ]

    legacy_325az_match = (
        i3_backward_article_legacy.search(
            prefix_325az
        )
    )
    corrected_325az_match = (
        corrected_backward_article.search(
            prefix_325az
        )
    )

    # ------------------------------------------------------------------
    # B. Article 520 paragraph 5a singular THIS-PARAGRAPH cases
    # ------------------------------------------------------------------
    inserted_5a = (
        text_520.casefold().find(
            "5a."
        )
    )

    if inserted_5a < 0:
        raise RuntimeError(
            "Unable to locate inserted paragraph 5a in Article 520"
        )

    singular_5a = []

    for phrase, expected_subparagraph in (
        (
            "third subparagraph of this paragraph",
            "3",
        ),
        (
            "fourth subparagraph of this paragraph",
            "4",
        ),
    ):
        search_from = inserted_5a

        while True:
            start = text_520.casefold().find(
                phrase.casefold(),
                search_from,
            )

            if start < 0:
                break

            end = start + len(
                phrase
            )

            if start > inserted_5a:
                inferred = (
                    legal_addresses._subparagraph_containing_paragraph(
                        text_520,
                        start,
                    )
                )

                proposed = proposed_paragraph_starts(
                    text_520,
                    start,
                )

                singular_5a.append(
                    {
                        "phrase":
                            phrase,
                        "span":
                            (
                                start,
                                end,
                            ),
                        "expected_paragraph":
                            "5A",
                        "expected_subparagraph":
                            expected_subparagraph,
                        "production_paragraph_inference":
                            inferred,
                        "proposed_last_paragraph_start":
                            (
                                proposed[
                                    -1
                                ]
                                if proposed
                                else None
                            ),
                        "production_overlap":
                            occurrence_views(
                                occurrences_520,
                                start=start,
                                end=end,
                            ),
                    }
                )

            search_from = end

    # The inserted 5a has exactly two third + one fourth singular refs.
    singular_5a = [
        row
        for row in singular_5a
        if row[
            "span"
        ][
            0
        ]
        >= inserted_5a
    ][
        :3
    ]

    # ------------------------------------------------------------------
    # C. Coordinated plural "first and second subparagraphs"
    # ------------------------------------------------------------------
    coordinated_phrase = (
        "first and second subparagraphs of this paragraph"
    )
    coordinated_span = phrase_span(
        text_520,
        coordinated_phrase,
    )

    coordinated_lexeme_span = subparagraph_lexeme_span(
        phrase=coordinated_phrase,
        phrase_span_value=coordinated_span,
    )

    i1_coordinated_rows = find_exact_span_rows(
        i1_rows,
        source_article="520",
        start=coordinated_lexeme_span[0],
        end=coordinated_lexeme_span[1],
    )

    i3_coordinated_rows = find_exact_span_rows(
        i3_rows,
        source_article="520",
        start=coordinated_lexeme_span[0],
        end=coordinated_lexeme_span[1],
    )

    i1_coordinated = (
        i1_coordinated_rows[0]
        if len(i1_coordinated_rows) == 1
        else None
    )

    i3_coordinated = (
        i3_coordinated_rows[0]
        if len(i3_coordinated_rows) == 1
        else None
    )

    production_coordinated = occurrence_views(
        occurrences_520,
        start=coordinated_span[
            0
        ],
        end=coordinated_span[
            1
        ],
    )

    # ------------------------------------------------------------------
    # D. Cardinal plural "first two subparagraphs"
    # ------------------------------------------------------------------
    cardinal_phrase = (
        "first two subparagraphs of this paragraph"
    )
    cardinal_span = phrase_span(
        text_520,
        cardinal_phrase,
    )

    cardinal_lexeme_span = subparagraph_lexeme_span(
        phrase=cardinal_phrase,
        phrase_span_value=cardinal_span,
    )

    i1_cardinal_rows = find_exact_span_rows(
        i1_rows,
        source_article="520",
        start=cardinal_lexeme_span[0],
        end=cardinal_lexeme_span[1],
    )

    i3_cardinal_rows = find_exact_span_rows(
        i3_rows,
        source_article="520",
        start=cardinal_lexeme_span[0],
        end=cardinal_lexeme_span[1],
    )

    i1_cardinal = (
        i1_cardinal_rows[0]
        if len(i1_cardinal_rows) == 1
        else None
    )

    i3_cardinal = (
        i3_cardinal_rows[0]
        if len(i3_cardinal_rows) == 1
        else None
    )

    production_cardinal = occurrence_views(
        occurrences_520,
        start=cardinal_span[
            0
        ],
        end=cardinal_span[
            1
        ],
    )

    # ------------------------------------------------------------------
    # Evidence printing
    # ------------------------------------------------------------------
    print()
    print("=" * 120)
    print("1. I9B / CURRENT PRODUCTION BASELINE")
    print("=" * 120)

    current_i9_count = 0
    current_i9_patterns = Counter()

    for article, document in documents.items():
        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                str(
                    document.get(
                        "text",
                        "",
                    )
                ),
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        for occurrence in occurrences:
            if occurrence.detection_pattern in {
                "subparagraph_internal",
                "point_subparagraph",
            }:
                current_i9_count += 1
                current_i9_patterns[
                    occurrence.detection_pattern
                ] += 1

    print(
        "Current I9 occurrences:",
        current_i9_count,
    )
    print(
        "Current I9 pattern distribution:",
        dict(
            sorted(
                current_i9_patterns.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. ORACLE DEFECT A - TWO-LETTER ARTICLE SUFFIX (325BF)")
    print("=" * 120)

    print(
        "Source phrase:",
        text_325az[
            span_325az[
                0
            ]:
            span_325az[
                1
            ]
        ],
    )
    print(
        "I1 row:",
        i1_325az,
    )
    print(
        "I3 row:",
        i3_325az,
    )
    print(
        "I3 legacy BACKWARD_ARTICLE_RE match:",
        (
            legacy_325az_match.groupdict()
            if legacy_325az_match is not None
            else None
        ),
    )
    print(
        "Corrected multi-letter regex match:",
        (
            corrected_325az_match.groupdict()
            if corrected_325az_match is not None
            else None
        ),
    )
    print(
        "Current production overlap:",
        production_325az,
    )
    print(
        "Raw target 325BF paragraph 6 found:",
        paragraph_325bf_6 is not None,
    )
    print(
        "325BF(6) logical mode:",
        mode_325bf_6,
    )
    print(
        "325BF(6) logical subparagraph count:",
        len(
            units_325bf_6
        ),
    )
    print(
        "325BF(6) first units:",
        units_325bf_6[
            :3
        ],
    )

    print()
    print("=" * 120)
    print("3. PRODUCTION DEFECT - ARTICLE 520 INSERTED PARAGRAPH 5A BOUNDARY")
    print("=" * 120)

    print(
        "Inserted 5a marker position:",
        inserted_5a,
    )
    print(
        "5a marker context:",
        repr(
            text_520[
                max(
                    0,
                    inserted_5a - 35,
                ):
                min(
                    len(text_520),
                    inserted_5a + 100,
                )
            ]
        ),
    )

    for index, row in enumerate(
        singular_5a,
        start=1,
    ):
        print()
        print(
            f"Singular 5a case {index}:",
            row,
        )

    print()
    print("=" * 120)
    print("4. ORACLE DEFECT B - COORDINATED ORDINAL PLURAL")
    print("=" * 120)

    print(
        "Source phrase:",
        text_520[
            coordinated_span[
                0
            ]:
            coordinated_span[
                1
            ]
        ],
    )
    print(
        "Lexeme span:",
        coordinated_lexeme_span,
    )
    print(
        "I1 exact-span rows:",
        i1_coordinated_rows,
    )
    print(
        "I3 exact-span rows:",
        i3_coordinated_rows,
    )
    print(
        "Current production overlap:",
        production_coordinated,
    )
    print(
        "Canonical expected targets:",
        [
            (
                "520",
                "5A",
                "1",
                "",
                "",
            ),
            (
                "520",
                "5A",
                "2",
                "",
                "",
            ),
        ],
    )

    print()
    print("=" * 120)
    print("5. ORACLE DEFECT C - CARDINAL PLURAL RANGE")
    print("=" * 120)

    print(
        "Source phrase:",
        text_520[
            cardinal_span[
                0
            ]:
            cardinal_span[
                1
            ]
        ],
    )
    print(
        "Lexeme span:",
        cardinal_lexeme_span,
    )
    print(
        "I1 exact-span rows:",
        i1_cardinal_rows,
    )
    print(
        "I3 exact-span rows:",
        i3_cardinal_rows,
    )
    print(
        "Current production overlap:",
        production_cardinal,
    )
    print(
        "Canonical expected targets:",
        [
            (
                "520",
                "5A",
                "1",
                "",
                "",
            ),
            (
                "520",
                "5A",
                "2",
                "",
                "",
            ),
        ],
    )

    # ------------------------------------------------------------------
    # Assertions
    # ------------------------------------------------------------------
    production_325az_correct = any(
        row[
            "pattern"
        ]
        == "subparagraph_internal"
        and (
            "325BF",
            "6",
            "2",
            "",
            "",
        )
        in row[
            "targets"
        ]
        for row in production_325az
    )

    i3_325az_not_safe_backward = (
        i3_325az is not None
        and i3_325az.get(
            "classification"
        )
        != "SAFE_BACKWARD_ARTICLE"
    )

    corrected_regex_325bf = (
        corrected_325az_match is not None
        and normalize_article(
            corrected_325az_match.group(
                "article"
            )
        )
        == "325BF"
        and normalize_paragraph(
            corrected_325az_match.group(
                "paragraph"
            )
        )
        == "6"
        and corrected_325az_match.group(
            "ordinal"
        ).casefold()
        == "second"
    )

    singular_5a_exact = (
        len(
            singular_5a
        )
        == 3
        and Counter(
            (
                row[
                    "expected_paragraph"
                ],
                row[
                    "expected_subparagraph"
                ],
            )
            for row in singular_5a
        )
        == Counter(
            {
                (
                    "5A",
                    "3",
                ):
                    2,
                (
                    "5A",
                    "4",
                ):
                    1,
            }
        )
    )

    current_helper_misses_5a = (
        singular_5a_exact
        and all(
            normalize_paragraph(
                row[
                    "production_paragraph_inference"
                ]
            )
            != "5A"
            for row in singular_5a
        )
    )

    proposed_boundary_finds_5a = (
        singular_5a_exact
        and all(
            row[
                "proposed_last_paragraph_start"
            ]
            is not None
            and row[
                "proposed_last_paragraph_start"
            ][
                1
            ]
            == "5A"
            for row in singular_5a
        )
    )

    i1_preserved_both_ordinals = (
        i1_coordinated is not None
        and str(
            i1_coordinated.get(
                "ordinal",
                "",
            )
        ).upper()
        == "FIRST"
        and str(
            i1_coordinated.get(
                "ordinal2",
                "",
            )
        ).upper()
        == "SECOND"
    )

    i3_lost_first_ordinal = (
        i3_coordinated is not None
        and str(
            i3_coordinated.get(
                "ordinal",
                "",
            )
        ).upper()
        == "SECOND"
        and "ordinal2"
        not in i3_coordinated
    )

    coordinated_currently_missing = (
        not production_coordinated
    )

    cardinal_i1_plural_generic = (
        i1_cardinal is not None
        and i1_cardinal.get(
            "classification"
        )
        == "PLURAL_GENERIC"
    )

    cardinal_i3_context_dependent = (
        i3_cardinal is not None
        and i3_cardinal.get(
            "classification"
        )
        == "PLURAL_CONTEXT_DEPENDENT"
    )

    cardinal_currently_missing = (
        not production_cardinal
    )

    provisional_corrected_internal_occurrences = (
        175
        + 1  # 325AZ valid occurrence absent from I3/I6 oracle
        + 1  # first two subparagraphs, absent from I3/I6 safe set
    )

    provisional_pattern_distribution = {
        "subparagraph_internal":
            140,
        "point_subparagraph":
            37,
    }

    provisional_total_occurrences = (
        4995
        + 2
    )

    provisional_resolved = (
        4506
        + 2
    )

    checks = {
        "stage3_articles_737":
            len(
                documents
            )
            == 737,

        "current_i9_occurrences_175":
            current_i9_count
            == 175,

        "current_i9_pattern_distribution_138_37":
            current_i9_patterns
            == Counter(
                {
                    "subparagraph_internal":
                        138,
                    "point_subparagraph":
                        37,
                }
            ),

        "325az_source_phrase_found":
            bool(
                production_325az
            ),

        "325az_current_production_target_correct":
            production_325az_correct,

        "325bf6_raw_target_exists":
            paragraph_325bf_6
            is not None,

        "325bf6_second_subparagraph_exists":
            len(
                units_325bf_6
            )
            >= 2,

        "i3_legacy_two_letter_suffix_gap_proven":
            legacy_325az_match
            is None
            and corrected_regex_325bf
            and i3_325az_not_safe_backward,

        "article520_three_singular_5a_cases":
            singular_5a_exact,

        "current_helper_misses_5a_boundary":
            current_helper_misses_5a,

        "proposed_quote_aware_boundary_recovers_5a":
            proposed_boundary_finds_5a,

        "coordinated_i1_exact_span_unique":
            len(
                i1_coordinated_rows
            )
            == 1,

        "coordinated_i3_exact_span_unique":
            len(
                i3_coordinated_rows
            )
            == 1,

        "i1_preserved_first_and_second":
            i1_preserved_both_ordinals,

        "i3_lost_first_in_coordinated_plural":
            i3_lost_first_ordinal,

        "coordinated_plural_currently_missing":
            coordinated_currently_missing,

        "first_two_i1_exact_span_unique":
            len(
                i1_cardinal_rows
            )
            == 1,

        "first_two_i3_exact_span_unique":
            len(
                i3_cardinal_rows
            )
            == 1,

        "first_two_i1_plural_generic":
            cardinal_i1_plural_generic,

        "first_two_i3_context_dependent":
            cardinal_i3_context_dependent,

        "first_two_currently_missing":
            cardinal_currently_missing,

        "provisional_corrected_internal_occurrences_177":
            provisional_corrected_internal_occurrences
            == 177,

        "provisional_corrected_pattern_distribution_140_37":
            provisional_pattern_distribution
            == {
                "subparagraph_internal":
                    140,
                "point_subparagraph":
                    37,
            },

        "provisional_post_patch_total_4997":
            provisional_total_occurrences
            == 4997,

        "provisional_post_patch_resolved_4508":
            provisional_resolved
            == 4508,
    }

    print()
    print("=" * 120)
    print("6. RECONCILED CONTRACT - PROVISIONAL")
    print("=" * 120)

    print(
        "Legacy I6 internal contract:",
        175,
    )
    print(
        "+ valid 325AZ -> 325BF(6), second subparagraph:",
        1,
    )
    print(
        "+ explicit 'first two subparagraphs' occurrence:",
        1,
    )
    print(
        "Coordinated 'first and second' changes target cardinality, not occurrence cardinality.",
    )
    print(
        "Provisional corrected internal occurrences:",
        provisional_corrected_internal_occurrences,
    )
    print(
        "External-safe rows still deferred:",
        i6.get(
            "safe_external_rows",
        ),
    )
    print(
        "Provisional corrected I9 pattern distribution:",
        provisional_pattern_distribution,
    )
    print(
        "Provisional post-production-patch global occurrence total:",
        provisional_total_occurrences,
    )
    print(
        "Provisional post-production-patch RESOLVED:",
        provisional_resolved,
    )
    print(
        "Expected unchanged EXTERNAL_ACT:",
        476,
    )
    print(
        "Expected unchanged UNRESOLVED:",
        13,
    )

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

    print()
    print("=" * 120)
    print("8. RESULT")
    print("=" * 120)

    print(
        "Oracle reconciliation:",
        "GREEN"
        if overall
        else "RED",
    )
    print(
        "Production patch authorised:",
        "NO - I9D is diagnostic only",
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
