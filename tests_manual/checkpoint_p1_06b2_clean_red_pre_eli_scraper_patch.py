from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06B2"
CHECKPOINT_NAME = "p1_06b2_clean_red_pre_eli_scraper_patch_20260816"
CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

P1_05_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_05d_offline_e2e_final_green_20260816"
)

B2_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06b2"
    / "content_validation_clean_red_contract.json"
)

B2_OUTPUT = (
    ROOT
    / "test_p1_06b2_output.txt"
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
        "71edcce44e4f4841899168d00024fae9e5be0926edac60ef4f74589de9313a8a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06a_eli_scraper_acquisition_anatomy.py":
        "f4f37c31fe26344afcc61a089ecc470067806ddbd0d6e0c53445249518cff1a9",
    "tests_manual/test_p1_06b_offline_content_validation_fail_closed_contract.py":
        "6fd033a065c8773c22730b292a2baebcc82322739110afff507b4a41a2272a7f",
    "tests_manual/test_p1_06b2_offline_content_validation_clean_red_contract.py":
        "620aea50338c89fcc7a7be900aaa6237691efaeebee2bef80e60fdd674a9792b",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",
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

    "tests_manual/test_p1_06a_eli_scraper_acquisition_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06a_eli_scraper_acquisition_anatomy.py",
    "tests_manual/test_p1_06b_offline_content_validation_fail_closed_contract.py":
        ROOT
        / "tests_manual"
        / "test_p1_06b_offline_content_validation_fail_closed_contract.py",
    "tests_manual/test_p1_06b2_offline_content_validation_clean_red_contract.py":
        ROOT
        / "tests_manual"
        / "test_p1_06b2_offline_content_validation_clean_red_contract.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",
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

    "tests_manual/test_p1_06a/eli_scraper_acquisition_anatomy.json",
    "tests_manual/test_p1_06b/content_validation_fail_closed_contract.json",
    "tests_manual/test_p1_06b2/content_validation_clean_red_contract.json",

    "test_p1_06a_output.txt",
    "test_p1_06b_output.txt",
    "test_p1_06b2_output.txt",
]

P1_05_FILES = [
    P1_05_CHECKPOINT / "MANIFEST.json",
    P1_05_CHECKPOINT / "SHA256SUMS.txt",
]

EXPECTED_INTENDED_RED = [
    "invalid_pdf_html_body_rejected",
    "invalid_formex_html_body_rejected",
    "scrape_all_manifest_downloads_failed_returns_none",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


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


def validate_b2_summary() -> dict:
    if not B2_SUMMARY.is_file():
        raise FileNotFoundError(B2_SUMMARY)

    summary = load_json(B2_SUMMARY)

    if not isinstance(summary, dict):
        raise RuntimeError("P1-06B2 summary is not a JSON object.")

    if summary.get("phase") != "P1-06B2":
        raise RuntimeError(
            f"Unexpected phase: {summary.get('phase')!r}"
        )

    if summary.get("clean_red") is not True:
        raise RuntimeError("P1-06B2 is not a clean RED.")

    if summary.get("unexpected_failures") != []:
        raise RuntimeError(
            f"Unexpected failures present: "
            f"{summary.get('unexpected_failures')!r}"
        )

    intended = summary.get("intended_red_failures")

    if intended != EXPECTED_INTENDED_RED:
        raise RuntimeError(
            f"Unexpected intended RED failures: {intended!r}"
        )

    failing = summary.get("failing_checks")

    if failing != EXPECTED_INTENDED_RED:
        raise RuntimeError(
            f"Unexpected failing checks: {failing!r}"
        )

    checks = summary.get("checks", {})

    if not isinstance(checks, dict):
        raise RuntimeError("P1-06B2 checks missing.")

    required_pass = {
        "all_initial_hashes_exact",
        "valid_pdf_control_accepted",
        "valid_xml_control_accepted",
        "fallback_zero_byte_all_formats_rejected",
        "fake_sessions_only",
        "production_hashes_unchanged",
        "production_code_unmodified",
        "network_not_used",
    }

    for name in required_pass:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"Required B2 PASS is not true: {name}"
            )

    for name in EXPECTED_INTENDED_RED:
        if checks.get(name) is not False:
            raise RuntimeError(
                f"Required B2 RED is not false: {name}"
            )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError("B2 says production was modified.")

    if summary.get("network_used") is not False:
        raise RuntimeError("B2 says network was used.")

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

    for path in P1_05_FILES:
        if not path.is_file():
            raise FileNotFoundError(
                f"P1-05 seal missing: {path}"
            )
        rows.append(path)

    unique = {}

    for path in rows:
        if path.is_relative_to(ROOT):
            key = rel(path)
        else:
            raise RuntimeError(
                f"Source outside project root: {path}"
            )

        unique[key] = path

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
        checkpoint_hash = digest(destination)

        if source_hash != checkpoint_hash:
            raise RuntimeError(
                f"Copy verification failed: {relative.as_posix()}"
            )

        copied.append(
            {
                "relative_path":
                    relative.as_posix(),
                "sha256":
                    checkpoint_hash,
                "size_bytes":
                    source.stat().st_size,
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
    print("P1-06B2 CLEAN RED PRE-PATCH CHECKPOINT")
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
    print("2. CLEAN RED SUMMARY VALIDATION")
    print("=" * 120)

    summary = validate_b2_summary()

    print("clean_red:", summary["clean_red"])
    print(
        "intended_red_failures:",
        summary["intended_red_failures"],
    )
    print(
        "unexpected_failures:",
        summary["unexpected_failures"],
    )
    print("network_used:", summary["network_used"])
    print(
        "production_code_modified:",
        summary["production_code_modified"],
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
            "Hash-gated project files changed during checkpoint creation."
        )

    if verification_failures:
        raise RuntimeError(
            f"Checkpoint copy verification failed: "
            f"{verification_failures}"
        )

    manifest = {
        "phase": PHASE,
        "status": "CLEAN RED / PRE-PATCH",
        "checkpoint_name": CHECKPOINT_NAME,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),

        "frozen_pre_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],
            "rts_download_sha256":
                EXPECTED_HASHES["modules/rts_download.py"],
            "p1_05_manifest_sha256":
                EXPECTED_HASHES["P1-05/MANIFEST.json"],
            "p1_05_sha256sums_sha256":
                EXPECTED_HASHES["P1-05/SHA256SUMS.txt"],
        },

        "clean_red_contract": {
            "positive_controls": [
                "valid_pdf_control_accepted",
                "valid_xml_control_accepted",
                "fallback_zero_byte_all_formats_rejected",
            ],
            "intended_product_reds":
                EXPECTED_INTENDED_RED,
            "unexpected_failures": [],
            "network_used": False,
            "production_code_modified": False,
        },

        "b2_summary": {
            "path":
                "tests_manual/test_p1_06b2/"
                "content_validation_clean_red_contract.json",
            "sha256":
                digest(B2_SUMMARY),
        },

        "b2_output": {
            "path": "test_p1_06b2_output.txt",
            "sha256": digest(B2_OUTPUT),
        },

        "hash_gates": final_hashes,

        "checkpoint": {
            "copied_files": len(copied),
            "verification_failures":
                verification_failures,
            "sha256sums_file":
                "SHA256SUMS.txt",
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

        "clean_red_true":
            summary.get("clean_red") is True,

        "three_intended_reds_exact":
            summary.get("intended_red_failures")
            == EXPECTED_INTENDED_RED,

        "unexpected_failures_0":
            summary.get("unexpected_failures") == [],

        "checkpoint_verification_failures_0":
            not verification_failures,

        "production_code_unmodified":
            summary.get("production_code_modified") is False,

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
        "Overall P1-06B2 pre-patch checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06 PATCH GATE:",
        "READY"
        if overall
        else "NOT READY",
    )
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
