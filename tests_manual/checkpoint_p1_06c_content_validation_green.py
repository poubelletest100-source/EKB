from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06C"
CHECKPOINT_NAME = "p1_06c_content_validation_green_20260816"
CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

P1_05_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_05d_offline_e2e_final_green_20260816"
)

P1_06_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06b2_clean_red_pre_eli_scraper_patch_20260816"
)

C_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06c"
    / "content_validation_post_patch_green_gate.json"
)

C_OUTPUT = ROOT / "test_p1_06c_output.txt"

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
        "c2cb50e4554e243b8c31c2297a64161b09c8a5aee5b224cf880c4f9128f6498a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06a_eli_scraper_acquisition_anatomy.py":
        "f4f37c31fe26344afcc61a089ecc470067806ddbd0d6e0c53445249518cff1a9",
    "tests_manual/test_p1_06b_offline_content_validation_fail_closed_contract.py":
        "6fd033a065c8773c22730b292a2baebcc82322739110afff507b4a41a2272a7f",
    "tests_manual/test_p1_06b2_offline_content_validation_clean_red_contract.py":
        "620aea50338c89fcc7a7be900aaa6237691efaeebee2bef80e60fdd674a9792b",
    "tests_manual/apply_p1_06c_eli_scraper_content_validation_patch.py":
        "770df92508f0f1a0cec94169d1f7637306c4eae102ebf4a8240766215dbda31c",
    "tests_manual/test_p1_06c_post_patch_content_validation_green_gate.py":
        "76dd976b552cf2cff99405f55e94e235e25653f5691bbe3b4789e9ddbb026635",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",

    "P1-06-PREPATCH/MANIFEST.json":
        "d5f188e41a54f588e7eb99f1cc0c6f066f8a3b024e22b01d583c5f6506c5ae25",
    "P1-06-PREPATCH/SHA256SUMS.txt":
        "acb0f58166e01e681c84e47a6d082ca5b1877fa06b2e1f387fca708a8693d11b",
}

HASH_PATHS = {
    "main.py": ROOT / "main.py",
    "config.py": ROOT / "config.py",
    "modules/chunking.py": ROOT / "modules" / "chunking.py",
    "modules/legal_addresses.py": ROOT / "modules" / "legal_addresses.py",
    "modules/xml_parser.py": ROOT / "modules" / "xml_parser.py",
    "modules/eli_scraper.py": ROOT / "modules" / "eli_scraper.py",
    "modules/rts_download.py": ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06a_eli_scraper_acquisition_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06a_eli_scraper_acquisition_anatomy.py",
    "tests_manual/test_p1_06b_offline_content_validation_fail_closed_contract.py":
        ROOT / "tests_manual" / "test_p1_06b_offline_content_validation_fail_closed_contract.py",
    "tests_manual/test_p1_06b2_offline_content_validation_clean_red_contract.py":
        ROOT / "tests_manual" / "test_p1_06b2_offline_content_validation_clean_red_contract.py",
    "tests_manual/apply_p1_06c_eli_scraper_content_validation_patch.py":
        ROOT / "tests_manual" / "apply_p1_06c_eli_scraper_content_validation_patch.py",
    "tests_manual/test_p1_06c_post_patch_content_validation_green_gate.py":
        ROOT / "tests_manual" / "test_p1_06c_post_patch_content_validation_green_gate.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06-PREPATCH/MANIFEST.json":
        P1_06_PREPATCH / "MANIFEST.json",
    "P1-06-PREPATCH/SHA256SUMS.txt":
        P1_06_PREPATCH / "SHA256SUMS.txt",
}

MANDATORY_RELATIVE_PATHS = [
    "main.py",
    "config.py",
    "modules/chunking.py",
    "modules/legal_addresses.py",
    "modules/xml_parser.py",
    "modules/eli_scraper.py",
    "modules/rts_download.py",

    "tests_manual/test_p1_06a_eli_scraper_acquisition_anatomy.py",
    "tests_manual/test_p1_06b_offline_content_validation_fail_closed_contract.py",
    "tests_manual/test_p1_06b2_offline_content_validation_clean_red_contract.py",
    "tests_manual/apply_p1_06c_eli_scraper_content_validation_patch.py",
    "tests_manual/test_p1_06c_post_patch_content_validation_green_gate.py",

    "tests_manual/test_p1_06a/eli_scraper_acquisition_anatomy.json",
    "tests_manual/test_p1_06b/content_validation_fail_closed_contract.json",
    "tests_manual/test_p1_06b2/content_validation_clean_red_contract.json",
    "tests_manual/test_p1_06c/content_validation_post_patch_green_gate.json",

    "test_p1_06a_output.txt",
    "test_p1_06b_output.txt",
    "test_p1_06b2_output.txt",
    "checkpoint_p1_06b2_output.txt",
    "apply_p1_06c_output.txt",
    "test_p1_06c_output.txt",
]

P1_05_SEALS = [
    P1_05_CHECKPOINT / "MANIFEST.json",
    P1_05_CHECKPOINT / "SHA256SUMS.txt",
]

P1_06_PREPATCH_SEALS = [
    P1_06_PREPATCH / "MANIFEST.json",
    P1_06_PREPATCH / "SHA256SUMS.txt",
]

REQUIRED_GREEN_CHECKS = [
    "all_initial_hashes_exact",
    "valid_pdf_control_accepted",
    "valid_xml_control_accepted",
    "valid_formex_zip_control_accepted",
    "invalid_pdf_html_header_rejected",
    "invalid_pdf_html_body_even_with_pdf_header_rejected",
    "invalid_formex_html_header_rejected",
    "invalid_formex_html_body_even_with_xml_header_rejected",
    "fallback_zero_byte_all_formats_rejected",
    "scrape_all_manifest_downloads_failed_returns_none",
    "partial_manifest_success_remains_success",
    "fake_sessions_only",
    "production_hashes_unchanged_during_gate",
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
    if not C_SUMMARY.is_file():
        raise FileNotFoundError(C_SUMMARY)

    summary = load_json(C_SUMMARY)

    if not isinstance(summary, dict):
        raise RuntimeError("P1-06C summary is not a JSON object.")

    if summary.get("phase") != PHASE:
        raise RuntimeError(
            f"Unexpected phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_green") is not True:
        raise RuntimeError("P1-06C summary is not GREEN.")

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"P1-06C failing checks: {summary.get('failing_checks')!r}"
        )

    if summary.get("network_used") is not False:
        raise RuntimeError("P1-06C says network was used.")

    if summary.get("production_code_modified_during_gate") is not False:
        raise RuntimeError(
            "P1-06C says production changed during the gate."
        )

    checks = summary.get("checks")

    if not isinstance(checks, dict):
        raise RuntimeError("P1-06C checks missing.")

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

    for path in P1_05_SEALS + P1_06_PREPATCH_SEALS:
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

        shutil.copy2(
            source,
            destination,
        )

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
        path = CHECKPOINT_DIR / Path(row["relative_path"])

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
    print("P1-06C CONTENT-VALIDATION GREEN CHECKPOINT")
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
            f"Checkpoint verification failures: {verification_failures}"
        )

    manifest = {
        "phase": PHASE,
        "status": "CONTENT VALIDATION CONTRACT GREEN / FROZEN",
        "checkpoint_name": CHECKPOINT_NAME,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),

        "scope": {
            "closed_contract": [
                "reject HTML error content masquerading as PDF",
                "reject HTML error content masquerading as FORMEX/XML",
                "fail closed when every manifestation download fails",
                "preserve valid PDF/XML/FORMEX ZIP downloads",
                "preserve zero-byte fallback rejection",
                "preserve partial-manifestation success semantics",
            ],
            "not_closed": [
                "CELEX to ELI resolution",
                "latest consolidated selection",
                "original versus consolidated semantics",
                "language validation",
                "redirect handling",
                "RDF acquisition",
                "retry/backoff policy",
                "cache semantics",
                "OJ fallback semantics",
                "explicit acquisition status model",
                "rts_download delegation",
            ],
        },

        "frozen_post_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],
            "prepatch_eli_scraper_sha256":
                "71edcce44e4f4841899168d00024fae9e5be0926edac60ef4f74589de9313a8a",
            "patch_applicator_sha256":
                EXPECTED_HASHES[
                    "tests_manual/apply_p1_06c_eli_scraper_content_validation_patch.py"
                ],
            "green_gate_sha256":
                EXPECTED_HASHES[
                    "tests_manual/test_p1_06c_post_patch_content_validation_green_gate.py"
                ],
        },

        "green_contract": {
            "checks": REQUIRED_GREEN_CHECKS,
            "failing_checks": [],
            "network_used": False,
            "production_code_modified_during_gate": False,
        },

        "green_summary": {
            "path":
                "tests_manual/test_p1_06c/"
                "content_validation_post_patch_green_gate.json",
            "sha256":
                digest(C_SUMMARY),
        },

        "green_output": {
            "path": "test_p1_06c_output.txt",
            "sha256": digest(C_OUTPUT),
        },

        "prepatch_checkpoint": {
            "manifest_sha256":
                EXPECTED_HASHES["P1-06-PREPATCH/MANIFEST.json"],
            "sha256sums_sha256":
                EXPECTED_HASHES["P1-06-PREPATCH/SHA256SUMS.txt"],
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
        "Overall P1-06C checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06C CONTENT-VALIDATION CONTRACT:",
        "CLOSED / GREEN / FROZEN"
        if overall
        else "NOT CLOSED",
    )
    print(
        "P1-06 OVERALL:",
        "IN PROGRESS",
    )
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
