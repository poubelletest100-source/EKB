from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_04a4d_red_pre_chunking_patch_20260816"
)

EXPECTED_FROZEN = {
    "modules/chunking.py":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
}

# Core files are mandatory.  Evidence files are copied when present so this
# checkpoint remains usable even if older console-output files were not kept.
MANDATORY = [
    Path("modules/chunking.py"),
    Path("modules/legal_addresses.py"),
    Path("modules/xml_parser.py"),
    Path("config.py"),
    Path("tests_manual/test_p1_04a4d_chunk_legal_address_integration_contract_red.py"),
]

OPTIONAL = [
    # Provenance / causal closure.
    Path("tests_manual/test_p1_04a3f_v4_p1_03g4_chunk_delta_causality.py"),
    Path("test_p1_04a3f_v4_output.txt"),
    Path("tests_manual/test_p1_04a3f/p1_03g4_chunk_delta_causality.json"),

    # Projection API anatomy.
    Path("tests_manual/test_p1_04a4a_legal_address_projection_api_anatomy.py"),
    Path("test_p1_04a4a_output.txt"),
    Path("tests_manual/test_p1_04a4a/legal_address_projection_api_anatomy.json"),

    # Projection geometry inventory.
    Path("tests_manual/test_p1_04a4b_legal_address_chunk_projection_inventory.py"),
    Path("test_p1_04a4b_output.txt"),
    Path("tests_manual/test_p1_04a4b/legal_address_chunk_projection_inventory.json"),

    # Unique-owner strategy.
    Path("tests_manual/test_p1_04a4c_unique_chunk_owner_strategy_inventory.py"),
    Path("test_p1_04a4c_output.txt"),
    Path("tests_manual/test_p1_04a4c/unique_chunk_owner_strategy_inventory.json"),

    # Tie-break closure.
    Path("tests_manual/test_p1_04a4c2_unique_owner_tie_break_inventory.py"),
    Path("test_p1_04a4c2_output.txt"),
    Path("tests_manual/test_p1_04a4c2/unique_owner_tie_break_inventory.json"),

    # RED contract evidence.
    Path("test_p1_04a4d_output.txt"),
    Path("tests_manual/test_p1_04a4d/chunk_legal_address_integration_contract_red.json"),

    # Frozen final P1-03 gates reused by A4.
    Path("tests_manual/test_p1_03j6_global_transition_non_regression_gate.py"),
    Path("tests_manual/test_p1_03j7_final_closure_gate.py"),
    Path("tests_manual/test_p1_03j5b_strict_structure_context_api_contract_red.py"),
]


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def copy_preserving_relative_path(
    relative: Path,
) -> dict:
    source = ROOT / relative

    if not source.exists():
        return {
            "path": relative.as_posix(),
            "present": False,
            "copied": False,
        }

    if not source.is_file():
        raise RuntimeError(
            f"Expected file, got non-file: {source}"
        )

    destination = CHECKPOINT / relative
    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copy2(
        source,
        destination,
    )

    source_sha = digest(
        source
    )
    destination_sha = digest(
        destination
    )

    if source_sha != destination_sha:
        raise RuntimeError(
            f"Copy hash mismatch: {relative}"
        )

    return {
        "path": relative.as_posix(),
        "present": True,
        "copied": True,
        "size_bytes": source.stat().st_size,
        "sha256": source_sha,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A4D - PRE-CHUNKING-PATCH CHECKPOINT"
    )
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists; refusing to overwrite: {CHECKPOINT}"
        )

    print()
    print("=" * 120)
    print("1. FROZEN PRODUCTION HASHES")
    print("=" * 120)

    for relative, expected in EXPECTED_FROZEN.items():
        path = ROOT / relative

        if not path.exists():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        okay = (
            actual
            == expected
        )

        print(
            relative,
            "=>",
            "PASS"
            if okay
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not okay:
            raise RuntimeError(
                f"Frozen production hash mismatch: {relative}"
            )

    missing_mandatory = [
        relative.as_posix()
        for relative
        in MANDATORY
        if not (
            ROOT
            / relative
        ).is_file()
    ]

    if missing_mandatory:
        raise FileNotFoundError(
            "Mandatory checkpoint inputs missing: "
            + ", ".join(
                missing_mandatory
            )
        )

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    copied = []

    try:
        print()
        print("=" * 120)
        print("2. COPY SNAPSHOT")
        print("=" * 120)

        for relative in MANDATORY:
            row = copy_preserving_relative_path(
                relative
            )
            copied.append(
                row
            )
            print(
                "MANDATORY",
                row,
            )

        for relative in OPTIONAL:
            row = copy_preserving_relative_path(
                relative
            )
            copied.append(
                row
            )
            print(
                "OPTIONAL",
                row,
            )

        present_rows = [
            row
            for row
            in copied
            if row.get(
                "copied"
            )
        ]

        absent_optional = [
            row[
                "path"
            ]
            for row
            in copied[
                len(
                    MANDATORY
                ):
            ]
            if not row.get(
                "present"
            )
        ]

        manifest = {
            "checkpoint":
                CHECKPOINT.name,
            "created_utc":
                datetime.now(
                    timezone.utc
                ).isoformat(),
            "purpose":
                (
                    "Immutable rollback checkpoint immediately after the "
                    "P1-04A4D expected RED contract and immediately before any "
                    "production modification to modules/chunking.py."
                ),
            "phase_state": {
                "p1_03":
                    "FINAL GREEN FROZEN",
                "p1_04_chunk_baseline":
                    3012,
                "p1_04_contextual_occurrences":
                    6117,
                "p1_04_projection":
                    {
                        "contained_one":
                            5958,
                        "contained_multiple":
                            159,
                        "no_full_container":
                            0,
                    },
                "owner_contract_candidate":
                    (
                        "maximize (edge_margin, total_context), then lower "
                        "chunk_index only as deterministic final fallback"
                    ),
                "a4d_contract":
                    "RED AS EXPECTED BEFORE INTEGRATION",
            },
            "frozen_production_hashes":
                EXPECTED_FROZEN,
            "mandatory_inputs":
                [
                    path.as_posix()
                    for path
                    in MANDATORY
                ],
            "optional_inputs":
                [
                    path.as_posix()
                    for path
                    in OPTIONAL
                ],
            "copied_files":
                present_rows,
            "missing_optional_files":
                absent_optional,
            "intended_next_change_scope":
                [
                    "modules/chunking.py",
                ],
            "explicitly_not_authorized_by_this_checkpoint":
                [
                    "modules/legal_addresses.py",
                    "modules/xml_parser.py",
                ],
            "network_used":
                False,
        }

        manifest_path = (
            CHECKPOINT
            / "MANIFEST.json"
        )

        manifest_path.write_text(
            json.dumps(
                manifest,
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        # SHA256SUMS covers every checkpoint file except SHA256SUMS itself.
        checksum_rows = []

        for path in sorted(
            CHECKPOINT.rglob("*")
        ):
            if not path.is_file():
                continue

            if path.name == "SHA256SUMS.txt":
                continue

            relative = path.relative_to(
                CHECKPOINT
            )

            checksum_rows.append(
                f"{digest(path)}  {relative.as_posix()}"
            )

        sums_path = (
            CHECKPOINT
            / "SHA256SUMS.txt"
        )

        sums_path.write_text(
            "\n".join(
                checksum_rows
            )
            + "\n",
            encoding="utf-8",
        )

        print()
        print("=" * 120)
        print("3. CHECKPOINT SUMMARY")
        print("=" * 120)
        print(
            "Checkpoint:",
            CHECKPOINT,
        )
        print(
            "Copied file count:",
            len(
                present_rows
            ),
        )
        print(
            "Missing optional file count:",
            len(
                absent_optional
            ),
        )

        if absent_optional:
            print(
                "Missing optional files:"
            )
            for item in absent_optional:
                print(
                    "  -",
                    item,
                )

        print(
            "MANIFEST.json SHA256:",
            digest(
                manifest_path
            ),
        )
        print(
            "SHA256SUMS.txt SHA256:",
            digest(
                sums_path
            ),
        )

        # Final verification of all checksum rows.
        verification_failures = []

        for row in checksum_rows:
            expected_sha, relative = row.split(
                "  ",
                1,
            )

            actual_sha = digest(
                CHECKPOINT
                / relative
            )

            if actual_sha != expected_sha:
                verification_failures.append(
                    relative
                )

        print(
            "Checksum verification failures:",
            len(
                verification_failures
            ),
        )

        checks = {
            "frozen_production_hashes_exact":
                all(
                    digest(
                        ROOT
                        / relative
                    )
                    == expected
                    for relative, expected
                    in EXPECTED_FROZEN.items()
                ),
            "mandatory_inputs_copied":
                all(
                    (
                        CHECKPOINT
                        / relative
                    ).is_file()
                    for relative
                    in MANDATORY
                ),
            "manifest_present":
                manifest_path.is_file(),
            "sha256sums_present":
                sums_path.is_file(),
            "checkpoint_hash_verification_clean":
                not verification_failures,
            "network_not_used":
                True,
        }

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

        overall = all(
            checks.values()
        )

        print()
        print("=" * 120)
        print("5. RESULT")
        print("=" * 120)
        print(
            "Overall checkpoint:",
            "GREEN"
            if overall
            else "RED",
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

        return 0 if overall else 1

    except Exception:
        # Avoid leaving a misleading partial checkpoint.
        if CHECKPOINT.exists():
            shutil.rmtree(
                CHECKPOINT
            )
        raise


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
