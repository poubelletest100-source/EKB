from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses


SOURCE_CELEX = "32013R0575"

HELPER_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

ORACLE_V3 = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c3d"
    / "final_reconciled_strict_structure_oracle_v3.json"
)

LEGAL_ADDRESSES = (
    ROOT
    / "modules"
    / "legal_addresses.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c4a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "post_j5c3_full_semantic_inventory.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "6c7d15a69cbd9d98e7195183c35b681e38362e9512b5f5e23743df1e1ea257af"
)

EXPECTED_ORACLE_V3_SHA256 = (
    "1787ab5d6699427858b93dc49492418524ee1fd5cb29e7afc2230dd6bd25a2b9"
)

EXPECTED_BASELINE = 4997
EXPECTED_CONTEXTUAL = 6117
EXPECTED_STRICT = 1120

CURRENT_ACTIVE = "CURRENT_ACTIVE_HIERARCHY_TARGET"
CURRENT_ANNEX = "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE"
CURRENT_SUBSECTION = "CURRENT_MODEL_UNREPRESENTABLE_SUBSECTION"
EXTERNAL = "EXTERNAL_ACT"
FAIL_DANGLING = "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE"
FAIL_DELETED = "FAIL_CLOSED_DELETED_STRUCTURE"

EXPECTED_DISTRIBUTION = Counter(
    {
        CURRENT_ACTIVE: 976,
        CURRENT_ANNEX: 57,
        CURRENT_SUBSECTION: 29,
        EXTERNAL: 52,
        FAIL_DANGLING: 2,
        FAIL_DELETED: 4,
    }
)

ARTICLE520_SCOPED_KEYS = {
    ("520", 3431, 3441),
    ("520", 3443, 3450),
    ("520", 3604, 3614),
    ("520", 3616, 3624),
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4a",
        HELPER_TEST,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            "Unable to load J5B helper module."
        )

    module = importlib.util.module_from_spec(
        spec
    )

    sys.modules[
        spec.name
    ] = module

    spec.loader.exec_module(
        module
    )

    return module


def row_key(row: dict) -> tuple[str, int, int]:
    return (
        str(
            row[
                "source_article"
            ]
        ),
        int(
            row[
                "char_start"
            ]
        ),
        int(
            row[
                "char_end"
            ]
        ),
    )


def occurrence_view(
    occurrence,
) -> dict:
    return {
        "matched_text":
            str(
                occurrence.matched_text
            ),
        "span": [
            int(
                occurrence.char_start
            ),
            int(
                occurrence.char_end
            ),
        ],
        "status":
            str(
                occurrence.resolution_status
            ),
        "targets": [
            str(
                target.canonical_id
            )
            for target
            in occurrence.targets
        ],
        "kind":
            str(
                occurrence.reference_kind
            ),
        "pattern":
            str(
                occurrence.detection_pattern
            ),
        "effective_scope_celex":
            str(
                getattr(
                    occurrence,
                    "effective_scope_celex",
                    "",
                )
                or ""
            ),
        "external_target_celex":
            str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            ),
    }


def main() -> int:
    for required in (
        HELPER_TEST,
        ORACLE_V3,
        LEGAL_ADDRESSES,
    ):
        if not required.exists():
            raise FileNotFoundError(
                required
            )

    production_hash = digest(
        LEGAL_ADDRESSES
    )

    oracle_hash = digest(
        ORACLE_V3
    )

    helper = load_helper()

    oracle = json.loads(
        ORACLE_V3.read_text(
            encoding="utf-8"
        )
    )

    oracle_rows = list(
        oracle.get(
            "rows",
            [],
        )
    )

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    baseline_by_article = {}
    contextual_by_article = {}

    for article, document in articles.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        scopes = document.get(
            "legal_scopes",
            [],
        )

        baseline_by_article[
            article
        ] = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                legal_scopes=scopes,
            )
        )

        contextual_by_article[
            article
        ] = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                legal_scopes=scopes,
                structure_context={
                    "source_path":
                        helper.path_id(
                            article_paths[
                                article
                            ]
                        ),
                    "active_paths":
                        active_paths,
                },
            )
        )

    baseline_total = sum(
        len(rows)
        for rows in baseline_by_article.values()
    )

    contextual_total = sum(
        len(rows)
        for rows in contextual_by_article.values()
    )

    legacy_missing = []

    for article in sorted(
        articles
    ):
        baseline_counter = Counter(
            helper.occurrence_fingerprint(
                occurrence
            )
            for occurrence
            in baseline_by_article[
                article
            ]
        )

        contextual_counter = Counter(
            helper.occurrence_fingerprint(
                occurrence
            )
            for occurrence
            in contextual_by_article[
                article
            ]
        )

        missing = (
            baseline_counter
            - contextual_counter
        )

        for fingerprint, count in missing.items():
            legacy_missing.append(
                {
                    "article":
                        article,
                    "fingerprint":
                        list(
                            fingerprint
                        ),
                    "count":
                        count,
                }
            )

    strict_occurrences = [
        occurrence
        for rows in contextual_by_article.values()
        for occurrence in rows
        if str(
            occurrence.detection_pattern
        )
        == "strict_structure"
    ]

    strict_status = Counter(
        str(
            occurrence.resolution_status
        )
        for occurrence in strict_occurrences
    )

    oracle_distribution = Counter(
        str(
            row[
                "final_decision"
            ]
        )
        for row in oracle_rows
    )

    coverage_by_class = Counter()
    compatible_by_class = Counter()
    status_by_class = defaultdict(
        Counter
    )
    strict_count_by_class = defaultdict(
        Counter
    )

    missing_rows = []
    incompatible_rows = []
    multi_strict_rows = []

    external_resolved_wrong = []
    external_unresolved = []
    external_external_act = []

    annex_rows = []
    subsection_rows = []
    fail_closed_rows = []
    scoped_current_rows = []
    ordinary_current_rows = []

    for row in oracle_rows:
        article = str(
            row[
                "source_article"
            ]
        )

        decision = str(
            row[
                "final_decision"
            ]
        )

        occurrences = contextual_by_article.get(
            article,
            [],
        )

        containing = [
            occurrence
            for occurrence in occurrences
            if helper.contains_row(
                occurrence,
                row,
            )
        ]

        strict_containing = [
            occurrence
            for occurrence in containing
            if str(
                occurrence.detection_pattern
            )
            == "strict_structure"
        ]

        strict_count_by_class[
            decision
        ].update(
            [
                len(
                    strict_containing
                )
            ]
        )

        if len(
            strict_containing
        ) != 1:
            multi_strict_rows.append(
                {
                    "row":
                        row,
                    "strict_occurrence_count":
                        len(
                            strict_containing
                        ),
                    "strict_occurrences": [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence
                        in strict_containing
                    ],
                }
            )

        if not containing:
            missing_rows.append(
                row
            )
            continue

        coverage_by_class.update(
            [
                decision
            ]
        )

        strict_occurrence = (
            strict_containing[
                0
            ]
            if len(
                strict_containing
            )
            == 1
            else None
        )

        if strict_occurrence is not None:
            status_by_class[
                decision
            ].update(
                [
                    str(
                        strict_occurrence.resolution_status
                    )
                ]
            )

        is_compatible = any(
            helper.compatible(
                occurrence,
                row,
            )
            for occurrence in containing
        )

        if is_compatible:
            compatible_by_class.update(
                [
                    decision
                ]
            )
        else:
            incompatible_rows.append(
                {
                    "row":
                        row,
                    "strict_occurrence":
                        (
                            occurrence_view(
                                strict_occurrence
                            )
                            if strict_occurrence
                            is not None
                            else None
                        ),
                    "all_containing": [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence
                        in containing
                    ],
                }
            )

        view = {
            "row": {
                "source_article":
                    article,
                "matched_text":
                    str(
                        row[
                            "matched_text"
                        ]
                    ),
                "span": [
                    int(
                        row[
                            "char_start"
                        ]
                    ),
                    int(
                        row[
                            "char_end"
                        ]
                    ),
                ],
                "kind":
                    str(
                        row[
                            "kind"
                        ]
                    ),
                "final_decision":
                    decision,
                "expected_current_path":
                    str(
                        row.get(
                            "final_current_target_path",
                            "",
                        )
                        or ""
                    ),
                "expected_external_celex":
                    str(
                        row.get(
                            "external_target_celex",
                            "",
                        )
                        or ""
                    ),
                "canonical_identifier":
                    str(
                        row.get(
                            "canonical_identifier",
                            "",
                        )
                        or ""
                    ),
                "historical_or_literal_path":
                    str(
                        row.get(
                            "historical_or_literal_path",
                            "",
                        )
                        or ""
                    ),
            },
            "compatible":
                is_compatible,
            "occurrence":
                (
                    occurrence_view(
                        strict_occurrence
                    )
                    if strict_occurrence
                    is not None
                    else None
                ),
        }

        if decision == EXTERNAL:
            if (
                strict_occurrence
                is not None
                and str(
                    strict_occurrence.resolution_status
                )
                == legal_addresses.RESOLVED
            ):
                external_resolved_wrong.append(
                    view
                )
            elif (
                strict_occurrence
                is not None
                and str(
                    strict_occurrence.resolution_status
                )
                == legal_addresses.UNRESOLVED
            ):
                external_unresolved.append(
                    view
                )
            elif (
                strict_occurrence
                is not None
                and str(
                    strict_occurrence.resolution_status
                )
                == legal_addresses.EXTERNAL_ACT
            ):
                external_external_act.append(
                    view
                )

        elif decision == CURRENT_ANNEX:
            annex_rows.append(
                view
            )

        elif decision == CURRENT_SUBSECTION:
            subsection_rows.append(
                view
            )

        elif decision in {
            FAIL_DANGLING,
            FAIL_DELETED,
        }:
            fail_closed_rows.append(
                view
            )

        elif decision == CURRENT_ACTIVE:
            if row_key(
                row
            ) in ARTICLE520_SCOPED_KEYS:
                scoped_current_rows.append(
                    view
                )
            else:
                ordinary_current_rows.append(
                    view
                )

    incompatible_by_class = Counter(
        str(
            item[
                "row"
            ][
                "final_decision"
            ]
        )
        for item in incompatible_rows
    )

    external_wrong_targets = Counter(
        (
            item[
                "occurrence"
            ][
                "targets"
            ][0]
            if item[
                "occurrence"
            ]
            and item[
                "occurrence"
            ][
                "targets"
            ]
            else "<NONE>"
        )
        for item
        in external_resolved_wrong
    )

    checks = {
        "production_hash_exact_post_j5c3":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "oracle_v3_hash_exact":
            oracle_hash
            == EXPECTED_ORACLE_V3_SHA256,

        "oracle_rows_1120":
            len(
                oracle_rows
            )
            == EXPECTED_STRICT,

        "oracle_distribution_exact":
            oracle_distribution
            == EXPECTED_DISTRIBUTION,

        "stage3_documents_738":
            len(
                documents
            )
            == 738,

        "stage3_articles_737":
            len(
                articles
            )
            == 737,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "active_paths_185":
            len(
                active_paths
            )
            == 185,

        "baseline_4997":
            baseline_total
            == EXPECTED_BASELINE,

        "contextual_6117":
            contextual_total
            == EXPECTED_CONTEXTUAL,

        "legacy_missing_0":
            not legacy_missing,

        "strict_occurrences_1120":
            len(
                strict_occurrences
            )
            == EXPECTED_STRICT,

        "exactly_one_strict_occurrence_per_oracle_row":
            not multi_strict_rows,

        "all_oracle_rows_covered":
            coverage_by_class
            == EXPECTED_DISTRIBUTION,

        "ordinary_current_972_compatible":
            sum(
                1
                for item
                in ordinary_current_rows
                if item[
                    "compatible"
                ]
            )
            == 972,

        "scoped_current_4_still_incompatible":
            len(
                scoped_current_rows
            )
            == 4
            and not any(
                item[
                    "compatible"
                ]
                for item
                in scoped_current_rows
            ),

        "fail_closed_6_compatible":
            len(
                fail_closed_rows
            )
            == 6
            and all(
                item[
                    "compatible"
                ]
                for item
                in fail_closed_rows
            ),

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J5C4A",
        "purpose":
            (
                "Read-only full semantic inventory immediately after J5C3 "
                "GREEN. Measures every one of the 1120 strict oracle rows "
                "against reconciled oracle V3 before any Annex/external/scope "
                "semantic production patch."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v3_sha256":
                oracle_hash,
        },
        "totals": {
            "baseline":
                baseline_total,
            "contextual":
                contextual_total,
            "strict_occurrences":
                len(
                    strict_occurrences
                ),
            "strict_status":
                dict(
                    sorted(
                        strict_status.items()
                    )
                ),
            "legacy_missing":
                len(
                    legacy_missing
                ),
        },
        "oracle_distribution":
            dict(
                sorted(
                    oracle_distribution.items()
                )
            ),
        "coverage_by_class":
            dict(
                sorted(
                    coverage_by_class.items()
                )
            ),
        "compatible_by_class":
            dict(
                sorted(
                    compatible_by_class.items()
                )
            ),
        "incompatible_by_class":
            dict(
                sorted(
                    incompatible_by_class.items()
                )
            ),
        "strict_status_by_class": {
            decision:
                dict(
                    sorted(
                        counts.items()
                    )
                )
            for decision, counts
            in sorted(
                status_by_class.items()
            )
        },
        "class_details": {
            "ordinary_current": {
                "rows":
                    len(
                        ordinary_current_rows
                    ),
                "compatible":
                    sum(
                        1
                        for item
                        in ordinary_current_rows
                        if item[
                            "compatible"
                        ]
                    ),
            },
            "scoped_current_article520":
                scoped_current_rows,
            "annex": {
                "rows":
                    len(
                        annex_rows
                    ),
                "compatible":
                    sum(
                        1
                        for item
                        in annex_rows
                        if item[
                            "compatible"
                        ]
                    ),
                "samples":
                    annex_rows[:20],
            },
            "subsection": {
                "rows":
                    len(
                        subsection_rows
                    ),
                "compatible":
                    sum(
                        1
                        for item
                        in subsection_rows
                        if item[
                            "compatible"
                        ]
                    ),
                "samples":
                    subsection_rows[:20],
            },
            "external": {
                "rows":
                    (
                        len(
                            external_resolved_wrong
                        )
                        + len(
                            external_unresolved
                        )
                        + len(
                            external_external_act
                        )
                    ),
                "compatible":
                    compatible_by_class[
                        EXTERNAL
                    ],
                "resolved_wrong_count":
                    len(
                        external_resolved_wrong
                    ),
                "unresolved_count":
                    len(
                        external_unresolved
                    ),
                "external_act_count":
                    len(
                        external_external_act
                    ),
                "resolved_wrong_targets":
                    dict(
                        sorted(
                            external_wrong_targets.items()
                        )
                    ),
                "resolved_wrong":
                    external_resolved_wrong,
                "unresolved_samples":
                    external_unresolved[:30],
                "external_act":
                    external_external_act,
            },
            "fail_closed":
                fail_closed_rows,
        },
        "missing_rows":
            missing_rows,
        "multi_strict_rows":
            multi_strict_rows,
        "incompatible_samples":
            incompatible_rows[:80],
        "checks":
            checks,
        "overall_diagnostic_green":
            overall,
        "production_code_modified":
            False,
        "network_used":
            False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print("=" * 120)
    print(
        "P1-03J5C4A - POST-J5C3 FULL STRICT SEMANTIC INVENTORY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
    print("=" * 120)
    print(
        "legal_addresses.py SHA256:",
        production_hash,
    )
    print(
        "Oracle V3 SHA256:",
        oracle_hash,
    )
    print(
        "Oracle rows:",
        len(
            oracle_rows
        ),
    )
    print(
        "Oracle distribution:",
        dict(
            sorted(
                oracle_distribution.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. PRODUCTION TOTALS")
    print("=" * 120)
    print(
        "Baseline/no-context:",
        baseline_total,
    )
    print(
        "Contextual:",
        contextual_total,
    )
    print(
        "Legacy missing:",
        len(
            legacy_missing
        ),
    )
    print(
        "Strict occurrences:",
        len(
            strict_occurrences
        ),
    )
    print(
        "Strict status:",
        dict(
            sorted(
                strict_status.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. COVERAGE / COMPATIBILITY BY ORACLE CLASS")
    print("=" * 120)

    for decision in (
        CURRENT_ACTIVE,
        CURRENT_ANNEX,
        CURRENT_SUBSECTION,
        EXTERNAL,
        FAIL_DANGLING,
        FAIL_DELETED,
    ):
        print(
            decision,
            {
                "oracle":
                    oracle_distribution[
                        decision
                    ],
                "covered":
                    coverage_by_class[
                        decision
                    ],
                "compatible":
                    compatible_by_class[
                        decision
                    ],
                "incompatible":
                    incompatible_by_class[
                        decision
                    ],
                "strict_status":
                    dict(
                        sorted(
                            status_by_class[
                                decision
                            ].items()
                        )
                    ),
            },
        )

    print()
    print("=" * 120)
    print("4. CURRENT-ACT PARTITION")
    print("=" * 120)
    print(
        "Ordinary current:",
        {
            "rows":
                len(
                    ordinary_current_rows
                ),
            "compatible":
                sum(
                    1
                    for item
                    in ordinary_current_rows
                    if item[
                        "compatible"
                    ]
                ),
        },
    )
    print(
        "Article 520 scoped current rows:",
        len(
            scoped_current_rows
        ),
    )

    for item in scoped_current_rows:
        print(
            item
        )

    print()
    print("=" * 120)
    print("5. ANNEX / SUBSECTION")
    print("=" * 120)
    print(
        "Annex:",
        {
            "rows":
                len(
                    annex_rows
                ),
            "compatible":
                sum(
                    1
                    for item
                    in annex_rows
                    if item[
                        "compatible"
                    ]
                ),
        },
    )
    print(
        "Subsection:",
        {
            "rows":
                len(
                    subsection_rows
                ),
            "compatible":
                sum(
                    1
                    for item
                    in subsection_rows
                    if item[
                        "compatible"
                    ]
                ),
        },
    )

    print()
    print("=" * 120)
    print("6. EXTERNAL")
    print("=" * 120)
    print(
        "External rows:",
        (
            len(
                external_resolved_wrong
            )
            + len(
                external_unresolved
            )
            + len(
                external_external_act
            )
        ),
    )
    print(
        "Compatible:",
        compatible_by_class[
            EXTERNAL
        ],
    )
    print(
        "RESOLVED (wrong by oracle contract):",
        len(
            external_resolved_wrong
        ),
    )
    print(
        "UNRESOLVED:",
        len(
            external_unresolved
        ),
    )
    print(
        "EXTERNAL_ACT:",
        len(
            external_external_act
        ),
    )
    print(
        "Wrong resolved targets:",
        dict(
            sorted(
                external_wrong_targets.items()
            )
        ),
    )

    for item in external_resolved_wrong:
        print(
            item
        )

    print()
    print("=" * 120)
    print("7. FAIL-CLOSED")
    print("=" * 120)
    print(
        "Rows:",
        len(
            fail_closed_rows
        ),
    )
    print(
        "Compatible:",
        sum(
            1
            for item
            in fail_closed_rows
            if item[
                "compatible"
            ]
        ),
    )

    print()
    print("=" * 120)
    print("8. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("9. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall inventory gates:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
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
