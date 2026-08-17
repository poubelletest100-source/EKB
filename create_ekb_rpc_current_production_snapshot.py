from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile


ROOT = Path.cwd()

EXPECTED_CRITICAL = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "0cad94c76b90e2d09f93917fc304e4ae25c01e5c6ebb9a7e13c58712bf59c886",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "modules/confluencer.py":
        "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952",
}

EXPECTED_OPTIONAL = {
    "data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_pre_recovery.bak":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f_d7/distinct_post_patch_space_unique_title_behavioral_green.json":
        "9ba5d436d3a319ba900fc66398ab5565a62115c89338561ca3773d6050e7ac56",
    "tests_manual/test_p1_07c4f_d8/runs/20260817T014027.614371Z_real_partial_c4f_recovery_eligibility.json":
        "c2f1dfad4e61c7bb419498e18dcb19cd9b9496baefb660d2c4ad49f2483d9327",
    "tests_manual/test_p1_07c4f_d9/runs/20260817T014745.255280Z_guarded_real_partial_c4f_recovery.json":
        "d77b0994aa01cf1dc0365d9c2f468521a467be2b4bfe0e65293430aa2a3d958b",
    "tests_manual/test_p1_07c4f_d9/real_recovery_journal.json":
        "3393e3c1c1e66a992ef425b101c6291b6bcba4c4d252c56c1fd14158dc017437",
}

CERTIFICATION_FILES = [
    "tests_manual/test_p1_07c4f_d4_full_stage4_space_unique_title_strategy_audit.py",
    "tests_manual/test_p1_07c4f_d5_distinct_local_space_unique_title_contract_red.py",
    "tests_manual/apply_p1_07c4f_d6_guarded_space_unique_visible_title_patch.py",
    "tests_manual/test_p1_07c4f_d6/guarded_space_unique_title_patch_evidence.json",
    "tests_manual/test_p1_07c4f_d7_distinct_post_patch_space_unique_title_behavioral_green.py",
    "tests_manual/test_p1_07c4f_d7/distinct_post_patch_space_unique_title_behavioral_green.json",
    "tests_manual/test_p1_07c4f_d8_real_readonly_recovery_eligibility_and_temp_state_migration.py",
    "tests_manual/test_p1_07c4f_d8/runs/20260817T014027.614371Z_real_partial_c4f_recovery_eligibility.json",
    "tests_manual/test_p1_07c4f_d9_guarded_real_partial_c4f_recovery.py",
    "tests_manual/test_p1_07c4f_d9/runs/20260817T014745.255280Z_guarded_real_partial_c4f_recovery.json",
    "tests_manual/test_p1_07c4f_d9/real_recovery_journal.json",
    "tests_manual/test_p1_07c4f/real_publication_state.json",
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_pre_recovery.bak",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt",
]

ROOT_METADATA_PATTERNS = [
    "README*",
    "requirements*.txt",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "tox.ini",
    "pytest.ini",
    ".gitignore",
]

FORBIDDEN_BASENAMES = {
    ".env",
    ".env.local",
    ".env.production",
    "credentials.json",
    "secrets.json",
    "token.txt",
    "password.txt",
}

FORBIDDEN_PARTS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def safe_to_include(path: Path) -> bool:
    r = path.relative_to(ROOT)
    if any(part in FORBIDDEN_PARTS for part in r.parts):
        return False
    if path.name.lower() in FORBIDDEN_BASENAMES:
        return False
    lower = path.name.lower()
    if lower.startswith(".env"):
        return False
    if any(word in lower for word in ("credential", "apikey", "api_key", "secret", "token", "password")):
        return False
    return path.is_file()


def verify_exact(path_str: str, expected: str, required: bool) -> dict:
    path = ROOT / path_str
    if not path.is_file():
        if required:
            raise SystemExit(f"ABORT: required production file missing: {path_str}")
        return {
            "path": path_str,
            "present": False,
            "expected_sha256": expected,
            "actual_sha256": None,
            "match": None,
        }

    actual = digest(path)
    if required and actual != expected:
        raise SystemExit(
            f"ABORT: critical hash mismatch for {path_str}\n"
            f"expected: {expected}\n"
            f"actual:   {actual}"
        )

    return {
        "path": path_str,
        "present": True,
        "expected_sha256": expected,
        "actual_sha256": actual,
        "match": actual == expected,
    }


def collect_files() -> list[Path]:
    files: dict[str, Path] = {}

    # Core executable code.
    for name in ("main.py", "config.py"):
        p = ROOT / name
        if safe_to_include(p):
            files[rel(p)] = p

    modules = ROOT / "modules"
    if modules.is_dir():
        for p in modules.rglob("*.py"):
            if safe_to_include(p) and ".bak" not in p.name:
                files[rel(p)] = p

    # Project metadata / dependency declarations.
    for pattern in ROOT_METADATA_PATTERNS:
        for p in ROOT.glob(pattern):
            if safe_to_include(p):
                files[rel(p)] = p

    # Small production scope input, if present.
    p = ROOT / "data" / "RTS_links.xlsx"
    if safe_to_include(p):
        files[rel(p)] = p

    # Current certification/recovery chain only; no huge Stage3/Stage4 worktrees.
    for path_str in CERTIFICATION_FILES:
        p = ROOT / path_str
        if safe_to_include(p):
            files[rel(p)] = p

    return [files[k] for k in sorted(files)]


def main() -> int:
    root_name = ROOT.name
    if not (ROOT / "modules").is_dir():
        raise SystemExit(
            "ABORT: run this script from the EKB_rpc project root "
            "(the directory containing modules/, main.py and config.py)."
        )

    critical = {
        k: verify_exact(k, v, True)
        for k, v in EXPECTED_CRITICAL.items()
    }

    optional = {
        k: verify_exact(k, v, False)
        for k, v in EXPECTED_OPTIONAL.items()
    }

    files = collect_files()
    if not files:
        raise SystemExit("ABORT: no files selected for snapshot.")

    file_rows = []
    for p in files:
        file_rows.append({
            "path": rel(p),
            "size": p.stat().st_size,
            "sha256": digest(p),
        })

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    zip_name = f"EKB_rpc_PRODUCTION_CURRENT_20260817_{timestamp}.zip"
    zip_path = ROOT / zip_name

    manifest = {
        "snapshot_type": "EKB_rpc current production code + certification state",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "project_root_name": root_name,
        "production_status_at_snapshot": {
            "confluencer_local_behavioral_certification": "GREEN_D7",
            "real_recovery_eligibility": "GREEN_D8",
            "real_recovery_D9": "RED_AT_FIRST_PUT_HTTP_400_BEFORE_STATE_MIGRATION_OR_ARTICLE_CREATION",
            "production_confluencer_sha256":
                EXPECTED_CRITICAL["modules/confluencer.py"],
            "c4f_checkpoint_expected_sha256":
                EXPECTED_OPTIONAL[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ],
        },
        "critical_hash_verification": critical,
        "optional_hash_verification": optional,
        "security_exclusions": [
            ".git/",
            ".venv/ and venv/",
            "__pycache__/",
            ".env*",
            "filenames containing credential/api_key/secret/token/password",
            "bulk runtime data/input",
            "Stage3/Stage4 worktrees except SHA256 seal files",
        ],
        "files": file_rows,
    }

    manifest_bytes = (
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n"
    ).encode("utf-8")

    with zipfile.ZipFile(
        zip_path,
        "w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    ) as z:
        for p in files:
            z.write(
                p,
                arcname=rel(p),
            )
        z.writestr(
            "PRODUCTION_SNAPSHOT_MANIFEST.json",
            manifest_bytes,
        )

    zip_sha = digest(zip_path)

    sha_path = ROOT / (zip_name + ".sha256.txt")
    sha_path.write_text(
        f"{zip_sha}  {zip_name}\n",
        encoding="utf-8",
    )

    print("=" * 100)
    print("EKB_rpc CURRENT PRODUCTION SNAPSHOT CREATED")
    print("=" * 100)
    print("ZIP:", zip_path)
    print("SHA256:", zip_sha)
    print("Files:", len(files) + 1, "(including manifest)")
    print("SHA file:", sha_path)
    print()
    print("Critical production hashes: PASS")
    for row in critical.values():
        print("  PASS", row["path"], row["actual_sha256"])
    print()
    print("Important: this is a source/certification snapshot; runtime corpora and secrets are excluded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
