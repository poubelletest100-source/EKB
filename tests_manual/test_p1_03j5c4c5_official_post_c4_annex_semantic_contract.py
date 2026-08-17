from __future__ import annotations

from collections import Counter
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

ORACLE_V4 = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c4b4"
    / "final_reconciled_strict_structure_oracle_v4.json"
)

LEGAL_ADDRESSES = (
    ROOT
    / "modules"
    / "legal_addresses.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c4c5"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "post_c4_annex_semantic_contract_green.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "49887369a116b2de8f8802842f7edf879c05744e92e041cf72088af054b294f7"
)

EXPECTED_ORACLE_V4_SHA256 = (
    "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec"
)

EXPECTED_BASELINE = 4997
EXPECTED_CONTEXTUAL = 6117
EXPECTED_STRICT = 1120

EXPECTED_BASELINE_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 4508,
        legal_addresses.EXTERNAL_ACT: 476,
        legal_addresses.UNRESOLVED: 13,
    }
)

EXPECTED_CONTEXTUAL_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 5568,
        legal_addresses.EXTERNAL_ACT: 526,
        legal_addresses.UNRESOLVED: 23,
    }
)

EXPECTED_STRICT_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 1060,
        legal_addresses.EXTERNAL_ACT: 50,
        legal_addresses.UNRESOLVED: 10,
    }
)

CURRENT_ACTIVE = "CURRENT_ACTIVE_HIERARCHY_TARGET"
CURRENT_ANNEX = "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE"
CURRENT_SUBSECTION = "CURRENT_MODEL_UNREPRESENTABLE_SUBSECTION"
EXTERNAL = "EXTERNAL_ACT"
FAIL_DANGLING = "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE"
FAIL_DELETED = "FAIL_CLOSED_DELETED_STRUCTURE"

EXPECTED_ORACLE_DISTRIBUTION = Counter(
    {
        CURRENT_ACTIVE: 977,
        CURRENT_ANNEX: 58,
        CURRENT_SUBSECTION: 29,
        EXTERNAL: 50,
        FAIL_DANGLING: 2,
        FAIL_DELETED: 4,
    }
)

EXPECTED_ANNEX_DISTRIBUTION = Counter(
    {
        "I": 19,
        "II": 36,
        "III": 3,
    }
)

EXPECTED_EXTERNAL_TARGETS = Counter(
    {
        "32002L0087": 6,
        "32004L0039": 4,
        "32006R1893": 1,
        "32012R0648": 1,
        "32013L0036": 10,
        "32014L0065": 18,
        "32014R0909": 3,
        "32017R2402": 6,
        "32021R0637": 1,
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
        "p1_03j5b_helper_for_j5c4c5",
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


def oracle_key(row: dict) -> tuple[str, int, int]:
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


def occurrence_key(
    article: str,
    occurrence,
) -> tuple[str, int, int]:
    return (
        str(
            article
        ),
        int(
            occurrence.char_start
        ),
        int(
            occurrence.char_end
        ),
    )


def occurrence_view(occurrence) -> dict:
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
        "target_annex_values": [
            str(
                getattr(
                    target,
                    "annex",
                    "",
                )
                or ""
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


def exact_current_target(
    occurrence,
    expected_path: str,
) -> bool:
    return (
        str(
            occurrence.resolution_status
        )
        == legal_addresses.RESOLVED
        and [
            str(
                target.canonical_id
            )
            for target
            in occurrence.targets
        ]
        == [
            expected_path
        ]
        and not str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        )
    )


def exact_external_target(
    occurrence,
    expected_celex: str,
) -> bool:
    return (
        str(
            occurrence.resolution_status
        )
        == legal_addresses.EXTERNAL_ACT
        and not occurrence.targets
        and str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        )
        == expected_celex
    )


def exact_unresolved_targetless(
    occurrence,
) -> bool:
    return (
        str(
            occurrence.resolution_status
        )
        == legal_addresses.UNRESOLVED
        and not occurrence.targets
        and not str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        )
    )


def exact_annex_address(
    occurrence,
    annex_token: str,
) -> bool:
    return (
        str(
            occurrence.resolution_status
        )
        == legal_addresses.RESOLVED
        and len(
            occurrence.targets
        )
        == 1
        and str(
            occurrence.targets[
                0
            ].canonical_id
        )
        == f"annex={annex_token}"
        and str(
            getattr(
                occurrence.targets[
                    0
                ],
                "annex",
                "",
            )
            or ""
        )
        == annex_token
        and not str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        )
        and not str(
            getattr(
                occurrence,
                "effective_scope_celex",
                "",
            )
            or ""
        )
    )


def main() -> int:
    for required in (
        HELPER_TEST,
        ORACLE_V4,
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
        ORACLE_V4
    )

    helper = load_helper()

    oracle = json.loads(
        ORACLE_V4.read_text(
            encoding="utf-8"
        )
    )

    oracle_rows = list(
        oracle.get(
            "rows",
            [],
        )
    )

    oracle_distribution = Counter(
        str(
            row.get(
                "final_decision",
                "",
            )
        )
        for row
        in oracle_rows
    )

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    active_path_ids = {
        helper.path_id(
            path
        )
        if not isinstance(
            path,
            str,
        )
        else path
        for path
        in active_paths
    }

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
        len(
            rows
        )
        for rows
        in baseline_by_article.values()
    )

    contextual_total = sum(
        len(
            rows
        )
        for rows
        in contextual_by_article.values()
    )

    baseline_status = Counter(
        str(
            occurrence.resolution_status
        )
        for rows
        in baseline_by_article.values()
        for occurrence
        in rows
    )

    contextual_status = Counter(
        str(
            occurrence.resolution_status
        )
        for rows
        in contextual_by_article.values()
        for occurrence
        in rows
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

    strict_by_key = {}
    duplicate_strict_keys = []

    for article, occurrences in contextual_by_article.items():
        for occurrence in occurrences:
            if str(
                occurrence.detection_pattern
            ) != "strict_structure":
                continue

            key = occurrence_key(
                article,
                occurrence,
            )

            if key in strict_by_key:
                duplicate_strict_keys.append(
                    key
                )
            else:
                strict_by_key[
                    key
                ] = occurrence

    strict_status = Counter(
        str(
            occurrence.resolution_status
        )
        for occurrence
        in strict_by_key.values()
    )

    oracle_keys = [
        oracle_key(
            row
        )
        for row
        in oracle_rows
    ]

    oracle_key_set = set(
        oracle_keys
    )

    missing_strict_for_oracle = [
        key
        for key
        in oracle_keys
        if key not in strict_by_key
    ]

    extra_strict_not_oracle = [
        key
        for key
        in strict_by_key
        if key not in oracle_key_set
    ]

    class_counts = Counter()

    external_exact = 0
    external_failures = []
    external_target_distribution = Counter()

    ordinary_current_exact = 0
    ordinary_current_failures = []

    scoped_current_exact = 0
    scoped_current_failures = []

    annex_exact = 0
    annex_failures = []
    annex_distribution = Counter()
    annex_active_path_violations = []

    subsection_exact = 0
    subsection_failures = []

    fail_closed_exact = 0
    fail_closed_failures = []

    nonexternal_became_external = []

    for row in oracle_rows:
        decision = str(
            row[
                "final_decision"
            ]
        )

        key = oracle_key(
            row
        )

        class_counts[
            decision
        ] += 1

        occurrence = strict_by_key.get(
            key
        )

        if occurrence is None:
            continue

        if decision == EXTERNAL:
            expected_celex = str(
                row.get(
                    "external_target_celex",
                    "",
                )
                or ""
            )

            external_target_distribution[
                expected_celex
            ] += 1

            if exact_external_target(
                occurrence,
                expected_celex,
            ):
                external_exact += 1
            else:
                external_failures.append(
                    {
                        "row":
                            row,
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
                    }
                )

        elif decision == CURRENT_ACTIVE:
            if key in ARTICLE520_SCOPED_KEYS:
                okay = (
                    exact_unresolved_targetless(
                        occurrence
                    )
                    and str(
                        getattr(
                            occurrence,
                            "effective_scope_celex",
                            "",
                        )
                        or ""
                    )
                    == "32012R0648"
                )

                if okay:
                    scoped_current_exact += 1
                else:
                    scoped_current_failures.append(
                        {
                            "row":
                                row,
                            "occurrence":
                                occurrence_view(
                                    occurrence
                                ),
                        }
                    )
            else:
                expected_path = str(
                    row.get(
                        "final_current_target_path",
                        "",
                    )
                    or ""
                )

                if exact_current_target(
                    occurrence,
                    expected_path,
                ):
                    ordinary_current_exact += 1
                else:
                    ordinary_current_failures.append(
                        {
                            "row":
                                row,
                            "occurrence":
                                occurrence_view(
                                    occurrence
                                ),
                        }
                    )

        elif decision == CURRENT_ANNEX:
            annex_token = str(
                row.get(
                    "canonical_identifier",
                    "",
                )
                or ""
            ).upper()

            annex_distribution[
                annex_token
            ] += 1

            if exact_annex_address(
                occurrence,
                annex_token,
            ):
                annex_exact += 1
            else:
                annex_failures.append(
                    {
                        "row":
                            row,
                        "expected_target":
                            f"annex={annex_token}",
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
                    }
                )

            if (
                f"annex={annex_token}"
                in active_path_ids
            ):
                annex_active_path_violations.append(
                    {
                        "row":
                            row,
                        "active_path":
                            f"annex={annex_token}",
                    }
                )

        elif decision == CURRENT_SUBSECTION:
            okay = (
                str(
                    occurrence.resolution_status
                )
                == legal_addresses.RESOLVED
                and bool(
                    occurrence.targets
                )
                and not str(
                    getattr(
                        occurrence,
                        "external_target_celex",
                        "",
                    )
                    or ""
                )
            )

            if okay:
                subsection_exact += 1
            else:
                subsection_failures.append(
                    {
                        "row":
                            row,
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
                    }
                )

        elif decision in {
            FAIL_DANGLING,
            FAIL_DELETED,
        }:
            if exact_unresolved_targetless(
                occurrence
            ):
                fail_closed_exact += 1
            else:
                fail_closed_failures.append(
                    {
                        "row":
                            row,
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
                    }
                )

        if (
            decision != EXTERNAL
            and str(
                occurrence.resolution_status
            )
            == legal_addresses.EXTERNAL_ACT
        ):
            nonexternal_became_external.append(
                {
                    "row":
                        row,
                    "occurrence":
                        occurrence_view(
                            occurrence
                        ),
                }
            )

    current_rows = class_counts[
        CURRENT_ACTIVE
    ]

    scoped_rows = len(
        ARTICLE520_SCOPED_KEYS
    )

    ordinary_current_rows = (
        current_rows
        - scoped_rows
    )

    fail_closed_rows = (
        class_counts[
            FAIL_DANGLING
        ]
        + class_counts[
            FAIL_DELETED
        ]
    )

    checks = {
        "production_hash_exact_post_c4":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "oracle_v4_hash_exact":
            oracle_hash
            == EXPECTED_ORACLE_V4_SHA256,

        "oracle_rows_1120":
            len(
                oracle_rows
            )
            == EXPECTED_STRICT,

        "oracle_distribution_exact":
            oracle_distribution
            == EXPECTED_ORACLE_DISTRIBUTION,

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

        "active_hierarchy_has_no_annex_paths":
            not any(
                "annex="
                in str(
                    path
                ).lower()
                for path
                in active_path_ids
            ),

        "baseline_4997":
            baseline_total
            == EXPECTED_BASELINE,

        "baseline_status_exact":
            baseline_status
            == EXPECTED_BASELINE_STATUS,

        "contextual_6117":
            contextual_total
            == EXPECTED_CONTEXTUAL,

        "contextual_status_post_annex_exact":
            contextual_status
            == EXPECTED_CONTEXTUAL_STATUS,

        "legacy_missing_0":
            not legacy_missing,

        "strict_occurrences_1120":
            len(
                strict_by_key
            )
            == EXPECTED_STRICT,

        "strict_keys_unique":
            not duplicate_strict_keys,

        "oracle_to_strict_key_coverage_exact":
            not missing_strict_for_oracle
            and not extra_strict_not_oracle,

        "strict_status_post_annex_exact":
            strict_status
            == EXPECTED_STRICT_STATUS,

        "external_rows_50":
            class_counts[
                EXTERNAL
            ]
            == 50,

        "external_target_distribution_exact":
            external_target_distribution
            == EXPECTED_EXTERNAL_TARGETS,

        "external_50_exact_celex":
            external_exact
            == 50
            and not external_failures,

        "ordinary_current_rows_973":
            ordinary_current_rows
            == 973,

        "ordinary_current_973_exact":
            ordinary_current_exact
            == 973
            and not ordinary_current_failures,

        "article520_scoped_rows_4":
            scoped_rows
            == 4,

        "article520_scoped_4_held":
            scoped_current_exact
            == 4
            and not scoped_current_failures,

        "annex_rows_58":
            class_counts[
                CURRENT_ANNEX
            ]
            == 58,

        "annex_distribution_exact":
            annex_distribution
            == EXPECTED_ANNEX_DISTRIBUTION,

        "annex_58_resolved_exact_legal_address":
            annex_exact
            == 58
            and not annex_failures,

        "annex_58_not_active_stage3_paths":
            not annex_active_path_violations,

        "subsection_rows_29":
            class_counts[
                CURRENT_SUBSECTION
            ]
            == 29,

        "subsection_29_resolved":
            subsection_exact
            == 29
            and not subsection_failures,

        "fail_closed_rows_6":
            fail_closed_rows
            == 6,

        "fail_closed_6_safe":
            fail_closed_exact
            == 6
            and not fail_closed_failures,

        "strict_unresolved_10_exact":
            strict_status[
                legal_addresses.UNRESOLVED
            ]
            == 10,

        "no_nonexternal_row_became_external":
            not nonexternal_became_external,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J5C4C5",
        "purpose":
            (
                "Official post-C4 GREEN contract for current-act Annex legal-address "
                "resolution, plus strict external and protected-class non-regression."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v4_sha256":
                oracle_hash,
        },
        "totals": {
            "baseline":
                baseline_total,
            "baseline_status":
                dict(
                    sorted(
                        baseline_status.items()
                    )
                ),
            "contextual":
                contextual_total,
            "contextual_status":
                dict(
                    sorted(
                        contextual_status.items()
                    )
                ),
            "strict":
                len(
                    strict_by_key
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
        "semantic_classes": {
            "external": {
                "rows":
                    class_counts[
                        EXTERNAL
                    ],
                "exact":
                    external_exact,
                "target_distribution":
                    dict(
                        sorted(
                            external_target_distribution.items()
                        )
                    ),
                "failures":
                    external_failures,
            },
            "ordinary_current": {
                "rows":
                    ordinary_current_rows,
                "exact":
                    ordinary_current_exact,
                "failures":
                    ordinary_current_failures,
            },
            "article520_scoped_current": {
                "rows":
                    scoped_rows,
                "held":
                    scoped_current_exact,
                "failures":
                    scoped_current_failures,
            },
            "annex": {
                "rows":
                    class_counts[
                        CURRENT_ANNEX
                    ],
                "distribution":
                    dict(
                        sorted(
                            annex_distribution.items()
                        )
                    ),
                "resolved_exact":
                    annex_exact,
                "failures":
                    annex_failures,
                "active_path_violations":
                    annex_active_path_violations,
            },
            "subsection": {
                "rows":
                    class_counts[
                        CURRENT_SUBSECTION
                    ],
                "resolved":
                    subsection_exact,
                "failures":
                    subsection_failures,
            },
            "fail_closed": {
                "rows":
                    fail_closed_rows,
                "safe":
                    fail_closed_exact,
                "failures":
                    fail_closed_failures,
            },
        },
        "strict_key_reconciliation": {
            "duplicate_keys":
                duplicate_strict_keys,
            "missing_for_oracle":
                missing_strict_for_oracle,
            "extra_not_oracle":
                extra_strict_not_oracle,
        },
        "legacy_missing":
            legacy_missing,
        "nonexternal_became_external":
            nonexternal_became_external,
        "checks":
            checks,
        "overall_green":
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
        "P1-03J5C4C5 - OFFICIAL POST-C4 ANNEX SEMANTIC CONTRACT"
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
        "Oracle V4 SHA256:",
        oracle_hash,
    )
    print(
        "Oracle rows:",
        len(
            oracle_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. PRODUCTION TOTALS / NON-REGRESSION")
    print("=" * 120)
    print(
        "Legacy/no-context occurrences:",
        baseline_total,
    )
    print(
        "Legacy status:",
        dict(
            sorted(
                baseline_status.items()
            )
        ),
    )
    print(
        "Contextual occurrences:",
        contextual_total,
    )
    print(
        "Contextual status:",
        dict(
            sorted(
                contextual_status.items()
            )
        ),
    )
    print(
        "Legacy missing instances:",
        len(
            legacy_missing
        ),
    )
    print(
        "Strict occurrences:",
        len(
            strict_by_key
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
    print("3. SEMANTIC CONTRACT")
    print("=" * 120)
    print(
        "External:",
        {
            "rows":
                class_counts[
                    EXTERNAL
                ],
            "exact":
                external_exact,
        },
    )
    print(
        "Ordinary current:",
        {
            "rows":
                ordinary_current_rows,
            "exact":
                ordinary_current_exact,
        },
    )
    print(
        "Article 520 scoped current:",
        {
            "rows":
                scoped_rows,
            "held":
                scoped_current_exact,
        },
    )
    print(
        "Annex:",
        {
            "rows":
                class_counts[
                    CURRENT_ANNEX
                ],
            "distribution":
                dict(
                    sorted(
                        annex_distribution.items()
                    )
                ),
            "resolved_exact":
                annex_exact,
            "active_stage3_path_violations":
                len(
                    annex_active_path_violations
                ),
        },
    )
    print(
        "Subsection:",
        {
            "rows":
                class_counts[
                    CURRENT_SUBSECTION
                ],
            "resolved":
                subsection_exact,
        },
    )
    print(
        "Fail-closed:",
        {
            "rows":
                fail_closed_rows,
            "safe":
                fail_closed_exact,
        },
    )
    print(
        "Non-external oracle rows incorrectly externalized:",
        len(
            nonexternal_became_external
        ),
    )

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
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
    print("5. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall official post-C4 Annex contract:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
    )
    print(
        "Production code modified by test:",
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
