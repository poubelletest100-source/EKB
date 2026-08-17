from __future__ import annotations

from collections import Counter
from hashlib import sha256
import importlib.util
import inspect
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
    / "test_p1_03j5c4d7"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "official_post_d6_target_aware_contract_green.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7"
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

EXPECTED_CONTEXTUAL_STATUS = Counter(
    {
        legal_addresses.RESOLVED: 5572,
        legal_addresses.EXTERNAL_ACT: 526,
        legal_addresses.UNRESOLVED: 19,
    }
)

EXPECTED_STRICT_STATUS = Counter(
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

CELEX_LITERAL_RE = re.compile(
    r"\b[0-9]{5}[A-Z][0-9]{4}\b"
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4d7",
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
    duplicate_strict_keys = []

    for article, occurrences in contextual_by_article.items():
        for occurrence in occurrences:
            if str(
                occurrence.detection_pattern
            ) != "strict_structure":
                continue

            key = key_for(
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

    oracle_keys = {
        oracle_key(
            row
        )
        for row
        in oracle_rows
    }

    missing_oracle_strict = sorted(
        oracle_keys
        - set(
            strict_by_key
        )
    )

    extra_strict = sorted(
        set(
            strict_by_key
        )
        - oracle_keys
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

    article520_exact = 0
    article520_failures = []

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

        okay = (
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

        if okay:
            article520_exact += 1
        else:
            article520_failures.append(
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

    unresolved_keys = {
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

    helper_source = inspect.getsource(
        legal_addresses._strict_host_scope_override_spans
    )

    helper_celex_literals = sorted(
        set(
            CELEX_LITERAL_RE.findall(
                helper_source
            )
        )
    )

    helper_article_520_literal = (
        '"520"' in helper_source
        or "'520'" in helper_source
    )

    helper_specific_celex_literals = any(
        token
        in helper_source
        for token
        in (
            "32012R0648",
            "32013R0575",
        )
    )

    helper_runtime_signals = {
        "uses_source_celex":
            "source_celex"
            in helper_source,

        "uses_scope_target_celex":
            "target_celex"
            in helper_source,

        "uses_active_hierarchy":
            "_strict_candidates_for_segment"
            in helper_source
            and "_strict_choose_candidate"
            in helper_source,

        "uses_pronominal_resolution":
            "_resolve_pronominal_external_target"
            in helper_source,

        "compares_proved_target_to_runtime_source":
            "!= canonical_source"
            in helper_source,
    }

    checks = {
        "production_hash_exact_post_d6":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "oracle_v4_hash_exact":
            oracle_hash
            == EXPECTED_ORACLE_V4_SHA256,

        "oracle_rows_1120":
            len(
                oracle_rows
            )
            == 1120,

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

        "contextual_status_post_d6_exact":
            contextual_status
            == EXPECTED_CONTEXTUAL_STATUS,

        "legacy_missing_0":
            not legacy_missing,

        "strict_occurrences_1120":
            len(
                strict_by_key
            )
            == 1120,

        "strict_keys_unique":
            not duplicate_strict_keys,

        "oracle_strict_key_coverage_exact":
            not missing_oracle_strict
            and not extra_strict,

        "strict_status_post_d6_exact":
            strict_status
            == EXPECTED_STRICT_STATUS,

        "article520_rows_4":
            len(
                article520_rows
            )
            == 4,

        "article520_4_exact_host_target_with_emir_scope":
            article520_exact
            == 4
            and not article520_failures,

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

        "failclosed_rows_6":
            len(
                failclosed_rows
            )
            == 6,

        "failclosed_6_safe":
            failclosed_safe
            == 6
            and not failclosed_failures,

        "strict_unresolved_6":
            strict_status[
                legal_addresses.UNRESOLVED
            ]
            == 6,

        "strict_unresolved_are_failclosed_only":
            unresolved_keys
            == failclosed_keys,

        "no_nonexternal_row_externalized":
            not nonexternal_became_external,

        "generic_helper_has_no_celex_literal":
            not helper_celex_literals,

        "generic_helper_has_no_article520_literal":
            not helper_article_520_literal,

        "generic_helper_has_no_specific_current_celex":
            not helper_specific_celex_literals,

        "generic_helper_uses_runtime_source_celex":
            helper_runtime_signals[
                "uses_source_celex"
            ],

        "generic_helper_uses_runtime_scope_target":
            helper_runtime_signals[
                "uses_scope_target_celex"
            ],

        "generic_helper_uses_runtime_active_hierarchy":
            helper_runtime_signals[
                "uses_active_hierarchy"
            ],

        "generic_helper_uses_textual_antecedent_resolution":
            helper_runtime_signals[
                "uses_pronominal_resolution"
            ],

        "generic_helper_compares_proved_target_to_runtime_source":
            helper_runtime_signals[
                "compares_proved_target_to_runtime_source"
            ],

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J5C4D7",
        "purpose":
            (
                "Official post-D6 GREEN contract for generic target-aware "
                "host-act override inside resolved foreign legal scopes."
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
        "semantic_classes": {
            "target_aware_scoped_current": {
                "rows":
                    len(
                        article520_rows
                    ),
                "exact":
                    article520_exact,
                "failures":
                    article520_failures,
            },
            "external": {
                "exact":
                    external_exact,
                "failures":
                    external_failures,
            },
            "ordinary_current": {
                "exact":
                    ordinary_current_exact,
                "failures":
                    ordinary_current_failures,
            },
            "annex": {
                "exact":
                    annex_exact,
                "failures":
                    annex_failures,
            },
            "subsection": {
                "exact":
                    subsection_exact,
                "failures":
                    subsection_failures,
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
        },
        "strict_unresolved_keys": [
            list(
                key
            )
            for key
            in sorted(
                unresolved_keys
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
        "genericity": {
            "helper_celex_literals":
                helper_celex_literals,
            "helper_article_520_literal":
                helper_article_520_literal,
            "helper_specific_celex_literals":
                helper_specific_celex_literals,
            "runtime_signals":
                helper_runtime_signals,
        },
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
        "P1-03J5C4D7 - OFFICIAL POST-D6 GENERIC TARGET-AWARE CONTRACT"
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
    print("2. GLOBAL NON-REGRESSION")
    print("=" * 120)
    print(
        "Legacy/no-context:",
        baseline_total,
        dict(
            sorted(
                baseline_status.items()
            )
        ),
    )
    print(
        "Contextual:",
        contextual_total,
        dict(
            sorted(
                contextual_status.items()
            )
        ),
    )
    print(
        "Strict:",
        len(
            strict_by_key
        ),
        dict(
            sorted(
                strict_status.items()
            )
        ),
    )
    print(
        "Legacy missing:",
        len(
            legacy_missing
        ),
    )

    print()
    print("=" * 120)
    print("3. SEMANTIC CONTRACT")
    print("=" * 120)
    print(
        "Target-aware scoped-current:",
        article520_exact,
        "/ 4",
    )
    print(
        "External:",
        external_exact,
        "/ 50",
    )
    print(
        "Ordinary current:",
        ordinary_current_exact,
        "/ 973",
    )
    print(
        "Annex:",
        annex_exact,
        "/ 58",
    )
    print(
        "Subsection:",
        subsection_exact,
        "/ 29",
    )
    print(
        "Fail-closed:",
        failclosed_safe,
        "/ 6",
    )
    print(
        "Strict unresolved keys:",
        sorted(
            unresolved_keys
        ),
    )

    print()
    print("=" * 120)
    print("4. GENERICITY / NO HARDCODING")
    print("=" * 120)
    print(
        "CELEX literals in helper:",
        helper_celex_literals,
    )
    print(
        "Article 520 literal in helper:",
        helper_article_520_literal,
    )
    print(
        "Specific current CELEX literals:",
        helper_specific_celex_literals,
    )
    print(
        "Runtime signals:",
        helper_runtime_signals,
    )

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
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
    print("6. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall official post-D6 target-aware contract:",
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
