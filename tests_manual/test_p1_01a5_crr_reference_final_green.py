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

OUT_DIR = ROOT / "tests_manual" / "test_p1_01a5"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "crr_reference_engine_final_green_summary.json"


# Historical all-text oracle from the audit. It counted 613 external
# occurrences, but its TITLE/BODY boundary was not explicit. The A4 diagnostic
# proved that three of those 613 occurrences are actually in Stage3 headings:
#   Article 014 -> 32017R2402
#   Article 484 -> 32006L0048
#   Article 485 -> 32006L0048
#
# A fourth TITLE occurrence exists in Article 520 for 32012R0648 and was not
# included in the historical oracle. Therefore:
#   historical external total = 613
#   newly proven extra TITLE   =   1
#   corrected all-text total   = 614
#   corrected TITLE total      =   4
#   corrected BODY total       = 610
HISTORICAL_EXTERNAL_COUNTS = {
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

EXPECTED_TITLE_OCCURRENCES = {
    ("014", "32017R2402"): 1,
    ("484", "32006L0048"): 1,
    ("485", "32006L0048"): 1,
    ("520", "32012R0648"): 1,
}

EXPECTED_TITLE_COUNTS_BY_TARGET = {
    "32006L0048": 2,
    "32012R0648": 1,
    "32017R2402": 1,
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
EXPECTED_BODY_EXTERNAL_OCCURRENCES = 610
EXPECTED_TITLE_EXTERNAL_OCCURRENCES = 4
EXPECTED_EXTERNAL_OCCURRENCES = 614
EXPECTED_SELF_OCCURRENCES = 12
EXPECTED_ALL_OCCURRENCES = 626
EXPECTED_EXTERNAL_TARGETS = 51
EXPECTED_ALL_TARGETS = 52


def expected_total_external_counts() -> dict[str, int]:
    """Return the corrected all-text external-reference oracle."""
    counts = dict(
        HISTORICAL_EXTERNAL_COUNTS
    )

    # A4 proved one additional legitimate TITLE occurrence in Article 520.
    counts[
        "32012R0648"
    ] += 1

    return counts


def expected_body_external_counts() -> dict[str, int]:
    """Return the corrected BODY-only oracle."""
    counts = expected_total_external_counts()

    for celex, title_count in EXPECTED_TITLE_COUNTS_BY_TARGET.items():
        counts[
            celex
        ] -= title_count

    return counts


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


def article_text_map(
    articles: list[dict],
) -> dict[str, str]:
    """Build a stable Article-number -> Stage3-text map."""
    return {
        str(
            document.get(
                "metadata",
                {},
            ).get(
                "Article_number",
                "",
            )
        ):
            str(
                document.get(
                    "text",
                    "",
                )
            )
        for document in articles
    }


def counter_mismatches(
    actual: Counter,
    expected: dict[str, int],
) -> list[dict]:
    """Return exact per-target count differences."""
    rows = []

    for celex in sorted(
        set(
            actual
        )
        | set(
            expected
        )
    ):
        actual_count = actual.get(
            celex,
            0,
        )

        expected_count = expected.get(
            celex,
            0,
        )

        if actual_count != expected_count:
            rows.append(
                {
                    "celex":
                        celex,

                    "expected":
                        expected_count,

                    "actual":
                        actual_count,

                    "delta":
                        actual_count
                        - expected_count,
                }
            )

    return rows


def main() -> int:
    print("=" * 120)
    print("P1-01A5 - FINAL REAL CRR CONTRACT FOR THE ISOLATED LEGAL REFERENCE ENGINE")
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

    source_text_by_article = article_text_map(
        articles
    )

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

    total_external_counts = Counter(
        occurrence.target_celex
        for occurrence in external_occurrences
    )

    body_external_counts = Counter(
        occurrence.target_celex
        for occurrence in body_external
    )

    title_external_counts = Counter(
        occurrence.target_celex
        for occurrence in title_external
    )

    legacy_counts = Counter(
        occurrence.target_celex
        for occurrence in legacy_occurrences
    )

    title_article_target_counts = Counter(
        (
            occurrence.source_article,
            occurrence.target_celex,
        )
        for occurrence in title_external
    )

    all_targets = {
        occurrence.target_celex
        for occurrence in all_occurrences
    }

    external_targets = set(
        total_external_counts
    )

    expected_total_counts = expected_total_external_counts()
    expected_body_counts = expected_body_external_counts()

    total_count_mismatches = counter_mismatches(
        total_external_counts,
        expected_total_counts,
    )

    body_count_mismatches = counter_mismatches(
        body_external_counts,
        expected_body_counts,
    )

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
    print("2. CORRECTED REFERENCE ORACLE")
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
        "External targets:",
        len(
            external_targets
        ),
    )

    print(
        "All targets:",
        len(
            all_targets
        ),
    )

    print()
    print("TITLE occurrence inventory:")

    for occurrence in title_external:
        print(
            " ",
            occurrence.as_dict(),
        )

    print()
    print("Legacy inventory:")

    for celex, count in sorted(
        legacy_counts.items()
    ):
        print(
            f"  {celex}: {count}"
        )

    print()
    print("Total-count mismatches:")

    if total_count_mismatches:
        for row in total_count_mismatches:
            print(
                " ",
                row,
            )
    else:
        print(
            "  none"
        )

    print()
    print("Body-count mismatches:")

    if body_count_mismatches:
        for row in body_count_mismatches:
            print(
                " ",
                row,
            )
    else:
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

        "all_occurrences_626":
            len(
                all_occurrences
            )
            == EXPECTED_ALL_OCCURRENCES,

        "external_occurrences_614":
            len(
                external_occurrences
            )
            == EXPECTED_EXTERNAL_OCCURRENCES,

        "body_external_occurrences_610":
            len(
                body_external
            )
            == EXPECTED_BODY_EXTERNAL_OCCURRENCES,

        "title_external_occurrences_4":
            len(
                title_external
            )
            == EXPECTED_TITLE_EXTERNAL_OCCURRENCES,

        "self_occurrences_12":
            len(
                self_occurrences
            )
            == EXPECTED_SELF_OCCURRENCES,

        "external_targets_51":
            len(
                external_targets
            )
            == EXPECTED_EXTERNAL_TARGETS,

        "all_targets_52":
            len(
                all_targets
            )
            == EXPECTED_ALL_TARGETS,

        "self_target_present":
            EXPECTED_SELF_CELEX
            in all_targets,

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

        "title_article_target_inventory_exact":
            dict(
                title_article_target_counts
            )
            == EXPECTED_TITLE_OCCURRENCES,

        "title_target_counts_exact":
            dict(
                sorted(
                    title_external_counts.items()
                )
            )
            == EXPECTED_TITLE_COUNTS_BY_TARGET,

        "total_per_target_counts_exact":
            not total_count_mismatches,

        "body_per_target_counts_exact":
            not body_count_mismatches,

        "emir_total_39":
            total_external_counts.get(
                "32012R0648",
                0,
            )
            == 39,

        "emir_body_38":
            body_external_counts.get(
                "32012R0648",
                0,
            )
            == 38,

        "emir_title_1":
            title_external_counts.get(
                "32012R0648",
                0,
            )
            == 1,

        "all_sections_valid":
            all(
                occurrence.source_section
                in {
                    "TITLE",
                    "BODY",
                }
                for occurrence in all_occurrences
            ),

        "all_spans_roundtrip":
            all(
                occurrence.source_article
                in source_text_by_article
                and source_text_by_article[
                    occurrence.source_article
                ][
                    occurrence.char_start:
                    occurrence.char_end
                ]
                == occurrence.matched_text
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
                external_targets
            ),

        "all_targets":
            len(
                all_targets
            ),

        "title_article_target_counts": {
            f"{article}|{celex}":
                count
            for (
                article,
                celex,
            ), count in sorted(
                title_article_target_counts.items()
            )
        },

        "legacy_counts":
            dict(
                sorted(
                    legacy_counts.items()
                )
            ),

        "total_external_counts":
            dict(
                sorted(
                    total_external_counts.items()
                )
            ),

        "body_external_counts":
            dict(
                sorted(
                    body_external_counts.items()
                )
            ),

        "title_external_counts":
            dict(
                sorted(
                    title_external_counts.items()
                )
            ),

        "total_count_mismatches":
            total_count_mismatches,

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
