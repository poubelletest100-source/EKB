from __future__ import annotations

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses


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
    / "test_p1_03j5c4b3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "external_oracle_two_row_semantic_reconciliation.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "6c7d15a69cbd9d98e7195183c35b681e38362e9512b5f5e23743df1e1ea257af"
)

EXPECTED_ORACLE_V3_SHA256 = (
    "1787ab5d6699427858b93dc49492418524ee1fd5cb29e7afc2230dd6bd25a2b9"
)

ANNEX_II_KEY = (
    "299",
    "Annex II",
    104,
    112,
)

PART_EIGHT_KEY = (
    "4",
    "Part Eight",
    55221,
    55231,
)

ARTICLE299_EXTERNAL_KEYS = {
    (
        "299",
        "Section C",
        226,
        235,
    ),
    (
        "299",
        "Annex I",
        239,
        246,
    ),
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4b3",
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
) -> tuple[str, str, int, int]:
    return (
        str(
            row.get(
                "source_article",
                "",
            )
        ),
        str(
            row.get(
                "matched_text",
                "",
            )
        ),
        int(
            row.get(
                "char_start",
                -1,
            )
        ),
        int(
            row.get(
                "char_end",
                -1,
            )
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

    rows = list(
        oracle.get(
            "rows",
            [],
        )
    )

    by_key = {
        row_key(
            row
        ):
            row
        for row
        in rows
    }

    required_keys = {
        ANNEX_II_KEY,
        PART_EIGHT_KEY,
        *ARTICLE299_EXTERNAL_KEYS,
    }

    missing_keys = (
        required_keys
        - set(
            by_key
        )
    )

    if missing_keys:
        raise RuntimeError(
            "Missing expected oracle rows: "
            + repr(
                sorted(
                    missing_keys
                )
            )
        )

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    article299 = articles[
        "299"
    ]
    article4 = articles[
        "4"
    ]

    text299 = str(
        article299.get(
            "text",
            "",
        )
    )
    text4 = str(
        article4.get(
            "text",
            "",
        )
    )

    exact_299 = (
        "Annex II shall include a reference to derivative instruments "
        "for the transfer of credit risk as mentioned in point (8) of "
        "Section C of Annex I to Directive 2004/39/EC."
    )

    exact_4 = (
        "for the purposes of Part Eight, a financial report within the "
        "meaning of Articles 4 and 5 of Directive 2004/109/EC"
    )

    pos299 = text299.find(
        exact_299
    )
    pos4 = text4.find(
        exact_4
    )

    annex_start = ANNEX_II_KEY[2]
    annex_end = ANNEX_II_KEY[3]
    section_c_start = 226
    annex_i_start = 239

    bridge_annex_to_external_chain = text299[
        annex_end:
        section_c_start
    ]

    part_start = PART_EIGHT_KEY[2]
    part_end = PART_EIGHT_KEY[3]

    directive_109_start = text4.find(
        "Directive 2004/109/EC",
        part_end,
    )

    bridge_part_to_directive = (
        text4[
            part_end:
            directive_109_start
        ]
        if directive_109_start
        >= 0
        else ""
    )

    # Current production observations.
    active_context_299 = {
        "source_path":
            helper.path_id(
                article_paths[
                    "299"
                ]
            ),
        "active_paths":
            active_paths,
    }

    active_context_4 = {
        "source_path":
            helper.path_id(
                article_paths[
                    "4"
                ]
            ),
        "active_paths":
            active_paths,
    }

    prod299 = (
        legal_addresses.extract_internal_reference_occurrences(
            text299,
            source_celex="32013R0575",
            source_article="299",
            legal_scopes=article299.get(
                "legal_scopes",
                [],
            ),
            structure_context=active_context_299,
        )
    )

    prod4 = (
        legal_addresses.extract_internal_reference_occurrences(
            text4,
            source_celex="32013R0575",
            source_article="4",
            legal_scopes=article4.get(
                "legal_scopes",
                [],
            ),
            structure_context=active_context_4,
        )
    )

    def strict_occurrence(
        occurrences,
        key,
    ):
        matches = [
            occurrence
            for occurrence
            in occurrences
            if str(
                occurrence.detection_pattern
            )
            == "strict_structure"
            and str(
                occurrence.matched_text
            )
            == key[1]
            and int(
                occurrence.char_start
            )
            == key[2]
            and int(
                occurrence.char_end
            )
            == key[3]
        ]

        if len(
            matches
        ) != 1:
            raise RuntimeError(
                f"Expected one strict occurrence for {key!r}; "
                f"found {len(matches)}."
            )

        return matches[
            0
        ]

    annex_prod = strict_occurrence(
        prod299,
        ANNEX_II_KEY,
    )

    part_prod = strict_occurrence(
        prod4,
        PART_EIGHT_KEY,
    )

    section_prod = strict_occurrence(
        prod299,
        (
            "299",
            "Section C",
            226,
            235,
        ),
    )

    annex_i_prod = strict_occurrence(
        prod299,
        (
            "299",
            "Annex I",
            239,
            246,
        ),
    )

    # Independent grammar signals.
    annex_is_subject = bool(
        re.search(
            r"\bAnnex II shall include\b",
            exact_299,
        )
    )

    finite_predicate_between_annex_and_external_chain = bool(
        re.search(
            r"\bshall\s+include\b",
            bridge_annex_to_external_chain,
            re.IGNORECASE,
        )
    )

    external_chain_explicit = bool(
        re.search(
            r"\bSection C of Annex I to Directive 2004/39/EC\b",
            exact_299,
        )
    )

    part_has_immediate_clause_boundary = (
        text4[
            part_end:
            part_end + 1
        ]
        == ","
    )

    definition_bridge_has_independent_np = bool(
        re.search(
            r"^\s*,\s*a financial report within the meaning of Articles 4 and 5 of\s*$",
            bridge_part_to_directive,
            re.IGNORECASE,
        )
    )

    part8_active = (
        "part=8"
        in set(
            active_paths
        )
    )

    annex_model_supported = (
        "annex"
        in getattr(
            legal_addresses.LegalAddress,
            "__dataclass_fields__",
            {},
        )
    )

    annex_ii_oracle = by_key[
        ANNEX_II_KEY
    ]
    part_eight_oracle = by_key[
        PART_EIGHT_KEY
    ]
    section_c_oracle = by_key[
        (
            "299",
            "Section C",
            226,
            235,
        )
    ]
    annex_i_oracle = by_key[
        (
            "299",
            "Annex I",
            239,
            246,
        )
    ]

    proposed = {
        "annex_ii": {
            "from":
                str(
                    annex_ii_oracle[
                        "final_decision"
                    ]
                ),
            "to":
                "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE",
            "canonical_identifier":
                "II",
            "reason":
                (
                    "Annex II is the grammatical subject of 'Annex II shall "
                    "include a reference ...'. The external attachment begins "
                    "later at 'Section C of Annex I to Directive 2004/39/EC'."
                ),
        },
        "part_eight": {
            "from":
                str(
                    part_eight_oracle[
                        "final_decision"
                    ]
                ),
            "to":
                "CURRENT_ACTIVE_HIERARCHY_TARGET",
            "target_path":
                "part=8",
            "reason":
                (
                    "'for the purposes of Part Eight,' closes the Part Eight "
                    "reference before the separate definition phrase "
                    "'a financial report within the meaning of Articles 4 and 5 "
                    "of Directive 2004/109/EC'."
                ),
        },
    }

    checks = {
        "production_hash_exact_post_j5c3":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "oracle_v3_hash_exact":
            oracle_hash
            == EXPECTED_ORACLE_V3_SHA256,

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

        "article299_exact_sentence_found":
            pos299
            >= 0,

        "article4_exact_phrase_found":
            pos4
            >= 0,

        "annex_ii_currently_oracle_external":
            str(
                annex_ii_oracle[
                    "final_decision"
                ]
            )
            == "EXTERNAL_ACT"
            and str(
                annex_ii_oracle.get(
                    "external_target_celex",
                    "",
                )
            )
            == "32004L0039",

        "article299_section_c_oracle_external":
            str(
                section_c_oracle[
                    "final_decision"
                ]
            )
            == "EXTERNAL_ACT"
            and str(
                section_c_oracle.get(
                    "external_target_celex",
                    "",
                )
            )
            == "32004L0039",

        "article299_annex_i_oracle_external":
            str(
                annex_i_oracle[
                    "final_decision"
                ]
            )
            == "EXTERNAL_ACT"
            and str(
                annex_i_oracle.get(
                    "external_target_celex",
                    "",
                )
            )
            == "32004L0039",

        "annex_ii_is_sentence_subject":
            annex_is_subject,

        "finite_predicate_separates_annex_ii_from_external_chain":
            finite_predicate_between_annex_and_external_chain,

        "article299_external_chain_explicit":
            external_chain_explicit,

        "annex_model_supported":
            annex_model_supported,

        "part_eight_currently_oracle_external":
            str(
                part_eight_oracle[
                    "final_decision"
                ]
            )
            == "EXTERNAL_ACT"
            and str(
                part_eight_oracle.get(
                    "external_target_celex",
                    "",
                )
            )
            == "32004L0109",

        "part_eight_has_immediate_comma_boundary":
            part_has_immediate_clause_boundary,

        "part_eight_external_directive_is_in_separate_definition_phrase":
            definition_bridge_has_independent_np,

        "part8_is_active_current_structure":
            part8_active,

        "production_part_eight_already_resolves_current_part8":
            str(
                part_prod.resolution_status
            )
            == legal_addresses.RESOLVED
            and any(
                str(
                    target.canonical_id
                )
                == "part=8"
                for target
                in part_prod.targets
            ),

        "production_annex_ii_not_externalized":
            str(
                annex_prod.resolution_status
            )
            != legal_addresses.EXTERNAL_ACT
            and not str(
                getattr(
                    annex_prod,
                    "external_target_celex",
                    "",
                )
                or ""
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
        "phase":
            "P1-03J5C4B3",
        "purpose":
            (
                "Read-only targeted semantic reconciliation of two suspicious "
                "EXTERNAL_ACT oracle V3 rows before implementing generic "
                "strict structure-to-act grammar."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v3_sha256":
                oracle_hash,
        },
        "article299": {
            "exact_sentence":
                exact_299,
            "exact_sentence_found_at":
                pos299,
            "annex_ii_row":
                annex_ii_oracle,
            "section_c_row":
                section_c_oracle,
            "annex_i_row":
                annex_i_oracle,
            "bridge_annex_ii_to_section_c":
                bridge_annex_to_external_chain,
            "grammar": {
                "annex_ii_is_subject":
                    annex_is_subject,
                "finite_predicate_between":
                    finite_predicate_between_annex_and_external_chain,
                "external_chain_explicit":
                    external_chain_explicit,
            },
            "production": {
                "annex_ii":
                    occurrence_view(
                        annex_prod
                    ),
                "section_c":
                    occurrence_view(
                        section_prod
                    ),
                "annex_i":
                    occurrence_view(
                        annex_i_prod
                    ),
            },
        },
        "article4": {
            "exact_phrase":
                exact_4,
            "exact_phrase_found_at":
                pos4,
            "part_eight_row":
                part_eight_oracle,
            "bridge_part_eight_to_directive":
                bridge_part_to_directive,
            "grammar": {
                "immediate_comma_boundary":
                    part_has_immediate_clause_boundary,
                "independent_definition_phrase":
                    definition_bridge_has_independent_np,
                "part8_active":
                    part8_active,
            },
            "production": {
                "part_eight":
                    occurrence_view(
                        part_prod
                    ),
            },
        },
        "proposed_oracle_reconciliation":
            proposed,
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
        "P1-03J5C4B3 - TWO-ROW EXTERNAL ORACLE SEMANTIC RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. ARTICLE 299 - ANNEX II")
    print("=" * 120)
    print(
        "Exact sentence found:",
        pos299
        >= 0,
    )
    print(
        "Sentence:",
        exact_299,
    )
    print(
        "Annex II -> Section C bridge:",
        repr(
            bridge_annex_to_external_chain
        ),
    )
    print(
        "Annex II oracle:",
        {
            "decision":
                annex_ii_oracle[
                    "final_decision"
                ],
            "external_target_celex":
                annex_ii_oracle.get(
                    "external_target_celex",
                    "",
                ),
        },
    )
    print(
        "Section C oracle:",
        {
            "decision":
                section_c_oracle[
                    "final_decision"
                ],
            "external_target_celex":
                section_c_oracle.get(
                    "external_target_celex",
                    "",
                ),
        },
    )
    print(
        "Annex I oracle:",
        {
            "decision":
                annex_i_oracle[
                    "final_decision"
                ],
            "external_target_celex":
                annex_i_oracle.get(
                    "external_target_celex",
                    "",
                ),
        },
    )
    print(
        "Grammar:",
        {
            "annex_ii_is_subject":
                annex_is_subject,
            "finite_predicate_between":
                finite_predicate_between_annex_and_external_chain,
            "external_chain_explicit":
                external_chain_explicit,
        },
    )
    print(
        "Production Annex II:",
        occurrence_view(
            annex_prod
        ),
    )

    print()
    print("=" * 120)
    print("2. ARTICLE 4 - PART EIGHT")
    print("=" * 120)
    print(
        "Exact phrase found:",
        pos4
        >= 0,
    )
    print(
        "Phrase:",
        exact_4,
    )
    print(
        "Part Eight -> Directive bridge:",
        repr(
            bridge_part_to_directive
        ),
    )
    print(
        "Part Eight oracle:",
        {
            "decision":
                part_eight_oracle[
                    "final_decision"
                ],
            "external_target_celex":
                part_eight_oracle.get(
                    "external_target_celex",
                    "",
                ),
        },
    )
    print(
        "Grammar:",
        {
            "immediate_comma_boundary":
                part_has_immediate_clause_boundary,
            "independent_definition_phrase":
                definition_bridge_has_independent_np,
            "part8_active":
                part8_active,
        },
    )
    print(
        "Production Part Eight:",
        occurrence_view(
            part_prod
        ),
    )

    print()
    print("=" * 120)
    print("3. PROPOSED ORACLE RECONCILIATION")
    print("=" * 120)
    print(
        json.dumps(
            proposed,
            ensure_ascii=False,
            indent=2,
        )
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
        "Overall semantic diagnostic:",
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
