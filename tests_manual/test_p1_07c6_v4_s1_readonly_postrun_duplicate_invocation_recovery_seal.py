"""
P1-07C6-V4-S1 — READ-ONLY POST-RUN SEAL AFTER ACCIDENTAL DUPLICATE INVOCATION

ZERO NETWORK.
ZERO CONFLUENCE WRITES.
ZERO CHECKPOINT WRITES.
ZERO PRODUCTION WRITES.

Purpose
-------
The V4 command was invoked twice.

Observed second invocation:
- failed immediately in the frozen-chain gate because progress.json had already
  changed from the historical pre-V4 hash;
- made 0 network requests / 0 mutation attempts;
- nevertheless reported that V4 manifest, V4 meta and COMPLETED.json already
  existed.

The V4 launcher writes COMPLETED.json only in its full-GREEN branch.
The first console output was overwritten by the second shell redirection, but
each V4 invocation writes a distinct timestamped JSON evidence file.

This seal independently proves:
1. current production / D8 / V4 launcher are frozen;
2. V4 manifest/meta/progress/journal/COMPLETED have the exact observed hashes;
3. manifest = 5,966 rows = 5,961 CREATE + 4 UPDATE + 1 ADOPT;
4. current persisted state = 256/256 documents, 5,966 SUCCESS, 0 FAILED,
   0 EXHAUSTED, 13/13 completed batches;
5. COMPLETED.json is internally coherent with current hashes/state;
6. exactly one retained V4 run evidence is full GREEN;
7. the known second V4 run is a harmless duplicate-rerun RED with
   zero network and zero mutation attempts;
8. pre-V4 progress/journal backups preserve the exact historical hashes.

If all checks pass, C6-V4 is formally recoverable as CLOSED/GREEN despite the
overwritten console output, and C7 GET-only final seal is authorized.
"""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
STAGE4_SUMS = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "STAGE4_CHUNKED_SHA256SUMS.txt"
)
D8_V3_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d8_v3"
    / "distinct_post_patch_oversized_annex_sharding_behavioral_green.json"
)
V4_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_v4_guarded_sharded_annex_continuation_auto_rollout.py"
)

C6_DIR = ROOT / "tests_manual" / "test_p1_07c6"
RUNS_DIR = C6_DIR / "runs"
STATES_DIR = C6_DIR / "document_states"
MANIFEST = C6_DIR / "continuation_manifest_v4.jsonl"
BATCHES = C6_DIR / "continuation_batches_v4.json"
META = C6_DIR / "continuation_meta_v4.json"
PROGRESS = C6_DIR / "progress.json"
JOURNAL = C6_DIR / "mutation_journal.jsonl"
COMPLETED = C6_DIR / "COMPLETED.json"

PROGRESS_BACKUP = (
    C6_DIR / "progress.json.p1_07c6_v4_pre_shard_continuation.bak"
)
JOURNAL_BACKUP = (
    C6_DIR / "mutation_journal.jsonl.p1_07c6_v4_pre_shard_continuation.bak"
)
STATE_BACKUP_32017 = (
    STATES_DIR
    / "32017R1486.json.p1_07c6_v4_pre_shard_continuation.bak"
)
STATE_BACKUP_32018 = (
    STATES_DIR
    / "32018R0688.json.p1_07c6_v4_pre_shard_continuation.bak"
)

KNOWN_SECOND_RUN = (
    RUNS_DIR
    / "20260817T213018.629743Z_p1_07c6_v4_sharded_continuation_auto_rollout.json"
)

OUTPUT_DIR = (
    ROOT / "tests_manual" / "test_p1_07c6_v4_s1_postrun_seal"
)
EVIDENCE = OUTPUT_DIR / "v4_postrun_duplicate_invocation_recovery_seal.json"

EXPECTED = {
    PRODUCTION:
        "ce72fb6a215af60f2429bc8aa70c91d90b3f9b9c0ef4c7a5160d96fa23c86004",
    STAGE4_SUMS:
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    D8_V3_EVIDENCE:
        "7eb6780efcc98ba54aa30d4ae475322b5bd2bbf2308fa255b25f639b49bb55b4",
    V4_HARNESS:
        "95da41465fb906dd90bb1f4f00d710b62177a884544df70802bd836eed08400a",
    MANIFEST:
        "86d09dbd88c3260f41383501fec45b262feb9555f36fba4e92c0d935c66fdd83",
    META:
        "1e449993b08fb6252efa124e7bbef688bb730874da5cc876d45697f68e9e522d",
    PROGRESS:
        "03e2cfb9c28821a973e340583500aaf06f320dcb8630d657269a591458dcd57b",
    JOURNAL:
        "a971ad83d868b8a6178b258b9ce78a1c2b7df171e63d2f2b34749c61aae19842",
    COMPLETED:
        "2ecd0044b183cd25e7d2929dacf743dd165f8228bcdf2d803caee94fa004530c",
    KNOWN_SECOND_RUN:
        "02b954272a92329c5ca16ae5a4ddaa2b0fb7e4042ff1c78399b3639488a2b77f",
    PROGRESS_BACKUP:
        "35bb6304f3addc20d843ef0215e33b121155a75acafd0443a1cbb3e2f7bcef6e",
    JOURNAL_BACKUP:
        "e8dcff49f0f23eb69e1e3b513387dc7609c05ef93621dc1a5d482c8c0a5e38e9",
}

EXPECTED_DOCS = 256
EXPECTED_OPS = 5966
EXPECTED_CREATE = 5961
EXPECTED_UPDATE = 4
EXPECTED_ADOPT = 1
EXPECTED_BATCHES = 13
BODY_LIMIT = 4 * 1024 * 1024


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise RuntimeError(
                    f"Non-object JSONL row at line {line_no}: {path}"
                )
            rows.append(row)
    return rows


def combined_state_digest() -> str:
    rows = []
    for path in sorted(STATES_DIR.glob("*.json")):
        rows.append(path.name + " " + digest(path))
    return text_digest("\n".join(rows) + ("\n" if rows else ""))


def write_evidence(payload: dict[str, Any]) -> None:
    if OUTPUT_DIR.exists():
        raise RuntimeError(
            "S1 output directory already exists; refusing rerun"
        )
    OUTPUT_DIR.mkdir(parents=True)
    EVIDENCE.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C6-V4-S1 — READ-ONLY POST-RUN SEAL "
        "AFTER ACCIDENTAL DUPLICATE INVOCATION"
    )
    print("=" * 120)

    result: dict[str, Any] = {
        "phase": "P1-07C6-V4-S1",
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "first_green_run": None,
        "known_second_run": None,
        "error": None,
        "network_requests": [],
        "network_write_attempts": [],
    }

    try:
        print()
        print("1. FROZEN CURRENT ARTIFACTS")
        print("-" * 120)

        for path, expected_sha in EXPECTED.items():
            if not path.exists():
                print(path.relative_to(ROOT), "MISSING")
                raise RuntimeError(
                    "Expected frozen artifact missing: "
                    + str(path.relative_to(ROOT))
                )

            actual = digest(path)
            passed = actual == expected_sha
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")

            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: "
                    + str(path.relative_to(ROOT))
                    + " actual="
                    + actual
                )

        for path in [STATE_BACKUP_32017, STATE_BACKUP_32018, BATCHES]:
            if not path.exists():
                raise RuntimeError(
                    "Expected V4 artifact missing: "
                    + str(path.relative_to(ROOT))
                )
            print(path.relative_to(ROOT), "PRESENT")

        print()
        print("2. CURRENT V4 MANIFEST CONTRACT")
        print("-" * 120)

        manifest = load_jsonl(MANIFEST)
        counts = Counter(
            str(row.get("rollout_action") or "")
            for row in manifest
        )
        titles = [
            str(row.get("title") or "")
            for row in manifest
        ]
        docs = {
            str(row.get("reg_id") or "")
            for row in manifest
        }

        manifest_checks = {
            "rows_5966": len(manifest) == EXPECTED_OPS,
            "create_5961": counts["CREATE"] == EXPECTED_CREATE,
            "update_4":
                counts["UPDATE_EXISTING_C4F"] == EXPECTED_UPDATE,
            "adopt_1":
                counts["ADOPT_EXISTING_C4F"] == EXPECTED_ADOPT,
            "titles_unique":
                len(set(titles)) == EXPECTED_OPS,
            "documents_256":
                len(docs) == EXPECTED_DOCS,
            "titles_nonempty":
                all(bool(title) for title in titles),
            "titles_lte_255":
                all(len(title) <= 255 for title in titles),
            "bodies_lte_4MiB":
                all(
                    int(row.get("body_utf8_bytes") or 0) <= BODY_LIMIT
                    for row in manifest
                ),
        }

        for name, passed in manifest_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(manifest_checks.values()):
            raise RuntimeError(
                "Current V4 manifest contract failed"
            )

        print()
        print("3. CURRENT PROGRESS / STATE CONTRACT")
        print("-" * 120)

        progress = load_json(PROGRESS)
        actual_state_digest = combined_state_digest()

        progress_checks = {
            "schema_version_4":
                progress.get("schema_version") == 4,
            "documents_total_256":
                progress.get("documents_total") == EXPECTED_DOCS,
            "documents_complete_256":
                progress.get("documents_complete") == EXPECTED_DOCS,
            "logical_operations_5966":
                progress.get("logical_operations_total") == EXPECTED_OPS,
            "state_operations_present_5966":
                progress.get("state_operations_present") == EXPECTED_OPS,
            "success_5966":
                progress.get("success_operations") == EXPECTED_OPS,
            "failed_0":
                progress.get("failed_operations") == 0,
            "exhausted_0":
                progress.get("exhausted_operations") == 0,
            "completed_batches_13":
                progress.get("completed_batch_count") == EXPECTED_BATCHES,
            "completed_batch_ids_exact":
                progress.get("completed_batches")
                == list(range(1, EXPECTED_BATCHES + 1)),
            "combined_state_digest_exact":
                progress.get("combined_state_digest")
                == actual_state_digest,
        }

        for name, passed in progress_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(progress_checks.values()):
            raise RuntimeError(
                "Current V4 progress/state contract failed"
            )

        document_states = progress.get("document_states") or {}
        if len(document_states) != EXPECTED_DOCS:
            raise RuntimeError(
                "Progress does not contain exactly 256 document states"
            )

        bad_docs = []
        for reg_id, anatomy in document_states.items():
            if not isinstance(anatomy, dict):
                bad_docs.append((reg_id, "not_dict"))
                continue
            if not anatomy.get("all_success"):
                bad_docs.append((reg_id, "not_all_success"))
            if int(anatomy.get("failed") or 0) != 0:
                bad_docs.append((reg_id, "failed"))
            if int(anatomy.get("exhausted") or 0) != 0:
                bad_docs.append((reg_id, "exhausted"))

        print(
            "all 256 document anatomies all_success:",
            "PASS" if not bad_docs else "FAIL",
        )
        if bad_docs:
            raise RuntimeError(
                "Non-GREEN document states remain: " + repr(bad_docs[:10])
            )

        print()
        print("4. COMPLETED.json COHERENCE")
        print("-" * 120)

        completed = load_json(COMPLETED)
        completed_checks = {
            "status_GREEN":
                completed.get("status") == "GREEN",
            "classification_exact":
                completed.get("classification")
                == "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GREEN_V4",
            "production_exact":
                completed.get("production_sha256")
                == EXPECTED[PRODUCTION],
            "d8_v3_exact":
                completed.get("d8_v3_evidence_sha256")
                == EXPECTED[D8_V3_EVIDENCE],
            "manifest_exact":
                completed.get("v4_manifest_sha256")
                == EXPECTED[MANIFEST],
            "meta_exact":
                completed.get("v4_meta_sha256")
                == EXPECTED[META],
            "logical_5966":
                completed.get("logical_operations") == EXPECTED_OPS,
            "create_5961":
                completed.get("create_operations") == EXPECTED_CREATE,
            "update_4":
                completed.get("update_operations") == EXPECTED_UPDATE,
            "adopt_1":
                completed.get("adopt_operations") == EXPECTED_ADOPT,
            "documents_256":
                completed.get("documents") == EXPECTED_DOCS,
            "batches_13":
                completed.get("batches") == EXPECTED_BATCHES,
            "combined_state_digest_current":
                completed.get("combined_state_digest")
                == actual_state_digest,
            "journal_sha_current":
                completed.get("journal_sha256")
                == EXPECTED[JOURNAL],
        }

        for name, passed in completed_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(completed_checks.values()):
            raise RuntimeError(
                "COMPLETED.json coherence failed"
            )

        print()
        print("5. RETAINED V4 RUN EVIDENCE DISCOVERY")
        print("-" * 120)

        run_files = sorted(
            RUNS_DIR.glob(
                "*_p1_07c6_v4_sharded_continuation_auto_rollout.json"
            )
        )

        print("V4 run evidence files:", len(run_files))
        for path in run_files:
            print(" ", path.name, digest(path))

        if len(run_files) < 2:
            raise RuntimeError(
                "Expected at least two retained V4 run evidence files"
            )

        green_runs = []
        for path in run_files:
            payload = load_json(path)
            if (
                payload.get("status") == "GREEN"
                and payload.get("classification")
                == "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GREEN_V4"
            ):
                green_runs.append((path, payload))

        print("full GREEN V4 run evidence count:", len(green_runs))
        if len(green_runs) != 1:
            raise RuntimeError(
                "Expected exactly one full-GREEN V4 run evidence, got "
                + str(len(green_runs))
            )

        green_path, green = green_runs[0]

        green_progress = green.get("final_progress") or {}
        green_checks = {
            "status_GREEN":
                green.get("status") == "GREEN",
            "classification_exact":
                green.get("classification")
                == "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GREEN_V4",
            "documents_256":
                green_progress.get("documents_complete") == EXPECTED_DOCS,
            "success_5966":
                green_progress.get("success_operations") == EXPECTED_OPS,
            "failed_0":
                green_progress.get("failed_operations") == 0,
            "exhausted_0":
                green_progress.get("exhausted_operations") == 0,
            "batches_13":
                green_progress.get("completed_batch_count")
                == EXPECTED_BATCHES,
            "production_final_exact":
                green.get("production_sha256_final")
                == EXPECTED[PRODUCTION],
            "progress_final_current":
                green.get("progress_sha256_final")
                == EXPECTED[PROGRESS],
            "journal_final_current":
                green.get("journal_sha256_final")
                == EXPECTED[JOURNAL],
            "completed_final_current":
                green.get("completed_sha256_final")
                == EXPECTED[COMPLETED],
            "manifest_final_current":
                green.get("v4_manifest_sha256_final")
                == EXPECTED[MANIFEST],
            "meta_final_current":
                green.get("v4_meta_sha256_final")
                == EXPECTED[META],
        }

        for name, passed in green_checks.items():
            print(
                "first-green " + name + ":",
                "PASS" if passed else "FAIL",
            )

        if not all(green_checks.values()):
            raise RuntimeError(
                "Retained first GREEN V4 evidence does not match current seal"
            )

        mutation_attempts = green.get(
            "network_write_attempts"
        ) or []

        mutation_checks = {
            "at_least_one_real_mutation":
                any(
                    row.get("method") in {"POST", "PUT"}
                    and not row.get("blocked")
                    for row in mutation_attempts
                    if isinstance(row, dict)
                ),
            "zero_delete":
                not any(
                    row.get("method") == "DELETE"
                    for row in mutation_attempts
                    if isinstance(row, dict)
                ),
            "zero_patch":
                not any(
                    row.get("method") == "PATCH"
                    for row in mutation_attempts
                    if isinstance(row, dict)
                ),
            "zero_blocked":
                not any(
                    bool(row.get("blocked"))
                    for row in mutation_attempts
                    if isinstance(row, dict)
                ),
            "all_recorded_write_bodies_lte_4MiB":
                all(
                    int(row.get("body_utf8_bytes") or 0) <= BODY_LIMIT
                    for row in mutation_attempts
                    if isinstance(row, dict)
                    and row.get("method") in {"POST", "PUT"}
                ),
        }

        for name, passed in mutation_checks.items():
            print(
                "first-green " + name + ":",
                "PASS" if passed else "FAIL",
            )

        if not all(mutation_checks.values()):
            raise RuntimeError(
                "First GREEN mutation safety evidence failed"
            )

        result["first_green_run"] = {
            "path": str(green_path.relative_to(ROOT)),
            "sha256": digest(green_path),
            "network_request_count":
                green.get("network_request_count"),
            "network_mutation_attempt_count":
                green.get("network_mutation_attempt_count"),
            "checks": green_checks,
            "mutation_checks": mutation_checks,
        }

        print()
        print("6. KNOWN SECOND INVOCATION = HARMLESS DUPLICATE-RERUN RED")
        print("-" * 120)

        second = load_json(KNOWN_SECOND_RUN)
        second_checks = {
            "status_RED":
                second.get("status") == "RED",
            "classification_guarded_red":
                second.get("classification")
                == "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GUARDED_RED_V4",
            "error_is_progress_frozen_hash_mismatch":
                (
                    "Frozen hash mismatch: "
                    "tests_manual\\test_p1_07c6\\progress.json"
                )
                in str(second.get("error") or ""),
            "network_request_count_0":
                second.get("network_request_count") == 0,
            "network_mutation_count_0":
                second.get("network_mutation_attempt_count") == 0,
            "network_requests_empty":
                second.get("network_requests") == [],
            "network_write_attempts_empty":
                second.get("network_write_attempts") == [],
            "local_state_migration_not_applied":
                second.get("local_state_migration_applied") is False,
            "remote_mutation_not_reached":
                second.get("remote_mutation_reached") is False,
            "production_current":
                second.get("production_sha256_final")
                == EXPECTED[PRODUCTION],
            "progress_current":
                second.get("progress_sha256_final")
                == EXPECTED[PROGRESS],
            "journal_current":
                second.get("journal_sha256_final")
                == EXPECTED[JOURNAL],
            "completed_current":
                second.get("completed_sha256_final")
                == EXPECTED[COMPLETED],
            "manifest_current":
                second.get("v4_manifest_sha256_final")
                == EXPECTED[MANIFEST],
            "meta_current":
                second.get("v4_meta_sha256_final")
                == EXPECTED[META],
        }

        for name, passed in second_checks.items():
            print(
                "second-rerun " + name + ":",
                "PASS" if passed else "FAIL",
            )

        if not all(second_checks.values()):
            raise RuntimeError(
                "Known second V4 invocation is not the expected harmless "
                "duplicate-rerun RED"
            )

        result["known_second_run"] = {
            "path": str(KNOWN_SECOND_RUN.relative_to(ROOT)),
            "sha256": digest(KNOWN_SECOND_RUN),
            "checks": second_checks,
        }

        print()
        print("7. PRE-V4 BACKUP / META COHERENCE")
        print("-" * 120)

        meta = load_json(META)

        backup_checks = {
            "progress_backup_historical_exact":
                digest(PROGRESS_BACKUP)
                == "35bb6304f3addc20d843ef0215e33b121155a75acafd0443a1cbb3e2f7bcef6e",
            "journal_backup_historical_exact":
                digest(JOURNAL_BACKUP)
                == "e8dcff49f0f23eb69e1e3b513387dc7609c05ef93621dc1a5d482c8c0a5e38e9",
            "meta_progress_backup_exact":
                meta.get("progress_backup_sha256")
                == digest(PROGRESS_BACKUP),
            "meta_journal_backup_exact":
                meta.get("journal_backup_sha256")
                == digest(JOURNAL_BACKUP),
            "meta_target_5966":
                meta.get("target_operations") == EXPECTED_OPS,
            "meta_create_5961":
                meta.get("target_create") == EXPECTED_CREATE,
            "meta_update_4":
                meta.get("target_update") == EXPECTED_UPDATE,
            "meta_adopt_1":
                meta.get("target_adopt") == EXPECTED_ADOPT,
            "meta_manifest_exact":
                meta.get("v4_manifest_sha256") == EXPECTED[MANIFEST],
            "32017_backup_hash_matches_meta":
                digest(STATE_BACKUP_32017)
                == meta.get("32017_backup_sha256"),
            "32018_backup_hash_matches_meta":
                digest(STATE_BACKUP_32018)
                == meta.get("32018_backup_sha256"),
        }

        for name, passed in backup_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(backup_checks.values()):
            raise RuntimeError(
                "Pre-V4 backup/meta coherence failed"
            )

        result["checks"] = {
            **manifest_checks,
            **progress_checks,
            **completed_checks,
            **backup_checks,
            "one_retained_full_green_v4_run": True,
            "first_green_evidence_matches_current_seal": True,
            "first_green_mutation_safety_green": True,
            "second_duplicate_rerun_harmless_zero_network": True,
            "production_immutable": True,
            "zero_network_in_S1": True,
            "zero_writes_in_S1": True,
        }

        result["status"] = "GREEN"
        result["classification"] = (
            "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GREEN_V4_"
            "RECOVERED_AFTER_HARMLESS_DUPLICATE_RERUN"
        )
        result["decision"] = (
            "C6-V4 is CLOSED/GREEN. The second invocation was a harmless "
            "read-before-mutation duplicate rerun. C7 independent GET-only "
            "final seal is authorized."
        )
        result["current"] = {
            "production_sha256": digest(PRODUCTION),
            "manifest_sha256": digest(MANIFEST),
            "meta_sha256": digest(META),
            "progress_sha256": digest(PROGRESS),
            "journal_sha256": digest(JOURNAL),
            "completed_sha256": digest(COMPLETED),
            "combined_state_digest": actual_state_digest,
        }

        print()
        print(
            "classification:",
            result["classification"],
        )
        print("C6-V4 CLOSED/GREEN: YES")
        print("C7 AUTHORIZED: YES")

    except Exception as exc:
        result["status"] = "RED"
        result["classification"] = (
            "P1_07C6_V4_S1_POSTRUN_SEAL_RED"
        )
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["decision"] = (
            "Do not rerun C6-V4. Preserve all current artifacts and inspect "
            "the failed read-only seal invariant."
        )
        print()
        print("S1 RED:", result["error"])
        print("C6-V4 CLOSED/GREEN: NOT YET SEALED")
        print("C7 AUTHORIZED: NO")

    finally:
        result["network_requests"] = []
        result["network_write_attempts"] = []
        write_evidence(result)
        print()
        print("Evidence:", EVIDENCE.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE))
        print("Network requests: []")
        print("Network write attempts: []")

    return 0 if result["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
