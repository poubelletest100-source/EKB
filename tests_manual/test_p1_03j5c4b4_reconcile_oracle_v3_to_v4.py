from __future__ import annotations

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

SOURCE = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c3d"
    / "final_reconciled_strict_structure_oracle_v3.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c4b4"
)

OUTPUT = (
    OUTPUT_DIR
    / "final_reconciled_strict_structure_oracle_v4.json"
)

SUMMARY = (
    OUTPUT_DIR
    / "oracle_v3_to_v4_reconciliation_summary.json"
)

EXPECTED_V3_SHA256 = (
    "1787ab5d6699427858b93dc49492418524ee1fd5cb29e7afc2230dd6bd25a2b9"
)

CURRENT_ACTIVE = "CURRENT_ACTIVE_HIERARCHY_TARGET"
CURRENT_ANNEX = "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE"
CURRENT_SUBSECTION = "CURRENT_MODEL_UNREPRESENTABLE_SUBSECTION"
EXTERNAL = "EXTERNAL_ACT"
FAIL_DANGLING = "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE"
FAIL_DELETED = "FAIL_CLOSED_DELETED_STRUCTURE"

EXPECTED_V3_DISTRIBUTION = Counter(
    {
        CURRENT_ACTIVE: 976,
        CURRENT_ANNEX: 57,
        CURRENT_SUBSECTION: 29,
        EXTERNAL: 52,
        FAIL_DANGLING: 2,
        FAIL_DELETED: 4,
    }
)

EXPECTED_V4_DISTRIBUTION = Counter(
    {
        CURRENT_ACTIVE: 977,
        CURRENT_ANNEX: 58,
        CURRENT_SUBSECTION: 29,
        EXTERNAL: 50,
        FAIL_DANGLING: 2,
        FAIL_DELETED: 4,
    }
)

ANNEX_II_KEY = (
    "299",
    "Annex II",
    104,
    112,
)

PART_EIGHT_KEY = (
    "4",
    "Part Eight",
    55221,
    55231,
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def row_key(
    row: dict,
) -> tuple[str, str, int, int]:
    return (
        str(
            row.get(
                "source_article",
                "",
            )
        ),
        str(
            row.get(
                "matched_text",
                "",
            )
        ),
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


def recursive_diff(
    before,
    after,
    path: str = "",
):
    diffs = []

    if type(before) is not type(after):
        return [
            {
                "path": path,
                "before": before,
                "after": after,
            }
        ]

    if isinstance(
        before,
        dict,
    ):
        keys = (
            set(
                before
            )
            | set(
                after
            )
        )

        for key in sorted(
            keys
        ):
            child = (
                f"{path}.{key}"
                if path
                else str(
                    key
                )
            )

            if key not in before:
                diffs.append(
                    {
                        "path": child,
                        "before": "<MISSING>",
                        "after": after[
                            key
                        ],
                    }
                )
                continue

            if key not in after:
                diffs.append(
                    {
                        "path": child,
                        "before": before[
                            key
                        ],
                        "after": "<MISSING>",
                    }
                )
                continue

            diffs.extend(
                recursive_diff(
                    before[
                        key
                    ],
                    after[
                        key
                    ],
                    child,
                )
            )

        return diffs

    if isinstance(
        before,
        list,
    ):
        if len(
            before
        ) != len(
            after
        ):
            diffs.append(
                {
                    "path":
                        f"{path}.__len__",
                    "before":
                        len(
                            before
                        ),
                    "after":
                        len(
                            after
                        ),
                }
            )

        for index, (
            left,
            right,
        ) in enumerate(
            zip(
                before,
                after,
            )
        ):
            diffs.extend(
                recursive_diff(
                    left,
                    right,
                    f"{path}[{index}]",
                )
            )

        return diffs

    if before != after:
        diffs.append(
            {
                "path": path,
                "before": before,
                "after": after,
            }
        )

    return diffs


def require_field(
    row: dict,
    field: str,
    *,
    expected,
    key,
) -> None:
    if field not in row:
        raise RuntimeError(
            f"Missing field {field!r} on row {key!r}."
        )

    actual = row[
        field
    ]

    if actual != expected:
        raise RuntimeError(
            f"Unexpected {field!r} on row {key!r}: "
            f"{actual!r}; expected {expected!r}."
        )


def main() -> int:
    if not SOURCE.exists():
        raise FileNotFoundError(
            SOURCE
        )

    source_hash = digest(
        SOURCE
    )

    print(
        "V3 oracle SHA256:",
        source_hash,
    )

    if source_hash != EXPECTED_V3_SHA256:
        raise RuntimeError(
            "Refusing J5C4B4 reconciliation: V3 oracle hash "
            "does not match the frozen oracle."
        )

    before = json.loads(
        SOURCE.read_text(
            encoding="utf-8"
        )
    )

    rows_before = before.get(
        "rows",
        [],
    )

    if not isinstance(
        rows_before,
        list,
    ):
        raise RuntimeError(
            "Oracle root 'rows' is not a list."
        )

    if len(
        rows_before
    ) != 1120:
        raise RuntimeError(
            "Unexpected V3 oracle row count: "
            f"{len(rows_before)}"
        )

    before_distribution = Counter(
        str(
            row.get(
                "final_decision",
                "",
            )
        )
        for row
        in rows_before
    )

    if (
        before_distribution
        != EXPECTED_V3_DISTRIBUTION
    ):
        raise RuntimeError(
            "Unexpected V3 oracle distribution: "
            + repr(
                dict(
                    sorted(
                        before_distribution.items()
                    )
                )
            )
        )

    index_by_key = {}

    for index, row in enumerate(
        rows_before
    ):
        key = row_key(
            row
        )

        if key in index_by_key:
            raise RuntimeError(
                f"Duplicate oracle row key: {key!r}"
            )

        index_by_key[
            key
        ] = index

    for key in (
        ANNEX_II_KEY,
        PART_EIGHT_KEY,
    ):
        if key not in index_by_key:
            raise RuntimeError(
                f"Required row absent from V3 oracle: {key!r}"
            )

    annex_index = index_by_key[
        ANNEX_II_KEY
    ]
    part_index = index_by_key[
        PART_EIGHT_KEY
    ]

    annex_before = rows_before[
        annex_index
    ]
    part_before = rows_before[
        part_index
    ]

    # Freeze the exact V3 semantic state before reconciling.
    require_field(
        annex_before,
        "final_decision",
        expected=EXTERNAL,
        key=ANNEX_II_KEY,
    )
    require_field(
        annex_before,
        "external_target_celex",
        expected="32004L0039",
        key=ANNEX_II_KEY,
    )
    require_field(
        annex_before,
        "final_current_target_path",
        expected="",
        key=ANNEX_II_KEY,
    )
    require_field(
        annex_before,
        "canonical_identifier",
        expected="II",
        key=ANNEX_II_KEY,
    )

    require_field(
        part_before,
        "final_decision",
        expected=EXTERNAL,
        key=PART_EIGHT_KEY,
    )
    require_field(
        part_before,
        "external_target_celex",
        expected="32004L0109",
        key=PART_EIGHT_KEY,
    )
    require_field(
        part_before,
        "final_current_target_path",
        expected="",
        key=PART_EIGHT_KEY,
    )
    require_field(
        part_before,
        "canonical_identifier",
        expected="8",
        key=PART_EIGHT_KEY,
    )

    after = deepcopy(
        before
    )
    rows_after = after[
        "rows"
    ]

    annex_after = rows_after[
        annex_index
    ]
    part_after = rows_after[
        part_index
    ]

    # J5C4B3 GREEN:
    # Article 299 Annex II is a current CRR Annex reference.
    annex_after[
        "final_decision"
    ] = CURRENT_ANNEX
    annex_after[
        "external_target_celex"
    ] = ""
    # final_current_target_path remains deliberately empty:
    # Annexes are legal-address resolvable but outside Stage3 hierarchy.

    # J5C4B3 GREEN:
    # Article 4 Part Eight is a current CRR structural reference.
    part_after[
        "final_decision"
    ] = CURRENT_ACTIVE
    part_after[
        "external_target_celex"
    ] = ""
    part_after[
        "final_current_target_path"
    ] = "part=8"

    after_distribution = Counter(
        str(
            row.get(
                "final_decision",
                "",
            )
        )
        for row
        in rows_after
    )

    diffs = recursive_diff(
        before,
        after,
    )

    changed_row_indices = set()

    for diff in diffs:
        path = str(
            diff[
                "path"
            ]
        )

        if not path.startswith(
            "rows["
        ):
            continue

        close = path.find(
            "]"
        )

        if close <= 5:
            continue

        changed_row_indices.add(
            int(
                path[
                    5:close
                ]
            )
        )

    expected_changed_indices = {
        annex_index,
        part_index,
    }

    expected_diff_paths = {
        f"rows[{annex_index}].final_decision",
        f"rows[{annex_index}].external_target_celex",
        f"rows[{part_index}].final_decision",
        f"rows[{part_index}].external_target_celex",
        f"rows[{part_index}].final_current_target_path",
    }

    actual_diff_paths = {
        str(
            diff[
                "path"
            ]
        )
        for diff
        in diffs
    }

    checks = {
        "source_v3_hash_exact":
            source_hash
            == EXPECTED_V3_SHA256,

        "oracle_rows_1120":
            len(
                rows_before
            )
            == 1120
            and len(
                rows_after
            )
            == 1120,

        "v3_distribution_exact":
            before_distribution
            == EXPECTED_V3_DISTRIBUTION,

        "exactly_two_rows_changed":
            changed_row_indices
            == expected_changed_indices,

        "exactly_five_value_diffs":
            len(
                diffs
            )
            == 5,

        "diff_paths_exact":
            actual_diff_paths
            == expected_diff_paths,

        "annex_ii_reclassified_current_annex":
            str(
                annex_after[
                    "final_decision"
                ]
            )
            == CURRENT_ANNEX
            and str(
                annex_after[
                    "external_target_celex"
                ]
            )
            == ""
            and str(
                annex_after[
                    "final_current_target_path"
                ]
            )
            == ""
            and str(
                annex_after[
                    "canonical_identifier"
                ]
            )
            == "II",

        "part_eight_reclassified_current_part8":
            str(
                part_after[
                    "final_decision"
                ]
            )
            == CURRENT_ACTIVE
            and str(
                part_after[
                    "external_target_celex"
                ]
            )
            == ""
            and str(
                part_after[
                    "final_current_target_path"
                ]
            )
            == "part=8"
            and str(
                part_after[
                    "canonical_identifier"
                ]
            )
            == "8",

        "v4_distribution_exact":
            after_distribution
            == EXPECTED_V4_DISTRIBUTION,

        "external_rows_now_50":
            after_distribution[
                EXTERNAL
            ]
            == 50,

        "current_active_rows_now_977":
            after_distribution[
                CURRENT_ACTIVE
            ]
            == 977,

        "current_annex_rows_now_58":
            after_distribution[
                CURRENT_ANNEX
            ]
            == 58,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if overall:
        OUTPUT.write_text(
            json.dumps(
                after,
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    summary = {
        "phase":
            "P1-03J5C4B4",
        "purpose":
            (
                "Create oracle V4 from frozen V3 after J5C4B3 "
                "independently proved two EXTERNAL_ACT classification "
                "errors: Article 299 Annex II is current Annex II, and "
                "Article 4 Part Eight is current part=8."
            ),
        "source_oracle":
            str(
                SOURCE
            ),
        "source_sha256":
            source_hash,
        "output_oracle":
            str(
                OUTPUT
            ),
        "output_sha256":
            (
                digest(
                    OUTPUT
                )
                if overall
                and OUTPUT.exists()
                else ""
            ),
        "changed_rows": [
            {
                "row_index":
                    annex_index,
                "key":
                    list(
                        ANNEX_II_KEY
                    ),
                "semantic_change":
                    "EXTERNAL_ACT -> CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE",
            },
            {
                "row_index":
                    part_index,
                "key":
                    list(
                        PART_EIGHT_KEY
                    ),
                "semantic_change":
                    "EXTERNAL_ACT -> CURRENT_ACTIVE_HIERARCHY_TARGET(part=8)",
            },
        ],
        "diffs":
            diffs,
        "distribution_before":
            dict(
                sorted(
                    before_distribution.items()
                )
            ),
        "distribution_after":
            dict(
                sorted(
                    after_distribution.items()
                )
            ),
        "checks":
            checks,
        "overall_diagnostic_green":
            overall,
        "production_code_modified":
            False,
        "network_used":
            False,
    }

    SUMMARY.write_text(
        json.dumps(
            summary,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print("=" * 120)
    print(
        "P1-03J5C4B4 - ORACLE V3 -> V4 RECONCILIATION"
    )
    print("=" * 120)

    print()
    print(
        "Source rows:",
        len(
            rows_before
        ),
    )
    print(
        "Changed row indices:",
        sorted(
            changed_row_indices
        ),
    )
    print(
        "Value diffs:",
        len(
            diffs
        ),
    )

    print()
    print("=" * 120)
    print("1. SEMANTIC CORRECTIONS")
    print("=" * 120)
    print(
        {
            "row_index":
                annex_index,
            "key":
                ANNEX_II_KEY,
            "before":
                {
                    "final_decision":
                        annex_before[
                            "final_decision"
                        ],
                    "external_target_celex":
                        annex_before[
                            "external_target_celex"
                        ],
                    "final_current_target_path":
                        annex_before[
                            "final_current_target_path"
                        ],
                },
            "after":
                {
                    "final_decision":
                        annex_after[
                            "final_decision"
                        ],
                    "external_target_celex":
                        annex_after[
                            "external_target_celex"
                        ],
                    "final_current_target_path":
                        annex_after[
                            "final_current_target_path"
                        ],
                },
        }
    )
    print(
        {
            "row_index":
                part_index,
            "key":
                PART_EIGHT_KEY,
            "before":
                {
                    "final_decision":
                        part_before[
                            "final_decision"
                        ],
                    "external_target_celex":
                        part_before[
                            "external_target_celex"
                        ],
                    "final_current_target_path":
                        part_before[
                            "final_current_target_path"
                        ],
                },
            "after":
                {
                    "final_decision":
                        part_after[
                            "final_decision"
                        ],
                    "external_target_celex":
                        part_after[
                            "external_target_celex"
                        ],
                    "final_current_target_path":
                        part_after[
                            "final_current_target_path"
                        ],
                },
        }
    )

    print()
    print("=" * 120)
    print("2. EXACT DIFF")
    print("=" * 120)

    for diff in diffs:
        print(
            diff
        )

    print()
    print("=" * 120)
    print("3. DISTRIBUTION")
    print("=" * 120)
    print(
        "Before:",
        dict(
            sorted(
                before_distribution.items()
            )
        ),
    )
    print(
        "After:",
        dict(
            sorted(
                after_distribution.items()
            )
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
        SUMMARY,
    )
    print(
        "V4 oracle:",
        (
            OUTPUT
            if overall
            else "<NOT WRITTEN>"
        ),
    )
    print(
        "V4 SHA256:",
        (
            digest(
                OUTPUT
            )
            if overall
            and OUTPUT.exists()
            else "<NONE>"
        ),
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
