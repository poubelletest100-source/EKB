from __future__ import annotations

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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03h2c"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "paragraph_exception_context_diagnostic.json"


TARGET_ARTICLES = {
    "114",
    "473A",
    "491",
}


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group("number")))
        + match.group("suffix")
    )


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
        if local_name(current) == wanted_upper:
            return current

        current = current.getparent()

    return None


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


def raw_article_nodes(tree) -> dict[str, object]:
    result = {}

    for node in tree.getroot().iter():
        if local_name(node) != "ARTICLE":
            continue

        identifier = attr(
            node,
            "IDENTIFIER",
        )

        if not identifier:
            continue

        article = normalize_article(
            identifier
        )

        if article in TARGET_ARTICLES:
            result[article] = node

    return result


def raw_direct_paragraph_records(
    article_node,
) -> list[dict]:
    records = []

    for node in article_node.iterdescendants():
        if local_name(node) != "PARAG":
            continue

        if nearest_ancestor(
            node,
            "ARTICLE",
        ) is not article_node:
            continue

        no_parag = ""

        for descendant in node.iterdescendants():
            if local_name(descendant) != "NO.PARAG":
                continue

            if nearest_ancestor(
                descendant,
                "PARAG",
            ) is not node:
                continue

            no_parag = " ".join(
                descendant.itertext()
            ).strip()
            break

        records.append(
            {
                "identifier":
                    attr(
                        node,
                        "IDENTIFIER",
                    ),

                "no_parag":
                    no_parag,

                "text_prefix":
                    re.sub(
                        r"\s+",
                        " ",
                        " ".join(
                            node.itertext()
                        ),
                    ).strip()[:260],
            }
        )

    return records


def processing_instructions(
    article_node,
) -> list[dict]:
    rows = []

    for node in article_node.iter():
        # lxml processing instructions are not normal element tags.
        if isinstance(
            node,
            etree._ProcessingInstruction,
        ):
            rows.append(
                {
                    "target":
                        str(
                            node.target or ""
                        ),

                    "text":
                        str(
                            node.text or ""
                        ),

                    "parent_tag":
                        local_name(
                            node.getparent()
                        )
                        if node.getparent() is not None
                        else "",
                }
            )

    return rows


def parse_documents() -> dict[str, dict]:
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
        ):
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
        and normalize_article(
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
        in TARGET_ARTICLES
    }


def compact(text: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(text or ""),
    ).strip()


def find_context(
    text: str,
    needle: str,
    radius: int = 240,
) -> dict:
    position = text.casefold().find(
        needle.casefold()
    )

    if position < 0:
        return {
            "found":
                False,
        }

    end = position + len(needle)

    return {
        "found":
            True,

        "char_start":
            position,

        "char_end":
            end,

        "context":
            compact(
                text[
                    max(
                        0,
                        position - radius,
                    ):
                    min(
                        len(text),
                        end + radius,
                    )
                ]
            ),
    }


def article_114_diagnostic(
    raw_node,
    stage3_document,
) -> dict:
    records = raw_direct_paragraph_records(
        raw_node
    )

    pis = processing_instructions(
        raw_node
    )

    deletion_like = [
        row
        for row in pis
        if "DELET" in (
            row["target"]
            + " "
            + row["text"]
        ).upper()
    ]

    raw_markup = etree.tostring(
        raw_node,
        encoding="unicode",
        with_tail=False,
    )

    return {
        "direct_paragraph_records":
            records,

        "direct_paragraph_labels":
            [
                record["no_parag"]
                for record in records
                if record["no_parag"]
            ],

        "raw_contains_identifier_114_005":
            bool(
                re.search(
                    r'IDENTIFIER\s*=\s*["\']0*114\.0*5[A-Za-z]?["\']',
                    raw_markup,
                    re.IGNORECASE,
                )
            ),

        "raw_contains_no_parag_5":
            bool(
                re.search(
                    r"<NO\.PARAG>\s*5[.)]?\s*</NO\.PARAG>",
                    raw_markup,
                    re.IGNORECASE,
                )
            ),

        "processing_instruction_count":
            len(pis),

        "deletion_like_processing_instructions":
            deletion_like,

        "all_processing_instructions":
            pis,

        "stage3_reference":
            find_context(
                str(
                    stage3_document.get(
                        "text",
                        "",
                    )
                ),
                "paragraphs 2 to 7",
            ),
    }


def article_473a_diagnostic(
    raw_node,
    stage3_document,
) -> dict:
    text = str(
        stage3_document.get(
            "text",
            "",
        )
    )

    row = find_context(
        text,
        "paragraphs 63, 64, 65, 67, 68 and 70",
        radius=320,
    )

    context_text = row.get(
        "context",
        "",
    )

    return {
        "reference":
            row,

        "context_mentions_ias_39":
            "IAS 39" in context_text,

        "context_mentions_regulation_1126_2008":
            bool(
                re.search(
                    r"Regulation\s*\(EC\)\s*No\s*1126/2008",
                    context_text,
                    re.IGNORECASE,
                )
            ),

        "context_contains_of_ias_39":
            bool(
                re.search(
                    r"paragraphs\s+63,\s*64,\s*65,\s*67,\s*68\s+and\s+70\s+of\s+IAS\s+39",
                    context_text,
                    re.IGNORECASE,
                )
            ),

        "raw_direct_paragraph_records":
            raw_direct_paragraph_records(
                raw_node
            ),
    }


def article_491_diagnostic(
    raw_node,
    stage3_document,
) -> dict:
    text = str(
        stage3_document.get(
            "text",
            "",
        )
    )

    row = find_context(
        text,
        "paragraphs 3 and 5",
        radius=300,
    )

    context_text = row.get(
        "context",
        "",
    )

    return {
        "reference":
            row,

        "context_mentions_articles_489_490":
            bool(
                re.search(
                    r"Articles\s+489\s+and\s+490",
                    context_text,
                    re.IGNORECASE,
                )
            ),

        "context_contains_of_those_articles":
            bool(
                re.search(
                    r"paragraphs\s+3\s+and\s+5\s+of\s+those\s+Articles",
                    context_text,
                    re.IGNORECASE,
                )
            ),

        "raw_direct_paragraph_records":
            raw_direct_paragraph_records(
                raw_node
            ),
    }


def main() -> int:
    print("=" * 120)
    print("P1-03H2C - THREE PARAGRAPH-ORACLE EXCEPTIONS - CONTEXT DIAGNOSTIC")
    print("=" * 120)

    tree = parse_raw_tree()
    raw_nodes = raw_article_nodes(
        tree
    )

    stage3 = parse_documents()

    missing_raw_nodes = sorted(
        TARGET_ARTICLES
        - set(raw_nodes)
    )

    missing_stage3 = sorted(
        TARGET_ARTICLES
        - set(stage3)
    )

    result_114 = article_114_diagnostic(
        raw_nodes["114"],
        stage3["114"],
    )

    result_473a = article_473a_diagnostic(
        raw_nodes["473A"],
        stage3["473A"],
    )

    result_491 = article_491_diagnostic(
        raw_nodes["491"],
        stage3["491"],
    )

    print()
    print("=" * 120)
    print("1. ARTICLE 114")
    print("=" * 120)

    print(
        "Direct paragraph labels:",
        result_114[
            "direct_paragraph_labels"
        ],
    )

    print(
        "Raw contains PARAG identifier 114.005:",
        result_114[
            "raw_contains_identifier_114_005"
        ],
    )

    print(
        "Raw contains NO.PARAG 5:",
        result_114[
            "raw_contains_no_parag_5"
        ],
    )

    print(
        "Processing instructions:",
        result_114[
            "processing_instruction_count"
        ],
    )

    print(
        "Deletion-like processing instructions:",
        result_114[
            "deletion_like_processing_instructions"
        ],
    )

    print(
        "Stage3 reference:",
        result_114[
            "stage3_reference"
        ],
    )

    print()
    print("=" * 120)
    print("2. ARTICLE 473A")
    print("=" * 120)

    print(
        "Reference:",
        result_473a[
            "reference"
        ],
    )

    print(
        "Context contains 'of IAS 39':",
        result_473a[
            "context_contains_of_ias_39"
        ],
    )

    print(
        "Context mentions IAS 39:",
        result_473a[
            "context_mentions_ias_39"
        ],
    )

    print(
        "Context mentions Regulation (EC) No 1126/2008:",
        result_473a[
            "context_mentions_regulation_1126_2008"
        ],
    )

    print()
    print("=" * 120)
    print("3. ARTICLE 491")
    print("=" * 120)

    print(
        "Reference:",
        result_491[
            "reference"
        ],
    )

    print(
        "Context mentions Articles 489 and 490:",
        result_491[
            "context_mentions_articles_489_490"
        ],
    )

    print(
        "Context contains 'of those Articles':",
        result_491[
            "context_contains_of_those_articles"
        ],
    )

    checks = {
        "all_three_raw_articles_found":
            not missing_raw_nodes,

        "all_three_stage3_articles_found":
            not missing_stage3,

        "article_114_reference_found":
            result_114[
                "stage3_reference"
            ].get(
                "found",
                False,
            ),

        "article_473a_is_ias39_context":
            (
                result_473a[
                    "context_contains_of_ias_39"
                ]
                and result_473a[
                    "context_mentions_regulation_1126_2008"
                ]
            ),

        "article_491_is_those_articles_context":
            (
                result_491[
                    "context_mentions_articles_489_490"
                ]
                and result_491[
                    "context_contains_of_those_articles"
                ]
            ),

        "article_114_raw_paragraph_structure_measured":
            bool(
                result_114[
                    "direct_paragraph_records"
                ]
            ),
    }

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "missing_raw_nodes":
            missing_raw_nodes,

        "missing_stage3_documents":
            missing_stage3,

        "article_114":
            result_114,

        "article_473a":
            result_473a,

        "article_491":
            result_491,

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
    print("5. RESULT")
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
