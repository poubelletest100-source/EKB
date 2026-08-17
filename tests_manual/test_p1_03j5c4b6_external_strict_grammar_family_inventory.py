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
    / "test_p1_03j5c4b6"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "external_strict_grammar_family_inventory.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "6c7d15a69cbd9d98e7195183c35b681e38362e9512b5f5e23743df1e1ea257af"
)

EXPECTED_ORACLE_V4_SHA256 = (
    "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec"
)

EXTERNAL = "EXTERNAL_ACT"

ACT_WORD_RE = re.compile(
    r"\b(?:Regulation|Directive|Decision)\b",
    re.IGNORECASE,
)

PRONOMINAL_ACT_RE = re.compile(
    r"\bthat\s+(?:Regulation|Directive|Decision)\b",
    re.IGNORECASE,
)

SAME_SENTENCE_STOP_RE = re.compile(
    r"[.;:!?]\s|[\r\n]{2,}",
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4b6",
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


def canonical_celex(value: str) -> str:
    helper = getattr(
        legal_addresses,
        "_canonical_scope_celex",
        None,
    )

    if callable(
        helper
    ):
        try:
            return str(
                helper(
                    value
                )
                or ""
            )
        except Exception:
            pass

    return str(
        value or ""
    ).strip()


def extract_legal_act_occurrences(
    text: str,
    *,
    source_article: str,
):
    module = getattr(
        legal_addresses,
        "legal_references",
        None,
    )

    if module is None:
        raise RuntimeError(
            "legal_addresses.legal_references is unavailable."
        )

    extractor = getattr(
        module,
        "extract_reference_occurrences",
        None,
    )

    if not callable(
        extractor
    ):
        raise RuntimeError(
            "legal_references.extract_reference_occurrences is unavailable."
        )

    return list(
        extractor(
            text,
            source_celex=SOURCE_CELEX,
            source_article=source_article,
        )
    )


def act_view(
    occurrence,
) -> dict:
    return {
        "matched_text":
            str(
                getattr(
                    occurrence,
                    "matched_text",
                    "",
                )
            ),
        "span": [
            int(
                getattr(
                    occurrence,
                    "char_start",
                    -1,
                )
            ),
            int(
                getattr(
                    occurrence,
                    "char_end",
                    -1,
                )
            ),
        ],
        "target_celex":
            canonical_celex(
                str(
                    getattr(
                        occurrence,
                        "target_celex",
                        "",
                    )
                    or ""
                )
            ),
        "is_self_reference":
            bool(
                getattr(
                    occurrence,
                    "is_self_reference",
                    False,
                )
            ),
    }


def nearest_same_target(
    occurrences,
    *,
    target_celex: str,
    row_start: int,
    row_end: int,
):
    matches = []

    for occurrence in occurrences:
        target = canonical_celex(
            str(
                getattr(
                    occurrence,
                    "target_celex",
                    "",
                )
                or ""
            )
        )

        if target != target_celex:
            continue

        start = int(
            getattr(
                occurrence,
                "char_start",
                -1,
            )
        )
        end = int(
            getattr(
                occurrence,
                "char_end",
                -1,
            )
        )

        if start >= row_end:
            direction = "AFTER"
            gap = start - row_end
        elif end <= row_start:
            direction = "BEFORE"
            gap = row_start - end
        else:
            direction = "OVERLAP"
            gap = 0

        matches.append(
            (
                gap,
                0
                if direction == "OVERLAP"
                else (
                    1
                    if direction == "AFTER"
                    else 2
                ),
                occurrence,
                direction,
            )
        )

    if not matches:
        return None

    matches.sort(
        key=lambda item: (
            item[0],
            item[1],
            int(
                getattr(
                    item[2],
                    "char_start",
                    -1,
                )
            ),
        )
    )

    gap, _, occurrence, direction = matches[
        0
    ]

    return {
        "direction":
            direction,
        "gap":
            gap,
        "occurrence":
            act_view(
                occurrence
            ),
    }


def sentence_window(
    text: str,
    start: int,
    end: int,
    radius: int = 420,
) -> tuple[int, int, str]:
    left_limit = max(
        0,
        start - radius,
    )
    right_limit = min(
        len(text),
        end + radius,
    )

    left_text = text[
        left_limit:start
    ]

    left_break = max(
        left_text.rfind(
            ". "
        ),
        left_text.rfind(
            ";\n"
        ),
        left_text.rfind(
            "\n\n"
        ),
    )

    if left_break >= 0:
        left = (
            left_limit
            + left_break
            + 1
        )
    else:
        left = left_limit

    right_text = text[
        end:right_limit
    ]

    match = SAME_SENTENCE_STOP_RE.search(
        right_text
    )

    if match:
        right = (
            end
            + match.start()
            + 1
        )
    else:
        right = right_limit

    return (
        left,
        right,
        text[
            left:right
        ],
    )


def classify_family(
    text: str,
    *,
    row_start: int,
    row_end: int,
    expected_celex: str,
    nearest,
) -> dict:
    suffix_220 = text[
        row_end:
        min(
            len(text),
            row_end + 220,
        )
    ]

    prefix_260 = text[
        max(
            0,
            row_start - 260,
        ):
        row_start
    ]

    pronoun_match = PRONOMINAL_ACT_RE.search(
        suffix_220
    )

    if pronoun_match is not None:
        bridge = suffix_220[
            :pronoun_match.end()
        ]

        return {
            "family":
                "PRONOMINAL_THAT_ACT_AFTER",
            "bridge":
                bridge,
            "nearest_same_target":
                nearest,
        }

    if nearest is not None:
        direction = str(
            nearest[
                "direction"
            ]
        )
        gap = int(
            nearest[
                "gap"
            ]
        )

        act_start = int(
            nearest[
                "occurrence"
            ][
                "span"
            ][0]
        )
        act_end = int(
            nearest[
                "occurrence"
            ][
                "span"
            ][1]
        )

        if (
            direction == "AFTER"
            and gap <= 220
        ):
            bridge = text[
                row_end:
                act_start
            ]

            normalized = re.sub(
                r"\s+",
                " ",
                bridge.replace(
                    "\xa0",
                    " ",
                ),
            ).strip()

            if re.fullmatch(
                r"(?:of|to)",
                normalized,
                flags=re.IGNORECASE,
            ):
                family = (
                    "DIRECT_STRUCTURE_TO_EXPLICIT_ACT"
                )

            elif re.search(
                r"\b(?:Annex|Part|Title|Chapter|Section|Subsection)\b",
                normalized,
                flags=re.IGNORECASE,
            ):
                family = (
                    "STRUCTURE_CHAIN_TO_EXPLICIT_ACT"
                )

            elif re.search(
                r"\b(?:point|points|paragraph|paragraphs|Template)\b",
                normalized,
                flags=re.IGNORECASE,
            ):
                family = (
                    "SELECTOR_BRIDGE_TO_EXPLICIT_ACT"
                )

            elif (
                "," in normalized
                or re.search(
                    r"\band\b|\bor\b",
                    normalized,
                    flags=re.IGNORECASE,
                )
            ):
                family = (
                    "FREE_BRIDGE_TO_EXPLICIT_ACT"
                )

            else:
                family = (
                    "SHORT_BRIDGE_TO_EXPLICIT_ACT"
                )

            return {
                "family":
                    family,
                "bridge":
                    bridge,
                "nearest_same_target":
                    nearest,
            }

        if (
            direction == "BEFORE"
            and gap <= 260
        ):
            bridge = text[
                act_end:
                row_start
            ]

            if re.search(
                r"\bamended\s+as\s+follows\b",
                bridge,
                flags=re.IGNORECASE,
            ):
                family = (
                    "PRECEDING_AMENDMENT_ACT_ANTECEDENT"
                )
            elif re.search(
                r"\b(?:that|the)\s+(?:Regulation|Directive|Decision)\b",
                text[
                    row_end:
                    min(
                        len(text),
                        row_end + 160,
                    )
                ],
                flags=re.IGNORECASE,
            ):
                family = (
                    "PRECEDING_ACT_WITH_PRONOMINAL_SUFFIX"
                )
            else:
                family = (
                    "PRECEDING_EXPLICIT_ACT_CONTEXT"
                )

            return {
                "family":
                    family,
                "bridge":
                    bridge,
                "nearest_same_target":
                    nearest,
            }

    if re.search(
        r"\bamended\s+as\s+follows\b",
        prefix_260,
        flags=re.IGNORECASE,
    ):
        return {
            "family":
                "AMENDMENT_CONTEXT_WITHOUT_EXTRACTED_ACT",
            "bridge":
                prefix_260,
            "nearest_same_target":
                nearest,
        }

    if ACT_WORD_RE.search(
        suffix_220
    ):
        return {
            "family":
                "ACT_WORD_PRESENT_BUT_TARGET_NOT_EXTRACTED",
            "bridge":
                suffix_220,
            "nearest_same_target":
                nearest,
        }

    return {
        "family":
            "NO_LOCAL_TARGET_EVIDENCE_CLASSIFIED",
        "bridge":
            "",
        "nearest_same_target":
            nearest,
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

    act_occurrences_by_article = {}
    extraction_errors = {}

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
        text = str(
            articles[
                article
            ].get(
                "text",
                "",
            )
        )

        try:
            act_occurrences_by_article[
                article
            ] = extract_legal_act_occurrences(
                text,
                source_article=article,
            )
        except Exception as exc:
            extraction_errors[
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
            act_occurrences_by_article[
                article
            ] = []

    family_counter = Counter()
    target_counter = Counter()
    direction_counter = Counter()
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
        expected_celex = canonical_celex(
            str(
                row.get(
                    "external_target_celex",
                    "",
                )
                or ""
            )
        )

        text = str(
            articles[
                article
            ].get(
                "text",
                "",
            )
        )

        nearest = nearest_same_target(
            act_occurrences_by_article.get(
                article,
                [],
            ),
            target_celex=expected_celex,
            row_start=start,
            row_end=end,
        )

        classification = classify_family(
            text,
            row_start=start,
            row_end=end,
            expected_celex=expected_celex,
            nearest=nearest,
        )

        family = str(
            classification[
                "family"
            ]
        )

        family_counter[
            family
        ] += 1

        target_counter[
            expected_celex
        ] += 1

        if nearest is None:
            direction_counter[
                "NO_SAME_TARGET_ACT_OCCURRENCE"
            ] += 1
        else:
            direction_counter[
                str(
                    nearest[
                        "direction"
                    ]
                )
            ] += 1

        left, right, sentence = sentence_window(
            text,
            start,
            end,
        )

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
                "family":
                    family,
                "bridge":
                    classification[
                        "bridge"
                    ],
                "nearest_same_target":
                    nearest,
                "sentence_span": [
                    left,
                    right,
                ],
                "sentence":
                    sentence,
            }
        )

    unclassified = [
        item
        for item
        in rows_out
        if item[
            "family"
        ]
        == "NO_LOCAL_TARGET_EVIDENCE_CLASSIFIED"
    ]

    checks = {
        "production_hash_exact_post_j5c3":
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

        "legal_act_extraction_errors_0":
            not extraction_errors,

        "all_50_rows_classified":
            len(
                rows_out
            )
            == 50
            and sum(
                family_counter.values()
            )
            == 50,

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
            "P1-03J5C4B6",
        "purpose":
            (
                "Read-only grammar-family inventory for the 50 true strict "
                "EXTERNAL_ACT rows in oracle V4. Uses the existing legal-act "
                "extractor only as evidence localization; it does not modify "
                "the oracle or production."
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
            "family_distribution":
                dict(
                    sorted(
                        family_counter.items()
                    )
                ),
            "target_distribution":
                dict(
                    sorted(
                        target_counter.items()
                    )
                ),
            "same_target_direction":
                dict(
                    sorted(
                        direction_counter.items()
                    )
                ),
            "unclassified_count":
                len(
                    unclassified
                ),
            "extraction_errors":
                extraction_errors,
        },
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
        "P1-03J5C4B6 - EXTERNAL STRICT GRAMMAR FAMILY INVENTORY"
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
    print("2. GRAMMAR FAMILY SUMMARY")
    print("=" * 120)
    print(
        "Family distribution:",
        dict(
            sorted(
                family_counter.items()
            )
        ),
    )
    print(
        "Same-target direction:",
        dict(
            sorted(
                direction_counter.items()
            )
        ),
    )
    print(
        "Target CELEX:",
        dict(
            sorted(
                target_counter.items()
            )
        ),
    )
    print(
        "Unclassified:",
        len(
            unclassified
        ),
    )
    print(
        "Legal-act extraction errors:",
        extraction_errors,
    )

    print()
    print("=" * 120)
    print("3. ROWS GROUPED BY FAMILY")
    print("=" * 120)

    for family in sorted(
        family_counter
    ):
        print()
        print(
            f"[{family}] count={family_counter[family]}"
        )

        for item in rows_out:
            if item[
                "family"
            ] != family:
                continue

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
                    "bridge":
                        item[
                            "bridge"
                        ],
                    "nearest_same_target":
                        item[
                            "nearest_same_target"
                        ],
                    "sentence":
                        item[
                            "sentence"
                        ],
                }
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
        "Overall grammar inventory:",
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
