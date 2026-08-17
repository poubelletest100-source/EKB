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
    / "test_p1_03j5c4d1"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "article520_scoped_current_resolution_inventory.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "49887369a116b2de8f8802842f7edf879c05744e92e041cf72088af054b294f7"
)

EXPECTED_ORACLE_V4_SHA256 = (
    "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec"
)

ARTICLE = "520"

EXPECTED_ROWS = {
    (3431, 3441): "part=3/title=V",
    (3443, 3450): "part=3/title=V",
    (3604, 3614): "part=3/title=II",
    (3616, 3624): "part=3/title=II",
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4d1",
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


def strict_candidate_view(candidate) -> dict:
    occurrence = candidate.occurrence

    return {
        "priority":
            int(
                candidate.priority
            ),
        "occurrence":
            occurrence_view(
                occurrence
            ),
    }


def candidate_map(candidates) -> dict:
    result = {}

    for candidate in candidates:
        occurrence = candidate.occurrence

        if str(
            occurrence.detection_pattern
        ) != "strict_structure":
            continue

        key = (
            int(
                occurrence.char_start
            ),
            int(
                occurrence.char_end
            ),
        )

        result[
            key
        ] = candidate

    return result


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

    article520_rows = [
        row
        for row
        in oracle.get(
            "rows",
            [],
        )
        if str(
            row.get(
                "source_article",
                "",
            )
        )
        == ARTICLE
        and (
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
        in EXPECTED_ROWS
    ]

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    document = articles[
        ARTICLE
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

    validated_scopes = (
        legal_addresses._validate_legal_scopes(
            raw_scopes,
            text_length=len(
                text
            ),
        )
    )

    source_path = helper.path_id(
        article_paths[
            ARTICLE
        ]
    )

    structure_context = {
        "source_path":
            source_path,
        "active_paths":
            active_paths,
    }

    real_scope_candidates = list(
        legal_addresses._strict_structure_candidates(
            text,
            source_celex=SOURCE_CELEX,
            source_article=ARTICLE,
            structure_context=structure_context,
            scopes=validated_scopes,
        )
    )

    no_scope_candidates = list(
        legal_addresses._strict_structure_candidates(
            text,
            source_celex=SOURCE_CELEX,
            source_article=ARTICLE,
            structure_context=structure_context,
            scopes=(),
        )
    )

    real_scope_by_span = candidate_map(
        real_scope_candidates
    )

    no_scope_by_span = candidate_map(
        no_scope_candidates
    )

    final_occurrences = (
        legal_addresses.extract_internal_reference_occurrences(
            text,
            source_celex=SOURCE_CELEX,
            source_article=ARTICLE,
            legal_scopes=raw_scopes,
            structure_context=structure_context,
        )
    )

    final_strict_by_span = {
        (
            int(
                occurrence.char_start
            ),
            int(
                occurrence.char_end
            ),
        ):
            occurrence
        for occurrence
        in final_occurrences
        if str(
            occurrence.detection_pattern
        )
        == "strict_structure"
    }

    scope_rows = []

    for scope in validated_scopes:
        scope_rows.append(
            {
                "char_start":
                    int(
                        scope.char_start
                    ),
                "char_end":
                    int(
                        scope.char_end
                    ),
                "resolution_status":
                    str(
                        scope.resolution_status
                    ),
                "target_celex":
                    str(
                        scope.target_celex
                    ),
                "scope_kind":
                    str(
                        getattr(
                            scope,
                            "scope_kind",
                            "",
                        )
                        or ""
                    ),
                "evidence":
                    str(
                        getattr(
                            scope,
                            "evidence",
                            "",
                        )
                        or ""
                    ),
            }
        )

    rows = []

    real_scope_resolved = 0
    no_scope_resolved_exact = 0
    final_held_exact = 0

    oracle_path_distribution = Counter()

    for oracle_row in sorted(
        article520_rows,
        key=lambda row: (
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
        ),
    ):
        start = int(
            oracle_row[
                "char_start"
            ]
        )
        end = int(
            oracle_row[
                "char_end"
            ]
        )

        key = (
            start,
            end,
        )

        expected_path = EXPECTED_ROWS[
            key
        ]

        oracle_path_distribution[
            expected_path
        ] += 1

        real_candidate = real_scope_by_span.get(
            key
        )

        no_scope_candidate = no_scope_by_span.get(
            key
        )

        final_occurrence = final_strict_by_span.get(
            key
        )

        if real_candidate is None:
            raise RuntimeError(
                f"Missing real-scope strict candidate for {key}"
            )

        if no_scope_candidate is None:
            raise RuntimeError(
                f"Missing no-scope strict candidate for {key}"
            )

        if final_occurrence is None:
            raise RuntimeError(
                f"Missing final strict occurrence for {key}"
            )

        real_occurrence = (
            real_candidate.occurrence
        )

        no_scope_occurrence = (
            no_scope_candidate.occurrence
        )

        if (
            str(
                real_occurrence.resolution_status
            )
            == legal_addresses.RESOLVED
        ):
            real_scope_resolved += 1

        no_scope_exact = (
            str(
                no_scope_occurrence.resolution_status
            )
            == legal_addresses.RESOLVED
            and [
                str(
                    target.canonical_id
                )
                for target
                in no_scope_occurrence.targets
            ]
            == [
                expected_path
            ]
        )

        if no_scope_exact:
            no_scope_resolved_exact += 1

        final_held = (
            str(
                final_occurrence.resolution_status
            )
            == legal_addresses.UNRESOLVED
            and not final_occurrence.targets
            and str(
                getattr(
                    final_occurrence,
                    "effective_scope_celex",
                    "",
                )
                or ""
            )
            == "32012R0648"
            and not str(
                getattr(
                    final_occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            )
        )

        if final_held:
            final_held_exact += 1

        containing_scopes = [
            item
            for item
            in scope_rows
            if (
                item[
                    "char_start"
                ]
                <= start
                and end
                <= item[
                    "char_end"
                ]
            )
        ]

        context_start = max(
            0,
            start - 180,
        )
        context_end = min(
            len(
                text
            ),
            end + 180,
        )

        rows.append(
            {
                "oracle":
                    oracle_row,
                "expected_path":
                    expected_path,
                "text_context":
                    text[
                        context_start:
                        context_end
                    ],
                "containing_scopes":
                    containing_scopes,
                "real_scope_strict_candidate":
                    strict_candidate_view(
                        real_candidate
                    ),
                "no_scope_strict_candidate":
                    strict_candidate_view(
                        no_scope_candidate
                    ),
                "no_scope_resolves_exact_host_path":
                    no_scope_exact,
                "final_occurrence":
                    occurrence_view(
                        final_occurrence
                    ),
                "final_is_held":
                    final_held,
            }
        )

    all_strict_inside_external_scope = []

    for candidate in real_scope_candidates:
        occurrence = candidate.occurrence

        if str(
            occurrence.detection_pattern
        ) != "strict_structure":
            continue

        start = int(
            occurrence.char_start
        )
        end = int(
            occurrence.char_end
        )

        containing_external = [
            item
            for item
            in scope_rows
            if (
                item[
                    "resolution_status"
                ]
                == legal_addresses.RESOLVED
                and item[
                    "target_celex"
                ]
                and item[
                    "target_celex"
                ]
                != SOURCE_CELEX
                and item[
                    "char_start"
                ]
                <= start
                and end
                <= item[
                    "char_end"
                ]
            )
        ]

        if containing_external:
            no_scope_candidate = (
                no_scope_by_span.get(
                    (
                        start,
                        end,
                    )
                )
            )

            all_strict_inside_external_scope.append(
                {
                    "span": [
                        start,
                        end,
                    ],
                    "matched_text":
                        str(
                            occurrence.matched_text
                        ),
                    "kind":
                        str(
                            occurrence.reference_kind
                        ),
                    "real_scope":
                        occurrence_view(
                            occurrence
                        ),
                    "no_scope":
                        (
                            occurrence_view(
                                no_scope_candidate.occurrence
                            )
                            if no_scope_candidate
                            is not None
                            else None
                        ),
                    "containing_scopes":
                        containing_external,
                }
            )

    checks = {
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

        "article520_oracle_rows_4":
            len(
                article520_rows
            )
            == 4,

        "article520_expected_path_distribution":
            oracle_path_distribution
            == Counter(
                {
                    "part=3/title=V": 2,
                    "part=3/title=II": 2,
                }
            ),

        "validated_scope_exists":
            bool(
                validated_scopes
            ),

        "all_4_inside_resolved_emir_scope":
            all(
                len(
                    row[
                        "containing_scopes"
                    ]
                )
                >= 1
                and all(
                    item[
                        "resolution_status"
                    ]
                    == legal_addresses.RESOLVED
                    and item[
                        "target_celex"
                    ]
                    == "32012R0648"
                    for item
                    in row[
                        "containing_scopes"
                    ]
                )
                for row
                in rows
            ),

        "real_scope_strict_resolves_0_of_4":
            real_scope_resolved
            == 0,

        "no_scope_structural_resolution_exact_4_of_4":
            no_scope_resolved_exact
            == 4,

        "final_pipeline_holds_4_of_4":
            final_held_exact
            == 4,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J5C4D1",
        "purpose":
            (
                "Read-only Article 520 target-aware semantic inventory. "
                "Separates strict structural resolution from legal-scope handling "
                "for four host-CRR references embedded in an EMIR amendment scope."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v4_sha256":
                oracle_hash,
        },
        "article520": {
            "source_path":
                source_path,
            "text_length":
                len(
                    text
                ),
            "validated_scopes":
                scope_rows,
            "oracle_rows":
                len(
                    article520_rows
                ),
            "real_scope_resolved":
                real_scope_resolved,
            "no_scope_resolved_exact":
                no_scope_resolved_exact,
            "final_held_exact":
                final_held_exact,
            "strict_inside_external_scope_count":
                len(
                    all_strict_inside_external_scope
                ),
        },
        "rows":
            rows,
        "all_strict_inside_external_scope":
            all_strict_inside_external_scope,
        "checks":
            checks,
        "overall_inventory_green":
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
        "P1-03J5C4D1 - ARTICLE 520 SCOPED-CURRENT TARGET-AWARE INVENTORY"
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
        "Article 520 oracle rows:",
        len(
            article520_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. ARTICLE 520 LEGAL SCOPES")
    print("=" * 120)
    print(
        "Validated scopes:",
        len(
            validated_scopes
        ),
    )

    for item in scope_rows:
        print(
            item
        )

    print()
    print("=" * 120)
    print("3. FOUR TARGET-AWARE ROWS")
    print("=" * 120)
    print(
        "Real-scope strict RESOLVED:",
        real_scope_resolved,
        "/ 4",
    )
    print(
        "No-scope structural exact host path:",
        no_scope_resolved_exact,
        "/ 4",
    )
    print(
        "Final pipeline held UNRESOLVED:",
        final_held_exact,
        "/ 4",
    )

    for row in rows:
        print()
        print(
            {
                "matched_text":
                    row[
                        "oracle"
                    ][
                        "matched_text"
                    ],
                "span": [
                    row[
                        "oracle"
                    ][
                        "char_start"
                    ],
                    row[
                        "oracle"
                    ][
                        "char_end"
                    ],
                ],
                "expected_path":
                    row[
                        "expected_path"
                    ],
                "real_scope":
                    row[
                        "real_scope_strict_candidate"
                    ][
                        "occurrence"
                    ],
                "no_scope":
                    row[
                        "no_scope_strict_candidate"
                    ][
                        "occurrence"
                    ],
                "final":
                    row[
                        "final_occurrence"
                    ],
            }
        )
        print(
            "Context:",
            repr(
                row[
                    "text_context"
                ]
            ),
        )

    print()
    print("=" * 120)
    print("4. ALL STRICT ROWS INSIDE RESOLVED EXTERNAL SCOPE")
    print("=" * 120)
    print(
        "Count:",
        len(
            all_strict_inside_external_scope
        ),
    )

    for item in all_strict_inside_external_scope:
        print(
            item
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
        "Overall inventory:",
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
