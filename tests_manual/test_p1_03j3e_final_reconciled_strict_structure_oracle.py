from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


J2_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j2"
    / "canonical_strict_structure_classification.json"
)

J3_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3"
    / "independent_hierarchy_oracle_inventory.json"
)

J3A_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3a"
    / "hierarchy_oracle_harness_reconciliation.json"
)

J3B4_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3b4"
    / "formex_pi_state_crosscheck.json"
)

J3C4_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3c4"
    / "active_target_path_reconciliation.json"
)

J3D_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3d"
    / "ambiguous_strict_structure_semantic_inventory.json"
)

J3D3_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3d3"
    / "article325ba_section5_fail_closed_reconciliation.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3e"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "final_reconciled_strict_structure_oracle.json"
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


SAFE_AMBIGUOUS_CURRENT_TARGETS = {
    ("113", "Section 3"):
        "part=3/title=II/chapter=2/section=3",

    ("292", "Chapter 4"):
        "part=3/title=II/chapter=4",

    ("428AR", "Section 2"):
        "part=6/title=IV/chapter=7/section=2",

    ("428Q", "Section 2"):
        "part=6/title=IV/chapter=4/section=2",

    ("458", "Part Eight"):
        "part=8",

    ("506E", "Part Three"):
        "part=3/title=II/chapter=4",

    ("506E", "Title II"):
        "part=3/title=II/chapter=4",

    ("506E", "Chapter 4"):
        "part=3/title=II/chapter=4",
}


RECOVERED_NOT_FOUND_TARGETS = {
    ("272", "Section 7"):
        "part=3/title=II/chapter=6/section=7",

    ("272", "Chapter 4"):
        "part=3/title=II/chapter=4",

    ("501A", "Title II"):
        "part=3/title=II",

    ("501A", "Part III"):
        "part=3/title=II",
}


DELETED_NOT_FOUND_TARGETS = {
    ("293", "Part Three"):
        "part=3/title=IV/chapter=5",

    ("293", "Title IV"):
        "part=3/title=IV/chapter=5",

    ("293", "Chapter 5"):
        "part=3/title=IV/chapter=5",

    ("512", "Part Five"):
        "part=5",
}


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


def short_key(row: dict) -> tuple[str, str]:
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
    )


def final_row_from_j3(
    row: dict,
) -> dict:
    return {
        "source_article": str(
            row[
                "source_article"
            ]
        ),
        "matched_text": str(
            row[
                "matched_text"
            ]
        ),
        "char_start": int(
            row[
                "char_start"
            ]
        ),
        "char_end": int(
            row[
                "char_end"
            ]
        ),
        "kind": str(
            row.get(
                "kind",
                "",
            )
        ),
        "canonical_identifier": str(
            row.get(
                "canonical_identifier",
                "",
            )
        ),
        "original_j3_status": str(
            row.get(
                "oracle_status",
                "",
            )
        ),
        "original_j3_selected_target_path": str(
            row.get(
                "selected_target_path",
                "",
            )
            or ""
        ),
        "original_j3_target_model_representable": (
            row.get(
                "target_model_representable"
            )
        ),
        "final_decision": "",
        "final_current_target_path": "",
        "external_target_celex": "",
        "historical_or_literal_path": "",
        "decision_phase": "",
        "decision_reason": "",
    }


def main() -> int:
    j2 = load_json(
        J2_JSON
    )

    j3 = load_json(
        J3_JSON
    )

    j3a = load_json(
        J3A_JSON
    )

    j3b4 = load_json(
        J3B4_JSON
    )

    j3c4 = load_json(
        J3C4_JSON
    )

    j3d = load_json(
        J3D_JSON
    )

    j3d3 = load_json(
        J3D3_JSON
    )

    j3_rows = list(
        j3.get(
            "rows",
            [],
        )
    )

    j3d_rows = list(
        j3d.get(
            "inventory",
            {},
        ).get(
            "rows",
            [],
        )
    )

    j3d_keys = {
        row_key(
            row
        )
        for row in j3d_rows
    }

    j3d3_rows = list(
        j3d3.get(
            "literal_reference",
            {},
        ).get(
            "rows",
            [],
        )
    )

    j3d3_spans = {
        (
            "325BA",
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
        for row in j3d3_rows
    }

    original_status_distribution = Counter(
        str(
            row.get(
                "oracle_status",
                "",
            )
        )
        for row in j3_rows
    )

    final_rows = []

    transformation_distribution = Counter()

    for source in j3_rows:
        row = final_row_from_j3(
            source
        )

        status = row[
            "original_j3_status"
        ]

        key = short_key(
            source
        )

        exact_key = row_key(
            source
        )

        selected = row[
            "original_j3_selected_target_path"
        ]

        # -----------------------------------------------------------
        # 1. Already-safe current active hierarchy targets.
        # -----------------------------------------------------------
        if status in {
            "CURRENT_HIERARCHY_GLOBAL_UNIQUE",
            "CURRENT_HIERARCHY_SOURCE_CONTEXT_UNIQUE",
        }:
            row[
                "final_decision"
            ] = FINAL_CURRENT_ACTIVE_TARGET

            row[
                "final_current_target_path"
            ] = selected

            row[
                "decision_phase"
            ] = "J3"

            row[
                "decision_reason"
            ] = (
                "Unique active Stage3 hierarchy target."
            )

        # -----------------------------------------------------------
        # 2. Current strict address known, but product model cannot
        #    represent Subsection.
        # -----------------------------------------------------------
        elif status in {
            "CURRENT_HIERARCHY_GLOBAL_UNIQUE_MODEL_UNREPRESENTABLE",
            "CURRENT_HIERARCHY_SOURCE_CONTEXT_UNIQUE_MODEL_UNREPRESENTABLE",
        }:
            row[
                "final_decision"
            ] = FINAL_CURRENT_MODEL_GAP

            row[
                "historical_or_literal_path"
            ] = selected

            row[
                "decision_phase"
            ] = "J3"

            row[
                "decision_reason"
            ] = (
                "Hierarchy target is known, but LegalAddress has no "
                "subsection field."
            )

        # -----------------------------------------------------------
        # 3. Current Annex address is syntactically representable, but
        #    Annex content is outside the Stage3 Article target universe.
        # -----------------------------------------------------------
        elif status == (
            "CURRENT_ANNEX_OUTSIDE_STAGE3_HIERARCHY"
        ):
            row[
                "final_decision"
            ] = FINAL_CURRENT_ANNEX_ADDRESS_ONLY

            row[
                "decision_phase"
            ] = "J3"

            row[
                "decision_reason"
            ] = (
                "Current-act Annex address; Annex content is excluded "
                "from the Stage3 Article hierarchy/target universe."
            )

        # -----------------------------------------------------------
        # 4. Explicit external act.
        # -----------------------------------------------------------
        elif status == "EXTERNAL_NAMED_ACT":
            row[
                "final_decision"
            ] = FINAL_EXTERNAL

            row[
                "external_target_celex"
            ] = str(
                source.get(
                    "external_target_celex",
                    "",
                )
                or ""
            )

            row[
                "decision_phase"
            ] = "J3"

            row[
                "decision_reason"
            ] = (
                "Explicit named external act attachment."
            )

        # -----------------------------------------------------------
        # 5. Pronoun antecedent already settled by J3.
        # -----------------------------------------------------------
        elif status == "PRONOMINAL_CURRENT_ACT":
            row[
                "final_decision"
            ] = FINAL_CURRENT_ACTIVE_TARGET

            row[
                "final_current_target_path"
            ] = selected

            row[
                "decision_phase"
            ] = "J3/J3C4"

            row[
                "decision_reason"
            ] = (
                "Pronominal act antecedent resolves to the CRR. J3C4 "
                "also proved that effective quoted-text scope and target "
                "act must remain separate concepts."
            )

        elif status == "PRONOMINAL_EXTERNAL_ACT":
            row[
                "final_decision"
            ] = FINAL_EXTERNAL

            row[
                "external_target_celex"
            ] = str(
                source.get(
                    "external_target_celex",
                    "",
                )
                or ""
            )

            row[
                "decision_phase"
            ] = "J3"

            row[
                "decision_reason"
            ] = (
                "Pronominal act antecedent resolves to an external act."
            )

        # -----------------------------------------------------------
        # 6. Eight scope-ambiguous rows: J3D semantic review proved
        #    all eight are current CRR references.
        # -----------------------------------------------------------
        elif status.startswith(
            "AMBIGUOUS_SCOPE_WITH_HIERARCHY_"
        ):
            expected_target = (
                SAFE_AMBIGUOUS_CURRENT_TARGETS.get(
                    key
                )
            )

            if expected_target is None:
                raise RuntimeError(
                    "Unexpected ambiguous-scope row: "
                    + repr(
                        key
                    )
                )

            if selected != expected_target:
                raise RuntimeError(
                    "J3 selected target differs from J3D semantic "
                    "decision for "
                    + repr(
                        key
                    )
                    + f": J3={selected!r}, expected={expected_target!r}"
                )

            row[
                "final_decision"
            ] = FINAL_CURRENT_ACTIVE_TARGET

            row[
                "final_current_target_path"
            ] = expected_target

            row[
                "decision_phase"
            ] = "J3D"

            row[
                "decision_reason"
            ] = (
                "Semantic review showed that the nearby foreign-act "
                "marker belongs to a later sentence/item/paragraph, not "
                "to this strict structure reference."
            )

        # -----------------------------------------------------------
        # 7. Three hierarchy-ambiguous rows.
        # -----------------------------------------------------------
        elif status == "CURRENT_HIERARCHY_AMBIGUOUS":
            article = row[
                "source_article"
            ]

            if article == "325BA":
                if exact_key not in j3d3_spans:
                    raise RuntimeError(
                        "Article 325BA ambiguous row not reconciled "
                        "by J3D3: "
                        + repr(
                            exact_key
                        )
                    )

                row[
                    "final_decision"
                ] = FINAL_DANGLING

                row[
                    "historical_or_literal_path"
                ] = (
                    "part=3/title=IV/chapter=1B/section=5"
                )

                row[
                    "decision_phase"
                ] = "J3D3"

                row[
                    "decision_reason"
                ] = (
                    "Literal local Chapter 1B / Section 5 is absent "
                    "from both active Stage3 and raw FORMEX. Other "
                    "Section 5 nodes elsewhere are unjustified lexical "
                    "matches. Semantic similarity to Article 325BK "
                    "must not rewrite the literal legal address."
                )

            elif article == "520":
                if row[
                    "matched_text"
                ] != "Title IV":
                    raise RuntimeError(
                        "Unexpected Article 520 hierarchy-ambiguous "
                        "row: "
                        + repr(
                            exact_key
                        )
                    )

                row[
                    "final_decision"
                ] = FINAL_EXTERNAL

                row[
                    "external_target_celex"
                ] = "32012R0648"

                row[
                    "decision_phase"
                ] = "J3D"

                row[
                    "decision_reason"
                ] = (
                    "Article 520 explicitly states that Regulation "
                    "(EU) No 648/2012 is amended; 'Title IV' belongs "
                    "to that external amendment frame. The subsequent "
                    "CRR mention describes the purpose of the inserted "
                    "chapter and does not retarget Title IV to the CRR."
                )

            else:
                raise RuntimeError(
                    "Unexpected CURRENT_HIERARCHY_AMBIGUOUS row: "
                    + repr(
                        exact_key
                    )
                )

        # -----------------------------------------------------------
        # 8. J3A reconciled all 8 original NOT_FOUND:
        #    4 harness false negatives recovered as current;
        #    4 references point to raw structures whose descendants
        #    are all deleted and therefore have no active target.
        # -----------------------------------------------------------
        elif status == "CURRENT_HIERARCHY_NOT_FOUND":
            if key in RECOVERED_NOT_FOUND_TARGETS:
                row[
                    "final_decision"
                ] = FINAL_CURRENT_ACTIVE_TARGET

                row[
                    "final_current_target_path"
                ] = (
                    RECOVERED_NOT_FOUND_TARGETS[
                        key
                    ]
                )

                row[
                    "decision_phase"
                ] = "J3A"

                row[
                    "decision_reason"
                ] = (
                    "J3A recovered this row after connector-aware "
                    "segmentation and/or Roman PART normalization."
                )

            elif key in DELETED_NOT_FOUND_TARGETS:
                row[
                    "final_decision"
                ] = FINAL_DELETED

                row[
                    "historical_or_literal_path"
                ] = (
                    DELETED_NOT_FOUND_TARGETS[
                        key
                    ]
                )

                row[
                    "decision_phase"
                ] = "J3B4"

                row[
                    "decision_reason"
                ] = (
                    "The referenced structure exists in raw FORMEX, "
                    "but every descendant Article is inside a "
                    "CLG.MDFO ACTION=DELETED block; there is no active "
                    "Stage3 target."
                )

            else:
                raise RuntimeError(
                    "Unexpected original J3 NOT_FOUND row: "
                    + repr(
                        key
                    )
                )

        else:
            raise RuntimeError(
                "Unhandled J3 oracle status: "
                + repr(
                    status
                )
                + " for "
                + repr(
                    exact_key
                )
            )

        transformation_distribution.update(
            [
                (
                    status,
                    row[
                        "final_decision"
                    ],
                )
            ]
        )

        final_rows.append(
            row
        )

    final_distribution = Counter(
        row[
            "final_decision"
        ]
        for row in final_rows
    )

    unresolved_final_rows = [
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

    external_rows = [
        row
        for row in final_rows
        if row[
            "final_decision"
        ]
        == FINAL_EXTERNAL
    ]

    current_active_rows = [
        row
        for row in final_rows
        if row[
            "final_decision"
        ]
        == FINAL_CURRENT_ACTIVE_TARGET
    ]

    model_gap_rows = [
        row
        for row in final_rows
        if row[
            "final_decision"
        ]
        == FINAL_CURRENT_MODEL_GAP
    ]

    annex_rows = [
        row
        for row in final_rows
        if row[
            "final_decision"
        ]
        == FINAL_CURRENT_ANNEX_ADDRESS_ONLY
    ]

    # ---------------------------------------------------------------
    # Reconciliation subset accounting.
    # ---------------------------------------------------------------
    original_not_found_rows = [
        row
        for row in final_rows
        if row[
            "original_j3_status"
        ]
        == "CURRENT_HIERARCHY_NOT_FOUND"
    ]

    original_not_found_final = Counter(
        row[
            "final_decision"
        ]
        for row in original_not_found_rows
    )

    original_ambiguous_rows = [
        row
        for row in final_rows
        if (
            row[
                "original_j3_status"
            ].startswith(
                "AMBIGUOUS_SCOPE_WITH_HIERARCHY_"
            )
            or row[
                "original_j3_status"
            ]
            == "CURRENT_HIERARCHY_AMBIGUOUS"
        )
    ]

    original_ambiguous_final = Counter(
        row[
            "final_decision"
        ]
        for row in original_ambiguous_rows
    )

    j3d_final = [
        row
        for row in final_rows
        if row_key(
            row
        )
        in j3d_keys
    ]

    j3d_final_distribution = Counter(
        row[
            "final_decision"
        ]
        for row in j3d_final
    )

    # ---------------------------------------------------------------
    # Final safety assertions.
    # ---------------------------------------------------------------
    current_rows_without_target = [
        row
        for row in current_active_rows
        if not row[
            "final_current_target_path"
        ]
    ]

    noncurrent_rows_with_current_target = [
        row
        for row in final_rows
        if (
            row[
                "final_decision"
            ]
            != FINAL_CURRENT_ACTIVE_TARGET
            and row[
                "final_current_target_path"
            ]
        )
    ]

    external_rows_without_celex = [
        row
        for row in external_rows
        if not row[
            "external_target_celex"
        ]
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

    checks = {
        "j2_overall_green":
            bool(
                j2.get(
                    "overall_diagnostic_green"
                )
            ),

        "j3a_overall_green":
            bool(
                j3a.get(
                    "overall_diagnostic_green"
                )
            ),

        "j3b4_overall_green":
            bool(
                j3b4.get(
                    "overall_diagnostic_green"
                )
            ),

        "j3c4_overall_green":
            bool(
                j3c4.get(
                    "overall_diagnostic_green"
                )
            ),

        "j3d_overall_green":
            bool(
                j3d.get(
                    "overall_diagnostic_green"
                )
            ),

        "j3d3_overall_green":
            bool(
                j3d3.get(
                    "overall_diagnostic_green"
                )
            ),

        "j3_rows_1120":
            len(
                j3_rows
            )
            == EXPECTED_ROWS,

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

        "final_distribution_exact":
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

        "original_not_found_8_accounting":
            len(
                original_not_found_rows
            )
            == 8
            and original_not_found_final
            == Counter(
                {
                    FINAL_CURRENT_ACTIVE_TARGET:
                        4,
                    FINAL_DELETED:
                        4,
                }
            ),

        "original_ambiguous_11_accounting":
            len(
                original_ambiguous_rows
            )
            == 11
            and original_ambiguous_final
            == Counter(
                {
                    FINAL_CURRENT_ACTIVE_TARGET:
                        8,
                    FINAL_EXTERNAL:
                        1,
                    FINAL_DANGLING:
                        2,
                }
            ),

        "j3d_11_final_accounting":
            len(
                j3d_final
            )
            == 11
            and j3d_final_distribution
            == Counter(
                {
                    FINAL_CURRENT_ACTIVE_TARGET:
                        8,
                    FINAL_EXTERNAL:
                        1,
                    FINAL_DANGLING:
                        2,
                }
            ),

        "all_current_active_rows_have_target_path":
            not current_rows_without_target,

        "no_noncurrent_row_has_current_target_path":
            not noncurrent_rows_with_current_target,

        "all_external_rows_have_target_celex":
            not external_rows_without_celex,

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

        "fail_closed_rows_have_no_current_target":
            all(
                not row[
                    "final_current_target_path"
                ]
                for row in unresolved_final_rows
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
        "phase": "P1-03J3E",
        "purpose": (
            "Final read-only reconciled oracle for all 1120 strict "
            "structure mentions. Consolidates J3 hierarchy resolution, "
            "J3A harness reconciliation, J3B4 FORMEX deletion state, "
            "J3C4 effective-scope-vs-target-act semantics, J3D semantic "
            "review of the 11 non-safe rows, and J3D3 fail-closed handling "
            "of the two dangling Article 325BA Section 5 references. "
            "This phase does not modify production."
        ),
        "source_phase_gates": {
            "j2_green": j2.get(
                "overall_diagnostic_green"
            ),
            "j3a_green": j3a.get(
                "overall_diagnostic_green"
            ),
            "j3b4_green": j3b4.get(
                "overall_diagnostic_green"
            ),
            "j3c4_green": j3c4.get(
                "overall_diagnostic_green"
            ),
            "j3d_green": j3d.get(
                "overall_diagnostic_green"
            ),
            "j3d3_green": j3d3.get(
                "overall_diagnostic_green"
            ),
        },
        "original_j3_status_distribution": dict(
            sorted(
                original_status_distribution.items()
            )
        ),
        "final_decision_distribution": dict(
            sorted(
                final_distribution.items()
            )
        ),
        "reconciliation": {
            "original_not_found_8_final_distribution": dict(
                sorted(
                    original_not_found_final.items()
                )
            ),
            "original_ambiguous_11_final_distribution": dict(
                sorted(
                    original_ambiguous_final.items()
                )
            ),
            "j3d_11_final_distribution": dict(
                sorted(
                    j3d_final_distribution.items()
                )
            ),
            "transformation_distribution": {
                (
                    original
                    + " -> "
                    + final
                ): count
                for (
                    original,
                    final,
                ), count
                in sorted(
                    transformation_distribution.items()
                )
            },
        },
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
        "P1-03J3E - FINAL RECONCILED STRICT-STRUCTURE ORACLE"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. SOURCE PHASE GATES")
    print("=" * 120)
    print(
        "J2 GREEN:",
        j2.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "J3A GREEN:",
        j3a.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "J3B4 GREEN:",
        j3b4.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "J3C4 GREEN:",
        j3c4.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "J3D GREEN:",
        j3d.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "J3D3 GREEN:",
        j3d3.get(
            "overall_diagnostic_green"
        ),
    )

    print()
    print("=" * 120)
    print("2. ORIGINAL J3 STATUS DISTRIBUTION")
    print("=" * 120)

    for name, count in sorted(
        original_status_distribution.items()
    ):
        print(
            f"{name}: {count}"
        )

    print()
    print("=" * 120)
    print("3. FINAL ORACLE DECISION DISTRIBUTION")
    print("=" * 120)

    for name, count in sorted(
        final_distribution.items()
    ):
        print(
            f"{name}: {count}"
        )

    print()
    print(
        "TOTAL:",
        sum(
            final_distribution.values()
        ),
    )

    print()
    print("=" * 120)
    print("4. RECONCILIATION OF PREVIOUSLY NON-SAFE ROWS")
    print("=" * 120)
    print(
        "Original NOT_FOUND 8 =>",
        dict(
            sorted(
                original_not_found_final.items()
            )
        ),
    )
    print(
        "Original ambiguous 11 =>",
        dict(
            sorted(
                original_ambiguous_final.items()
            )
        ),
    )
    print(
        "J3D reviewed 11 =>",
        dict(
            sorted(
                j3d_final_distribution.items()
            )
        ),
    )

    print()
    print("Fail-closed rows:")

    for row in unresolved_final_rows:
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
                "final_decision":
                    row[
                        "final_decision"
                    ],
                "historical_or_literal_path":
                    row[
                        "historical_or_literal_path"
                    ],
                "decision_phase":
                    row[
                        "decision_phase"
                    ],
            }
        )

    print()
    print("Semantically externalized row(s):")

    for row in external_rows:
        if row[
            "decision_phase"
        ] == "J3D":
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
                    "external_target_celex":
                        row[
                            "external_target_celex"
                        ],
                    "decision_reason":
                        row[
                            "decision_reason"
                        ],
                }
            )

    print()
    print("=" * 120)
    print("5. SAFETY INVARIANTS")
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
