from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06G"
CHECKPOINT_NAME = "p1_06g_chronological_selection_green_20260816"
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

P1_06F_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06f_chronological_selection_clean_red_pre_patch_20260816"
)

G2_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06g2"
    / "chronological_selection_post_patch_green_gate.json"
)

G2_OUTPUT = ROOT / "test_p1_06g2_output.txt"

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
        "297fa0e62f583d2ef9e3795c6485adbf7121b9eafc146a992b6383c49737f3a3",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06d_eli_resolution_version_selection_anatomy.py":
        "d48d923775e6f34fd4672e42c35879b85ed33b9a05867c69f096ac6651078310",
    "tests_manual/test_p1_06e_eli_version_selection_order_invariance_clean_red.py":
        "499bad2dc9db63a5df1ae5d9a8c00edcc517de6fb9dad69f54b553c314828a00",
    "tests_manual/test_p1_06f_eli_chronological_reference_date_selection_clean_red.py":
        "2e9e6e71a899775f1511a90b73ae8a29515e4d96468bd74c170641ec79da3751",
    "tests_manual/apply_p1_06g_chronological_eli_version_selection_patch.py":
        "2ef8517e5e3a5efb694ca2aac9284cea95289191bbf5b6f7512ade6fa28ca867",
    "tests_manual/test_p1_06g_post_patch_chronological_selection_green_gate.py":
        "ec3a6a9c7912991a4078ab9b788464c62f15206b757c68fa34768e6d45da02ae",
    "tests_manual/test_p1_06g2_corrected_post_patch_chronological_selection_green_gate.py":
        "ac4dc9fd745cef5aa02b670b34045ae5bcd4f44b3ad3dcf6dae3aa3a4311d716",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",

    "P1-06C/MANIFEST.json":
        "18b595a4d8cfe19bf464eea91d3439f25cf2fb1b7812082e0a8ccb19be6d758f",
    "P1-06C/SHA256SUMS.txt":
        "254197ee4d7980c3f8f26f7039c75b3c3701edca3ba3dc27b2efbed599d4a081",

    "P1-06F-PREPATCH/MANIFEST.json":
        "e944c159f8d9f0043df6980ee1fc68f58f8a89a64e136910b069bc5a99068c4d",
    "P1-06F-PREPATCH/SHA256SUMS.txt":
        "256d9060a7376ed66d002da548e426dbda6cf609f80c95d4820498e90c583615",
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

    "tests_manual/test_p1_06d_eli_resolution_version_selection_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06d_eli_resolution_version_selection_anatomy.py",
    "tests_manual/test_p1_06e_eli_version_selection_order_invariance_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06e_eli_version_selection_order_invariance_clean_red.py",
    "tests_manual/test_p1_06f_eli_chronological_reference_date_selection_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06f_eli_chronological_reference_date_selection_clean_red.py",
    "tests_manual/apply_p1_06g_chronological_eli_version_selection_patch.py":
        ROOT / "tests_manual" / "apply_p1_06g_chronological_eli_version_selection_patch.py",
    "tests_manual/test_p1_06g_post_patch_chronological_selection_green_gate.py":
        ROOT / "tests_manual" / "test_p1_06g_post_patch_chronological_selection_green_gate.py",
    "tests_manual/test_p1_06g2_corrected_post_patch_chronological_selection_green_gate.py":
        ROOT / "tests_manual" / "test_p1_06g2_corrected_post_patch_chronological_selection_green_gate.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06C/MANIFEST.json":
        P1_06C_CHECKPOINT / "MANIFEST.json",
    "P1-06C/SHA256SUMS.txt":
        P1_06C_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06F-PREPATCH/MANIFEST.json":
        P1_06F_PREPATCH / "MANIFEST.json",
    "P1-06F-PREPATCH/SHA256SUMS.txt":
        P1_06F_PREPATCH / "SHA256SUMS.txt",
}

MANDATORY_RELATIVE_PATHS = [
    "main.py",
    "config.py",
    "modules/chunking.py",
    "modules/legal_addresses.py",
    "modules/xml_parser.py",
    "modules/eli_scraper.py",
    "modules/rts_download.py",

    "tests_manual/test_p1_06d_eli_resolution_version_selection_anatomy.py",
    "tests_manual/test_p1_06e_eli_version_selection_order_invariance_clean_red.py",
    "tests_manual/test_p1_06f_eli_chronological_reference_date_selection_clean_red.py",
    "tests_manual/apply_p1_06g_chronological_eli_version_selection_patch.py",
    "tests_manual/test_p1_06g_post_patch_chronological_selection_green_gate.py",
    "tests_manual/test_p1_06g2_corrected_post_patch_chronological_selection_green_gate.py",

    "tests_manual/test_p1_06d/eli_resolution_version_selection_anatomy.json",
    "tests_manual/test_p1_06e/eli_selection_order_invariance_clean_red.json",
    "tests_manual/test_p1_06f/eli_chronological_reference_date_selection_clean_red.json",
    "tests_manual/test_p1_06g/chronological_selection_post_patch_green_gate.json",
    "tests_manual/test_p1_06g2/chronological_selection_post_patch_green_gate.json",

    "test_p1_06d_output.txt",
    "test_p1_06e_output.txt",
    "test_p1_06f_output.txt",
    "checkpoint_p1_06f_output.txt",
    "apply_p1_06g_output.txt",
    "test_p1_06g_output.txt",
    "test_p1_06g2_output.txt",
]

P1_05_SEALS = [
    P1_05_CHECKPOINT / "MANIFEST.json",
    P1_05_CHECKPOINT / "SHA256SUMS.txt",
]

P1_06C_SEALS = [
    P1_06C_CHECKPOINT / "MANIFEST.json",
    P1_06C_CHECKPOINT / "SHA256SUMS.txt",
]

P1_06F_PREPATCH_SEALS = [
    P1_06F_PREPATCH / "MANIFEST.json",
    P1_06F_PREPATCH / "SHA256SUMS.txt",
]

REQUIRED_GREEN_CHECKS = [
    "all_initial_hashes_exact",
    "one_in_force_all_permutations_latest_expected",
    "multiple_in_force_all_permutations_latest_expected",
    "none_in_force_all_permutations_latest_expected",
    "future_version_excluded_all_permutations",
    "single_past_dated_resource_returned",
    "single_future_dated_resource_excluded",
    "single_undated_legacy_shortcut_preserved",
    "mixed_undated_legacy_fallback_preserved",
    "mixed_undated_legacy_in_force_preference_preserved",
    "p1_06c_valid_pdf_still_accepted",
    "p1_06c_valid_xml_still_accepted",
    "p1_06c_html_as_pdf_still_rejected",
    "p1_06c_html_as_xml_still_rejected",
    "production_hashes_unchanged_during_gate",
    "fake_sessions_only",
    "production_code_unmodified_during_gate",
    "network_not_used",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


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
    if not G2_SUMMARY.is_file():
        raise FileNotFoundError(G2_SUMMARY)

    summary = load_json(G2_SUMMARY)

    if not isinstance(summary, dict):
        raise RuntimeError(
            "P1-06G2 summary is not a JSON object."
        )

    if summary.get("phase") != "P1-06G2":
        raise RuntimeError(
            f"Unexpected phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_green") is not True:
        raise RuntimeError(
            "P1-06G2 summary is not GREEN."
        )

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"P1-06G2 failing checks: "
            f"{summary.get('failing_checks')!r}"
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06G2 says network was used."
        )

    if (
        summary.get("production_code_modified_during_gate")
        is not False
    ):
        raise RuntimeError(
            "P1-06G2 says production changed during the gate."
        )

    checks = summary.get("checks")

    if not isinstance(checks, dict):
        raise RuntimeError(
            "P1-06G2 checks missing."
        )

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

    for path in (
        P1_05_SEALS
        + P1_06C_SEALS
        + P1_06F_PREPATCH_SEALS
    ):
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
    print("P1-06G CHRONOLOGICAL VERSION-SELECTION GREEN CHECKPOINT")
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
        "status": "CHRONOLOGICAL SELECTION CONTRACT GREEN / FROZEN",
        "checkpoint_name": CHECKPOINT_NAME,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),

        "frozen_post_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],
            "prepatch_eli_scraper_sha256":
                "c2cb50e4554e243b8c31c2297a64161b09c8a5aee5b224cf880c4f9128f6498a",
            "patch_applicator_sha256":
                EXPECTED_HASHES[
                    "tests_manual/apply_p1_06g_chronological_eli_version_selection_patch.py"
                ],
            "g_buggy_gate_sha256":
                EXPECTED_HASHES[
                    "tests_manual/test_p1_06g_post_patch_chronological_selection_green_gate.py"
                ],
            "g2_corrected_gate_sha256":
                EXPECTED_HASHES[
                    "tests_manual/test_p1_06g2_corrected_post_patch_chronological_selection_green_gate.py"
                ],
        },

        "closed_contract": {
            "dated_resources": [
                "selection independent of page/resource order",
                "latest eligible in-force resource preferred",
                "latest eligible dated resource used when none is in-force",
                "resource dates after reference_date excluded",
                "single dated future resource excluded",
            ],
            "compatibility_preserved": [
                "single undated resource legacy shortcut",
                "mixed dated/undated legacy fallback",
                "mixed dated/undated legacy in-force preference",
                "P1-06C PDF/XML content-validation core",
            ],
        },

        "explicitly_not_closed": [
            "original versus consolidated semantics for mixed/undated resources",
            "is_in_force_eli missing-meta semantics",
            "ELI type mapping completeness",
            "redirect semantics",
            "language validation",
            "RDF acquisition",
            "retry/backoff behavior",
            "cache semantics",
            "OJ fallback semantics",
            "explicit acquisition status model",
            "rts_download delegation",
        ],

        "harness_history": {
            "p1_06g_initial_gate": {
                "status": "HARNESS RED / PRODUCT FUNCTIONALLY GREEN",
                "reason":
                    "Assertion stored production_code_modified_during_gate=False "
                    "inside a dictionary where True means PASS.",
                "sha256":
                    EXPECTED_HASHES[
                        "tests_manual/test_p1_06g_post_patch_chronological_selection_green_gate.py"
                    ],
            },
            "p1_06g2_corrected_gate": {
                "status": "GREEN",
                "correction":
                    "Oracle-only correction: positive assertion "
                    "production_code_unmodified_during_gate=True.",
                "sha256":
                    EXPECTED_HASHES[
                        "tests_manual/test_p1_06g2_corrected_post_patch_chronological_selection_green_gate.py"
                    ],
            },
        },

        "green_summary": {
            "path":
                "tests_manual/test_p1_06g2/"
                "chronological_selection_post_patch_green_gate.json",
            "sha256": digest(G2_SUMMARY),
        },

        "green_output": {
            "path": "test_p1_06g2_output.txt",
            "sha256": digest(G2_OUTPUT),
        },

        "prepatch_checkpoint": {
            "manifest_sha256":
                EXPECTED_HASHES["P1-06F-PREPATCH/MANIFEST.json"],
            "sha256sums_sha256":
                EXPECTED_HASHES["P1-06F-PREPATCH/SHA256SUMS.txt"],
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
            summary.get("phase") == "P1-06G2",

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
        "Overall P1-06G checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06G CHRONOLOGICAL-SELECTION CONTRACT:",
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
