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

from modules import legal_references
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03d"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "quote_scope_metadata_red.json"


def local_name(node) -> str:
    """Return an lxml element local name in upper case."""
    if not isinstance(
        getattr(
            node,
            "tag",
            None,
        ),
        str,
    ):
        return ""

    return etree.QName(node).localname.upper()


def attr(node, wanted: str) -> str:
    """Read one XML attribute by local name."""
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


def normalize_article(
    value: str,
) -> str:
    """Normalize Article identifiers."""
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


def compact(
    text: str,
) -> str:
    """Collapse whitespace for diagnostic comparisons."""
    return re.sub(
        r"\s+",
        " ",
        str(
            text or ""
        ),
    ).strip()


def is_xml_element(
    node,
) -> bool:
    """Return whether a node is a normal XML element."""
    return isinstance(
        getattr(
            node,
            "tag",
            None,
        ),
        str,
    )


def text_before_child(
    parent,
    child,
) -> str:
    """Return text in ``parent`` that occurs before ``child``.

    Processing instructions are skipped as subtrees but their tail text is
    retained, matching the corrected C5B diagnostic.
    """
    if parent is None:
        return ""

    parts = []

    if parent.text:
        parts.append(
            parent.text
        )

    for current in parent:
        if current is child:
            break

        if is_xml_element(
            current
        ):
            parts.extend(
                value
                for value in current.itertext(
                    with_tail=False
                )
                if value
            )

        if current.tail:
            parts.append(
                current.tail
            )

    return compact(
        " ".join(
            parts
        )
    )


def find_raw_article(
    root,
    article_id: str,
):
    """Find one raw FORMEX ARTICLE by IDENTIFIER."""
    wanted = normalize_article(
        article_id
    )

    for node in root.iter():
        if local_name(
            node
        ) != "ARTICLE":
            continue

        if normalize_article(
            attr(
                node,
                "IDENTIFIER",
            )
        ) == wanted:
            return node

    return None


def nearest_ancestor(
    node,
    wanted_name: str,
):
    """Return nearest raw XML ancestor with a given local name."""
    wanted = wanted_name.upper()

    current = node.getparent()

    while current is not None:
        if local_name(
            current
        ) == wanted:
            return current

        current = current.getparent()

    return None


def raw_scope_oracle() -> dict:
    """Derive the Article 520 quoted-scope oracle independently of Stage3."""
    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_blank_text=False,
    )

    tree = etree.parse(
        str(
            CRR_XML
        ),
        parser,
    )

    root = tree.getroot()

    article_520 = find_raw_article(
        root,
        "520",
    )

    if article_520 is None:
        raise AssertionError(
            "Raw Article 520 not found."
        )

    nested_articles = [
        node
        for node in article_520.iterdescendants()
        if local_name(
            node
        )
        == "ARTICLE"
    ]

    nested_ids = [
        normalize_article(
            attr(
                node,
                "IDENTIFIER",
            )
        )
        for node in nested_articles
    ]

    quote_nodes = []

    for nested in nested_articles:
        quote = nearest_ancestor(
            nested,
            "QUOT.S",
        )

        if quote is not None:
            quote_nodes.append(
                quote
            )

    unique_quotes = []

    seen = set()

    for quote in quote_nodes:
        marker = id(
            quote
        )

        if marker in seen:
            continue

        seen.add(
            marker
        )

        unique_quotes.append(
            quote
        )

    if len(
        unique_quotes
    ) != 1:
        raise AssertionError(
            f"Expected exactly one QUOT.S scope, found {len(unique_quotes)}."
        )

    quote = unique_quotes[
        0
    ]

    contexts = []

    child = quote
    current = quote.getparent()

    for _depth in range(
        1,
        7,
    ):
        if current is None:
            break

        before = text_before_child(
            current,
            child,
        )

        if before:
            contexts.append(
                before
            )

        child = current
        current = current.getparent()

    combined = " ".join(
        contexts
    )

    occurrences = (
        legal_references.extract_reference_occurrences(
            combined,
            source_celex="32013R0575",
            source_article="520",
        )
    )

    external_targets = sorted(
        {
            occurrence.target_celex
            for occurrence in occurrences
            if not occurrence.is_self_reference
        }
    )

    quote_text = compact(
        " ".join(
            value
            for value in quote.itertext()
            if value
        )
    )

    evidence = next(
        (
            context
            for context in contexts
            if "Regulation (EU) No 648/2012"
            in context
        ),
        "",
    )

    return {
        "scope_kind":
            "QUOT.S",

        "scope_level":
            attr(
                quote,
                "LEVEL",
            ),

        "target_celex":
            (
                external_targets[
                    0
                ]
                if len(
                    external_targets
                )
                == 1
                else ""
            ),

        "external_targets":
            external_targets,

        "nested_article_ids":
            nested_ids,

        "evidence_text":
            evidence,

        "quote_text":
            quote_text,
    }


def parse_current_stage3() -> list[dict]:
    """Parse current Stage3 documents with the production parser."""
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


def main() -> int:
    print("=" * 120)
    print("P1-03D - QUOTED LEGAL SCOPE PROVENANCE - STAGE3 CONTRACT RED")
    print("=" * 120)

    oracle = raw_scope_oracle()

    documents = parse_current_stage3()

    article_docs = [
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

    article_520 = next(
        (
            document
            for document in article_docs
            if normalize_article(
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
            == "520"
        ),
        None,
    )

    if article_520 is None:
        print(
            "ERROR: Stage3 Article 520 not found."
        )
        return 2

    print()
    print("=" * 120)
    print("1. INDEPENDENT RAW FORMEX ORACLE")
    print("=" * 120)

    print(
        "scope_kind:",
        oracle[
            "scope_kind"
        ],
    )

    print(
        "scope_level:",
        oracle[
            "scope_level"
        ],
    )

    print(
        "target_celex:",
        oracle[
            "target_celex"
        ],
    )

    print(
        "external_targets:",
        oracle[
            "external_targets"
        ],
    )

    print(
        "nested_article_ids:",
        oracle[
            "nested_article_ids"
        ],
    )

    print(
        "evidence_text:",
        oracle[
            "evidence_text"
        ],
    )

    oracle_checks = {
        "raw_target_is_emir":
            oracle[
                "target_celex"
            ]
            == "32012R0648",

        "raw_scope_is_quot_s":
            oracle[
                "scope_kind"
            ]
            == "QUOT.S",

        "raw_scope_level_1":
            oracle[
                "scope_level"
            ]
            == "1",

        "raw_nested_ids_exact":
            oracle[
                "nested_article_ids"
            ]
            == [
                "50A",
                "50B",
                "50C",
                "50D",
            ],

        "raw_evidence_mentions_emir":
            (
                "Regulation (EU) No 648/2012"
                in oracle[
                    "evidence_text"
                ]
            ),
    }

    for name, passed in oracle_checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    print()
    print("=" * 120)
    print("2. CURRENT STAGE3 CAPABILITY")
    print("=" * 120)

    scopes_present = (
        "legal_scopes"
        in article_520
    )

    current_scopes = article_520.get(
        "legal_scopes",
        [],
    )

    print(
        "Article 520 has top-level legal_scopes:",
        scopes_present,
    )

    print(
        "Current legal_scopes:",
        current_scopes,
    )

    print()
    print("=" * 120)
    print("3. TARGET STAGE3 CONTRACT")
    print("=" * 120)

    print(
        "Every Stage3 document should expose a top-level legal_scopes list."
    )

    print(
        "For ordinary Articles the list may be empty."
    )

    print(
        "Article 520 must expose exactly one QUOT.S scope targeting 32012R0648."
    )

    print(
        "Scope character offsets must address the final Stage3 Article text."
    )

    print(
        "The parser must not alter the Article text while adding provenance."
    )

    target_checks = {
        "all_documents_have_legal_scopes":
            all(
                isinstance(
                    document.get(
                        "legal_scopes"
                    ),
                    list,
                )
                for document in documents
            ),

        "article_520_has_one_scope":
            len(
                current_scopes
            )
            == 1,

        "article_520_scope_is_dict":
            (
                len(
                    current_scopes
                )
                == 1
                and isinstance(
                    current_scopes[
                        0
                    ],
                    dict,
                )
            ),
    }

    if target_checks[
        "article_520_scope_is_dict"
    ]:
        scope = current_scopes[
            0
        ]

        required_keys = {
            "scope_kind",
            "scope_level",
            "target_celex",
            "resolution_status",
            "char_start",
            "char_end",
            "evidence_text",
            "nested_article_ids",
        }

        text = str(
            article_520.get(
                "text",
                "",
            )
        )

        start = scope.get(
            "char_start"
        )

        end = scope.get(
            "char_end"
        )

        span_valid = (
            isinstance(
                start,
                int,
            )
            and isinstance(
                end,
                int,
            )
            and 0
            <= start
            < end
            <= len(
                text
            )
        )

        scoped_text = (
            text[
                start:end
            ]
            if span_valid
            else ""
        )

        target_checks.update(
            {
                "scope_required_keys":
                    required_keys.issubset(
                        scope.keys()
                    ),

                "scope_kind_quot_s":
                    scope.get(
                        "scope_kind"
                    )
                    == "QUOT.S",

                "scope_level_1":
                    str(
                        scope.get(
                            "scope_level",
                            "",
                        )
                    )
                    == "1",

                "scope_target_emir":
                    scope.get(
                        "target_celex"
                    )
                    == "32012R0648",

                "scope_resolution_resolved":
                    scope.get(
                        "resolution_status"
                    )
                    == "RESOLVED",

                "scope_nested_ids_exact":
                    scope.get(
                        "nested_article_ids"
                    )
                    == [
                        "50A",
                        "50B",
                        "50C",
                        "50D",
                    ],

                "scope_span_valid":
                    span_valid,

                "scope_span_contains_nested_quote_content":
                    (
                        "Article 50a"
                        in scoped_text
                        and "Article 50d"
                        in scoped_text
                    ),

                "scope_evidence_mentions_emir":
                    (
                        "Regulation (EU) No 648/2012"
                        in str(
                            scope.get(
                                "evidence_text",
                                "",
                            )
                        )
                    ),
            }
        )

    for name, passed in target_checks.items():
        print(
            f"{name} => {'PASS' if passed else 'RED_EXPECTED'}"
        )

    baseline_green = all(
        oracle_checks.values()
    )

    target_green = all(
        target_checks.values()
    )

    summary = {
        "stage3_documents":
            len(
                documents
            ),

        "stage3_articles":
            len(
                article_docs
            ),

        "raw_oracle":
            {
                key:
                    value
                for key, value in oracle.items()
                if key != "quote_text"
            },

        "oracle_checks":
            oracle_checks,

        "current_article_520_has_legal_scopes":
            scopes_present,

        "current_article_520_legal_scopes":
            current_scopes,

        "target_checks":
            target_checks,

        "baseline_green":
            baseline_green,

        "target_green":
            target_green,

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
    print("4. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    if not baseline_green:
        print(
            "STATUS: INVALID RED - independent FORMEX oracle failed."
        )
        return 2

    if target_green:
        print(
            "STATUS: GREEN - Stage3 quoted-scope provenance already satisfies the contract."
        )
        return 0

    print(
        "STATUS: RED AS EXPECTED - Stage3 does not yet preserve quoted legal scope provenance."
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

    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
