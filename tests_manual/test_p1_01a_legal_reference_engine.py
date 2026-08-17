from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.legal_references import (
    LegalReferenceIdentity,
    canonicalize_celex,
    external_target_tuples,
    extract_reference_occurrences,
)


EXPECTED_EXTERNAL = {
    ("Regulation", 2010, 1093),
    ("Regulation", 2019, 2033),
    ("Directive", 2013, 36),
    ("Directive", 2019, 2034),
    ("Decision", 2021, 1753),
    ("Regulation", 2002, 1606),
}


def main() -> int:
    print("=" * 120)
    print("P1-01A - LEGAL REFERENCE ENGINE - ISOLATED GREEN TEST")
    print("=" * 120)

    text = (
        "The calculation shall comply with Regulation (EU) No 1093/2010. "
        "The subsidiary is subject to Regulation (EU) 2019/2033 and "
        "Directive (EU) 2019/2034. "
        "The competent authority shall also apply Directive 2013/36/EU. "
        "This provision refers to Decision (EU) 2021/1753 and "
        "Regulation (EC) No 1606/2002. "
        "For the source act itself, Regulation (EU) No 575/2013 applies. "
        "The same external act is mentioned again as "
        "Regulation (EU) No 1093/2010."
    )

    occurrences = extract_reference_occurrences(
        text,
        source_celex="02013R0575-20260626",
        source_article="255",
    )

    external_targets = external_target_tuples(
        occurrences
    )

    print()
    print("Occurrences:", len(occurrences))

    for occurrence in occurrences:
        print(
            occurrence.as_dict()
        )

    print()
    print(
        "External targets:",
        sorted(
            external_targets
        ),
    )

    explicit_text = (
        "The explicit identifier CELEX:32021D1753 remains supported."
    )

    explicit_occurrences = extract_reference_occurrences(
        explicit_text,
        source_celex="32013R0575",
        source_article="001",
    )

    negative_text = (
        "Article 1093/2010 is not a legal-act citation because no document "
        "type identifies the expression."
    )

    negative_occurrences = extract_reference_occurrences(
        negative_text,
        source_celex="32013R0575",
        source_article="001",
    )

    self_occurrences = [
        occurrence
        for occurrence in occurrences
        if occurrence.is_self_reference
    ]

    repeated_1093_occurrences = [
        occurrence
        for occurrence in occurrences
        if occurrence.target.celex
        == "32010R1093"
    ]

    span_roundtrip_ok = all(
        text[
            occurrence.char_start:
            occurrence.char_end
        ]
        == occurrence.matched_text
        for occurrence in occurrences
    )

    checks = {
        "canonical_base_celex":
            canonicalize_celex(
                "32013R0575"
            )
            == "32013R0575",

        "canonical_consolidated_celex":
            canonicalize_celex(
                "02013R0575-20260626"
            )
            == "32013R0575",

        "regulation_no_form":
            (
                "Regulation",
                2010,
                1093,
            )
            in external_targets,

        "regulation_year_first":
            (
                "Regulation",
                2019,
                2033,
            )
            in external_targets,

        "directive_parenthesized":
            (
                "Directive",
                2019,
                2034,
            )
            in external_targets,

        "directive_trailing_eu":
            (
                "Directive",
                2013,
                36,
            )
            in external_targets,

        "decision":
            (
                "Decision",
                2021,
                1753,
            )
            in external_targets,

        "legacy_ec_regulation":
            (
                "Regulation",
                2002,
                1606,
            )
            in external_targets,

        "all_expected_external_targets":
            external_targets
            == EXPECTED_EXTERNAL,

        "self_reference_detected":
            len(
                self_occurrences
            )
            == 1
            and self_occurrences[
                0
            ].target.celex
            == "32013R0575",

        "self_reference_filtered_from_external_targets":
            (
                "Regulation",
                2013,
                575,
            )
            not in external_targets,

        "duplicate_occurrences_preserved":
            len(
                repeated_1093_occurrences
            )
            == 2,

        "duplicate_target_deduplicated":
            len(
                [
                    target
                    for target in external_targets
                    if target
                    == (
                        "Regulation",
                        2010,
                        1093,
                    )
                ]
            )
            == 1,

        "explicit_celex_preserved":
            len(
                explicit_occurrences
            )
            == 1
            and explicit_occurrences[
                0
            ].target.celex
            == "32021D1753"
            and explicit_occurrences[
                0
            ].detection_pattern
            == "explicit_celex",

        "negative_article_fraction_not_detected":
            not negative_occurrences,

        "provenance_source_celex":
            all(
                occurrence.source_celex
                == "02013R0575-20260626"
                for occurrence in occurrences
            ),

        "provenance_source_article":
            all(
                occurrence.source_article
                == "255"
                for occurrence in occurrences
            ),

        "provenance_span_roundtrip":
            span_roundtrip_ok,

        "provenance_pattern_present":
            all(
                bool(
                    occurrence.detection_pattern
                )
                for occurrence in occurrences
            ),

        "identity_equality":
            LegalReferenceIdentity(
                "Regulation",
                2010,
                1093,
            )
            == LegalReferenceIdentity.from_celex(
                "32010R1093"
            ),
    }

    print()
    print("=" * 120)
    print("ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    print()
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
