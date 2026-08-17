"""
P1-07C4F-D8 — REAL READ-ONLY RECOVERY ELIGIBILITY + TEMP-STATE MIGRATION SIMULATION

Purpose
-------
After D7 independently certified the D6 visible-title patch, determine whether
the HISTORICAL real partial C4F run can be recovered safely.

The real partial checkpoint contains:
- 2 structural SUCCESS operations, already created on Confluence before D6;
- 2 Article operations in EXHAUSTED after space-wide title collisions.

A plain C4F resume is NOT sufficient:
- EXHAUSTED operations intentionally do not replay;
- the 2 existing SUCCESS pages still have the old unsuffixed titles.

D8 performs NO REAL WRITE.

REAL CONFLUENCE:
- GET only;
- read the 2 existing SUCCESS pages;
- search the target space for all 4 desired D6-suffixed titles;
- prove the desired titles are currently free.

LOCAL:
- freeze the real checkpoint byte-for-byte;
- build a TEMPORARY migrated checkpoint:
    * preserve operation_key for every row;
    * SUCCESS rows keep status/page_id/attempts/action and only receive the
      desired visible title in the manifest;
    * EXHAUSTED rows are explicitly re-armed to FAILED with attempts=0,
      page_id=None, last_http_status=None, a recovery marker, and a preserved
      recovery_history snapshot;
- run the REAL patched publish_regulation + REAL PublicationControlPlane
  against that TEMP copy;
- prove exactly 2 delegate calls occur (the two Articles only);
- prove the 2 historical SUCCESS operations do not replay;
- prove the temp final state becomes 4 SUCCESS with 4 desired suffixed titles;
- prove restart of that temp final state replays zero delegate calls.

This is an eligibility/simulation gate only. It does NOT:
- rename real pages;
- mutate the real checkpoint;
- resume real C4F;
- delete anything.

Expected GREEN classification:
    REAL_PARTIAL_C4F_RECOVERY_PLAN_ELIGIBLE_GREEN

A later guarded real recovery step must be separately designed and must:
1. rename existing page IDs 3047427 and 3080230 to their D6 titles with
   version-safe Confluence updates;
2. independently read them back;
3. apply the explicitly evidenced checkpoint migration;
4. resume only the two re-armed Article operations;
5. read back all four pages;
6. prove restart zero replay.
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import copy
import importlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"

BACKUP = (
    ROOT
    / "modules"
    / "confluencer.py.p1_07c4f_d6_pre_patch.bak"
)

C4F_STATE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json"
)

C4F_SUBSET = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "aifmd_069A_subset_chunked.json"
)

STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

D7_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d7_distinct_post_patch_space_unique_title_behavioral_green.py"
)

D7_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d7"
    / "distinct_post_patch_space_unique_title_behavioral_green.json"
)

D6_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d6"
    / "guarded_space_unique_title_patch_evidence.json"
)

D4_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d4"
    / "runs"
    / "20260817T012313.336770Z_full_stage4_space_unique_title_strategy_audit.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d8"
)
RUNS_DIR = OUTPUT_DIR / "runs"

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952",
    "modules/confluencer.py.p1_07c4f_d6_pre_patch.bak":
        "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "tests_manual/test_p1_07c4f_d7_distinct_post_patch_space_unique_title_behavioral_green.py":
        "5a19291843725cb0ebbf9c9e552558e9e31f4a5a6a8a1a5a110c30bc89b30108",
    "tests_manual/test_p1_07c4f_d7/distinct_post_patch_space_unique_title_behavioral_green.json":
        "9ba5d436d3a319ba900fc66398ab5565a62115c89338561ca3773d6050e7ac56",
    "tests_manual/test_p1_07c4f_d6/guarded_space_unique_title_patch_evidence.json":
        "1055a1452331ac8b9b928a69615d26708a4a00649a2e0151d0201c9abc16e3da",
    "tests_manual/test_p1_07c4f_d4/runs/20260817T012313.336770Z_full_stage4_space_unique_title_strategy_audit.json":
        "b294ce5a40c97019ade7e602276a4d55f2d1fba13d8c6fb8a59ab7d6bc81a99e",
}

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"

REG_ID = "02011L0061-20260416"
ROOT_PAGE_ID = "2981890"

EXPECTED_SUCCESS_PAGE_IDS = {
    "3047427",
    "3080230",
}

SOURCE_69A = (
    "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
    "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69a > 069A"
)

SOURCE_69_DASH_A = (
    "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
    "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69-a > 069A"
)

EXPECTED_EXHAUSTED_KEYS = {
    "source:" + SOURCE_69A,
    "source:" + SOURCE_69_DASH_A,
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def canonical_json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n"
    ).encode("utf-8")


def clean_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme and parsed.netloc:
        return (
            parsed.scheme
            + "://"
            + parsed.netloc
            + parsed.path
        )
    return str(url).split("?", 1)[0]


def safe_json(response) -> Any:
    try:
        return response.json()
    except Exception:
        return None


def request_get(session, url: str, params=None) -> dict[str, Any]:
    response = session.get(
        url,
        params=params,
        timeout=30,
    )
    payload = safe_json(response)

    return {
        "status_code": response.status_code,
        "url": clean_url(response.url),
        "json": payload,
        "text_prefix": (
            None
            if payload is not None
            else response.text[:500]
        ),
    }


def v1_page_summary(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None

    space = payload.get("space") or {}
    ancestors = payload.get("ancestors") or []
    version = payload.get("version") or {}

    return {
        "id": payload.get("id"),
        "title": payload.get("title"),
        "status": payload.get("status"),
        "space_id": space.get("id"),
        "space_key": space.get("key"),
        "ancestor_ids": [
            str(row.get("id"))
            for row in ancestors
            if isinstance(row, dict)
        ],
        "version": version.get("number"),
    }


class RecoveringTupleDelegate:
    def __init__(self):
        self.calls: list[dict[str, Any]] = []
        self.counter = 0

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        result = (
            f"d8-recovered-article-{self.counter}",
            "created",
        )

        self.calls.append(
            {
                "title": str(title),
                "body": str(body),
                "parent_id": str(parent_id),
                "result": result,
            }
        )

        return result


class RestartMustNotDelegate:
    def __init__(self):
        self.calls = []

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.calls.append(
            {
                "title": str(title),
                "parent_id": str(parent_id),
            }
        )
        raise AssertionError(
            "Final migrated checkpoint replayed a delegate unexpectedly"
        )


class BypassSentinel:
    def __init__(self):
        self.calls = []

    def create_or_update_page(
        self,
        *args,
        **kwargs,
    ):
        self.calls.append(
            {
                "args": [repr(x) for x in args],
                "kwargs": {
                    str(k): repr(v)
                    for k, v in kwargs.items()
                },
            }
        )
        raise AssertionError(
            "publish_regulation bypassed PublicationControlPlane"
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D8 — REAL READ-ONLY RECOVERY ELIGIBILITY + TEMP-STATE MIGRATION SIMULATION"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S.%fZ")

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D8",
        "run_id": run_id,
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "network_requests": [],
        "network_write_attempts": [],
        "error": None,
    }

    import requests

    original_request = requests.sessions.Session.request
    network_rows = []
    write_attempts = []

    def audited_get_only(
        session,
        method,
        url,
        *args,
        **kwargs,
    ):
        method_upper = str(method).upper()

        row = {
            "method": method_upper,
            "url": clean_url(str(url)),
        }

        if method_upper != "GET":
            write_attempts.append(row)
            raise AssertionError(
                f"NON-GET HTTP METHOD BLOCKED: {method_upper} {clean_url(str(url))}"
            )

        try:
            response = original_request(
                session,
                method,
                url,
                *args,
                **kwargs,
            )
        except Exception as exc:
            row["error"] = (
                f"{type(exc).__name__}: {exc}"
            )
            network_rows.append(row)
            raise

        row["status_code"] = response.status_code
        network_rows.append(row)
        return response

    requests.sessions.Session.request = audited_get_only

    state_before_bytes = C4F_STATE.read_bytes()
    production_before = PRODUCTION.read_bytes()
    stage4_before = STAGE4_SUMS.read_bytes()
    backup_before = BACKUP.read_bytes()

    try:
        print()
        print("1. FROZEN D7 / PRODUCTION / REAL-STATE CHAIN")
        print("-" * 120)

        frozen = {}
        frozen_green = True

        for relative, expected in EXPECTED_HASHES.items():
            path = ROOT / relative
            actual = digest(path) if path.is_file() else None
            passed = actual == expected

            frozen[relative] = {
                "expected": expected,
                "actual": actual,
                "pass": passed,
            }
            frozen_green = frozen_green and passed

            print(
                relative,
                "PASS" if passed else "FAIL",
            )

        evidence["frozen"] = frozen
        evidence["checks"]["frozen_chain_green"] = frozen_green

        if not frozen_green:
            raise RuntimeError(
                "Frozen D7/production/state chain changed"
            )

        d7 = load_json(D7_EVIDENCE)
        d6 = load_json(D6_EVIDENCE)
        d4 = load_json(D4_EVIDENCE)

        semantic_gate = (
            d7.get("status") == "GREEN"
            and d7.get("classification")
            == "DISTINCT_POST_PATCH_SPACE_UNIQUE_TITLE_BEHAVIORAL_GREEN"
            and d7.get("network_attempts") == []
            and d7.get("production_sha256_final")
            == EXPECTED_HASHES["modules/confluencer.py"]
            and d7.get("c4f_state_sha256_final")
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
            and d6.get("status")
            == "PATCH_APPLIED_GUARDED_GREEN"
            and d4.get("status") == "GREEN"
        )

        evidence["checks"]["d7_semantic_gate_green"] = semantic_gate

        print(
            "D7 semantic GREEN:",
            "PASS" if semantic_gate else "FAIL",
        )

        if not semantic_gate:
            raise RuntimeError(
                "D7 semantic gate failed"
            )

        print()
        print("2. REAL CHECKPOINT ANATOMY / DESIRED TITLES")
        print("-" * 120)

        confluencer = importlib.import_module(
            "modules.confluencer"
        )
        publish_regulation = confluencer.publish_regulation
        control_cls = confluencer.PublicationControlPlane
        visible_title_fn = confluencer._confluence_visible_title

        real_state = load_json(C4F_STATE)
        operations = real_state.get("operations") or {}

        success_rows = {
            key: row
            for key, row in operations.items()
            if isinstance(row, dict)
            and row.get("status") == "SUCCESS"
        }

        exhausted_rows = {
            key: row
            for key, row in operations.items()
            if isinstance(row, dict)
            and row.get("status") == "EXHAUSTED"
        }

        page_ids = {
            str(row.get("page_id"))
            for row in success_rows.values()
        }

        state_shape_green = (
            real_state.get("schema_version") == 1
            and len(operations) == 4
            and len(success_rows) == 2
            and len(exhausted_rows) == 2
            and page_ids == EXPECTED_SUCCESS_PAGE_IDS
            and set(exhausted_rows) == EXPECTED_EXHAUSTED_KEYS
        )

        evidence["checks"]["real_partial_state_exact_shape"] = state_shape_green

        print("operations:", len(operations))
        print("SUCCESS:", len(success_rows))
        print("EXHAUSTED:", len(exhausted_rows))
        print("SUCCESS page IDs:", sorted(page_ids))
        print(
            "real state exact shape:",
            "PASS" if state_shape_green else "FAIL",
        )

        if not state_shape_green:
            raise RuntimeError(
                "Real partial checkpoint no longer has the expected 2 SUCCESS + 2 EXHAUSTED shape"
            )

        desired_title_by_key = {
            key: visible_title_fn(
                str(row.get("title") or ""),
                REG_ID,
            )
            for key, row in operations.items()
        }

        title_contract_green = (
            len(set(desired_title_by_key.values())) == 4
            and all(
                title.endswith(" — " + REG_ID)
                and "\n" not in title
                and "\r" not in title
                for title in desired_title_by_key.values()
            )
        )

        evidence["desired_titles"] = desired_title_by_key
        evidence["checks"]["four_distinct_d6_desired_titles"] = title_contract_green

        for key, title in desired_title_by_key.items():
            print("operation:", key)
            print("  current manifest title repr:", repr(operations[key].get("title")))
            print("  desired title repr:", repr(title))

        if not title_contract_green:
            raise RuntimeError(
                "Desired D6 title contract is not exact for the four real operations"
            )

        print()
        print("3. ENVIRONMENT / AUTHENTICATION")
        print("-" * 120)

        env = {
            "url": os.environ.get(
                "EKB_CONFLUENCE_URL", ""
            ).strip().rstrip("/"),
            "space_key": os.environ.get(
                "EKB_CONFLUENCE_SPACE_KEY", ""
            ).strip(),
            "user": os.environ.get(
                "EKB_CONFLUENCE_USER", ""
            ).strip(),
            "password": os.environ.get(
                "EKB_CONFLUENCE_PASSWORD", ""
            ),
        }

        env_checks = {
            "url_exact": env["url"] == TARGET_URL,
            "space_key_exact": env["space_key"] == TARGET_SPACE_KEY,
            "user_exact": env["user"] == TARGET_USER,
            "token_present": bool(env["password"]),
        }

        for name, passed in env_checks.items():
            print(
                name,
                "PASS" if passed else "FAIL",
            )

        evidence["environment"] = {
            "url": env["url"],
            "space_key": env["space_key"],
            "user": env["user"],
            "token_present": bool(env["password"]),
            "token_recorded": False,
        }
        evidence["checks"]["environment_exact"] = all(env_checks.values())

        if not all(env_checks.values()):
            raise RuntimeError(
                "Confluence environment mismatch"
            )

        session = requests.Session()
        session.auth = (
            env["user"],
            env["password"],
        )
        session.headers.update(
            {"Accept": "application/json"}
        )

        current_user = request_get(
            session,
            env["url"] + "/rest/api/user/current",
        )

        auth_green = current_user["status_code"] == 200
        evidence["checks"]["authenticated_current_user_200"] = auth_green

        print(
            "current user HTTP:",
            current_user["status_code"],
        )

        if not auth_green:
            raise RuntimeError(
                "Authentication is not GREEN"
            )

        print()
        print("4. GET-ONLY READBACK OF EXISTING SUCCESS PAGES")
        print("-" * 120)

        success_remote = {}
        success_remote_green = True

        for operation_key, row in success_rows.items():
            page_id = str(row.get("page_id"))

            response = request_get(
                session,
                env["url"] + "/rest/api/content/" + page_id,
                params={
                    "expand": "space,ancestors,version"
                },
            )

            page = v1_page_summary(
                response.get("json")
            )

            normalized_old_title = (
                str(row.get("title") or "")
                .replace("\r\n", " ")
                .replace("\r", " ")
                .replace("\n", " ")
            )

            checks = {
                "http_200": response["status_code"] == 200,
                "id_exact": (
                    page is not None
                    and str(page.get("id")) == page_id
                ),
                "space_exact": (
                    page is not None
                    and str(page.get("space_id")) == TARGET_SPACE_ID
                ),
                "current_title_matches_pre_d6_normalized_manifest": (
                    page is not None
                    and str(page.get("title")) == normalized_old_title
                ),
                "current_title_not_yet_d6_desired": (
                    page is not None
                    and str(page.get("title"))
                    != desired_title_by_key[operation_key]
                ),
                "version_present": (
                    page is not None
                    and isinstance(page.get("version"), int)
                ),
            }

            row_green = all(checks.values())
            success_remote_green = (
                success_remote_green and row_green
            )

            success_remote[operation_key] = {
                "state_row": row,
                "remote": page,
                "desired_title": desired_title_by_key[operation_key],
                "checks": checks,
            }

            print(
                operation_key,
                "->",
                page_id,
                "PASS" if row_green else "FAIL",
            )
            print(
                "  current remote title repr:",
                repr(None if page is None else page.get("title")),
            )
            print(
                "  desired title repr:",
                repr(desired_title_by_key[operation_key]),
            )
            print(
                "  version:",
                None if page is None else page.get("version"),
            )

        evidence["success_page_readback"] = success_remote
        evidence["checks"]["two_existing_success_pages_require_title_migration"] = (
            success_remote_green
        )

        if not success_remote_green:
            raise RuntimeError(
                "Existing SUCCESS page readback is not compatible with the planned recovery"
            )

        print()
        print("5. SPACE-WIDE AVAILABILITY OF ALL FOUR DESIRED D6 TITLES")
        print("-" * 120)

        title_search = {}
        all_desired_titles_free = True

        for operation_key, desired_title in desired_title_by_key.items():
            response = request_get(
                session,
                env["url"] + "/rest/api/content",
                params={
                    "spaceKey": TARGET_SPACE_KEY,
                    "title": desired_title,
                    "type": "page",
                    "status": "current",
                    "limit": 50,
                },
            )

            payload = response.get("json") or {}
            results = payload.get("results") or []

            exact = [
                {
                    "id": item.get("id"),
                    "title": item.get("title"),
                }
                for item in results
                if isinstance(item, dict)
                and str(item.get("title")) == desired_title
            ]

            free = (
                response["status_code"] == 200
                and exact == []
            )

            all_desired_titles_free = (
                all_desired_titles_free
                and free
            )

            title_search[operation_key] = {
                "desired_title": desired_title,
                "http_status": response["status_code"],
                "exact_results": exact,
                "free": free,
            }

            print(
                repr(desired_title),
                "FREE" if free else "NOT FREE",
                exact,
            )

        evidence["desired_title_space_search"] = title_search
        evidence["checks"]["all_four_desired_titles_currently_free_in_space"] = (
            all_desired_titles_free
        )

        if not all_desired_titles_free:
            raise RuntimeError(
                "At least one desired D6 title already exists in the target space"
            )

        print()
        print("6. TEMPORARY CHECKPOINT MIGRATION CONSTRUCTION")
        print("-" * 120)

        migrated = copy.deepcopy(real_state)

        for operation_key, row in (
            migrated.get("operations") or {}
        ).items():
            original = copy.deepcopy(row)

            recovery_history = row.get(
                "recovery_history"
            )

            if recovery_history is None:
                recovery_history = []
            elif not isinstance(
                recovery_history,
                list,
            ):
                raise RuntimeError(
                    f"Existing recovery_history is not a list for {operation_key}"
                )

            recovery_history.append(
                {
                    "phase": "P1-07C4F-D8-SIMULATION",
                    "reason": (
                        "explicit recovery after D6 space-unique visible-title fix"
                    ),
                    "previous": {
                        key: value
                        for key, value in original.items()
                        if key != "recovery_history"
                    },
                }
            )

            row["recovery_history"] = recovery_history
            row["title"] = desired_title_by_key[
                operation_key
            ]

            if original.get("status") == "SUCCESS":
                # Preserve completed operation identity and completion facts.
                row["status"] = "SUCCESS"
                row["attempts"] = original.get("attempts")
                row["page_id"] = original.get("page_id")
                row["action"] = original.get("action")
                row["last_http_status"] = original.get("last_http_status")
                row["last_error"] = original.get("last_error")

            elif original.get("status") == "EXHAUSTED":
                # Explicitly re-arm ONLY the two proven root-cause-fixed Article
                # operations. Previous exhausted facts remain in recovery_history.
                row["status"] = "FAILED"
                row["attempts"] = 0
                row["page_id"] = None
                row["action"] = None
                row["last_http_status"] = None
                row["last_error"] = (
                    "EXPLICIT_REARM_AFTER_D6_SPACE_UNIQUE_TITLE_FIX"
                )

            else:
                raise RuntimeError(
                    f"Unexpected original status during migration simulation: "
                    f"{operation_key} -> {original.get('status')!r}"
                )

        migrated_ops = migrated.get("operations") or {}

        migrated_success = {
            key: row
            for key, row in migrated_ops.items()
            if row.get("status") == "SUCCESS"
        }
        migrated_failed = {
            key: row
            for key, row in migrated_ops.items()
            if row.get("status") == "FAILED"
        }

        migration_shape_green = (
            len(migrated_ops) == 4
            and len(migrated_success) == 2
            and len(migrated_failed) == 2
            and set(migrated_failed) == EXPECTED_EXHAUSTED_KEYS
            and {
                str(row.get("page_id"))
                for row in migrated_success.values()
            }
            == EXPECTED_SUCCESS_PAGE_IDS
            and all(
                row.get("attempts") == 0
                and row.get("page_id") is None
                for row in migrated_failed.values()
            )
            and all(
                row.get("title")
                == desired_title_by_key[key]
                for key, row in migrated_ops.items()
            )
            and all(
                isinstance(row.get("recovery_history"), list)
                and len(row.get("recovery_history")) >= 1
                for row in migrated_ops.values()
            )
        )

        evidence["migration_simulation_pre_resume"] = migrated
        evidence["checks"]["targeted_temp_migration_shape_green"] = (
            migration_shape_green
        )

        print(
            "migrated SUCCESS:",
            len(migrated_success),
        )
        print(
            "migrated FAILED/re-armed:",
            len(migrated_failed),
        )
        print(
            "migration shape:",
            "PASS" if migration_shape_green else "FAIL",
        )

        if not migration_shape_green:
            raise RuntimeError(
                "Temporary checkpoint migration shape is not exact"
            )

        print()
        print("7. REAL PATCHED CONTROL-PLANE RESUME AGAINST TEMP MIGRATED STATE")
        print("-" * 120)

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4f_d8_migration_"
        ) as td:
            temp_state = Path(td) / "state.json"
            temp_state.write_bytes(
                canonical_json_bytes(migrated)
            )

            before_resume_payload = load_json(
                temp_state
            )

            delegate = RecoveringTupleDelegate()
            bypass = BypassSentinel()

            cp = control_cls(
                client=delegate,
                state_path=temp_state,
                max_pages=2,
                max_retries=2,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            result = publish_regulation(
                reg_id=REG_ID,
                json_chunked_path=C4F_SUBSET,
                client=bypass,
                root_page_id=ROOT_PAGE_ID,
                control_plane=cp,
            )

            after_resume_bytes = temp_state.read_bytes()
            after_resume = load_json(temp_state)
            after_ops = after_resume.get("operations") or {}

            delegate_titles = [
                row["title"]
                for row in delegate.calls
            ]

            expected_article_titles = {
                desired_title_by_key[key]
                for key in EXPECTED_EXHAUSTED_KEYS
            }

            post_resume_checks = {
                "result_all_four_created_semantics":
                    result == {
                        "created": 4,
                        "updated": 0,
                        "failed": 0,
                    },
                "delegate_exact_two_calls":
                    len(delegate.calls) == 2,
                "delegate_titles_exact_two_rearmed_articles":
                    set(delegate_titles)
                    == expected_article_titles,
                "delegate_titles_all_suffixed":
                    all(
                        title.endswith(" — " + REG_ID)
                        for title in delegate_titles
                    ),
                "bypass_zero":
                    bypass.calls == [],
                "final_four_success":
                    (
                        len(after_ops) == 4
                        and all(
                            row.get("status") == "SUCCESS"
                            for row in after_ops.values()
                        )
                    ),
                "historical_success_page_ids_preserved":
                    {
                        str(after_ops[key].get("page_id"))
                        for key in migrated_success
                    }
                    == EXPECTED_SUCCESS_PAGE_IDS,
                "all_manifest_titles_desired":
                    all(
                        after_ops[key].get("title")
                        == desired_title_by_key[key]
                        for key in after_ops
                    ),
                "recovery_history_preserved_after_control_plane_write":
                    all(
                        isinstance(row.get("recovery_history"), list)
                        and len(row.get("recovery_history")) >= 1
                        for row in after_ops.values()
                    ),
            }

            for name, passed in post_resume_checks.items():
                print(
                    name + ":",
                    "PASS" if passed else "FAIL",
                )

            if not all(post_resume_checks.values()):
                raise RuntimeError(
                    "Temporary migrated-state resume did not satisfy the exact recovery contract"
                )

            restart_delegate = RestartMustNotDelegate()
            restart_bypass = BypassSentinel()

            restart_cp = control_cls(
                client=restart_delegate,
                state_path=temp_state,
                max_pages=0,
                max_retries=2,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            restart_result = publish_regulation(
                reg_id=REG_ID,
                json_chunked_path=C4F_SUBSET,
                client=restart_bypass,
                root_page_id=ROOT_PAGE_ID,
                control_plane=restart_cp,
            )

            restart_bytes = temp_state.read_bytes()

            restart_checks = {
                "restart_result_exact":
                    restart_result == result,
                "restart_delegate_zero":
                    restart_delegate.calls == [],
                "restart_bypass_zero":
                    restart_bypass.calls == [],
                "restart_state_byte_identical":
                    restart_bytes == after_resume_bytes,
            }

            for name, passed in restart_checks.items():
                print(
                    name + ":",
                    "PASS" if passed else "FAIL",
                )

            if not all(restart_checks.values()):
                raise RuntimeError(
                    "Final temp recovered-state restart is not idempotent"
                )

            evidence["temp_recovery_simulation"] = {
                "state_before_resume": before_resume_payload,
                "result": result,
                "delegate_calls": delegate.calls,
                "state_after_resume": after_resume,
                "state_after_resume_sha256": sha256(
                    after_resume_bytes
                ).hexdigest(),
                "post_resume_checks": post_resume_checks,
                "restart_result": restart_result,
                "restart_checks": restart_checks,
            }

            evidence["checks"]["temp_migrated_state_resume_green"] = (
                all(post_resume_checks.values())
            )
            evidence["checks"]["temp_recovered_state_restart_green"] = (
                all(restart_checks.values())
            )

        print()
        print("8. REAL ARTIFACT IMMUTABILITY / NETWORK SEAL")
        print("-" * 120)

        final_checks = {
            "real_checkpoint_byte_identical":
                C4F_STATE.read_bytes() == state_before_bytes,
            "real_checkpoint_sha_exact":
                digest(C4F_STATE)
                == EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ],
            "production_byte_identical":
                PRODUCTION.read_bytes() == production_before,
            "production_sha_exact":
                digest(PRODUCTION)
                == EXPECTED_HASHES["modules/confluencer.py"],
            "backup_byte_identical":
                BACKUP.read_bytes() == backup_before,
            "stage4_seal_byte_identical":
                STAGE4_SUMS.read_bytes() == stage4_before,
            "network_get_only":
                write_attempts == [],
        }

        for name, passed in final_checks.items():
            print(
                name + ":",
                "PASS" if passed else "FAIL",
            )

        evidence["immutability"] = final_checks
        evidence["checks"]["immutability_and_get_only_green"] = all(
            final_checks.values()
        )

        all_green = all(
            value is True
            for value in evidence["checks"].values()
        )

        if not all_green:
            raise RuntimeError(
                "At least one D8 eligibility check is RED"
            )

        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "REAL_PARTIAL_C4F_RECOVERY_PLAN_ELIGIBLE_GREEN"
        )
        evidence["decision"] = (
            "A guarded real recovery may now be designed. It must first rename "
            "the two existing SUCCESS pages by their known page IDs using "
            "version-safe updates and read-back, then apply the exact targeted "
            "checkpoint migration proven here, then resume only the two re-armed "
            "Article operations, read back all four pages, and finally prove "
            "zero-replay restart. No delete/rollback is authorized."
        )

        print()
        print(
            "classification:",
            evidence["classification"],
        )
        print(
            "decision:",
            evidence["decision"],
        )

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = (
            "REAL_PARTIAL_C4F_RECOVERY_PLAN_ELIGIBILITY_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D8 RED:",
            evidence["error"],
        )

    finally:
        requests.sessions.Session.request = original_request

        evidence["network_requests"] = network_rows
        evidence["network_write_attempts"] = write_attempts
        evidence["production_sha256_final"] = (
            digest(PRODUCTION)
            if PRODUCTION.is_file()
            else None
        )
        evidence["c4f_state_sha256_final"] = (
            digest(C4F_STATE)
            if C4F_STATE.is_file()
            else None
        )
        evidence["stage4_sums_sha256_final"] = (
            digest(STAGE4_SUMS)
            if STAGE4_SUMS.is_file()
            else None
        )
        evidence["secrets"] = {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        }
        evidence["finished_at_utc"] = (
            datetime.now(timezone.utc).isoformat()
        )

        RUNS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        evidence_path = (
            RUNS_DIR
            / (
                run_id
                + "_real_partial_c4f_recovery_eligibility.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite D8 evidence"
            )

        evidence_path.write_bytes(
            canonical_json_bytes(evidence)
        )

        print()
        print(
            "Evidence:",
            evidence_path.relative_to(ROOT),
        )
        print(
            "Evidence SHA256:",
            digest(evidence_path),
        )
        print(
            "Network write attempts:",
            write_attempts,
        )
        print(
            "Production SHA256:",
            evidence["production_sha256_final"],
        )
        print(
            "C4F state SHA256:",
            evidence["c4f_state_sha256_final"],
        )
        print(
            "Stage4 sums SHA256:",
            evidence["stage4_sums_sha256_final"],
        )

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
