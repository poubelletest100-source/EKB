"""
P1-07C4F-D9-D6-D1 — REAL GET-ONLY FIRST-PUT RESPONSE/PARENT ANATOMY

This is a DISTINCT diagnostic after the single-use D9-D6 RED.

Historical D9-D6 MUST NOT be rerun.

Observed D9-D6 RED:
- first and only write:
    PUT /wiki/api/v2/pages/3047427/title
- HTTP 200
- id/title/space/status checks PASS
- parent_exact FAIL on the PUT response
- harness stopped BEFORE its independent GET readback
- checkpoint migration not reached
- Article resume not reached
- real checkpoint stayed byte-identical to the original partial state

Purpose
-------
Using GET ONLY:
1. Freeze the D9-D6 RED artifacts and current production/state.
2. Extract the parentId seen in the D9-D6 PUT response from its journal.
3. GET page 3047427 and prove whether the first rename is actually live and
   whether its real parent is still 2981890.
4. GET page 3080230 and prove it is still the old-title child of 3047427.
5. Check the mixed post-D9-D6 title occupancy:
   - desired regulation title -> exactly page 3047427;
   - desired chapter title -> free;
   - desired Article 69a title -> free;
   - desired Article 69-a title -> free;
   - old chapter title -> exactly page 3080230.
6. Simulate the remaining recovery locally:
   - NO second regulation rename;
   - one future chapter title-only rename;
   - exact real-checkpoint migration on a TEMP file;
   - re-arm exactly the 2 EXHAUSTED Articles;
   - current production PublicationControlPlane resumes exactly 2 delegate
     calls on the temp state;
   - restart max_pages=0 replays zero calls.
7. Preserve all real artifacts byte-for-byte and block every non-GET request.

Expected GREEN classification when the live GET proves the parent stayed correct:
    REAL_D9_D6_FIRST_PUT_SUCCESS_HARNESS_RESPONSE_PARENT_RED_CONFIRMED

If live GET shows a wrong parent, classification remains RED and no further
write recovery is authorized.
"""

from __future__ import annotations

import ast
import copy
from datetime import datetime, timezone
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
PREPATCH_BACKUP = (
    ROOT
    / "modules"
    / "confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak"
)

C4F_STATE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json"
)
D9_STATE_BACKUP = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json.p1_07c4f_d9_pre_recovery.bak"
)
D9_D6_STATE_BACKUP = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json.p1_07c4f_d9_d6_pre_recovery.bak"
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

D9_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9"
    / "runs"
    / "20260817T014745.255280Z_guarded_real_partial_c4f_recovery.json"
)
D9_JOURNAL = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9"
    / "real_recovery_journal.json"
)

D9_D4_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d4_v2"
    / "distinct_post_patch_confluence_255_title_behavioral_green_v2.json"
)
D9_D5_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d5"
    / "runs"
    / "20260817T162554.897781Z_real_post_d9_d4_recovery_preflight.json"
)

D9_D6_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6_guarded_real_post_d9_d5_confluence_recovery.py"
)
D9_D6_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6"
    / "runs"
    / "20260817T163425.898044Z_guarded_real_post_d9_d5_confluence_recovery.json"
)
D9_D6_JOURNAL = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6"
    / "real_recovery_journal.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6_d1"
)
RUNS_DIR = OUTPUT_DIR / "runs"


EXPECTED_HASHES = {
    "modules/confluencer.py":
        "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    "modules/confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak":
        "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_pre_recovery.bak":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_d6_pre_recovery.bak":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "tests_manual/test_p1_07c4f_d9/runs/20260817T014745.255280Z_guarded_real_partial_c4f_recovery.json":
        "d77b0994aa01cf1dc0365d9c2f468521a467be2b4bfe0e65293430aa2a3d958b",
    "tests_manual/test_p1_07c4f_d9/real_recovery_journal.json":
        "3393e3c1c1e66a992ef425b101c6291b6bcba4c4d252c56c1fd14158dc017437",
    "tests_manual/test_p1_07c4f_d9_d4_v2/distinct_post_patch_confluence_255_title_behavioral_green_v2.json":
        "f61f1c98d60dd6007a8f673119998df97161117b7a93821518e7490b7c77fc77",
    "tests_manual/test_p1_07c4f_d9_d5/runs/20260817T162554.897781Z_real_post_d9_d4_recovery_preflight.json":
        "9a837a3272e60637d1b2b14c80e8034e2b59fd522bb9114dff594eeb1ccb930d",
    "tests_manual/test_p1_07c4f_d9_d6_guarded_real_post_d9_d5_confluence_recovery.py":
        "95b5abd814e49e9520d568ed7f0bbb6c0adc43b9173a7cc90a96c015c7af20f0",
    "tests_manual/test_p1_07c4f_d9_d6/runs/20260817T163425.898044Z_guarded_real_post_d9_d5_confluence_recovery.json":
        "5732a6853c0d5580b464d06a6beecacad4e6cad82a6cc36aff1a19a50e9d4265",
    "tests_manual/test_p1_07c4f_d9_d6/real_recovery_journal.json":
        "21839198d317562ffa9daf80fc7fe58fa5db6a47e7e62b950aa755193b17bf35",
}

EXPECTED_CP_METHOD_SHA256 = (
    "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"
)

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"

REG_ID = "02011L0061-20260416"
ROOT_PAGE_ID = "2981890"
REGULATION_PAGE_ID = "3047427"
CHAPTER_PAGE_ID = "3080230"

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

EXPECTED_ARTICLE_TITLES = {
    "Article 69a : Assessment of the passport regime — " + REG_ID,
    "Article 69-a : Other review — " + REG_ID,
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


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
        return parsed.scheme + "://" + parsed.netloc + parsed.path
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


def v2_page_summary(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None

    version = payload.get("version") or {}

    return {
        "id": str(payload.get("id") or ""),
        "status": str(payload.get("status") or ""),
        "title": str(payload.get("title") or ""),
        "space_id": str(payload.get("spaceId") or ""),
        "parent_id": (
            None
            if payload.get("parentId") is None
            else str(payload.get("parentId"))
        ),
        "parent_type": (
            None
            if payload.get("parentType") is None
            else str(payload.get("parentType"))
        ),
        "version": version.get("number"),
    }


def title_exact_search(
    session,
    base_url: str,
    title: str,
) -> dict[str, Any]:
    response = request_get(
        session,
        base_url + "/api/v2/pages",
        params={
            "space-id": TARGET_SPACE_ID,
            "title": title,
            "status": "current",
            "limit": 50,
        },
    )

    payload = response.get("json") or {}
    results = payload.get("results") or []

    exact = [
        {
            "id": str(item.get("id") or ""),
            "title": str(item.get("title") or ""),
            "space_id": str(item.get("spaceId") or ""),
            "parent_id": (
                None
                if item.get("parentId") is None
                else str(item.get("parentId"))
            ),
        }
        for item in results
        if isinstance(item, dict)
        and str(item.get("title") or "") == title
    ]

    return {
        "http_status": response["status_code"],
        "exact": exact,
    }


def module_cp_method_hash(source: str) -> str:
    tree = ast.parse(source)

    classes = {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.ClassDef)
    }

    cls = classes.get("PublicationControlPlane")
    if cls is None:
        raise RuntimeError("PublicationControlPlane missing")

    method = None
    for node in cls.body:
        if (
            isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            )
            and node.name == "create_or_update_page"
        ):
            method = node
            break

    if method is None:
        raise RuntimeError(
            "PublicationControlPlane.create_or_update_page missing"
        )

    segment = ast.get_source_segment(
        source,
        method,
    )
    if segment is None:
        raise RuntimeError(
            "Could not recover control-plane method source"
        )

    return text_digest(segment)


def find_journal_phase(
    journal: dict[str, Any],
    phase: str,
) -> dict[str, Any] | None:
    rows = [
        row
        for row in (
            journal.get("history")
            or []
        )
        if isinstance(row, dict)
        and row.get("phase") == phase
    ]

    if len(rows) != 1:
        return None

    return rows[0]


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
            f"d9d6d1-temp-article-{self.counter}",
            "created",
        )

        self.calls.append(
            {
                "title": str(title),
                "body_sha256": text_digest(
                    str(body)
                ),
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
            "Temp final restart unexpectedly replayed a delegate call"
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
                "args": [repr(value) for value in args],
                "kwargs": {
                    str(key): repr(value)
                    for key, value in kwargs.items()
                },
            }
        )
        raise AssertionError(
            "publish_regulation bypassed PublicationControlPlane"
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D9-D6-D1 — REAL GET-ONLY FIRST-PUT RESPONSE/PARENT ANATOMY"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime(
        "%Y%m%dT%H%M%S.%fZ"
    )

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D9-D6-D1",
        "run_id": run_id,
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "error": None,
        "network_requests": [],
        "network_write_attempts": [],
        "secrets": {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        },
    }

    import requests

    original_request = requests.sessions.Session.request
    network_rows = []
    write_attempts = []

    def guarded_request(
        session,
        method,
        url,
        *args,
        **kwargs,
    ):
        method_upper = str(method).upper()
        cleaned = clean_url(url)

        network_rows.append(
            {
                "method": method_upper,
                "url": cleaned,
            }
        )

        if method_upper != "GET":
            write_attempts.append(
                {
                    "method": method_upper,
                    "url": cleaned,
                }
            )
            raise AssertionError(
                "D9-D6-D1 IS GET-ONLY; non-GET request blocked"
            )

        return original_request(
            session,
            method,
            url,
            *args,
            **kwargs,
        )

    requests.sessions.Session.request = guarded_request

    protected_paths = [
        PRODUCTION,
        PREPATCH_BACKUP,
        C4F_STATE,
        D9_STATE_BACKUP,
        D9_D6_STATE_BACKUP,
        STAGE4_SUMS,
        D9_EVIDENCE,
        D9_JOURNAL,
        D9_D4_V2_EVIDENCE,
        D9_D5_EVIDENCE,
        D9_D6_HARNESS,
        D9_D6_EVIDENCE,
        D9_D6_JOURNAL,
    ]

    protected_before = {
        str(path): path.read_bytes()
        for path in protected_paths
    }

    try:
        print()
        print(
            "1. FROZEN POST-D9-D6 RED CHAIN"
        )
        print("-" * 120)

        frozen_green = True
        frozen = {}

        for relative, expected in EXPECTED_HASHES.items():
            path = ROOT / relative
            actual = (
                digest(path)
                if path.is_file()
                else None
            )
            passed = actual == expected

            frozen[relative] = {
                "expected": expected,
                "actual": actual,
                "pass": passed,
            }

            frozen_green = (
                frozen_green
                and passed
            )

            print(
                relative,
                "PASS"
                if passed
                else "FAIL",
            )

        if not frozen_green:
            raise RuntimeError(
                "Frozen post-D9-D6 chain changed"
            )

        d9d6 = load_json(
            D9_D6_EVIDENCE
        )
        d9d6_journal = load_json(
            D9_D6_JOURNAL
        )
        d9d5 = load_json(
            D9_D5_EVIDENCE
        )

        semantic_checks = {
            "D9_D5_preflight_green": (
                d9d5.get("status") == "GREEN"
                and d9d5.get("classification")
                == "REAL_POST_D9_D4_RECOVERY_PREFLIGHT_AND_TEMP_MIGRATION_GREEN"
            ),
            "D9_D6_RED_exact_classification": (
                d9d6.get("status") == "RED"
                and d9d6.get("classification")
                == "GUARDED_REAL_POST_D9_D5_CONFLUENCE_RECOVERY_RED"
            ),
            "D9_D6_remote_write_reached": (
                d9d6.get("remote_write_reached")
                is True
            ),
            "D9_D6_checkpoint_migration_not_reached": (
                d9d6.get(
                    "checkpoint_migration_reached"
                )
                is False
            ),
            "D9_D6_article_resume_not_reached": (
                d9d6.get("article_resume_reached")
                is False
            ),
            "D9_D6_exact_one_network_write": (
                d9d6.get("network_writes")
                == [
                    {
                        "method": "PUT",
                        "url": (
                            TARGET_URL
                            + "/api/v2/pages/"
                            + REGULATION_PAGE_ID
                            + "/title"
                        ),
                    }
                ]
            ),
            "D9_D6_state_still_original": (
                d9d6.get("c4f_state_sha256_final")
                == EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ]
            ),
            "D9_D6_backup_exact_original": (
                d9d6.get(
                    "d9_d6_backup_sha256_final"
                )
                == EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ]
            ),
        }

        for name, passed in semantic_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            semantic_checks.values()
        ):
            raise RuntimeError(
                "D9-D6 RED semantic anatomy changed"
            )

        put_red_row = find_journal_phase(
            d9d6_journal,
            "REGULATION_TITLE_PUT_RED",
        )

        if put_red_row is None:
            raise RuntimeError(
                "Could not find exact REGULATION_TITLE_PUT_RED journal row"
            )

        put_red_details = (
            put_red_row.get("details")
            or {}
        )
        put_response_page = (
            put_red_details.get("page")
            or {}
        )
        put_checks = (
            put_red_details.get("checks")
            or {}
        )

        journal_checks = {
            "put_http_200": (
                put_red_details.get("http_status")
                == 200
            ),
            "put_id_exact_pass": (
                put_checks.get("id_exact")
                is True
            ),
            "put_title_exact_pass": (
                put_checks.get("title_exact")
                is True
            ),
            "put_space_exact_pass": (
                put_checks.get("space_exact")
                is True
            ),
            "put_status_current_pass": (
                put_checks.get("status_current")
                is True
            ),
            "put_parent_exact_fail": (
                put_checks.get("parent_exact")
                is False
            ),
        }

        for name, passed in journal_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            journal_checks.values()
        ):
            raise RuntimeError(
                "D9-D6 journal does not contain the exact first-PUT failure anatomy"
            )

        put_parent = put_response_page.get(
            "parent_id"
        )

        print(
            "PUT response parent_id repr:",
            repr(put_parent),
        )

        production_source = PRODUCTION.read_text(
            encoding="utf-8"
        )
        cp_hash = module_cp_method_hash(
            production_source
        )

        print(
            "PublicationControlPlane method SHA256:",
            cp_hash,
        )

        if cp_hash != EXPECTED_CP_METHOD_SHA256:
            raise RuntimeError(
                "Certified control-plane method changed"
            )

        evidence["frozen_hashes"] = frozen
        evidence["semantic_checks"] = (
            semantic_checks
        )
        evidence["historical_put_response"] = {
            "page": put_response_page,
            "checks": put_checks,
            "parent_id": put_parent,
        }
        evidence["control_plane_method_sha256"] = (
            cp_hash
        )
        evidence["checks"][
            "frozen_post_d9_d6_red_chain_green"
        ] = True

        print()
        print(
            "2. CURRENT REAL CHECKPOINT / DESIRED TITLES"
        )
        print("-" * 120)

        confluencer = importlib.import_module(
            "modules.confluencer"
        )
        visible_title_fn = (
            confluencer._confluence_visible_title
        )
        publish_regulation = (
            confluencer.publish_regulation
        )
        control_cls = (
            confluencer.PublicationControlPlane
        )

        real_state = load_json(
            C4F_STATE
        )
        operations = (
            real_state.get("operations")
            or {}
        )

        success_rows = {
            key: row
            for key, row in operations.items()
            if row.get("status") == "SUCCESS"
        }
        exhausted_rows = {
            key: row
            for key, row in operations.items()
            if row.get("status") == "EXHAUSTED"
        }

        state_shape_green = (
            real_state.get("schema_version") == 1
            and len(operations) == 4
            and len(success_rows) == 2
            and len(exhausted_rows) == 2
            and {
                str(row.get("page_id"))
                for row in success_rows.values()
            }
            == {
                REGULATION_PAGE_ID,
                CHAPTER_PAGE_ID,
            }
            and set(exhausted_rows)
            == EXPECTED_EXHAUSTED_KEYS
        )

        print(
            "real state exact original partial shape:",
            "PASS"
            if state_shape_green
            else "FAIL",
        )

        if not state_shape_green:
            raise RuntimeError(
                "Real checkpoint is not the preserved original partial state"
            )

        structural_key_by_page_id = {
            str(row.get("page_id")): key
            for key, row in success_rows.items()
        }

        regulation_key = (
            structural_key_by_page_id[
                REGULATION_PAGE_ID
            ]
        )
        chapter_key = (
            structural_key_by_page_id[
                CHAPTER_PAGE_ID
            ]
        )

        desired_title_by_key = {
            key: visible_title_fn(
                str(row.get("title") or ""),
                REG_ID,
            )
            for key, row in operations.items()
        }

        regulation_desired = (
            desired_title_by_key[
                regulation_key
            ]
        )
        chapter_desired = (
            desired_title_by_key[
                chapter_key
            ]
        )
        article_desired = {
            desired_title_by_key[key]
            for key in EXPECTED_EXHAUSTED_KEYS
        }

        title_contract = {
            "regulation_desired_exact_255":
                len(regulation_desired)
                == 255,
            "chapter_desired_100":
                len(chapter_desired)
                == 100,
            "article_titles_exact":
                article_desired
                == EXPECTED_ARTICLE_TITLES,
            "all_desired_unique":
                len(
                    set(
                        desired_title_by_key.values()
                    )
                )
                == 4,
        }

        for name, passed in title_contract.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            title_contract.values()
        ):
            raise RuntimeError(
                "Desired title contract changed"
            )

        evidence["desired_titles"] = (
            desired_title_by_key
        )
        evidence["checks"][
            "current_state_and_desired_titles_green"
        ] = True

        print()
        print(
            "3. ENVIRONMENT / AUTHENTICATION"
        )
        print("-" * 120)

        env = {
            "url": os.environ.get(
                "EKB_CONFLUENCE_URL",
                "",
            ).strip().rstrip("/"),
            "space_key": os.environ.get(
                "EKB_CONFLUENCE_SPACE_KEY",
                "",
            ).strip(),
            "user": os.environ.get(
                "EKB_CONFLUENCE_USER",
                "",
            ).strip(),
            "password": os.environ.get(
                "EKB_CONFLUENCE_PASSWORD",
                "",
            ),
        }

        env_checks = {
            "url_exact":
                env["url"] == TARGET_URL,
            "space_key_exact":
                env["space_key"]
                == TARGET_SPACE_KEY,
            "user_exact":
                env["user"] == TARGET_USER,
            "token_present":
                bool(env["password"]),
        }

        for name, passed in env_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            env_checks.values()
        ):
            raise RuntimeError(
                "Confluence environment mismatch/token absent"
            )

        session = requests.Session()
        session.auth = (
            env["user"],
            env["password"],
        )
        session.headers.update(
            {
                "Accept": "application/json",
            }
        )

        auth = request_get(
            session,
            env["url"]
            + "/rest/api/user/current",
        )

        print(
            "current user HTTP:",
            auth["status_code"],
        )

        if auth["status_code"] != 200:
            raise RuntimeError(
                "Authentication is not GREEN"
            )

        evidence["environment"] = {
            "url": env["url"],
            "space_key": env["space_key"],
            "space_id": TARGET_SPACE_ID,
            "user": env["user"],
            "token_present": True,
            "token_recorded": False,
        }
        evidence["checks"][
            "environment_and_auth_green"
        ] = True

        print()
        print(
            "4. REAL GET-ONLY READBACK — FIRST PUT OUTCOME"
        )
        print("-" * 120)

        reg_response = request_get(
            session,
            env["url"]
            + "/api/v2/pages/"
            + REGULATION_PAGE_ID,
        )
        reg_page = v2_page_summary(
            reg_response.get("json")
        )

        reg_checks = {
            "http_200":
                reg_response["status_code"] == 200,
            "id_exact":
                (
                    reg_page is not None
                    and reg_page["id"]
                    == REGULATION_PAGE_ID
                ),
            "status_current":
                (
                    reg_page is not None
                    and reg_page["status"]
                    == "current"
                ),
            "space_exact":
                (
                    reg_page is not None
                    and reg_page["space_id"]
                    == TARGET_SPACE_ID
                ),
            "live_parent_exact_root":
                (
                    reg_page is not None
                    and reg_page["parent_id"]
                    == ROOT_PAGE_ID
                ),
            "live_title_is_desired_255":
                (
                    reg_page is not None
                    and reg_page["title"]
                    == regulation_desired
                    and len(reg_page["title"])
                    == 255
                ),
            "live_version_present":
                (
                    reg_page is not None
                    and isinstance(
                        reg_page["version"],
                        int,
                    )
                ),
        }

        for name, passed in reg_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        print(
            "PUT response parent_id repr:",
            repr(put_parent),
        )
        print(
            "LIVE GET parent_id repr:",
            repr(
                None
                if reg_page is None
                else reg_page["parent_id"]
            ),
        )
        print(
            "LIVE GET version:",
            None
            if reg_page is None
            else reg_page["version"],
        )

        if not all(
            reg_checks.values()
        ):
            raise RuntimeError(
                "Live regulation page does not prove a safe first-PUT success"
            )

        chapter_response = request_get(
            session,
            env["url"]
            + "/api/v2/pages/"
            + CHAPTER_PAGE_ID,
        )
        chapter_page = v2_page_summary(
            chapter_response.get("json")
        )

        old_chapter_title = (
            str(
                success_rows[
                    chapter_key
                ].get("title")
                or ""
            )
            .replace("\r\n", " ")
            .replace("\r", " ")
            .replace("\n", " ")
        )

        chapter_checks = {
            "http_200":
                chapter_response["status_code"] == 200,
            "id_exact":
                (
                    chapter_page is not None
                    and chapter_page["id"]
                    == CHAPTER_PAGE_ID
                ),
            "status_current":
                (
                    chapter_page is not None
                    and chapter_page["status"]
                    == "current"
                ),
            "space_exact":
                (
                    chapter_page is not None
                    and chapter_page["space_id"]
                    == TARGET_SPACE_ID
                ),
            "parent_exact_regulation":
                (
                    chapter_page is not None
                    and chapter_page["parent_id"]
                    == REGULATION_PAGE_ID
                ),
            "still_old_title":
                (
                    chapter_page is not None
                    and chapter_page["title"]
                    == old_chapter_title
                ),
            "not_yet_desired_title":
                (
                    chapter_page is not None
                    and chapter_page["title"]
                    != chapter_desired
                ),
        }

        for name, passed in chapter_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            chapter_checks.values()
        ):
            raise RuntimeError(
                "Chapter is not in the expected untouched post-first-PUT state"
            )

        put_response_parent_mismatch_live_get_correct = (
            put_parent != ROOT_PAGE_ID
            and reg_page["parent_id"]
            == ROOT_PAGE_ID
        )

        print(
            "PUT response parent mismatch + live GET correct:",
            "PASS"
            if put_response_parent_mismatch_live_get_correct
            else "FAIL",
        )

        if not (
            put_response_parent_mismatch_live_get_correct
        ):
            raise RuntimeError(
                "Could not prove the D9-D6 parent failure was a PUT-response-only false negative"
            )

        evidence["live_regulation_after_first_put"] = {
            "page": reg_page,
            "checks": reg_checks,
        }
        evidence["live_chapter_after_first_put"] = {
            "page": chapter_page,
            "checks": chapter_checks,
        }
        evidence["checks"][
            "first_put_live_success_and_parent_preserved_green"
        ] = True
        evidence["checks"][
            "put_response_parent_false_negative_confirmed"
        ] = True

        print()
        print(
            "5. MIXED POST-D9-D6 SPACE-WIDE TITLE OCCUPANCY"
        )
        print("-" * 120)

        reg_search = title_exact_search(
            session,
            env["url"],
            regulation_desired,
        )
        chapter_search = title_exact_search(
            session,
            env["url"],
            chapter_desired,
        )

        article_search = {
            title: title_exact_search(
                session,
                env["url"],
                title,
            )
            for title in sorted(
                EXPECTED_ARTICLE_TITLES
            )
        }

        old_chapter_search = title_exact_search(
            session,
            env["url"],
            old_chapter_title,
        )

        occupancy_checks = {
            "desired_regulation_bijects_3047427": (
                reg_search["http_status"] == 200
                and reg_search["exact"]
                == [
                    {
                        "id": REGULATION_PAGE_ID,
                        "title": regulation_desired,
                        "space_id": TARGET_SPACE_ID,
                        "parent_id": ROOT_PAGE_ID,
                    }
                ]
            ),
            "desired_chapter_still_free": (
                chapter_search["http_status"] == 200
                and chapter_search["exact"] == []
            ),
            "two_desired_articles_still_free": (
                all(
                    search["http_status"] == 200
                    and search["exact"] == []
                    for search in article_search.values()
                )
            ),
            "old_chapter_bijects_3080230": (
                old_chapter_search["http_status"] == 200
                and old_chapter_search["exact"]
                == [
                    {
                        "id": CHAPTER_PAGE_ID,
                        "title": old_chapter_title,
                        "space_id": TARGET_SPACE_ID,
                        "parent_id": REGULATION_PAGE_ID,
                    }
                ]
            ),
        }

        for name, passed in occupancy_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            occupancy_checks.values()
        ):
            raise RuntimeError(
                "Mixed post-D9-D6 title occupancy is not the exact expected state"
            )

        evidence["mixed_title_occupancy"] = {
            "desired_regulation": reg_search,
            "desired_chapter": chapter_search,
            "desired_articles": article_search,
            "old_chapter": old_chapter_search,
            "checks": occupancy_checks,
        }
        evidence["checks"][
            "mixed_remote_title_occupancy_green"
        ] = True

        print()
        print(
            "6. SAFE CONTINUATION PLAN — CONSTRUCT ONLY, NO WRITE"
        )
        print("-" * 120)

        continuation_plan = {
            "do_not_repeat_regulation_put": True,
            "future_single_title_put": {
                "method": "PUT",
                "url": (
                    env["url"]
                    + "/api/v2/pages/"
                    + CHAPTER_PAGE_ID
                    + "/title"
                ),
                "payload": {
                    "status": "current",
                    "title": chapter_desired,
                },
            },
            "then_checkpoint_migration": True,
            "then_exact_two_article_creates": sorted(
                EXPECTED_ARTICLE_TITLES
            ),
            "article_parent_id": CHAPTER_PAGE_ID,
            "delete_authorized": False,
            "rollback_authorized": False,
        }

        continuation_checks = {
            "no_regulation_put_in_continuation": (
                continuation_plan[
                    "do_not_repeat_regulation_put"
                ]
                is True
            ),
            "exact_one_future_structural_put": (
                continuation_plan[
                    "future_single_title_put"
                ]["url"]
                == (
                    TARGET_URL
                    + "/api/v2/pages/"
                    + CHAPTER_PAGE_ID
                    + "/title"
                )
            ),
            "future_chapter_title_100": (
                len(
                    continuation_plan[
                        "future_single_title_put"
                    ]["payload"]["title"]
                )
                == 100
            ),
            "future_articles_exact": (
                set(
                    continuation_plan[
                        "then_exact_two_article_creates"
                    ]
                )
                == EXPECTED_ARTICLE_TITLES
            ),
            "no_write_attempted_here": (
                write_attempts == []
            ),
        }

        for name, passed in continuation_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            continuation_checks.values()
        ):
            raise RuntimeError(
                "Safe continuation plan construction failed"
            )

        evidence["safe_continuation_plan"] = (
            continuation_plan
        )
        evidence["checks"][
            "safe_continuation_plan_green"
        ] = True

        print()
        print(
            "7. TEMP CHECKPOINT MIGRATION + TWO-ARTICLE RESUME SIMULATION"
        )
        print("-" * 120)

        migrated = copy.deepcopy(
            real_state
        )

        for operation_key, row in (
            migrated.get("operations")
            or {}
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
                    "Existing recovery_history is not a list"
                )

            recovery_history.append(
                {
                    "phase":
                        "P1-07C4F-D9-D6-D1-SIMULATION",
                    "reason":
                        (
                            "continuation simulation after confirmed first "
                            "real title-only PUT success"
                        ),
                    "previous": {
                        key: value
                        for key, value in original.items()
                        if key != "recovery_history"
                    },
                }
            )

            row["recovery_history"] = (
                recovery_history
            )
            row["title"] = (
                desired_title_by_key[
                    operation_key
                ]
            )

            if original.get("status") == "SUCCESS":
                row["status"] = "SUCCESS"
                row["attempts"] = original.get(
                    "attempts"
                )
                row["page_id"] = original.get(
                    "page_id"
                )
                row["action"] = original.get(
                    "action"
                )
                row["last_http_status"] = original.get(
                    "last_http_status"
                )
                row["last_error"] = original.get(
                    "last_error"
                )

            elif original.get("status") == "EXHAUSTED":
                row["status"] = "FAILED"
                row["attempts"] = 0
                row["page_id"] = None
                row["action"] = None
                row["last_http_status"] = None
                row["last_error"] = (
                    "EXPLICIT_REARM_AFTER_CONFIRMED_FIRST_D9_D6_PUT"
                )

            else:
                raise RuntimeError(
                    "Unexpected original status during temp migration"
                )

        migrated_ops = (
            migrated.get("operations")
            or {}
        )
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

        migration_checks = {
            "four_operations":
                len(migrated_ops) == 4,
            "operation_keys_preserved":
                set(migrated_ops)
                == set(operations),
            "two_success":
                len(migrated_success) == 2,
            "two_rearmed_failed":
                len(migrated_failed) == 2,
            "rearmed_keys_exact":
                set(migrated_failed)
                == EXPECTED_EXHAUSTED_KEYS,
            "success_ids_preserved":
                {
                    str(row.get("page_id"))
                    for row in migrated_success.values()
                }
                == {
                    REGULATION_PAGE_ID,
                    CHAPTER_PAGE_ID,
                },
            "all_titles_desired":
                all(
                    row.get("title")
                    == desired_title_by_key[key]
                    for key, row in migrated_ops.items()
                ),
            "recovery_history_present":
                all(
                    isinstance(
                        row.get("recovery_history"),
                        list,
                    )
                    and len(
                        row.get("recovery_history")
                    )
                    >= 1
                    for row in migrated_ops.values()
                ),
        }

        for name, passed in migration_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            migration_checks.values()
        ):
            raise RuntimeError(
                "Temp continuation migration shape failed"
            )

        subset_payload = load_json(
            C4F_SUBSET
        )

        if not (
            isinstance(subset_payload, list)
            and len(subset_payload) == 5
        ):
            raise RuntimeError(
                "C4F AIFMD subset changed"
            )

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4f_d9_d6_d1_"
        ) as td:
            temp_state = (
                Path(td)
                / "state.json"
            )
            temp_state.write_bytes(
                canonical_json_bytes(
                    migrated
                )
            )

            delegate = (
                RecoveringTupleDelegate()
            )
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

            after_bytes = (
                temp_state.read_bytes()
            )
            after = load_json(
                temp_state
            )
            after_ops = (
                after.get("operations")
                or {}
            )

            expected_article_titles = {
                desired_title_by_key[key]
                for key in EXPECTED_EXHAUSTED_KEYS
            }

            resume_checks = {
                "result_all_four_created_semantics": (
                    result
                    == {
                        "created": 4,
                        "updated": 0,
                        "failed": 0,
                    }
                ),
                "delegate_exact_two_calls": (
                    len(delegate.calls) == 2
                ),
                "delegate_titles_exact_articles": (
                    {
                        row["title"]
                        for row in delegate.calls
                    }
                    == expected_article_titles
                ),
                "delegate_parents_both_chapter": (
                    [
                        row["parent_id"]
                        for row in delegate.calls
                    ]
                    == [
                        CHAPTER_PAGE_ID,
                        CHAPTER_PAGE_ID,
                    ]
                ),
                "bypass_zero": (
                    bypass.calls == []
                ),
                "final_four_success": (
                    len(after_ops) == 4
                    and all(
                        row.get("status") == "SUCCESS"
                        for row in after_ops.values()
                    )
                ),
                "structural_page_ids_preserved": (
                    {
                        str(
                            after_ops[key].get(
                                "page_id"
                            )
                        )
                        for key in migrated_success
                    }
                    == {
                        REGULATION_PAGE_ID,
                        CHAPTER_PAGE_ID,
                    }
                ),
                "all_manifest_titles_desired": (
                    all(
                        after_ops[key].get("title")
                        == desired_title_by_key[key]
                        for key in after_ops
                    )
                ),
                "recovery_history_preserved": (
                    all(
                        isinstance(
                            row.get(
                                "recovery_history"
                            ),
                            list,
                        )
                        and len(
                            row.get(
                                "recovery_history"
                            )
                        )
                        >= 1
                        for row in after_ops.values()
                    )
                ),
            }

            for name, passed in resume_checks.items():
                print(
                    name + ":",
                    "PASS"
                    if passed
                    else "FAIL",
                )

            if not all(
                resume_checks.values()
            ):
                raise RuntimeError(
                    "Temp two-Article continuation resume failed"
                )

            restart_delegate = (
                RestartMustNotDelegate()
            )
            restart_bypass = (
                BypassSentinel()
            )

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

            restart_bytes = (
                temp_state.read_bytes()
            )

            restart_checks = {
                "restart_result_exact":
                    restart_result == result,
                "restart_delegate_zero":
                    restart_delegate.calls == [],
                "restart_bypass_zero":
                    restart_bypass.calls == [],
                "restart_state_byte_identical":
                    restart_bytes == after_bytes,
            }

            for name, passed in restart_checks.items():
                print(
                    name + ":",
                    "PASS"
                    if passed
                    else "FAIL",
                )

            if not all(
                restart_checks.values()
            ):
                raise RuntimeError(
                    "Temp final restart is not idempotent"
                )

            evidence["temp_continuation_simulation"] = {
                "migration_checks": migration_checks,
                "result": result,
                "delegate_calls": delegate.calls,
                "resume_checks": resume_checks,
                "restart_result": restart_result,
                "restart_checks": restart_checks,
            }

        evidence["checks"][
            "temp_continuation_migration_resume_green"
        ] = True
        evidence["checks"][
            "temp_continuation_restart_zero_replay_green"
        ] = True

        print()
        print(
            "8. IMMUTABILITY / ZERO-WRITE SEAL"
        )
        print("-" * 120)

        final_checks = {
            "production_byte_identical":
                PRODUCTION.read_bytes()
                == protected_before[
                    str(PRODUCTION)
                ],
            "prepatch_backup_byte_identical":
                PREPATCH_BACKUP.read_bytes()
                == protected_before[
                    str(PREPATCH_BACKUP)
                ],
            "real_checkpoint_byte_identical":
                C4F_STATE.read_bytes()
                == protected_before[
                    str(C4F_STATE)
                ],
            "historical_d9_backup_byte_identical":
                D9_STATE_BACKUP.read_bytes()
                == protected_before[
                    str(D9_STATE_BACKUP)
                ],
            "d9_d6_pre_recovery_backup_byte_identical":
                D9_D6_STATE_BACKUP.read_bytes()
                == protected_before[
                    str(D9_D6_STATE_BACKUP)
                ],
            "stage4_byte_identical":
                STAGE4_SUMS.read_bytes()
                == protected_before[
                    str(STAGE4_SUMS)
                ],
            "historical_d9_evidence_byte_identical":
                D9_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_EVIDENCE)
                ],
            "historical_d9_journal_byte_identical":
                D9_JOURNAL.read_bytes()
                == protected_before[
                    str(D9_JOURNAL)
                ],
            "d9_d4_v2_evidence_byte_identical":
                D9_D4_V2_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_D4_V2_EVIDENCE)
                ],
            "d9_d5_evidence_byte_identical":
                D9_D5_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_D5_EVIDENCE)
                ],
            "d9_d6_harness_byte_identical":
                D9_D6_HARNESS.read_bytes()
                == protected_before[
                    str(D9_D6_HARNESS)
                ],
            "d9_d6_evidence_byte_identical":
                D9_D6_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_D6_EVIDENCE)
                ],
            "d9_d6_journal_byte_identical":
                D9_D6_JOURNAL.read_bytes()
                == protected_before[
                    str(D9_D6_JOURNAL)
                ],
            "zero_write_attempts":
                write_attempts == [],
        }

        for name, passed in final_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            final_checks.values()
        ):
            raise RuntimeError(
                "D9-D6-D1 immutability / GET-only seal failed"
            )

        evidence["immutability"] = (
            final_checks
        )
        evidence["checks"][
            "immutability_and_getonly_green"
        ] = True

        all_green = all(
            value is True
            for value in evidence["checks"].values()
        )

        if not all_green:
            raise RuntimeError(
                "At least one D9-D6-D1 check is not GREEN"
            )

        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "REAL_D9_D6_FIRST_PUT_SUCCESS_HARNESS_RESPONSE_PARENT_RED_CONFIRMED"
        )
        evidence["decision"] = (
            "The first D9-D6 title-only PUT is confirmed successful on the "
            "live page: page 3047427 has the desired 255-character title and "
            "still has parent 2981890. The historical D9-D6 RED is therefore "
            "a response-oracle HARNESS false negative caused by trusting the "
            "PUT response parent field before performing the independent GET "
            "readback. Historical D9-D6 must remain immutable and must not be "
            "rerun. A new guarded continuation may perform only the remaining "
            "chapter title rename, then the explicit checkpoint migration, "
            "then exactly the two Article creates, followed by full readback "
            "and zero-replay restart."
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
            "REAL_D9_D6_FIRST_PUT_RESPONSE_PARENT_DIAGNOSTIC_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D9-D6-D1 RED:",
            evidence["error"],
        )
        print(
            "No write is authorized. Preserve the current mixed remote state "
            "and every D9-D6 artifact exactly."
        )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence["network_requests"] = (
            network_rows
        )
        evidence["network_write_attempts"] = (
            write_attempts
        )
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
        evidence["d9_d6_backup_sha256_final"] = (
            digest(D9_D6_STATE_BACKUP)
            if D9_D6_STATE_BACKUP.is_file()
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
            datetime.now(
                timezone.utc
            ).isoformat()
        )

        RUNS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        evidence_path = (
            RUNS_DIR
            / (
                run_id
                + "_real_getonly_first_put_response_parent_anatomy.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite D9-D6-D1 evidence"
            )

        evidence_path.write_bytes(
            canonical_json_bytes(
                evidence
            )
        )

        print()
        print(
            "Evidence:",
            evidence_path.relative_to(
                ROOT
            ),
        )
        print(
            "Evidence SHA256:",
            digest(evidence_path),
        )
        print(
            "Network requests:",
            network_rows,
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
            "D9-D6 state backup SHA256:",
            evidence["d9_d6_backup_sha256_final"],
        )
        print(
            "Stage4 sums SHA256:",
            evidence["stage4_sums_sha256_final"],
        )

    return (
        0
        if evidence["status"] == "GREEN"
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
