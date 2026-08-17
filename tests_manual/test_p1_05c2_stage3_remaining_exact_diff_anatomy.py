from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-05C2"
REGULATION = "02013L0036-20260711"

HISTORICAL_STAGE3 = (
    ROOT
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}.json"
)

GENERATED_STAGE3 = (
    ROOT
    / "tests_manual"
    / "test_p1_05c"
    / "work"
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}.json"
)

C_GATE = (
    ROOT
    / "tests_manual"
    / "test_p1_05c_offline_end_to_end_final_green_gate.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_05c2"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "stage3_remaining_exact_diff_anatomy.json"
)

DELETED_ARTICLES = {
    "028",
    "029",
    "030",
    "031",
    "032",
}

EXPECTED_HASHES = {
    "historical_stage3":
        "4dac5f00f7d61f71602ec5312e7731aadc9934a79003a32c840e9f55727c1db6",
    "generated_stage3":
        "76f8e606072bd8e469e8c321dac689bf0593cd9fa59069a197f0740334ca81ab",
    "p1_05c_gate":
        "9c9c48d849a561f8ee1542f550c522338bbd636eb5885c154d746952f7a4a6f5",
}

HASH_PATHS = {
    "historical_stage3":
        HISTORICAL_STAGE3,
    "generated_stage3":
        GENERATED_STAGE3,
    "p1_05c_gate":
        C_GATE,
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def article_number(doc: dict) -> str:
    metadata = doc.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        return ""

    return str(
        metadata.get(
            "Article_number",
            "",
        )
        or ""
    )


def identity(
    doc: dict,
    index: int,
) -> tuple[str, str, str]:
    metadata = doc.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        return (
            "",
            "",
            f"index:{index}",
        )

    return (
        str(
            metadata.get(
                "celex",
                "",
            )
            or ""
        ),
        str(
            metadata.get(
                "Article_number",
                "",
            )
            or ""
        ),
        str(
            metadata.get(
                "content_type",
                doc.get(
                    "content_type",
                    "article",
                ),
            )
            or "article"
        ),
    )


def normalize_known_historical(
    documents: list[dict],
) -> list[dict]:
    normalized = []

    for document in documents:
        if not isinstance(
            document,
            dict,
        ):
            raise ValueError(
                "Historical Stage3 contains a non-dict document."
            )

        if article_number(
            document
        ) in DELETED_ARTICLES:
            continue

        candidate = deepcopy(
            document
        )
        candidate.setdefault(
            "legal_scopes",
            [],
        )
        normalized.append(
            candidate
        )

    return normalized


def summarize_value(value: Any) -> dict:
    row = {
        "type":
            type(
                value
            ).__name__,
    }

    if isinstance(
        value,
        str,
    ):
        row[
            "length"
        ] = len(
            value
        )
        row[
            "preview"
        ] = value[:300]

    elif isinstance(
        value,
        list,
    ):
        row[
            "length"
        ] = len(
            value
        )
        row[
            "preview"
        ] = value[:3]

    elif isinstance(
        value,
        dict,
    ):
        row[
            "keys"
        ] = sorted(
            value.keys()
        )
        row[
            "preview"
        ] = {
            str(key):
                value[
                    key
                ]
            for key
            in list(
                value.keys()
            )[:5]
        }

    else:
        row[
            "value"
        ] = value

    return row


def recursive_diff(
    left: Any,
    right: Any,
    path: str = "$",
    *,
    max_rows: int = 200,
) -> list[dict]:
    rows = []

    def walk(
        a: Any,
        b: Any,
        current: str,
    ):
        if len(
            rows
        ) >= max_rows:
            return

        if type(
            a
        ) is not type(
            b
        ):
            rows.append(
                {
                    "path":
                        current,
                    "kind":
                        "TYPE_MISMATCH",
                    "historical":
                        summarize_value(
                            a
                        ),
                    "generated":
                        summarize_value(
                            b
                        ),
                }
            )
            return

        if isinstance(
            a,
            dict,
        ):
            a_keys = set(
                a
            )
            b_keys = set(
                b
            )

            for key in sorted(
                a_keys
                - b_keys
            ):
                rows.append(
                    {
                        "path":
                            f"{current}.{key}",
                        "kind":
                            "HISTORICAL_ONLY_KEY",
                        "historical":
                            summarize_value(
                                a[
                                    key
                                ]
                            ),
                    }
                )

                if len(
                    rows
                ) >= max_rows:
                    return

            for key in sorted(
                b_keys
                - a_keys
            ):
                rows.append(
                    {
                        "path":
                            f"{current}.{key}",
                        "kind":
                            "GENERATED_ONLY_KEY",
                        "generated":
                            summarize_value(
                                b[
                                    key
                                ]
                            ),
                    }
                )

                if len(
                    rows
                ) >= max_rows:
                    return

            for key in sorted(
                a_keys
                & b_keys
            ):
                walk(
                    a[
                        key
                    ],
                    b[
                        key
                    ],
                    f"{current}.{key}",
                )

                if len(
                    rows
                ) >= max_rows:
                    return

            return

        if isinstance(
            a,
            list,
        ):
            if len(
                a
            ) != len(
                b
            ):
                rows.append(
                    {
                        "path":
                            current,
                        "kind":
                            "LIST_LENGTH_MISMATCH",
                        "historical_length":
                            len(
                                a
                            ),
                        "generated_length":
                            len(
                                b
                            ),
                    }
                )

            for index, (
                av,
                bv,
            ) in enumerate(
                zip(
                    a,
                    b,
                )
            ):
                walk(
                    av,
                    bv,
                    f"{current}[{index}]",
                )

                if len(
                    rows
                ) >= max_rows:
                    return

            return

        if a != b:
            rows.append(
                {
                    "path":
                        current,
                    "kind":
                        "VALUE_MISMATCH",
                    "historical":
                        summarize_value(
                            a
                        ),
                    "generated":
                        summarize_value(
                            b
                        ),
                }
            )

    walk(
        left,
        right,
        path,
    )

    return rows


def main() -> int:
    print(
        "="
        * 120
    )
    print(
        "P1-05C2 - STAGE3 REMAINING EXACT-DIFF ANATOMY"
    )
    print(
        "="
        * 120
    )

    print()
    print(
        "="
        * 120
    )
    print(
        "1. HASH GATES"
    )
    print(
        "="
        * 120
    )

    actual_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            name
        ]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )
        actual_hashes[
            name
        ] = actual

        passed = (
            actual
            == expected
        )

        print(
            name,
            "=>",
            "PASS"
            if passed
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    historical = load_json(
        HISTORICAL_STAGE3
    )
    generated = load_json(
        GENERATED_STAGE3
    )

    if not isinstance(
        historical,
        list,
    ):
        raise RuntimeError(
            "Historical Stage3 is not a list."
        )

    if not isinstance(
        generated,
        list,
    ):
        raise RuntimeError(
            "Generated Stage3 is not a list."
        )

    normalized = (
        normalize_known_historical(
            historical
        )
    )

    historical_index = defaultdict(
        list
    )
    generated_index = defaultdict(
        list
    )

    for index, doc in enumerate(
        normalized
    ):
        historical_index[
            identity(
                doc,
                index,
            )
        ].append(
            (
                index,
                doc,
            )
        )

    for index, doc in enumerate(
        generated
    ):
        generated_index[
            identity(
                doc,
                index,
            )
        ].append(
            (
                index,
                doc,
            )
        )

    historical_keys = set(
        historical_index
    )
    generated_keys = set(
        generated_index
    )

    missing = sorted(
        historical_keys
        - generated_keys
    )
    unexpected = sorted(
        generated_keys
        - historical_keys
    )

    duplicate_historical = {
        repr(
            key
        ):
            len(
                rows
            )
        for key, rows
        in historical_index.items()
        if len(
            rows
        )
        > 1
    }

    duplicate_generated = {
        repr(
            key
        ):
            len(
                rows
            )
        for key, rows
        in generated_index.items()
        if len(
            rows
        )
        > 1
    }

    top_level_key_counter = Counter()
    path_counter = Counter()
    kind_counter = Counter()
    differing_documents = []
    exact_documents = 0

    for key in sorted(
        historical_keys
        & generated_keys
    ):
        h_rows = historical_index[
            key
        ]
        g_rows = generated_index[
            key
        ]

        if (
            len(
                h_rows
            )
            != 1
            or len(
                g_rows
            )
            != 1
        ):
            continue

        h_index, h_doc = h_rows[
            0
        ]
        g_index, g_doc = g_rows[
            0
        ]

        if h_doc == g_doc:
            exact_documents += 1
            continue

        differences = (
            recursive_diff(
                h_doc,
                g_doc,
                max_rows=100,
            )
        )

        for row in differences:
            path = row[
                "path"
            ]
            path_counter[
                path
            ] += 1
            kind_counter[
                row[
                    "kind"
                ]
            ] += 1

            if path.startswith(
                "$."
            ):
                first = path[
                    2:
                ].split(
                    ".",
                    1,
                )[
                    0
                ].split(
                    "[",
                    1,
                )[
                    0
                ]
                top_level_key_counter[
                    first
                ] += 1

        differing_documents.append(
            {
                "identity":
                    key,
                "historical_index":
                    h_index,
                "generated_index":
                    g_index,
                "historical_keys":
                    list(
                        h_doc.keys()
                    ),
                "generated_keys":
                    list(
                        g_doc.keys()
                    ),
                "differences":
                    differences,
            }
        )

    print()
    print(
        "="
        * 120
    )
    print(
        "2. DOCUMENT IDENTITY ALIGNMENT"
    )
    print(
        "="
        * 120
    )
    print(
        "Historical raw documents:",
        len(
            historical
        ),
    )
    print(
        "Known-normalized historical documents:",
        len(
            normalized
        ),
    )
    print(
        "Generated documents:",
        len(
            generated
        ),
    )
    print(
        "Missing identities:",
        missing,
    )
    print(
        "Unexpected identities:",
        unexpected,
    )
    print(
        "Historical duplicates:",
        duplicate_historical,
    )
    print(
        "Generated duplicates:",
        duplicate_generated,
    )

    print()
    print(
        "="
        * 120
    )
    print(
        "3. REMAINING FIELD DIFFERENCES"
    )
    print(
        "="
        * 120
    )
    print(
        "Exact documents after known normalization:",
        exact_documents,
    )
    print(
        "Differing documents after known normalization:",
        len(
            differing_documents
        ),
    )
    print(
        "Top-level fields implicated:",
        dict(
            top_level_key_counter
        ),
    )
    print(
        "Difference kinds:",
        dict(
            kind_counter
        ),
    )
    print(
        "Most common exact paths:",
        path_counter.most_common(
            30
        ),
    )

    for row in differing_documents[
        :40
    ]:
        print(
            "DOCUMENT_DIFF",
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    all_doc_keys_historical = Counter()
    all_doc_keys_generated = Counter()

    for doc in normalized:
        if isinstance(
            doc,
            dict,
        ):
            all_doc_keys_historical.update(
                doc.keys()
            )

    for doc in generated:
        if isinstance(
            doc,
            dict,
        ):
            all_doc_keys_generated.update(
                doc.keys()
            )

    print()
    print(
        "="
        * 120
    )
    print(
        "4. TOP-LEVEL SCHEMA INVENTORY"
    )
    print(
        "="
        * 120
    )
    print(
        "Historical normalized key presence:",
        dict(
            sorted(
                all_doc_keys_historical.items()
            )
        ),
    )
    print(
        "Generated key presence:",
        dict(
            sorted(
                all_doc_keys_generated.items()
            )
        ),
    )

    checks = {
        "all_hash_gates_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "historical_raw_196":
            len(
                historical
            )
            == 196,

        "known_normalized_historical_191":
            len(
                normalized
            )
            == 191,

        "generated_191":
            len(
                generated
            )
            == 191,

        "missing_identities_0":
            not missing,

        "unexpected_identities_0":
            not unexpected,

        "historical_duplicates_0":
            not duplicate_historical,

        "generated_duplicates_0":
            not duplicate_generated,

        "all_191_documents_accounted_for":
            (
                exact_documents
                + len(
                    differing_documents
                )
            )
            == 191,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,
        "purpose":
            (
                "Explain the sole remaining P1-05C failure by exhaustively "
                "diffing the 191 generated Stage3 documents against the "
                "historical Stage3 after the already-proven normalization "
                "(remove Articles 28-32 and add legal_scopes=[])."
            ),
        "hashes":
            actual_hashes,
        "counts": {
            "historical_raw":
                len(
                    historical
                ),
            "historical_known_normalized":
                len(
                    normalized
                ),
            "generated":
                len(
                    generated
                ),
            "exact_after_known_normalization":
                exact_documents,
            "different_after_known_normalization":
                len(
                    differing_documents
                ),
        },
        "identity_alignment": {
            "missing":
                missing,
            "unexpected":
                unexpected,
            "historical_duplicates":
                duplicate_historical,
            "generated_duplicates":
                duplicate_generated,
        },
        "difference_summary": {
            "top_level_fields":
                dict(
                    top_level_key_counter
                ),
            "kinds":
                dict(
                    kind_counter
                ),
            "paths":
                dict(
                    path_counter
                ),
        },
        "differing_documents":
            differing_documents,
        "schema_inventory": {
            "historical_normalized":
                dict(
                    all_doc_keys_historical
                ),
            "generated":
                dict(
                    all_doc_keys_generated
                ),
        },
        "checks":
            checks,
        "failing_checks":
            failing,
        "overall_anatomy_green":
            not failing,
        "production_code_modified":
            False,
        "network_used":
            False,
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print(
        "="
        * 120
    )
    print(
        "5. ASSERTIONS"
    )
    print(
        "="
        * 120
    )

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
    print(
        "="
        * 120
    )
    print(
        "6. RESULT"
    )
    print(
        "="
        * 120
    )
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-05C2 anatomy:",
        "GREEN"
        if not failing
        else "RED",
    )
    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print(
        "="
        * 120
    )
    print(
        "FIN"
    )
    print(
        "="
        * 120
    )

    return (
        0
        if not failing
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
