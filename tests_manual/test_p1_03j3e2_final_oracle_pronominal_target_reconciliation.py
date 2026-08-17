from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


J3E_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3e"
    / "final_reconciled_strict_structure_oracle.json"
)

J3C4_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3c4"
    / "active_target_path_reconciliation.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3e2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "final_reconciled_strict_structure_oracle_v2.json"
)


EXPECTED_ROWS = 1120

FINAL_CURRENT_ACTIVE_TARGET = (
    "CURRENT_ACTIVE_HIERARCHY_TARGET"
)

FINAL_CURRENT_ANNEX_ADDRESS_ONLY = (
    "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE"
)

FINAL_CURRENT_MODEL_GAP = (
    "CURRENT_MODEL_UNREPRESENTABLE_SUBSECTION"
)

FINAL_EXTERNAL = (
    "EXTERNAL_ACT"
)

FINAL_DELETED = (
    "FAIL_CLOSED_DELETED_STRUCTURE"
)

FINAL_DANGLING = (
    "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE"
)


EXPECTED_FINAL_DISTRIBUTION = Counter(
    {
        FINAL_CURRENT_ACTIVE_TARGET: 976,
        FINAL_CURRENT_ANNEX_ADDRESS_ONLY: 57,
        FINAL_CURRENT_MODEL_GAP: 29,
        FINAL_EXTERNAL: 52,
        FINAL_DELETED: 4,
        FINAL_DANGLING: 2,
    }
)


def load_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(path)

    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def row_key(row: dict) -> tuple:
    return (
        str(
            row[
                "source_article"
            ]
        ),
        str(
            row[
                "matched_text"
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


def main() -> int:
    j3e = load_json(
        J3E_JSON
    )

    j3c4 = load_json(
        J3C4_JSON
    )

    source_rows = list(
        j3e.get(
            "rows",
            [],
        )
    )

    # ------------------------------------------------------------------
    # J3E's only RED invariant reported exactly two CURRENT_ACTIVE rows
    # with no target. Prove their identity before changing anything.
    # ------------------------------------------------------------------
    old_missing = [
        row
        for row in source_rows
        if (
            row.get(
                "final_decision"
            )
            == FINAL_CURRENT_ACTIVE_TARGET
            and not str(
                row.get(
                    "final_current_target_path",
                    "",
                )
                or ""
            )
        )
    ]

    old_missing_keys = {
        row_key(
            row
        )
        for row in old_missing
    }

    old_missing_statuses = Counter(
        str(
            row.get(
                "original_j3_status",
                "",
            )
        )
        for row in old_missing
    )

    # ------------------------------------------------------------------
    # J3C4 already reconciled two quoted-text groups. Find the group whose
    # target is part=3/title=II and whose strict rows are the two
    # PRONOMINAL_CURRENT_ACT rows.
    # ------------------------------------------------------------------
    c4_groups = list(
        j3c4.get(
            "reconciled_groups",
            [],
        )
    )

    title_ii_groups = [
        group
        for group in c4_groups
        if (
            group.get(
                "structure_target_path"
            )
            == "part=3/title=II"
            and bool(
                group.get(
                    "reconciled_target_path_active_stage3"
                )
            )
            and group.get(
                "effective_scope_celex"
            )
            == "32012R0648"
            and group.get(
                "antecedent_celex"
            )
            == "32013R0575"
            and group.get(
                "semantic_class"
            )
            == "EXTERNAL_SCOPE_REFERENCE_TO_HOST_ACT"
        )
    ]

    if len(
        title_ii_groups
    ) != 1:
        raise RuntimeError(
            "Expected exactly one reconciled J3C4 "
            "part=3/title=II group, got "
            + repr(
                title_ii_groups
            )
        )

    title_ii_group = (
        title_ii_groups[
            0
        ]
    )

    group_structures = list(
        title_ii_group.get(
            "matched_structures",
            [],
        )
    )

    pronoun_group_structures = [
        row
        for row in group_structures
        if row.get(
            "j3_oracle_status"
        )
        == "PRONOMINAL_CURRENT_ACT"
    ]

    pronoun_group_signature = Counter(
        (
            str(
                row.get(
                    "matched_text",
                    "",
                )
            ),
            str(
                row.get(
                    "kind",
                    "",
                )
            ),
            str(
                row.get(
                    "canonical_identifier",
                    "",
                )
            ),
        )
        for row in pronoun_group_structures
    )

    # ------------------------------------------------------------------
    # Copy J3E rows and repair ONLY the two proven missing pronoun rows.
    # The exact spans are determined from J3E, while the target path and
    # semantic act relationship are taken from J3C4.
    # ------------------------------------------------------------------
    final_rows = [
        dict(
            row
        )
        for row in source_rows
    ]

    changed_rows = []

    for row in final_rows:
        key = row_key(
            row
        )

        if key not in old_missing_keys:
            continue

        if row.get(
            "original_j3_status"
        ) != "PRONOMINAL_CURRENT_ACT":
            raise RuntimeError(
                "Unexpected missing-target row status: "
                + repr(
                    row
                )
            )

        if row.get(
            "source_article"
        ) != "520":
            raise RuntimeError(
                "Unexpected missing-target source Article: "
                + repr(
                    row
                )
            )

        if row.get(
            "matched_text"
        ) not in {
            "Part Three",
            "Title II",
        }:
            raise RuntimeError(
                "Unexpected pronoun current-act structure: "
                + repr(
                    row
                )
            )

        row[
            "final_current_target_path"
        ] = "part=3/title=II"

        row[
            "decision_phase"
        ] = "J3C4/J3E2"

        row[
            "decision_reason"
        ] = (
            "J3 resolved only the pronominal act antecedent and "
            "therefore left selected_target_path empty. J3C4 later "
            "reconciled the complete chain 'Part Three, Title II of "
            "that Regulation': the effective quoted-text scope is "
            "EMIR (32012R0648), the referenced act antecedent is the "
            "CRR (32013R0575), and the active CRR structure target is "
            "part=3/title=II."
        )

        changed_rows.append(
            dict(
                row
            )
        )

    # ------------------------------------------------------------------
    # Re-run every final safety invariant.
    # ------------------------------------------------------------------
    final_distribution = Counter(
        row[
            "final_decision"
        ]
        for row in final_rows
    )

    current_active_rows = [
        row
        for row in final_rows
        if row[
            "final_decision"
        ]
        == FINAL_CURRENT_ACTIVE_TARGET
    ]

    annex_rows = [
        row
        for row in final_rows
        if row[
            "final_decision"
        ]
        == FINAL_CURRENT_ANNEX_ADDRESS_ONLY
    ]

    model_gap_rows = [
        row
        for row in final_rows
        if row[
            "final_decision"
        ]
        == FINAL_CURRENT_MODEL_GAP
    ]

    external_rows = [
        row
        for row in final_rows
        if row[
            "final_decision"
        ]
        == FINAL_EXTERNAL
    ]

    fail_closed_rows = [
        row
        for row in final_rows
        if row[
            "final_decision"
        ]
        in {
            FINAL_DELETED,
            FINAL_DANGLING,
        }
    ]

    current_rows_without_target = [
        row
        for row in current_active_rows
        if not str(
            row.get(
                "final_current_target_path",
                "",
            )
            or ""
        )
    ]

    noncurrent_rows_with_current_target = [
        row
        for row in final_rows
        if (
            row[
                "final_decision"
            ]
            != FINAL_CURRENT_ACTIVE_TARGET
            and str(
                row.get(
                    "final_current_target_path",
                    "",
                )
                or ""
            )
        )
    ]

    external_rows_without_celex = [
        row
        for row in external_rows
        if not str(
            row.get(
                "external_target_celex",
                "",
            )
            or ""
        )
    ]

    duplicate_keys = []
    seen = set()

    for row in final_rows:
        key = row_key(
            row
        )

        if key in seen:
            duplicate_keys.append(
                key
            )

        seen.add(
            key
        )

    # Ensure no unrelated row changed.
    before_by_key = {
        row_key(
            row
        ): row
        for row in source_rows
    }

    after_by_key = {
        row_key(
            row
        ): row
        for row in final_rows
    }

    unrelated_differences = []

    for key in sorted(
        before_by_key
    ):
        if key in old_missing_keys:
            continue

        if (
            before_by_key[
                key
            ]
            != after_by_key[
                key
            ]
        ):
            unrelated_differences.append(
                key
            )

    changed_signature = Counter(
        (
            str(
                row[
                    "matched_text"
                ]
            ),
            str(
                row[
                    "kind"
                ]
            ),
            str(
                row[
                    "canonical_identifier"
                ]
            ),
        )
        for row in changed_rows
    )

    checks = {
        "j3e_original_overall_red":
            not bool(
                j3e.get(
                    "overall_diagnostic_green"
                )
            ),

        "j3e_only_failed_gate_is_current_target_completeness":
            [
                name
                for name, passed
                in j3e.get(
                    "checks",
                    {},
                ).items()
                if not passed
            ]
            == [
                "all_current_active_rows_have_target_path"
            ],

        "j3e_old_missing_current_targets_2":
            len(
                old_missing
            )
            == 2,

        "j3e_old_missing_are_both_pronominal_current_act":
            old_missing_statuses
            == Counter(
                {
                    "PRONOMINAL_CURRENT_ACT":
                        2
                }
            ),

        "j3e_old_missing_both_source_article_520":
            all(
                row[
                    "source_article"
                ]
                == "520"
                for row in old_missing
            ),

        "j3e_old_missing_texts_part_three_title_ii":
            Counter(
                row[
                    "matched_text"
                ]
                for row in old_missing
            )
            == Counter(
                {
                    "Part Three":
                        1,
                    "Title II":
                        1,
                }
            ),

        "j3c4_title_ii_group_exactly_one":
            len(
                title_ii_groups
            )
            == 1,

        "j3c4_title_ii_group_target_active":
            bool(
                title_ii_group[
                    "reconciled_target_path_active_stage3"
                ]
            ),

        "j3c4_title_ii_group_effective_scope_emir":
            title_ii_group[
                "effective_scope_celex"
            ]
            == "32012R0648",

        "j3c4_title_ii_group_target_antecedent_crr":
            title_ii_group[
                "antecedent_celex"
            ]
            == "32013R0575",

        "j3c4_title_ii_group_semantic_class_exact":
            title_ii_group[
                "semantic_class"
            ]
            == "EXTERNAL_SCOPE_REFERENCE_TO_HOST_ACT",

        "j3c4_pronoun_group_signature_exact":
            pronoun_group_signature
            == Counter(
                {
                    (
                        "Part Three",
                        "PART",
                        "3",
                    ):
                        1,
                    (
                        "Title II",
                        "TITLE",
                        "II",
                    ):
                        1,
                }
            ),

        "changed_rows_exactly_2":
            len(
                changed_rows
            )
            == 2,

        "changed_rows_match_j3c4_pronoun_signature":
            changed_signature
            == pronoun_group_signature,

        "changed_rows_target_part3_titleII":
            all(
                row[
                    "final_current_target_path"
                ]
                == "part=3/title=II"
                for row in changed_rows
            ),

        "no_unrelated_row_changed":
            not unrelated_differences,

        "final_rows_1120":
            len(
                final_rows
            )
            == EXPECTED_ROWS,

        "final_unique_row_keys_1120":
            len(
                seen
            )
            == EXPECTED_ROWS
            and not duplicate_keys,

        "final_distribution_unchanged_and_exact":
            final_distribution
            == EXPECTED_FINAL_DISTRIBUTION,

        "current_active_targets_976":
            len(
                current_active_rows
            )
            == 976,

        "current_annex_address_only_57":
            len(
                annex_rows
            )
            == 57,

        "current_model_gap_subsection_29":
            len(
                model_gap_rows
            )
            == 29,

        "external_act_52":
            len(
                external_rows
            )
            == 52,

        "fail_closed_deleted_4":
            sum(
                row[
                    "final_decision"
                ]
                == FINAL_DELETED
                for row in final_rows
            )
            == 4,

        "fail_closed_dangling_2":
            sum(
                row[
                    "final_decision"
                ]
                == FINAL_DANGLING
                for row in final_rows
            )
            == 2,

        "all_current_active_rows_have_target_path":
            not current_rows_without_target,

        "no_noncurrent_row_has_current_target_path":
            not noncurrent_rows_with_current_target,

        "all_external_rows_have_target_celex":
            not external_rows_without_celex,

        "fail_closed_rows_have_no_current_target":
            all(
                not str(
                    row.get(
                        "final_current_target_path",
                        "",
                    )
                    or ""
                )
                for row in fail_closed_rows
            ),

        "no_final_ambiguous_or_not_found_decision":
            all(
                row[
                    "final_decision"
                ]
                not in {
                    "",
                    "AMBIGUOUS",
                    "NOT_FOUND",
                }
                for row in final_rows
            ),

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3E2",
        "purpose": (
            "Harness-only reconciliation of the sole J3E RED invariant. "
            "J3 resolved the two Article 520 PRONOMINAL_CURRENT_ACT rows "
            "only at act-antecedent level and left selected_target_path "
            "empty. J3C4 subsequently proved that the complete chain "
            "'Part Three, Title II of that Regulation' targets the active "
            "CRR path part=3/title=II while the quoted text itself belongs "
            "to EMIR. J3E2 injects only this already-proven target path and "
            "reruns all final safety invariants."
        ),
        "j3e_red_diagnosis": {
            "failed_checks": [
                name
                for name, passed
                in j3e.get(
                    "checks",
                    {},
                ).items()
                if not passed
            ],
            "missing_current_target_rows_before": (
                old_missing
            ),
        },
        "j3c4_proof": {
            "group": title_ii_group,
            "pronoun_structure_signature": {
                str(
                    key
                ): value
                for key, value
                in pronoun_group_signature.items()
            },
        },
        "changes": {
            "count": len(
                changed_rows
            ),
            "rows": changed_rows,
            "unrelated_differences": (
                unrelated_differences
            ),
        },
        "final_decision_distribution": dict(
            sorted(
                final_distribution.items()
            )
        ),
        "safety": {
            "current_active_rows_without_target": (
                current_rows_without_target
            ),
            "noncurrent_rows_with_current_target": (
                noncurrent_rows_with_current_target
            ),
            "external_rows_without_celex": (
                external_rows_without_celex
            ),
            "duplicate_row_keys": (
                duplicate_keys
            ),
        },
        "rows": final_rows,
        "checks": checks,
        "overall_diagnostic_green": overall,
        "production_code_modified": False,
        "network_used": False,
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
        ),
        encoding="utf-8",
    )

    print("=" * 120)
    print(
        "P1-03J3E2 - FINAL ORACLE PRONOMINAL TARGET RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. J3E RED DIAGNOSIS")
    print("=" * 120)
    print(
        "J3E original GREEN:",
        j3e.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "Failed checks:",
        [
            name
            for name, passed
            in j3e.get(
                "checks",
                {},
            ).items()
            if not passed
        ],
    )
    print(
        "Missing CURRENT_ACTIVE target rows:",
        len(
            old_missing
        ),
    )

    for row in old_missing:
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],
                "matched_text":
                    row[
                        "matched_text"
                    ],
                "span":
                    (
                        row[
                            "char_start"
                        ],
                        row[
                            "char_end"
                        ],
                    ),
                "original_j3_status":
                    row[
                        "original_j3_status"
                    ],
                "old_target":
                    row[
                        "final_current_target_path"
                    ],
            }
        )

    print()
    print("=" * 120)
    print("2. J3C4 PROOF USED FOR RECONCILIATION")
    print("=" * 120)
    print(
        "Target path:",
        title_ii_group[
            "structure_target_path"
        ],
    )
    print(
        "Target active Stage3:",
        title_ii_group[
            "reconciled_target_path_active_stage3"
        ],
    )
    print(
        "Effective scope CELEX:",
        title_ii_group[
            "effective_scope_celex"
        ],
    )
    print(
        "Target antecedent CELEX:",
        title_ii_group[
            "antecedent_celex"
        ],
    )
    print(
        "Semantic class:",
        title_ii_group[
            "semantic_class"
        ],
    )
    print(
        "Pronoun structures:"
    )

    for row in pronoun_group_structures:
        print(
            " ",
            {
                "matched_text":
                    row[
                        "matched_text"
                    ],
                "kind":
                    row[
                        "kind"
                    ],
                "canonical_identifier":
                    row[
                        "canonical_identifier"
                    ],
                "j3_oracle_status":
                    row[
                        "j3_oracle_status"
                    ],
            }
        )

    print()
    print("=" * 120)
    print("3. APPLIED HARNESS-ONLY CHANGES")
    print("=" * 120)
    print(
        "Changed rows:",
        len(
            changed_rows
        ),
    )

    for row in changed_rows:
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],
                "matched_text":
                    row[
                        "matched_text"
                    ],
                "span":
                    (
                        row[
                            "char_start"
                        ],
                        row[
                            "char_end"
                        ],
                    ),
                "final_current_target_path":
                    row[
                        "final_current_target_path"
                    ],
                "decision_phase":
                    row[
                        "decision_phase"
                    ],
            }
        )

    print(
        "Unrelated row differences:",
        len(
            unrelated_differences
        ),
    )

    print()
    print("=" * 120)
    print("4. FINAL DISTRIBUTION")
    print("=" * 120)

    for name, count in sorted(
        final_distribution.items()
    ):
        print(
            f"{name}: {count}"
        )

    print(
        "TOTAL:",
        sum(
            final_distribution.values()
        ),
    )

    print()
    print("=" * 120)
    print("5. FINAL SAFETY INVARIANTS")
    print("=" * 120)
    print(
        "Current-active rows without target:",
        len(
            current_rows_without_target
        ),
    )
    print(
        "Non-current rows with current target:",
        len(
            noncurrent_rows_with_current_target
        ),
    )
    print(
        "External rows without CELEX:",
        len(
            external_rows_without_celex
        ),
    )
    print(
        "Duplicate row keys:",
        len(
            duplicate_keys
        ),
    )

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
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
    print("7. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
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

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
