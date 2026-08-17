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

LEGAL_ADDRESSES = (
    ROOT
    / "modules"
    / "legal_addresses.py"
)

XML_PARSER = (
    ROOT
    / "modules"
    / "xml_parser.py"
)

ORACLE_V4 = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c4b4"
    / "final_reconciled_strict_structure_oracle_v4.json"
)

J6_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_03j6_global_transition_non_regression_gate.py"
)

J6_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_03j6"
    / "transition_non_regression_global_green.json"
)

PRE_J7_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_03j5c4d7_green_post_target_aware_20260816"
)

PRE_J7_MANIFEST = (
    PRE_J7_CHECKPOINT
    / "checkpoint_manifest.json"
)

PRE_J7_SHA256SUMS = (
    PRE_J7_CHECKPOINT
    / "SHA256SUMS.txt"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j7"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "p1_03_final_closure_green.json"
)

EXPECTED_HASHES = {
    "legal_addresses":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "xml_parser":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "oracle_v4":
        "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec",
    "j6_harness":
        "6f4608d038e3df54810c635004e5683b52e6c46f31d76600aa290cc01bab5da4",
    "pre_j7_manifest":
        "6e89b3c318b17cf84e33cc054d63023712f8103115fd178eb51ebd7553b10d5d",
}

EXPECTED_LEGACY_STATUS = Counter(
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

EXPECTED_STRICT_UNRESOLVED_KEYS = {
    ("293", 194, 204),
    ("293", 206, 214),
    ("293", 216, 225),
    ("325BA", 649, 658),
    ("325BA", 1055, 1064),
    ("512", 206, 215),
}

EXPECTED_SEMANTIC_CLASSES = {
    "external_exact": 50,
    "ordinary_current_exact": 973,
    "target_aware_current_exact": 4,
    "annex_exact": 58,
    "subsection_exact": 29,
    "failclosed_exact": 6,
}

CELEX_LITERAL_RE = re.compile(
    r"\b[0-9]{5}[A-Z][0-9]{4}\b"
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j7",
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


def occurrence_key(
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


def main() -> int:
    required = (
        HELPER_TEST,
        LEGAL_ADDRESSES,
        XML_PARSER,
        ORACLE_V4,
        J6_HARNESS,
        J6_SUMMARY,
        PRE_J7_MANIFEST,
        PRE_J7_SHA256SUMS,
    )

    for path in required:
        if not path.exists():
            raise FileNotFoundError(
                path
            )

    hashes = {
        "legal_addresses":
            digest(
                LEGAL_ADDRESSES
            ),
        "xml_parser":
            digest(
                XML_PARSER
            ),
        "oracle_v4":
            digest(
                ORACLE_V4
            ),
        "j6_harness":
            digest(
                J6_HARNESS
            ),
        "j6_summary":
            digest(
                J6_SUMMARY
            ),
        "pre_j7_manifest":
            digest(
                PRE_J7_MANIFEST
            ),
    }

    j6 = json.loads(
        J6_SUMMARY.read_text(
            encoding="utf-8"
        )
    )

    checkpoint_manifest = json.loads(
        PRE_J7_MANIFEST.read_text(
            encoding="utf-8"
        )
    )

    helper = load_helper()

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    legacy_total = 0
    contextual_total = 0

    legacy_status = Counter()
    contextual_status = Counter()
    strict_status = Counter()

    strict_keys = set()
    duplicate_strict_keys = []

    exact_span_failures = []
    overlap_failures = []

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

        legacy = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                legal_scopes=scopes,
            )
        )

        contextual = (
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

        legacy_total += len(
            legacy
        )

        contextual_total += len(
            contextual
        )

        legacy_status.update(
            str(
                occurrence.resolution_status
            )
            for occurrence
            in legacy
        )

        contextual_status.update(
            str(
                occurrence.resolution_status
            )
            for occurrence
            in contextual
        )

        ordered = sorted(
            contextual,
            key=lambda occurrence: (
                int(
                    occurrence.char_start
                ),
                int(
                    occurrence.char_end
                ),
            ),
        )

        for occurrence in ordered:
            start = int(
                occurrence.char_start
            )
            end = int(
                occurrence.char_end
            )

            if (
                start < 0
                or end > len(
                    text
                )
                or end <= start
                or text[
                    start:
                    end
                ]
                != str(
                    occurrence.matched_text
                )
            ):
                exact_span_failures.append(
                    (
                        article,
                        start,
                        end,
                    )
                )

            if str(
                occurrence.detection_pattern
            ) == "strict_structure":
                key = occurrence_key(
                    article,
                    occurrence,
                )

                if key in strict_keys:
                    duplicate_strict_keys.append(
                        key
                    )

                strict_keys.add(
                    key
                )

                strict_status[
                    str(
                        occurrence.resolution_status
                    )
                ] += 1

        for left, right in zip(
            ordered,
            ordered[
                1:
            ],
        ):
            if int(
                right.char_start
            ) < int(
                left.char_end
            ):
                overlap_failures.append(
                    (
                        article,
                        int(
                            left.char_start
                        ),
                        int(
                            left.char_end
                        ),
                        int(
                            right.char_start
                        ),
                        int(
                            right.char_end
                        ),
                    )
                )

    strict_unresolved_keys = set()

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

        contextual = (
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

        for occurrence in contextual:
            if (
                str(
                    occurrence.detection_pattern
                )
                == "strict_structure"
                and str(
                    occurrence.resolution_status
                )
                == legal_addresses.UNRESOLVED
            ):
                strict_unresolved_keys.add(
                    occurrence_key(
                        article,
                        occurrence,
                    )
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

    checkpoint_verified_hashes = (
        checkpoint_manifest.get(
            "verified_hashes",
            {}
        )
    )

    checkpoint_hash_matches = {
        relative:
            bool(
                data.get(
                    "match",
                    False,
                )
            )
            and str(
                data.get(
                    "actual_sha256",
                    "",
                )
            )
            == str(
                data.get(
                    "expected_sha256",
                    "",
                )
            )
        for relative, data
        in checkpoint_verified_hashes.items()
    }

    j6_checks = dict(
        j6.get(
            "checks",
            {}
        )
    )

    j6_all_checks_pass = (
        bool(
            j6_checks
        )
        and all(
            bool(
                value
            )
            for value
            in j6_checks.values()
        )
    )

    j6_safety_failures = (
        j6.get(
            "safety_failures",
            {}
        )
    )

    j6_safety_empty = all(
        not value
        for value
        in j6_safety_failures.values()
    )

    j6_legacy_transition = (
        j6.get(
            "legacy_transition",
            {}
        )
    )

    j6_legacy_exact = (
        not j6_legacy_transition.get(
            "missing",
            []
        )
        and not j6_legacy_transition.get(
            "added_or_changed",
            []
        )
    )

    j6_strict_reconciliation = (
        j6.get(
            "strict_reconciliation",
            {}
        )
    )

    j6_strict_reconciliation_exact = all(
        not j6_strict_reconciliation.get(
            key,
            []
        )
        for key
        in (
            "duplicate_keys",
            "missing_oracle_keys",
            "extra_keys",
            "text_mismatches",
            "kind_mismatches",
        )
    )

    j6_totals = (
        j6.get(
            "totals",
            {}
        )
    )

    j6_semantic_classes = (
        j6.get(
            "semantic_classes",
            {}
        )
    )

    checks = {
        "legal_addresses_hash_exact":
            hashes[
                "legal_addresses"
            ]
            == EXPECTED_HASHES[
                "legal_addresses"
            ],

        "xml_parser_hash_exact":
            hashes[
                "xml_parser"
            ]
            == EXPECTED_HASHES[
                "xml_parser"
            ],

        "oracle_v4_hash_exact":
            hashes[
                "oracle_v4"
            ]
            == EXPECTED_HASHES[
                "oracle_v4"
            ],

        "j6_harness_hash_exact":
            hashes[
                "j6_harness"
            ]
            == EXPECTED_HASHES[
                "j6_harness"
            ],

        "pre_j7_checkpoint_manifest_hash_exact":
            hashes[
                "pre_j7_manifest"
            ]
            == EXPECTED_HASHES[
                "pre_j7_manifest"
            ],

        "pre_j7_checkpoint_sha256sums_present":
            PRE_J7_SHA256SUMS.exists(),

        "pre_j7_checkpoint_required_hashes_all_match":
            bool(
                checkpoint_hash_matches
            )
            and all(
                checkpoint_hash_matches.values()
            ),

        "j6_summary_overall_green":
            bool(
                j6.get(
                    "overall_green",
                    False,
                )
            ),

        "j6_all_assertions_pass":
            j6_all_checks_pass,

        "j6_production_unmodified":
            j6.get(
                "production_code_modified"
            )
            is False,

        "j6_network_unused":
            j6.get(
                "network_used"
            )
            is False,

        "j6_safety_failure_sets_empty":
            j6_safety_empty,

        "j6_legacy_transition_exact":
            j6_legacy_exact,

        "j6_strict_reconciliation_exact":
            j6_strict_reconciliation_exact,

        "j6_totals_exact":
            (
                int(
                    j6_totals.get(
                        "legacy",
                        -1,
                    )
                )
                == 4997
                and int(
                    j6_totals.get(
                        "contextual",
                        -1,
                    )
                )
                == 6117
                and int(
                    j6_totals.get(
                        "contextual_non_strict",
                        -1,
                    )
                )
                == 4997
                and int(
                    j6_totals.get(
                        "strict",
                        -1,
                    )
                )
                == 1120
            ),

        "j6_semantic_classes_exact":
            all(
                int(
                    j6_semantic_classes.get(
                        key,
                        -1,
                    )
                )
                == expected
                for key, expected
                in EXPECTED_SEMANTIC_CLASSES.items()
            ),

        "live_stage3_documents_738":
            len(
                documents
            )
            == 738,

        "live_stage3_articles_737":
            len(
                articles
            )
            == 737,

        "live_hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "live_active_paths_185":
            len(
                active_paths
            )
            == 185,

        "live_legacy_total_4997":
            legacy_total
            == 4997,

        "live_legacy_status_exact":
            legacy_status
            == EXPECTED_LEGACY_STATUS,

        "live_contextual_total_6117":
            contextual_total
            == 6117,

        "live_contextual_status_exact":
            contextual_status
            == EXPECTED_CONTEXTUAL_STATUS,

        "live_strict_total_1120":
            len(
                strict_keys
            )
            == 1120,

        "live_strict_status_exact":
            strict_status
            == EXPECTED_STRICT_STATUS,

        "live_strict_keys_unique":
            not duplicate_strict_keys,

        "live_strict_unresolved_exact_failclosed_6":
            strict_unresolved_keys
            == EXPECTED_STRICT_UNRESOLVED_KEYS,

        "live_public_spans_exact":
            not exact_span_failures,

        "live_public_overlaps_0":
            not overlap_failures,

        "target_aware_helper_celex_literals_0":
            not helper_celex_literals,

        "target_aware_helper_article520_literal_absent":
            (
                '"520"'
                not in helper_source
                and "'520'"
                not in helper_source
            ),

        "final_arithmetic_identity":
            contextual_total
            == legacy_total
            + len(
                strict_keys
            ),

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    closure_status = (
        "GREEN"
        if overall
        else "RED"
    )

    chunking_gate = (
        "READY"
        if overall
        else "NOT_READY"
    )

    payload = {
        "phase":
            "P1-03J7",
        "purpose":
            (
                "Final closure gate for P1-03 strict legal-address resolution. "
                "Consumes the GREEN J6 evidence, verifies checkpoint integrity, "
                "re-checks live production state and the intended six fail-closed "
                "rows, and decides chunking-integration readiness."
            ),
        "hashes":
            hashes,
        "checkpoint": {
            "path":
                str(
                    PRE_J7_CHECKPOINT
                ),
            "verified_hash_matches":
                checkpoint_hash_matches,
        },
        "j6_evidence": {
            "summary_path":
                str(
                    J6_SUMMARY
                ),
            "summary_sha256":
                hashes[
                    "j6_summary"
                ],
            "overall_green":
                j6.get(
                    "overall_green",
                    False,
                ),
            "all_assertions_pass":
                j6_all_checks_pass,
            "safety_empty":
                j6_safety_empty,
            "legacy_transition_exact":
                j6_legacy_exact,
            "strict_reconciliation_exact":
                j6_strict_reconciliation_exact,
        },
        "live_state": {
            "stage3_documents":
                len(
                    documents
                ),
            "stage3_articles":
                len(
                    articles
                ),
            "active_paths":
                len(
                    active_paths
                ),
            "legacy_total":
                legacy_total,
            "legacy_status":
                dict(
                    sorted(
                        legacy_status.items()
                    )
                ),
            "contextual_total":
                contextual_total,
            "contextual_status":
                dict(
                    sorted(
                        contextual_status.items()
                    )
                ),
            "strict_total":
                len(
                    strict_keys
                ),
            "strict_status":
                dict(
                    sorted(
                        strict_status.items()
                    )
                ),
            "strict_unresolved_keys": [
                list(
                    key
                )
                for key
                in sorted(
                    strict_unresolved_keys
                )
            ],
            "exact_span_failures":
                exact_span_failures,
            "overlap_failures":
                overlap_failures,
        },
        "genericity": {
            "target_aware_helper_celex_literals":
                helper_celex_literals,
        },
        "checks":
            checks,
        "p1_03_final_status":
            closure_status,
        "chunking_integration_gate":
            chunking_gate,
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
        "P1-03J7 - FINAL CLOSURE GATE"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN ARTIFACTS / CHECKPOINT")
    print("=" * 120)
    print(
        "legal_addresses.py SHA256:",
        hashes[
            "legal_addresses"
        ],
    )
    print(
        "xml_parser.py SHA256:",
        hashes[
            "xml_parser"
        ],
    )
    print(
        "Oracle V4 SHA256:",
        hashes[
            "oracle_v4"
        ],
    )
    print(
        "J6 harness SHA256:",
        hashes[
            "j6_harness"
        ],
    )
    print(
        "J6 summary SHA256:",
        hashes[
            "j6_summary"
        ],
    )
    print(
        "Pre-J7 checkpoint manifest SHA256:",
        hashes[
            "pre_j7_manifest"
        ],
    )

    print()
    print("=" * 120)
    print("2. J6 EVIDENCE")
    print("=" * 120)
    print(
        "J6 overall GREEN:",
        bool(
            j6.get(
                "overall_green",
                False,
            )
        ),
    )
    print(
        "J6 all assertions PASS:",
        j6_all_checks_pass,
    )
    print(
        "J6 safety failures empty:",
        j6_safety_empty,
    )
    print(
        "J6 legacy transition exact:",
        j6_legacy_exact,
    )
    print(
        "J6 strict reconciliation exact:",
        j6_strict_reconciliation_exact,
    )

    print()
    print("=" * 120)
    print("3. LIVE FINAL STATE")
    print("=" * 120)
    print(
        "Stage3:",
        {
            "documents":
                len(
                    documents
                ),
            "articles":
                len(
                    articles
                ),
            "active_paths":
                len(
                    active_paths
                ),
        },
    )
    print(
        "Legacy:",
        legacy_total,
        dict(
            sorted(
                legacy_status.items()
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
            strict_keys
        ),
        dict(
            sorted(
                strict_status.items()
            )
        ),
    )
    print(
        "Strict unresolved:",
        sorted(
            strict_unresolved_keys
        ),
    )
    print(
        "Exact span failures:",
        len(
            exact_span_failures
        ),
    )
    print(
        "Public overlap failures:",
        len(
            overlap_failures
        ),
    )
    print(
        "Target-aware helper CELEX literals:",
        helper_celex_literals,
    )

    print()
    print("=" * 120)
    print("4. FINAL ASSERTIONS")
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
    print("5. FINAL DECISION")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "P1-03 FINAL STATUS:",
        closure_status,
    )
    print(
        "CHUNKING INTEGRATION GATE:",
        chunking_gate,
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
