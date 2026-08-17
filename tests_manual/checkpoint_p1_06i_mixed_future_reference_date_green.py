from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06I"
CHECKPOINT_NAME = "p1_06i_mixed_future_reference_date_green_20260816"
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

P1_06H2_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06h2_mixed_future_clean_red_pre_patch_20260816"
)

I_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06i"
    / "mixed_future_reference_date_post_patch_green_gate.json"
)

I_OUTPUT = ROOT / "test_p1_06i_output.txt"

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

    "tests_manual/test_p1_06h_mixed_original_consolidated_anatomy.py":
        "55fb043eb41c3d09a8ce787b23c0d9cd43945dc445220a959b48100da60d25ac",
    "tests_manual/test_p1_06h2_mixed_future_reference_date_clean_red.py":
        "70d43d67d51bd5386f3183eca49c8eefabd0a4c6e3f6f706c760c5c677a83f05",
    "tests_manual/apply_p1_06i_mixed_future_reference_date_filter_patch.py":
        "22fa4ce1667986bae17e786d058c15c2e7686eba32bbd75d616a404cb7e279ba",
    "tests_manual/test_p1_06i_post_patch_mixed_future_reference_date_green_gate.py":
        "cca0e26e18bbc167d6081d27b91e1402989f0d52f4967028bb513d8a504e6c44",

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

    "P1-06H2-PREPATCH/MANIFEST.json":
        "a8c0edc9d3c8fc64ced058fda006c39a27b69a2bd6ebbc5a4ae359b93aae4aba",
    "P1-06H2-PREPATCH/SHA256SUMS.txt":
        "79b19525d0d0d75448eedc6fe4dca3a2b1919c6b425099ef0dcf15d6ccc6dfbb",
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

    "tests_manual/test_p1_06h_mixed_original_consolidated_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06h_mixed_original_consolidated_anatomy.py",
    "tests_manual/test_p1_06h2_mixed_future_reference_date_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06h2_mixed_future_reference_date_clean_red.py",
    "tests_manual/apply_p1_06i_mixed_future_reference_date_filter_patch.py":
        ROOT / "tests_manual" / "apply_p1_06i_mixed_future_reference_date_filter_patch.py",
    "tests_manual/test_p1_06i_post_patch_mixed_future_reference_date_green_gate.py":
        ROOT / "tests_manual" / "test_p1_06i_post_patch_mixed_future_reference_date_green_gate.py",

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

    "P1-06H2-PREPATCH/MANIFEST.json":
        P1_06H2_PREPATCH / "MANIFEST.json",
    "P1-06H2-PREPATCH/SHA256SUMS.txt":
        P1_06H2_PREPATCH / "SHA256SUMS.txt",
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

    "tests_manual/test_p1_06h/mixed_original_consolidated_anatomy.json",
    "tests_manual/test_p1_06h2/mixed_future_reference_date_clean_red.json",
    "tests_manual/test_p1_06i/mixed_future_reference_date_post_patch_green_gate.json",

    "test_p1_06h_output.txt",
    "test_p1_06h2_output.txt",
    "checkpoint_p1_06h2_output.txt",
    "apply_p1_06i_output.txt",
    "test_p1_06i_output.txt",
]

SEAL_PATHS = [
    P1_05_CHECKPOINT / "MANIFEST.json",
    P1_05_CHECKPOINT / "SHA256SUMS.txt",
    P1_06C_CHECKPOINT / "MANIFEST.json",
    P1_06C_CHECKPOINT / "SHA256SUMS.txt",
    P1_06G_CHECKPOINT / "MANIFEST.json",
    P1_06G_CHECKPOINT / "SHA256SUMS.txt",
    P1_06H2_PREPATCH / "MANIFEST.json",
    P1_06H2_PREPATCH / "SHA256SUMS.txt",
]

REQUIRED_GREEN_CHECKS = [
    "all_initial_hashes_exact",
    "mixed_future_without_in_force_filtered",
    "mixed_future_marked_in_force_filtered",
    "filtered_future_not_sent_to_in_force_check",
    "single_future_still_excluded",
    "mixed_past_in_force_control_preserved",
    "mixed_oj_in_force_control_preserved",
    "mixed_none_legacy_order_dependence_preserved",
    "mixed_both_legacy_order_dependence_preserved",
    "p1_06g_unique_in_force_all_dated_preserved",
    "p1_06g_multiple_in_force_latest_preserved",
    "p1_06g_none_in_force_latest_preserved",
    "p1_06g_future_all_dated_excluded",
    "p1_06c_valid_pdf_still_accepted",
    "p1_06c_valid_xml_still_accepted",
    "p1_06c_html_as_pdf_still_rejected",
    "p1_06c_html_as_xml_still_rejected",
    "all_scenarios_exception_free",
    "production_hashes_unchanged_during_gate",
    "fake_sessions_only",
    "production_code_unmodified_during_gate",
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
    if not I_SUMMARY.is_file():
        raise FileNotFoundError(I_SUMMARY)

    summary = load_json(I_SUMMARY)

    if summary.get("phase") != "P1-06I":
        raise RuntimeError(
            f"Unexpected phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_green") is not True:
        raise RuntimeError(
            "P1-06I summary is not GREEN."
        )

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"P1-06I failing checks: "
            f"{summary.get('failing_checks')!r}"
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06I says network was used."
        )

    if (
        summary.get("production_code_modified_during_gate")
        is not False
    ):
        raise RuntimeError(
            "P1-06I says production changed during gate."
        )

    checks = summary.get("checks", {})

    for name in REQUIRED_GREEN_CHECKS:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"Required GREEN check is not true: {name}"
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
        "P1-06I MIXED-FUTURE REFERENCE-DATE GREEN CHECKPOINT"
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
            "MIXED-FUTURE REFERENCE-DATE CONTRACT GREEN / FROZEN",
        "checkpoint_name": CHECKPOINT_NAME,
        "created_at_utc":
            datetime.now(timezone.utc).isoformat(),

        "frozen_post_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],
            "prepatch_eli_scraper_sha256":
                "297fa0e62f583d2ef9e3795c6485adbf7121b9eafc146a992b6383c49737f3a3",
            "patch_applicator_sha256":
                EXPECTED_HASHES[
                    "tests_manual/apply_p1_06i_mixed_future_reference_date_filter_patch.py"
                ],
            "post_patch_gate_sha256":
                EXPECTED_HASHES[
                    "tests_manual/test_p1_06i_post_patch_mixed_future_reference_date_green_gate.py"
                ],
        },

        "closed_contract": [
            "reference_date is a hard upper bound for explicitly dated resources",
            "future dated resources are removed before mixed/legacy selection",
            "future dated resources are not sent to is_in_force_eli after filtering",
            "single future dated resource remains excluded",
            "P1-06G all-dated chronological behavior remains GREEN",
            "P1-06C PDF/XML content-validation core remains GREEN",
        ],

        "explicitly_not_closed": [
            "general OJ versus consolidated precedence",
            "mixed eligible-resource order invariance",
            "original versus consolidated semantics",
            "is_in_force_eli missing-meta semantics",
            "language validation",
            "RDF acquisition",
            "retry/backoff behavior",
            "cache semantics",
            "OJ fallback semantics",
            "explicit acquisition status model",
            "rts_download delegation",
        ],

        "regression_scope_preserved": {
            "mixed_none_legacy_order_dependence":
                True,
            "mixed_both_in_force_legacy_order_dependence":
                True,
            "general_oj_vs_consolidated_precedence_changed":
                False,
        },

        "green_summary": {
            "path":
                "tests_manual/test_p1_06i/"
                "mixed_future_reference_date_post_patch_green_gate.json",
            "sha256": digest(I_SUMMARY),
        },

        "green_output": {
            "path": "test_p1_06i_output.txt",
            "sha256": digest(I_OUTPUT),
        },

        "prepatch_checkpoint": {
            "manifest_sha256":
                EXPECTED_HASHES[
                    "P1-06H2-PREPATCH/MANIFEST.json"
                ],
            "sha256sums_sha256":
                EXPECTED_HASHES[
                    "P1-06H2-PREPATCH/SHA256SUMS.txt"
                ],
        },

        "p1_06g_frozen_checkpoint": {
            "manifest_sha256":
                EXPECTED_HASHES["P1-06G/MANIFEST.json"],
            "sha256sums_sha256":
                EXPECTED_HASHES["P1-06G/SHA256SUMS.txt"],
        },

        "hash_gates": final_hashes,

        "checkpoint": {
            "copied_files": len(copied),
            "verification_failures": verification_failures,
            "sha256sums_file": "SHA256SUMS.txt",
        },

        "files": copied,

        "production_code_modified_during_checkpoint": False,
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

        "green_summary_phase_exact":
            summary.get("phase") == "P1-06I",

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

        "production_code_unmodified_during_checkpoint":
            True,

        "network_not_used":
            summary.get("network_used") is False,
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
        "Overall P1-06I checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06I MIXED-FUTURE REFERENCE-DATE CONTRACT:",
        "CLOSED / GREEN / FROZEN"
        if overall
        else "NOT CLOSED",
    )
    print("P1-06 OVERALL: IN PROGRESS")
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
