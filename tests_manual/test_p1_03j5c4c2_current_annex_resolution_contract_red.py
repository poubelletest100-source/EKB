from __future__ import annotations

from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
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
    / "test_p1_03j5c4c2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "current_annex_resolution_contract_red.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "8ad6822114384a75b8c7af1e0ec6d375fab608424061f25c3f92b7288a0acce7"
)

EXPECTED_ORACLE_V4_SHA256 = (
    "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec"
)

CURRENT_ANNEX = "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE"

ANNEX_RE = re.compile(
    r"^Annex\s+(?P<annex>[IVXLCDM]+|[A-Z]|\d+[A-Za-z]?)$"
)

EXPECTED_ANNEX_DISTRIBUTION = Counter(
    {
        "I": 19,
        "II": 36,
        "III": 3,
    }
)

EXPECTED_PRE_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 1002,
        legal_addresses.EXTERNAL_ACT: 50,
        legal_addresses.UNRESOLVED: 68,
    }
)

EXPECTED_POST_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 1060,
        legal_addresses.EXTERNAL_ACT: 50,
        legal_addresses.UNRESOLVED: 10,
    }
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4c2",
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

    annex_rows = [
        row
        for row
        in oracle.get(
            "rows",
            [],
        )
        if str(
            row.get(
                "final_decision",
                "",
            )
        )
        == CURRENT_ANNEX
    ]

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    active_path_ids = {
        str(
            path
        )
        for path
        in active_paths
    }

    strict_by_key = {}

    for article, document in articles.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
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

        for occurrence in occurrences:
            if str(
                occurrence.detection_pattern
            ) != "strict_structure":
                continue

            key = (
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

    annex_distribution = Counter()

    current_pre_unresolved = 0
    post_contract_exact = 0

    pre_state_failures = []
    product_failures = []
    no_stage3_target_violations = []

    row_details = []

    for row in annex_rows:
        article = str(
            row[
                "source_article"
            ]
        )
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

        matched_text = str(
            row[
                "matched_text"
            ]
        ).replace(
            "\xa0",
            " ",
        )

        match = ANNEX_RE.fullmatch(
            matched_text
        )

        if match is None:
            raise RuntimeError(
                f"Unparseable Annex lexeme in frozen oracle row: {row}"
            )

        annex_token = match.group(
            "annex"
        ).upper()

        annex_distribution[
            annex_token
        ] += 1

        key = (
            article,
            start,
            end,
        )

        occurrence = strict_by_key.get(
            key
        )

        if occurrence is None:
            raise RuntimeError(
                f"Missing strict occurrence for Annex oracle row: {row}"
            )

        current_pre_ok = (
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
            and str(
                getattr(
                    occurrence,
                    "effective_scope_celex",
                    "",
                )
                or ""
            )
            == ""
        )

        if current_pre_ok:
            current_pre_unresolved += 1
        else:
            pre_state_failures.append(
                {
                    "row":
                        row,
                    "occurrence":
                        occurrence_view(
                            occurrence
                        ),
                }
            )

        expected_canonical_id = (
            f"annex={annex_token}"
        )

        product_ok = (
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
            == expected_canonical_id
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
            and str(
                getattr(
                    occurrence,
                    "effective_scope_celex",
                    "",
                )
                or ""
            )
            == ""
        )

        if product_ok:
            post_contract_exact += 1
        else:
            product_failures.append(
                {
                    "row":
                        row,
                    "expected_target":
                        expected_canonical_id,
                    "occurrence":
                        occurrence_view(
                            occurrence
                        ),
                }
            )

        # A LegalAddress target is allowed and required, but no Annex path may
        # masquerade as an active Stage3 hierarchy/document target.
        if expected_canonical_id in active_path_ids:
            no_stage3_target_violations.append(
                {
                    "row":
                        row,
                    "canonical_id":
                        expected_canonical_id,
                }
            )

        row_details.append(
            {
                "source_article":
                    article,
                "matched_text":
                    str(
                        row[
                            "matched_text"
                        ]
                    ),
                "span": [
                    start,
                    end,
                ],
                "canonical_annex":
                    annex_token,
                "expected_target":
                    expected_canonical_id,
                "current_occurrence":
                    occurrence_view(
                        occurrence
                    ),
            }
        )

    transition_checks = {
        "production_hash_exact_post_b8c":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "oracle_v4_hash_exact":
            oracle_hash
            == EXPECTED_ORACLE_V4_SHA256,

        "annex_rows_58":
            len(
                annex_rows
            )
            == 58,

        "annex_distribution_exact":
            annex_distribution
            == EXPECTED_ANNEX_DISTRIBUTION,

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

        "active_hierarchy_has_no_annex_target":
            not any(
                "annex="
                in path.lower()
                for path
                in active_path_ids
            ),

        "strict_occurrences_1120":
            len(
                strict_by_key
            )
            == 1120,

        "strict_status_pre_annex_exact":
            strict_status
            == EXPECTED_PRE_STATUS,

        "all_58_currently_unresolved_targetless":
            current_pre_unresolved
            == 58
            and not pre_state_failures,

        "network_not_used":
            True,
    }

    product_contract_checks = {
        "all_58_annex_rows_resolved":
            post_contract_exact
            == 58
            and not product_failures,

        "all_58_have_exact_single_annex_legal_address":
            post_contract_exact
            == 58
            and not product_failures,

        "annex_targets_remain_inside_host_act":
            all(
                not str(
                    detail[
                        "current_occurrence"
                    ][
                        "external_target_celex"
                    ]
                )
                for detail
                in row_details
            ),

        "no_annex_target_is_an_active_stage3_path":
            not no_stage3_target_violations,

        "strict_status_post_annex_expected":
            strict_status
            == EXPECTED_POST_STATUS,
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
            "P1-03J5C4C2",
        "purpose":
            (
                "RED production contract for current-act Annex references. "
                "Each Annex must resolve to one LegalAddress(annex=...), while "
                "remaining outside the active Stage3 hierarchy/document target universe."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v4_sha256":
                oracle_hash,
        },
        "annex_distribution":
            dict(
                sorted(
                    annex_distribution.items()
                )
            ),
        "current_strict_status":
            dict(
                sorted(
                    strict_status.items()
                )
            ),
        "expected_post_strict_status":
            dict(
                sorted(
                    EXPECTED_POST_STATUS.items()
                )
            ),
        "current_pre_unresolved":
            current_pre_unresolved,
        "post_contract_exact":
            post_contract_exact,
        "pre_state_failures":
            pre_state_failures,
        "product_failures":
            product_failures,
        "no_stage3_target_violations":
            no_stage3_target_violations,
        "rows":
            row_details,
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
        "P1-03J5C4C2 - CURRENT ANNEX RESOLUTION CONTRACT (RED)"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS / CURRENT STATE")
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
        "Annex rows:",
        len(
            annex_rows
        ),
    )
    print(
        "Annex distribution:",
        dict(
            sorted(
                annex_distribution.items()
            )
        ),
    )
    print(
        "Current strict status:",
        dict(
            sorted(
                strict_status.items()
            )
        ),
    )
    print(
        "Currently UNRESOLVED targetless Annex rows:",
        current_pre_unresolved,
        "/ 58",
    )

    print()
    print("=" * 120)
    print("2. FUTURE ANNEX PRODUCT CONTRACT")
    print("=" * 120)
    print(
        "Exact RESOLVED Annex rows:",
        post_contract_exact,
        "/ 58",
    )
    print(
        "Expected post-Annex strict status:",
        dict(
            sorted(
                EXPECTED_POST_STATUS.items()
            )
        ),
    )
    print(
        "Active Stage3 Annex target violations:",
        len(
            no_stage3_target_violations
        ),
    )

    print()
    print("First product failures:")

    for item in product_failures[:20]:
        print(
            item
        )

    print()
    print("=" * 120)
    print("3. TRANSITION ASSERTIONS")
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
    print("4. PRODUCT CONTRACT ASSERTIONS")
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
    print("5. RESULT")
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
        "Annex product contract:",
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
        "Expected pre-production Annex state: RED"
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
