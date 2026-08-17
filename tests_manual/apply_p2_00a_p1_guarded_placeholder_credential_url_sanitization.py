"""
P2-00A-P1 — GUARDED PLACEHOLDER CREDENTIAL-URL SANITIZATION

LOCAL ONLY.
NO NETWORK.
NO GIT MUTATION.

This applies exactly two source/documentation edits, and nothing else:
- config.py: placeholder proxy credential URL
- TESTS.md: same placeholder proxy credential URL

The old literal is constructed from components so this patch harness itself does
not contain a credential-bearing URL pattern.

Replacement:
    http://<username>:<password>@proxy:8080

This preserves documentation semantics while preventing secret scanners from
mistaking the example for an embedded credential.

Single-use evidence:
    tests_manual/test_p2_00a_p1_placeholder_sanitization/
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

D1_HARNESS = (
    ROOT / "tests_manual"
    / "test_p2_00a_d1_redacted_credential_url_diagnosis.py"
)
D1_EVIDENCE = (
    ROOT / "tests_manual"
    / "test_p2_00a_d1_redacted_credential_url_diagnosis"
    / "redacted_credential_url_diagnosis.json"
)

EXPECTED_D1_HARNESS_SHA = (
    "12b72b9e755469c0cb8df81e742d5e48a3ac9454ca191229704f2fb466263a30"
)
EXPECTED_D1_EVIDENCE_SHA = (
    "2d8a0cb3e3f01b9d22733b0cff517109051360ad87b9c08188452ba76056c079"
)

TARGETS = (
    ROOT / "config.py",
    ROOT / "TESTS.md",
)

OUT_DIR = ROOT / "tests_manual" / "test_p2_00a_p1_placeholder_sanitization"
EVIDENCE = OUT_DIR / "placeholder_credential_url_sanitization.json"

# Constructed in pieces intentionally.
OLD = "http://" + "user" + ":" + "password" + "@" + "proxy:8080"
NEW = "http://<username>:<password>@proxy:8080"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    print("=" * 120)
    print("P2-00A-P1 — GUARDED PLACEHOLDER CREDENTIAL-URL SANITIZATION")
    print("=" * 120)

    if OUT_DIR.exists():
        raise RuntimeError("P2-00A-P1 output directory already exists; refusing rerun")

    print()
    print("1. FROZEN D1 GATE")
    print("-" * 120)

    for path, expected in (
        (D1_HARNESS, EXPECTED_D1_HARNESS_SHA),
        (D1_EVIDENCE, EXPECTED_D1_EVIDENCE_SHA),
    ):
        actual = digest(path)
        passed = actual == expected
        print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
        if not passed:
            raise RuntimeError(f"Frozen D1 hash mismatch: {path}")

    d1 = read_json(D1_EVIDENCE)
    d1_gate = (
        d1.get("status") == "GREEN_DIAGNOSTIC"
        and d1.get("classification")
        == "P2_00A_D1_BOTH_CREDENTIAL_URLS_ARE_PLACEHOLDERS"
        and d1.get("credential_value_persisted") is False
        and d1.get("network_used") is False
        and d1.get("git_mutated") is False
        and d1.get("production_modified") is False
    )
    print("D1 placeholder diagnosis exact:", "PASS" if d1_gate else "FAIL")
    if not d1_gate:
        raise RuntimeError("D1 placeholder diagnosis gate failed")

    d1_targets = {
        (row.get("path"), row.get("line")): row
        for row in (d1.get("targets") or [])
    }

    if set(d1_targets) != {("config.py", 102), ("TESTS.md", 78)}:
        raise RuntimeError("D1 target set changed")

    print()
    print("2. EXACT PRE-PATCH TARGET SURFACE")
    print("-" * 120)

    before_bytes: dict[Path, bytes] = {}
    before_hashes: dict[str, str] = {}
    planned: dict[str, dict] = {}

    for path in TARGETS:
        raw = path.read_bytes()
        before_bytes[path] = raw
        before_hashes[path.name] = sha256(raw).hexdigest()

        text = raw.decode("utf-8")
        count_old = text.count(OLD)
        count_new = text.count(NEW)

        row = d1_targets[(path.name, 102 if path.name == "config.py" else 78)]
        d1_hash_matches = row.get("file_sha256") == before_hashes[path.name]

        print(
            path.name,
            "old_count=", count_old,
            "new_count=", count_new,
            "d1_hash=", "PASS" if d1_hash_matches else "FAIL",
        )

        if count_old != 1:
            raise RuntimeError(f"{path.name}: expected exactly one old placeholder")
        if count_new != 0:
            raise RuntimeError(f"{path.name}: replacement already present")
        if not d1_hash_matches:
            raise RuntimeError(f"{path.name}: file changed since D1")

        planned[path.name] = {
            "before_sha256": before_hashes[path.name],
            "old_occurrences": count_old,
            "new_occurrences_before": count_new,
        }

    print()
    print("3. BACKUP + EXACT TWO REPLACEMENTS")
    print("-" * 120)

    OUT_DIR.mkdir(parents=True)

    backups = {}
    for path in TARGETS:
        backup = OUT_DIR / (path.name + ".pre_patch.bak")
        shutil.copy2(path, backup)
        if backup.read_bytes() != before_bytes[path]:
            raise RuntimeError(f"{path.name}: backup mismatch")
        backups[path.name] = {
            "path": str(backup.relative_to(ROOT)),
            "sha256": digest(backup),
        }

    total_replacements = 0
    for path in TARGETS:
        before = before_bytes[path].decode("utf-8")
        after = before.replace(OLD, NEW)
        replacements = before.count(OLD)
        total_replacements += replacements

        # Strong exactness: expected bytes are solely the deterministic literal replacement.
        expected_bytes = after.encode("utf-8")
        path.write_bytes(expected_bytes)

        if path.read_bytes() != expected_bytes:
            raise RuntimeError(f"{path.name}: written bytes differ from exact expected patch")

    print("exact replacements:", total_replacements)
    if total_replacements != 2:
        raise RuntimeError("Expected exactly two replacements total")

    print()
    print("4. POST-PATCH VERIFICATION")
    print("-" * 120)

    post = {}
    for path in TARGETS:
        text = path.read_text(encoding="utf-8")
        old_count = text.count(OLD)
        new_count = text.count(NEW)
        changed = path.read_bytes() != before_bytes[path]

        checks = {
            "old_absent": old_count == 0,
            "new_exactly_one": new_count == 1,
            "file_changed": changed,
            "backup_preserves_original": (
                (OUT_DIR / (path.name + ".pre_patch.bak")).read_bytes()
                == before_bytes[path]
            ),
        }

        print(
            path.name,
            "old_absent=", checks["old_absent"],
            "new_exactly_one=", checks["new_exactly_one"],
            "file_changed=", checks["file_changed"],
        )

        if not all(checks.values()):
            raise RuntimeError(f"{path.name}: post-patch verification failed")

        post[path.name] = {
            "after_sha256": digest(path),
            "checks": checks,
        }

    evidence = {
        "phase": "P2-00A-P1",
        "status": "GREEN",
        "classification": "P2_00A_PLACEHOLDER_CREDENTIAL_URL_SANITIZATION_GREEN_P1",
        "d1_harness_sha256": EXPECTED_D1_HARNESS_SHA,
        "d1_evidence_sha256": EXPECTED_D1_EVIDENCE_SHA,
        "targets": planned,
        "post_patch": post,
        "backups": backups,
        "replacement_count": total_replacements,
        "old_literal_persisted_in_evidence": False,
        "secret_value_persisted": False,
        "network_used": False,
        "git_mutated": False,
        "decision": (
            "Exactly two placeholder credential-URL examples were sanitized. "
            "A distinct full Git-visible secret scan V2 is required before staging."
        ),
    }

    EVIDENCE.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print()
    print("classification:", evidence["classification"])
    print("P2-00A-V2 SECRET SCAN REQUIRED: YES")
    print("Evidence:", EVIDENCE.relative_to(ROOT))
    print("Evidence SHA256:", digest(EVIDENCE))
    print("Network used: False")
    print("Git mutated: False")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
