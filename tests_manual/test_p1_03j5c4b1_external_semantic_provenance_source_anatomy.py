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
    / "test_p1_03j5c4b1"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "external_strict_semantic_provenance.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "6c7d15a69cbd9d98e7195183c35b681e38362e9512b5f5e23743df1e1ea257af"
)

EXPECTED_ORACLE_V3_SHA256 = (
    "1787ab5d6699427858b93dc49492418524ee1fd5cb29e7afc2230dd6bd25a2b9"
)

EXTERNAL = "EXTERNAL_ACT"


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4b1",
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
        "external_act_text":
            str(
                getattr(
                    occurrence,
                    "external_act_text",
                    "",
                )
                or ""
            ),
    }


def source_excerpt(
    text: str,
    start: int,
    end: int,
    radius: int = 180,
) -> str:
    left = max(
        0,
        start - radius,
    )
    right = min(
        len(text),
        end + radius,
    )
    return text[
        left:right
    ]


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

    external_rows = [
        row
        for row in oracle.get(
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

    contextual_by_article = {}

    for article, document in articles.items():
        contextual_by_article[
            article
        ] = (
            legal_addresses.extract_internal_reference_occurrences(
                str(
                    document.get(
                        "text",
                        "",
                    )
                ),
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

    rows_out = []

    status_counter = Counter()
    target_counter = Counter()
    scope_class_counter = Counter()
    work_queue_counter = Counter()
    has_scope_counter = Counter()
    nearby_same_target_counter = Counter()
    legacy_external_nearby_counter = Counter()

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
        occurrences = contextual_by_article[
            article
        ]

        strict_containing = [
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
            <= start
            and end
            <= int(
                occurrence.char_end
            )
        ]

        if len(
            strict_containing
        ) != 1:
            raise RuntimeError(
                "Expected exactly one strict occurrence for "
                f"{article}:{start}-{end}; found "
                f"{len(strict_containing)}"
            )

        strict_occurrence = strict_containing[
            0
        ]

        nearby = [
            occurrence
            for occurrence
            in occurrences
            if str(
                occurrence.detection_pattern
            )
            != "strict_structure"
            and int(
                occurrence.char_end
            )
            >= max(
                0,
                start - 220,
            )
            and int(
                occurrence.char_start
            )
            <= min(
                len(text),
                end + 220,
            )
        ]

        nearby_same_target = [
            occurrence
            for occurrence
            in nearby
            if str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            )
            == expected_celex
            and expected_celex
        ]

        nearby_external = [
            occurrence
            for occurrence
            in nearby
            if str(
                occurrence.resolution_status
            )
            == legal_addresses.EXTERNAL_ACT
        ]

        containing_scopes = []

        for scope in document.get(
            "legal_scopes",
            [],
        ):
            scope_start = int(
                scope.get(
                    "char_start",
                    -1,
                )
            )
            scope_end = int(
                scope.get(
                    "char_end",
                    -1,
                )
            )

            if (
                scope_start
                <= start
                and end
                <= scope_end
            ):
                containing_scopes.append(
                    {
                        "char_start":
                            scope_start,
                        "char_end":
                            scope_end,
                        "scope_kind":
                            str(
                                scope.get(
                                    "scope_kind",
                                    "",
                                )
                            ),
                        "resolution_status":
                            str(
                                scope.get(
                                    "resolution_status",
                                    "",
                                )
                            ),
                        "target_celex":
                            str(
                                scope.get(
                                    "target_celex",
                                    "",
                                )
                                or ""
                            ),
                        "evidence_text":
                            str(
                                scope.get(
                                    "evidence_text",
                                    "",
                                )
                                or ""
                            ),
                    }
                )

        current_status = str(
            strict_occurrence.resolution_status
        )

        status_counter[
            current_status
        ] += 1

        target_counter[
            expected_celex
        ] += 1

        scope_class = str(
            row.get(
                "j2_scope_class",
                "",
            )
            or ""
        )
        scope_class_counter[
            scope_class
        ] += 1

        work_queue = str(
            row.get(
                "j2_work_queue",
                "",
            )
            or ""
        )
        work_queue_counter[
            work_queue
        ] += 1

        has_scope_counter[
            "WITH_LEGAL_SCOPE"
            if containing_scopes
            else "NO_LEGAL_SCOPE"
        ] += 1

        nearby_same_target_counter[
            "HAS_NEARBY_SAME_TARGET"
            if nearby_same_target
            else "NO_NEARBY_SAME_TARGET"
        ] += 1

        legacy_external_nearby_counter[
            "HAS_NEARBY_EXTERNAL_ACT"
            if nearby_external
            else "NO_NEARBY_EXTERNAL_ACT"
        ] += 1

        rows_out.append(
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
                "kind":
                    str(
                        row[
                            "kind"
                        ]
                    ),
                "expected_external_celex":
                    expected_celex,
                "j2_scope_class":
                    scope_class,
                "j2_work_queue":
                    work_queue,
                "antecedent":
                    row.get(
                        "antecedent",
                        {},
                    ),
                "oracle_context":
                    str(
                        row.get(
                            "context",
                            "",
                        )
                        or ""
                    ),
                "source_excerpt":
                    source_excerpt(
                        text,
                        start,
                        end,
                    ),
                "current_strict_occurrence":
                    occurrence_view(
                        strict_occurrence
                    ),
                "containing_legal_scopes":
                    containing_scopes,
                "nearby_same_target_occurrences": [
                    occurrence_view(
                        occurrence
                    )
                    for occurrence
                    in nearby_same_target
                ],
                "nearby_external_occurrences": [
                    occurrence_view(
                        occurrence
                    )
                    for occurrence
                    in nearby_external
                ],
            }
        )

    source_anatomy = {}

    for name in (
        "_external_candidates",
        "_apply_external_phrase_bindings",
        "_apply_legal_scopes",
    ):
        obj = getattr(
            legal_addresses,
            name,
            None,
        )

        if obj is None:
            source_anatomy[
                name
            ] = {
                "present":
                    False,
                "signature":
                    "",
                "source":
                    "",
            }
            continue

        try:
            signature = str(
                inspect.signature(
                    obj
                )
            )
        except Exception:
            signature = ""

        try:
            source = inspect.getsource(
                obj
            )
        except Exception as exc:
            source = (
                "<SOURCE UNAVAILABLE: "
                + type(
                    exc
                ).__name__
                + ": "
                + str(
                    exc
                )
                + ">"
            )

        source_anatomy[
            name
        ] = {
            "present":
                True,
            "signature":
                signature,
            "source":
                source,
        }

    checks = {
        "production_hash_exact_post_j5c3":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "oracle_v3_hash_exact":
            oracle_hash
            == EXPECTED_ORACLE_V3_SHA256,

        "external_rows_52":
            len(
                external_rows
            )
            == 52,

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

        "all_external_rows_have_exactly_one_strict_occurrence":
            len(
                rows_out
            )
            == 52,

        "current_status_is_6_resolved_46_unresolved":
            status_counter
            == Counter(
                {
                    legal_addresses.RESOLVED:
                        6,
                    legal_addresses.UNRESOLVED:
                        46,
                }
            ),

        "external_candidates_present":
            source_anatomy[
                "_external_candidates"
            ][
                "present"
            ],

        "external_phrase_bindings_present":
            source_anatomy[
                "_apply_external_phrase_bindings"
            ][
                "present"
            ],

        "legal_scopes_present":
            source_anatomy[
                "_apply_legal_scopes"
            ][
                "present"
            ],

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J5C4B1",
        "purpose":
            (
                "Read-only provenance/source-anatomy inventory for the "
                "52 strict EXTERNAL_ACT oracle rows before adding strict "
                "external semantics. Determines whether target evidence "
                "already exists in legal scopes or nearby legacy external "
                "occurrences and captures existing external binding APIs."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v3_sha256":
                oracle_hash,
        },
        "summary": {
            "external_rows":
                len(
                    external_rows
                ),
            "current_status":
                dict(
                    sorted(
                        status_counter.items()
                    )
                ),
            "expected_target_celex":
                dict(
                    sorted(
                        target_counter.items()
                    )
                ),
            "j2_scope_class":
                dict(
                    sorted(
                        scope_class_counter.items()
                    )
                ),
            "j2_work_queue":
                dict(
                    sorted(
                        work_queue_counter.items()
                    )
                ),
            "legal_scope_presence":
                dict(
                    sorted(
                        has_scope_counter.items()
                    )
                ),
            "nearby_same_target_evidence":
                dict(
                    sorted(
                        nearby_same_target_counter.items()
                    )
                ),
            "nearby_external_occurrence":
                dict(
                    sorted(
                        legacy_external_nearby_counter.items()
                    )
                ),
        },
        "source_anatomy":
            source_anatomy,
        "rows":
            rows_out,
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
        "P1-03J5C4B1 - STRICT EXTERNAL SEMANTIC PROVENANCE / SOURCE ANATOMY"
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
        "Oracle V3 SHA256:",
        oracle_hash,
    )
    print(
        "External oracle rows:",
        len(
            external_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. SUMMARY")
    print("=" * 120)
    print(
        "Current strict status:",
        dict(
            sorted(
                status_counter.items()
            )
        ),
    )
    print(
        "Expected target CELEX:",
        dict(
            sorted(
                target_counter.items()
            )
        ),
    )
    print(
        "J2 scope class:",
        dict(
            sorted(
                scope_class_counter.items()
            )
        ),
    )
    print(
        "J2 work queue:",
        dict(
            sorted(
                work_queue_counter.items()
            )
        ),
    )
    print(
        "Legal-scope presence:",
        dict(
            sorted(
                has_scope_counter.items()
            )
        ),
    )
    print(
        "Nearby same-target legacy evidence:",
        dict(
            sorted(
                nearby_same_target_counter.items()
            )
        ),
    )
    print(
        "Nearby legacy EXTERNAL_ACT occurrence:",
        dict(
            sorted(
                legacy_external_nearby_counter.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. EXISTING EXTERNAL API ANATOMY")
    print("=" * 120)

    for name, info in source_anatomy.items():
        print(
            name,
            {
                "present":
                    info[
                        "present"
                    ],
                "signature":
                    info[
                        "signature"
                    ],
            },
        )
        print(
            info[
                "source"
            ]
        )
        print(
            "-" * 100
        )

    print()
    print("=" * 120)
    print("4. ALL 52 EXTERNAL ROWS")
    print("=" * 120)

    for item in rows_out:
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
                "kind":
                    item[
                        "kind"
                    ],
                "expected_external_celex":
                    item[
                        "expected_external_celex"
                    ],
                "j2_scope_class":
                    item[
                        "j2_scope_class"
                    ],
                "current":
                    item[
                        "current_strict_occurrence"
                    ],
                "legal_scopes":
                    item[
                        "containing_legal_scopes"
                    ],
                "nearby_same_target":
                    item[
                        "nearby_same_target_occurrences"
                    ],
                "excerpt":
                    item[
                        "source_excerpt"
                    ],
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
        "Overall provenance diagnostic:",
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
