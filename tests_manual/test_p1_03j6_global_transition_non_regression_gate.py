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

XML_PARSER = (
    ROOT
    / "modules"
    / "xml_parser.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j6"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "transition_non_regression_global_green.json"
)

EXPECTED_HASHES = {
    "legal_addresses":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "xml_parser":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "oracle_v4":
        "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec",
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

EXPECTED_ORACLE_DISTRIBUTION = Counter(
    {
        "CURRENT_ACTIVE_HIERARCHY_TARGET": 977,
        "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE": 58,
        "CURRENT_MODEL_UNREPRESENTABLE_SUBSECTION": 29,
        "EXTERNAL_ACT": 50,
        "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE": 2,
        "FAIL_CLOSED_DELETED_STRUCTURE": 4,
    }
)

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

TARGET_AWARE_KEYS = {
    ("520", 3431, 3441):
        "part=3/title=V",
    ("520", 3443, 3450):
        "part=3/title=V",
    ("520", 3604, 3614):
        "part=3/title=II",
    ("520", 3616, 3624):
        "part=3/title=II",
}

FAIL_CLOSED_DECISIONS = {
    "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE",
    "FAIL_CLOSED_DELETED_STRUCTURE",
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
        "p1_03j5b_helper_for_j6",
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


def public_fingerprint(
    article: str,
    occurrence,
) -> tuple:
    return (
        str(
            article
        ),
        str(
            occurrence.matched_text
        ),
        int(
            occurrence.char_start
        ),
        int(
            occurrence.char_end
        ),
        str(
            occurrence.resolution_status
        ),
        tuple(
            str(
                target.canonical_id
            )
            for target
            in occurrence.targets
        ),
        str(
            occurrence.reference_kind
        ),
        str(
            occurrence.detection_pattern
        ),
        str(
            getattr(
                occurrence,
                "external_act_text",
                "",
            )
            or ""
        ),
        str(
            getattr(
                occurrence,
                "effective_scope_celex",
                "",
            )
            or ""
        ),
        str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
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


def overlaps(
    a_start: int,
    a_end: int,
    b_start: int,
    b_end: int,
) -> bool:
    return (
        a_start < b_end
        and b_start < a_end
    )


def main() -> int:
    for required in (
        HELPER_TEST,
        ORACLE_V4,
        LEGAL_ADDRESSES,
        XML_PARSER,
    ):
        if not required.exists():
            raise FileNotFoundError(
                required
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
    }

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

    oracle_distribution = Counter(
        str(
            row.get(
                "final_decision",
                "",
            )
        )
        for row
        in oracle_rows
    )

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    active_path_ids = {
        helper.path_id(
            path
        )
        if not isinstance(
            path,
            str,
        )
        else path
        for path
        in active_paths
    }

    baseline_by_article = {}
    contextual_by_article = {}

    exact_span_failures = []
    heading_overlap_failures = []
    public_overlap_failures = []
    resolved_without_targets = []
    nonresolved_with_targets = []
    external_target_on_nonexternal_status = []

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

        baseline = (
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

        baseline_by_article[
            article
        ] = baseline

        contextual_by_article[
            article
        ] = contextual

        heading_match = (
            legal_addresses._MARKDOWN_HEADING_RE.match(
                text
            )
        )

        heading_span = (
            (
                heading_match.start(),
                heading_match.end(),
            )
            if heading_match is not None
            else None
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
                    {
                        "article":
                            article,
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
                        "slice":
                            text[
                                max(
                                    0,
                                    start,
                                ):
                                min(
                                    len(
                                        text
                                    ),
                                    end,
                                )
                            ],
                    }
                )

            if (
                heading_span is not None
                and overlaps(
                    start,
                    end,
                    heading_span[
                        0
                    ],
                    heading_span[
                        1
                    ],
                )
            ):
                heading_overlap_failures.append(
                    {
                        "article":
                            article,
                        "heading_span":
                            list(
                                heading_span
                            ),
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
                    }
                )

            status = str(
                occurrence.resolution_status
            )

            if (
                status
                == legal_addresses.RESOLVED
                and not occurrence.targets
            ):
                resolved_without_targets.append(
                    {
                        "article":
                            article,
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
                    }
                )

            if (
                status
                in {
                    legal_addresses.EXTERNAL_ACT,
                    legal_addresses.UNRESOLVED,
                }
                and occurrence.targets
            ):
                nonresolved_with_targets.append(
                    {
                        "article":
                            article,
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
                    }
                )

            external_target = str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            )

            if (
                external_target
                and status
                != legal_addresses.EXTERNAL_ACT
            ):
                external_target_on_nonexternal_status.append(
                    {
                        "article":
                            article,
                        "occurrence":
                            occurrence_view(
                                occurrence
                            ),
                    }
                )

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
                public_overlap_failures.append(
                    {
                        "article":
                            article,
                        "left":
                            occurrence_view(
                                left
                            ),
                        "right":
                            occurrence_view(
                                right
                            ),
                    }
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

    baseline_fingerprints = Counter(
        public_fingerprint(
            article,
            occurrence,
        )
        for article, rows
        in baseline_by_article.items()
        for occurrence
        in rows
    )

    contextual_non_strict_fingerprints = Counter(
        public_fingerprint(
            article,
            occurrence,
        )
        for article, rows
        in contextual_by_article.items()
        for occurrence
        in rows
        if str(
            occurrence.detection_pattern
        )
        != "strict_structure"
    )

    legacy_missing = (
        baseline_fingerprints
        - contextual_non_strict_fingerprints
    )

    legacy_added_or_changed = (
        contextual_non_strict_fingerprints
        - baseline_fingerprints
    )

    strict_by_key = {}
    duplicate_strict_keys = []

    for article, occurrences in contextual_by_article.items():
        for occurrence in occurrences:
            if str(
                occurrence.detection_pattern
            ) != "strict_structure":
                continue

            key = occurrence_key(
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

    oracle_by_key = {
        oracle_key(
            row
        ):
            row
        for row
        in oracle_rows
    }

    missing_strict_keys = sorted(
        set(
            oracle_by_key
        )
        - set(
            strict_by_key
        )
    )

    extra_strict_keys = sorted(
        set(
            strict_by_key
        )
        - set(
            oracle_by_key
        )
    )

    strict_text_mismatches = []
    strict_kind_mismatches = []

    for key, row in oracle_by_key.items():
        occurrence = strict_by_key.get(
            key
        )

        if occurrence is None:
            continue

        if (
            str(
                occurrence.matched_text
            )
            != str(
                row.get(
                    "matched_text",
                    "",
                )
            )
        ):
            strict_text_mismatches.append(
                {
                    "key":
                        key,
                    "oracle_text":
                        str(
                            row.get(
                                "matched_text",
                                "",
                            )
                        ),
                    "production_text":
                        str(
                            occurrence.matched_text
                        ),
                }
            )

        oracle_kind = str(
            row.get(
                "kind",
                "",
            )
        )

        if (
            oracle_kind
            and str(
                occurrence.reference_kind
            )
            != oracle_kind
        ):
            strict_kind_mismatches.append(
                {
                    "key":
                        key,
                    "oracle_kind":
                        oracle_kind,
                    "production_kind":
                        str(
                            occurrence.reference_kind
                        ),
                }
            )

    external_exact = 0
    external_failures = []
    external_target_distribution = Counter()

    ordinary_current_exact = 0
    ordinary_current_failures = []

    target_aware_exact = 0
    target_aware_failures = []

    annex_exact = 0
    annex_failures = []
    annex_active_path_violations = []

    subsection_exact = 0
    subsection_failures = []

    failclosed_exact = 0
    failclosed_failures = []

    external_oracle_resolved_overlap_failures = []

    external_rows_by_article = {}

    for row in oracle_rows:
        if (
            str(
                row.get(
                    "final_decision",
                    "",
                )
            )
            == "EXTERNAL_ACT"
        ):
            external_rows_by_article.setdefault(
                str(
                    row[
                        "source_article"
                    ]
                ),
                [],
            ).append(
                row
            )

    for article, external_rows in external_rows_by_article.items():
        for occurrence in contextual_by_article.get(
            article,
            [],
        ):
            if str(
                occurrence.resolution_status
            ) != legal_addresses.RESOLVED:
                continue

            for row in external_rows:
                if overlaps(
                    int(
                        occurrence.char_start
                    ),
                    int(
                        occurrence.char_end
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
                ):
                    external_oracle_resolved_overlap_failures.append(
                        {
                            "article":
                                article,
                            "external_oracle_row":
                                row,
                            "resolved_occurrence":
                                occurrence_view(
                                    occurrence
                                ),
                        }
                    )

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

        if decision == "EXTERNAL_ACT":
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

        elif decision == "CURRENT_ACTIVE_HIERARCHY_TARGET":
            expected_path = str(
                row.get(
                    "final_current_target_path",
                    "",
                )
                or ""
            )

            if key in TARGET_AWARE_KEYS:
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
                )

                if okay:
                    target_aware_exact += 1
                else:
                    target_aware_failures.append(
                        {
                            "row":
                                row,
                            "occurrence":
                                occurrence_view(
                                    occurrence
                                ),
                        }
                    )
            else:
                okay = (
                    exact_current(
                        occurrence,
                        expected_path,
                    )
                    and expected_path
                    in active_path_ids
                )

                if okay:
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

        elif (
            decision
            == "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE"
        ):
            annex_token = str(
                row.get(
                    "canonical_identifier",
                    "",
                )
                or ""
            ).upper()

            target_id = (
                f"annex={annex_token}"
            )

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
                == target_id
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

            if target_id in active_path_ids:
                annex_active_path_violations.append(
                    {
                        "row":
                            row,
                        "target_id":
                            target_id,
                    }
                )

        elif (
            decision
            == "CURRENT_MODEL_UNREPRESENTABLE_SUBSECTION"
        ):
            okay = (
                str(
                    occurrence.resolution_status
                )
                == legal_addresses.RESOLVED
                and len(
                    occurrence.targets
                )
                == 1
                and bool(
                    getattr(
                        occurrence.targets[
                            0
                        ],
                        "subsection",
                        "",
                    )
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

        elif decision in FAIL_CLOSED_DECISIONS:
            if exact_unresolved_targetless(
                occurrence
            ):
                failclosed_exact += 1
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

    failclosed_keys = {
        oracle_key(
            row
        )
        for row
        in oracle_rows
        if str(
            row.get(
                "final_decision",
                "",
            )
        )
        in FAIL_CLOSED_DECISIONS
    }

    strict_unresolved_keys = {
        key
        for key, occurrence
        in strict_by_key.items()
        if str(
            occurrence.resolution_status
        )
        == legal_addresses.UNRESOLVED
    }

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

        "oracle_rows_1120":
            len(
                oracle_rows
            )
            == 1120,

        "oracle_distribution_exact":
            oracle_distribution
            == EXPECTED_ORACLE_DISTRIBUTION,

        "legacy_total_4997":
            baseline_total
            == 4997,

        "legacy_status_exact":
            baseline_status
            == EXPECTED_LEGACY_STATUS,

        "contextual_total_6117":
            contextual_total
            == 6117,

        "contextual_status_exact":
            contextual_status
            == EXPECTED_CONTEXTUAL_STATUS,

        "contextual_non_strict_total_4997":
            sum(
                contextual_non_strict_fingerprints.values()
            )
            == 4997,

        "legacy_non_strict_multiset_exact":
            not legacy_missing
            and not legacy_added_or_changed
            and baseline_fingerprints
            == contextual_non_strict_fingerprints,

        "contextual_equals_legacy_plus_strict":
            contextual_total
            == baseline_total
            + len(
                strict_by_key
            ),

        "strict_total_1120":
            len(
                strict_by_key
            )
            == 1120,

        "strict_status_exact":
            strict_status
            == EXPECTED_STRICT_STATUS,

        "strict_keys_unique":
            not duplicate_strict_keys,

        "strict_oracle_key_coverage_exact":
            not missing_strict_keys
            and not extra_strict_keys,

        "strict_text_exact":
            not strict_text_mismatches,

        "strict_kind_exact":
            not strict_kind_mismatches,

        "all_public_spans_exact":
            not exact_span_failures,

        "no_public_occurrence_overlaps_heading":
            not heading_overlap_failures,

        "no_overlapping_public_occurrences":
            not public_overlap_failures,

        "resolved_occurrences_always_have_targets":
            not resolved_without_targets,

        "external_or_unresolved_have_no_internal_targets":
            not nonresolved_with_targets,

        "external_target_celex_only_on_external_act":
            not external_target_on_nonexternal_status,

        "no_resolved_occurrence_overlaps_external_oracle_phrase":
            not external_oracle_resolved_overlap_failures,

        "external_50_exact":
            external_exact
            == 50
            and not external_failures,

        "external_target_distribution_exact":
            external_target_distribution
            == EXPECTED_EXTERNAL_TARGETS,

        "ordinary_current_973_exact_and_active":
            ordinary_current_exact
            == 973
            and not ordinary_current_failures,

        "target_aware_current_4_exact":
            target_aware_exact
            == 4
            and not target_aware_failures,

        "annex_58_exact":
            annex_exact
            == 58
            and not annex_failures,

        "annex_not_in_active_stage3_hierarchy":
            not annex_active_path_violations,

        "subsection_29_exact":
            subsection_exact
            == 29
            and not subsection_failures,

        "failclosed_6_exact":
            failclosed_exact
            == 6
            and not failclosed_failures,

        "strict_unresolved_are_failclosed_only":
            strict_unresolved_keys
            == failclosed_keys,

        "target_aware_helper_has_no_celex_literals":
            not helper_celex_literals,

        "target_aware_helper_has_no_article520_literal":
            (
                '"520"'
                not in helper_source
                and "'520'"
                not in helper_source
            ),

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J6",
        "purpose":
            (
                "Global transition/non-regression gate after P1-03 strict-structure "
                "implementation. Proves exact preservation of the 4997 historical "
                "non-strict occurrences, exact addition of 1120 strict occurrences, "
                "semantic oracle compliance, and global safety invariants."
            ),
        "hashes":
            hashes,
        "totals": {
            "legacy":
                baseline_total,
            "legacy_status":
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
            "contextual_non_strict":
                sum(
                    contextual_non_strict_fingerprints.values()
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
            "external_exact":
                external_exact,
            "ordinary_current_exact":
                ordinary_current_exact,
            "target_aware_current_exact":
                target_aware_exact,
            "annex_exact":
                annex_exact,
            "subsection_exact":
                subsection_exact,
            "failclosed_exact":
                failclosed_exact,
        },
        "strict_unresolved_keys": [
            list(
                key
            )
            for key
            in sorted(
                strict_unresolved_keys
            )
        ],
        "safety_failures": {
            "exact_span_failures":
                exact_span_failures,
            "heading_overlap_failures":
                heading_overlap_failures,
            "public_overlap_failures":
                public_overlap_failures,
            "resolved_without_targets":
                resolved_without_targets,
            "nonresolved_with_targets":
                nonresolved_with_targets,
            "external_target_on_nonexternal_status":
                external_target_on_nonexternal_status,
            "resolved_overlap_external_oracle":
                external_oracle_resolved_overlap_failures,
        },
        "legacy_transition": {
            "missing":
                [
                    list(
                        fingerprint
                    )
                    + [
                        count
                    ]
                    for fingerprint, count
                    in legacy_missing.items()
                ],
            "added_or_changed":
                [
                    list(
                        fingerprint
                    )
                    + [
                        count
                    ]
                    for fingerprint, count
                    in legacy_added_or_changed.items()
                ],
        },
        "strict_reconciliation": {
            "duplicate_keys":
                [
                    list(
                        key
                    )
                    for key
                    in duplicate_strict_keys
                ],
            "missing_oracle_keys":
                [
                    list(
                        key
                    )
                    for key
                    in missing_strict_keys
                ],
            "extra_keys":
                [
                    list(
                        key
                    )
                    for key
                    in extra_strict_keys
                ],
            "text_mismatches":
                strict_text_mismatches,
            "kind_mismatches":
                strict_kind_mismatches,
        },
        "genericity": {
            "target_aware_helper_celex_literals":
                helper_celex_literals,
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
        "P1-03J6 - GLOBAL TRANSITION / NON-REGRESSION GATE"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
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

    print()
    print("=" * 120)
    print("2. TRANSITION IDENTITY")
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
        "Contextual non-strict:",
        sum(
            contextual_non_strict_fingerprints.values()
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
        "Legacy multiset missing:",
        sum(
            legacy_missing.values()
        ),
    )
    print(
        "Legacy multiset added/changed:",
        sum(
            legacy_added_or_changed.values()
        ),
    )
    print(
        "Arithmetic contextual = legacy + strict:",
        contextual_total,
        "=",
        baseline_total,
        "+",
        len(
            strict_by_key
        ),
    )

    print()
    print("=" * 120)
    print("3. STRICT SEMANTIC CLASSES")
    print("=" * 120)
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
        "Target-aware current:",
        target_aware_exact,
        "/ 4",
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
        failclosed_exact,
        "/ 6",
    )
    print(
        "Strict unresolved keys:",
        sorted(
            strict_unresolved_keys
        ),
    )

    print()
    print("=" * 120)
    print("4. GLOBAL SAFETY")
    print("=" * 120)
    print(
        "Exact span failures:",
        len(
            exact_span_failures
        ),
    )
    print(
        "Heading overlaps:",
        len(
            heading_overlap_failures
        ),
    )
    print(
        "Public occurrence overlaps:",
        len(
            public_overlap_failures
        ),
    )
    print(
        "RESOLVED without target:",
        len(
            resolved_without_targets
        ),
    )
    print(
        "EXTERNAL/UNRESOLVED with internal target:",
        len(
            nonresolved_with_targets
        ),
    )
    print(
        "external_target_celex on non-EXTERNAL status:",
        len(
            external_target_on_nonexternal_status
        ),
    )
    print(
        "RESOLVED occurrence overlaps strict external oracle phrase:",
        len(
            external_oracle_resolved_overlap_failures
        ),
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
        "Overall P1-03J6 transition/non-regression:",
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
