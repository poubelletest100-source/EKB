from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03g2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "raw_formex_boundary_provenance.json"


ALPHA_GLUE_RE = re.compile(
    r"\bArticle\s*(?P<number>\d+)(?P<letters>[A-Za-z]{3,})\b",
    re.IGNORECASE,
)

NUMERIC_COMMA_GLUE_RE = re.compile(
    r"\bArticle\s*(?P<number>\d{3,}),(?P<tail>\d+)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class RawPiece:
    index: int
    role: str
    owner_tag: str
    path: str
    text: str


def local_name(node) -> str:
    if not isinstance(
        getattr(
            node,
            "tag",
            None,
        ),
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
            current = etree.QName(
                raw_name
            ).localname.upper()
        except ValueError:
            current = str(
                raw_name
            ).upper()

        if current == wanted_upper:
            return str(
                value
            )

    return ""


def normalize_article(value: str) -> str:
    text = str(
        value or ""
    ).strip().upper()

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(
            int(
                match.group(
                    "number"
                )
            )
        )
        + match.group(
            "suffix"
        )
    )


def compact(text: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(
            text or ""
        ),
    ).strip()


def lexical_normalize(text: str) -> str:
    return re.sub(
        r"[^0-9A-Za-z]+",
        "",
        str(
            text or ""
        ),
    ).casefold()


def parse_raw_tree():
    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_blank_text=False,
    )

    return etree.parse(
        str(
            CRR_XML
        ),
        parser,
    )


def raw_article_map(tree) -> dict[str, object]:
    result = {}

    for node in tree.getroot().iter():
        if local_name(
            node
        ) != "ARTICLE":
            continue

        identifier = attr(
            node,
            "IDENTIFIER",
        )

        if not identifier:
            continue

        result[
            normalize_article(
                identifier
            )
        ] = node

    return result


def parse_stage3() -> list[dict]:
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


def collect_raw_pieces(article_node) -> list[RawPiece]:
    pieces = []

    def add_piece(
        *,
        role: str,
        owner_tag: str,
        path: list[str],
        value: str,
    ) -> None:
        if not str(
            value or ""
        ).strip():
            return

        pieces.append(
            RawPiece(
                index=len(
                    pieces
                ),
                role=role,
                owner_tag=owner_tag,
                path="/".join(
                    path
                ),
                text=compact(
                    value
                ),
            )
        )

    def walk(
        node,
        path: list[str],
    ) -> None:
        node_name = local_name(
            node
        )

        current_path = (
            path
            + [
                node_name
                or type(
                    node
                ).__name__
            ]
        )

        if getattr(
            node,
            "text",
            None,
        ):
            add_piece(
                role="text",
                owner_tag=node_name,
                path=current_path,
                value=node.text,
            )

        for child in node:
            if isinstance(
                getattr(
                    child,
                    "tag",
                    None,
                ),
                str,
            ):
                walk(
                    child,
                    current_path,
                )

            if getattr(
                child,
                "tail",
                None,
            ):
                child_name = (
                    local_name(
                        child
                    )
                    or type(
                        child
                    ).__name__
                )

                add_piece(
                    role="tail",
                    owner_tag=child_name,
                    path=(
                        current_path
                        + [
                            child_name
                        ]
                    ),
                    value=child.tail,
                )

    walk(
        article_node,
        [],
    )

    return pieces


def find_boundary_windows(
    pieces: list[RawPiece],
    target_text: str,
    *,
    max_pieces: int = 10,
) -> list[dict]:
    """Find raw text-piece windows whose normalized concatenation contains target."""
    target = lexical_normalize(
        target_text
    )

    if not target:
        return []

    matches = []

    for start in range(
        len(
            pieces
        )
    ):
        combined = ""

        for end in range(
            start,
            min(
                len(
                    pieces
                ),
                start
                + max_pieces,
            ),
        ):
            combined += lexical_normalize(
                pieces[
                    end
                ].text
            )

            if target in combined:
                window = pieces[
                    start:
                    end
                    + 1
                ]

                matches.append(
                    {
                        "piece_count":
                            len(
                                window
                            ),

                        "start_index":
                            start,

                        "end_index":
                            end,

                        "pieces":
                            [
                                asdict(
                                    piece
                                )
                                for piece in window
                            ],
                    }
                )

                break

            if (
                len(
                    combined
                )
                > len(
                    target
                )
                + 180
            ):
                break

    matches.sort(
        key=lambda row: (
            row[
                "piece_count"
            ],
            row[
                "start_index"
            ],
        )
    )

    return matches


def raw_markup_contains(
    article_node,
    text: str,
) -> bool:
    markup = etree.tostring(
        article_node,
        encoding="unicode",
        with_tail=False,
    )

    return str(
        text
    ).casefold() in markup.casefold()


def raw_text_piece_contains(
    pieces: list[RawPiece],
    text: str,
) -> bool:
    wanted = compact(
        text
    ).casefold()

    return any(
        wanted
        in piece.text.casefold()
        for piece in pieces
    )


def classify_paths(
    window: dict,
) -> dict:
    tags = {
        tag
        for piece in window[
            "pieces"
        ]
        for tag in piece[
            "path"
        ].split(
            "/"
        )
        if tag
    }

    table_markers = {
        tag
        for tag in tags
        if any(
            marker
            in tag
            for marker in (
                "TABLE",
                "TBL",
                "ROW",
                "CELL",
                "COL",
            )
        )
    }

    formula_markers = {
        tag
        for tag in tags
        if any(
            marker
            in tag
            for marker in (
                "FORM",
                "MATH",
                "EQ",
            )
        )
    }

    title_markers = {
        tag
        for tag in tags
        if tag
        in {
            "TI.ART",
            "TITLE",
            "STI.ART",
        }
    }

    quote_markers = {
        tag
        for tag in tags
        if tag
        in {
            "QUOT.S",
            "QUOT.START",
            "QUOT.END",
        }
    }

    return {
        "tags":
            sorted(
                tags
            ),

        "table_markers":
            sorted(
                table_markers
            ),

        "formula_markers":
            sorted(
                formula_markers
            ),

        "title_markers":
            sorted(
                title_markers
            ),

        "quote_markers":
            sorted(
                quote_markers
            ),
    }


def main() -> int:
    print("=" * 120)
    print("P1-03G2 - RAW FORMEX BOUNDARY PROVENANCE DIAGNOSTIC")
    print("=" * 120)

    tree = parse_raw_tree()
    raw_articles = raw_article_map(
        tree
    )

    documents = parse_stage3()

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

    stage3_map = {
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
        ):
            document
        for document in articles
    }

    suspicious_rows = []

    for source_article, document in stage3_map.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        for family, regex in (
            (
                "ALPHA_GLUE",
                ALPHA_GLUE_RE,
            ),
            (
                "NUMERIC_COMMA_GLUE",
                NUMERIC_COMMA_GLUE_RE,
            ),
        ):
            for match in regex.finditer(
                text
            ):
                raw_article = raw_articles.get(
                    source_article
                )

                if raw_article is None:
                    suspicious_rows.append(
                        {
                            "family":
                                family,

                            "source_article":
                                source_article,

                            "stage3_text":
                                match.group(
                                    0
                                ),

                            "raw_article_found":
                                False,
                        }
                    )
                    continue

                pieces = collect_raw_pieces(
                    raw_article
                )

                windows = find_boundary_windows(
                    pieces,
                    match.group(
                        0
                    ),
                )

                best = (
                    windows[
                        0
                    ]
                    if windows
                    else None
                )

                suspicious_rows.append(
                    {
                        "family":
                            family,

                        "source_article":
                            source_article,

                        "stage3_text":
                            match.group(
                                0
                            ),

                        "char_start":
                            match.start(),

                        "char_end":
                            match.end(),

                        "raw_article_found":
                            True,

                        "literal_in_raw_markup":
                            raw_markup_contains(
                                raw_article,
                                match.group(
                                    0
                                ),
                            ),

                        "literal_in_single_raw_text_piece":
                            raw_text_piece_contains(
                                pieces,
                                match.group(
                                    0
                                ),
                            ),

                        "boundary_window_found":
                            best
                            is not None,

                        "boundary_piece_count":
                            (
                                best[
                                    "piece_count"
                                ]
                                if best
                                is not None
                                else None
                            ),

                        "boundary_classification":
                            (
                                classify_paths(
                                    best
                                )
                                if best
                                is not None
                                else None
                            ),

                        "boundary_window":
                            best,
                    }
                )

    alpha_rows = [
        row
        for row in suspicious_rows
        if row[
            "family"
        ]
        == "ALPHA_GLUE"
    ]

    numeric_rows = [
        row
        for row in suspicious_rows
        if row[
            "family"
        ]
        == "NUMERIC_COMMA_GLUE"
    ]

    print()
    print("=" * 120)
    print("1. CORPUS")
    print("=" * 120)

    print(
        "Raw ARTICLE IDs:",
        len(
            raw_articles
        ),
    )

    print(
        "Stage3 Articles:",
        len(
            stage3_map
        ),
    )

    print()
    print("=" * 120)
    print("2. ALPHABETIC GLUE RAW PROVENANCE")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            alpha_rows
        ),
    )

    for row in alpha_rows:
        print()
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],

                "stage3_text":
                    row[
                        "stage3_text"
                    ],

                "literal_in_raw_markup":
                    row.get(
                        "literal_in_raw_markup"
                    ),

                "literal_in_single_raw_text_piece":
                    row.get(
                        "literal_in_single_raw_text_piece"
                    ),

                "boundary_window_found":
                    row.get(
                        "boundary_window_found"
                    ),

                "boundary_piece_count":
                    row.get(
                        "boundary_piece_count"
                    ),

                "classification":
                    row.get(
                        "boundary_classification"
                    ),
            }
        )

        if row.get(
            "boundary_window"
        ):
            for piece in row[
                "boundary_window"
            ][
                "pieces"
            ]:
                print(
                    "   ",
                    piece,
                )

    print()
    print("=" * 120)
    print("3. NUMERIC/COMMA GLUE RAW PROVENANCE")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            numeric_rows
        ),
    )

    for row in numeric_rows:
        print()
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],

                "stage3_text":
                    row[
                        "stage3_text"
                    ],

                "literal_in_raw_markup":
                    row.get(
                        "literal_in_raw_markup"
                    ),

                "literal_in_single_raw_text_piece":
                    row.get(
                        "literal_in_single_raw_text_piece"
                    ),

                "boundary_window_found":
                    row.get(
                        "boundary_window_found"
                    ),

                "boundary_piece_count":
                    row.get(
                        "boundary_piece_count"
                    ),

                "classification":
                    row.get(
                        "boundary_classification"
                    ),
            }
        )

        if row.get(
            "boundary_window"
        ):
            for piece in row[
                "boundary_window"
            ][
                "pieces"
            ]:
                print(
                    "   ",
                    piece,
                )

    # Dedicated structural proof for the nested quoted Articles.
    article_520_raw = raw_articles.get(
        "520"
    )

    nested_520 = []

    if article_520_raw is not None:
        for node in article_520_raw.iterdescendants():
            if local_name(
                node
            ) != "ARTICLE":
                continue

            identifier = normalize_article(
                attr(
                    node,
                    "IDENTIFIER",
                )
            )

            if identifier not in {
                "50A",
                "50B",
                "50C",
                "50D",
            }:
                continue

            title_nodes = [
                child
                for child in node.iterdescendants()
                if local_name(
                    child
                )
                in {
                    "TI.ART",
                    "STI.ART",
                }
            ]

            nested_520.append(
                {
                    "identifier":
                        identifier,

                    "article_text_prefix":
                        compact(
                            " ".join(
                                node.itertext()
                            )
                        )[
                            :240
                        ],

                    "title_nodes":
                        [
                            {
                                "tag":
                                    local_name(
                                        title_node
                                    ),

                                "text":
                                    compact(
                                        " ".join(
                                            title_node.itertext()
                                        )
                                    ),
                            }
                            for title_node in title_nodes
                        ],
                }
            )

    print()
    print("=" * 120)
    print("4. ARTICLE 520 NESTED ARTICLE/TITLE STRUCTURE")
    print("=" * 120)

    for row in nested_520:
        print(
            row
        )

    alpha_literal_markup = [
        row
        for row in alpha_rows
        if row.get(
            "literal_in_raw_markup"
        )
    ]

    numeric_literal_markup = [
        row
        for row in numeric_rows
        if row.get(
            "literal_in_raw_markup"
        )
    ]

    alpha_boundary_found = [
        row
        for row in alpha_rows
        if row.get(
            "boundary_window_found"
        )
    ]

    numeric_boundary_found = [
        row
        for row in numeric_rows
        if row.get(
            "boundary_window_found"
        )
    ]

    multi_piece_alpha = [
        row
        for row in alpha_rows
        if (
            row.get(
                "boundary_piece_count"
            )
            or 0
        )
        >= 2
    ]

    multi_piece_numeric = [
        row
        for row in numeric_rows
        if (
            row.get(
                "boundary_piece_count"
            )
            or 0
        )
        >= 2
    ]

    nested_title_exact = (
        [
            row[
                "identifier"
            ]
            for row in nested_520
        ]
        == [
            "50A",
            "50B",
            "50C",
            "50D",
        ]
    )

    nested_have_title_nodes = all(
        row[
            "title_nodes"
        ]
        for row in nested_520
    )

    checks = {
        "raw_articles_790":
            len(
                raw_articles
            )
            == 790,

        "stage3_articles_737":
            len(
                stage3_map
            )
            == 737,

        "alpha_candidates_8":
            len(
                alpha_rows
            )
            == 8,

        "numeric_candidates_8":
            len(
                numeric_rows
            )
            == 8,

        "alpha_not_literal_raw_markup":
            not alpha_literal_markup,

        "numeric_not_literal_raw_markup":
            not numeric_literal_markup,

        "all_alpha_have_raw_boundary_evidence":
            len(
                alpha_boundary_found
            )
            == len(
                alpha_rows
            ),

        "all_numeric_have_raw_boundary_evidence":
            len(
                numeric_boundary_found
            )
            == len(
                numeric_rows
            ),

        "alpha_requires_multiple_raw_pieces":
            len(
                multi_piece_alpha
            )
            == len(
                alpha_rows
            ),

        "numeric_requires_multiple_raw_pieces":
            len(
                multi_piece_numeric
            )
            == len(
                numeric_rows
            ),

        "nested_articles_exact_50a_to_50d":
            nested_title_exact,

        "nested_articles_have_separate_title_nodes":
            nested_have_title_nodes,
    }

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "raw_articles":
            len(
                raw_articles
            ),

        "stage3_articles":
            len(
                stage3_map
            ),

        "alpha_rows":
            alpha_rows,

        "numeric_rows":
            numeric_rows,

        "nested_520":
            nested_520,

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
    print("6. RESULT")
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

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
