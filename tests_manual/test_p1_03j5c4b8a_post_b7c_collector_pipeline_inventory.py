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
    / "test_p1_03j5c4b8a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "post_b7c_collector_pipeline_inventory.json"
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
        "p1_03j5b_helper_for_j5c4b8a",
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


def binding_view(binding) -> dict:
    return {
        "span": [
            int(
                binding.char_start
            ),
            int(
                binding.char_end
            ),
        ],
        "target_celex":
            str(
                binding.target_celex
            ),
        "binding_kind":
            str(
                binding.binding_kind
            ),
    }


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
        "pattern":
            str(
                occurrence.detection_pattern
            ),
        "kind":
            str(
                occurrence.reference_kind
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

    strict_collector = getattr(
        legal_addresses,
        "_collect_strict_structure_external_bindings",
        None,
    )
    full_collector = getattr(
        legal_addresses,
        "_collect_external_phrase_bindings",
        None,
    )

    if not callable(
        strict_collector
    ):
        raise RuntimeError(
            "_collect_strict_structure_external_bindings unavailable."
        )

    if not callable(
        full_collector
    ):
        raise RuntimeError(
            "_collect_external_phrase_bindings unavailable."
        )

    row_results = []
    strict_binding_kind_counter = Counter()
    exact_strict_binding_count = 0
    exact_full_binding_count = 0
    exact_pipeline_count = 0

    collector_missing = []
    pipeline_missing = []

    contextual_cache = {}

    external_articles = sorted(
        {
            str(
                row[
                    "source_article"
                ]
            )
            for row
            in external_rows
        }
    )

    collector_totals_by_article = {}
    collector_kind_totals = Counter()

    for article in external_articles:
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

        article_bindings = list(
            strict_collector(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                scopes=scopes,
            )
        )

        collector_totals_by_article[
            article
        ] = len(
            article_bindings
        )

        for binding in article_bindings:
            collector_kind_totals[
                str(
                    binding.binding_kind
                )
            ] += 1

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

        document = articles[
            article
        ]
        text = str(
            document.get(
                "text",
                "",
            )
        )
        raw_scopes = document.get(
            "legal_scopes",
            [],
        )
        scopes = legal_addresses._validate_legal_scopes(
            raw_scopes,
            text_length=len(
                text
            ),
        )

        strict_bindings = list(
            strict_collector(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                scopes=scopes,
            )
        )

        strict_at_span = [
            binding
            for binding
            in strict_bindings
            if int(
                binding.char_start
            )
            == start
            and int(
                binding.char_end
            )
            == end
        ]

        strict_exact = [
            binding
            for binding
            in strict_at_span
            if str(
                binding.target_celex
            )
            == expected_celex
        ]

        for binding in strict_at_span:
            strict_binding_kind_counter[
                str(
                    binding.binding_kind
                )
            ] += 1

        if strict_exact:
            exact_strict_binding_count += 1
        else:
            collector_missing.append(
                {
                    "row":
                        row,
                    "strict_bindings_at_span": [
                        binding_view(
                            binding
                        )
                        for binding
                        in strict_at_span
                    ],
                    "all_strict_bindings_in_article": [
                        binding_view(
                            binding
                        )
                        for binding
                        in strict_bindings
                    ],
                }
            )

        full_bindings = list(
            full_collector(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                scopes=scopes,
            )
        )

        full_exact = [
            binding
            for binding
            in full_bindings
            if int(
                binding.char_start
            )
            == start
            and int(
                binding.char_end
            )
            == end
            and str(
                binding.target_celex
            )
            == expected_celex
        ]

        if full_exact:
            exact_full_binding_count += 1

        if article not in contextual_cache:
            contextual_cache[
                article
            ] = (
                legal_addresses.extract_internal_reference_occurrences(
                    text,
                    source_celex=SOURCE_CELEX,
                    source_article=article,
                    legal_scopes=raw_scopes,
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

        strict_occurrences = [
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
            strict_occurrences
        ) != 1:
            pipeline_missing.append(
                {
                    "row":
                        row,
                    "reason":
                        "STRICT_OCCURRENCE_COUNT",
                    "occurrences": [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence
                        in strict_occurrences
                    ],
                }
            )

            pipeline_exact = False
            pipeline_occurrence = None
        else:
            pipeline_occurrence = strict_occurrences[
                0
            ]

            pipeline_exact = (
                str(
                    pipeline_occurrence.resolution_status
                )
                == legal_addresses.EXTERNAL_ACT
                and str(
                    getattr(
                        pipeline_occurrence,
                        "external_target_celex",
                        "",
                    )
                    or ""
                )
                == expected_celex
            )

            if pipeline_exact:
                exact_pipeline_count += 1
            else:
                pipeline_missing.append(
                    {
                        "row":
                            row,
                        "reason":
                            "NOT_EXACT_EXTERNAL",
                        "occurrence":
                            occurrence_view(
                                pipeline_occurrence
                            ),
                    }
                )

        row_results.append(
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
                "expected_celex":
                    expected_celex,
                "strict_binding_exact":
                    bool(
                        strict_exact
                    ),
                "strict_bindings_at_span": [
                    binding_view(
                        binding
                    )
                    for binding
                    in strict_at_span
                ],
                "full_binding_exact":
                    bool(
                        full_exact
                    ),
                "pipeline_exact":
                    pipeline_exact,
                "pipeline_occurrence":
                    (
                        occurrence_view(
                            pipeline_occurrence
                        )
                        if pipeline_occurrence
                        is not None
                        else None
                    ),
            }
        )

    checks = {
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

        "network_not_used":
            True,
    }

    overall_diagnostic_green = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J5C4B8A",
        "purpose":
            (
                "Read-only post-B7C inventory separating strict external "
                "binding generation from full phrase collector and final "
                "pipeline application."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v4_sha256":
                oracle_hash,
        },
        "summary": {
            "external_rows":
                len(
                    external_rows
                ),
            "strict_collector_exact":
                exact_strict_binding_count,
            "full_collector_exact":
                exact_full_binding_count,
            "pipeline_exact":
                exact_pipeline_count,
            "strict_binding_kind_counter":
                dict(
                    sorted(
                        strict_binding_kind_counter.items()
                    )
                ),
            "collector_kind_totals_all_external_articles":
                dict(
                    sorted(
                        collector_kind_totals.items()
                    )
                ),
            "collector_totals_by_article":
                collector_totals_by_article,
            "collector_missing_count":
                len(
                    collector_missing
                ),
            "pipeline_missing_count":
                len(
                    pipeline_missing
                ),
        },
        "collector_missing":
            collector_missing,
        "pipeline_missing":
            pipeline_missing,
        "rows":
            row_results,
        "checks":
            checks,
        "overall_diagnostic_green":
            overall_diagnostic_green,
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
        "P1-03J5C4B8A - POST-B7C COLLECTOR / PIPELINE INVENTORY"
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
        "External rows:",
        len(
            external_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. COLLECTOR VS PIPELINE")
    print("=" * 120)
    print(
        "Strict collector exact oracle bindings:",
        exact_strict_binding_count,
        "/ 50",
    )
    print(
        "Full phrase collector exact oracle bindings:",
        exact_full_binding_count,
        "/ 50",
    )
    print(
        "Final pipeline exact EXTERNAL_ACT:",
        exact_pipeline_count,
        "/ 50",
    )
    print(
        "Binding kinds on oracle spans:",
        dict(
            sorted(
                strict_binding_kind_counter.items()
            )
        ),
    )
    print(
        "All strict binding kinds across external articles:",
        dict(
            sorted(
                collector_kind_totals.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. FIRST COLLECTOR MISSES")
    print("=" * 120)

    for item in collector_missing[:20]:
        print(
            {
                "source_article":
                    item[
                        "row"
                    ][
                        "source_article"
                    ],
                "matched_text":
                    item[
                        "row"
                    ][
                        "matched_text"
                    ],
                "span": [
                    item[
                        "row"
                    ][
                        "char_start"
                    ],
                    item[
                        "row"
                    ][
                        "char_end"
                    ],
                ],
                "expected_celex":
                    item[
                        "row"
                    ].get(
                        "external_target_celex",
                        "",
                    ),
                "bindings_at_span":
                    item[
                        "strict_bindings_at_span"
                    ],
            }
        )

    print()
    print("=" * 120)
    print("4. FIRST PIPELINE MISSES")
    print("=" * 120)

    for item in pipeline_missing[:20]:
        print(
            {
                "source_article":
                    item[
                        "row"
                    ][
                        "source_article"
                    ],
                "matched_text":
                    item[
                        "row"
                    ][
                        "matched_text"
                    ],
                "span": [
                    item[
                        "row"
                    ][
                        "char_start"
                    ],
                    item[
                        "row"
                    ][
                        "char_end"
                    ],
                ],
                "expected_celex":
                    item[
                        "row"
                    ].get(
                        "external_target_celex",
                        "",
                    ),
                "reason":
                    item[
                        "reason"
                    ],
                "occurrence":
                    item.get(
                        "occurrence"
                    ),
            }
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
        "Overall diagnostic gates:",
        (
            "GREEN"
            if overall_diagnostic_green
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
        if overall_diagnostic_green
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
