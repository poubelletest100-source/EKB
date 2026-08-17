"""
P2-00 — PRE-E2E PRODUCTION BASELINE FREEZE

LOCAL ONLY.
ZERO NETWORK.
ZERO CONFLUENCE CALLS.
ZERO PRODUCTION MODIFICATION.

Purpose
-------
Freeze the exact EKB_rpc repository/runtime baseline immediately after the
P1-07 Confluence CLOSED/GREEN C7-V2 seal and before any end-to-end FULL AUTO
review or product adjustment.

The freeze captures:
- immutable P1-07 critical anchors;
- current Git identity/status/tracked-file SHA256 manifest when Git is present;
- complete Python production-surface SHA256 manifest for discovered source roots;
- Python/runtime/platform identity;
- installed package freeze;
- candidate production entrypoints/config files;
- a future E2E Confluence target declaration:
      space_name = EKB_E2E
  (the space is NOT created or contacted by this script).

No secret values are persisted. Only presence/absence is recorded for known
credential variables.

Single-use output:
    tests_manual/test_p2_00_baseline_freeze/

Expected GREEN classification:
    EKB_RPC_PRE_E2E_PRODUCTION_BASELINE_FROZEN_P2_00
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "tests_manual" / "test_p2_00_baseline_freeze"

EVIDENCE = OUTPUT_DIR / "p2_00_baseline_freeze.json"
TRACKED_SUMS = OUTPUT_DIR / "git_tracked_sha256sums.txt"
PRODUCTION_SUMS = OUTPUT_DIR / "production_surface_sha256sums.txt"
GIT_STATUS = OUTPUT_DIR / "git_status_porcelain.txt"
PIP_FREEZE = OUTPUT_DIR / "pip_freeze_all.txt"
RUNTIME_JSON = OUTPUT_DIR / "runtime_environment.json"
ENTRYPOINTS_JSON = OUTPUT_DIR / "candidate_entrypoints_and_configs.json"
CRITICAL_JSON = OUTPUT_DIR / "critical_anchor_hashes.json"

E2E_SPACE_NAME = "EKB_E2E"

# Final P1-07 / Stage4 anchors that must be exact before the E2E review starts.
CRITICAL_ANCHORS = {
    ROOT / "modules" / "confluencer.py":
        "ce72fb6a215af60f2429bc8aa70c91d90b3f9b9c0ef4c7a5160d96fa23c86004",
    ROOT / "tests_manual" / "test_p1_07c1c" / "STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    ROOT / "tests_manual" / "test_p1_07c6" / "continuation_manifest_v4.jsonl":
        "86d09dbd88c3260f41383501fec45b262feb9555f36fba4e92c0d935c66fdd83",
    ROOT / "tests_manual" / "test_p1_07c6" / "progress.json":
        "03e2cfb9c28821a973e340583500aaf06f320dcb8630d657269a591458dcd57b",
    ROOT / "tests_manual" / "test_p1_07c6" / "mutation_journal.jsonl":
        "a971ad83d868b8a6178b258b9ce78a1c2b7df171e63d2f2b34749c61aae19842",
    ROOT / "tests_manual" / "test_p1_07c6" / "COMPLETED.json":
        "2ecd0044b183cd25e7d2929dacf743dd165f8228bcdf2d803caee94fa004530c",
    ROOT / "tests_manual" / "test_p1_07c7_d2" / "guarded_single_remote_parent_repair.json":
        "16213fd566e11815914861d527a50f63f068e7173b1a79005b14bcc4cef8e4c1",
    ROOT / "tests_manual" / "test_p1_07c7_d2" / "repair_intent.json":
        "1a220a0ab886e16320ec9c0b0fef0f68df2c58ea07b291750f5f97e63f3a4753",
    ROOT / "tests_manual" / "test_p1_07c7_v2_independent_real_confluence_final_getonly_reseal.py":
        "df282708913c618f2752a187c62a05574a9820401b2477a493c3c13d47066aad",
    ROOT / "tests_manual" / "test_p1_07c7_v2" / "independent_real_confluence_final_getonly_seal_v2.json":
        "b50ec8d303d8b6b5446cd94c66619e2f393b72c635cf17667fae405fb9c751f3",
}

PRODUCTION_ROOT_CANDIDATES = (
    "modules",
    "src",
    "ekb",
    "scripts",
    "config",
    "configs",
    "cli",
    "app",
)

PRODUCTION_EXTENSIONS = {
    ".py",
    ".toml",
    ".yaml",
    ".yml",
    ".ini",
    ".cfg",
    ".json",
    ".cmd",
    ".bat",
    ".ps1",
}

CONFIG_NAMES = {
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    "setup.cfg",
    "setup.py",
    "tox.ini",
    "pytest.ini",
    "settings.toml",
    "config.toml",
    ".python-version",
}

SECRET_VARS = (
    "EKB_CONFLUENCE_PASSWORD",
    "ATLASSIAN_API_TOKEN",
    "CONFLUENCE_API_TOKEN",
)

NONSECRET_ENV_VARS = (
    "EKB_CONFLUENCE_URL",
    "EKB_CONFLUENCE_SPACE_KEY",
    "EKB_CONFLUENCE_USER",
    "PYTHONIOENCODING",
)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def canonical_json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
            default=str,
        )
        + "\n"
    ).encode("utf-8")


def write_once(path: Path, data: bytes) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite P2-00 freeze artifact: "
            + str(path.relative_to(ROOT))
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_json_once(path: Path, payload: Any) -> None:
    write_once(path, canonical_json_bytes(payload))


def run_command(args: list[str]) -> dict[str, Any]:
    try:
        proc = subprocess.run(
            args,
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        return {
            "available": True,
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    except FileNotFoundError as exc:
        return {
            "available": False,
            "returncode": None,
            "stdout": "",
            "stderr": f"{type(exc).__name__}: {exc}",
        }


def git_text(*args: str) -> dict[str, Any]:
    return run_command(["git", *args])


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def discover_production_files() -> list[Path]:
    files: set[Path] = set()

    for root_name in PRODUCTION_ROOT_CANDIDATES:
        base = ROOT / root_name
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts:
                continue
            if path.suffix.lower() in PRODUCTION_EXTENSIONS:
                files.add(path)

    for name in CONFIG_NAMES:
        path = ROOT / name
        if path.is_file():
            files.add(path)

    for path in ROOT.iterdir():
        if (
            path.is_file()
            and path.suffix.lower() in {".py", ".cmd", ".bat", ".ps1"}
        ):
            files.add(path)

    return sorted(files, key=lambda p: rel(p).lower())


def candidate_entrypoints(files: list[Path]) -> list[dict[str, Any]]:
    candidates = []

    for path in files:
        suffix = path.suffix.lower()
        relative = rel(path)

        if suffix in {".cmd", ".bat", ".ps1"}:
            candidates.append(
                {
                    "path": relative,
                    "kind": "shell_launcher",
                    "sha256": digest(path),
                }
            )
            continue

        if suffix == ".py":
            try:
                text = path.read_text(
                    encoding="utf-8",
                    errors="replace",
                )
            except Exception:
                continue

            markers = []
            if 'if __name__ == "__main__"' in text or "if __name__ == '__main__'" in text:
                markers.append("python_main_guard")
            if "typer.Typer" in text or "import typer" in text:
                markers.append("typer")
            if "argparse.ArgumentParser" in text or "import argparse" in text:
                markers.append("argparse")
            if "click.command" in text or "import click" in text:
                markers.append("click")

            if markers:
                candidates.append(
                    {
                        "path": relative,
                        "kind": "python_entrypoint_candidate",
                        "markers": markers,
                        "sha256": digest(path),
                    }
                )

    return candidates


def pip_freeze_all() -> dict[str, Any]:
    return run_command(
        [sys.executable, "-m", "pip", "freeze", "--all"]
    )


def main() -> int:
    print("=" * 120)
    print("P2-00 — PRE-E2E PRODUCTION BASELINE FREEZE")
    print("=" * 120)

    if OUTPUT_DIR.exists():
        raise RuntimeError(
            "P2-00 output directory already exists; refusing rerun"
        )

    evidence: dict[str, Any] = {
        "phase": "P2-00",
        "status": "RUNNING",
        "classification": None,
        "created_at_utc": now_utc(),
        "script_sha256": digest(Path(__file__).resolve()),
        "project_root": str(ROOT),
        "checks": {},
        "critical_anchors": {},
        "git": {},
        "runtime": {},
        "production_surface": {},
        "future_e2e_target": {
            "confluence_space_name": E2E_SPACE_NAME,
            "confluence_space_key": None,
            "confluence_space_id": None,
            "status": "DECLARED_NOT_CREATED_BY_P2_00",
        },
        "network_used": False,
        "confluence_contacted": False,
        "production_modified": False,
        "error": None,
    }

    try:
        print()
        print("1. CRITICAL P1-07 / STAGE4 ANCHORS")
        print("-" * 120)

        for path, expected in CRITICAL_ANCHORS.items():
            if not path.exists():
                print(rel(path), "MISSING")
                raise RuntimeError(
                    "Critical anchor missing: " + rel(path)
                )

            actual = digest(path)
            passed = actual == expected
            print(rel(path), "PASS" if passed else "FAIL")
            evidence["critical_anchors"][rel(path)] = {
                "expected_sha256": expected,
                "actual_sha256": actual,
                "pass": passed,
            }

            if not passed:
                raise RuntimeError(
                    "Critical anchor hash mismatch: "
                    + rel(path)
                    + " actual="
                    + actual
                )

        c7 = json.loads(
            (
                ROOT
                / "tests_manual"
                / "test_p1_07c7_v2"
                / "independent_real_confluence_final_getonly_seal_v2.json"
            ).read_text(encoding="utf-8")
        )

        c7_gate = (
            c7.get("status") == "GREEN"
            and c7.get("classification")
            == "INDEPENDENT_REAL_CONFLUENCE_FINAL_GETONLY_SEAL_GREEN_C7_V2"
            and bool(c7.get("checks"))
            and all(
                value is True
                for value in (c7.get("checks") or {}).values()
            )
            and c7.get("network_write_attempts") == []
            and c7.get("production_sha256_final")
            == CRITICAL_ANCHORS[ROOT / "modules" / "confluencer.py"]
        )
        print("C7-V2 semantic CLOSED/GREEN:", "PASS" if c7_gate else "FAIL")
        if not c7_gate:
            raise RuntimeError(
                "C7-V2 semantic CLOSED/GREEN gate failed"
            )

        evidence["checks"]["critical_p1_07_chain_exact"] = True
        evidence["checks"]["c7_v2_semantic_closed_green"] = True

        print()
        print("2. GIT BASELINE")
        print("-" * 120)

        git_probe = git_text("rev-parse", "--is-inside-work-tree")
        git_available = (
            git_probe["available"]
            and git_probe["returncode"] == 0
            and git_probe["stdout"].strip().lower() == "true"
        )
        print("Git repository detected:", git_available)

        tracked_manifest_lines: list[str] = []

        if git_available:
            head = git_text("rev-parse", "HEAD")
            branch = git_text("rev-parse", "--abbrev-ref", "HEAD")
            status = git_text("status", "--porcelain=v1", "-uall")
            tracked = git_text("ls-files", "-z")

            if any(
                item["returncode"] != 0
                for item in [head, branch, status, tracked]
            ):
                raise RuntimeError(
                    "One or more Git baseline commands failed"
                )

            tracked_names = [
                name
                for name in tracked["stdout"].split("\x00")
                if name
            ]

            missing_tracked = []
            for name in sorted(tracked_names, key=str.lower):
                path = ROOT / name
                if not path.is_file():
                    missing_tracked.append(name)
                    continue
                tracked_manifest_lines.append(
                    digest(path) + "  " + Path(name).as_posix()
                )

            if missing_tracked:
                raise RuntimeError(
                    "Tracked files missing from worktree: "
                    + repr(missing_tracked[:20])
                )

            write_once(
                TRACKED_SUMS,
                ("\n".join(tracked_manifest_lines) + "\n").encode("utf-8"),
            )
            write_once(
                GIT_STATUS,
                status["stdout"].encode("utf-8"),
            )

            evidence["git"] = {
                "detected": True,
                "head": head["stdout"].strip(),
                "branch": branch["stdout"].strip(),
                "tracked_file_count": len(tracked_manifest_lines),
                "tracked_manifest_sha256": digest(TRACKED_SUMS),
                "status_porcelain_sha256": digest(GIT_STATUS),
                "worktree_clean": not bool(status["stdout"].strip()),
                "status_line_count": len(
                    [line for line in status["stdout"].splitlines() if line]
                ),
            }
        else:
            write_once(TRACKED_SUMS, b"<git repository not detected>\n")
            write_once(GIT_STATUS, b"<git repository not detected>\n")
            evidence["git"] = {
                "detected": False,
                "probe": git_probe,
                "tracked_file_count": 0,
                "tracked_manifest_sha256": digest(TRACKED_SUMS),
                "status_porcelain_sha256": digest(GIT_STATUS),
            }

        print("Git HEAD:", evidence["git"].get("head", "<none>"))
        print("Git branch:", evidence["git"].get("branch", "<none>"))
        print(
            "Git tracked files:",
            evidence["git"].get("tracked_file_count", 0),
        )
        print(
            "Git worktree clean:",
            evidence["git"].get("worktree_clean", "<n/a>"),
        )

        evidence["checks"]["git_baseline_captured"] = True

        print()
        print("3. PRODUCTION SOURCE SURFACE")
        print("-" * 120)

        production_files = discover_production_files()
        if not production_files:
            raise RuntimeError(
                "No production/source files discovered"
            )

        prod_lines = [
            digest(path) + "  " + rel(path)
            for path in production_files
        ]
        write_once(
            PRODUCTION_SUMS,
            ("\n".join(prod_lines) + "\n").encode("utf-8"),
        )

        root_counts: dict[str, int] = {}
        for path in production_files:
            first = rel(path).split("/", 1)[0]
            root_counts[first] = root_counts.get(first, 0) + 1

        print("production/source files:", len(production_files))
        for name, count in sorted(root_counts.items()):
            print(" ", name, count)

        evidence["production_surface"] = {
            "file_count": len(production_files),
            "root_counts": root_counts,
            "sha256_manifest": digest(PRODUCTION_SUMS),
        }
        evidence["checks"]["production_surface_captured"] = True

        print()
        print("4. RUNTIME / DEPENDENCY BASELINE")
        print("-" * 120)

        pip_result = pip_freeze_all()
        if not pip_result["available"] or pip_result["returncode"] != 0:
            raise RuntimeError(
                "pip freeze --all failed: " + pip_result["stderr"]
            )

        write_once(
            PIP_FREEZE,
            pip_result["stdout"].encode("utf-8"),
        )

        runtime = {
            "python_executable": sys.executable,
            "python_version": sys.version,
            "python_version_info": list(sys.version_info[:5]),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "implementation": platform.python_implementation(),
            "cwd": str(Path.cwd()),
            "project_root": str(ROOT),
            "pip_freeze_sha256": digest(PIP_FREEZE),
            "pip_freeze_line_count": len(
                [line for line in pip_result["stdout"].splitlines() if line]
            ),
            "nonsecret_environment": {
                name: os.environ.get(name)
                for name in NONSECRET_ENV_VARS
            },
            "secret_presence_only": {
                name: bool(os.environ.get(name))
                for name in SECRET_VARS
            },
        }
        write_json_once(RUNTIME_JSON, runtime)
        evidence["runtime"] = runtime
        evidence["checks"]["runtime_dependencies_captured"] = True

        print("Python:", sys.version.split()[0])
        print("pip freeze entries:", runtime["pip_freeze_line_count"])
        print("Secrets persisted: False")

        print()
        print("5. CANDIDATE ENTRYPOINTS / CONFIG DISCOVERY")
        print("-" * 120)

        candidates = candidate_entrypoints(production_files)
        configs = [
            {
                "path": rel(path),
                "sha256": digest(path),
            }
            for path in production_files
            if path.name in CONFIG_NAMES
            or path.suffix.lower() in {".toml", ".yaml", ".yml", ".ini", ".cfg"}
        ]

        entry_payload = {
            "candidate_entrypoints": candidates,
            "candidate_entrypoint_count": len(candidates),
            "config_files": configs,
            "config_file_count": len(configs),
            "note": (
                "Discovery only. P2-01 will determine the real production FULL AUTO path; "
                "no candidate is assumed to be canonical yet."
            ),
        }
        write_json_once(ENTRYPOINTS_JSON, entry_payload)

        print("candidate entrypoints:", len(candidates))
        print("config files:", len(configs))
        evidence["checks"]["entrypoint_config_discovery_captured"] = True

        print()
        print("6. FUTURE E2E TARGET DECLARATION")
        print("-" * 120)
        print("Confluence E2E space name:", E2E_SPACE_NAME)
        print("Space contacted by P2-00: False")
        print("Space created by P2-00: False")

        evidence["checks"]["e2e_space_name_frozen_EKB_E2E"] = True

        print()
        print("7. WRITE CRITICAL ANCHOR MANIFEST / FINAL SELF-SEAL")
        print("-" * 120)

        write_json_once(
            CRITICAL_JSON,
            evidence["critical_anchors"],
        )

        evidence["artifacts"] = {
            "git_tracked_sha256sums": rel(TRACKED_SUMS),
            "production_surface_sha256sums": rel(PRODUCTION_SUMS),
            "git_status_porcelain": rel(GIT_STATUS),
            "pip_freeze_all": rel(PIP_FREEZE),
            "runtime_environment": rel(RUNTIME_JSON),
            "candidate_entrypoints_and_configs": rel(ENTRYPOINTS_JSON),
            "critical_anchor_hashes": rel(CRITICAL_JSON),
        }
        evidence["artifact_hashes"] = {
            key: digest(ROOT / value)
            for key, value in evidence["artifacts"].items()
        }
        evidence["checks"]["zero_network"] = True
        evidence["checks"]["zero_confluence_contact"] = True
        evidence["checks"]["zero_production_modification"] = True

        if not all(evidence["checks"].values()):
            raise RuntimeError(
                "One or more P2-00 freeze checks are false"
            )

        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "EKB_RPC_PRE_E2E_PRODUCTION_BASELINE_FROZEN_P2_00"
        )
        evidence["decision"] = (
            "Baseline frozen before P2 end-to-end FULL AUTO review. No product change is "
            "authorized without explicit evidence from the P2 review. P2-01 real pipeline "
            "and production entrypoint mapping is authorized."
        )

        write_json_once(EVIDENCE, evidence)

        print("classification:", evidence["classification"])
        print("P2-00 BASELINE FROZEN: YES")
        print("P2-01 PIPELINE MAPPING AUTHORIZED: YES")

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = "P2_00_PRE_E2E_BASELINE_FREEZE_RED"
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        evidence["decision"] = (
            "Preserve any P2-00 partial artifacts. Do not modify product code until the "
            "freeze failure is understood."
        )

        if not OUTPUT_DIR.exists():
            OUTPUT_DIR.mkdir(parents=True)
        if not EVIDENCE.exists():
            EVIDENCE.write_bytes(canonical_json_bytes(evidence))

        print()
        print("P2-00 RED:", evidence["error"])
        print("P2-01 PIPELINE MAPPING AUTHORIZED: NO")

    finally:
        if EVIDENCE.exists():
            print()
            print("Evidence:", rel(EVIDENCE))
            print("Evidence SHA256:", digest(EVIDENCE))
        print("Network used: False")
        print("Confluence contacted: False")
        print("Production modified: False")

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
