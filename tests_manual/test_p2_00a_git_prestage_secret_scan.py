"""
P2-00A — GIT PRE-STAGE SECRET / CANDIDATE SURFACE SCAN

LOCAL ONLY.
ZERO NETWORK.
ZERO GIT MUTATION.
ZERO FILE MODIFICATION OUTSIDE THIS EVIDENCE DIRECTORY.

Purpose
-------
Inspect files still visible to Git after .gitignore and detect:
- suspicious literal credentials/tokens/secrets;
- credential-bearing URLs;
- private-key material;
- suspicious secret filenames;
- oversized candidate files that deserve explicit staging review.

Secret values are NEVER printed or written to evidence.

The scan uses:
    git ls-files --others --exclude-standard
plus any already tracked files if a repository later contains them.

Expected GREEN classification:
    P2_00A_GIT_PRESTAGE_SECRET_SCAN_GREEN
"""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "tests_manual" / "test_p2_00a_git_prestage_scan"
EVIDENCE = OUTPUT_DIR / "git_prestage_secret_scan.json"

MAX_TEXT_BYTES = 8 * 1024 * 1024

TEXT_EXTENSIONS = {
    ".py", ".cmd", ".bat", ".ps1", ".md", ".txt",
    ".toml", ".yaml", ".yml", ".ini", ".cfg", ".json",
    ".jsonl", ".xml", ".html", ".htm", ".csv", ".sql",
}

SUSPICIOUS_FILENAMES = {
    ".env",
    "credentials.json",
    "secrets.json",
    "secret.json",
    "token.txt",
    "password.txt",
}

# Patterns intentionally report only rule names and line numbers.
RULES: list[tuple[str, re.Pattern[str]]] = [
    (
        "PRIVATE_KEY_BLOCK",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    ),
    (
        "AUTHORIZATION_BEARER_LITERAL",
        re.compile(
            r"""(?ix)
            authorization
            \s*[:=]\s*
            ["']?
            bearer
            \s+
            [A-Za-z0-9._~+/=-]{12,}
            """
        ),
    ),
    (
        "AUTHORIZATION_BASIC_LITERAL",
        re.compile(
            r"""(?ix)
            authorization
            \s*[:=]\s*
            ["']?
            basic
            \s+
            [A-Za-z0-9+/=]{12,}
            """
        ),
    ),
    (
        "SECRET_ASSIGNMENT_LITERAL",
        re.compile(
            r"""(?ix)
            \b
            (?:password|passwd|pwd|api[_-]?token|api[_-]?key|
               secret|client[_-]?secret|access[_-]?token|
               confluence[_-]?password|atlassian[_-]?api[_-]?token)
            \b
            \s*[:=]\s*
            ["']
            (?!\s*(?:<|REPLACE|CHANGE|YOUR_|EXAMPLE|DUMMY|NONE|NULL))
            [^"'\r\n]{8,}
            ["']
            """
        ),
    ),
    (
        "CREDENTIAL_URL_LITERAL",
        re.compile(
            r"""(?ix)
            https?://
            [^/\s:@]+
            :
            [^/\s@]{6,}
            @
            [^/\s]+
            """
        ),
    ),
    (
        "ATLASSIAN_TOKEN_LIKE_LITERAL",
        re.compile(r"\bATATT3xFfGF0[A-Za-z0-9_-]{20,}\b"),
    ),
    (
        "GITHUB_CLASSIC_TOKEN_LIKE",
        re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    ),
    (
        "GITHUB_FINE_GRAINED_TOKEN_LIKE",
        re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    ),
]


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


def git_candidate_paths() -> list[str]:
    untracked = run_git("ls-files", "--others", "--exclude-standard", "-z")
    if untracked.returncode != 0:
        raise RuntimeError("git ls-files untracked failed: " + untracked.stderr)

    tracked = run_git("ls-files", "-z")
    if tracked.returncode != 0:
        raise RuntimeError("git ls-files tracked failed: " + tracked.stderr)

    names = set()
    for blob in (untracked.stdout, tracked.stdout):
        names.update(name for name in blob.split("\x00") if name)

    return sorted(names, key=str.lower)


def safe_read_text(path: Path) -> str | None:
    if path.stat().st_size > MAX_TEXT_BYTES:
        return None
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            return path.read_text(encoding="utf-8-sig")
        except Exception:
            return None
    except Exception:
        return None


def main() -> int:
    print("=" * 120)
    print("P2-00A — GIT PRE-STAGE SECRET / CANDIDATE SURFACE SCAN")
    print("=" * 120)

    if OUTPUT_DIR.exists():
        raise RuntimeError(
            "P2-00A output directory already exists; refusing rerun"
        )

    candidates = git_candidate_paths()
    findings: list[dict[str, Any]] = []
    oversized: list[dict[str, Any]] = []
    binaries: list[dict[str, Any]] = []
    scanned_text_files = 0

    print()
    print("1. GIT CANDIDATE SURFACE")
    print("-" * 120)
    print("candidate paths:", len(candidates))

    for name in candidates:
        path = ROOT / name
        if not path.is_file():
            continue

        lower_name = path.name.lower()

        if lower_name in SUSPICIOUS_FILENAMES:
            findings.append(
                {
                    "path": Path(name).as_posix(),
                    "line": None,
                    "rule": "SUSPICIOUS_SECRET_FILENAME",
                }
            )

        size = path.stat().st_size
        if size > MAX_TEXT_BYTES:
            oversized.append(
                {
                    "path": Path(name).as_posix(),
                    "bytes": size,
                    "sha256": digest(path),
                }
            )

        if path.suffix.lower() not in TEXT_EXTENSIONS:
            binaries.append(
                {
                    "path": Path(name).as_posix(),
                    "bytes": size,
                    "sha256": digest(path),
                }
            )
            continue

        text = safe_read_text(path)
        if text is None:
            binaries.append(
                {
                    "path": Path(name).as_posix(),
                    "bytes": size,
                    "sha256": digest(path),
                    "reason": "not_decoded_or_too_large",
                }
            )
            continue

        scanned_text_files += 1

        for line_no, line in enumerate(text.splitlines(), 1):
            for rule_name, regex in RULES:
                if regex.search(line):
                    findings.append(
                        {
                            "path": Path(name).as_posix(),
                            "line": line_no,
                            "rule": rule_name,
                        }
                    )

    print("text files scanned:", scanned_text_files)
    print("binary/non-text candidates:", len(binaries))
    print("oversized candidates >8MiB:", len(oversized))
    print("secret findings:", len(findings))

    print()
    print("2. REDACTED FINDINGS")
    print("-" * 120)

    if findings:
        for item in findings[:100]:
            print(
                item["path"],
                ("line " + str(item["line"])) if item["line"] else "",
                item["rule"],
            )
        if len(findings) > 100:
            print("... additional findings omitted from console:", len(findings) - 100)
    else:
        print("No suspicious literal credentials detected.")

    print()
    print("3. LARGE / BINARY CANDIDATES FOR EXPLICIT STAGING REVIEW")
    print("-" * 120)

    for item in oversized[:50]:
        print(item["path"], item["bytes"], "bytes")

    evidence = {
        "phase": "P2-00A",
        "candidate_path_count": len(candidates),
        "scanned_text_file_count": scanned_text_files,
        "binary_or_nontext_candidates": binaries,
        "oversized_candidates": oversized,
        "secret_findings_redacted": findings,
        "secret_value_persisted": False,
        "network_used": False,
        "git_mutated": False,
        "production_modified": False,
    }

    OUTPUT_DIR.mkdir(parents=True)
    if findings:
        evidence["status"] = "RED"
        evidence["classification"] = "P2_00A_GIT_PRESTAGE_SECRET_SCAN_RED"
        evidence["decision"] = (
            "Do not stage or commit yet. Inspect and remove/replace every "
            "redacted finding, then create a distinct P2-00A-V2 scan."
        )
    else:
        evidence["status"] = "GREEN"
        evidence["classification"] = "P2_00A_GIT_PRESTAGE_SECRET_SCAN_GREEN"
        evidence["decision"] = (
            "No suspicious literal credentials were detected in Git-visible "
            "text candidates. Binary/large files still require explicit staging "
            "decisions. Controlled staging is authorized."
        )

    EVIDENCE.write_text(
        json.dumps(
            evidence,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )

    print()
    print("classification:", evidence["classification"])
    print("Evidence:", EVIDENCE.relative_to(ROOT))
    print("Evidence SHA256:", digest(EVIDENCE))
    print("Network used: False")
    print("Git mutated: False")
    print("Production modified: False")

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
