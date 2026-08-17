from __future__ import annotations

from collections import Counter, defaultdict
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
    / "test_p1_03j5c4b2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "external_phrase_binding_mechanics.json"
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
        "p1_03j5b_helper_for_j5c4b2",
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
    data = {}

    try:
        values = vars(
            binding
        )
    except TypeError:
        values = {}

    for key, value in values.items():
        if isinstance(
            value,
            (
                str,
                int,
                float,
                bool,
                type(None),
            ),
        ):
            data[
                str(
                    key
                )
            ] = value
        elif isinstance(
            value,
            (
                list,
                tuple,
            ),
        ):
            data[
                str(
                    key
                )
            ] = [
                str(
                    item
                )
                for item in value
            ]
        else:
            data[
                str(
                    key
                )
            ] = str(
                value
            )

    for name in (
        "char_start",
        "char_end",
        "target_celex",
        "act_text",
        "evidence_text",
        "resolution_status",
        "source",
        "kind",
    ):
        if name in data:
            continue

        if hasattr(
            binding,
            name,
        ):
            value = getattr(
                binding,
                name
            )

            if isinstance(
                value,
                (
                    str,
                    int,
                    float,
                    bool,
                    type(None),
                ),
            ):
                data[
                    name
                ] = value
            else:
                data[
                    name
                ] = str(
                    value
                )

    return data


def binding_span(binding) -> tuple[int, int]:
    return (
        int(
            getattr(
                binding,
                "char_start",
                -1,
            )
        ),
        int(
            getattr(
                binding,
                "char_end",
                -1,
            )
        ),
    )


def binding_target(binding) -> str:
    return str(
        getattr(
            binding,
            "target_celex",
            "",
        )
        or ""
    )


def spans_overlap(
    left_start: int,
    left_end: int,
    right_start: int,
    right_end: int,
) -> bool:
    return (
        left_start
        < right_end
        and right_start
        < left_end
    )


def gap_between(
    row_start: int,
    row_end: int,
    bind_start: int,
    bind_end: int,
) -> tuple[str, int]:
    if spans_overlap(
        row_start,
        row_end,
        bind_start,
        bind_end,
    ):
        return (
            "OVERLAP",
            0,
        )

    if bind_start >= row_end:
        return (
            "AFTER",
            bind_start
            - row_end,
        )

    return (
        "BEFORE",
        row_start
        - bind_end,
    )


def source_excerpt(
    text: str,
    start: int,
    end: int,
    radius: int = 160,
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


def source_anatomy():
    result = {}

    names = [
        "_collect_external_phrase_bindings",
        "_apply_external_phrase_bindings",
    ]

    collector = getattr(
        legal_addresses,
        "_collect_external_phrase_bindings",
        None,
    )

    if collector is not None:
        try:
            names.extend(
                str(
                    name
                )
                for name
                in collector.__code__.co_names
                if str(
                    name
                ).startswith(
                    "_"
                )
                and hasattr(
                    legal_addresses,
                    str(
                        name
                    ),
                )
            )
        except Exception:
            pass

    for name in sorted(
        set(
            names
        )
    ):
        obj = getattr(
            legal_addresses,
            name,
            None,
        )

        if obj is None:
            continue

        item = {
            "type":
                type(
                    obj
                ).__name__,
        }

        if isinstance(
            obj,
            re.Pattern,
        ):
            item[
                "pattern"
            ] = obj.pattern
            item[
                "flags"
            ] = obj.flags

        elif callable(
            obj
        ):
            try:
                item[
                    "signature"
                ] = str(
                    inspect.signature(
                        obj
                    )
                )
            except Exception:
                item[
                    "signature"
                ] = ""

            try:
                item[
                    "source"
                ] = inspect.getsource(
                    obj
                )
            except Exception as exc:
                item[
                    "source"
                ] = (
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

        else:
            try:
                item[
                    "repr"
                ] = repr(
                    obj
                )
            except Exception:
                item[
                    "repr"
                ] = (
                    "<UNAVAILABLE>"
                )

        result[
            name
        ] = item

    return result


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

    collector = getattr(
        legal_addresses,
        "_collect_external_phrase_bindings",
        None,
    )

    if collector is None:
        raise RuntimeError(
            "_collect_external_phrase_bindings is not present."
        )

    helper = load_helper()

    oracle = json.loads(
        ORACLE_V3.read_text(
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

    bindings_by_article = {}
    collector_errors = {}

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

        try:
            bindings = list(
                collector(
                    text,
                    source_celex=SOURCE_CELEX,
                    source_article=article,
                    scopes=(),
                )
            )
        except Exception as exc:
            collector_errors[
                article
            ] = (
                type(
                    exc
                ).__name__
                + ": "
                + str(
                    exc
                )
            )
            bindings = []

        bindings_by_article[
            article
        ] = bindings

    all_bindings = [
        binding
        for bindings
        in bindings_by_article.values()
        for binding
        in bindings
    ]

    binding_target_counter = Counter(
        binding_target(
            binding
        )
        for binding
        in all_bindings
    )

    classification_counter = Counter()
    same_target_presence_counter = Counter()
    nearest_same_target_distance_counter = Counter()
    rows_out = []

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

        text = str(
            articles[
                article
            ].get(
                "text",
                "",
            )
        )

        bindings = bindings_by_article.get(
            article,
            [],
        )

        same_target = [
            binding
            for binding
            in bindings
            if binding_target(
                binding
            )
            == expected_celex
            and expected_celex
        ]

        relations = []

        for binding in same_target:
            bind_start, bind_end = (
                binding_span(
                    binding
                )
            )

            direction, gap = gap_between(
                start,
                end,
                bind_start,
                bind_end,
            )

            relations.append(
                {
                    "direction":
                        direction,
                    "gap":
                        gap,
                    "binding":
                        binding_view(
                            binding
                        ),
                    "bridge_text":
                        (
                            text[
                                end:bind_start
                            ]
                            if direction
                            == "AFTER"
                            and 0
                            <= gap
                            <= 300
                            else (
                                text[
                                    bind_end:start
                                ]
                                if direction
                                == "BEFORE"
                                and 0
                                <= gap
                                <= 300
                                else ""
                            )
                        ),
                }
            )

        relations.sort(
            key=lambda item: (
                int(
                    item[
                        "gap"
                    ]
                ),
                str(
                    item[
                        "direction"
                    ]
                ),
            )
        )

        overlapping = [
            item
            for item
            in relations
            if item[
                "direction"
            ]
            == "OVERLAP"
        ]

        near_after = [
            item
            for item
            in relations
            if item[
                "direction"
            ]
            == "AFTER"
            and int(
                item[
                    "gap"
                ]
            )
            <= 120
        ]

        near_before = [
            item
            for item
            in relations
            if item[
                "direction"
            ]
            == "BEFORE"
            and int(
                item[
                    "gap"
                ]
            )
            <= 120
        ]

        if overlapping:
            classification = (
                "SAME_TARGET_BINDING_OVERLAPS_STRICT"
            )
        elif near_after:
            classification = (
                "SAME_TARGET_BINDING_WITHIN_120_AFTER"
            )
        elif near_before:
            classification = (
                "SAME_TARGET_BINDING_WITHIN_120_BEFORE"
            )
        elif relations:
            classification = (
                "SAME_TARGET_BINDING_ONLY_DISTANT"
            )
        else:
            classification = (
                "NO_SAME_TARGET_BINDING_IN_ARTICLE"
            )

        classification_counter[
            classification
        ] += 1

        same_target_presence_counter[
            "HAS_SAME_TARGET_BINDING_IN_ARTICLE"
            if relations
            else "NO_SAME_TARGET_BINDING_IN_ARTICLE"
        ] += 1

        if relations:
            nearest = int(
                relations[
                    0
                ][
                    "gap"
                ]
            )

            bucket = (
                "0"
                if nearest == 0
                else (
                    "1_20"
                    if nearest <= 20
                    else (
                        "21_60"
                        if nearest <= 60
                        else (
                            "61_120"
                            if nearest <= 120
                            else (
                                "121_300"
                                if nearest <= 300
                                else "GT_300"
                            )
                        )
                    )
                )
            )

            nearest_same_target_distance_counter[
                bucket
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
                "classification":
                    classification,
                "same_target_binding_count":
                    len(
                        relations
                    ),
                "nearest_same_target":
                    (
                        relations[
                            0
                        ]
                        if relations
                        else None
                    ),
                "all_same_target_bindings":
                    relations,
                "all_article_bindings": [
                    binding_view(
                        binding
                    )
                    for binding
                    in bindings
                ],
                "source_excerpt":
                    source_excerpt(
                        text,
                        start,
                        end,
                    ),
            }
        )

    anatomy = source_anatomy()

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

        "collector_present":
            callable(
                collector
            ),

        "collector_errors_0":
            not collector_errors,

        "all_52_rows_classified":
            len(
                rows_out
            )
            == 52
            and sum(
                classification_counter.values()
            )
            == 52,

        "source_anatomy_contains_collector":
            "_collect_external_phrase_bindings"
            in anatomy,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J5C4B2",
        "purpose":
            (
                "Read-only mechanics diagnostic for existing phrase-level "
                "external bindings. Directly invokes "
                "_collect_external_phrase_bindings for every article "
                "containing a strict EXTERNAL_ACT oracle row, then measures "
                "same-target binding overlap/proximity to the strict span."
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
            "external_articles":
                len(
                    external_articles
                ),
            "collector_binding_total":
                len(
                    all_bindings
                ),
            "collector_binding_targets":
                dict(
                    sorted(
                        binding_target_counter.items()
                    )
                ),
            "same_target_presence":
                dict(
                    sorted(
                        same_target_presence_counter.items()
                    )
                ),
            "classification":
                dict(
                    sorted(
                        classification_counter.items()
                    )
                ),
            "nearest_same_target_distance":
                dict(
                    sorted(
                        nearest_same_target_distance_counter.items()
                    )
                ),
            "collector_errors":
                collector_errors,
        },
        "source_anatomy":
            anatomy,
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
        "P1-03J5C4B2 - EXTERNAL PHRASE BINDING MECHANICS"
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
        "External rows:",
        len(
            external_rows
        ),
    )
    print(
        "External articles:",
        len(
            external_articles
        ),
    )

    print()
    print("=" * 120)
    print("2. COLLECTOR SUMMARY")
    print("=" * 120)
    print(
        "Binding total:",
        len(
            all_bindings
        ),
    )
    print(
        "Binding targets:",
        dict(
            sorted(
                binding_target_counter.items()
            )
        ),
    )
    print(
        "Same-target presence:",
        dict(
            sorted(
                same_target_presence_counter.items()
            )
        ),
    )
    print(
        "Classification:",
        dict(
            sorted(
                classification_counter.items()
            )
        ),
    )
    print(
        "Nearest same-target distance:",
        dict(
            sorted(
                nearest_same_target_distance_counter.items()
            )
        ),
    )
    print(
        "Collector errors:",
        collector_errors,
    )

    print()
    print("=" * 120)
    print("3. COLLECTOR SOURCE ANATOMY")
    print("=" * 120)

    for name, info in anatomy.items():
        print(
            name,
            {
                key:
                    value
                for key, value
                in info.items()
                if key
                != "source"
            },
        )

        if "source" in info:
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
    print("4. ALL 52 ROWS")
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
                "expected_external_celex":
                    item[
                        "expected_external_celex"
                    ],
                "classification":
                    item[
                        "classification"
                    ],
                "same_target_binding_count":
                    item[
                        "same_target_binding_count"
                    ],
                "nearest_same_target":
                    item[
                        "nearest_same_target"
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
        "Overall mechanics diagnostic:",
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
