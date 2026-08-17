from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.xml_parser as xml_parser
from modules.legal_references import extract_reference_occurrences


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_01a4"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "crr_reference_engine_green_summary.json"


# Historical body-only oracle established before P1-01 implementation.
EXPECTED_BODY_EXTERNAL_COUNTS = {
    "31983L0349": 1,
    "31986L0635": 12,
    "31994L0019": 6,
    "31998L0026": 2,
    "32002L0087": 10,
    "32002R1606": 16,
    "32003R1745": 1,
    "32004D0010": 1,
    "32004L0039": 6,
    "32004L0109": 1,
    "32004R0883": 1,
    "32006L0048": 22,
    "32006L0049": 2,
    "32006R1893": 2,
    "32008L0048": 1,
    "32008R1126": 5,
    "32009L0065": 10,
    "32009L0138": 24,
    "32009R0987": 1,
    "32009R1060": 6,
    "32010R1092": 3,
    "32010R1093": 150,
    "32010R1094": 4,
    "32010R1095": 5,
    "32011L0061": 8,
    "32011R0182": 2,
    "32011R1205": 1,
    "32012R0648": 38,
    "32013L0034": 13,
    "32013L0036": 111,
    "32013R1024": 1,
    "32014L0049": 4,
    "32014L0059": 35,
    "32014L0065": 13,
    "32014R0680": 3,
    "32014R0806": 1,
    "32014R0909": 4,
    "32015L2366": 3,
    "32016L2341": 1,
    "32016R0679": 1,
    "32017R2402": 34,
    "32018R0848": 1,
    "32019L2034": 4,
    "32019L2162": 12,
    "32019R1238": 1,
    "32019R2033": 13,
    "32020R0852": 3,
    "32021R0451": 1,
    "32021R0637": 1,
    "32023R1114": 8,
    "32023R2859": 4,
}

EXPECTED_TITLE_EXTERNAL_COUNTS = {
    "32012R0648": 1,
}

EXPECTED_LEGACY_COUNTS = {
    "31983L0349": 1,
    "31986L0635": 12,
    "31994L0019": 6,
    "31998L0026": 2,
}

EXPECTED_SELF_CELEX = "32013R0575"

EXPECTED_STAGE3_DOCUMENTS = 738
EXPECTED_STAGE3_ARTICLES = 737

EXPECTED_BODY_EXTERNAL_OCCURRENCES = 613
EXPECTED_TITLE_EXTERNAL_OCCURRENCES = 1
EXPECTED_EXTERNAL_OCCURRENCES = 614
EXPECTED_SELF_OCCURRENCES = 12
EXPECTED_ALL_OCCURRENCES = 626

EXPECTED_EXTERNAL_TARGETS = 51
EXPECTED_ALL_TARGETS = 52


def parse_current_crr_documents() -> list[dict]:
    """Parse the frozen CRR with the corrected production FORMEX parser."""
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


def find_source_text(
    articles: list[dict],
    article_number: str,
) -> str | None:
    """Return the Stage3 text for one Article number."""
    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        if str(
            metadata.get(
                "Article_number",
                "",
            )
        ) == article_number:
            return str(
                document.get(
                    "text",
                    "",
                )
            )

    return None


def main() -> int:
    print("=" * 120)
    print("P1-01A4 - REAL CRR GREEN CONTRACT: LEGACY + TITLE/BODY PROVENANCE")
    print("=" * 120)

    if not CRR_XML.exists():
        print(
            f"ERROR: frozen CRR XML not found: {CRR_XML}"
        )
        return 2

    documents = parse_current_crr_documents()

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
        not in {
            "preamble",
            "annex",
        }
    ]

    all_occurrences = []

    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        all_occurrences.extend(
            extract_reference_occurrences(
                str(
                    document.get(
                        "text",
                        "",
                    )
                ),
                source_celex=str(
                    metadata.get(
                        "celex",
                        "02013R0575-20260626",
                    )
                    or "02013R0575-20260626"
                ),
                source_article=str(
                    metadata.get(
                        "Article_number",
                        "",
                    )
                ),
            )
        )

    external_occurrences = [
        occurrence
        for occurrence in all_occurrences
        if not occurrence.is_self_reference
    ]

    self_occurrences = [
        occurrence
        for occurrence in all_occurrences
        if occurrence.is_self_reference
    ]

    body_external = [
        occurrence
        for occurrence in external_occurrences
        if occurrence.source_section
        == "BODY"
    ]

    title_external = [
        occurrence
        for occurrence in external_occurrences
        if occurrence.source_section
        == "TITLE"
    ]

    legacy_occurrences = [
        occurrence
        for occurrence in all_occurrences
        if occurrence.detection_pattern
        == "legacy_directive_two_digit_year"
    ]

    body_counts = Counter(
        occurrence.target_celex
        for occurrence in body_external
    )

    title_counts = Counter(
        occurrence.target_celex
        for occurrence in title_external
    )

    total_external_counts = Counter(
        occurrence.target_celex
        for occurrence in external_occurrences
    )

    all_target_celex = {
        occurrence.target_celex
        for occurrence in all_occurrences
    }

    external_target_celex = set(
        total_external_counts
    )

    legacy_counts = Counter(
        occurrence.target_celex
        for occurrence in legacy_occurrences
    )

    article_520_title_refs = [
        occurrence
        for occurrence in title_external
        if occurrence.source_article
        == "520"
    ]

    print()
    print("=" * 120)
    print("1. CORPUS")
    print("=" * 120)

    print(
        "Stage3 documents:",
        len(
            documents
        ),
    )

    print(
        "Article documents:",
        len(
            articles
        ),
    )

    print()
    print("=" * 120)
    print("2. REFERENCE ENGINE OUTPUT")
    print("=" * 120)

    print(
        "All occurrences:",
        len(
            all_occurrences
        ),
    )

    print(
        "External occurrences:",
        len(
            external_occurrences
        ),
    )

    print(
        "  BODY :",
        len(
            body_external
        ),
    )

    print(
        "  TITLE:",
        len(
            title_external
        ),
    )

    print(
        "Self-reference occurrences:",
        len(
            self_occurrences
        ),
    )

    print(
        "External distinct targets:",
        len(
            external_target_celex
        ),
    )

    print(
        "All distinct targets:",
        len(
            all_target_celex
        ),
    )

    print()
    print("Legacy counts:")
    for celex, count in sorted(
        legacy_counts.items()
    ):
        print(
            f"  {celex}: {count}"
        )

    print()
    print("TITLE references:")
    for occurrence in title_external:
        print(
            " ",
            occurrence.as_dict(),
        )

    body_count_mismatches = []

    for celex in sorted(
        set(
            EXPECTED_BODY_EXTERNAL_COUNTS
        )
        | set(
            body_counts
        )
    ):
        expected = EXPECTED_BODY_EXTERNAL_COUNTS.get(
            celex,
            0,
        )

        actual = body_counts.get(
            celex,
            0,
        )

        if expected != actual:
            body_count_mismatches.append(
                {
                    "celex":
                        celex,

                    "expected":
                        expected,

                    "actual":
                        actual,

                    "delta":
                        actual - expected,
                }
            )

    print()
    print("Body count mismatches:")
    for row in body_count_mismatches:
        print(
            " ",
            row,
        )

    if not body_count_mismatches:
        print(
            "  none"
        )

    print()
    print("=" * 120)
    print("3. ASSERTIONS")
    print("=" * 120)

    checks = {
        "stage3_documents_738":
            len(
                documents
            )
            == EXPECTED_STAGE3_DOCUMENTS,

        "stage3_articles_737":
            len(
                articles
            )
            == EXPECTED_STAGE3_ARTICLES,

        "legacy_occurrences_21":
            len(
                legacy_occurrences
            )
            == 21,

        "legacy_targets_exact":
            dict(
                sorted(
                    legacy_counts.items()
                )
            )
            == EXPECTED_LEGACY_COUNTS,

        "body_external_occurrences_613":
            len(
                body_external
            )
            == EXPECTED_BODY_EXTERNAL_OCCURRENCES,

        "title_external_occurrences_1":
            len(
                title_external
            )
            == EXPECTED_TITLE_EXTERNAL_OCCURRENCES,

        "external_occurrences_614":
            len(
                external_occurrences
            )
            == EXPECTED_EXTERNAL_OCCURRENCES,

        "self_occurrences_12":
            len(
                self_occurrences
            )
            == EXPECTED_SELF_OCCURRENCES,

        "all_occurrences_626":
            len(
                all_occurrences
            )
            == EXPECTED_ALL_OCCURRENCES,

        "external_targets_51":
            len(
                external_target_celex
            )
            == EXPECTED_EXTERNAL_TARGETS,

        "all_targets_52":
            len(
                all_target_celex
            )
            == EXPECTED_ALL_TARGETS,

        "self_target_present":
            EXPECTED_SELF_CELEX
            in all_target_celex,

        "body_counts_match_historical_oracle":
            not body_count_mismatches,

        "title_counts_exact":
            dict(
                sorted(
                    title_counts.items()
                )
            )
            == EXPECTED_TITLE_EXTERNAL_COUNTS,

        "article_520_title_reference_exact":
            (
                len(
                    article_520_title_refs
                )
                == 1
                and article_520_title_refs[
                    0
                ].target_celex
                == "32012R0648"
                and article_520_title_refs[
                    0
                ].matched_text
                == "Regulation (EU) No 648/2012"
            ),

        "emir_total_39":
            total_external_counts.get(
                "32012R0648",
                0,
            )
            == 39,

        "emir_body_38":
            body_counts.get(
                "32012R0648",
                0,
            )
            == 38,

        "emir_title_1":
            title_counts.get(
                "32012R0648",
                0,
            )
            == 1,

        "all_spans_roundtrip":
            all(
                (
                    source_text := find_source_text(
                        articles,
                        occurrence.source_article,
                    )
                )
                is not None
                and source_text[
                    occurrence.char_start:
                    occurrence.char_end
                ]
                == occurrence.matched_text
                for occurrence in all_occurrences
            ),

        "all_sections_valid":
            all(
                occurrence.source_section
                in {
                    "TITLE",
                    "BODY",
                }
                for occurrence in all_occurrences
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
        "stage3_documents":
            len(
                documents
            ),

        "stage3_articles":
            len(
                articles
            ),

        "all_occurrences":
            len(
                all_occurrences
            ),

        "external_occurrences":
            len(
                external_occurrences
            ),

        "body_external_occurrences":
            len(
                body_external
            ),

        "title_external_occurrences":
            len(
                title_external
            ),

        "self_occurrences":
            len(
                self_occurrences
            ),

        "external_targets":
            len(
                external_target_celex
            ),

        "all_targets":
            len(
                all_target_celex
            ),

        "legacy_counts":
            dict(
                sorted(
                    legacy_counts.items()
                )
            ),

        "body_external_counts":
            dict(
                sorted(
                    body_counts.items()
                )
            ),

        "title_external_counts":
            dict(
                sorted(
                    title_counts.items()
                )
            ),

        "total_external_counts":
            dict(
                sorted(
                    total_external_counts.items()
                )
            ),

        "body_count_mismatches":
            body_count_mismatches,

        "checks":
            checks,

        "overall_green":
            overall,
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
        "Summary:",
        SUMMARY_JSON,
    )

    print(
        "Overall:",
        "GREEN"
        if overall
        else "RED",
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
