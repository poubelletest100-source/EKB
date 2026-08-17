from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06L6B"
CHECKPOINT_NAME = (
    "p1_06l6b_consolidated_missing_status_oj_fallback_clean_red_pre_patch_20260816"
)
CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
)

L5_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06l5"
    / "repealed_consolidated_status_anatomy.json"
)

L6_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06l6"
    / "consolidated_missing_status_oj_fallback_clean_red.json"
)

L6B_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06l6b"
    / "consolidated_missing_status_oj_fallback_corrected_clean_red.json"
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
        "af2dbc1c4a4362d70bc84990cdcc8c3ae3d09f9592e43a5f1871a8d01b15a7d5",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06l3_in_force_metadata_corrected_anatomy.py":
        "ef11a6dc8382aea38340ee2478be02931e6d86e25434865b31c7bd6b1b547011",
    "tests_manual/test_p1_06l4_real_eurlex_in_force_metadata_anatomy.py":
        "95551aa52620ad9712036f10da6141c02319a4a7668ab4881050d941d35dbf9f",
    "tests_manual/test_p1_06l5_repealed_consolidated_status_anatomy.py":
        "376a9b5e75205ea3af02df0eac37dde39ac6aaadd8b27fc281fd7af5e70e5f6e",
    "tests_manual/test_p1_06l6_consolidated_missing_status_oj_fallback_clean_red.py":
        "87499e2bded03a23c30357b7c8b44dc2cf6ef1b3628292e2cc0f43aa3e3b33c4",
    "tests_manual/test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py":
        "f34ac3e06360056fee3683c48574cdd5a2e4eaeda0a1ebe49f972a560f1e282d",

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

    "tests_manual/test_p1_06l3_in_force_metadata_corrected_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l3_in_force_metadata_corrected_anatomy.py",
    "tests_manual/test_p1_06l4_real_eurlex_in_force_metadata_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l4_real_eurlex_in_force_metadata_anatomy.py",
    "tests_manual/test_p1_06l5_repealed_consolidated_status_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l5_repealed_consolidated_status_anatomy.py",
    "tests_manual/test_p1_06l6_consolidated_missing_status_oj_fallback_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06l6_consolidated_missing_status_oj_fallback_clean_red.py",
    "tests_manual/test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py",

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

    "tests_manual/test_p1_06l_in_force_metadata_anatomy.py",
    "tests_manual/test_p1_06l2_in_force_selector_source_anatomy.py",
    "tests_manual/test_p1_06l3_in_force_metadata_corrected_anatomy.py",
    "tests_manual/test_p1_06l4_real_eurlex_in_force_metadata_anatomy.py",
    "tests_manual/test_p1_06l5_repealed_consolidated_status_anatomy.py",
    "tests_manual/test_p1_06l6_consolidated_missing_status_oj_fallback_clean_red.py",
    "tests_manual/test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py",

    "tests_manual/test_p1_06l3/in_force_metadata_corrected_anatomy.json",
    "tests_manual/test_p1_06l4/real_eurlex_in_force_metadata_anatomy.json",
    "tests_manual/test_p1_06l5/repealed_consolidated_status_anatomy.json",
    "tests_manual/test_p1_06l6/consolidated_missing_status_oj_fallback_clean_red.json",
    "tests_manual/test_p1_06l6b/consolidated_missing_status_oj_fallback_corrected_clean_red.json",

    "test_p1_06l3_output.txt",
    "test_p1_06l4_output.txt",
    "test_p1_06l5_output.txt",
    "test_p1_06l6_output.txt",
    "test_p1_06l6b_output.txt",
]

SEAL_PATHS = [
    P1_06K_CHECKPOINT / "MANIFEST.json",
    P1_06K_CHECKPOINT / "SHA256SUMS.txt",
]

EXPECTED_L6_FAILING = [
    "explicit_true_status_preserved",
    "current_missing_meta_inherits_oj_true",
    "repealed_missing_meta_inherits_oj_false",
]

EXPECTED_L6_UNEXPECTED = [
    "explicit_true_status_preserved",
]

EXPECTED_L6B_REDS = [
    "current_missing_meta_inherits_oj_true",
    "repealed_missing_meta_inherits_oj_false",
]

REQUIRED_L6B_PASS_CHECKS = [
    "all_initial_hashes_exact",
    "p1_06l5_real_evidence_gate",
    "p1_06l6_harness_red_diagnosed",
    "oracle_current_oj_derivation",
    "oracle_repealed_oj_derivation",
    "explicit_true_status_preserved",
    "explicit_false_status_preserved",
    "production_hashes_unchanged",
    "production_code_unmodified",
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


def validate_l5_l6_l6b() -> tuple[dict, dict, dict]:
    for path in (L5_SUMMARY, L6_SUMMARY, L6B_SUMMARY):
        if not path.is_file():
            raise FileNotFoundError(path)

    l5 = load_json(L5_SUMMARY)
    l6 = load_json(L6_SUMMARY)
    l6b = load_json(L6B_SUMMARY)

    critical = (
        l5.get("comparison", {})
        .get("critical_pattern", {})
    )

    if l5.get("phase") != "P1-06L5":
        raise RuntimeError("Unexpected L5 phase.")

    if critical != {
        "repealed_original_explicit_false": True,
        "repealed_consolidated_missing_meta": True,
        "repealed_consolidated_currently_true": True,
    }:
        raise RuntimeError(
            f"Unexpected L5 critical pattern: {critical!r}"
        )

    if l5.get("production_code_modified") is not False:
        raise RuntimeError("L5 says production changed.")

    if l5.get("network_used") is not True:
        raise RuntimeError("L5 real-evidence run did not use network.")

    if l6.get("phase") != "P1-06L6":
        raise RuntimeError("Unexpected L6 phase.")

    if l6.get("failing_checks") != EXPECTED_L6_FAILING:
        raise RuntimeError(
            f"Unexpected L6 failing checks: "
            f"{l6.get('failing_checks')!r}"
        )

    if l6.get("unexpected_failures") != EXPECTED_L6_UNEXPECTED:
        raise RuntimeError(
            f"Unexpected L6 unexpected failures: "
            f"{l6.get('unexpected_failures')!r}"
        )

    if l6.get("clean_red") is not False:
        raise RuntimeError(
            "Historical L6 must remain a diagnosed harness RED."
        )

    if l6b.get("phase") != "P1-06L6B":
        raise RuntimeError("Unexpected L6B phase.")

    if l6b.get("clean_red") is not True:
        raise RuntimeError("P1-06L6B is not a clean RED.")

    if l6b.get("unexpected_failures") != []:
        raise RuntimeError(
            f"P1-06L6B unexpected failures: "
            f"{l6b.get('unexpected_failures')!r}"
        )

    if l6b.get("intended_red_names") != EXPECTED_L6B_REDS:
        raise RuntimeError(
            "P1-06L6B intended RED names mismatch."
        )

    if l6b.get("intended_red_failures") != EXPECTED_L6B_REDS:
        raise RuntimeError(
            "P1-06L6B intended RED failures mismatch."
        )

    if l6b.get("failing_checks") != EXPECTED_L6B_REDS:
        raise RuntimeError(
            "P1-06L6B failing checks mismatch."
        )

    checks = l6b.get("checks", {})

    for name in REQUIRED_L6B_PASS_CHECKS:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"P1-06L6B required PASS is not true: {name}"
            )

    for name in EXPECTED_L6B_REDS:
        if checks.get(name) is not False:
            raise RuntimeError(
                f"P1-06L6B intended RED is not false: {name}"
            )

    if l6b.get("production_code_modified") is not False:
        raise RuntimeError(
            "P1-06L6B says production code was modified."
        )

    if l6b.get("network_used") is not False:
        raise RuntimeError(
            "P1-06L6B clean RED must be offline."
        )

    return l5, l6, l6b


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
        "P1-06L6B CONSOLIDATED MISSING STATUS /OJ FALLBACK "
        "CLEAN RED PRE-PATCH CHECKPOINT"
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
    print("2. EVIDENCE + CLEAN RED VALIDATION")
    print("=" * 120)

    l5, l6, l6b = validate_l5_l6_l6b()

    print("L5 phase:", l5["phase"])
    print(
        "L5 critical pattern:",
        json.dumps(
            l5["comparison"]["critical_pattern"],
            ensure_ascii=False,
            sort_keys=True,
        ),
    )
    print("L6 phase:", l6["phase"])
    print("L6 clean_red:", l6["clean_red"])
    print(
        "L6 unexpected_failures:",
        l6["unexpected_failures"],
    )
    print("L6B phase:", l6b["phase"])
    print("L6B clean_red:", l6b["clean_red"])
    print(
        "L6B intended RED failures:",
        l6b["intended_red_failures"],
    )
    print(
        "L6B unexpected failures:",
        l6b["unexpected_failures"],
    )
    print(
        "production_code_modified:",
        l6b["production_code_modified"],
    )
    print("network_used:", l6b["network_used"])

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
            "CONSOLIDATED MISSING STATUS /OJ FALLBACK CLEAN RED / PRE-PATCH",
        "checkpoint_name": CHECKPOINT_NAME,
        "created_at_utc":
            datetime.now(timezone.utc).isoformat(),

        "frozen_pre_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],
            "p1_06k_manifest_sha256":
                EXPECTED_HASHES["P1-06K/MANIFEST.json"],
            "p1_06k_sha256sums_sha256":
                EXPECTED_HASHES["P1-06K/SHA256SUMS.txt"],
        },

        "real_evidence": {
            "phase": "P1-06L5",
            "critical_pattern": {
                "repealed_original_explicit_false": True,
                "repealed_consolidated_missing_meta": True,
                "repealed_consolidated_currently_true": True,
            },
            "summary_path":
                "tests_manual/test_p1_06l5/"
                "repealed_consolidated_status_anatomy.json",
            "summary_sha256":
                digest(L5_SUMMARY),
        },

        "harness_history": {
            "p1_06l6": {
                "status": "HARNESS RED / NOT CLEAN",
                "unexpected_failure":
                    "explicit_true_status_preserved",
                "summary_path":
                    "tests_manual/test_p1_06l6/"
                    "consolidated_missing_status_oj_fallback_clean_red.json",
                "summary_sha256":
                    digest(L6_SUMMARY),
            },
            "p1_06l6b": {
                "status": "CLEAN RED",
                "intended_product_reds":
                    EXPECTED_L6B_REDS,
                "unexpected_failures": [],
                "summary_path":
                    "tests_manual/test_p1_06l6b/"
                    "consolidated_missing_status_oj_fallback_corrected_clean_red.json",
                "summary_sha256":
                    digest(L6B_SUMMARY),
            },
        },

        "contract": {
            "explicit_status":
                (
                    "A dated consolidated representation with explicit "
                    "eli:in_force keeps direct explicit-status behavior and "
                    "must not query /oj."
                ),
            "missing_status":
                (
                    "A dated consolidated representation with legal_resource "
                    "but missing eli:in_force must derive the same act's /oj "
                    "ELI and inherit its explicit status instead of defaulting "
                    "to True."
                ),
            "current_positive":
                (
                    "A current consolidation with missing metadata remains "
                    "True when /oj explicitly states InForce-inForce."
                ),
            "repealed_negative":
                (
                    "A repealed consolidation with missing metadata becomes "
                    "False when /oj explicitly states InForce-notInForce."
                ),
        },

        "explicitly_not_defined": [
            "behavior when /oj also lacks eli:in_force",
            "behavior when /oj request fails",
            "precedence among multiple eli:in_force meta elements",
            "tri-state TRUE/FALSE/UNKNOWN status model",
            "general retry/backoff changes",
            "language validation",
            "RDF acquisition",
            "rts_download delegation",
        ],

        "patch_scope": {
            "target":
                "modules/eli_scraper.py",
            "intended_change":
                (
                    "Only the missing eli:in_force branch for dated "
                    "consolidated ELI representations: derive /oj and reuse "
                    "the explicit status there."
                ),
            "must_preserve": [
                "P1-06K mixed-representation precedence",
                "P1-06I future-date filtering",
                "P1-06G dated chronological ranking",
                "P1-06C content validation",
                "explicit eli:in_force behavior",
            ],
        },

        "hash_gates": final_hashes,

        "checkpoint": {
            "copied_files": len(copied),
            "verification_failures": verification_failures,
            "sha256sums_file": "SHA256SUMS.txt",
        },

        "files": copied,

        "production_code_modified": False,
        "network_used_during_checkpoint": False,
        "overall_checkpoint_green": True,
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

        "p1_06l5_real_evidence_exact":
            (
                l5["comparison"]["critical_pattern"]
                == {
                    "repealed_original_explicit_false": True,
                    "repealed_consolidated_missing_meta": True,
                    "repealed_consolidated_currently_true": True,
                }
            ),

        "p1_06l6_harness_red_preserved":
            (
                l6.get("clean_red") is False
                and l6.get("unexpected_failures")
                == EXPECTED_L6_UNEXPECTED
            ),

        "p1_06l6b_clean_red_true":
            l6b.get("clean_red") is True,

        "p1_06l6b_intended_reds_exact":
            l6b.get("intended_red_failures")
            == EXPECTED_L6B_REDS,

        "p1_06l6b_unexpected_failures_0":
            l6b.get("unexpected_failures") == [],

        "p1_06l6b_positive_controls_all_pass":
            all(
                l6b["checks"].get(name) is True
                for name in REQUIRED_L6B_PASS_CHECKS
            ),

        "checkpoint_verification_failures_0":
            not verification_failures,

        "eli_scraper_pre_patch_hash_exact":
            final_hashes["modules/eli_scraper.py"]
            == EXPECTED_HASHES["modules/eli_scraper.py"],

        "production_code_unmodified":
            True,

        "network_not_used_during_checkpoint":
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
        "Overall P1-06L6B pre-patch checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06 CONSOLIDATED MISSING-STATUS /OJ FALLBACK PATCH GATE:",
        "READY" if overall else "NOT READY",
    )
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
