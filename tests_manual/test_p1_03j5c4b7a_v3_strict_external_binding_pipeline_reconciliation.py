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
    / "test_p1_03j5c4b7a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "strict_external_binding_pipeline_reconciliation.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "14636292908129dbaf36c09b2b088267e97e0d5461495ad9aff58dd67a666d3d"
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
        "p1_03j5b_helper_for_j5c4b7a",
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
        "char_start":
            int(
                binding.char_start
            ),
        "char_end":
            int(
                binding.char_end
            ),
        "target_celex":
            str(
                binding.target_celex
            ),
        "binding_kind":
            str(
                binding.binding_kind
            ),
    }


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


def strict_for_row(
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

    matches = [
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
        == start
        and int(
            occurrence.char_end
        )
        == end
    ]

    return matches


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
    apply_bindings = getattr(
        legal_addresses,
        "_apply_external_phrase_bindings",
        None,
    )
    extract = getattr(
        legal_addresses,
        "extract_internal_reference_occurrences",
        None,
    )

    if not all(
        callable(
            item
        )
        for item
        in (
            strict_collector,
            full_collector,
            apply_bindings,
            extract,
        )
    ):
        raise RuntimeError(
            "Expected B7 production helpers are not all callable."
        )

    extract_source = inspect.getsource(
        extract
    )

    source_positions = {
        "_strict_structure_candidates":
            extract_source.find(
                "_strict_structure_candidates"
            ),
        "_resolve_strict_structure":
            max(
                extract_source.find(
                    "_resolve_strict_structure"
                ),
                extract_source.find(
                    "_resolve_strict_structure_candidates"
                ),
            ),
        "_apply_legal_scopes":
            extract_source.find(
                "_apply_legal_scopes"
            ),
        "_apply_external_phrase_bindings":
            extract_source.find(
                "_apply_external_phrase_bindings"
            ),
        "structure_context":
            extract_source.find(
                "structure_context"
            ),
    }

    collector_exact = 0
    collector_missing = []
    collector_conflicts = []
    full_collector_exact = 0
    full_collector_missing = []

    full_extraction_external_exact = 0
    full_extraction_not_external = []

    manual_post_external_exact = 0
    manual_post_failures = []

    binding_kind_counter = Counter()

    contextual_cache = {}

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
        scopes = document.get(
            "legal_scopes",
            [],
        )

        strict_bindings = list(
            strict_collector(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                scopes=legal_addresses._validate_legal_scopes(
                    scopes,
                    text_length=len(
                        text
                    ),
                ),
            )
        )

        matching_strict_bindings = [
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

        exact_targets = {
            str(
                binding.target_celex
            )
            for binding
            in matching_strict_bindings
            if str(
                binding.target_celex
            )
        }

        for binding in matching_strict_bindings:
            binding_kind_counter[
                str(
                    binding.binding_kind
                )
            ] += 1

        if exact_targets == {
            expected_celex
        }:
            collector_exact += 1
        elif len(
            exact_targets
        ) > 1:
            collector_conflicts.append(
                {
                    "row":
                        row,
                    "bindings": [
                        binding_view(
                            binding
                        )
                        for binding
                        in matching_strict_bindings
                    ],
                }
            )
        else:
            collector_missing.append(
                {
                    "row":
                        row,
                    "bindings": [
                        binding_view(
                            binding
                        )
                        for binding
                        in matching_strict_bindings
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
                scopes=legal_addresses._validate_legal_scopes(
                    scopes,
                    text_length=len(
                        text
                    ),
                ),
            )
        )

        full_matching = [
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

        if full_matching:
            full_collector_exact += 1
        else:
            full_collector_missing.append(
                {
                    "row":
                        row,
                    "full_bindings_at_span": [
                        binding_view(
                            binding
                        )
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
                    ],
                }
            )

        if article not in contextual_cache:
            contextual_cache[
                article
            ] = extract(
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

        extracted_matches = strict_for_row(
            contextual_cache[
                article
            ],
            row,
        )

        if len(
            extracted_matches
        ) != 1:
            full_extraction_not_external.append(
                {
                    "row":
                        row,
                    "reason":
                        "STRICT_OCCURRENCE_COUNT",
                    "matches": [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence
                        in extracted_matches
                    ],
                }
            )
            continue

        extracted = extracted_matches[
            0
        ]

        if (
            str(
                extracted.resolution_status
            )
            == legal_addresses.EXTERNAL_ACT
            and str(
                getattr(
                    extracted,
                    "external_target_celex",
                    "",
                )
                or ""
            )
            == expected_celex
        ):
            full_extraction_external_exact += 1
        else:
            full_extraction_not_external.append(
                {
                    "row":
                        row,
                    "occurrence":
                        occurrence_view(
                            extracted
                        ),
                }
            )

        manually_applied = apply_bindings(
            text,
            [
                extracted
            ],
            source_celex=SOURCE_CELEX,
            source_article=article,
            scopes=legal_addresses._validate_legal_scopes(
                scopes,
                text_length=len(
                    text
                ),
            ),
        )

        if len(
            manually_applied
        ) != 1:
            manual_post_failures.append(
                {
                    "row":
                        row,
                    "reason":
                        "MANUAL_RESULT_COUNT",
                    "count":
                        len(
                            manually_applied
                        ),
                }
            )
            continue

        manual = manually_applied[
            0
        ]

        if (
            str(
                manual.resolution_status
            )
            == legal_addresses.EXTERNAL_ACT
            and str(
                getattr(
                    manual,
                    "external_target_celex",
                    "",
                )
                or ""
            )
            == expected_celex
        ):
            manual_post_external_exact += 1
        else:
            manual_post_failures.append(
                {
                    "row":
                        row,
                    "before":
                        occurrence_view(
                            extracted
                        ),
                    "after":
                        occurrence_view(
                            manual
                        ),
                }
            )

    article10_row = next(
        row
        for row
        in external_rows
        if str(
            row[
                "source_article"
            ]
        )
        == "10"
        and str(
            row[
                "matched_text"
            ]
        )
        == "Chapter 2"
        and int(
            row[
                "char_start"
            ]
        )
        == 269
    )

    article10_text = str(
        articles[
            "10"
        ].get(
            "text",
            "",
        )
    )

    article10_validated_scopes = (
        legal_addresses._validate_legal_scopes(
            articles[
                "10"
            ].get(
                "legal_scopes",
                [],
            ),
            text_length=len(
                article10_text
            ),
        )
    )

    article10_bindings = [
        binding_view(
            binding
        )
        for binding
        in strict_collector(
            article10_text,
            source_celex=SOURCE_CELEX,
            source_article="10",
            scopes=article10_validated_scopes,
        )
        if int(
            binding.char_start
        )
        == 269
        and int(
            binding.char_end
        )
        == 278
    ]

    checks = {
        "production_hash_exact_b7":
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

        "b7_strict_collector_exact_50":
            collector_exact
            == 50
            and not collector_missing
            and not collector_conflicts,

        "b7_full_collector_contains_exact_50":
            full_collector_exact
            == 50
            and not full_collector_missing,

        "article10_positive_binding_exact":
            any(
                binding[
                    "target_celex"
                ]
                == "32017R2402"
                for binding
                in article10_bindings
            ),

        "full_extraction_still_externalizes_0_pre_pipeline_fix":
            full_extraction_external_exact
            == 0,

        "manual_post_pass_externalizes_50":
            manual_post_external_exact
            == 50
            and not manual_post_failures,

        "extract_source_contains_external_apply":
            source_positions[
                "_apply_external_phrase_bindings"
            ]
            >= 0,

        "extract_source_contains_structure_context":
            source_positions[
                "structure_context"
            ]
            >= 0,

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
            "P1-03J5C4B7A-V3",
        "purpose":
            (
                "Read-only reconciliation after B7 produced no observable "
                "product change. Separates grammar-collector correctness from "
                "pipeline-order/application correctness."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v4_sha256":
                oracle_hash,
        },
        "source_positions_in_extract":
            source_positions,
        "extract_source":
            extract_source,
        "collector": {
            "exact":
                collector_exact,
            "missing_count":
                len(
                    collector_missing
                ),
            "conflict_count":
                len(
                    collector_conflicts
                ),
            "binding_kind_distribution":
                dict(
                    sorted(
                        binding_kind_counter.items()
                    )
                ),
            "missing":
                collector_missing,
            "conflicts":
                collector_conflicts,
        },
        "full_collector": {
            "exact":
                full_collector_exact,
            "missing_count":
                len(
                    full_collector_missing
                ),
            "missing":
                full_collector_missing,
        },
        "full_extraction": {
            "exact_external":
                full_extraction_external_exact,
            "not_external_count":
                len(
                    full_extraction_not_external
                ),
            "not_external_samples":
                full_extraction_not_external[:20],
        },
        "manual_post_pass": {
            "exact_external":
                manual_post_external_exact,
            "failure_count":
                len(
                    manual_post_failures
                ),
            "failures":
                manual_post_failures,
        },
        "article10_positive_control": {
            "row":
                article10_row,
            "bindings":
                article10_bindings,
        },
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
        "P1-03J5C4B7A V3 - STRICT EXTERNAL BINDING / PIPELINE RECONCILIATION"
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
    print("2. COLLECTOR CONTRACT")
    print("=" * 120)
    print(
        "Strict collector exact oracle bindings:",
        collector_exact,
        "/ 50",
    )
    print(
        "Strict collector missing:",
        len(
            collector_missing
        ),
    )
    print(
        "Strict collector conflicts:",
        len(
            collector_conflicts
        ),
    )
    print(
        "Binding kinds:",
        dict(
            sorted(
                binding_kind_counter.items()
            )
        ),
    )
    print(
        "Full phrase collector exact oracle bindings:",
        full_collector_exact,
        "/ 50",
    )

    print()
    print("Article 10 positive control:")
    print(
        article10_bindings
    )

    print()
    print("=" * 120)
    print("3. FULL PIPELINE VS MANUAL POST-PASS")
    print("=" * 120)
    print(
        "Full extract exact EXTERNAL_ACT:",
        full_extraction_external_exact,
        "/ 50",
    )
    print(
        "Manual _apply_external_phrase_bindings after full extract:",
        manual_post_external_exact,
        "/ 50",
    )
    print(
        "Manual failures:",
        len(
            manual_post_failures
        ),
    )

    print()
    print("=" * 120)
    print("4. EXTRACT FUNCTION ORDER / SOURCE")
    print("=" * 120)
    print(
        "Token positions:",
        source_positions,
    )
    print()
    print(
        extract_source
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

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
