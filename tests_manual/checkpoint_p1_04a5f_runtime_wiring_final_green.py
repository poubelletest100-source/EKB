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
    / "p1_04a5f_runtime_wiring_final_green_20260816"
)

EXPECTED = {
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/chunking.py.bak_p1_04a5e_runtime_pre_wiring":
        "c5a6abcbe5cded117802160defa67a016d9407f8b6ecd63240793222d0d2ff5b",
    "modules/chunking.py.bak_p1_04a4d":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "tests_manual/test_p1_04a5f_runtime_legal_address_wiring_green_gate.py":
        "1ad0c2c48a13464ea3d01a82c407fe78849e10d41b6237cdcc48bf5e0b08efae",
    "tests_manual/apply_p1_04a5e_stage3_only_runtime_legal_address_wiring.py":
        "cda37ecea0009a08ee4f643962efd66bc9c4639fbf89d761c14fecc31f03eecb",
    "tests_manual/test_p1_04a5d2_heading_parser_portability_anatomy.py":
        "67309a899d2f1698fbd17595c1b01944a1ea69af6f6ee9925635d5b45c508c5e",
    "tests_manual/test_p1_04a5d_stage3_only_context_reconstruction_equivalence.py":
        "7f97a953a5453e9186b2501ff7583c279419f405af365155cade174a72474885",
    "tests_manual/test_p1_04a5b2_runtime_chunk_json_file_contract_clean_red.py":
        "4d8598cff9b632dd86d93503b9ce901836ea19a0a8afff12a7e5bb52b5b145b8",
    "tests_manual/test_p1_04a5b2/authoritative_stage3_fixture.json":
        "43dddcd366f15c1c9e5ab038cecbb4c43ac33b3391bf14a13e8d308d70a39c59",
}

MANDATORY = [
    Path("modules/chunking.py"),
    Path("modules/chunking.py.bak_p1_04a5e_runtime_pre_wiring"),
    Path("modules/chunking.py.bak_p1_04a4d"),
    Path("modules/legal_addresses.py"),
    Path("modules/xml_parser.py"),
    Path("config.py"),

    Path("tests_manual/test_p1_04a5f_runtime_legal_address_wiring_green_gate.py"),
    Path("test_p1_04a5f_output.txt"),
    Path("tests_manual/test_p1_04a5f/runtime_legal_address_wiring_green_gate.json"),
    Path("tests_manual/test_p1_04a5f/runtime_chunked_green.json"),

    Path("tests_manual/apply_p1_04a5e_stage3_only_runtime_legal_address_wiring.py"),
    Path("apply_p1_04a5e_output.txt"),

    Path("tests_manual/test_p1_04a5d2_heading_parser_portability_anatomy.py"),
    Path("test_p1_04a5d2_output.txt"),
    Path("tests_manual/test_p1_04a5d2/heading_parser_portability_anatomy.json"),

    Path("tests_manual/test_p1_04a5d_stage3_only_context_reconstruction_equivalence.py"),
    Path("test_p1_04a5d_output.txt"),
    Path("tests_manual/test_p1_04a5d/stage3_only_context_reconstruction_equivalence.json"),

    Path("tests_manual/test_p1_04a5c_stage3_structure_context_provenance_anatomy.py"),
    Path("test_p1_04a5c_output.txt"),
    Path("tests_manual/test_p1_04a5c/stage3_structure_context_provenance_anatomy.json"),

    Path("tests_manual/test_p1_04a5b2_runtime_chunk_json_file_contract_clean_red.py"),
    Path("test_p1_04a5b2_output.txt"),
    Path("tests_manual/test_p1_04a5b2/runtime_chunk_json_file_contract_red.json"),
    Path("tests_manual/test_p1_04a5b2/authoritative_stage3_fixture.json"),
    Path("tests_manual/test_p1_04a5b2/runtime_actual_chunked.json"),

    Path("tests_manual/test_p1_04a4e_chunk_legal_address_integration_green_gate.py"),
    Path("test_p1_04a4e_output.txt"),
    Path("tests_manual/test_p1_04a4e/chunk_legal_address_integration_green_gate.json"),
]

OPTIONAL = [
    Path("tests_manual/test_p1_04a5a2_runtime_recursive_call_graph_anatomy.py"),
    Path("test_p1_04a5a2_output.txt"),
    Path("tests_manual/test_p1_04a5a2/runtime_recursive_call_graph_anatomy.json"),

    Path("tests_manual/test_p1_04a5a_runtime_legal_address_wiring_anatomy.py"),
    Path("test_p1_04a5a_output.txt"),
    Path("tests_manual/test_p1_04a5a/runtime_wiring_anatomy.json"),

    Path("tests_manual/test_p1_04a5b_runtime_chunk_json_file_contract_red.py"),
    Path("test_p1_04a5b_output.txt"),
    Path("tests_manual/test_p1_04a5b/runtime_chunk_json_file_contract_red.json"),

    Path("checkpoint_p1_04a5b2_output.txt"),
    Path("checkpoint_p1_04a5d_output.txt"),

    Path("tests_manual/test_p1_03j6_global_transition_non_regression_gate.py"),
    Path("tests_manual/test_p1_03j7_final_closure_gate.py"),
    Path("tests_manual/test_p1_03j5b_strict_structure_context_api_contract_red.py"),
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def copy_relative(relative: Path) -> dict:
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
    destination_sha = digest(destination)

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
        "P1-04A5F - FINAL GREEN RUNTIME-WIRING CHECKPOINT"
    )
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
            row = copy_relative(relative)
            copied.append(row)
            print("MANDATORY", row)

        for relative in OPTIONAL:
            row = copy_relative(relative)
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
                    "Final immutable P1-04 runtime legal-address wiring "
                    "checkpoint after the A5F non-vacuous GREEN gate."
                ),
            "state": {
                "p1_03_legal_address_engine":
                    "FINAL GREEN FROZEN",
                "p1_04_chunk_projection_engine":
                    "GREEN",
                "p1_04_runtime_wiring":
                    "GREEN",
                "a5b2_pre_patch_contract":
                    "CLEAN RED FROZEN",
                "a5d_stage3_only_design":
                    "EXACT / GREEN",
                "a5d2_parser_portability":
                    "GREEN",
                "a5e_patch":
                    "APPLIED CLEANLY",
                "a5f_runtime_green_gate":
                    "GREEN / NON-VACUOUS",
                "documents":
                    738,
                "articles":
                    737,
                "active_paths":
                    185,
                "chunks":
                    3012,
                "authoritative_occurrences":
                    6117,
                "runtime_attached_occurrences":
                    6117,
                "status_distribution": {
                    "RESOLVED": 5572,
                    "EXTERNAL_ACT": 526,
                    "UNRESOLVED": 19,
                },
                "source_path_mismatches":
                    0,
                "active_path_mismatches":
                    0,
                "heading_parser_mismatches":
                    0,
                "chunk_text_mismatches_vs_pre_wiring":
                    0,
                "chunk_provenance_mismatches_vs_pre_wiring":
                    0,
                "occurrence_schema_failures":
                    0,
                "missing_authoritative_identities":
                    0,
                "unexpected_runtime_identities":
                    0,
                "duplicate_runtime_identities":
                    0,
                "source_roundtrip_failures":
                    0,
                "local_roundtrip_failures":
                    0,
                "current_chunking_sha256":
                    EXPECTED[
                        "modules/chunking.py"
                    ],
                "pre_runtime_wiring_backup_sha256":
                    EXPECTED[
                        "modules/chunking.py.bak_p1_04a5e_runtime_pre_wiring"
                    ],
                "pre_projection_backup_sha256":
                    EXPECTED[
                        "modules/chunking.py.bak_p1_04a4d"
                    ],
            },
            "architecture": {
                "runtime_path":
                    (
                        "main.py -> chunking.run -> chunk_all_json_files -> "
                        "chunk_json_file -> contextual legal-address extraction "
                        "-> chunk_document projection"
                    ),
                "context_source":
                    (
                        "Stage3 metadata['level N'] + Article identity + "
                        "legal_scopes; no XML I/O in runtime wiring"
                    ),
                "owner_rule":
                    (
                        "Among fully containing chunks maximize "
                        "(edge_margin, total_context, -chunk_index); "
                        "fail closed if no full container"
                    ),
                "frozen_modules":
                    [
                        "modules/legal_addresses.py",
                        "modules/xml_parser.py",
                    ],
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
            "production_change_scope":
                [
                    "modules/chunking.py",
                ],
            "next_activity":
                (
                    "P1-04 is runtime-wiring GREEN. Any subsequent phase "
                    "should begin from this checkpoint and treat the current "
                    "chunking hash plus legal_addresses/xml_parser hashes as "
                    "the frozen baseline."
                ),
            "production_code_modified_by_checkpoint":
                False,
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
            expected_sha, relative = row.split(
                "  ",
                1,
            )

            actual_sha = digest(
                CHECKPOINT / relative
            )

            if actual_sha != expected_sha:
                verification_failures.append(
                    relative
                )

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
            "production_code_unmodified_by_checkpoint":
                True,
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

        overall = all(
            checks.values()
        )

        print()
        print("=" * 120)
        print("5. RESULT")
        print("=" * 120)
        print(
            "Overall checkpoint:",
            "GREEN" if overall else "RED",
        )
        print(
            "P1-04 chunk projection:",
            "GREEN",
        )
        print(
            "P1-04 runtime wiring:",
            "GREEN",
        )
        print(
            "Frozen chunking SHA256:",
            EXPECTED[
                "modules/chunking.py"
            ],
        )
        print(
            "Production code modified by checkpoint:",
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
