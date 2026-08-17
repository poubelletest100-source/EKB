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
    / "test_p1_03j5c4d3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "article520_target_aware_host_override_contract_red.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "49887369a116b2de8f8802842f7edf879c05744e92e041cf72088af054b294f7"
)

EXPECTED_ORACLE_V4_SHA256 = (
    "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec"
)

EXPECTED_BASELINE_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 4508,
        legal_addresses.EXTERNAL_ACT: 476,
        legal_addresses.UNRESOLVED: 13,
    }
)

EXPECTED_PRE_CONTEXTUAL_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 5568,
        legal_addresses.EXTERNAL_ACT: 526,
        legal_addresses.UNRESOLVED: 23,
    }
)

EXPECTED_POST_CONTEXTUAL_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 5572,
        legal_addresses.EXTERNAL_ACT: 526,
        legal_addresses.UNRESOLVED: 19,
    }
)

EXPECTED_PRE_STRICT_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 1060,
        legal_addresses.EXTERNAL_ACT: 50,
        legal_addresses.UNRESOLVED: 10,
    }
)

EXPECTED_POST_STRICT_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 1064,
        legal_addresses.EXTERNAL_ACT: 50,
        legal_addresses.UNRESOLVED: 6,
    }
)

CURRENT_ACTIVE = "CURRENT_ACTIVE_HIERARCHY_TARGET"
CURRENT_ANNEX = "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE"
CURRENT_SUBSECTION = "CURRENT_MODEL_UNREPRESENTABLE_SUBSECTION"
EXTERNAL = "EXTERNAL_ACT"
FAIL_DANGLING = "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE"
FAIL_DELETED = "FAIL_CLOSED_DELETED_STRUCTURE"

ARTICLE520_EXPECTED = {
    ("520", 3431, 3441):
        "part=3/title=V",
    ("520", 3443, 3450):
        "part=3/title=V",
    ("520", 3604, 3614):
        "part=3/title=II",
    ("520", 3616, 3624):
        "part=3/title=II",
}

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


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4d3",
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


def key_for(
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


def oracle_key(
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
    }


def exact_external(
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


def exact_current(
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

    for article, occurrences in contextual_by_article.items():
        for occurrence in occurrences:
            if str(
                occurrence.detection_pattern
            ) != "strict_structure":
                continue

            strict_by_key[
                key_for(
                    article,
                    occurrence,
                )
            ] = occurrence

    strict_status = Counter(
        str(
            occurrence.resolution_status
        )
        for occurrence
        in strict_by_key.values()
    )

    article520_rows = [
        row
        for row
        in oracle_rows
        if oracle_key(
            row
        )
        in ARTICLE520_EXPECTED
    ]

    failclosed_rows = [
        row
        for row
        in oracle_rows
        if str(
            row.get(
                "final_decision",
                "",
            )
        )
        in {
            FAIL_DANGLING,
            FAIL_DELETED,
        }
    ]

    failclosed_keys = {
        oracle_key(
            row
        )
        for row
        in failclosed_rows
    }

    current_article520_held = 0
    future_article520_exact = 0
    future_article520_failures = []

    for row in article520_rows:
        key = oracle_key(
            row
        )

        occurrence = strict_by_key[
            key
        ]

        expected_path = (
            ARTICLE520_EXPECTED[
                key
            ]
        )

        currently_held = (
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

        if currently_held:
            current_article520_held += 1

        future_exact = (
            exact_current(
                occurrence,
                expected_path,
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
            and not str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            )
        )

        if future_exact:
            future_article520_exact += 1
        else:
            future_article520_failures.append(
                {
                    "row":
                        row,
                    "expected_target":
                        expected_path,
                    "occurrence":
                        occurrence_view(
                            occurrence
                        ),
                }
            )

    failclosed_safe = 0
    failclosed_failures = []

    for row in failclosed_rows:
        key = oracle_key(
            row
        )

        occurrence = strict_by_key[
            key
        ]

        if exact_unresolved_targetless(
            occurrence
        ):
            failclosed_safe += 1
        else:
            failclosed_failures.append(
                {
                    "row":
                        row,
                    "occurrence":
                        occurrence_view(
                            occurrence
                        ),
                }
            )

    current_unresolved_keys = {
        key
        for key, occurrence
        in strict_by_key.items()
        if str(
            occurrence.resolution_status
        )
        == legal_addresses.UNRESOLVED
    }

    external_exact = 0
    external_failures = []
    external_target_distribution = Counter()

    ordinary_current_exact = 0
    ordinary_current_failures = []

    annex_exact = 0
    annex_failures = []

    subsection_exact = 0
    subsection_failures = []

    nonexternal_became_external = []

    for row in oracle_rows:
        decision = str(
            row.get(
                "final_decision",
                "",
            )
        )

        key = oracle_key(
            row
        )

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

            if exact_external(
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

        elif (
            decision
            == CURRENT_ACTIVE
            and key
            not in ARTICLE520_EXPECTED
        ):
            expected_path = str(
                row.get(
                    "final_current_target_path",
                    "",
                )
                or ""
            )

            if exact_current(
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

            okay = (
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
                annex_exact += 1
            else:
                annex_failures.append(
                    {
                        "row":
                            row,
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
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

    transition_checks = {
        "production_hash_exact_post_annex":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "oracle_v4_hash_exact":
            oracle_hash
            == EXPECTED_ORACLE_V4_SHA256,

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
            == 4997,

        "baseline_status_exact":
            baseline_status
            == EXPECTED_BASELINE_STATUS,

        "contextual_6117":
            contextual_total
            == 6117,

        "contextual_status_pre_d3_exact":
            contextual_status
            == EXPECTED_PRE_CONTEXTUAL_STATUS,

        "legacy_missing_0":
            not legacy_missing,

        "strict_occurrences_1120":
            len(
                strict_by_key
            )
            == 1120,

        "strict_status_pre_d3_exact":
            strict_status
            == EXPECTED_PRE_STRICT_STATUS,

        "article520_target_aware_rows_4":
            len(
                article520_rows
            )
            == 4,

        "article520_currently_held_4":
            current_article520_held
            == 4,

        "failclosed_rows_6":
            len(
                failclosed_rows
            )
            == 6,

        "failclosed_6_currently_safe":
            failclosed_safe
            == 6
            and not failclosed_failures,

        "external_50_exact":
            external_exact
            == 50
            and not external_failures,

        "external_target_distribution_exact":
            external_target_distribution
            == EXPECTED_EXTERNAL_TARGETS,

        "ordinary_current_973_exact":
            ordinary_current_exact
            == 973
            and not ordinary_current_failures,

        "annex_58_exact":
            annex_exact
            == 58
            and not annex_failures,

        "subsection_29_exact":
            subsection_exact
            == 29
            and not subsection_failures,

        "no_nonexternal_row_externalized":
            not nonexternal_became_external,

        "network_not_used":
            True,
    }

    product_checks = {
        "article520_4_resolved_exact_host_target":
            future_article520_exact
            == 4
            and not future_article520_failures,

        "article520_4_preserve_effective_emir_scope":
            all(
                str(
                    getattr(
                        strict_by_key[
                            oracle_key(
                                row
                            )
                        ],
                        "effective_scope_celex",
                        "",
                    )
                    or ""
                )
                == "32012R0648"
                for row
                in article520_rows
            ),

        "article520_4_not_externalized":
            all(
                str(
                    strict_by_key[
                        oracle_key(
                            row
                        )
                    ].resolution_status
                )
                != legal_addresses.EXTERNAL_ACT
                and not str(
                    getattr(
                        strict_by_key[
                            oracle_key(
                                row
                            )
                        ],
                        "external_target_celex",
                        "",
                    )
                    or ""
                )
                for row
                in article520_rows
            ),

        "strict_status_post_target_aware_expected":
            strict_status
            == EXPECTED_POST_STRICT_STATUS,

        "contextual_status_post_target_aware_expected":
            contextual_status
            == EXPECTED_POST_CONTEXTUAL_STATUS,

        "strict_unresolved_are_failclosed_only":
            current_unresolved_keys
            == failclosed_keys,
    }

    transition_green = all(
        transition_checks.values()
    )

    product_green = all(
        product_checks.values()
    )

    overall = (
        transition_green
        and product_green
    )

    payload = {
        "phase":
            "P1-03J5C4D3",
        "purpose":
            (
                "RED product contract for target-aware host-act override inside a "
                "resolved foreign legal scope. Four Article 520 strict references "
                "must resolve to CRR hierarchy targets while preserving EMIR as "
                "effective_scope_celex."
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
        },
        "article520": {
            "current_held":
                current_article520_held,
            "future_exact":
                future_article520_exact,
            "failures":
                future_article520_failures,
        },
        "failclosed": {
            "rows":
                len(
                    failclosed_rows
                ),
            "safe":
                failclosed_safe,
            "failures":
                failclosed_failures,
        },
        "current_unresolved_keys": [
            list(
                key
            )
            for key
            in sorted(
                current_unresolved_keys
            )
        ],
        "expected_failclosed_keys": [
            list(
                key
            )
            for key
            in sorted(
                failclosed_keys
            )
        ],
        "transition_checks":
            transition_checks,
        "product_checks":
            product_checks,
        "transition_green":
            transition_green,
        "product_green":
            product_green,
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
        "P1-03J5C4D3 - ARTICLE 520 TARGET-AWARE HOST OVERRIDE CONTRACT (RED)"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. CURRENT FROZEN STATE")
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
        "Baseline status:",
        dict(
            sorted(
                baseline_status.items()
            )
        ),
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
        "Strict status:",
        dict(
            sorted(
                strict_status.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. ARTICLE 520 TARGET-AWARE CONTRACT")
    print("=" * 120)
    print(
        "Currently held:",
        current_article520_held,
        "/ 4",
    )
    print(
        "Future exact host-target resolved:",
        future_article520_exact,
        "/ 4",
    )
    print(
        "Expected post-target-aware strict status:",
        dict(
            sorted(
                EXPECTED_POST_STRICT_STATUS.items()
            )
        ),
    )
    print(
        "Expected post-target-aware contextual status:",
        dict(
            sorted(
                EXPECTED_POST_CONTEXTUAL_STATUS.items()
            )
        ),
    )

    print()
    print("First Article 520 product failures:")

    for item in future_article520_failures:
        print(
            item
        )

    print()
    print("=" * 120)
    print("3. PROTECTED CLASSES")
    print("=" * 120)
    print(
        "External exact:",
        external_exact,
        "/ 50",
    )
    print(
        "Ordinary current exact:",
        ordinary_current_exact,
        "/ 973",
    )
    print(
        "Annex exact:",
        annex_exact,
        "/ 58",
    )
    print(
        "Subsection exact:",
        subsection_exact,
        "/ 29",
    )
    print(
        "Fail-closed safe:",
        failclosed_safe,
        "/ 6",
    )
    print(
        "Current strict unresolved:",
        len(
            current_unresolved_keys
        ),
    )
    print(
        "Expected final unresolved fail-closed only:",
        len(
            failclosed_keys
        ),
    )

    print()
    print("=" * 120)
    print("4. TRANSITION ASSERTIONS")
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
    print("5. PRODUCT CONTRACT ASSERTIONS")
    print("=" * 120)

    for name, passed in product_checks.items():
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
    print("6. RESULT")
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
        "Target-aware product contract:",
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
        "Expected pre-fix state: RED"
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
