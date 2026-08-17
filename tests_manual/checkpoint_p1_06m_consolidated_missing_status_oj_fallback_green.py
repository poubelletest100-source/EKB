from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06M"
CHECKPOINT_NAME = (
    "p1_06m_consolidated_missing_status_oj_fallback_green_20260816"
)
CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

L6B_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06l6b_consolidated_missing_status_oj_fallback_clean_red_pre_patch_20260816"
)

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
)

M_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06m"
    / "consolidated_missing_status_oj_fallback_post_patch_green_gate.json"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/eli_scraper.py":
        "e533d38e9705eb8341d93b9f73e8551a75b8484c0260bd4fc0df9c4bef9ef5ba",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06l5_repealed_consolidated_status_anatomy.py":
        "376a9b5e75205ea3af02df0eac37dde39ac6aaadd8b27fc281fd7af5e70e5f6e",
    "tests_manual/test_p1_06l6_consolidated_missing_status_oj_fallback_clean_red.py":
        "87499e2bded03a23c30357b7c8b44dc2cf6ef1b3628292e2cc0f43aa3e3b33c4",
    "tests_manual/test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py":
        "f34ac3e06360056fee3683c48574cdd5a2e4eaeda0a1ebe49f972a560f1e282d",
    "tests_manual/checkpoint_p1_06l6b_consolidated_missing_status_oj_fallback_clean_red_pre_patch.py":
        "ca6fe8c0e8abc633c57291771e3f84fac2b36e9d357ddf73090f15ada84d2af5",
    "tests_manual/apply_p1_06m_consolidated_missing_status_oj_fallback_patch.py":
        "404e9b5fd2c2d690c1d07007dd6d4caaa0df8f041483362790d9622f96ca29eb",
    "tests_manual/apply_p1_06m2_reconciled_consolidated_missing_status_oj_fallback_patch.py":
        "80597e479d011f41350fc06568049fe6d12c6a2276d5b0258ba40c4128a13274",
    "tests_manual/test_p1_06m_post_patch_consolidated_missing_status_oj_fallback_green_gate.py":
        "632fd01b6697e27c9bc7cc12cc93d6bc20bdaa82a5b396c60d80d85ba3e2b009",

    "L6B-PREPATCH/MANIFEST.json":
        "d9f1b10d40ac1a0d4341aee2e6cf931a30be510486d685260036d3c0b4576cba",
    "L6B-PREPATCH/SHA256SUMS.txt":
        "5d3e8a82ed75b6111cafe41e510c87e757b587cdad55e2e4cb062f8ab04e08c0",

    "P1-06K/MANIFEST.json":
        "af01de88103b193d6913f6abf0ab7376854a15d01b022a7294aace75b297b5ec",
    "P1-06K/SHA256SUMS.txt":
        "a0aeb808a0ed4d5bddf15bccb0360cf9b0b2736a67eb27e5c745f20c9be6ee35",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",
    "config.py":
        ROOT / "config.py",
    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",
    "modules/legal_addresses.py":
        ROOT / "modules" / "legal_addresses.py",
    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",
    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06l5_repealed_consolidated_status_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l5_repealed_consolidated_status_anatomy.py",
    "tests_manual/test_p1_06l6_consolidated_missing_status_oj_fallback_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06l6_consolidated_missing_status_oj_fallback_clean_red.py",
    "tests_manual/test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py",
    "tests_manual/checkpoint_p1_06l6b_consolidated_missing_status_oj_fallback_clean_red_pre_patch.py":
        ROOT / "tests_manual" / "checkpoint_p1_06l6b_consolidated_missing_status_oj_fallback_clean_red_pre_patch.py",
    "tests_manual/apply_p1_06m_consolidated_missing_status_oj_fallback_patch.py":
        ROOT / "tests_manual" / "apply_p1_06m_consolidated_missing_status_oj_fallback_patch.py",
    "tests_manual/apply_p1_06m2_reconciled_consolidated_missing_status_oj_fallback_patch.py":
        ROOT / "tests_manual" / "apply_p1_06m2_reconciled_consolidated_missing_status_oj_fallback_patch.py",
    "tests_manual/test_p1_06m_post_patch_consolidated_missing_status_oj_fallback_green_gate.py":
        ROOT / "tests_manual" / "test_p1_06m_post_patch_consolidated_missing_status_oj_fallback_green_gate.py",

    "L6B-PREPATCH/MANIFEST.json":
        L6B_PREPATCH / "MANIFEST.json",
    "L6B-PREPATCH/SHA256SUMS.txt":
        L6B_PREPATCH / "SHA256SUMS.txt",

    "P1-06K/MANIFEST.json":
        P1_06K_CHECKPOINT / "MANIFEST.json",
    "P1-06K/SHA256SUMS.txt":
        P1_06K_CHECKPOINT / "SHA256SUMS.txt",
}

MANDATORY_RELATIVE_PATHS = [
    "main.py",
    "config.py",
    "modules/chunking.py",
    "modules/legal_addresses.py",
    "modules/xml_parser.py",
    "modules/eli_scraper.py",
    "modules/rts_download.py",

    "tests_manual/test_p1_06l5_repealed_consolidated_status_anatomy.py",
    "tests_manual/test_p1_06l6_consolidated_missing_status_oj_fallback_clean_red.py",
    "tests_manual/test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py",
    "tests_manual/checkpoint_p1_06l6b_consolidated_missing_status_oj_fallback_clean_red_pre_patch.py",
    "tests_manual/apply_p1_06m_consolidated_missing_status_oj_fallback_patch.py",
    "tests_manual/apply_p1_06m2_reconciled_consolidated_missing_status_oj_fallback_patch.py",
    "tests_manual/test_p1_06m_post_patch_consolidated_missing_status_oj_fallback_green_gate.py",

    "tests_manual/test_p1_06l5/repealed_consolidated_status_anatomy.json",
    "tests_manual/test_p1_06l6/consolidated_missing_status_oj_fallback_clean_red.json",
    "tests_manual/test_p1_06l6b/consolidated_missing_status_oj_fallback_corrected_clean_red.json",
    "tests_manual/test_p1_06m/consolidated_missing_status_oj_fallback_post_patch_green_gate.json",

    "test_p1_06l5_output.txt",
    "test_p1_06l6_output.txt",
    "test_p1_06l6b_output.txt",
    "checkpoint_p1_06l6b_output.txt",
    "apply_p1_06m_output.txt",
    "apply_p1_06m2_output.txt",
    "test_p1_06m_output.txt",
]

SEAL_PATHS = [
    L6B_PREPATCH / "MANIFEST.json",
    L6B_PREPATCH / "SHA256SUMS.txt",
    P1_06K_CHECKPOINT / "MANIFEST.json",
    P1_06K_CHECKPOINT / "SHA256SUMS.txt",
]

REQUIRED_GREEN_CHECKS = [
    "all_initial_hashes_exact",
    "explicit_true_status_preserved",
    "explicit_false_status_preserved",
    "current_missing_meta_inherits_oj_true",
    "repealed_missing_meta_inherits_oj_false",
    "oj_missing_meta_historical_true_preserved",
    "oj_http_failure_historical_true_preserved",
    "undated_oj_missing_meta_no_recursion_preserved",
    "p1_06k_mixed_oj_in_force_preserved",
    "p1_06k_three_way_dated_ranking_preserved",
    "p1_06k_undated_not_checked_when_dated_exists",
    "p1_06g_unique_in_force_preserved",
    "p1_06g_multiple_in_force_latest_preserved",
    "p1_06i_future_filter_preserved",
    "p1_06i_future_not_sent_to_in_force",
    "p1_06c_valid_pdf_still_accepted",
    "p1_06c_valid_xml_still_accepted",
    "p1_06c_html_as_pdf_still_rejected",
    "p1_06c_html_as_xml_still_rejected",
    "selection_scenarios_exception_free",
    "production_hashes_unchanged_during_gate",
    "production_code_unmodified_during_gate",
    "fake_sessions_only",
    "network_not_used",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def validate_hash_gates() -> dict[str, str]:
    actual = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(
                f"Hash-gated file missing: {path}"
            )

        value = digest(path)
        actual[name] = value

        if value != expected:
            raise RuntimeError(
                f"Hash mismatch for {name}\n"
                f"Expected: {expected}\n"
                f"Actual:   {value}"
            )

    return actual


def validate_green_summary() -> dict:
    if not M_SUMMARY.is_file():
        raise FileNotFoundError(M_SUMMARY)

    summary = load_json(M_SUMMARY)

    if summary.get("phase") != "P1-06M":
        raise RuntimeError(
            f"Unexpected phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_green") is not True:
        raise RuntimeError(
            "P1-06M summary is not GREEN."
        )

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"P1-06M failing checks: "
            f"{summary.get('failing_checks')!r}"
        )

    checks = summary.get("checks", {})

    for name in REQUIRED_GREEN_CHECKS:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"Required P1-06M GREEN check is not true: {name}"
            )

    if summary.get("production_code_modified_during_gate") is not False:
        raise RuntimeError(
            "P1-06M says production changed during gate."
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06M post-patch gate must be offline."
        )

    expected_open = [
        "behavior when derived /oj also lacks eli:in_force",
        "behavior when derived /oj request fails",
        "precedence among multiple eli:in_force meta elements",
        "tri-state TRUE/FALSE/UNKNOWN status model",
    ]

    if summary.get("still_open") != expected_open:
        raise RuntimeError(
            f"Unexpected still_open list: "
            f"{summary.get('still_open')!r}"
        )

    return summary


def collect_sources() -> list[Path]:
    rows = []

    for relative in MANDATORY_RELATIVE_PATHS:
        path = ROOT / Path(relative)

        if not path.is_file():
            raise FileNotFoundError(
                f"Mandatory checkpoint source missing: {path}"
            )

        rows.append(path)

    for path in SEAL_PATHS:
        if not path.is_file():
            raise FileNotFoundError(
                f"Checkpoint seal missing: {path}"
            )

        rows.append(path)

    unique = {}

    for path in rows:
        relative = path.relative_to(ROOT).as_posix()
        unique[relative] = path

    return [
        unique[key]
        for key in sorted(unique)
    ]


def copy_sources(sources: list[Path]) -> list[dict]:
    copied = []

    for source in sources:
        relative = source.relative_to(ROOT)
        destination = CHECKPOINT_DIR / relative

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        shutil.copy2(source, destination)

        source_hash = digest(source)
        destination_hash = digest(destination)

        if source_hash != destination_hash:
            raise RuntimeError(
                f"Copy verification failed: {relative.as_posix()}"
            )

        copied.append(
            {
                "relative_path": relative.as_posix(),
                "sha256": destination_hash,
                "size_bytes": source.stat().st_size,
            }
        )

    return copied


def write_sums(copied: list[dict]) -> None:
    SHA256SUMS_PATH.write_text(
        "".join(
            f"{row['sha256']}  {row['relative_path']}\n"
            for row in copied
        ),
        encoding="utf-8",
    )


def verify_copies(copied: list[dict]) -> list[dict]:
    failures = []

    for row in copied:
        path = CHECKPOINT_DIR / Path(
            row["relative_path"]
        )

        if not path.is_file():
            failures.append(
                {
                    "relative_path": row["relative_path"],
                    "type": "MISSING",
                }
            )
            continue

        actual = digest(path)

        if actual != row["sha256"]:
            failures.append(
                {
                    "relative_path": row["relative_path"],
                    "type": "HASH_MISMATCH",
                    "expected": row["sha256"],
                    "actual": actual,
                }
            )

    return failures


def main() -> int:
    print("=" * 120)
    print(
        "P1-06M CONSOLIDATED MISSING STATUS /OJ FALLBACK "
        "GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH GATES")
    print("=" * 120)

    initial_hashes = validate_hash_gates()

    for name, value in initial_hashes.items():
        print(name, "=> PASS")
        print("  SHA256:", value)

    print()
    print("=" * 120)
    print("2. GREEN SUMMARY VALIDATION")
    print("=" * 120)

    summary = validate_green_summary()

    print("phase:", summary["phase"])
    print("overall_green:", summary["overall_green"])
    print("failing_checks:", summary["failing_checks"])
    print(
        "production_code_modified_during_gate:",
        summary["production_code_modified_during_gate"],
    )
    print("network_used:", summary["network_used"])
    print("still_open:")
    for item in summary["still_open"]:
        print("  -", item)

    print()
    print("=" * 120)
    print("3. CREATE CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT_DIR.exists():
        shutil.rmtree(CHECKPOINT_DIR)

    CHECKPOINT_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    sources = collect_sources()
    copied = copy_sources(sources)
    write_sums(copied)

    verification_failures = verify_copies(copied)

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    if final_hashes != EXPECTED_HASHES:
        raise RuntimeError(
            "Hash-gated files changed during checkpoint creation."
        )

    if verification_failures:
        raise RuntimeError(
            f"Checkpoint verification failures: "
            f"{verification_failures}"
        )

    manifest = {
        "phase": PHASE,
        "status":
            "CONSOLIDATED MISSING STATUS /OJ FALLBACK CLOSED / GREEN / FROZEN",
        "checkpoint_name": CHECKPOINT_NAME,
        "created_at_utc":
            datetime.now(timezone.utc).isoformat(),

        "frozen_post_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],
            "pre_patch_eli_scraper_sha256":
                "af2dbc1c4a4362d70bc84990cdcc8c3ae3d09f9592e43a5f1871a8d01b15a7d5",
            "p1_06l6b_prepatch_manifest_sha256":
                EXPECTED_HASHES["L6B-PREPATCH/MANIFEST.json"],
            "p1_06l6b_prepatch_sha256sums_sha256":
                EXPECTED_HASHES["L6B-PREPATCH/SHA256SUMS.txt"],
            "p1_06k_manifest_sha256":
                EXPECTED_HASHES["P1-06K/MANIFEST.json"],
            "p1_06k_sha256sums_sha256":
                EXPECTED_HASHES["P1-06K/SHA256SUMS.txt"],
        },

        "patch_history": {
            "first_applicator": {
                "path":
                    "tests_manual/apply_p1_06m_consolidated_missing_status_oj_fallback_patch.py",
                "sha256":
                    EXPECTED_HASHES[
                        "tests_manual/apply_p1_06m_consolidated_missing_status_oj_fallback_patch.py"
                    ],
                "result":
                    "ABORTED SAFELY BEFORE PRODUCTION WRITE",
                "cause":
                    "Applicator diff self-check incorrectly expected removals; difflib represented the guarded change as insertion-only.",
            },
            "reconciled_applicator": {
                "path":
                    "tests_manual/apply_p1_06m2_reconciled_consolidated_missing_status_oj_fallback_patch.py",
                "sha256":
                    EXPECTED_HASHES[
                        "tests_manual/apply_p1_06m2_reconciled_consolidated_missing_status_oj_fallback_patch.py"
                    ],
                "result":
                    "APPLIED",
                "expected_diff_added_lines": 36,
                "expected_diff_removed_lines": 0,
                "post_patch_eli_scraper_sha256":
                    EXPECTED_HASHES["modules/eli_scraper.py"],
            },
        },

        "closed_contract": {
            "explicit_status":
                (
                    "A dated consolidated ELI representation with explicit "
                    "eli:in_force keeps direct explicit-status behavior and "
                    "does not query /oj."
                ),
            "missing_status":
                (
                    "A dated consolidated ELI representation with legal_resource "
                    "but missing eli:in_force derives the same act's /oj ELI and "
                    "inherits its explicit status."
                ),
            "current_positive":
                (
                    "Missing-meta current consolidation remains True when /oj "
                    "explicitly states InForce-inForce."
                ),
            "repealed_negative":
                (
                    "Missing-meta repealed consolidation becomes False when /oj "
                    "explicitly states InForce-notInForce."
                ),
            "no_recursion":
                (
                    "An undated /oj representation missing eli:in_force retains "
                    "the historical True fallback without recursively querying /oj."
                ),
        },

        "preserved_regressions": [
            "P1-06K mixed-representation precedence",
            "P1-06G chronological dated ranking",
            "P1-06I future-date filtering",
            "P1-06C PDF/XML content validation",
            "explicit eli:in_force behavior",
        ],

        "still_open": summary["still_open"],

        "hash_gates": final_hashes,

        "checkpoint": {
            "copied_files": len(copied),
            "verification_failures": verification_failures,
            "sha256sums_file": "SHA256SUMS.txt",
        },

        "files": copied,

        "production_code_modified_during_checkpoint": False,
        "network_used_during_checkpoint": False,
        "overall_checkpoint_green": True,
        "p1_06_overall_status": "IN PROGRESS",
    }

    MANIFEST_PATH.write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    manifest_sha = digest(MANIFEST_PATH)
    sums_sha = digest(SHA256SUMS_PATH)

    print("Checkpoint:", CHECKPOINT_DIR)
    print("Copied files:", len(copied))
    print("Verification failures:", len(verification_failures))
    print("MANIFEST.json SHA256:", manifest_sha)
    print("SHA256SUMS.txt SHA256:", sums_sha)

    print()
    print("=" * 120)
    print("4. FINAL ASSERTIONS")
    print("=" * 120)

    checks = {
        "hash_gates_exact":
            final_hashes == EXPECTED_HASHES,

        "green_summary_phase_exact":
            summary.get("phase") == "P1-06M",

        "green_summary_true":
            summary.get("overall_green") is True,

        "green_summary_failing_checks_0":
            summary.get("failing_checks") == [],

        "required_green_checks_all_true":
            all(
                summary["checks"].get(name) is True
                for name in REQUIRED_GREEN_CHECKS
            ),

        "checkpoint_verification_failures_0":
            not verification_failures,

        "eli_scraper_post_patch_hash_exact":
            final_hashes["modules/eli_scraper.py"]
            == EXPECTED_HASHES["modules/eli_scraper.py"],

        "l6b_prepatch_seal_preserved":
            (
                final_hashes["L6B-PREPATCH/MANIFEST.json"]
                == EXPECTED_HASHES["L6B-PREPATCH/MANIFEST.json"]
                and
                final_hashes["L6B-PREPATCH/SHA256SUMS.txt"]
                == EXPECTED_HASHES["L6B-PREPATCH/SHA256SUMS.txt"]
            ),

        "p1_06k_seal_preserved":
            (
                final_hashes["P1-06K/MANIFEST.json"]
                == EXPECTED_HASHES["P1-06K/MANIFEST.json"]
                and
                final_hashes["P1-06K/SHA256SUMS.txt"]
                == EXPECTED_HASHES["P1-06K/SHA256SUMS.txt"]
            ),

        "production_code_unmodified_during_checkpoint":
            True,

        "network_not_used":
            True,
    }

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    overall = not failing

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06M checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06M CONSOLIDATED MISSING-STATUS /OJ FALLBACK CONTRACT:",
        "CLOSED / GREEN / FROZEN" if overall else "NOT CLOSED",
    )
    print("P1-06 OVERALL: IN PROGRESS")
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
