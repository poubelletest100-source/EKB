"""
P2-00A-D1 — REDACTED CREDENTIAL-URL DIAGNOSIS

LOCAL ONLY / READ ONLY.
Does not print or persist credential values or full credential-bearing URLs.

Consumes the immutable P2-00A RED evidence and diagnoses only:
- config.py line 102
- TESTS.md line 78

It reports scheme/host/port, presence and lengths of username/password,
placeholder classification, and whether the two credential components are
identical by SHA256 fingerprints (hashes only).
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]

P2_00A_HARNESS = ROOT / "tests_manual" / "test_p2_00a_git_prestage_secret_scan.py"
P2_00A_EVIDENCE = (
    ROOT / "tests_manual" / "test_p2_00a_git_prestage_scan"
    / "git_prestage_secret_scan.json"
)

EXPECTED_HARNESS_SHA = "30caca9bef79bd782e60f7c3cf7767696af36db76c19b3aa915bc3915ad17c2e"
EXPECTED_EVIDENCE_SHA = "9b1a1c02b25c0a2abe33ec5bc849089fc44bfedbfc57232dca61796b746e1a97"

TARGETS = {
    "config.py": 102,
    "TESTS.md": 78,
}

OUT_DIR = ROOT / "tests_manual" / "test_p2_00a_d1_redacted_credential_url_diagnosis"
EVIDENCE = OUT_DIR / "redacted_credential_url_diagnosis.json"

URL_RE = re.compile(
    r"https?://[^\s\"'<>]+",
    flags=re.IGNORECASE,
)

PLACEHOLDER_EXACT = {
    "user", "username", "login", "proxyuser", "proxy_user",
    "pass", "password", "pwd", "proxy_password", "proxypass",
    "example", "dummy", "changeme", "replace_me", "your_user",
    "your_username", "your_password", "your_pass",
}

PLACEHOLDER_PARTS = (
    "<", ">", "your_", "example", "dummy", "replace", "change",
    "username", "password", "proxy_user", "proxy_pass",
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def fp(value: str | None) -> str | None:
    if value is None:
        return None
    return sha256(value.encode("utf-8")).hexdigest()


def looks_placeholder(value: str | None) -> bool:
    if value is None:
        return False
    normalized = value.strip().lower()
    if normalized in PLACEHOLDER_EXACT:
        return True
    return any(part in normalized for part in PLACEHOLDER_PARTS)


def load_target_line(path: Path, line_no: int) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if line_no < 1 or line_no > len(lines):
        raise RuntimeError(
            f"{path.name}: expected line {line_no}, file has {len(lines)} lines"
        )
    return lines[line_no - 1]


def diagnose(name: str, line_no: int) -> dict:
    path = ROOT / name
    if not path.is_file():
        raise RuntimeError(f"missing target file: {name}")

    line = load_target_line(path, line_no)
    matches = URL_RE.findall(line)

    credential_urls = []
    for candidate in matches:
        try:
            parsed = urlsplit(candidate)
        except Exception:
            continue
        if parsed.username is not None and parsed.password is not None:
            credential_urls.append((candidate, parsed))

    if len(credential_urls) != 1:
        raise RuntimeError(
            f"{name}:{line_no}: expected exactly one credential-bearing URL, "
            f"found {len(credential_urls)}"
        )

    _, parsed = credential_urls[0]
    username = parsed.username
    password = parsed.password

    return {
        "path": name,
        "line": line_no,
        "file_sha256": digest(path),
        "line_sha256": sha256(line.encode("utf-8")).hexdigest(),
        "scheme": parsed.scheme.lower(),
        "hostname": parsed.hostname,
        "port": parsed.port,
        "username_present": username is not None,
        "password_present": password is not None,
        "username_length": len(username or ""),
        "password_length": len(password or ""),
        "username_placeholder": looks_placeholder(username),
        "password_placeholder": looks_placeholder(password),
        "username_sha256": fp(username),
        "password_sha256": fp(password),
        "credential_value_persisted": False,
        "full_url_persisted": False,
        "line_text_persisted": False,
    }


def main() -> int:
    print("=" * 120)
    print("P2-00A-D1 — REDACTED CREDENTIAL-URL DIAGNOSIS")
    print("=" * 120)

    if OUT_DIR.exists():
        raise RuntimeError("D1 output directory already exists; refusing rerun")

    checks = {}

    for path, expected in (
        (P2_00A_HARNESS, EXPECTED_HARNESS_SHA),
        (P2_00A_EVIDENCE, EXPECTED_EVIDENCE_SHA),
    ):
        actual = digest(path)
        passed = actual == expected
        checks[str(path.relative_to(ROOT))] = passed
        print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
        if not passed:
            raise RuntimeError(f"frozen hash mismatch: {path}")

    old = json.loads(P2_00A_EVIDENCE.read_text(encoding="utf-8"))
    old_findings = old.get("secret_findings_redacted") or []
    expected_findings = [
        {"path": "config.py", "line": 102, "rule": "CREDENTIAL_URL_LITERAL"},
        {"path": "TESTS.md", "line": 78, "rule": "CREDENTIAL_URL_LITERAL"},
    ]
    red_gate = (
        old.get("status") == "RED"
        and old.get("classification") == "P2_00A_GIT_PRESTAGE_SECRET_SCAN_RED"
        and old_findings == expected_findings
        and old.get("secret_value_persisted") is False
        and old.get("network_used") is False
        and old.get("git_mutated") is False
        and old.get("production_modified") is False
    )
    print("P2-00A exact immutable RED:", "PASS" if red_gate else "FAIL")
    if not red_gate:
        raise RuntimeError("P2-00A exact RED gate failed")

    rows = [diagnose(name, line_no) for name, line_no in TARGETS.items()]

    same_username = rows[0]["username_sha256"] == rows[1]["username_sha256"]
    same_password = rows[0]["password_sha256"] == rows[1]["password_sha256"]
    same_host = (
        rows[0]["hostname"] == rows[1]["hostname"]
        and rows[0]["port"] == rows[1]["port"]
    )

    print()
    print("REDACTED TARGET DIAGNOSIS")
    print("-" * 120)
    for row in rows:
        print(
            f'{row["path"]}:{row["line"]}',
            f'scheme={row["scheme"]}',
            f'host={row["hostname"]}',
            f'port={row["port"]}',
            f'user_len={row["username_length"]}',
            f'pass_len={row["password_length"]}',
            f'user_placeholder={row["username_placeholder"]}',
            f'pass_placeholder={row["password_placeholder"]}',
        )

    print("same username fingerprint:", same_username)
    print("same password fingerprint:", same_password)
    print("same host/port:", same_host)
    print("credential values displayed/persisted: False")

    all_placeholders = all(
        row["username_placeholder"] and row["password_placeholder"]
        for row in rows
    )

    if all_placeholders:
        classification = "P2_00A_D1_BOTH_CREDENTIAL_URLS_ARE_PLACEHOLDERS"
        status = "GREEN_DIAGNOSTIC"
        decision = (
            "Both findings are placeholder credential URLs. Replace them with "
            "non-credential-bearing placeholder syntax before Git commit, then "
            "run a distinct P2-00A-V2 secret scan."
        )
    else:
        classification = "P2_00A_D1_NONPLACEHOLDER_CREDENTIAL_LITERAL_CONFIRMED"
        status = "RED_DIAGNOSTIC"
        decision = (
            "At least one credential URL contains non-placeholder credentials. "
            "Treat exposed literals as compromised, remove them from source/docs, "
            "rotate/revoke externally if they are real, and only then run a "
            "distinct P2-00A-V2 secret scan."
        )

    evidence = {
        "phase": "P2-00A-D1",
        "status": status,
        "classification": classification,
        "p2_00a_red_preserved": True,
        "targets": rows,
        "cross_file": {
            "same_username_fingerprint": same_username,
            "same_password_fingerprint": same_password,
            "same_host_port": same_host,
        },
        "credential_value_persisted": False,
        "full_url_persisted": False,
        "network_used": False,
        "git_mutated": False,
        "production_modified": False,
        "decision": decision,
    }

    OUT_DIR.mkdir(parents=True)
    EVIDENCE.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print()
    print("classification:", classification)
    print("Evidence:", EVIDENCE.relative_to(ROOT))
    print("Evidence SHA256:", digest(EVIDENCE))
    print("Network used: False")
    print("Git mutated: False")
    print("Production modified: False")

    return 0 if status == "GREEN_DIAGNOSTIC" else 1


if __name__ == "__main__":
    raise SystemExit(main())
