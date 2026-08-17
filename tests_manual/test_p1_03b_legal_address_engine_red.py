from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load_engine():
    """Load the future production module without hiding missing capability."""
    try:
        return importlib.import_module(
            "modules.legal_addresses"
        )
    except ModuleNotFoundError:
        return None


def _address_tuple(address: Any) -> tuple:
    """Normalize the future address object for stable contract assertions."""
    if address is None:
        return ()

    fields = (
        "article",
        "paragraph",
        "subparagraph",
        "point",
        "subpoint",
        "part",
        "title",
        "chapter",
        "section",
        "annex",
    )

    return tuple(
        getattr(
            address,
            field,
            None,
        )
        for field in fields
    )


def _target_tuples(occurrence: Any) -> set[tuple]:
    """Return normalized target-address tuples from one occurrence."""
    targets = getattr(
        occurrence,
        "targets",
        (),
    )

    return {
        _address_tuple(
            target
        )
        for target in targets
    }


def main() -> int:
    print("=" * 120)
    print("P1-03B - INTERNAL LEGAL ADDRESS ENGINE - FUNCTIONAL CONTRACT RED")
    print("=" * 120)

    engine = _load_engine()

    print()
    print("=" * 120)
    print("1. CURRENT CAPABILITY")
    print("=" * 120)

    module_exists = (
        engine
        is not None
    )

    required_names = (
        "LegalAddress",
        "InternalReferenceOccurrence",
        "extract_internal_reference_occurrences",
    )

    api_presence = {
        name:
            (
                module_exists
                and hasattr(
                    engine,
                    name,
                )
            )
        for name in required_names
    }

    print(
        "modules.legal_addresses exists:",
        module_exists,
    )

    for name, present in api_presence.items():
        print(
            f"{name}: {present}"
        )

    print()
    print("=" * 120)
    print("2. TARGET CONTRACT")
    print("=" * 120)

    contract = [
        (
            "absolute_article",
            "Article 92 -> current act / Article 92",
        ),
        (
            "absolute_nested_article",
            "Article 92(1)(a) -> Article 92 / paragraph 1 / point a",
        ),
        (
            "relative_paragraph",
            "paragraph 2 of this Article -> source Article / paragraph 2",
        ),
        (
            "relative_point_with_article_anchor",
            "point (h) of Article 447 -> Article 447 / point h",
        ),
        (
            "article_list",
            "Articles 89, 90 and 91 -> three target Articles",
        ),
        (
            "article_range",
            "Articles 10 to 14 -> Articles 10, 11, 12, 13, 14",
        ),
        (
            "paragraph_list",
            "paragraphs 1, 2 and 3 of this Article -> three targets",
        ),
        (
            "point_range",
            "points (a) to (d) -> points a, b, c, d",
        ),
        (
            "external_act_boundary",
            "Article 42 of Regulation (...) must not become a current-CRR edge",
        ),
        (
            "nested_external_boundary",
            "point (5) of Article 3(1) of Directive (...) must remain external",
        ),
        (
            "heading_not_edge",
            "Stage3 heading '### Article X ...' identifies source node, not a reference edge",
        ),
        (
            "ambiguous_deictic_unresolved",
            "'that Article' without a proven antecedent must be UNRESOLVED, not guessed",
        ),
    ]

    for key, description in contract:
        print(
            f"{key}: {description}"
        )

    if not (
        module_exists
        and all(
            api_presence.values()
        )
    ):
        print()
        print("=" * 120)
        print("3. RESULT")
        print("=" * 120)

        print(
            "STATUS: RED AS EXPECTED - production internal legal-address API does not exist."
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

    extract = engine.extract_internal_reference_occurrences

    cases = []

    cases.append(
        (
            "absolute_article",
            "Institutions shall comply with Article 92.",
            "32013R0575",
            "100",
            {
                (
                    "92",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
            },
            "RESOLVED",
        )
    )

    cases.append(
        (
            "absolute_nested_article",
            "The requirement in Article 92(1)(a) shall apply.",
            "32013R0575",
            "100",
            {
                (
                    "92",
                    "1",
                    None,
                    "a",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
            },
            "RESOLVED",
        )
    )

    cases.append(
        (
            "relative_paragraph",
            "The competent authority may apply paragraph 2 of this Article.",
            "32013R0575",
            "100",
            {
                (
                    "100",
                    "2",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
            },
            "RESOLVED",
        )
    )

    cases.append(
        (
            "relative_point_with_article_anchor",
            "The institutions referred to in paragraph 1a of this Article shall comply with point (h) of Article 447.",
            "32013R0575",
            "6",
            {
                (
                    "6",
                    "1a",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "447",
                    None,
                    None,
                    "h",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
            },
            "RESOLVED",
        )
    )

    cases.append(
        (
            "article_list",
            "Institutions shall comply with Articles 89, 90 and 91.",
            "32013R0575",
            "6",
            {
                (
                    "89",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "90",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "91",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
            },
            "RESOLVED",
        )
    )

    cases.append(
        (
            "article_range",
            "The standards shall be adopted in accordance with Articles 10 to 14.",
            "32013R0575",
            "4",
            {
                (
                    "10",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "11",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "12",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "13",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "14",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
            },
            "RESOLVED",
        )
    )

    cases.append(
        (
            "paragraph_list",
            "Competent authorities may apply paragraphs 1, 2 and 3 of this Article.",
            "32013R0575",
            "8",
            {
                (
                    "8",
                    "1",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "8",
                    "2",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "8",
                    "3",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
            },
            "RESOLVED",
        )
    )

    cases.append(
        (
            "point_range",
            "The conditions in points (a) to (d) shall apply.",
            "32013R0575",
            "100",
            {
                (
                    "100",
                    None,
                    None,
                    "a",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "100",
                    None,
                    None,
                    "b",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "100",
                    None,
                    None,
                    "c",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "100",
                    None,
                    None,
                    "d",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ),
            },
            "RESOLVED",
        )
    )

    cases.append(
        (
            "external_act_boundary",
            "The Single Resolution Board established by Article 42 of Regulation (EU) No 806/2014 shall cooperate.",
            "32013R0575",
            "2",
            set(),
            "EXTERNAL_ACT",
        )
    )

    cases.append(
        (
            "nested_external_boundary",
            "The competent authorities as defined in point (5) of Article 3(1) of Directive (EU) 2019/2034 shall act.",
            "32013R0575",
            "2",
            set(),
            "EXTERNAL_ACT",
        )
    )

    cases.append(
        (
            "heading_not_edge",
            "### Article 100 : Synthetic title\nThe institution shall comply with this Article.",
            "32013R0575",
            "100",
            set(),
            "SOURCE_HEADING_ONLY",
        )
    )

    cases.append(
        (
            "ambiguous_deictic_unresolved",
            "The conditions referred to in that Article shall apply.",
            "32013R0575",
            "100",
            set(),
            "UNRESOLVED",
        )
    )

    print()
    print("=" * 120)
    print("3. FUNCTIONAL ASSERTIONS")
    print("=" * 120)

    checks = {}

    for (
        case_name,
        text,
        source_celex,
        source_article,
        expected_targets,
        expected_status,
    ) in cases:
        occurrences = extract(
            text,
            source_celex=source_celex,
            source_article=source_article,
        )

        actual_targets = set()

        statuses = set()

        for occurrence in occurrences:
            actual_targets.update(
                _target_tuples(
                    occurrence
                )
            )

            statuses.add(
                getattr(
                    occurrence,
                    "resolution_status",
                    None,
                )
            )

        if expected_status in {
            "EXTERNAL_ACT",
            "UNRESOLVED",
            "SOURCE_HEADING_ONLY",
        }:
            passed = (
                actual_targets
                == expected_targets
                and expected_status
                in statuses
            )
        else:
            passed = (
                actual_targets
                == expected_targets
                and statuses
                == {
                    expected_status,
                }
            )

        checks[
            case_name
        ] = passed

        print(
            f"{case_name} => {'PASS' if passed else 'FAIL'}"
        )

        if not passed:
            print(
                "  expected targets:",
                sorted(
                    expected_targets
                ),
            )

            print(
                "  actual targets  :",
                sorted(
                    actual_targets
                ),
            )

            print(
                "  statuses        :",
                sorted(
                    str(
                        value
                    )
                    for value in statuses
                ),
            )

    provenance_text = (
        "The requirement in Article 92(1)(a) shall apply."
    )

    provenance_occurrences = extract(
        provenance_text,
        source_celex="32013R0575",
        source_article="100",
    )

    provenance_ok = (
        len(
            provenance_occurrences
        )
        == 1
        and provenance_occurrences[
            0
        ].matched_text
        == "Article 92(1)(a)"
        and provenance_text[
            provenance_occurrences[
                0
            ].char_start:
            provenance_occurrences[
                0
            ].char_end
        ]
        == provenance_occurrences[
            0
        ].matched_text
        and provenance_occurrences[
            0
        ].source_celex
        == "32013R0575"
        and provenance_occurrences[
            0
        ].source_article
        == "100"
    )

    checks[
        "occurrence_provenance"
    ] = provenance_ok

    print(
        f"occurrence_provenance => {'PASS' if provenance_ok else 'FAIL'}"
    )

    overall = all(
        checks.values()
    )

    print()
    print("=" * 120)
    print("4. RESULT")
    print("=" * 120)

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
