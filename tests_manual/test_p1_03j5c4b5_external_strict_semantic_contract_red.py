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
    / "test_p1_03j5c4b5"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "external_strict_semantic_contract_red.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "6c7d15a69cbd9d98e7195183c35b681e38362e9512b5f5e23743df1e1ea257af"
)

EXPECTED_ORACLE_V4_SHA256 = (
    "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec"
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
        CURRENT_ACTIVE: 977,
        CURRENT_ANNEX: 58,
        CURRENT_SUBSECTION: 29,
        EXTERNAL: 50,
        FAIL_DANGLING: 2,
        FAIL_DELETED: 4,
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

EXPECTED_CURRENT_EXTERNAL_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 5,
        legal_addresses.UNRESOLVED: 45,
    }
)

EXPECTED_CURRENT_WRONG_TARGETS = Counter(
    {
        "part=1/title=II/chapter=2": 3,
        "part=2": 1,
        "part=3/title=II/chapter=2": 1,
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
        "p1_03j5b_helper_for_j5c4b5",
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


def row_key(
    row: dict,
) -> tuple[str, int, int]:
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
        "external_act_text":
            str(
                getattr(
                    occurrence,
                    "external_act_text",
                    "",
                )
                or ""
            ),
    }


def strict_occurrences_for_row(
    occurrences,
    row: dict,
):
    start = int(
        row[
            "char_start"
        ]
    )
    end = int(
        row[
            "char_end"
        ]
    )

    return [
        occurrence
        for occurrence
        in occurrences
        if str(
            occurrence.detection_pattern
        )
        == "strict_structure"
        and int(
            occurrence.char_start
        )
        <= start
        and end
        <= int(
            occurrence.char_end
        )
    ]


def current_path_matches(
    occurrence,
    expected_path: str,
) -> bool:
    return (
        str(
            occurrence.resolution_status
        )
        == legal_addresses.RESOLVED
        and any(
            str(
                target.canonical_id
            )
            == expected_path
            for target
            in occurrence.targets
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


def external_target_matches(
    occurrence,
    expected_celex: str,
) -> bool:
    return (
        str(
            occurrence.resolution_status
        )
        == legal_addresses.EXTERNAL_ACT
        and str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        )
        == expected_celex
        and len(
            occurrence.targets
        )
        == 0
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

    strict_occurrences = [
        occurrence
        for rows
        in contextual_by_article.values()
        for occurrence
        in rows
        if str(
            occurrence.detection_pattern
        )
        == "strict_structure"
    ]

    strict_status = Counter(
        str(
            occurrence.resolution_status
        )
        for occurrence
        in strict_occurrences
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

    external_rows = [
        row
        for row
        in oracle_rows
        if str(
            row[
                "final_decision"
            ]
        )
        == EXTERNAL
    ]

    current_rows = [
        row
        for row
        in oracle_rows
        if str(
            row[
                "final_decision"
            ]
        )
        == CURRENT_ACTIVE
    ]

    annex_rows = [
        row
        for row
        in oracle_rows
        if str(
            row[
                "final_decision"
            ]
        )
        == CURRENT_ANNEX
    ]

    subsection_rows = [
        row
        for row
        in oracle_rows
        if str(
            row[
                "final_decision"
            ]
        )
        == CURRENT_SUBSECTION
    ]

    fail_closed_rows = [
        row
        for row
        in oracle_rows
        if str(
            row[
                "final_decision"
            ]
        )
        in {
            FAIL_DANGLING,
            FAIL_DELETED,
        }
    ]

    scoped_current_rows = [
        row
        for row
        in current_rows
        if row_key(
            row
        )
        in ARTICLE520_SCOPED_KEYS
    ]

    ordinary_current_rows = [
        row
        for row
        in current_rows
        if row_key(
            row
        )
        not in ARTICLE520_SCOPED_KEYS
    ]

    external_status = Counter()
    external_expected_targets = Counter()
    external_wrong_current_targets = Counter()

    external_exact = 0
    external_not_exact = []
    external_resolved_as_current = []
    external_unresolved = []
    external_other = []
    multi_strict_rows = []

    for row in external_rows:
        article = str(
            row[
                "source_article"
            ]
        )

        matches = strict_occurrences_for_row(
            contextual_by_article[
                article
            ],
            row,
        )

        if len(
            matches
        ) != 1:
            multi_strict_rows.append(
                {
                    "row":
                        row,
                    "strict_count":
                        len(
                            matches
                        ),
                    "matches": [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence
                        in matches
                    ],
                }
            )
            continue

        occurrence = matches[
            0
        ]

        expected_celex = str(
            row.get(
                "external_target_celex",
                "",
            )
            or ""
        )

        status = str(
            occurrence.resolution_status
        )

        external_status[
            status
        ] += 1

        external_expected_targets[
            expected_celex
        ] += 1

        if external_target_matches(
            occurrence,
            expected_celex,
        ):
            external_exact += 1
        else:
            external_not_exact.append(
                {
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
                        "expected_external_celex":
                            expected_celex,
                    },
                    "occurrence":
                        occurrence_view(
                            occurrence
                        ),
                }
            )

        if status == legal_addresses.RESOLVED:
            external_resolved_as_current.append(
                {
                    "row":
                        row,
                    "occurrence":
                        occurrence_view(
                            occurrence
                        ),
                }
            )

            for target in occurrence.targets:
                external_wrong_current_targets[
                    str(
                        target.canonical_id
                    )
                ] += 1

        elif status == legal_addresses.UNRESOLVED:
            external_unresolved.append(
                {
                    "row":
                        row,
                    "occurrence":
                        occurrence_view(
                            occurrence
                        ),
                }
            )

        elif status != legal_addresses.EXTERNAL_ACT:
            external_other.append(
                {
                    "row":
                        row,
                    "occurrence":
                        occurrence_view(
                            occurrence
                        ),
                }
            )

    ordinary_current_exact = 0
    ordinary_current_wrong = []

    for row in ordinary_current_rows:
        article = str(
            row[
                "source_article"
            ]
        )

        matches = strict_occurrences_for_row(
            contextual_by_article[
                article
            ],
            row,
        )

        expected_path = str(
            row.get(
                "final_current_target_path",
                "",
            )
            or ""
        )

        if (
            len(
                matches
            )
            == 1
            and current_path_matches(
                matches[
                    0
                ],
                expected_path,
            )
        ):
            ordinary_current_exact += 1
        else:
            ordinary_current_wrong.append(
                {
                    "row":
                        row,
                    "matches": [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence
                        in matches
                    ],
                }
            )

    scoped_current_hold = []

    for row in scoped_current_rows:
        article = str(
            row[
                "source_article"
            ]
        )

        matches = strict_occurrences_for_row(
            contextual_by_article[
                article
            ],
            row,
        )

        okay = (
            len(
                matches
            )
            == 1
            and str(
                matches[
                    0
                ].resolution_status
            )
            == legal_addresses.UNRESOLVED
            and not matches[
                0
            ].targets
            and str(
                getattr(
                    matches[
                        0
                    ],
                    "effective_scope_celex",
                    "",
                )
                or ""
            )
            == "32012R0648"
            and not str(
                getattr(
                    matches[
                        0
                    ],
                    "external_target_celex",
                    "",
                )
                or ""
            )
        )

        scoped_current_hold.append(
            {
                "row":
                    row,
                "okay":
                    okay,
                "matches": [
                    occurrence_view(
                        occurrence
                    )
                    for occurrence
                    in matches
                ],
            }
        )

    annex_unresolved = 0
    annex_wrong = []

    for row in annex_rows:
        article = str(
            row[
                "source_article"
            ]
        )

        matches = strict_occurrences_for_row(
            contextual_by_article[
                article
            ],
            row,
        )

        okay = (
            len(
                matches
            )
            == 1
            and str(
                matches[
                    0
                ].resolution_status
            )
            == legal_addresses.UNRESOLVED
            and not matches[
                0
            ].targets
            and not str(
                getattr(
                    matches[
                        0
                    ],
                    "external_target_celex",
                    "",
                )
                or ""
            )
        )

        if okay:
            annex_unresolved += 1
        else:
            annex_wrong.append(
                {
                    "row":
                        row,
                    "matches": [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence
                        in matches
                    ],
                }
            )

    subsection_resolved = 0
    subsection_wrong = []

    for row in subsection_rows:
        article = str(
            row[
                "source_article"
            ]
        )

        matches = strict_occurrences_for_row(
            contextual_by_article[
                article
            ],
            row,
        )

        okay = (
            len(
                matches
            )
            == 1
            and str(
                matches[
                    0
                ].resolution_status
            )
            == legal_addresses.RESOLVED
            and bool(
                matches[
                    0
                ].targets
            )
            and not str(
                getattr(
                    matches[
                        0
                    ],
                    "external_target_celex",
                    "",
                )
                or ""
            )
        )

        if okay:
            subsection_resolved += 1
        else:
            subsection_wrong.append(
                {
                    "row":
                        row,
                    "matches": [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence
                        in matches
                    ],
                }
            )

    fail_closed_safe = 0
    fail_closed_wrong = []

    for row in fail_closed_rows:
        article = str(
            row[
                "source_article"
            ]
        )

        matches = strict_occurrences_for_row(
            contextual_by_article[
                article
            ],
            row,
        )

        okay = (
            len(
                matches
            )
            == 1
            and str(
                matches[
                    0
                ].resolution_status
            )
            == legal_addresses.UNRESOLVED
            and not matches[
                0
            ].targets
            and not str(
                getattr(
                    matches[
                        0
                    ],
                    "external_target_celex",
                    "",
                )
                or ""
            )
        )

        if okay:
            fail_closed_safe += 1
        else:
            fail_closed_wrong.append(
                {
                    "row":
                        row,
                    "matches": [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence
                        in matches
                    ],
                }
            )

    # Transition-state gates should be GREEN now.
    transition_checks = {
        "production_hash_exact_post_j5c3":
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

        "oracle_distribution_exact_v4":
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

        "strict_status_1007_resolved_113_unresolved":
            strict_status
            == Counter(
                {
                    legal_addresses.RESOLVED:
                        1007,
                    legal_addresses.UNRESOLVED:
                        113,
                }
            ),

        "external_rows_50":
            len(
                external_rows
            )
            == 50,

        "external_target_distribution_exact":
            external_expected_targets
            == EXPECTED_EXTERNAL_TARGETS,

        "current_external_status_5_resolved_45_unresolved":
            external_status
            == EXPECTED_CURRENT_EXTERNAL_STATUS,

        "current_external_wrong_targets_exact":
            external_wrong_current_targets
            == EXPECTED_CURRENT_WRONG_TARGETS,

        "no_external_row_currently_external_act":
            external_status[
                legal_addresses.EXTERNAL_ACT
            ]
            == 0,

        "ordinary_current_rows_973":
            len(
                ordinary_current_rows
            )
            == 973,

        "ordinary_current_973_exact":
            ordinary_current_exact
            == 973
            and not ordinary_current_wrong,

        "scoped_current_rows_4":
            len(
                scoped_current_rows
            )
            == 4,

        "article520_scoped_current_4_still_held":
            len(
                scoped_current_hold
            )
            == 4
            and all(
                item[
                    "okay"
                ]
                for item
                in scoped_current_hold
            ),

        "annex_rows_58":
            len(
                annex_rows
            )
            == 58,

        "annex_58_still_unresolved_pre_annex_phase":
            annex_unresolved
            == 58
            and not annex_wrong,

        "subsection_rows_29":
            len(
                subsection_rows
            )
            == 29,

        "subsection_29_currently_resolved":
            subsection_resolved
            == 29
            and not subsection_wrong,

        "fail_closed_rows_6":
            len(
                fail_closed_rows
            )
            == 6,

        "fail_closed_6_safe":
            fail_closed_safe
            == 6
            and not fail_closed_wrong,

        "all_external_rows_have_exactly_one_strict_occurrence":
            not multi_strict_rows,

        "network_not_used":
            True,
    }

    # These are the actual product RED requirements for J5C4B.
    product_contract_checks = {
        "all_50_external_rows_are_external_act":
            external_status[
                legal_addresses.EXTERNAL_ACT
            ]
            == 50,

        "all_50_external_rows_have_exact_oracle_celex":
            external_exact
            == 50
            and not external_not_exact,

        "no_external_row_is_resolved_as_current":
            not external_resolved_as_current,

        "no_external_row_remains_unresolved":
            not external_unresolved,

        "no_external_row_has_other_status":
            not external_other,
    }

    transition_green = all(
        transition_checks.values()
    )

    product_green = all(
        product_contract_checks.values()
    )

    overall = (
        transition_green
        and product_green
    )

    payload = {
        "phase":
            "P1-03J5C4B5",
        "purpose":
            (
                "Exact RED production contract for the 50 true strict "
                "EXTERNAL_ACT rows in reconciled oracle V4. The transition "
                "state must remain fully stable while the product contract "
                "fails only because strict structure-to-act semantics are "
                "not implemented yet."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v4_sha256":
                oracle_hash,
        },
        "oracle_distribution":
            dict(
                sorted(
                    oracle_distribution.items()
                )
            ),
        "production_totals": {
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
        "external": {
            "rows":
                len(
                    external_rows
                ),
            "expected_target_distribution":
                dict(
                    sorted(
                        external_expected_targets.items()
                    )
                ),
            "current_status":
                dict(
                    sorted(
                        external_status.items()
                    )
                ),
            "current_wrong_current_targets":
                dict(
                    sorted(
                        external_wrong_current_targets.items()
                    )
                ),
            "exact_external_semantics":
                external_exact,
            "not_exact_count":
                len(
                    external_not_exact
                ),
            "resolved_as_current_count":
                len(
                    external_resolved_as_current
                ),
            "unresolved_count":
                len(
                    external_unresolved
                ),
            "other_status_count":
                len(
                    external_other
                ),
            "not_exact_samples":
                external_not_exact[:50],
        },
        "protected_classes": {
            "ordinary_current": {
                "rows":
                    len(
                        ordinary_current_rows
                    ),
                "exact":
                    ordinary_current_exact,
                "wrong":
                    ordinary_current_wrong[:20],
            },
            "scoped_current_article520":
                scoped_current_hold,
            "annex": {
                "rows":
                    len(
                        annex_rows
                    ),
                "unresolved":
                    annex_unresolved,
                "wrong":
                    annex_wrong[:20],
            },
            "subsection": {
                "rows":
                    len(
                        subsection_rows
                    ),
                "resolved":
                    subsection_resolved,
                "wrong":
                    subsection_wrong[:20],
            },
            "fail_closed": {
                "rows":
                    len(
                        fail_closed_rows
                    ),
                "safe":
                    fail_closed_safe,
                "wrong":
                    fail_closed_wrong[:20],
            },
        },
        "transition_checks":
            transition_checks,
        "product_contract_checks":
            product_contract_checks,
        "transition_green":
            transition_green,
        "product_contract_green":
            product_green,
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
        "P1-03J5C4B5 - STRICT EXTERNAL-ACT PRODUCTION CONTRACT (RED)"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS / ORACLE V4")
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
    print("2. PRODUCTION BASELINES")
    print("=" * 120)
    print(
        "Legacy/no-context occurrences:",
        baseline_total,
    )
    print(
        "Contextual occurrences:",
        contextual_total,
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
    print("3. EXTERNAL V4 CONTRACT")
    print("=" * 120)
    print(
        "External rows:",
        len(
            external_rows
        ),
    )
    print(
        "Expected target CELEX:",
        dict(
            sorted(
                external_expected_targets.items()
            )
        ),
    )
    print(
        "Current status:",
        dict(
            sorted(
                external_status.items()
            )
        ),
    )
    print(
        "Current wrong current targets:",
        dict(
            sorted(
                external_wrong_current_targets.items()
            )
        ),
    )
    print(
        "Exact EXTERNAL_ACT + oracle CELEX:",
        external_exact,
        "/",
        len(
            external_rows
        ),
    )
    print(
        "Resolved as current:",
        len(
            external_resolved_as_current
        ),
    )
    print(
        "Still unresolved:",
        len(
            external_unresolved
        ),
    )
    print(
        "Other status:",
        len(
            external_other
        ),
    )

    print()
    print("First incompatible external samples:")

    for item in external_not_exact[:20]:
        print(
            item
        )

    print()
    print("=" * 120)
    print("4. PROTECTED CLASSES")
    print("=" * 120)
    print(
        "Ordinary current:",
        {
            "rows":
                len(
                    ordinary_current_rows
                ),
            "exact":
                ordinary_current_exact,
        },
    )
    print(
        "Article 520 scoped current:",
        {
            "rows":
                len(
                    scoped_current_rows
                ),
            "held":
                sum(
                    1
                    for item
                    in scoped_current_hold
                    if item[
                        "okay"
                    ]
                ),
        },
    )
    print(
        "Annex:",
        {
            "rows":
                len(
                    annex_rows
                ),
            "unresolved":
                annex_unresolved,
        },
    )
    print(
        "Subsection:",
        {
            "rows":
                len(
                    subsection_rows
                ),
            "resolved":
                subsection_resolved,
        },
    )
    print(
        "Fail-closed:",
        {
            "rows":
                len(
                    fail_closed_rows
                ),
            "safe":
                fail_closed_safe,
        },
    )

    print()
    print("=" * 120)
    print("5. TRANSITION ASSERTIONS")
    print("=" * 120)

    for name, passed in transition_checks.items():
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
    print("6. PRODUCT CONTRACT ASSERTIONS")
    print("=" * 120)

    for name, passed in product_contract_checks.items():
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
    print("7. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Transition gates:",
        (
            "GREEN"
            if transition_green
            else "RED"
        ),
    )
    print(
        "External product contract:",
        (
            "GREEN"
            if product_green
            else "RED"
        ),
    )
    print(
        "Overall diagnostic:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
    )
    print(
        "Expected at post-J5C4B4 / pre-external-production state: RED"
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
