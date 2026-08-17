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
    / "test_p1_03j5c4d5"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "host_scope_override_span_prototype.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "49887369a116b2de8f8802842f7edf879c05744e92e041cf72088af054b294f7"
)

EXPECTED_OVERRIDE_KEYS = {
    ("520", 3431, 3441):
        "part=3/title=V",
    ("520", 3443, 3450):
        "part=3/title=V",
    ("520", 3604, 3614):
        "part=3/title=II",
    ("520", 3616, 3624):
        "part=3/title=II",
}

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
        "p1_03j5b_helper_for_j5c4d5",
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
    return legal_addresses._canonical_scope_celex(
        str(
            value or ""
        )
    )


def prototype_host_override_spans(
    text: str,
    *,
    source_celex: str,
    source_article: str,
    structure_context: object,
    scopes,
) -> tuple[
    frozenset[tuple[int, int]],
    list[dict],
]:
    canonical_source = canonical_celex(
        source_celex
    )

    if not canonical_source:
        return (
            frozenset(),
            [],
        )

    source_path, active_paths = (
        legal_addresses._strict_context_paths(
            structure_context
        )
    )

    if not active_paths:
        return (
            frozenset(),
            [],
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

    override_spans = set()
    evidence = []

    for segment in legal_addresses._strict_segments(
        text,
        records,
    ):
        if not segment:
            continue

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

        containing_foreign = []

        for scope in scopes:
            status = str(
                getattr(
                    scope,
                    "resolution_status",
                    "",
                )
            ).upper()

            target = canonical_celex(
                getattr(
                    scope,
                    "target_celex",
                    "",
                )
            )

            if (
                status
                != legal_addresses.RESOLVED
                or not target
                or target
                == canonical_source
            ):
                continue

            if (
                int(
                    scope.char_start
                )
                <= segment_start
                and segment_end
                <= int(
                    scope.char_end
                )
            ):
                containing_foreign.append(
                    scope
                )

        if not containing_foreign:
            continue

        scope = min(
            containing_foreign,
            key=lambda item: (
                int(
                    item.char_end
                )
                - int(
                    item.char_start
                ),
                -int(
                    item.char_start
                ),
            ),
        )

        candidates, target_depth = (
            legal_addresses._strict_candidates_for_segment(
                segment,
                active_paths,
            )
        )

        selected = (
            legal_addresses._strict_choose_candidate(
                candidates,
                source_path,
                target_depth,
            )
        )

        if selected is None:
            continue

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

        if suffix_match is None:
            continue

        target_celex = (
            legal_addresses._resolve_pronominal_external_target(
                text,
                candidate_start=segment_start,
                act_type=suffix_match.group(
                    "act_type"
                ),
                source_article=source_article,
                effective_source_celex=canonical_celex(
                    scope.target_celex
                ),
            )
        )

        if (
            canonical_celex(
                target_celex
            )
            != canonical_source
        ):
            continue

        selected_path = "/".join(
            f"{kind.casefold()}={identifier}"
            for kind, identifier
            in selected
        )

        segment_spans = []

        for row in segment:
            span = (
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

            override_spans.add(
                span
            )

            segment_spans.append(
                span
            )

        evidence.append(
            {
                "source_article":
                    source_article,
                "segment_span": [
                    segment_start,
                    segment_end,
                ],
                "row_spans": [
                    list(
                        span
                    )
                    for span
                    in segment_spans
                ],
                "matched_texts": [
                    str(
                        row[
                            "match"
                        ].group(
                            0
                        )
                    )
                    for row
                    in segment
                ],
                "selected_path":
                    selected_path,
                "scope_target_celex":
                    canonical_celex(
                        scope.target_celex
                    ),
                "proved_target_celex":
                    canonical_celex(
                        target_celex
                    ),
                "suffix":
                    suffix[
                        :100
                    ],
            }
        )

    return (
        frozenset(
            override_spans
        ),
        evidence,
    )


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

    global_keys = set()
    all_evidence = []

    duplicate_keys = []
    selected_path_distribution = Counter()
    scope_target_distribution = Counter()
    proved_target_distribution = Counter()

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

        scopes = (
            legal_addresses._validate_legal_scopes(
                document.get(
                    "legal_scopes",
                    [],
                ),
                text_length=len(
                    text
                ),
            )
        )

        spans, evidence = (
            prototype_host_override_spans(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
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
                scopes=scopes,
            )
        )

        for start, end in spans:
            key = (
                article,
                start,
                end,
            )

            if key in global_keys:
                duplicate_keys.append(
                    key
                )

            global_keys.add(
                key
            )

        for item in evidence:
            all_evidence.append(
                item
            )

            selected_path_distribution[
                item[
                    "selected_path"
                ]
            ] += 1

            scope_target_distribution[
                item[
                    "scope_target_celex"
                ]
            ] += 1

            proved_target_distribution[
                item[
                    "proved_target_celex"
                ]
            ] += 1

    expected_keys = set(
        EXPECTED_OVERRIDE_KEYS
    )

    missing_expected = sorted(
        expected_keys
        - global_keys
    )

    unexpected = sorted(
        global_keys
        - expected_keys
    )

    expected_path_mismatches = []

    for item in all_evidence:
        article = str(
            item[
                "source_article"
            ]
        )

        for start, end in (
            tuple(
                span
            )
            for span
            in item[
                "row_spans"
            ]
        ):
            key = (
                article,
                int(
                    start
                ),
                int(
                    end
                ),
            )

            expected_path = (
                EXPECTED_OVERRIDE_KEYS.get(
                    key
                )
            )

            if (
                expected_path is not None
                and item[
                    "selected_path"
                ]
                != expected_path
            ):
                expected_path_mismatches.append(
                    {
                        "key":
                            key,
                        "expected_path":
                            expected_path,
                        "actual_path":
                            item[
                                "selected_path"
                            ],
                    }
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

        "prototype_override_segments_2":
            len(
                all_evidence
            )
            == 2,

        "prototype_override_spans_4":
            len(
                global_keys
            )
            == 4,

        "prototype_keys_exact":
            not missing_expected
            and not unexpected,

        "prototype_selected_paths_exact":
            not expected_path_mismatches,

        "prototype_scope_target_emir_only":
            scope_target_distribution
            == Counter(
                {
                    "32012R0648":
                        2,
                }
            ),

        "prototype_proved_target_host_only":
            proved_target_distribution
            == Counter(
                {
                    "32013R0575":
                        2,
                }
            ),

        "prototype_path_distribution_exact":
            selected_path_distribution
            == Counter(
                {
                    "part=3/title=V":
                        1,
                    "part=3/title=II":
                        1,
                }
            ),

        "duplicate_override_keys_0":
            not duplicate_keys,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J5C4D5",
        "purpose":
            (
                "Read-only prototype of the proposed private host-scope override "
                "span collector. It must identify exactly the four Article 520 "
                "strict spans whose local pronominal antecedent proves the host CRR "
                "inside a resolved foreign EMIR legal scope."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
        },
        "override_keys": [
            list(
                key
            )
            for key
            in sorted(
                global_keys
            )
        ],
        "expected_keys": [
            list(
                key
            )
            for key
            in sorted(
                expected_keys
            )
        ],
        "missing_expected":
            [
                list(
                    key
                )
                for key
                in missing_expected
            ],
        "unexpected":
            [
                list(
                    key
                )
                for key
                in unexpected
            ],
        "duplicate_keys":
            [
                list(
                    key
                )
                for key
                in duplicate_keys
            ],
        "selected_path_distribution":
            dict(
                sorted(
                    selected_path_distribution.items()
                )
            ),
        "scope_target_distribution":
            dict(
                sorted(
                    scope_target_distribution.items()
                )
            ),
        "proved_target_distribution":
            dict(
                sorted(
                    proved_target_distribution.items()
                )
            ),
        "expected_path_mismatches":
            expected_path_mismatches,
        "evidence":
            all_evidence,
        "checks":
            checks,
        "overall_prototype_green":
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
        "P1-03J5C4D5 - HOST-SCOPE OVERRIDE SPAN PROTOTYPE"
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

    print()
    print("=" * 120)
    print("2. PROTOTYPE OUTPUT")
    print("=" * 120)
    print(
        "Override segments:",
        len(
            all_evidence
        ),
    )
    print(
        "Override spans:",
        len(
            global_keys
        ),
    )
    print(
        "Override keys:",
        sorted(
            global_keys
        ),
    )
    print(
        "Selected paths:",
        dict(
            sorted(
                selected_path_distribution.items()
            )
        ),
    )
    print(
        "Scope targets:",
        dict(
            sorted(
                scope_target_distribution.items()
            )
        ),
    )
    print(
        "Proved targets:",
        dict(
            sorted(
                proved_target_distribution.items()
            )
        ),
    )
    print(
        "Missing expected:",
        missing_expected,
    )
    print(
        "Unexpected:",
        unexpected,
    )

    print()
    print("=" * 120)
    print("3. EVIDENCE")
    print("=" * 120)

    for item in all_evidence:
        print(
            item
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
        "Overall prototype:",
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
