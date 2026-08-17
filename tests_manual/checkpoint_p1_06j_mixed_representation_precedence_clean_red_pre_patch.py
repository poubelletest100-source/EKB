from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06J"
CHECKPOINT_NAME = (
    "p1_06j_mixed_representation_precedence_clean_red_pre_patch_20260816"
)
CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

P1_05_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_05d_offline_e2e_final_green_20260816"
)

P1_06C_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06c_content_validation_green_20260816"
)

P1_06G_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06g_chronological_selection_green_20260816"
)

P1_06I_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06i_mixed_future_reference_date_green_20260816"
)

J_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06j"
    / "mixed_representation_precedence_clean_red.json"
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
        "1116a5ba03d1177b34fc38b9311c3094a9c3a354faee23430ca8b1997d17849a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06j_mixed_representation_precedence_clean_red.py":
        "419b5dfd91e1e09455fea3330e1f088cdba94fee68d515e37adfab363f7d19c7",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",

    "P1-06C/MANIFEST.json":
        "18b595a4d8cfe19bf464eea91d3439f25cf2fb1b7812082e0a8ccb19be6d758f",
    "P1-06C/SHA256SUMS.txt":
        "254197ee4d7980c3f8f26f7039c75b3c3701edca3ba3dc27b2efbed599d4a081",

    "P1-06G/MANIFEST.json":
        "e41f6a4dae606150fb9bffaf490d94aece985899cb54c725ac34f349127c1ea5",
    "P1-06G/SHA256SUMS.txt":
        "4ab6050e1ac4ad89bd799034e1d8145bba27a89c6270384c9c51472b4c173f84",

    "P1-06I/MANIFEST.json":
        "f3760e8afc41dfdcf65b639f6b4dca19305c63bf600f96f148c9966015700d80",
    "P1-06I/SHA256SUMS.txt":
        "9abc78eb7db5286679c2d2612eea37337a4b683a9e2d13a1e4ba1a3c06433928",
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

    "tests_manual/test_p1_06j_mixed_representation_precedence_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06j_mixed_representation_precedence_clean_red.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06C/MANIFEST.json":
        P1_06C_CHECKPOINT / "MANIFEST.json",
    "P1-06C/SHA256SUMS.txt":
        P1_06C_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06G/MANIFEST.json":
        P1_06G_CHECKPOINT / "MANIFEST.json",
    "P1-06G/SHA256SUMS.txt":
        P1_06G_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06I/MANIFEST.json":
        P1_06I_CHECKPOINT / "MANIFEST.json",
    "P1-06I/SHA256SUMS.txt":
        P1_06I_CHECKPOINT / "SHA256SUMS.txt",
}

MANDATORY_RELATIVE_PATHS = [
    "main.py",
    "config.py",
    "modules/chunking.py",
    "modules/legal_addresses.py",
    "modules/xml_parser.py",
    "modules/eli_scraper.py",
    "modules/rts_download.py",

    "tests_manual/test_p1_06h_mixed_original_consolidated_anatomy.py",
    "tests_manual/test_p1_06h2_mixed_future_reference_date_clean_red.py",
    "tests_manual/apply_p1_06i_mixed_future_reference_date_filter_patch.py",
    "tests_manual/test_p1_06i_post_patch_mixed_future_reference_date_green_gate.py",
    "tests_manual/checkpoint_p1_06i_mixed_future_reference_date_green.py",
    "tests_manual/test_p1_06j_mixed_representation_precedence_clean_red.py",

    "tests_manual/test_p1_06h/mixed_original_consolidated_anatomy.json",
    "tests_manual/test_p1_06h2/mixed_future_reference_date_clean_red.json",
    "tests_manual/test_p1_06i/mixed_future_reference_date_post_patch_green_gate.json",
    "tests_manual/test_p1_06j/mixed_representation_precedence_clean_red.json",

    "test_p1_06h_output.txt",
    "test_p1_06h2_output.txt",
    "checkpoint_p1_06h2_output.txt",
    "apply_p1_06i_output.txt",
    "test_p1_06i_output.txt",
    "checkpoint_p1_06i_output.txt",
    "test_p1_06j_output.txt",
]

SEAL_PATHS = [
    P1_05_CHECKPOINT / "MANIFEST.json",
    P1_05_CHECKPOINT / "SHA256SUMS.txt",
    P1_06C_CHECKPOINT / "MANIFEST.json",
    P1_06C_CHECKPOINT / "SHA256SUMS.txt",
    P1_06G_CHECKPOINT / "MANIFEST.json",
    P1_06G_CHECKPOINT / "SHA256SUMS.txt",
    P1_06I_CHECKPOINT / "MANIFEST.json",
    P1_06I_CHECKPOINT / "SHA256SUMS.txt",
]

EXPECTED_INTENDED_REDS = [
    "mixed_none_prefers_dated_representation",
    "mixed_oj_only_in_force_still_prefers_dated_representation",
    "mixed_both_in_force_prefers_dated_representation",
    "three_way_none_prefers_latest_dated_representation",
    "three_way_two_dated_in_force_applies_g_after_undated_exclusion",
]

REQUIRED_PASS_CHECKS = [
    "all_initial_hashes_exact",
    "oracle_only_oj_control",
    "oracle_only_dated_control",
    "p1_06i_future_plus_oj_control",
    "mixed_dated_only_in_force_control",
    "three_way_old_only_in_force_preserves_g_policy",
    "all_scenarios_exception_free",
    "production_hashes_unchanged",
    "production_code_unmodified",
    "network_not_used",
]

EXPECTED_CONTRACT = {
    "step_1":
        "exclude explicitly dated resources after reference_date",
    "step_2":
        (
            "if eligible dated resources remain, exclude undated "
            "resources from representation selection"
        ),
    "step_3":
        (
            "apply frozen P1-06G policy to eligible dated subset: "
            "latest in-force, otherwise latest dated"
        ),
    "step_4":
        (
            "use undated/OJ-like resource only when no eligible "
            "dated representation remains"
        ),
    "explicitly_not_defined": [
        "precedence among multiple undated resources",
        "is_in_force_eli missing-meta semantics",
        "changes to P1-06G ranking within dated resources",
    ],
}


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


def validate_j_clean_red() -> dict:
    if not J_SUMMARY.is_file():
        raise FileNotFoundError(J_SUMMARY)

    summary = load_json(J_SUMMARY)

    if summary.get("phase") != "P1-06J":
        raise RuntimeError(
            f"Unexpected J phase: {summary.get('phase')!r}"
        )

    if summary.get("clean_red") is not True:
        raise RuntimeError(
            "P1-06J is not a clean RED."
        )

    if summary.get("unexpected_failures") != []:
        raise RuntimeError(
            f"P1-06J unexpected failures: "
            f"{summary.get('unexpected_failures')!r}"
        )

    if summary.get("intended_red_names") != EXPECTED_INTENDED_REDS:
        raise RuntimeError(
            "P1-06J intended RED names mismatch."
        )

    if summary.get("intended_red_failures") != EXPECTED_INTENDED_REDS:
        raise RuntimeError(
            "P1-06J intended RED failures mismatch."
        )

    if summary.get("failing_checks") != EXPECTED_INTENDED_REDS:
        raise RuntimeError(
            "P1-06J failing checks mismatch."
        )

    if summary.get("contract") != EXPECTED_CONTRACT:
        raise RuntimeError(
            "P1-06J contract mismatch."
        )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError(
            "P1-06J says production code was modified."
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06J says network was used."
        )

    checks = summary.get("checks", {})

    for name in REQUIRED_PASS_CHECKS:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"P1-06J required PASS is not true: {name}"
            )

    for name in EXPECTED_INTENDED_REDS:
        if checks.get(name) is not False:
            raise RuntimeError(
                f"P1-06J intended RED is not false: {name}"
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
        "P1-06J MIXED REPRESENTATION PRECEDENCE "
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
    print("2. J CLEAN RED VALIDATION")
    print("=" * 120)

    summary = validate_j_clean_red()

    print("phase:", summary["phase"])
    print("clean_red:", summary["clean_red"])
    print(
        "intended RED failures:",
        summary["intended_red_failures"],
    )
    print(
        "unexpected failures:",
        summary["unexpected_failures"],
    )
    print(
        "contract:",
        json.dumps(
            summary["contract"],
            ensure_ascii=False,
            sort_keys=True,
        ),
    )
    print(
        "production_code_modified:",
        summary["production_code_modified"],
    )
    print(
        "network_used:",
        summary["network_used"],
    )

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
            "MIXED REPRESENTATION PRECEDENCE CLEAN RED / PRE-PATCH",
        "checkpoint_name": CHECKPOINT_NAME,
        "created_at_utc":
            datetime.now(timezone.utc).isoformat(),

        "frozen_pre_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],
            "p1_06i_manifest_sha256":
                EXPECTED_HASHES["P1-06I/MANIFEST.json"],
            "p1_06i_sha256sums_sha256":
                EXPECTED_HASHES["P1-06I/SHA256SUMS.txt"],
        },

        "clean_red": {
            "summary_path":
                "tests_manual/test_p1_06j/"
                "mixed_representation_precedence_clean_red.json",
            "summary_sha256":
                digest(J_SUMMARY),
            "intended_product_reds":
                EXPECTED_INTENDED_REDS,
            "unexpected_failures":
                [],
        },

        "contract": EXPECTED_CONTRACT,

        "patch_scope": {
            "target":
                "modules/eli_scraper.py",
            "intended_change":
                (
                    "After P1-06I future filtering, if at least one eligible "
                    "dated resource remains, restrict representation selection "
                    "to the dated subset and reuse frozen P1-06G ranking."
                ),
            "explicitly_not_in_scope": [
                "precedence among multiple undated resources",
                "is_in_force_eli missing-meta semantics",
                "changes to P1-06G ranking among dated resources",
                "changes to P1-06I future filtering",
                "P1-06C content validation",
                "language validation",
                "RDF acquisition",
                "retry/backoff",
                "cache semantics",
                "RTS delegation",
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
        "network_used": False,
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

        "p1_06j_clean_red_true":
            summary.get("clean_red") is True,

        "p1_06j_intended_reds_exact":
            summary.get("intended_red_failures")
            == EXPECTED_INTENDED_REDS,

        "p1_06j_unexpected_failures_0":
            summary.get("unexpected_failures") == [],

        "p1_06j_contract_exact":
            summary.get("contract") == EXPECTED_CONTRACT,

        "p1_06j_positive_controls_all_pass":
            all(
                summary["checks"].get(name) is True
                for name in REQUIRED_PASS_CHECKS
            ),

        "checkpoint_verification_failures_0":
            not verification_failures,

        "eli_scraper_pre_patch_hash_exact":
            final_hashes["modules/eli_scraper.py"]
            == EXPECTED_HASHES["modules/eli_scraper.py"],

        "production_code_unmodified":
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
        "Overall P1-06J pre-patch checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06 MIXED-REPRESENTATION PRECEDENCE PATCH GATE:",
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
