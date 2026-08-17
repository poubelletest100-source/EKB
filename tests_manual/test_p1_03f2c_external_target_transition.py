from __future__ import annotations

from collections import Counter
import importlib.util
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as current_legal_addresses


BASELINE_LEGAL_ADDRESSES = (
    ROOT
    / "checkpoints"
    / "p1_03e_green_20260815"
    / "modules"
    / "legal_addresses.py"
)

ORACLE_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03f2_external_target_contract_red.py"
)


def load_module(
    path: Path,
    name: str,
):
    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load module: {path}"
        )

    module = importlib.util.module_from_spec(
        spec
    )

    sys.modules[
        name
    ] = module

    spec.loader.exec_module(
        module
    )

    return module


def overlaps(
    occurrence,
    start: int,
    end: int,
) -> bool:
    return not (
        occurrence.char_end
        <= start
        or end
        <= occurrence.char_start
    )


def main() -> int:
    print("=" * 120)
    print("P1-03F2C - EXTERNAL TARGET BINDING - BASELINE TO GREEN TRANSITION")
    print("=" * 120)

    if not BASELINE_LEGAL_ADDRESSES.exists():
        print(
            f"ERROR: baseline checkpoint missing: {BASELINE_LEGAL_ADDRESSES}"
        )
        return 2

    if not ORACLE_TEST.exists():
        print(
            f"ERROR: validated F2 oracle test missing: {ORACLE_TEST}"
        )
        return 2

    baseline = load_module(
        BASELINE_LEGAL_ADDRESSES,
        "legal_addresses_p1_03e_f2_baseline",
    )

    oracle = load_module(
        ORACLE_TEST,
        "p1_03f2_validated_oracle",
    )

    articles = oracle.parse_articles()

    baseline_total = 0
    current_total = 0

    that_rows = []
    coordinated_rows = []
    this_rows = []

    for document in articles:
        metadata = document.get(
            "metadata",
            {},
        )

        source_article = oracle.normalize_article(
            str(
                metadata.get(
                    "Article_number",
                    "",
                )
            )
        )

        host_celex = "32013R0575"

        text = str(
            document.get(
                "text",
                "",
            )
        )

        legal_scopes = document.get(
            "legal_scopes",
            [],
        )

        before = baseline.extract_internal_reference_occurrences(
            text,
            source_celex=host_celex,
            source_article=source_article,
            legal_scopes=legal_scopes,
        )

        after = current_legal_addresses.extract_internal_reference_occurrences(
            text,
            source_celex=host_celex,
            source_article=source_article,
            legal_scopes=legal_scopes,
        )

        baseline_total += len(
            before
        )

        current_total += len(
            after
        )

        for regex in (
            oracle.THAT_EXTERNAL_RE,
            oracle.NESTED_THAT_EXTERNAL_RE,
        ):
            for match in regex.finditer(
                text
            ):
                effective_source = oracle.effective_source_for_span(
                    host_celex=host_celex,
                    legal_scopes=legal_scopes,
                    start=match.start(),
                    end=match.end(),
                )

                expected_target = oracle.resolve_that_target(
                    text,
                    candidate_start=match.start(),
                    act_type=match.group(
                        "act_type"
                    ),
                    source_article=source_article,
                    effective_source_celex=effective_source,
                )

                before_overlaps = [
                    occurrence
                    for occurrence in before
                    if overlaps(
                        occurrence,
                        match.start(),
                        match.end(),
                    )
                ]

                after_overlaps = [
                    occurrence
                    for occurrence in after
                    if overlaps(
                        occurrence,
                        match.start(),
                        match.end(),
                    )
                ]

                that_rows.append(
                    {
                        "source_article":
                            source_article,

                        "matched_text":
                            match.group(
                                0
                            ),

                        "expected_target":
                            expected_target,

                        "effective_source":
                            effective_source,

                        "before":
                            before_overlaps,

                        "after":
                            after_overlaps,
                    }
                )

        for match in oracle.COORDINATED_EXTERNAL_RE.finditer(
            text
        ):
            effective_source = oracle.effective_source_for_span(
                host_celex=host_celex,
                legal_scopes=legal_scopes,
                start=match.start(),
                end=match.end(),
            )

            expected_target = oracle.resolve_coordinated_target(
                text,
                start=match.start(),
                end=match.end(),
                source_article=source_article,
                effective_source_celex=effective_source,
            )

            coordinated_rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "expected_target":
                        expected_target,

                    "before":
                        [
                            occurrence
                            for occurrence in before
                            if overlaps(
                                occurrence,
                                match.start(),
                                match.end(),
                            )
                        ],

                    "after":
                        [
                            occurrence
                            for occurrence in after
                            if overlaps(
                                occurrence,
                                match.start(),
                                match.end(),
                            )
                        ],
                }
            )

        for match in oracle.THIS_REGULATION_RE.finditer(
            text
        ):
            this_rows.append(
                {
                    "source_article":
                        source_article,

                    "matched_text":
                        match.group(
                            0
                        ),

                    "after":
                        [
                            occurrence
                            for occurrence in after
                            if overlaps(
                                occurrence,
                                match.start(),
                                match.end(),
                            )
                        ],
                }
            )

    that_distribution = Counter(
        row[
            "expected_target"
        ]
        for row in that_rows
    )

    coordinated_distribution = Counter(
        row[
            "expected_target"
        ]
        for row in coordinated_rows
    )

    baseline_that_resolved = sum(
        1
        for row in that_rows
        if any(
            occurrence.resolution_status
            == baseline.RESOLVED
            for occurrence in row[
                "before"
            ]
        )
    )

    current_that_resolved = sum(
        1
        for row in that_rows
        if any(
            occurrence.resolution_status
            == current_legal_addresses.RESOLVED
            for occurrence in row[
                "after"
            ]
        )
    )

    that_failures = [
        row
        for row in that_rows
        if (
            any(
                occurrence.resolution_status
                == current_legal_addresses.RESOLVED
                for occurrence in row[
                    "after"
                ]
            )
            or not any(
                (
                    occurrence.resolution_status
                    == current_legal_addresses.EXTERNAL_ACT
                    and occurrence.external_target_celex
                    == row[
                        "expected_target"
                    ]
                )
                for occurrence in row[
                    "after"
                ]
            )
        )
    ]

    baseline_coordinated_resolved = sum(
        1
        for row in coordinated_rows
        if any(
            occurrence.resolution_status
            == baseline.RESOLVED
            for occurrence in row[
                "before"
            ]
        )
    )

    current_coordinated_resolved = sum(
        1
        for row in coordinated_rows
        if any(
            occurrence.resolution_status
            == current_legal_addresses.RESOLVED
            for occurrence in row[
                "after"
            ]
        )
    )

    coordinated_failures = [
        row
        for row in coordinated_rows
        if (
            any(
                occurrence.resolution_status
                == current_legal_addresses.RESOLVED
                for occurrence in row[
                    "after"
                ]
            )
            or not any(
                (
                    occurrence.resolution_status
                    == current_legal_addresses.EXTERNAL_ACT
                    and occurrence.external_target_celex
                    == row[
                        "expected_target"
                    ]
                )
                for occurrence in row[
                    "after"
                ]
            )
        )
    ]

    this_failures = [
        row
        for row in this_rows
        if (
            not any(
                occurrence.resolution_status
                == current_legal_addresses.RESOLVED
                for occurrence in row[
                    "after"
                ]
            )
            or any(
                occurrence.external_target_celex
                for occurrence in row[
                    "after"
                ]
            )
        )
    ]

    article_520_that = [
        row
        for row in that_rows
        if row[
            "source_article"
        ]
        == "520"
    ]

    scope_target_split_ok = all(
        any(
            (
                occurrence.effective_scope_celex
                == "32012R0648"
                and occurrence.external_target_celex
                == "32013R0575"
            )
            for occurrence in row[
                "after"
            ]
        )
        for row in article_520_that
    )

    print()
    print("=" * 120)
    print("1. BASELINE -> CURRENT COUNTS")
    print("=" * 120)

    print(
        "Articles:",
        len(
            articles
        ),
    )

    print(
        "Baseline occurrences:",
        baseline_total,
    )

    print(
        "Current occurrences:",
        current_total,
    )

    print()
    print("=" * 120)
    print("2. 'OF THAT ...' TRANSITION")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            that_rows
        ),
    )

    print(
        "Baseline host-RESOLVED:",
        baseline_that_resolved,
    )

    print(
        "Current host-RESOLVED:",
        current_that_resolved,
    )

    print(
        "Target distribution:",
        dict(
            sorted(
                that_distribution.items()
            )
        ),
    )

    print(
        "Functional failures:",
        len(
            that_failures
        ),
    )

    print()
    print("=" * 120)
    print("3. COORDINATED EXTERNAL TRANSITION")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            coordinated_rows
        ),
    )

    print(
        "Baseline host-RESOLVED:",
        baseline_coordinated_resolved,
    )

    print(
        "Current host-RESOLVED:",
        current_coordinated_resolved,
    )

    print(
        "Target distribution:",
        dict(
            sorted(
                coordinated_distribution.items()
            )
        ),
    )

    print(
        "Functional failures:",
        len(
            coordinated_failures
        ),
    )

    print()
    print("=" * 120)
    print("4. 'OF THIS REGULATION' PROTECTION")
    print("=" * 120)

    print(
        "Candidates:",
        len(
            this_rows
        ),
    )

    print(
        "Failures:",
        len(
            this_failures
        ),
    )

    checks = {
        "articles_737":
            len(
                articles
            )
            == 737,

        "occurrence_count_preserved_4739":
            baseline_total
            == current_total
            == 4739,

        "that_candidates_37":
            len(
                that_rows
            )
            == 37,

        "that_baseline_resolved_29":
            baseline_that_resolved
            == 29,

        "that_current_resolved_0":
            current_that_resolved
            == 0,

        "that_distribution_exact":
            that_distribution
            == Counter(
                {
                    "32009L0138": 8,
                    "32010R1093": 2,
                    "32012R0648": 7,
                    "32013L0036": 3,
                    "32013R0575": 8,
                    "32014L0059": 4,
                    "32014R0909": 2,
                    "32019L2162": 3,
                }
            ),

        "that_all_targeted_correctly":
            not that_failures,

        "coordinated_candidates_8":
            len(
                coordinated_rows
            )
            == 8,

        "coordinated_baseline_resolved_8":
            baseline_coordinated_resolved
            == 8,

        "coordinated_current_resolved_0":
            current_coordinated_resolved
            == 0,

        "coordinated_distribution_exact":
            coordinated_distribution
            == Counter(
                {
                    "32006L0048": 1,
                    "32009R1060": 1,
                    "32013L0036": 1,
                    "32014L0059": 3,
                    "32014R0909": 2,
                }
            ),

        "coordinated_all_targeted_correctly":
            not coordinated_failures,

        "article_520_scope_vs_target_split":
            scope_target_split_ok,

        "this_regulation_candidates_90":
            len(
                this_rows
            )
            == 90,

        "this_regulation_all_protected":
            not this_failures,
    }

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    if that_failures:
        print()
        print(
            "That failures:",
            [
                {
                    "source_article":
                        row[
                            "source_article"
                        ],

                    "matched_text":
                        row[
                            "matched_text"
                        ],

                    "expected_target":
                        row[
                            "expected_target"
                        ],

                    "after":
                        [
                            occurrence.as_dict()
                            for occurrence in row[
                                "after"
                            ]
                        ],
                }
                for row in that_failures[
                    :20
                ]
            ],
        )

    if coordinated_failures:
        print()
        print(
            "Coordinated failures:",
            [
                {
                    "source_article":
                        row[
                            "source_article"
                        ],

                    "matched_text":
                        row[
                            "matched_text"
                        ],

                    "expected_target":
                        row[
                            "expected_target"
                        ],

                    "after":
                        [
                            occurrence.as_dict()
                            for occurrence in row[
                                "after"
                            ]
                        ],
                }
                for row in coordinated_failures[
                    :20
                ]
            ],
        )

    overall = all(
        checks.values()
    )

    print()
    print("=" * 120)
    print("6. RESULT")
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
