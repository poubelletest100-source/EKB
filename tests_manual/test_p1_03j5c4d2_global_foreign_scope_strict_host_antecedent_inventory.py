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

LEGAL_ADDRESSES = (
    ROOT
    / "modules"
    / "legal_addresses.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c4d2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "foreign_scope_strict_host_antecedent_inventory.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "49887369a116b2de8f8802842f7edf879c05744e92e041cf72088af054b294f7"
)

PRONOMINAL_SUFFIX_RE = re.compile(
    r"""
    \A
    \s+
    of
    \s+
    that
    \s+
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.VERBOSE,
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4d2",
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


def canonical_celex(value: object) -> str:
    return re.sub(
        r"\s+",
        "",
        str(
            value or ""
        ),
    ).upper()


def scope_view(scope) -> dict:
    return {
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
    }


def segment_view(segment) -> list[dict]:
    return [
        {
            "matched_text":
                str(
                    row[
                        "match"
                    ].group(
                        0
                    )
                ),
            "kind":
                str(
                    row[
                        "kind"
                    ]
                ),
            "identifier":
                str(
                    row[
                        "identifier"
                    ]
                ),
            "span": [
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
            ],
        }
        for row
        in segment
    ]


def main() -> int:
    if not LEGAL_ADDRESSES.exists():
        raise FileNotFoundError(
            LEGAL_ADDRESSES
        )

    production_hash = digest(
        LEGAL_ADDRESSES
    )

    helper = load_helper()

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    canonical_source = canonical_celex(
        SOURCE_CELEX
    )

    foreign_scope_articles = []
    foreign_scope_segments = []
    partial_scope_segments = []

    classification = Counter()
    row_count_by_classification = Counter()
    selected_path_distribution = Counter()
    binding_target_distribution = Counter()

    for article in sorted(
        articles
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

        raw_scopes = document.get(
            "legal_scopes",
            [],
        )

        if not raw_scopes:
            continue

        scopes = (
            legal_addresses._validate_legal_scopes(
                raw_scopes,
                text_length=len(
                    text
                ),
            )
        )

        foreign_scopes = [
            scope
            for scope
            in scopes
            if (
                str(
                    scope.resolution_status
                )
                == legal_addresses.RESOLVED
                and canonical_celex(
                    scope.target_celex
                )
                and canonical_celex(
                    scope.target_celex
                )
                != canonical_source
            )
        ]

        if not foreign_scopes:
            continue

        foreign_scope_articles.append(
            {
                "source_article":
                    article,
                "foreign_scopes": [
                    scope_view(
                        scope
                    )
                    for scope
                    in foreign_scopes
                ],
            }
        )

        matches = list(
            legal_addresses._STRICT_STRUCTURE_RE.finditer(
                text
            )
        )

        records = []

        for match in matches:
            kind = (
                legal_addresses._strict_structure_kind(
                    match.group(
                        0
                    )
                )
            )

            records.append(
                {
                    "match":
                        match,
                    "kind":
                        kind,
                    "identifier":
                        legal_addresses._strict_match_identifier(
                            match.group(
                                0
                            ),
                            kind,
                        ),
                    "char_start":
                        match.start(),
                    "char_end":
                        match.end(),
                }
            )

        source_path, parsed_active_paths = (
            legal_addresses._strict_context_paths(
                {
                    "source_path":
                        helper.path_id(
                            article_paths[
                                article
                            ]
                        ),
                    "active_paths":
                        active_paths,
                }
            )
        )

        for segment in legal_addresses._strict_segments(
            text,
            records,
        ):
            segment_start = min(
                int(
                    row[
                        "char_start"
                    ]
                )
                for row
                in segment
            )
            segment_end = max(
                int(
                    row[
                        "char_end"
                    ]
                )
                for row
                in segment
            )

            overlapping = [
                scope
                for scope
                in foreign_scopes
                if not (
                    segment_end
                    <= scope.char_start
                    or scope.char_end
                    <= segment_start
                )
            ]

            if not overlapping:
                continue

            containing = [
                scope
                for scope
                in overlapping
                if (
                    scope.char_start
                    <= segment_start
                    and segment_end
                    <= scope.char_end
                )
            ]

            if len(
                containing
            ) != len(
                overlapping
            ):
                partial_scope_segments.append(
                    {
                        "source_article":
                            article,
                        "segment":
                            segment_view(
                                segment
                            ),
                        "overlapping_scopes": [
                            scope_view(
                                scope
                            )
                            for scope
                            in overlapping
                        ],
                    }
                )
                continue

            if not containing:
                continue

            innermost_scope = min(
                containing,
                key=lambda scope: (
                    scope.char_end
                    - scope.char_start,
                    -scope.char_start,
                ),
            )

            candidates, target_depth = (
                legal_addresses._strict_candidates_for_segment(
                    segment,
                    parsed_active_paths,
                )
            )

            selected = (
                legal_addresses._strict_choose_candidate(
                    candidates,
                    source_path,
                    target_depth,
                )
            )

            selected_path = (
                helper.path_id(
                    selected
                )
                if selected
                else ""
            )

            suffix = text[
                segment_end:
                min(
                    len(
                        text
                    ),
                    segment_end + 120,
                )
            ]

            suffix_match = (
                PRONOMINAL_SUFFIX_RE.match(
                    suffix
                )
            )

            act_type = (
                suffix_match.group(
                    "act_type"
                )
                if suffix_match
                else ""
            )

            effective_source = canonical_celex(
                innermost_scope.target_celex
            )

            resolved_antecedent = ""

            if act_type:
                resolved_antecedent = (
                    legal_addresses._resolve_pronominal_external_target(
                        text,
                        candidate_start=segment_start,
                        act_type=act_type,
                        source_article=article,
                        effective_source_celex=effective_source,
                    )
                )

            canonical_antecedent = canonical_celex(
                resolved_antecedent
            )

            if (
                act_type
                and canonical_antecedent
                == canonical_source
            ):
                class_name = (
                    "PROVEN_HOST_ACT_ANTECEDENT"
                )
            elif (
                act_type
                and canonical_antecedent
            ):
                class_name = (
                    "PROVEN_OTHER_ACT_ANTECEDENT"
                )
            elif act_type:
                class_name = (
                    "PRONOUN_WITHOUT_RESOLVED_ANTECEDENT"
                )
            else:
                class_name = (
                    "NO_PRONOMINAL_ACT_SUFFIX"
                )

            classification[
                class_name
            ] += 1

            row_count_by_classification[
                class_name
            ] += len(
                segment
            )

            if selected_path:
                selected_path_distribution[
                    selected_path
                ] += 1

            if canonical_antecedent:
                binding_target_distribution[
                    canonical_antecedent
                ] += 1

            prefix_start = max(
                0,
                segment_start - 500,
            )

            foreign_scope_segments.append(
                {
                    "source_article":
                        article,
                    "segment_span": [
                        segment_start,
                        segment_end,
                    ],
                    "segment":
                        segment_view(
                            segment
                        ),
                    "segment_row_count":
                        len(
                            segment
                        ),
                    "scope":
                        scope_view(
                            innermost_scope
                        ),
                    "selected_host_hierarchy_path":
                        selected_path,
                    "target_depth":
                        target_depth,
                    "suffix":
                        suffix[
                            :100
                        ],
                    "pronoun_act_type":
                        act_type,
                    "effective_source_celex":
                        effective_source,
                    "resolved_antecedent_celex":
                        canonical_antecedent,
                    "classification":
                        class_name,
                    "prefix_context":
                        text[
                            prefix_start:
                            segment_start
                        ],
                    "full_context":
                        text[
                            prefix_start:
                            min(
                                len(
                                    text
                                ),
                                segment_end
                                + 150,
                            )
                        ],
                }
            )

    proven_host_segments = [
        row
        for row
        in foreign_scope_segments
        if row[
            "classification"
        ]
        == "PROVEN_HOST_ACT_ANTECEDENT"
    ]

    proven_host_rows = sum(
        int(
            row[
                "segment_row_count"
            ]
        )
        for row
        in proven_host_segments
    )

    checks = {
        "production_hash_exact_post_annex":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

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

        "partial_scope_segments_0":
            not partial_scope_segments,

        "foreign_scope_strict_segments_2":
            len(
                foreign_scope_segments
            )
            == 2,

        "foreign_scope_strict_rows_4":
            sum(
                int(
                    row[
                        "segment_row_count"
                    ]
                )
                for row
                in foreign_scope_segments
            )
            == 4,

        "all_foreign_scope_segments_article520":
            {
                row[
                    "source_article"
                ]
                for row
                in foreign_scope_segments
            }
            == {
                "520"
            },

        "proven_host_segments_2":
            len(
                proven_host_segments
            )
            == 2,

        "proven_host_rows_4":
            proven_host_rows
            == 4,

        "host_binding_target_exact":
            binding_target_distribution
            == Counter(
                {
                    "32013R0575":
                        2,
                }
            ),

        "host_selected_paths_exact":
            selected_path_distribution
            == Counter(
                {
                    "part=3/title=V":
                        1,
                    "part=3/title=II":
                        1,
                }
            ),

        "no_other_foreign_scope_class":
            classification
            == Counter(
                {
                    "PROVEN_HOST_ACT_ANTECEDENT":
                        2,
                }
            ),

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J5C4D2",
        "purpose":
            (
                "Global read-only inventory of strict structural segments "
                "inside resolved foreign legal scopes. Proves whether a local "
                "pronominal act suffix plus nearest explicit antecedent "
                "establishes the host act as the true target."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
        },
        "foreign_scope_articles":
            foreign_scope_articles,
        "summary": {
            "foreign_scope_article_count":
                len(
                    foreign_scope_articles
                ),
            "foreign_scope_strict_segment_count":
                len(
                    foreign_scope_segments
                ),
            "foreign_scope_strict_row_count":
                sum(
                    int(
                        row[
                            "segment_row_count"
                        ]
                    )
                    for row
                    in foreign_scope_segments
                ),
            "classification":
                dict(
                    sorted(
                        classification.items()
                    )
                ),
            "row_count_by_classification":
                dict(
                    sorted(
                        row_count_by_classification.items()
                    )
                ),
            "selected_path_distribution":
                dict(
                    sorted(
                        selected_path_distribution.items()
                    )
                ),
            "binding_target_distribution":
                dict(
                    sorted(
                        binding_target_distribution.items()
                    )
                ),
        },
        "segments":
            foreign_scope_segments,
        "partial_scope_segments":
            partial_scope_segments,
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
        "P1-03J5C4D2 - GLOBAL FOREIGN-SCOPE STRICT HOST-ANTECEDENT INVENTORY"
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
        "Foreign-scope Articles:",
        len(
            foreign_scope_articles
        ),
    )

    print()
    print("=" * 120)
    print("2. GLOBAL FOREIGN-SCOPE STRICT SEGMENTS")
    print("=" * 120)
    print(
        "Segments:",
        len(
            foreign_scope_segments
        ),
    )
    print(
        "Rows:",
        sum(
            int(
                row[
                    "segment_row_count"
                ]
            )
            for row
            in foreign_scope_segments
        ),
    )
    print(
        "Classification:",
        dict(
            sorted(
                classification.items()
            )
        ),
    )
    print(
        "Rows by classification:",
        dict(
            sorted(
                row_count_by_classification.items()
            )
        ),
    )
    print(
        "Selected host paths:",
        dict(
            sorted(
                selected_path_distribution.items()
            )
        ),
    )
    print(
        "Resolved antecedent targets:",
        dict(
            sorted(
                binding_target_distribution.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. SEGMENT DETAILS")
    print("=" * 120)

    for row in foreign_scope_segments:
        print()
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],
                "segment_span":
                    row[
                        "segment_span"
                    ],
                "segment":
                    row[
                        "segment"
                    ],
                "scope":
                    row[
                        "scope"
                    ],
                "selected_host_hierarchy_path":
                    row[
                        "selected_host_hierarchy_path"
                    ],
                "pronoun_act_type":
                    row[
                        "pronoun_act_type"
                    ],
                "effective_source_celex":
                    row[
                        "effective_source_celex"
                    ],
                "resolved_antecedent_celex":
                    row[
                        "resolved_antecedent_celex"
                    ],
                "classification":
                    row[
                        "classification"
                    ],
            }
        )
        print(
            "Context:",
            repr(
                row[
                    "full_context"
                ]
            ),
        )

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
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
    print("5. RESULT")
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
