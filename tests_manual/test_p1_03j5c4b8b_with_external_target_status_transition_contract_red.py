from __future__ import annotations

from collections import Counter
from hashlib import sha256
import importlib.util
import inspect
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
    / "test_p1_03j5c4b8b"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "with_external_target_status_transition_contract_red.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "7c34b0895a7cb79304eb8741dd8cf41ec7ff5a37326edafa99d5d4b28fcdf789"
)

EXPECTED_ORACLE_V4_SHA256 = (
    "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec"
)

EXTERNAL = "EXTERNAL_ACT"


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4b8b",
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
        "effective_scope_celex":
            str(
                getattr(
                    occurrence,
                    "effective_scope_celex",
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

    external_rows = [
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
        == EXTERNAL
    ]

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    transformer = getattr(
        legal_addresses,
        "_with_external_target",
        None,
    )
    strict_collector = getattr(
        legal_addresses,
        "_collect_strict_structure_external_bindings",
        None,
    )

    if not callable(
        transformer
    ):
        raise RuntimeError(
            "_with_external_target unavailable."
        )

    if not callable(
        strict_collector
    ):
        raise RuntimeError(
            "_collect_strict_structure_external_bindings unavailable."
        )

    transformer_source = inspect.getsource(
        transformer
    )

    contextual_cache = {}
    binding_kind_by_key = {}

    for article in sorted(
        {
            str(
                row[
                    "source_article"
                ]
            )
            for row
            in external_rows
        }
    ):
        document = articles[
            article
        ]
        text = str(
            document.get(
                "text",
                "",
            )
        )
        scopes = legal_addresses._validate_legal_scopes(
            document.get(
                "legal_scopes",
                [],
            ),
            text_length=len(
                text
            ),
        )

        for binding in strict_collector(
            text,
            source_celex=SOURCE_CELEX,
            source_article=article,
            scopes=scopes,
        ):
            key = (
                article,
                int(
                    binding.char_start
                ),
                int(
                    binding.char_end
                ),
                str(
                    binding.target_celex
                ),
            )
            binding_kind_by_key[
                key
            ] = str(
                binding.binding_kind
            )

    exact_external_rows = []
    unresolved_with_target_rows = []
    other_rows = []
    final_status_by_binding_kind = Counter()

    for row in external_rows:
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
        expected_celex = str(
            row.get(
                "external_target_celex",
                "",
            )
            or ""
        )

        if article not in contextual_cache:
            document = articles[
                article
            ]
            text = str(
                document.get(
                    "text",
                    "",
                )
            )

            contextual_cache[
                article
            ] = (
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

        matches = [
            occurrence
            for occurrence
            in contextual_cache[
                article
            ]
            if str(
                occurrence.detection_pattern
            )
            == "strict_structure"
            and int(
                occurrence.char_start
            )
            == start
            and int(
                occurrence.char_end
            )
            == end
        ]

        if len(
            matches
        ) != 1:
            other_rows.append(
                {
                    "row":
                        row,
                    "reason":
                        "STRICT_OCCURRENCE_COUNT",
                    "count":
                        len(
                            matches
                        ),
                }
            )
            continue

        occurrence = matches[
            0
        ]

        binding_kind = binding_kind_by_key.get(
            (
                article,
                start,
                end,
                expected_celex,
            ),
            "",
        )

        final_status_by_binding_kind[
            (
                binding_kind,
                str(
                    occurrence.resolution_status
                ),
            )
        ] += 1

        item = {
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
            "expected_celex":
                expected_celex,
            "binding_kind":
                binding_kind,
            "occurrence":
                occurrence_view(
                    occurrence
                ),
        }

        if (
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
        ):
            exact_external_rows.append(
                item
            )
        elif (
            str(
                occurrence.resolution_status
            )
            == legal_addresses.UNRESOLVED
            and str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            )
            == expected_celex
        ):
            unresolved_with_target_rows.append(
                item
            )
        else:
            other_rows.append(
                item
            )

    if not unresolved_with_target_rows:
        raise RuntimeError(
            "No UNRESOLVED+external_target real occurrence available."
        )

    unresolved_sample = unresolved_with_target_rows[
        0
    ]
    unresolved_article = unresolved_sample[
        "source_article"
    ]
    unresolved_start, unresolved_end = (
        unresolved_sample[
            "span"
        ]
    )
    unresolved_occurrence = next(
        occurrence
        for occurrence
        in contextual_cache[
            unresolved_article
        ]
        if int(
            occurrence.char_start
        )
        == unresolved_start
        and int(
            occurrence.char_end
        )
        == unresolved_end
        and str(
            occurrence.detection_pattern
        )
        == "strict_structure"
    )

    unresolved_rebound = transformer(
        unresolved_occurrence,
        target_celex=unresolved_sample[
            "expected_celex"
        ],
    )

    resolved_sample = (
        exact_external_rows[
            0
        ]
        if exact_external_rows
        else None
    )

    # Direct product contract:
    # Once a phrase binding has proved a foreign CELEX, a strict_structure
    # occurrence must be EXTERNAL_ACT even if its hierarchy resolver had
    # previously left it UNRESOLVED.
    transition_checks = {
        "production_hash_exact_post_b7c":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "oracle_v4_hash_exact":
            oracle_hash
            == EXPECTED_ORACLE_V4_SHA256,

        "external_rows_50":
            len(
                external_rows
            )
            == 50,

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

        "current_exact_external_5":
            len(
                exact_external_rows
            )
            == 5,

        "current_unresolved_with_correct_external_target_45":
            len(
                unresolved_with_target_rows
            )
            == 45,

        "other_external_rows_0":
            not other_rows,

        "network_not_used":
            True,
    }

    product_contract_checks = {
        "with_external_target_promotes_unresolved_strict_to_external_act":
            str(
                unresolved_rebound.resolution_status
            )
            == legal_addresses.EXTERNAL_ACT,

        "with_external_target_clears_current_targets":
            not unresolved_rebound.targets,

        "with_external_target_preserves_proven_celex":
            str(
                getattr(
                    unresolved_rebound,
                    "external_target_celex",
                    "",
                )
                or ""
            )
            == unresolved_sample[
                "expected_celex"
            ],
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

    status_kind_serialized = {
        f"{kind}|{status}":
            count
        for (
            kind,
            status,
        ), count
        in sorted(
            final_status_by_binding_kind.items()
        )
    }

    payload = {
        "phase":
            "P1-03J5C4B8B",
        "purpose":
            (
                "Focused RED contract for _with_external_target after B8A "
                "proved 50/50 correct bindings but only 5/50 EXTERNAL_ACT. "
                "Verifies whether a proven foreign CELEX promotes an "
                "UNRESOLVED strict_structure occurrence to EXTERNAL_ACT."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v4_sha256":
                oracle_hash,
        },
        "transformer_source":
            transformer_source,
        "current_partition": {
            "exact_external_count":
                len(
                    exact_external_rows
                ),
            "unresolved_with_correct_external_target_count":
                len(
                    unresolved_with_target_rows
                ),
            "other_count":
                len(
                    other_rows
                ),
            "final_status_by_binding_kind":
                status_kind_serialized,
            "exact_external_rows":
                exact_external_rows,
            "unresolved_with_target_samples":
                unresolved_with_target_rows[:20],
            "other_rows":
                other_rows,
        },
        "direct_unresolved_rebind": {
            "before":
                occurrence_view(
                    unresolved_occurrence
                ),
            "after":
                occurrence_view(
                    unresolved_rebound
                ),
        },
        "resolved_sample":
            resolved_sample,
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
        "P1-03J5C4B8B - _with_external_target STATUS TRANSITION CONTRACT (RED)"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. CURRENT 50-ROW PARTITION")
    print("=" * 120)
    print(
        "Exact EXTERNAL_ACT:",
        len(
            exact_external_rows
        ),
        "/ 50",
    )
    print(
        "UNRESOLVED + correct external_target_celex:",
        len(
            unresolved_with_target_rows
        ),
        "/ 50",
    )
    print(
        "Other:",
        len(
            other_rows
        ),
    )
    print(
        "Status by binding kind:",
        status_kind_serialized,
    )

    print()
    print("Exact EXTERNAL_ACT rows:")
    for item in exact_external_rows:
        print(
            {
                "source_article":
                    item[
                        "source_article"
                    ],
                "matched_text":
                    item[
                        "matched_text"
                    ],
                "span":
                    item[
                        "span"
                    ],
                "binding_kind":
                    item[
                        "binding_kind"
                    ],
                "expected_celex":
                    item[
                        "expected_celex"
                    ],
            }
        )

    print()
    print("=" * 120)
    print("2. _with_external_target SOURCE")
    print("=" * 120)
    print(
        transformer_source
    )

    print()
    print("=" * 120)
    print("3. DIRECT UNRESOLVED REBIND")
    print("=" * 120)
    print(
        "Before:",
        occurrence_view(
            unresolved_occurrence
        ),
    )
    print(
        "After:",
        occurrence_view(
            unresolved_rebound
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
        "_with_external_target product contract:",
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
        "Expected pre-fix: RED if UNRESOLVED strict refs retain status "
        "despite proven external CELEX."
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
