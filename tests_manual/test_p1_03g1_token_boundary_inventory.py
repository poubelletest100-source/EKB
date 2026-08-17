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

OUT_DIR = ROOT / "tests_manual" / "test_p1_03g1"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "token_boundary_inventory.json"


# High-confidence lexical contamination only.
#
# The frozen CRR raw ARTICLE universe contains valid one- and two-letter
# suffixes (e.g. 325AZ). Therefore this diagnostic deliberately does NOT flag
# one- or two-letter suffixes merely because they are absent from the current
# active set.
ALPHA_GLUE_RE = re.compile(
    r"\bArticle\s*(?P<number>\d+)(?P<letters>[A-Za-z]{3,})\b",
    re.IGNORECASE,
)

NUMERIC_COMMA_GLUE_RE = re.compile(
    r"\bArticle\s*(?P<number>\d{3,}),(?P<tail>\d+)\b",
    re.IGNORECASE,
)

ARTICLE_ZERO_TEXT_RE = re.compile(
    r"\bArticle\s*0\b",
    re.IGNORECASE,
)

ARTICLE_MENTION_RE = re.compile(
    r"\bArticle\s*(?P<token>\d+[A-Za-z]*)",
    re.IGNORECASE,
)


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


def normalize_article(
    value: str,
) -> str:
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


def raw_article_ids() -> set[str]:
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

    return {
        normalize_article(
            attr(
                node,
                "IDENTIFIER",
            )
        )
        for node in tree.getroot().iter()
        if (
            local_name(
                node
            )
            == "ARTICLE"
            and attr(
                node,
                "IDENTIFIER",
            )
        )
    }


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


def compact(
    text: str,
) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(
            text or ""
        ),
    ).strip()


def context(
    text: str,
    start: int,
    end: int,
    radius: int = 120,
) -> str:
    return compact(
        text[
            max(
                0,
                start - radius,
            ):
            min(
                len(
                    text
                ),
                end + radius,
            )
        ]
    )


def target_articles(
    occurrence,
) -> list[str]:
    return [
        target.article
        for target in occurrence.targets
        if target.article
    ]


def main() -> int:
    print("=" * 120)
    print("P1-03G1 - TOKEN / SERIALIZER BOUNDARY INVENTORY")
    print("=" * 120)

    raw_ids = raw_article_ids()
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

    active_ids = {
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
        )
        for document in articles
    }

    raw_suffix_lengths = Counter(
        len(
            re.sub(
                r"^\d+",
                "",
                article_id,
            )
        )
        for article_id in raw_ids
    )

    alpha_rows = []
    comma_rows = []
    zero_target_rows = []
    long_numeric_target_rows = []
    impossible_suffix_target_rows = []
    all_occurrences = []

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
                ),
            )
        )

        all_occurrences.extend(
            occurrences
        )

        for match in ALPHA_GLUE_RE.finditer(
            text
        ):
            token = (
                match.group(
                    "number"
                )
                + match.group(
                    "letters"
                )
            )

            normalized = normalize_article(
                token
            )

            overlapping = [
                occurrence
                for occurrence in occurrences
                if not (
                    occurrence.char_end
                    <= match.start()
                    or match.end()
                    <= occurrence.char_start
                )
            ]

            alpha_rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "token":
                        token,

                    "normalized_token":
                        normalized,

                    "in_raw_article_universe":
                        normalized
                        in raw_ids,

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "context":
                        context(
                            text,
                            match.start(),
                            match.end(),
                        ),

                    "overlapping_occurrences":
                        [
                            occurrence.as_dict()
                            for occurrence in overlapping
                        ],
                }
            )

        for match in NUMERIC_COMMA_GLUE_RE.finditer(
            text
        ):
            overlapping = [
                occurrence
                for occurrence in occurrences
                if not (
                    occurrence.char_end
                    <= match.start()
                    or match.end()
                    <= occurrence.char_start
                )
            ]

            comma_rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "number":
                        match.group(
                            "number"
                        ),

                    "tail":
                        match.group(
                            "tail"
                        ),

                    "char_start":
                        match.start(),

                    "char_end":
                        match.end(),

                    "context":
                        context(
                            text,
                            match.start(),
                            match.end(),
                        ),

                    "overlapping_occurrences":
                        [
                            occurrence.as_dict()
                            for occurrence in overlapping
                        ],
                }
            )

        for occurrence in occurrences:
            articles_out = target_articles(
                occurrence
            )

            if "0" in articles_out:
                zero_target_rows.append(
                    {
                        "source_article":
                            source_article,

                        "matched_text":
                            occurrence.matched_text,

                        "status":
                            occurrence.resolution_status,

                        "targets":
                            [
                                target.canonical_id
                                for target in occurrence.targets
                            ],

                        "context":
                            context(
                                text,
                                occurrence.char_start,
                                occurrence.char_end,
                            ),
                    }
                )

            for target_article in articles_out:
                normalized_target = normalize_article(
                    target_article
                )

                numeric_match = re.fullmatch(
                    r"(?P<number>\d+)(?P<suffix>[A-Z]*)",
                    normalized_target,
                )

                if numeric_match is None:
                    continue

                number = int(
                    numeric_match.group(
                        "number"
                    )
                )

                suffix = numeric_match.group(
                    "suffix"
                )

                if (
                    number
                    >= 1000
                    and normalized_target
                    not in raw_ids
                ):
                    long_numeric_target_rows.append(
                        {
                            "source_article":
                                source_article,

                            "matched_text":
                                occurrence.matched_text,

                            "target_article":
                                normalized_target,

                            "status":
                                occurrence.resolution_status,

                            "context":
                                context(
                                    text,
                                    occurrence.char_start,
                                    occurrence.char_end,
                                ),
                        }
                    )

                if (
                    len(
                        suffix
                    )
                    >= 3
                    and normalized_target
                    not in raw_ids
                ):
                    impossible_suffix_target_rows.append(
                        {
                            "source_article":
                                source_article,

                            "matched_text":
                                occurrence.matched_text,

                            "target_article":
                                normalized_target,

                            "status":
                                occurrence.resolution_status,

                            "context":
                                context(
                                    text,
                                    occurrence.char_start,
                                    occurrence.char_end,
                                ),
                        }
                    )

    alpha_not_raw = [
        row
        for row in alpha_rows
        if not row[
            "in_raw_article_universe"
        ]
    ]

    alpha_tokens = {
        row[
            "token"
        ]
        for row in alpha_not_raw
    }

    valid_two_letter_examples = sorted(
        article_id
        for article_id in raw_ids
        if re.fullmatch(
            r"\d+[A-Z]{2}",
            article_id,
        )
    )

    article_zero_text_mentions = []

    for document in articles:
        text = str(
            document.get(
                "text",
                "",
            )
        )

        if ARTICLE_ZERO_TEXT_RE.search(
            text
        ):
            article_zero_text_mentions.append(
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
                )
            )

    print()
    print("=" * 120)
    print("1. ARTICLE-ID UNIVERSE")
    print("=" * 120)

    print(
        "Raw ARTICLE IDs:",
        len(
            raw_ids
        ),
    )

    print(
        "Active Stage3 Article IDs:",
        len(
            active_ids
        ),
    )

    print(
        "Raw suffix-length distribution:",
        dict(
            sorted(
                raw_suffix_lengths.items()
            )
        ),
    )

    print(
        "Valid two-letter Article-ID examples:",
        valid_two_letter_examples[
            :30
        ],
    )

    print()
    print("=" * 120)
    print("2. HIGH-CONFIDENCE ALPHABETIC GLUE")
    print("=" * 120)

    print(
        "Text candidates with >=3 letters after Article number:",
        len(
            alpha_rows
        ),
    )

    print(
        "Candidates not equal to any raw ARTICLE ID:",
        len(
            alpha_not_raw
        ),
    )

    print(
        "Distinct suspicious tokens:",
        sorted(
            alpha_tokens
        ),
    )

    print()
    print("Samples:")

    for row in alpha_not_raw[
        :30
    ]:
        print(
            " ",
            row,
        )

    print()
    print("=" * 120)
    print("3. NUMERIC / COMMA BOUNDARY CANDIDATES")
    print("=" * 120)

    print(
        "Article<N>,<digits> text candidates:",
        len(
            comma_rows
        ),
    )

    for row in comma_rows[
        :30
    ]:
        print(
            " ",
            row,
        )

    print()
    print("=" * 120)
    print("4. ENGINE TARGET SAFETY")
    print("=" * 120)

    print(
        "Current legal-address occurrences:",
        len(
            all_occurrences
        ),
    )

    print(
        "Occurrences emitting target Article 0:",
        len(
            zero_target_rows
        ),
    )

    print(
        "Text literally mentioning Article 0:",
        len(
            article_zero_text_mentions
        ),
    )

    print(
        "Targets >=1000 and absent from raw CRR ARTICLE universe:",
        len(
            long_numeric_target_rows
        ),
    )

    print(
        "Targets with >=3-letter suffix and absent from raw universe:",
        len(
            impossible_suffix_target_rows
        ),
    )

    print()
    print("Article 0 target samples:")

    for row in zero_target_rows[
        :20
    ]:
        print(
            " ",
            row,
        )

    print()
    print("Long numeric target samples:")

    for row in long_numeric_target_rows[
        :20
    ]:
        print(
            " ",
            row,
        )

    print()
    print("Long suffix target samples:")

    for row in impossible_suffix_target_rows[
        :20
    ]:
        print(
            " ",
            row,
        )

    known_examples = {
        "255Dis":
            any(
                token.casefold()
                == "255dis"
                for token in alpha_tokens
            ),

        "256Ais":
            any(
                token.casefold()
                == "256ais"
                for token in alpha_tokens
            ),

        "256KSSFAKIRBea":
            any(
                token.casefold()
                == "256kssfakirbea"
                for token in alpha_tokens
            ),

        "50aCalculation":
            any(
                token.casefold()
                == "50acalculation"
                for token in alpha_tokens
            ),

        "50bGeneral":
            any(
                token.casefold()
                == "50bgeneral"
                for token in alpha_tokens
            ),

        "50cReporting":
            any(
                token.casefold()
                == "50creporting"
                for token in alpha_tokens
            ),

        "50dCalculation":
            any(
                token.casefold()
                == "50dcalculation"
                for token in alpha_tokens
            ),
    }

    print()
    print("=" * 120)
    print("5. DIAGNOSTIC ASSERTIONS")
    print("=" * 120)

    checks = {
        "raw_articles_790":
            len(
                raw_ids
            )
            == 790,

        "active_articles_737":
            len(
                active_ids
            )
            == 737,

        "raw_has_valid_two_letter_suffixes":
            bool(
                valid_two_letter_examples
            ),

        "all_known_alpha_glue_examples_present":
            all(
                known_examples.values()
            ),

        "article_zero_target_exists":
            bool(
                zero_target_rows
            ),

        "article_zero_not_literal_source_text":
            not article_zero_text_mentions,

        "numeric_comma_boundary_candidates_exist":
            bool(
                comma_rows
            ),

        "long_numeric_nonraw_targets_exist":
            bool(
                long_numeric_target_rows
            ),

        "long_suffix_nonraw_targets_exist":
            bool(
                impossible_suffix_target_rows
            ),
    }

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "raw_article_ids":
            len(
                raw_ids
            ),

        "active_article_ids":
            len(
                active_ids
            ),

        "raw_suffix_length_distribution":
            dict(
                sorted(
                    raw_suffix_lengths.items()
                )
            ),

        "valid_two_letter_examples":
            valid_two_letter_examples,

        "alpha_candidates":
            alpha_rows,

        "alpha_not_raw":
            alpha_not_raw,

        "numeric_comma_candidates":
            comma_rows,

        "zero_target_rows":
            zero_target_rows,

        "article_zero_text_mentions":
            article_zero_text_mentions,

        "long_numeric_target_rows":
            long_numeric_target_rows,

        "impossible_suffix_target_rows":
            impossible_suffix_target_rows,

        "known_examples":
            known_examples,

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
