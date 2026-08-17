"""
P2-00A-V2 — DISTINCT GIT PRE-STAGE SECRET / CANDIDATE SURFACE RESCAN

LOCAL ONLY.
ZERO NETWORK.
ZERO GIT MUTATION.
ZERO PRODUCT MODIFICATION.

This is a distinct post-sanitization scan. It freezes:
- the P2-00A original RED harness/evidence;
- the D1 redacted placeholder diagnosis;
- the P1 guarded two-replacement sanitization;
- the P2-00A .gitignore expected for the pre-E2E repository baseline.

Compared with V1, credential-bearing URLs are parsed before classification:
obvious placeholders such as <username>/<password>, user/password, dummy,
example, etc. are recorded as SAFE_PLACEHOLDER_URLS rather than secret findings.
Non-placeholder userinfo remains RED.

No credential value or full credential-bearing URL is printed or persisted.

Expected GREEN classification:
    P2_00A_V2_GIT_PRESTAGE_SECRET_SCAN_GREEN
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from typing import Any
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "tests_manual" / "test_p2_00a_v2_git_prestage_scan"
EVIDENCE = OUT_DIR / "git_prestage_secret_scan_v2.json"

GITIGNORE = ROOT / ".gitignore"
EXPECTED_GITIGNORE_SHA = (
    "a238c07a8225c526751c77bec199a0621109c915944f612b9ab3b48407ebb30e"
)

P2_00A_HARNESS = (
    ROOT / "tests_manual" / "test_p2_00a_git_prestage_secret_scan.py"
)
P2_00A_EVIDENCE = (
    ROOT / "tests_manual" / "test_p2_00a_git_prestage_scan"
    / "git_prestage_secret_scan.json"
)
D1_HARNESS = (
    ROOT / "tests_manual"
    / "test_p2_00a_d1_redacted_credential_url_diagnosis.py"
)
D1_EVIDENCE = (
    ROOT / "tests_manual"
    / "test_p2_00a_d1_redacted_credential_url_diagnosis"
    / "redacted_credential_url_diagnosis.json"
)
P1_HARNESS = (
    ROOT / "tests_manual"
    / "apply_p2_00a_p1_guarded_placeholder_credential_url_sanitization.py"
)
P1_EVIDENCE = (
    ROOT / "tests_manual"
    / "test_p2_00a_p1_placeholder_sanitization"
    / "placeholder_credential_url_sanitization.json"
)

EXPECTED_HASHES = {
    P2_00A_HARNESS:
        "30caca9bef79bd782e60f7c3cf7767696af36db76c19b3aa915bc3915ad17c2e",
    P2_00A_EVIDENCE:
        "9b1a1c02b25c0a2abe33ec5bc849089fc44bfedbfc57232dca61796b746e1a97",
    D1_HARNESS:
        "12b72b9e755469c0cb8df81e742d5e48a3ac9454ca191229704f2fb466263a30",
    D1_EVIDENCE:
        "2d8a0cb3e3f01b9d22733b0cff517109051360ad87b9c08188452ba76056c079",
    P1_HARNESS:
        "4bb39dd0c15bda8358a5c2cdebedeca77b77c5595b8021e020361498be7a0c43",
    P1_EVIDENCE:
        "468200c50dfb76758aa900291d86d0b19a5493da29de6c509a6de2ac0857dc88",
}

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

PLACEHOLDER_EXACT = {
    "user", "username", "login", "proxyuser", "proxy_user",
    "pass", "password", "pwd", "proxy_password", "proxypass",
    "example", "dummy", "changeme", "replace_me", "your_user",
    "your_username", "your_password", "your_pass",
}

PLACEHOLDER_PARTS = (
    "<", ">", "your_", "example", "dummy", "replace", "change",
    "username", "password", "proxy_user", "proxy_pass",
    "%ekb_", "${", "$env:",
)

# Non-URL secret rules.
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

URL_RE = re.compile(
    r"https?://[^\s\"'`]+",
    flags=re.IGNORECASE,
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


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

    names: set[str] = set()
    for blob in (untracked.stdout, tracked.stdout):
        names.update(name for name in blob.split("\x00") if name)

    return sorted(names, key=str.lower)


def looks_placeholder(value: str | None) -> bool:
    if value is None:
        return False
    normalized = value.strip().lower()
    if normalized in PLACEHOLDER_EXACT:
        return True
    return any(part in normalized for part in PLACEHOLDER_PARTS)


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


def credential_url_diagnoses(line: str) -> tuple[list[dict], list[dict]]:
    findings: list[dict] = []
    safe: list[dict] = []

    for candidate in URL_RE.findall(line):
        try:
            parsed = urlsplit(candidate)
        except Exception:
            continue

        if parsed.username is None or parsed.password is None:
            continue

        username_placeholder = looks_placeholder(parsed.username)
        password_placeholder = looks_placeholder(parsed.password)

        summary = {
            "scheme": parsed.scheme.lower(),
            "hostname": parsed.hostname,
            "port": parsed.port,
            "username_length": len(parsed.username or ""),
            "password_length": len(parsed.password or ""),
            "username_placeholder": username_placeholder,
            "password_placeholder": password_placeholder,
            "credential_value_persisted": False,
            "full_url_persisted": False,
        }

        if username_placeholder and password_placeholder:
            safe.append(summary)
        else:
            findings.append(summary)

    return findings, safe


def main() -> int:
    print("=" * 120)
    print("P2-00A-V2 — DISTINCT GIT PRE-STAGE SECRET / CANDIDATE SURFACE RESCAN")
    print("=" * 120)

    if OUT_DIR.exists():
        raise RuntimeError("P2-00A-V2 output directory already exists; refusing rerun")

    print()
    print("1. FROZEN RED -> DIAGNOSIS -> PATCH CHAIN")
    print("-" * 120)

    actual_gitignore = digest(GITIGNORE)
    gitignore_green = actual_gitignore == EXPECTED_GITIGNORE_SHA
    print(".gitignore", "PASS" if gitignore_green else "FAIL")
    if not gitignore_green:
        raise RuntimeError(
            ".gitignore hash mismatch: expected "
            + EXPECTED_GITIGNORE_SHA
            + " actual "
            + actual_gitignore
        )

    for path, expected in EXPECTED_HASHES.items():
        actual = digest(path)
        passed = actual == expected
        print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
        if not passed:
            raise RuntimeError(f"Frozen chain hash mismatch: {path}")

    old = load_json(P2_00A_EVIDENCE)
    d1 = load_json(D1_EVIDENCE)
    p1 = load_json(P1_EVIDENCE)

    chain_green = (
        old.get("status") == "RED"
        and old.get("classification") == "P2_00A_GIT_PRESTAGE_SECRET_SCAN_RED"
        and len(old.get("secret_findings_redacted") or []) == 2
        and d1.get("status") == "GREEN_DIAGNOSTIC"
        and d1.get("classification")
        == "P2_00A_D1_BOTH_CREDENTIAL_URLS_ARE_PLACEHOLDERS"
        and p1.get("status") == "GREEN"
        and p1.get("classification")
        == "P2_00A_PLACEHOLDER_CREDENTIAL_URL_SANITIZATION_GREEN_P1"
        and p1.get("replacement_count") == 2
        and p1.get("secret_value_persisted") is False
        and p1.get("network_used") is False
        and p1.get("git_mutated") is False
    )
    print("RED -> D1 -> P1 semantic chain:", "PASS" if chain_green else "FAIL")
    if not chain_green:
        raise RuntimeError("Frozen semantic chain failed")

    # Exact post-patch bytes must still match P1 evidence.
    for name in ("config.py", "TESTS.md"):
        expected_after = (
            (p1.get("post_patch") or {})
            .get(name, {})
            .get("after_sha256")
        )
        actual_after = digest(ROOT / name)
        passed = bool(expected_after) and actual_after == expected_after
        print(name, "post-P1 SHA", "PASS" if passed else "FAIL")
        if not passed:
            raise RuntimeError(f"{name}: changed after P1")

    print()
    print("2. GIT-VISIBLE CANDIDATE SURFACE")
    print("-" * 120)

    candidates = git_candidate_paths()
    findings: list[dict[str, Any]] = []
    safe_placeholder_urls: list[dict[str, Any]] = []
    oversized: list[dict[str, Any]] = []
    binaries: list[dict[str, Any]] = []
    scanned_text_files = 0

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

            bad_urls, safe_urls = credential_url_diagnoses(line)

            for item in bad_urls:
                findings.append(
                    {
                        "path": Path(name).as_posix(),
                        "line": line_no,
                        "rule": "CREDENTIAL_URL_LITERAL_NONPLACEHOLDER",
                        "redacted_url_anatomy": item,
                    }
                )

            for item in safe_urls:
                safe_placeholder_urls.append(
                    {
                        "path": Path(name).as_posix(),
                        "line": line_no,
                        "classification": "SAFE_PLACEHOLDER_CREDENTIAL_URL",
                        "redacted_url_anatomy": item,
                    }
                )

    print("text files scanned:", scanned_text_files)
    print("binary/non-text candidates:", len(binaries))
    print("oversized candidates >8MiB:", len(oversized))
    print("safe placeholder credential URLs:", len(safe_placeholder_urls))
    print("secret findings:", len(findings))

    print()
    print("3. REDACTED FINDINGS")
    print("-" * 120)

    if findings:
        for item in findings[:100]:
            print(
                item["path"],
                ("line " + str(item["line"])) if item.get("line") else "",
                item["rule"],
            )
        if len(findings) > 100:
            print("... additional findings omitted:", len(findings) - 100)
    else:
        print("No suspicious non-placeholder literal credentials detected.")

    print()
    print("4. SAFE PLACEHOLDER URL ACCOUNTING")
    print("-" * 120)
    for item in safe_placeholder_urls[:20]:
        anatomy = item["redacted_url_anatomy"]
        print(
            item["path"],
            "line",
            item["line"],
            "host=" + str(anatomy.get("hostname")),
            "user_placeholder=" + str(anatomy.get("username_placeholder")),
            "pass_placeholder=" + str(anatomy.get("password_placeholder")),
        )
    if len(safe_placeholder_urls) > 20:
        print("... additional safe placeholders:", len(safe_placeholder_urls) - 20)

    evidence: dict[str, Any] = {
        "phase": "P2-00A-V2",
        "gitignore_sha256": actual_gitignore,
        "frozen_chain_hashes": {
            str(path.relative_to(ROOT)): digest(path)
            for path in EXPECTED_HASHES
        },
        "candidate_path_count": len(candidates),
        "scanned_text_file_count": scanned_text_files,
        "binary_or_nontext_candidates": binaries,
        "oversized_candidates": oversized,
        "safe_placeholder_credential_urls": safe_placeholder_urls,
        "secret_findings_redacted": findings,
        "secret_value_persisted": False,
        "full_credential_url_persisted": False,
        "network_used": False,
        "git_mutated": False,
        "production_modified_by_v2": False,
    }

    OUT_DIR.mkdir(parents=True)

    if findings:
        evidence["status"] = "RED"
        evidence["classification"] = "P2_00A_V2_GIT_PRESTAGE_SECRET_SCAN_RED"
        evidence["decision"] = (
            "Do not stage/commit. Preserve V2 evidence and diagnose only the "
            "remaining non-placeholder findings with a distinct read-only harness."
        )
    else:
        evidence["status"] = "GREEN"
        evidence["classification"] = "P2_00A_V2_GIT_PRESTAGE_SECRET_SCAN_GREEN"
        evidence["decision"] = (
            "Git-visible text candidates contain zero suspicious non-placeholder "
            "literal credentials. Safe placeholder URLs are explicitly classified "
            "and redacted. Controlled Git staging is authorized."
        )

    EVIDENCE.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print()
    print("classification:", evidence["classification"])
    print("CONTROLLED GIT STAGING AUTHORIZED:", "YES" if not findings else "NO")
    print("Evidence:", EVIDENCE.relative_to(ROOT))
    print("Evidence SHA256:", digest(EVIDENCE))
    print("Network used: False")
    print("Git mutated: False")
    print("Production modified by V2: False")

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
