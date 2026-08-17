from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load_engine():
    """Load the future production module without masking missing capability."""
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


def _collect_targets(occurrences: list[Any]) -> set[tuple]:
    """Collect all target addresses from an occurrence list."""
    targets = set()

    for occurrence in occurrences:
        targets.update(
            _target_tuples(
                occurrence
            )
        )

    return targets


def _collect_statuses(occurrences: list[Any]) -> set[str]:
    """Collect normalized resolution statuses."""
    return {
        str(
            getattr(
                occurrence,
                "resolution_status",
                "",
            )
        )
        for occurrence in occurrences
    }


def main() -> int:
    print("=" * 120)
    print("P1-03B1 - INTERNAL LEGAL ADDRESS ENGINE - CORRECTED FUNCTIONAL CONTRACT RED")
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
    print("2. HARNESS CORRECTION")
    print("=" * 120)

    print(
        "The previous P1-03B heading case mixed a Stage3 heading with a legitimate "
        "'this Article' reference."
    )

    print(
        "Corrected contract: the heading itself produces no internal-reference "
        "occurrence; 'this Article' is tested separately and resolves to the "
        "source Article."
    )

    print()
    print("=" * 120)
    print("3. TARGET CONTRACT")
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
            "this_article",
            "this Article -> source Article",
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
            "points (a) to (d) -> four point targets under the source Article",
        ),
        (
            "external_act_boundary",
            "Article 42 of Regulation (...) -> EXTERNAL_ACT, no current-act target",
        ),
        (
            "nested_external_boundary",
            "point (5) of Article 3(1) of Directive (...) -> EXTERNAL_ACT",
        ),
        (
            "heading_not_edge",
            "Stage3 heading alone -> no internal-reference occurrence",
        ),
        (
            "ambiguous_deictic_unresolved",
            "'that Article' without a proven antecedent -> UNRESOLVED",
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
        print("4. RESULT")
        print("=" * 120)

        print(
            "STATUS: RED AS EXPECTED - production internal legal-address API does not exist."
        )

        print(
            "Harness correction validated independently of production code."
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

    article_92 = (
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
    )

    article_92_1_a = (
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
    )

    source_100_paragraph_2 = (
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
    )

    source_100 = (
        "100",
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
    )

    source_6_paragraph_1a = (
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
    )

    article_447_point_h = (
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
    )

    cases = [
        {
            "name":
                "absolute_article",

            "text":
                "Institutions shall comply with Article 92.",

            "source_celex":
                "32013R0575",

            "source_article":
                "100",

            "expected_targets":
                {
                    article_92,
                },

            "expected_statuses":
                {
                    "RESOLVED",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "absolute_nested_article",

            "text":
                "The requirement in Article 92(1)(a) shall apply.",

            "source_celex":
                "32013R0575",

            "source_article":
                "100",

            "expected_targets":
                {
                    article_92_1_a,
                },

            "expected_statuses":
                {
                    "RESOLVED",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "relative_paragraph",

            "text":
                "The competent authority may apply paragraph 2 of this Article.",

            "source_celex":
                "32013R0575",

            "source_article":
                "100",

            "expected_targets":
                {
                    source_100_paragraph_2,
                },

            "expected_statuses":
                {
                    "RESOLVED",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "this_article",

            "text":
                "The institution shall comply with this Article.",

            "source_celex":
                "32013R0575",

            "source_article":
                "100",

            "expected_targets":
                {
                    source_100,
                },

            "expected_statuses":
                {
                    "RESOLVED",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "relative_point_with_article_anchor",

            "text":
                (
                    "The institutions referred to in paragraph 1a of this Article "
                    "shall comply with point (h) of Article 447."
                ),

            "source_celex":
                "32013R0575",

            "source_article":
                "6",

            "expected_targets":
                {
                    source_6_paragraph_1a,
                    article_447_point_h,
                },

            "expected_statuses":
                {
                    "RESOLVED",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "article_list",

            "text":
                "Institutions shall comply with Articles 89, 90 and 91.",

            "source_celex":
                "32013R0575",

            "source_article":
                "6",

            "expected_targets":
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

            "expected_statuses":
                {
                    "RESOLVED",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "article_range",

            "text":
                "The standards shall be adopted in accordance with Articles 10 to 14.",

            "source_celex":
                "32013R0575",

            "source_article":
                "4",

            "expected_targets":
                {
                    (
                        str(
                            number
                        ),
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                    )
                    for number in range(
                        10,
                        15,
                    )
                },

            "expected_statuses":
                {
                    "RESOLVED",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "paragraph_list",

            "text":
                "Competent authorities may apply paragraphs 1, 2 and 3 of this Article.",

            "source_celex":
                "32013R0575",

            "source_article":
                "8",

            "expected_targets":
                {
                    (
                        "8",
                        str(
                            number
                        ),
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                    )
                    for number in range(
                        1,
                        4,
                    )
                },

            "expected_statuses":
                {
                    "RESOLVED",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "point_range",

            "text":
                "The conditions in points (a) to (d) shall apply.",

            "source_celex":
                "32013R0575",

            "source_article":
                "100",

            "expected_targets":
                {
                    (
                        "100",
                        None,
                        None,
                        point,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                    )
                    for point in (
                        "a",
                        "b",
                        "c",
                        "d",
                    )
                },

            "expected_statuses":
                {
                    "RESOLVED",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "external_act_boundary",

            "text":
                (
                    "The Single Resolution Board established by Article 42 "
                    "of Regulation (EU) No 806/2014 shall cooperate."
                ),

            "source_celex":
                "32013R0575",

            "source_article":
                "2",

            "expected_targets":
                set(),

            "expected_statuses":
                {
                    "EXTERNAL_ACT",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "nested_external_boundary",

            "text":
                (
                    "The competent authorities as defined in point (5) of "
                    "Article 3(1) of Directive (EU) 2019/2034 shall act."
                ),

            "source_celex":
                "32013R0575",

            "source_article":
                "2",

            "expected_targets":
                set(),

            "expected_statuses":
                {
                    "EXTERNAL_ACT",
                },

            "expect_occurrences":
                True,
        },
        {
            "name":
                "heading_not_edge",

            "text":
                "### Article 100 : Synthetic title\nBody without an internal citation.",

            "source_celex":
                "32013R0575",

            "source_article":
                "100",

            "expected_targets":
                set(),

            "expected_statuses":
                set(),

            "expect_occurrences":
                False,
        },
        {
            "name":
                "ambiguous_deictic_unresolved",

            "text":
                "The conditions referred to in that Article shall apply.",

            "source_celex":
                "32013R0575",

            "source_article":
                "100",

            "expected_targets":
                set(),

            "expected_statuses":
                {
                    "UNRESOLVED",
                },

            "expect_occurrences":
                True,
        },
    ]

    print()
    print("=" * 120)
    print("4. FUNCTIONAL ASSERTIONS")
    print("=" * 120)

    checks = {}

    for case in cases:
        occurrences = extract(
            case[
                "text"
            ],
            source_celex=case[
                "source_celex"
            ],
            source_article=case[
                "source_article"
            ],
        )

        actual_targets = _collect_targets(
            occurrences
        )

        actual_statuses = _collect_statuses(
            occurrences
        )

        if case[
            "expect_occurrences"
        ]:
            occurrence_shape_ok = bool(
                occurrences
            )
        else:
            occurrence_shape_ok = (
                occurrences
                == []
            )

        passed = (
            occurrence_shape_ok
            and actual_targets
            == case[
                "expected_targets"
            ]
            and actual_statuses
            == case[
                "expected_statuses"
            ]
        )

        checks[
            case[
                "name"
            ]
        ] = passed

        print(
            f"{case['name']} => {'PASS' if passed else 'FAIL'}"
        )

        if not passed:
            print(
                "  expected targets:",
                sorted(
                    case[
                        "expected_targets"
                    ]
                ),
            )

            print(
                "  actual targets  :",
                sorted(
                    actual_targets
                ),
            )

            print(
                "  expected status :",
                sorted(
                    case[
                        "expected_statuses"
                    ]
                ),
            )

            print(
                "  actual statuses :",
                sorted(
                    actual_statuses
                ),
            )

            print(
                "  occurrences     :",
                len(
                    occurrences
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
    print("5. RESULT")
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
