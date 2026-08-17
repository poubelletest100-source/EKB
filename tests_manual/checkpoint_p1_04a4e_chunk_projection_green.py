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
    / "p1_04a4e_chunk_projection_green_20260816"
)

EXPECTED = {
    "modules/chunking.py":
        "c5a6abcbe5cded117802160defa67a016d9407f8b6ecd63240793222d0d2ff5b",
    "modules/chunking.py.bak_p1_04a4d":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "tests_manual/test_p1_04a4e_chunk_legal_address_integration_green_gate.py":
        "718ca34471c10ac4281037fbece544e997ebe9395ed7c432a95c7832a7c1973d",
}

MANDATORY = [
    Path("modules/chunking.py"),
    Path("modules/chunking.py.bak_p1_04a4d"),
    Path("modules/legal_addresses.py"),
    Path("modules/xml_parser.py"),
    Path("config.py"),
    Path("tests_manual/apply_p1_04a4d_chunk_legal_address_integration.py"),
    Path("apply_p1_04a4d_output.txt"),
    Path("tests_manual/test_p1_04a4e_chunk_legal_address_integration_green_gate.py"),
    Path("test_p1_04a4e_output.txt"),
    Path("tests_manual/test_p1_04a4e/chunk_legal_address_integration_green_gate.json"),
]

OPTIONAL = [
    Path("tests_manual/test_p1_04a4d_chunk_legal_address_integration_contract_red.py"),
    Path("test_p1_04a4d_output.txt"),
    Path("tests_manual/test_p1_04a4d/chunk_legal_address_integration_contract_red.json"),
    Path("tests_manual/test_p1_04a4c2_unique_owner_tie_break_inventory.py"),
    Path("test_p1_04a4c2_output.txt"),
    Path("tests_manual/test_p1_04a4c2/unique_owner_tie_break_inventory.json"),
    Path("tests_manual/test_p1_04a4c_unique_chunk_owner_strategy_inventory.py"),
    Path("test_p1_04a4c_output.txt"),
    Path("tests_manual/test_p1_04a4c/unique_chunk_owner_strategy_inventory.json"),
    Path("tests_manual/test_p1_04a4b_legal_address_chunk_projection_inventory.py"),
    Path("test_p1_04a4b_output.txt"),
    Path("tests_manual/test_p1_04a4b/legal_address_chunk_projection_inventory.json"),
    Path("tests_manual/test_p1_04a4a_legal_address_projection_api_anatomy.py"),
    Path("test_p1_04a4a_output.txt"),
    Path("tests_manual/test_p1_04a4a/legal_address_projection_api_anatomy.json"),
    Path("tests_manual/test_p1_04a3f_v4_p1_03g4_chunk_delta_causality.py"),
    Path("test_p1_04a3f_v4_output.txt"),
    Path("tests_manual/test_p1_04a3f/p1_03g4_chunk_delta_causality.json"),
    Path("tests_manual/test_p1_03j6_global_transition_non_regression_gate.py"),
    Path("tests_manual/test_p1_03j7_final_closure_gate.py"),
    Path("tests_manual/test_p1_03j5b_strict_structure_context_api_contract_red.py"),
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def copy_file(relative: Path) -> dict:
    source = ROOT / relative

    if not source.is_file():
        return {
            "path": relative.as_posix(),
            "present": False,
            "copied": False,
        }

    destination = CHECKPOINT / relative
    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copy2(
        source,
        destination,
    )

    source_sha = digest(source)
    copied_sha = digest(destination)

    if source_sha != copied_sha:
        raise RuntimeError(
            f"Copy SHA mismatch: {relative}"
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
    print("P1-04A4E - CHUNK PROJECTION GREEN CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists; refusing overwrite: {CHECKPOINT}"
        )

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    for relative, expected in EXPECTED.items():
        path = ROOT / relative

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        okay = actual == expected

        print(
            relative,
            "=>",
            "PASS" if okay else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not okay:
            raise RuntimeError(
                f"Frozen hash mismatch: {relative}"
            )

    missing_mandatory = [
        relative.as_posix()
        for relative in MANDATORY
        if not (ROOT / relative).is_file()
    ]

    if missing_mandatory:
        raise FileNotFoundError(
            "Mandatory checkpoint inputs missing: "
            + ", ".join(missing_mandatory)
        )

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    try:
        copied = []

        print()
        print("=" * 120)
        print("2. COPY SNAPSHOT")
        print("=" * 120)

        for relative in MANDATORY:
            row = copy_file(relative)
            copied.append(row)
            print("MANDATORY", row)

        for relative in OPTIONAL:
            row = copy_file(relative)
            copied.append(row)
            print("OPTIONAL", row)

        present = [
            row
            for row in copied
            if row.get("copied")
        ]

        missing_optional = [
            row["path"]
            for row in copied[len(MANDATORY):]
            if not row.get("present")
        ]

        manifest = {
            "checkpoint":
                CHECKPOINT.name,
            "created_utc":
                datetime.now(timezone.utc).isoformat(),
            "purpose":
                (
                    "Immutable GREEN checkpoint after P1-04A4E validated "
                    "chunk_document legal-address projection and before any "
                    "runtime wiring changes in chunking.run()."
                ),
            "state": {
                "p1_03":
                    "FINAL GREEN FROZEN",
                "chunking_sha256":
                    EXPECTED["modules/chunking.py"],
                "chunking_pre_patch_backup_sha256":
                    EXPECTED["modules/chunking.py.bak_p1_04a4d"],
                "documents":
                    738,
                "active_articles":
                    737,
                "chunks":
                    3012,
                "contextual_occurrences":
                    6117,
                "status_distribution": {
                    "RESOLVED":
                        5572,
                    "EXTERNAL_ACT":
                        526,
                    "UNRESOLVED":
                        19,
                },
                "projection_contract": {
                    "attached_occurrences":
                        6117,
                    "unique_owner_failures":
                        0,
                    "chunk_text_mismatches":
                        0,
                    "source_span_failures":
                        0,
                    "local_span_failures":
                        0,
                    "semantic_payload_failures":
                        0,
                },
                "owner_rule":
                    (
                        "maximize edge_margin, then total_context, "
                        "then lower chunk_index as deterministic final fallback"
                    ),
                "a4e":
                    "GREEN",
                "runtime_wiring":
                    "NOT YET VALIDATED",
            },
            "frozen_hashes":
                EXPECTED,
            "mandatory_inputs":
                [path.as_posix() for path in MANDATORY],
            "optional_inputs":
                [path.as_posix() for path in OPTIONAL],
            "copied_files":
                present,
            "missing_optional_files":
                missing_optional,
            "next_authorized_activity":
                (
                    "Read-only runtime wiring anatomy first; no further "
                    "production modification until that evidence is reviewed."
                ),
            "network_used":
                False,
        }

        manifest_path = CHECKPOINT / "MANIFEST.json"
        manifest_path.write_text(
            json.dumps(
                manifest,
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        checksum_rows = []

        for path in sorted(CHECKPOINT.rglob("*")):
            if not path.is_file():
                continue

            if path.name == "SHA256SUMS.txt":
                continue

            relative = path.relative_to(CHECKPOINT)
            checksum_rows.append(
                f"{digest(path)}  {relative.as_posix()}"
            )

        sums_path = CHECKPOINT / "SHA256SUMS.txt"
        sums_path.write_text(
            "\n".join(checksum_rows)
            + "\n",
            encoding="utf-8",
        )

        verification_failures = []

        for row in checksum_rows:
            expected_sha, relative = row.split("  ", 1)
            actual_sha = digest(CHECKPOINT / relative)

            if expected_sha != actual_sha:
                verification_failures.append(relative)

        checks = {
            "all_frozen_hashes_exact":
                all(
                    digest(ROOT / relative) == expected
                    for relative, expected in EXPECTED.items()
                ),
            "mandatory_inputs_copied":
                all(
                    (CHECKPOINT / relative).is_file()
                    for relative in MANDATORY
                ),
            "manifest_present":
                manifest_path.is_file(),
            "sha256sums_present":
                sums_path.is_file(),
            "checksum_verification_failures_0":
                not verification_failures,
            "network_not_used":
                True,
        }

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
            len(present),
        )
        print(
            "Missing optional file count:",
            len(missing_optional),
        )

        if missing_optional:
            for item in missing_optional:
                print(
                    "  MISSING OPTIONAL:",
                    item,
                )

        print(
            "MANIFEST.json SHA256:",
            digest(manifest_path),
        )
        print(
            "SHA256SUMS.txt SHA256:",
            digest(sums_path),
        )
        print(
            "Checksum verification failures:",
            len(verification_failures),
        )

        print()
        print("=" * 120)
        print("4. ASSERTIONS")
        print("=" * 120)

        for name, passed in checks.items():
            print(
                f"{name} => "
                + ("PASS" if passed else "FAIL")
            )

        overall = all(checks.values())

        print()
        print("=" * 120)
        print("5. RESULT")
        print("=" * 120)
        print(
            "Overall checkpoint:",
            "GREEN" if overall else "RED",
        )
        print(
            "Runtime wiring validated:",
            False,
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
        if CHECKPOINT.exists():
            shutil.rmtree(CHECKPOINT)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
