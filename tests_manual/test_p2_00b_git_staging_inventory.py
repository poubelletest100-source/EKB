"""
P2-00B — READ-ONLY GIT STAGING INVENTORY / ALLOWLIST BASIS

LOCAL ONLY.
ZERO NETWORK.
ZERO GIT MUTATION.
ZERO PRODUCT MODIFICATION.

Purpose
-------
Build an exact inventory of every Git-visible candidate before the first
pre-E2E baseline commit.

It classifies:
- production/runtime source;
- root documentation/config;
- tests_manual harness source files;
- Office/binary assets;
- duplicate/historical documentation candidates;
- generated evidence that remains hidden by .gitignore;
- large files;
- potentially sensitive filenames.

This script DOES NOT stage anything.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "tests_manual" / "test_p2_00b_git_staging_inventory"
EVIDENCE = OUT_DIR / "git_staging_inventory.json"
CANDIDATES_TXT = OUT_DIR / "git_visible_candidates.txt"
BINARY_TXT = OUT_DIR / "binary_nontext_candidates.txt"
TOP_LARGEST_TXT = OUT_DIR / "largest_candidates.txt"

V2_HARNESS = (
    ROOT / "tests_manual" / "test_p2_00a_v2_git_prestage_secret_scan.py"
)
V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p2_00a_v2_git_prestage_scan"
    / "git_prestage_secret_scan_v2.json"
)

EXPECTED_V2_HARNESS_SHA = (
    "687b9ace96a5206c4af3c1bb9fc2e40da2c860542d6c96339f575aa286dd1264"
)
EXPECTED_V2_EVIDENCE_SHA = (
    "68ccc1125b4885882b13c5ad419650205a427534ec3f30136d6bfeb66c83c59b"
)

TEXT_EXTENSIONS = {
    ".py", ".cmd", ".bat", ".ps1", ".md", ".txt",
    ".toml", ".yaml", ".yml", ".ini", ".cfg", ".json",
    ".jsonl", ".xml", ".html", ".htm", ".csv", ".sql",
}

OFFICE_EXTENSIONS = {".docx", ".xlsx", ".xls", ".ods", ".pdf", ".pptx"}

PRODUCTION_ROOTS = {
    "modules", "src", "ekb", "scripts", "config", "configs", "cli", "app"
}

ROOT_SOURCE_NAMES = {
    "main.py",
    "config.py",
    "requirements.txt",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "create_ekb_rpc_current_production_snapshot.py",
    "create_ekb_rpc_current_production_snapshot.cmd",
}

ROOT_DOC_NAMES = {
    "README.txt",
    "STEPS.md",
    "TESTS.md",
    "REMARQUES_EKB_RPC.md",
}

ROOT_HISTORICAL_SOURCE = {
    "chunking_P1_01B_FINAL.py",
    "chunking_before_p1_01b.py",
}

LIKELY_DUPLICATE_DOC_PATTERNS = (
    "REMARQUES_EKB_RPC(",
    "REMARQUES_EKB_RPC_MAJ_",
)

SENSITIVE_NAME_PARTS = (
    "secret", "credential", "password", "token", ".env"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def run_git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def git_candidates() -> list[str]:
    untracked = run_git("ls-files", "--others", "--exclude-standard", "-z")
    tracked = run_git("ls-files", "-z")
    if untracked.returncode != 0:
        raise RuntimeError("git ls-files --others failed: " + untracked.stderr)
    if tracked.returncode != 0:
        raise RuntimeError("git ls-files failed: " + tracked.stderr)

    names = set()
    for blob in (tracked.stdout, untracked.stdout):
        names.update(x for x in blob.split("\x00") if x)
    return sorted(names, key=str.lower)


def classify(name: str, path: Path) -> str:
    parts = Path(name).parts
    first = parts[0] if parts else ""
    basename = path.name
    suffix = path.suffix.lower()

    if name == ".gitignore":
        return "repo_hygiene"

    if first in PRODUCTION_ROOTS:
        return "production_source"

    if basename in ROOT_SOURCE_NAMES:
        return "root_production_source"

    if basename in ROOT_DOC_NAMES:
        return "canonical_documentation"

    if basename in ROOT_HISTORICAL_SOURCE:
        return "historical_source_candidate"

    if first == "tests_manual":
        if suffix == ".py":
            return "manual_test_or_harness_source"
        if suffix in TEXT_EXTENSIONS:
            return "manual_test_support_text"
        return "manual_test_binary_or_other"

    if suffix in OFFICE_EXTENSIONS:
        if basename == "TEXTS_EURLEX.xlsx":
            return "business_input_asset"
        if basename == "REMARQUES_EKB_RPC.docx":
            return "canonical_office_documentation"
        if any(p in basename for p in LIKELY_DUPLICATE_DOC_PATTERNS):
            return "historical_or_duplicate_office_document"
        return "office_or_binary_asset"

    if any(p in basename for p in LIKELY_DUPLICATE_DOC_PATTERNS):
        return "historical_or_duplicate_documentation"

    if suffix in TEXT_EXTENSIONS:
        return "other_text_candidate"

    return "binary_or_other_candidate"


def main() -> int:
    print("=" * 120)
    print("P2-00B — READ-ONLY GIT STAGING INVENTORY / ALLOWLIST BASIS")
    print("=" * 120)

    if OUT_DIR.exists():
        raise RuntimeError("P2-00B output directory already exists; refusing rerun")

    print()
    print("1. P2-00A-V2 SECURITY GATE")
    print("-" * 120)

    for path, expected in (
        (V2_HARNESS, EXPECTED_V2_HARNESS_SHA),
        (V2_EVIDENCE, EXPECTED_V2_EVIDENCE_SHA),
    ):
        actual = digest(path)
        passed = actual == expected
        print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
        if not passed:
            raise RuntimeError(f"V2 frozen hash mismatch: {path}")

    v2 = json.loads(V2_EVIDENCE.read_text(encoding="utf-8"))
    gate = (
        v2.get("status") == "GREEN"
        and v2.get("classification")
        == "P2_00A_V2_GIT_PRESTAGE_SECRET_SCAN_GREEN"
        and len(v2.get("secret_findings_redacted") or []) == 0
        and v2.get("network_used") is False
        and v2.get("git_mutated") is False
        and v2.get("production_modified_by_v2") is False
    )
    print("V2 zero-secret semantic gate:", "PASS" if gate else "FAIL")
    if not gate:
        raise RuntimeError("P2-00A-V2 security gate failed")

    print()
    print("2. EXACT GIT-VISIBLE INVENTORY")
    print("-" * 120)

    names = git_candidates()
    rows = []
    counts = Counter()
    ext_counts = Counter()
    directory_counts = Counter()
    sensitive_names = []

    for name in names:
        path = ROOT / name
        if not path.is_file():
            continue

        category = classify(name, path)
        size = path.stat().st_size
        suffix = path.suffix.lower() or "<none>"
        first = Path(name).parts[0] if Path(name).parts else "<root>"

        row = {
            "path": Path(name).as_posix(),
            "category": category,
            "bytes": size,
            "sha256": digest(path),
            "extension": suffix,
        }
        rows.append(row)
        counts[category] += 1
        ext_counts[suffix] += 1
        directory_counts[first] += 1

        lower = path.name.lower()
        if any(part in lower for part in SENSITIVE_NAME_PARTS):
            sensitive_names.append(
                {
                    "path": Path(name).as_posix(),
                    "category": category,
                    "reason": "sensitive_filename_word_only",
                }
            )

    print("Git-visible files:", len(rows))
    print("Category counts:")
    for key, value in sorted(counts.items()):
        print(" ", key, value)

    print()
    print("Top-level counts:")
    for key, value in sorted(directory_counts.items()):
        print(" ", key, value)

    print()
    print("3. BINARY / NON-TEXT CANDIDATES")
    print("-" * 120)

    binaries = [
        row for row in rows
        if row["extension"] not in TEXT_EXTENSIONS
        and row["path"] != ".gitignore"
    ]

    for row in binaries:
        print(
            row["path"],
            row["category"],
            row["bytes"],
            "bytes",
        )

    print("binary/non-text total:", len(binaries))

    print()
    print("4. LARGEST CANDIDATES")
    print("-" * 120)

    largest = sorted(rows, key=lambda r: r["bytes"], reverse=True)[:40]
    for row in largest:
        print(row["path"], row["bytes"], "bytes", row["category"])

    over_1mib = [r for r in rows if r["bytes"] > 1024 * 1024]
    over_10mib = [r for r in rows if r["bytes"] > 10 * 1024 * 1024]
    print("files >1MiB:", len(over_1mib))
    print("files >10MiB:", len(over_10mib))

    print()
    print("5. STAGING DECISION BUCKETS")
    print("-" * 120)

    recommended_track_categories = {
        "repo_hygiene",
        "production_source",
        "root_production_source",
        "canonical_documentation",
        "manual_test_or_harness_source",
    }

    explicit_review_categories = {
        "business_input_asset",
        "canonical_office_documentation",
        "historical_source_candidate",
        "historical_or_duplicate_documentation",
        "historical_or_duplicate_office_document",
        "office_or_binary_asset",
        "other_text_candidate",
        "manual_test_support_text",
        "manual_test_binary_or_other",
        "binary_or_other_candidate",
    }

    recommended = [
        r for r in rows if r["category"] in recommended_track_categories
    ]
    review = [
        r for r in rows if r["category"] in explicit_review_categories
    ]

    print("recommended-to-track by structural category:", len(recommended))
    print("explicit-review candidates:", len(review))
    print("sensitive filename-only candidates:", len(sensitive_names))

    evidence = {
        "phase": "P2-00B",
        "status": "GREEN",
        "classification": "P2_00B_GIT_STAGING_INVENTORY_GREEN",
        "security_v2_harness_sha256": EXPECTED_V2_HARNESS_SHA,
        "security_v2_evidence_sha256": EXPECTED_V2_EVIDENCE_SHA,
        "git_visible_file_count": len(rows),
        "category_counts": dict(sorted(counts.items())),
        "extension_counts": dict(sorted(ext_counts.items())),
        "top_level_counts": dict(sorted(directory_counts.items())),
        "binary_nontext_count": len(binaries),
        "binary_nontext_candidates": binaries,
        "largest_candidates": largest,
        "files_over_1mib": over_1mib,
        "files_over_10mib": over_10mib,
        "sensitive_filename_only_candidates": sensitive_names,
        "recommended_track_categories": sorted(recommended_track_categories),
        "recommended_track_files": recommended,
        "explicit_review_categories": sorted(explicit_review_categories),
        "explicit_review_files": review,
        "all_candidates": rows,
        "network_used": False,
        "git_mutated": False,
        "production_modified": False,
        "decision": (
            "Inventory only. No staging occurred. Review binary/Office and "
            "historical/duplicate candidates before constructing the exact "
            "pre-E2E baseline staging allowlist."
        ),
    }

    OUT_DIR.mkdir(parents=True)
    EVIDENCE.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    CANDIDATES_TXT.write_text(
        "\n".join(r["path"] for r in rows) + "\n",
        encoding="utf-8",
    )
    BINARY_TXT.write_text(
        "\n".join(
            f'{r["bytes"]:>12}  {r["category"]:<40}  {r["path"]}'
            for r in binaries
        ) + "\n",
        encoding="utf-8",
    )
    TOP_LARGEST_TXT.write_text(
        "\n".join(
            f'{r["bytes"]:>12}  {r["category"]:<40}  {r["path"]}'
            for r in largest
        ) + "\n",
        encoding="utf-8",
    )

    print()
    print("classification:", evidence["classification"])
    print("STAGING PERFORMED: NO")
    print("Evidence:", EVIDENCE.relative_to(ROOT))
    print("Evidence SHA256:", digest(EVIDENCE))
    print("Network used: False")
    print("Git mutated: False")
    print("Production modified: False")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
