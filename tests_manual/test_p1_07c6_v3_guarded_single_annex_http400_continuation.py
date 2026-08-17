"""
P1-07C6-V3 — GUARDED SINGLE-ANNEX HTTP-400 CONTINUATION WRAPPER

THIS SCRIPT MAY PERFORM REAL CONFLUENCE WRITES.

Why V3 is a wrapper
-------------------
The frozen C6-V2 launcher successfully fixed the synthetic-parent orchestration
defect and advanced the real rollout to:

    138 / 256 documents complete
    4,422 / 5,910 logical operations SUCCESS
    0 FAILED
    1 EXHAUSTED

The only remaining failure at that point is:

    reg_id  = 32018R0688
    title   = ANNEX I ... — 32018R0688
    result  = HTTP 400 Bad Request
    state   = 11 SUCCESS + 1 EXHAUSTED

V3 deliberately does NOT duplicate or rewrite the proven C6-V2 rollout engine.
It:

1. freezes the exact C6-V2 partial evidence and persistent artifacts;
2. GET-checks that the failed Annex title does not already exist remotely;
3. backs up the 32018R0688 state byte-for-byte;
4. preserves exactly 11 SUCCESS operations;
5. rearms exactly one HTTP-400 EXHAUSTED Annex operation;
6. adds detailed HTTP error capture (Atlassian response JSON/text, body size);
7. invokes the frozen C6-V2 main() to resume all remaining batches.

If the Annex returns HTTP 400 again, C6-V2 stops at that same document and V3
preserves the detailed Atlassian error for diagnosis.

If the Annex succeeds, the frozen C6-V2 engine automatically resumes the rest
of the 13-batch rollout.

No DELETE, PATCH, reset, rollback or checkpoint deletion is performed.

Required acknowledgements
-------------------------
All historical C6/C6-V2 ACKs remain required by the frozen V2 launcher, plus:

    EKB_C6_V3_ANNEX_400_RECOVERY_ACK=YES
    EKB_C6_V3_PRESERVE_4422_SUCCESS_ACK=YES
    EKB_C6_V3_REARM_ONE_EXHAUSTED_ACK=YES
"""

from __future__ import annotations

import copy
from datetime import datetime, timezone
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c6"
RUNS_DIR = OUTPUT_DIR / "runs"
STATES_DIR = OUTPUT_DIR / "document_states"
JOURNAL_PATH = OUTPUT_DIR / "mutation_journal.jsonl"
PROGRESS_PATH = OUTPUT_DIR / "progress.json"
COMPLETED_PATH = OUTPUT_DIR / "COMPLETED.json"
ROLLOUT_META_PATH = OUTPUT_DIR / "rollout_meta.json"

V2_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_v2_guarded_continuation_after_parent_manifest_red.py"
)
V2_RUN_EVIDENCE = (
    RUNS_DIR
    / "20260817T180324.674596Z_p1_07c6_v2_guarded_continuation_auto_rollout.json"
)
V2_CONTINUATION_META = OUTPUT_DIR / "continuation_meta_v2.json"
V2_FIRST_BACKUP = (
    STATES_DIR
    / "02002L0087-20240109.json.p1_07c6_v2_pre_parent_manifest_recovery.bak"
)

TARGET_REG_ID = "32018R0688"
TARGET_STATE = STATES_DIR / (TARGET_REG_ID + ".json")
TARGET_BACKUP = (
    STATES_DIR
    / (
        TARGET_REG_ID
        + ".json.p1_07c6_v3_pre_annex_400_recovery.bak"
    )
)
V3_CONTINUATION_META = OUTPUT_DIR / "continuation_meta_v3.json"

C5_MANIFEST = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_manifest_v2.jsonl"
)

EXPECTED_V2_HARNESS_SHA256 = (
    "5a5525e163187b7d7bc54cd11cf74cc760a267be3ddbafd090009561c3c758a3"
)
EXPECTED_V2_RUN_EVIDENCE_SHA256 = (
    "f838164fb52083857313d74652fde6f1e95331c44bb5c8c1d8801a55b835bc31"
)
EXPECTED_V2_JOURNAL_SHA256 = (
    "461e50e41939a74b996432f7bb98f57bb27cf2d0efb773433bdda13b8cb08b9a"
)
EXPECTED_V2_PROGRESS_SHA256 = (
    "fef6d0697a43d7798ef6925af9e244ced254024706aa747a1f6f79a36877e060"
)
EXPECTED_V2_CONTINUATION_META_SHA256 = (
    "25655dbd54093b07da06f5c423b203ab4802aebe499cd68245ddd432dd39f607"
)
EXPECTED_V2_FIRST_BACKUP_SHA256 = (
    "0362387ecca52be67fa78f52d497672d1a2f95aeace0c8e497daa9b6bb15988f"
)

EXPECTED_PRODUCTION_SHA256 = (
    "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821"
)
EXPECTED_STAGE4_SHA256 = (
    "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0"
)
EXPECTED_C4F_STATE_SHA256 = (
    "ec1b58ea653449f4f530b630e61891573bf536239b4d026757ed53395e2415f3"
)

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"

V3_ACKS = {
    "EKB_C6_V3_ANNEX_400_RECOVERY_ACK": "YES",
    "EKB_C6_V3_PRESERVE_4422_SUCCESS_ACK": "YES",
    "EKB_C6_V3_REARM_ONE_EXHAUSTED_ACK": "YES",
}

EXPECTED_V2_ACKS = {
    "EKB_C6_FULL_ROLLOUT_ACK": "YES",
    "EKB_C6_5909_MUTATIONS_ACK": "YES",
    "EKB_C6_THREE_EXISTING_UPDATES_ACK": "YES",
    "EKB_C6_AUTORUN_ALL_BATCHES_ACK": "YES",
    "EKB_C6_FRESH_TOKEN_ACK": "YES",
    "EKB_C6_V2_PARENT_MANIFEST_RECOVERY_ACK": "YES",
    "EKB_C6_V2_PRESERVE_7_SUCCESS_ACK": "YES",
    "EKB_C6_V2_REARM_40_EXHAUSTED_ACK": "YES",
}


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(str(value).encode("utf-8")).hexdigest()


def clean_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme and parsed.netloc:
        return parsed.scheme + "://" + parsed.netloc + parsed.path
    return str(url).split("?", 1)[0]


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            line = line.rstrip("\n")
            if not line:
                continue
            try:
                value = json.loads(line)
            except Exception as exc:
                raise RuntimeError(
                    f"Invalid JSONL {path.relative_to(ROOT)} line {line_no}: {exc}"
                ) from exc
            if not isinstance(value, dict):
                raise RuntimeError(
                    f"Non-object JSONL row {path.relative_to(ROOT)} line {line_no}"
                )
            rows.append(value)
    return rows


def canonical_json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n"
    ).encode("utf-8")


def atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = canonical_json_bytes(payload)

    with tempfile.NamedTemporaryFile(
        mode="wb",
        dir=str(path.parent),
        prefix=path.name + ".",
        suffix=".tmp",
        delete=False,
    ) as fh:
        tmp = Path(fh.name)
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())

    os.replace(tmp, path)


def write_json_once(path: Path, payload: Any) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite immutable artifact: "
            + str(path.relative_to(ROOT))
        )
    atomic_write_json(path, payload)


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = (
        json.dumps(row, ensure_ascii=False, sort_keys=True)
        + "\n"
    ).encode("utf-8")
    with path.open("ab") as fh:
        fh.write(line)
        fh.flush()
        os.fsync(fh.fileno())


def load_v2_module():
    spec = importlib.util.spec_from_file_location(
        "p1_07c6_v2_frozen",
        V2_HARNESS,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load frozen C6-V2 harness")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate_exact_v2_partial() -> dict[str, Any]:
    frozen = {
        V2_HARNESS: EXPECTED_V2_HARNESS_SHA256,
        V2_RUN_EVIDENCE: EXPECTED_V2_RUN_EVIDENCE_SHA256,
        JOURNAL_PATH: EXPECTED_V2_JOURNAL_SHA256,
        PROGRESS_PATH: EXPECTED_V2_PROGRESS_SHA256,
        V2_CONTINUATION_META: EXPECTED_V2_CONTINUATION_META_SHA256,
        V2_FIRST_BACKUP: EXPECTED_V2_FIRST_BACKUP_SHA256,
    }

    for path, expected in frozen.items():
        if not path.is_file():
            raise RuntimeError(
                "Required frozen C6-V2 artifact missing: "
                + str(path.relative_to(ROOT))
            )
        actual = digest(path)
        if actual != expected:
            raise RuntimeError(
                "Frozen C6-V2 hash mismatch for "
                + str(path.relative_to(ROOT))
                + ": expected="
                + expected
                + " actual="
                + actual
            )

    run = load_json(V2_RUN_EVIDENCE)
    progress = load_json(PROGRESS_PATH)

    checks = {
        "v2_status_partial_red": run.get("status") == "PARTIAL_RED",
        "v2_classification_exact": (
            run.get("classification")
            == "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_PARTIAL_PERSISTED_V2"
        ),
        "documents_complete_138": progress.get("documents_complete") == 138,
        "success_operations_4422": progress.get("success_operations") == 4422,
        "failed_operations_0": progress.get("failed_operations") == 0,
        "exhausted_operations_1": progress.get("exhausted_operations") == 1,
        "production_exact": (
            run.get("production_sha256_final")
            == EXPECTED_PRODUCTION_SHA256
        ),
        "stage4_exact": (
            run.get("stage4_sums_sha256_final")
            == EXPECTED_STAGE4_SHA256
        ),
        "c4f_state_exact": (
            run.get("c4f_state_sha256_final")
            == EXPECTED_C4F_STATE_SHA256
        ),
        "completed_absent": not COMPLETED_PATH.exists(),
    }

    if not all(checks.values()):
        raise RuntimeError(
            "C6-V2 partial semantic gate failed: " + repr(checks)
        )

    return {
        "checks": checks,
        "run": run,
        "progress": progress,
    }


def target_state_anatomy() -> dict[str, Any]:
    if not TARGET_STATE.is_file():
        raise RuntimeError(
            "Target partial state missing: "
            + str(TARGET_STATE.relative_to(ROOT))
        )

    state = load_json(TARGET_STATE)
    operations = state.get("operations") or {}

    if state.get("schema_version") != 1:
        raise RuntimeError("Target state schema_version is not 1")

    if len(operations) != 12:
        raise RuntimeError(
            "32018R0688 must have exactly 12 state operations, got "
            + str(len(operations))
        )

    success = []
    exhausted = []
    other = []

    for key, row in operations.items():
        if not isinstance(row, dict):
            other.append((key, row))
            continue

        if row.get("status") == "SUCCESS":
            success.append((key, row))
        elif row.get("status") == "EXHAUSTED":
            exhausted.append((key, row))
        else:
            other.append((key, row))

    if len(success) != 11 or len(exhausted) != 1 or other:
        raise RuntimeError(
            "32018R0688 state is not exact 11 SUCCESS + 1 EXHAUSTED: "
            + repr(
                {
                    "success": len(success),
                    "exhausted": len(exhausted),
                    "other": [key for key, _ in other],
                }
            )
        )

    success_ids = [
        str(row.get("page_id"))
        for _, row in success
        if row.get("page_id") is not None
    ]
    if len(success_ids) != 11 or len(set(success_ids)) != 11:
        raise RuntimeError(
            "32018R0688 11 SUCCESS rows do not have 11 distinct page IDs"
        )

    exhausted_key, exhausted_row = exhausted[0]
    title = str(exhausted_row.get("title") or "")

    if not title.startswith("ANNEX I"):
        raise RuntimeError(
            "Single EXHAUSTED operation is not ANNEX I: " + repr(title)
        )

    serialized = json.dumps(
        exhausted_row,
        ensure_ascii=False,
        sort_keys=True,
    )
    if "400 Client Error" not in serialized or "Bad Request" not in serialized:
        raise RuntimeError(
            "Single EXHAUSTED ANNEX I does not carry expected HTTP 400 signature"
        )

    manifest_rows = [
        row
        for row in load_jsonl(C5_MANIFEST)
        if row.get("reg_id") == TARGET_REG_ID
    ]
    by_title = {
        str(row.get("title") or ""): row
        for row in manifest_rows
    }
    manifest_row = by_title.get(title)

    if not isinstance(manifest_row, dict):
        raise RuntimeError(
            "Failed ANNEX I title is absent from C5-V2 manifest"
        )

    if manifest_row.get("rollout_action") != "CREATE":
        raise RuntimeError(
            "Failed ANNEX I is not classified CREATE"
        )

    if int(manifest_row.get("title_length")) > 255:
        raise RuntimeError(
            "Failed ANNEX I title length unexpectedly exceeds 255"
        )

    return {
        "state": state,
        "state_sha256": digest(TARGET_STATE),
        "success_keys": [key for key, _ in success],
        "success_page_ids": success_ids,
        "exhausted_key": exhausted_key,
        "exhausted_row": exhausted_row,
        "title": title,
        "manifest_row": manifest_row,
    }


def get_exact_title_matches(
    *,
    session,
    title: str,
) -> list[dict[str, Any]]:
    response = session.get(
        TARGET_URL + "/api/v2/pages",
        params={
            "space-id": TARGET_SPACE_ID,
            "title": title,
            "status": "current",
            "limit": 50,
        },
        timeout=30,
    )

    if response.status_code != 200:
        response.raise_for_status()

    try:
        payload = response.json()
    except Exception as exc:
        raise RuntimeError(
            "Title-search GET did not return JSON"
        ) from exc

    return [
        item
        for item in (payload.get("results") or [])
        if isinstance(item, dict)
        and str(item.get("title") or "") == title
    ]


def migrate_once(
    *,
    session,
    wrapper_sha: str,
) -> dict[str, Any]:
    if V3_CONTINUATION_META.exists():
        meta = load_json(V3_CONTINUATION_META)

        expected = {
            "schema_version": 3,
            "wrapper_sha256": wrapper_sha,
            "historical_v2_harness_sha256": EXPECTED_V2_HARNESS_SHA256,
            "historical_v2_run_evidence_sha256": EXPECTED_V2_RUN_EVIDENCE_SHA256,
            "pre_recovery_journal_sha256": EXPECTED_V2_JOURNAL_SHA256,
            "pre_recovery_progress_sha256": EXPECTED_V2_PROGRESS_SHA256,
            "target_reg_id": TARGET_REG_ID,
            "preserved_success_count": 11,
            "rearmed_exhausted_count": 1,
        }

        mismatches = {
            key: {
                "expected": value,
                "actual": meta.get(key),
            }
            for key, value in expected.items()
            if meta.get(key) != value
        }

        if mismatches:
            raise RuntimeError(
                "Existing V3 continuation meta mismatch: " + repr(mismatches)
            )

        if not TARGET_BACKUP.is_file():
            raise RuntimeError(
                "V3 target backup missing while continuation meta exists"
            )

        if digest(TARGET_BACKUP) != meta.get("pre_recovery_state_sha256"):
            raise RuntimeError(
                "V3 target backup no longer matches frozen pre-recovery state"
            )

        return {
            "mode": "RESUME_EXISTING_V3_MIGRATION",
            "meta": meta,
        }

    anatomy = target_state_anatomy()
    title = anatomy["title"]

    exact = get_exact_title_matches(
        session=session,
        title=title,
    )

    if exact:
        raise RuntimeError(
            "Failed ANNEX I title already exists remotely before V3 rearm; "
            "refusing automatic mutation. exact_page_ids="
            + repr([str(item.get("id")) for item in exact])
        )

    if TARGET_BACKUP.exists():
        raise RuntimeError(
            "V3 backup exists without V3 continuation meta; refusing implicit recovery"
        )

    TARGET_BACKUP.write_bytes(
        TARGET_STATE.read_bytes()
    )

    if digest(TARGET_BACKUP) != anatomy["state_sha256"]:
        raise RuntimeError(
            "V3 backup differs from pre-recovery state"
        )

    state = copy.deepcopy(anatomy["state"])
    operations = state["operations"]

    original_operations = anatomy["state"]["operations"]

    for key in anatomy["success_keys"]:
        if operations[key] != original_operations[key]:
            raise RuntimeError(
                "A preserved SUCCESS row changed during V3 migration"
            )

    key = anatomy["exhausted_key"]
    row = operations[key]
    previous = copy.deepcopy(row)

    history = row.get("recovery_history")
    if not isinstance(history, list):
        history = []

    migrated_at = now_utc()

    history.append(
        {
            "at_utc": migrated_at,
            "reason": (
                "P1-07C6-V3: rearm exactly one ANNEX I HTTP 400 after GET "
                "confirmed zero exact-title remote page; frozen C6-V2 engine "
                "will retry and V3 wrapper will capture Atlassian error details "
                "if HTTP 400 persists"
            ),
            "previous": previous,
        }
    )

    row["recovery_history"] = history
    row["status"] = "FAILED"
    row["attempts"] = 0
    row["page_id"] = None
    row["action"] = None
    row["last_error"] = (
        "P1-07C6-V3_REARMED_SINGLE_ANNEX_HTTP400"
    )

    for optional in ("last_http_status", "http_status"):
        if optional in row:
            row[optional] = None

    atomic_write_json(
        TARGET_STATE,
        state,
    )

    post = target_state_anatomy_after_rearm()

    meta = {
        "schema_version": 3,
        "created_at_utc": migrated_at,
        "wrapper_sha256": wrapper_sha,
        "historical_v2_harness_sha256": EXPECTED_V2_HARNESS_SHA256,
        "historical_v2_run_evidence_sha256": EXPECTED_V2_RUN_EVIDENCE_SHA256,
        "pre_recovery_journal_sha256": EXPECTED_V2_JOURNAL_SHA256,
        "pre_recovery_progress_sha256": EXPECTED_V2_PROGRESS_SHA256,
        "historical_v2_continuation_meta_sha256": (
            EXPECTED_V2_CONTINUATION_META_SHA256
        ),
        "historical_v2_first_backup_sha256": (
            EXPECTED_V2_FIRST_BACKUP_SHA256
        ),
        "target_reg_id": TARGET_REG_ID,
        "failed_title": title,
        "failed_title_length": anatomy["manifest_row"]["title_length"],
        "failed_manifest_body_sha256": anatomy["manifest_row"]["body_sha256"],
        "pre_recovery_state_sha256": anatomy["state_sha256"],
        "backup_path": TARGET_BACKUP.relative_to(ROOT).as_posix(),
        "backup_sha256": digest(TARGET_BACKUP),
        "preserved_success_count": 11,
        "preserved_success_page_ids": sorted(anatomy["success_page_ids"]),
        "rearmed_exhausted_count": 1,
        "remote_exact_title_matches_before_rearm": 0,
        "post_migration_state_sha256": digest(TARGET_STATE),
        "post_migration_anatomy": post,
    }

    write_json_once(
        V3_CONTINUATION_META,
        meta,
    )

    append_jsonl(
        JOURNAL_PATH,
        {
            "event": "LOCAL_STATE_RECOVERY_MIGRATION_V3",
            "at_utc": migrated_at,
            "reg_id": TARGET_REG_ID,
            "title": title,
            "reason": (
                "Rearmed exactly one HTTP-400 ANNEX I after GET confirmed "
                "zero exact-title remote pages; preserved 11 SUCCESS"
            ),
            "pre_recovery_state_sha256": anatomy["state_sha256"],
            "backup_sha256": digest(TARGET_BACKUP),
            "post_migration_state_sha256": digest(TARGET_STATE),
            "remote_write": False,
        },
    )

    return {
        "mode": "FIRST_V3_SINGLE_ANNEX_MIGRATION_APPLIED",
        "meta": meta,
    }


def target_state_anatomy_after_rearm() -> dict[str, Any]:
    state = load_json(TARGET_STATE)
    operations = state.get("operations") or {}

    success = [
        row
        for row in operations.values()
        if isinstance(row, dict)
        and row.get("status") == "SUCCESS"
    ]
    failed = [
        row
        for row in operations.values()
        if isinstance(row, dict)
        and row.get("status") == "FAILED"
    ]
    exhausted = [
        row
        for row in operations.values()
        if isinstance(row, dict)
        and row.get("status") == "EXHAUSTED"
    ]

    result = {
        "operation_count": len(operations),
        "success": len(success),
        "failed": len(failed),
        "exhausted": len(exhausted),
    }

    if result != {
        "operation_count": 12,
        "success": 11,
        "failed": 1,
        "exhausted": 0,
    }:
        raise RuntimeError(
            "Post-rearm target anatomy is not 11 SUCCESS + 1 FAILED: "
            + repr(result)
        )

    return result


def load_progress_summary() -> dict[str, Any]:
    if not PROGRESS_PATH.exists():
        return {}
    progress = load_json(PROGRESS_PATH)
    return {
        "documents_complete": progress.get("documents_complete"),
        "success_operations": progress.get("success_operations"),
        "failed_operations": progress.get("failed_operations"),
        "exhausted_operations": progress.get("exhausted_operations"),
        "completed_batch_count": progress.get("completed_batch_count"),
    }


def main() -> int:
    print("=" * 120)
    print("P1-07C6-V3 — GUARDED SINGLE-ANNEX HTTP-400 CONTINUATION WRAPPER")
    print("=" * 120)

    wrapper_sha = digest(Path(__file__).resolve())
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")

    evidence = {
        "phase": "P1-07C6-V3",
        "run_id": run_id,
        "wrapper_sha256": wrapper_sha,
        "status": "RUNNING",
        "classification": None,
        "started_at_utc": now_utc(),
        "checks": {},
        "error": None,
        "subordinate_v2_run": None,
        "secrets": {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        },
    }

    import requests

    original_post = requests.sessions.Session.post
    v2_module = None

    try:
        print()
        print("1. ACKNOWLEDGEMENTS / FROZEN V2 PARTIAL")
        print("-" * 120)

        for name, expected in {**EXPECTED_V2_ACKS, **V3_ACKS}.items():
            actual = os.environ.get(name, "")
            passed = actual == expected
            print(name + ":", "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    f"{name} must equal {expected!r}"
                )

        url = os.environ.get("EKB_CONFLUENCE_URL", "").strip().rstrip("/")
        user = os.environ.get("EKB_CONFLUENCE_USER", "").strip()
        token = os.environ.get("EKB_CONFLUENCE_PASSWORD", "")

        env_checks = {
            "url_exact": url == TARGET_URL,
            "user_exact": user == TARGET_USER,
            "token_present": bool(token),
        }
        for name, passed in env_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(env_checks.values()):
            raise RuntimeError(
                "Confluence environment/token gate failed"
            )

        partial = validate_exact_v2_partial()
        print("historical C6-V2 harness/evidence/journal/progress/meta: PASS")
        print("documents_complete: 138")
        print("success_operations: 4422")
        print("exhausted_operations: 1")

        evidence["checks"]["frozen_v2_partial_green"] = True

        print()
        print("2. TARGET 32018R0688 / ANNEX I ANATOMY")
        print("-" * 120)

        anatomy = target_state_anatomy()

        print("operations:", 12)
        print("SUCCESS:", 11)
        print("EXHAUSTED:", 1)
        print("failed title:", anatomy["title"])
        print("title length:", anatomy["manifest_row"]["title_length"])
        print("manifest action:", anatomy["manifest_row"]["rollout_action"])
        print("pre-recovery state SHA256:", anatomy["state_sha256"])

        evidence["target_pre_recovery"] = {
            "reg_id": TARGET_REG_ID,
            "state_sha256": anatomy["state_sha256"],
            "title": anatomy["title"],
            "title_length": anatomy["manifest_row"]["title_length"],
            "manifest_action": anatomy["manifest_row"]["rollout_action"],
            "manifest_body_sha256": anatomy["manifest_row"]["body_sha256"],
            "success_count": 11,
            "exhausted_count": 1,
        }

        print()
        print("3. AUTH / GET-ONLY EXACT-TITLE SAFETY GATE")
        print("-" * 120)

        session = requests.Session()
        session.auth = (user, token)
        session.headers.update({"Accept": "application/json"})

        auth = session.get(
            TARGET_URL + "/rest/api/user/current",
            timeout=30,
        )
        print("current user HTTP:", auth.status_code)
        if auth.status_code != 200:
            raise RuntimeError("Confluence authentication failed")

        exact_before = get_exact_title_matches(
            session=session,
            title=anatomy["title"],
        )
        print("exact remote title matches before rearm:", len(exact_before))

        if exact_before:
            raise RuntimeError(
                "Exact failed Annex title already exists remotely; no rearm performed"
            )

        evidence["checks"]["remote_title_absent_before_rearm"] = True

        print()
        print("4. GUARDED ONE-ROW LOCAL STATE MIGRATION")
        print("-" * 120)

        migration = migrate_once(
            session=session,
            wrapper_sha=wrapper_sha,
        )

        print("V3 migration mode:", migration["mode"])
        print(
            "preserved SUCCESS:",
            migration["meta"]["preserved_success_count"],
        )
        print(
            "rearmed EXHAUSTED:",
            migration["meta"]["rearmed_exhausted_count"],
        )
        print(
            "backup SHA256:",
            migration["meta"]["backup_sha256"],
        )

        evidence["migration"] = migration
        evidence["checks"]["single_annex_rearm_green"] = True

        print()
        print("5. INVOKE FROZEN C6-V2 ENGINE WITH ENHANCED HTTP ERROR CAPTURE")
        print("-" * 120)

        v2_module = load_v2_module()

        if digest(V2_HARNESS) != EXPECTED_V2_HARNESS_SHA256:
            raise RuntimeError(
                "Frozen C6-V2 harness changed after import"
            )

        v2_runs_before = set(
            RUNS_DIR.glob(
                "*_p1_07c6_v2_guarded_continuation_auto_rollout.json"
            )
        )

        def diagnostic_post(self, url, *args, **kwargs):
            response = original_post(self, url, *args, **kwargs)

            if response.status_code != 200:
                payload = kwargs.get("json") or {}
                title = str(payload.get("title") or "")
                body = (
                    ((payload.get("body") or {}).get("value"))
                    if isinstance(payload, dict)
                    else None
                )
                body = "" if body is None else str(body)

                try:
                    error_json = response.json()
                except Exception:
                    error_json = None

                detail = {
                    "event": "V3_HTTP_ERROR_DETAIL",
                    "at_utc": now_utc(),
                    "method": "POST",
                    "url": clean_url(url),
                    "http_status": response.status_code,
                    "title": title,
                    "title_length": len(title),
                    "parent_id": (
                        None
                        if not isinstance(payload, dict)
                        else payload.get("parentId")
                    ),
                    "body_chars": len(body),
                    "body_utf8_bytes": len(body.encode("utf-8")),
                    "body_sha256": text_digest(body),
                    "content_type": response.headers.get("Content-Type"),
                    "retry_after": response.headers.get("Retry-After"),
                    "response_json": error_json,
                    "response_text_prefix": response.text[:4000],
                }
                append_jsonl(
                    JOURNAL_PATH,
                    detail,
                )

                print(
                    "[C6-V3 HTTP ERROR DETAIL]",
                    "status=",
                    response.status_code,
                    "title=",
                    repr(title),
                    "body_chars=",
                    len(body),
                    "body_utf8_bytes=",
                    len(body.encode("utf-8")),
                )
                if error_json is not None:
                    print(
                        "[C6-V3 ATLASSIAN ERROR JSON]",
                        json.dumps(
                            error_json,
                            ensure_ascii=False,
                            sort_keys=True,
                        )[:4000],
                    )
                elif response.text:
                    print(
                        "[C6-V3 ATLASSIAN ERROR TEXT]",
                        response.text[:4000],
                    )

            return response

        requests.sessions.Session.post = diagnostic_post

        rc = v2_module.main()

        requests.sessions.Session.post = original_post

        v2_runs_after = set(
            RUNS_DIR.glob(
                "*_p1_07c6_v2_guarded_continuation_auto_rollout.json"
            )
        )
        new_v2_runs = sorted(
            v2_runs_after - v2_runs_before,
            key=lambda path: path.name,
        )

        if len(new_v2_runs) != 1:
            raise RuntimeError(
                "Expected exactly one subordinate C6-V2 run evidence, got "
                + str(len(new_v2_runs))
            )

        subordinate = new_v2_runs[0]
        subordinate_payload = load_json(subordinate)

        evidence["subordinate_v2_run"] = {
            "path": subordinate.relative_to(ROOT).as_posix(),
            "sha256": digest(subordinate),
            "return_code": rc,
            "status": subordinate_payload.get("status"),
            "classification": subordinate_payload.get("classification"),
        }

        print()
        print("subordinate V2 evidence:", subordinate.relative_to(ROOT))
        print("subordinate V2 evidence SHA256:", digest(subordinate))
        print("subordinate V2 return code:", rc)

        print()
        print("6. V3 RESULT")
        print("-" * 120)

        final_progress = load_progress_summary()
        evidence["progress_final"] = final_progress

        print(
            "documents_complete:",
            final_progress.get("documents_complete"),
        )
        print(
            "success_operations:",
            final_progress.get("success_operations"),
        )
        print(
            "failed_operations:",
            final_progress.get("failed_operations"),
        )
        print(
            "exhausted_operations:",
            final_progress.get("exhausted_operations"),
        )

        completed_green = False

        if COMPLETED_PATH.exists():
            completed = load_json(COMPLETED_PATH)
            completed_green = (
                completed.get("status") == "GREEN"
                and completed.get("classification")
                == "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_GREEN_V2"
            )

        if (
            rc == 0
            and final_progress.get("documents_complete") == 256
            and final_progress.get("success_operations") == 5910
            and final_progress.get("failed_operations") == 0
            and final_progress.get("exhausted_operations") == 0
            and final_progress.get("completed_batch_count") == 13
            and completed_green
        ):
            evidence["status"] = "GREEN"
            evidence["classification"] = (
                "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_GREEN_V3_CONTINUATION"
            )
            evidence["decision"] = (
                "The single Annex HTTP-400 recovery succeeded and the frozen "
                "C6-V2 engine completed all 256 documents / 5,910 logical "
                "operations. C7 independent GET-only full seal is authorized."
            )

            print(
                "classification: "
                "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_GREEN_V3_CONTINUATION"
            )
            print("C7 AUTHORIZED: YES")

        else:
            evidence["status"] = "PARTIAL_RED"
            evidence["classification"] = (
                "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_PARTIAL_PERSISTED_V3"
            )
            evidence["decision"] = (
                "The rollout remains partial. Preserve all states, journals, "
                "backups and evidence. If ANNEX I returned HTTP 400 again, use "
                "the V3_HTTP_ERROR_DETAIL / console Atlassian error body for "
                "the next targeted correction. Do not reset or rerun V2/V3 "
                "blindly."
            )

            print(
                "classification: "
                "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_PARTIAL_PERSISTED_V3"
            )
            print("C7 AUTHORIZED: NO")

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = (
            "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_GUARDED_RED_V3"
        )
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        evidence["decision"] = (
            "Preserve all existing C6 artifacts. No reset/rollback. Diagnose "
            "this V3 guard failure before any further mutation."
        )

        print()
        print("P1-07C6-V3 RED:", evidence["error"])

    finally:
        requests.sessions.Session.post = original_post

        evidence["finished_at_utc"] = now_utc()
        evidence["journal_sha256_final"] = (
            digest(JOURNAL_PATH)
            if JOURNAL_PATH.exists()
            else None
        )
        evidence["progress_sha256_final"] = (
            digest(PROGRESS_PATH)
            if PROGRESS_PATH.exists()
            else None
        )
        evidence["target_state_sha256_final"] = (
            digest(TARGET_STATE)
            if TARGET_STATE.exists()
            else None
        )
        evidence["target_backup_sha256"] = (
            digest(TARGET_BACKUP)
            if TARGET_BACKUP.exists()
            else None
        )
        evidence["continuation_meta_v3_sha256"] = (
            digest(V3_CONTINUATION_META)
            if V3_CONTINUATION_META.exists()
            else None
        )
        evidence["completed_sha256_final"] = (
            digest(COMPLETED_PATH)
            if COMPLETED_PATH.exists()
            else None
        )
        evidence["v2_harness_sha256_final"] = (
            digest(V2_HARNESS)
            if V2_HARNESS.exists()
            else None
        )
        evidence["v2_original_partial_evidence_sha256_final"] = (
            digest(V2_RUN_EVIDENCE)
            if V2_RUN_EVIDENCE.exists()
            else None
        )
        evidence["secrets"] = {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        }

        RUNS_DIR.mkdir(parents=True, exist_ok=True)
        evidence_path = (
            RUNS_DIR
            / (
                run_id
                + "_p1_07c6_v3_guarded_single_annex_http400_continuation.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite C6-V3 run evidence"
            )

        evidence_path.write_bytes(
            canonical_json_bytes(evidence)
        )

        print()
        print("V3 evidence:", evidence_path.relative_to(ROOT))
        print("V3 evidence SHA256:", digest(evidence_path))
        print(
            "V3 continuation meta:",
            V3_CONTINUATION_META.relative_to(ROOT)
            if V3_CONTINUATION_META.exists()
            else "<none>",
        )
        if V3_CONTINUATION_META.exists():
            print(
                "V3 continuation meta SHA256:",
                digest(V3_CONTINUATION_META),
            )
        print(
            "V3 pre-recovery backup:",
            TARGET_BACKUP.relative_to(ROOT)
            if TARGET_BACKUP.exists()
            else "<none>",
        )
        if TARGET_BACKUP.exists():
            print(
                "V3 pre-recovery backup SHA256:",
                digest(TARGET_BACKUP),
            )
        print(
            "Progress SHA256:",
            evidence["progress_sha256_final"],
        )
        print(
            "Journal SHA256:",
            evidence["journal_sha256_final"],
        )
        print(
            "COMPLETED:",
            COMPLETED_PATH.relative_to(ROOT)
            if COMPLETED_PATH.exists()
            else "<not complete>",
        )

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
