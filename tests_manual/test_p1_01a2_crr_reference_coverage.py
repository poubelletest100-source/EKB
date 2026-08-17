from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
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

OUT_DIR = ROOT / "tests_manual" / "test_p1_01a2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "crr_reference_engine_coverage.json"


# Independent target/count oracle established by the pre-correction audit.
#
# These are the 51 external CRR body targets and their active-body occurrence
# counts. The current CRR also contains 12 self-references to 32013R0575.
EXPECTED_EXTERNAL_COUNTS = {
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

EXPECTED_SELF_CELEX = "32013R0575"
EXPECTED_SELF_COUNT = 12
EXPECTED_EXTERNAL_OCCURRENCES = 613
EXPECTED_ALL_OCCURRENCES = 625
EXPECTED_EXTERNAL_TARGETS = 51
EXPECTED_ALL_TARGETS = 52


def parse_current_crr_documents() -> list[dict]:
    """Parse the frozen CRR with the current corrected production parser."""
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

    document = xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    )

    return document.dump()


def main() -> int:
    print("=" * 120)
    print("P1-01A2 - REAL CRR COVERAGE OF THE ISOLATED LEGAL REFERENCE ENGINE")
    print("=" * 120)

    if not CRR_XML.exists():
        print(
            f"ERROR: frozen CRR XML not found: {CRR_XML}"
        )
        return 2

    print()
    print("CRR XML :", CRR_XML)
    print("Parser  :", Path(xml_parser.__file__).resolve())

    documents = parse_current_crr_documents()

    article_documents = [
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

    print()
    print("=" * 120)
    print("1. CURRENT CORRECTED STAGE3 CORPUS")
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
            article_documents
        ),
    )

    all_occurrences = []

    for document in article_documents:
        metadata = document.get(
            "metadata",
            {},
        )

        text = str(
            document.get(
                "text",
                "",
            )
        )

        source_celex = str(
            metadata.get(
                "celex",
                "02013R0575-20260626",
            )
            or "02013R0575-20260626"
        )

        source_article = str(
            metadata.get(
                "Article_number",
                "",
            )
        )

        all_occurrences.extend(
            extract_reference_occurrences(
                text,
                source_celex=source_celex,
                source_article=source_article,
            )
        )

    occurrence_counts = Counter(
        occurrence.target_celex
        for occurrence in all_occurrences
    )

    external_occurrences = [
        occurrence
        for occurrence in all_occurrences
        if not occurrence.is_self_reference
    ]

    external_counts = Counter(
        occurrence.target_celex
        for occurrence in external_occurrences
    )

    self_occurrences = [
        occurrence
        for occurrence in all_occurrences
        if occurrence.is_self_reference
    ]

    actual_all_targets = set(
        occurrence_counts
    )

    actual_external_targets = set(
        external_counts
    )

    expected_external_targets = set(
        EXPECTED_EXTERNAL_COUNTS
    )

    expected_all_targets = (
        expected_external_targets
        | {
            EXPECTED_SELF_CELEX,
        }
    )

    missing_external_targets = sorted(
        expected_external_targets
        - actual_external_targets
    )

    unexpected_external_targets = sorted(
        actual_external_targets
        - expected_external_targets
    )

    missing_all_targets = sorted(
        expected_all_targets
        - actual_all_targets
    )

    unexpected_all_targets = sorted(
        actual_all_targets
        - expected_all_targets
    )

    count_mismatches = []

    for celex in sorted(
        expected_external_targets
        | actual_external_targets
    ):
        expected = EXPECTED_EXTERNAL_COUNTS.get(
            celex,
            0,
        )

        actual = external_counts.get(
            celex,
            0,
        )

        if expected != actual:
            count_mismatches.append(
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
    print("=" * 120)
    print("2. ENGINE OUTPUT")
    print("=" * 120)

    print(
        "All detected occurrences:",
        len(
            all_occurrences
        ),
    )

    print(
        "External detected occurrences:",
        len(
            external_occurrences
        ),
    )

    print(
        "Self-reference occurrences:",
        len(
            self_occurrences
        ),
    )

    print(
        "All distinct targets:",
        len(
            actual_all_targets
        ),
    )

    print(
        "External distinct targets:",
        len(
            actual_external_targets
        ),
    )

    print()
    print("Missing external targets:")
    for celex in missing_external_targets:
        print(
            " ",
            celex,
            "| expected_occ=",
            EXPECTED_EXTERNAL_COUNTS[
                celex
            ],
        )

    print()
    print("Unexpected external targets:")
    for celex in unexpected_external_targets:
        print(
            " ",
            celex,
            "| actual_occ=",
            external_counts[
                celex
            ],
        )

    print()
    print("Occurrence-count mismatches:")
    for row in count_mismatches:
        print(
            " ",
            row,
        )

    print()
    print("=" * 120)
    print("3. COVERAGE")
    print("=" * 120)

    target_coverage = (
        100.0
        * len(
            expected_external_targets
            & actual_external_targets
        )
        / len(
            expected_external_targets
        )
    )

    occurrence_coverage = (
        100.0
        * len(
            external_occurrences
        )
        / EXPECTED_EXTERNAL_OCCURRENCES
    )

    print(
        "External target coverage:",
        f"{len(expected_external_targets & actual_external_targets)}"
        f"/{EXPECTED_EXTERNAL_TARGETS}"
        f" = {target_coverage:.2f}%",
    )

    print(
        "External occurrence coverage:",
        f"{len(external_occurrences)}"
        f"/{EXPECTED_EXTERNAL_OCCURRENCES}"
        f" = {occurrence_coverage:.2f}%",
    )

    print()
    print("=" * 120)
    print("4. CONTRACT ASSERTIONS")
    print("=" * 120)

    checks = {
        "corrected_stage3_articles_737":
            len(
                article_documents
            )
            == 737,

        "all_targets_52":
            len(
                actual_all_targets
            )
            == EXPECTED_ALL_TARGETS,

        "external_targets_51":
            len(
                actual_external_targets
            )
            == EXPECTED_EXTERNAL_TARGETS,

        "no_external_target_missing":
            not missing_external_targets,

        "no_unexpected_external_target":
            not unexpected_external_targets,

        "self_target_present":
            EXPECTED_SELF_CELEX
            in actual_all_targets,

        "self_occurrences_12":
            len(
                self_occurrences
            )
            == EXPECTED_SELF_COUNT,

        "all_occurrences_625":
            len(
                all_occurrences
            )
            == EXPECTED_ALL_OCCURRENCES,

        "external_occurrences_613":
            len(
                external_occurrences
            )
            == EXPECTED_EXTERNAL_OCCURRENCES,

        "per_target_occurrence_counts_exact":
            not count_mismatches,

        "all_occurrence_spans_roundtrip":
            all(
                document_text_match(
                    article_documents,
                    occurrence,
                )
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
                article_documents
            ),

        "all_occurrences":
            len(
                all_occurrences
            ),

        "external_occurrences":
            len(
                external_occurrences
            ),

        "self_occurrences":
            len(
                self_occurrences
            ),

        "all_targets":
            len(
                actual_all_targets
            ),

        "external_targets":
            len(
                actual_external_targets
            ),

        "missing_external_targets":
            missing_external_targets,

        "unexpected_external_targets":
            unexpected_external_targets,

        "missing_all_targets":
            missing_all_targets,

        "unexpected_all_targets":
            unexpected_all_targets,

        "count_mismatches":
            count_mismatches,

        "target_coverage_percent":
            target_coverage,

        "occurrence_coverage_percent":
            occurrence_coverage,

        "actual_external_counts":
            dict(
                sorted(
                    external_counts.items()
                )
            ),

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
    print("5. RESULT")
    print("=" * 120)

    print(
        "Summary:",
        SUMMARY_JSON,
    )

    print(
        "Overall:",
        "GREEN"
        if overall
        else "RED - engine coverage must be improved before Stage4 integration",
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if overall
        else 1
    )


def document_text_match(
    article_documents: list[dict],
    occurrence,
) -> bool:
    """Verify that occurrence provenance spans exactly match source text."""
    source_article = str(
        occurrence.source_article
    )

    for document in article_documents:
        metadata = document.get(
            "metadata",
            {},
        )

        if str(
            metadata.get(
                "Article_number",
                "",
            )
        ) != source_article:
            continue

        text = str(
            document.get(
                "text",
                "",
            )
        )

        return (
            text[
                occurrence.char_start:
                occurrence.char_end
            ]
            == occurrence.matched_text
        )

    return False


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
