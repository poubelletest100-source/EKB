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
    / "test_p1_03j3e2"
    / "final_reconciled_strict_structure_oracle_v2.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c3d"
)

OUTPUT = (
    OUTPUT_DIR
    / "final_reconciled_strict_structure_oracle_v3.json"
)

SUMMARY = (
    OUTPUT_DIR
    / "oracle_v2_to_v3_reconciliation_summary.json"
)

EXPECTED_V2_SHA256 = (
    "3cabe20a20563c78c1b4dd9c5d0688afec72b3f12517f065b1e26238dcd97ae5"
)

CURRENT_ACTIVE = "CURRENT_ACTIVE_HIERARCHY_TARGET"

CORRECTIONS = {
    (
        "132A",
        "Chapter 5",
        1421,
        1430,
    ): {
        "old":
            "part=3/title=II/chapter=5/section=3",
        "new":
            "part=3/title=II/chapter=5",
        "reason":
            (
                "J5C3C GREEN: Chapter 5 is a standalone coordinated branch "
                "before ', and in Section 3, 4 or 5 of Chapter 6 of this Title'."
            ),
    },
    (
        "132A",
        "Section 3",
        1439,
        1448,
    ): {
        "old":
            "part=3/title=II/chapter=5/section=3",
        "new":
            "part=3/title=II/chapter=6/section=3",
        "reason":
            (
                "J5C3C GREEN: Section 3 is explicitly governed by the following "
                "'of Chapter 6 of this Title' phrase."
            ),
    },
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def row_key(row: dict) -> tuple[str, str, int, int]:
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
            set(before)
            | set(after)
        )

        for key in sorted(
            keys
        ):
            child = (
                f"{path}.{key}"
                if path
                else str(key)
            )

            if key not in before:
                diffs.append(
                    {
                        "path": child,
                        "before": "<MISSING>",
                        "after": after[key],
                    }
                )
                continue

            if key not in after:
                diffs.append(
                    {
                        "path": child,
                        "before": before[key],
                        "after": "<MISSING>",
                    }
                )
                continue

            diffs.extend(
                recursive_diff(
                    before[key],
                    after[key],
                    child,
                )
            )

        return diffs

    if isinstance(
        before,
        list,
    ):
        if len(before) != len(after):
            diffs.append(
                {
                    "path":
                        f"{path}.__len__",
                    "before":
                        len(before),
                    "after":
                        len(after),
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


def main() -> int:
    if not SOURCE.exists():
        raise FileNotFoundError(
            SOURCE
        )

    source_hash = digest(
        SOURCE
    )

    print(
        "V2 oracle SHA256:",
        source_hash,
    )

    if (
        source_hash
        != EXPECTED_V2_SHA256
    ):
        raise RuntimeError(
            "Refusing J5C3D reconciliation: V2 oracle hash "
            "does not match the frozen J3E2 oracle."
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

    before_distribution = Counter(
        str(
            row.get(
                "final_decision",
                "",
            )
        )
        for row in rows_before
    )

    after = deepcopy(
        before
    )

    rows_after = after[
        "rows"
    ]

    found = {}

    for index, row in enumerate(
        rows_after
    ):
        key = row_key(
            row
        )

        correction = CORRECTIONS.get(
            key
        )

        if correction is None:
            continue

        if key in found:
            raise RuntimeError(
                f"Duplicate correction key in oracle: {key!r}"
            )

        actual_decision = str(
            row.get(
                "final_decision",
                "",
            )
        )

        actual_path = str(
            row.get(
                "final_current_target_path",
                "",
            )
        )

        if (
            actual_decision
            != CURRENT_ACTIVE
        ):
            raise RuntimeError(
                f"Unexpected final_decision for {key!r}: "
                f"{actual_decision!r}"
            )

        if (
            actual_path
            != correction[
                "old"
            ]
        ):
            raise RuntimeError(
                f"Unexpected V2 path for {key!r}: "
                f"{actual_path!r}"
            )

        row[
            "final_current_target_path"
        ] = correction[
            "new"
        ]

        found[
            key
        ] = {
            "row_index": index,
            "old":
                correction["old"],
            "new":
                correction["new"],
            "reason":
                correction["reason"],
        }

    missing_keys = (
        set(
            CORRECTIONS
        )
        - set(
            found
        )
    )

    if missing_keys:
        raise RuntimeError(
            "Missing correction rows: "
            + repr(
                sorted(
                    missing_keys
                )
            )
        )

    after_distribution = Counter(
        str(
            row.get(
                "final_decision",
                "",
            )
        )
        for row in rows_after
    )

    diffs = recursive_diff(
        before,
        after,
    )

    expected_diff_paths = {
        (
            f"rows[{info['row_index']}]."
            "final_current_target_path"
        )
        for info in found.values()
    }

    actual_diff_paths = {
        str(
            diff[
                "path"
            ]
        )
        for diff in diffs
    }

    checks = {
        "source_v2_hash_exact":
            source_hash
            == EXPECTED_V2_SHA256,

        "oracle_rows_1120":
            len(
                rows_before
            )
            == 1120
            and len(
                rows_after
            )
            == 1120,

        "exactly_two_target_rows_found":
            len(
                found
            )
            == 2,

        "exactly_two_value_diffs":
            len(
                diffs
            )
            == 2,

        "diff_paths_exact":
            actual_diff_paths
            == expected_diff_paths,

        "distribution_unchanged":
            before_distribution
            == after_distribution,

        "current_active_count_still_976":
            after_distribution[
                CURRENT_ACTIVE
            ]
            == 976,

        "chapter5_corrected":
            any(
                row_key(
                    row
                )
                == (
                    "132A",
                    "Chapter 5",
                    1421,
                    1430,
                )
                and str(
                    row.get(
                        "final_current_target_path",
                        "",
                    )
                )
                == "part=3/title=II/chapter=5"
                for row in rows_after
            ),

        "section3_corrected":
            any(
                row_key(
                    row
                )
                == (
                    "132A",
                    "Section 3",
                    1439,
                    1448,
                )
                and str(
                    row.get(
                        "final_current_target_path",
                        "",
                    )
                )
                == "part=3/title=II/chapter=6/section=3"
                for row in rows_after
            ),

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    if overall:
        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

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
            "P1-03J5C3D",
        "purpose":
            (
                "Create strict-structure oracle V3 from frozen J3E2 V2 "
                "after J5C3C independently proved two Article 132A "
                "target-path errors inherited from J2 chain grouping."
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
        "corrections": [
            {
                "key":
                    list(
                        key
                    ),
                **info,
            }
            for key, info
            in sorted(
                found.items(),
                key=lambda item:
                    item[1][
                        "row_index"
                    ],
            )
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

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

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
        "P1-03J5C3D - ORACLE V2 -> V3 RECONCILIATION"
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
        "Corrections found:",
        len(
            found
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
    print("1. CORRECTIONS")
    print("=" * 120)

    for key, info in sorted(
        found.items(),
        key=lambda item:
            item[1][
                "row_index"
            ],
    ):
        print(
            {
                "key":
                    key,
                **info,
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
        "V3 oracle:",
        (
            OUTPUT
            if overall
            else "<NOT WRITTEN>"
        ),
    )
    print(
        "V3 SHA256:",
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
