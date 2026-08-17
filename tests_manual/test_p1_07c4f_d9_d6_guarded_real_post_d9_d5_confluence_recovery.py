"""
P1-07C4F-D9-D6 — GUARDED REAL POST-D9-D5 CONFLUENCE RECOVERY

THIS IS A REAL-WRITE HARNESS.

Historical D9 MUST NOT be rerun. D9-D6 is a new, distinct recovery execution
against the post-D9-D4 production.

Frozen predecessor:
    D9-D5 classification:
        REAL_POST_D9_D4_RECOVERY_PREFLIGHT_AND_TEMP_MIGRATION_GREEN
    Evidence:
        tests_manual/test_p1_07c4f_d9_d5/runs/
        20260817T162554.897781Z_real_post_d9_d4_recovery_preflight.json
    SHA256:
        9a837a3272e60637d1b2b14c80e8034e2b59fd522bb9114dff594eeb1ccb930d

Current production:
    modules/confluencer.py
    SHA256:
        499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821

Real checkpoint before D9-D6:
    SHA256:
        eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34
    Shape:
        2 SUCCESS structural pages:
            3047427 regulation
            3080230 chapter
        2 EXHAUSTED Article operations

Official Confluence Cloud REST v2 contract verified before generating D9-D6:
    PUT  /wiki/api/v2/pages/{id}/title
         {"status": "current", "title": "..."}
    POST /wiki/api/v2/pages
         {
           "spaceId": "...",
           "status": "current",
           "title": "...",
           "parentId": "...",
           "body": {"representation": "storage", "value": "..."}
         }

Required operator acknowledgements
----------------------------------
Set ALL of these to YES before running:
    EKB_C4F_D9_D6_REAL_RECOVERY_ACK=YES
    EKB_C4F_D9_D6_STATE_MIGRATION_ACK=YES
    EKB_C4F_D9_D6_TITLE_RENAME_ACK=YES
    EKB_C4F_D9_D6_TWO_ARTICLE_CREATE_ACK=YES
    EKB_C4F_D9_D6_FRESH_TOKEN_ACK=YES

The API token must be supplied only through:
    EKB_CONFLUENCE_PASSWORD
Never paste the token into logs/evidence/chat.

Real mutation sequence
----------------------
0. Freeze hashes / semantic predecessor chain / environment.
1. GET-only preflight:
   - authenticate;
   - read page IDs 3047427 and 3080230;
   - prove old titles / hierarchy / space;
   - prove all 4 CURRENT desired <=255 titles are free.
2. Create immutable D9-D6 state backup + journal BEFORE any remote write.
3. PUT title-only rename page 3047427; immediate independent GET readback.
4. PUT title-only rename page 3080230; immediate independent GET readback.
   NO rollback is attempted if either rename fails.
5. Atomically migrate the REAL checkpoint:
   - preserve operation keys;
   - preserve the 2 SUCCESS page IDs;
   - update all manifest titles to CURRENT desired titles;
   - append recovery_history snapshots;
   - re-arm ONLY the two EXHAUSTED Article operations to FAILED attempts=0.
6. Run CURRENT production publish_regulation() + PublicationControlPlane with
   max_pages=2 against the REAL migrated checkpoint.
   The delegate is a guarded REST-v2 CREATE-ONLY client that:
   - accepts ONLY the 2 expected Article titles;
   - accepts ONLY parent_id=3080230;
   - prechecks title availability;
   - POSTs ONLY /wiki/api/v2/pages;
   - returns (page_id, "created").
7. Read back all 4 resulting pages by ID and prove:
   - exact titles;
   - exact space;
   - exact hierarchy;
   - 4 distinct page IDs;
   - each desired title resolves to exactly its expected page.
8. Restart the real final checkpoint with max_pages=0 and a delegate that MUST
   NOT be called; prove zero replay and byte-identical checkpoint.
9. Seal:
   - production / Stage4 / all historical evidence immutable;
   - pre-D9-D6 backup exact;
   - exactly 2 PUT title-only writes;
   - exactly 2 POST page creates;
   - zero DELETE;
   - zero PATCH;
   - no other PUT/POST endpoint permitted.

Failure semantics
-----------------
- NO automatic rollback.
- NO deletion.
- NO silent state reset.
- If any real write was reached and the harness turns RED:
    preserve remote pages, checkpoint, backup, journal and evidence exactly;
    DO NOT rerun D9-D6;
    diagnose with a new distinct harness.

Expected successful classification:
    GUARDED_REAL_POST_D9_D5_CONFLUENCE_RECOVERY_GREEN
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
import shutil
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
C4F_STATE_D9_BACKUP = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json.p1_07c4f_d9_pre_recovery.bak"
)
C4F_STATE_D9_D6_BACKUP = (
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

D9_D3_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d3_v2"
    / "guarded_confluence_255_title_cap_patch_v2_evidence.json"
)
D9_D4_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d4_v2"
    / "distinct_post_patch_confluence_255_title_behavioral_green_v2.json"
)
D9_D5_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d5_real_getonly_post_d9_d4_recovery_preflight_and_temp_migration.py"
)
D9_D5_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d5"
    / "runs"
    / "20260817T162554.897781Z_real_post_d9_d4_recovery_preflight.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6"
)
RUNS_DIR = OUTPUT_DIR / "runs"
JOURNAL = OUTPUT_DIR / "real_recovery_journal.json"


EXPECTED_HASHES = {
    "modules/confluencer.py":
        "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    "modules/confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak":
        "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_pre_recovery.bak":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "tests_manual/test_p1_07c4f_d9/runs/20260817T014745.255280Z_guarded_real_partial_c4f_recovery.json":
        "d77b0994aa01cf1dc0365d9c2f468521a467be2b4bfe0e65293430aa2a3d958b",
    "tests_manual/test_p1_07c4f_d9/real_recovery_journal.json":
        "3393e3c1c1e66a992ef425b101c6291b6bcba4c4d252c56c1fd14158dc017437",
    "tests_manual/test_p1_07c4f_d9_d3_v2/guarded_confluence_255_title_cap_patch_v2_evidence.json":
        "bde84f62a9ed035bffa8807e60f1757dbc4820236215d5550f6e756ea5074b53",
    "tests_manual/test_p1_07c4f_d9_d4_v2/distinct_post_patch_confluence_255_title_behavioral_green_v2.json":
        "f61f1c98d60dd6007a8f673119998df97161117b7a93821518e7490b7c77fc77",
    "tests_manual/test_p1_07c4f_d9_d5_real_getonly_post_d9_d4_recovery_preflight_and_temp_migration.py":
        "59fd0366577d44c8b413bc51db7aa44ebcf84a9b320c730dd787abdc50fef767",
    "tests_manual/test_p1_07c4f_d9_d5/runs/20260817T162554.897781Z_real_post_d9_d4_recovery_preflight.json":
        "9a837a3272e60637d1b2b14c80e8034e2b59fd522bb9114dff594eeb1ccb930d",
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

EXPECTED_SUCCESS_PAGE_IDS = {
    REGULATION_PAGE_ID,
    CHAPTER_PAGE_ID,
}
EXPECTED_PARENT_BY_STRUCTURAL_PAGE_ID = {
    REGULATION_PAGE_ID: ROOT_PAGE_ID,
    CHAPTER_PAGE_ID: REGULATION_PAGE_ID,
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
EXPECTED_ARTICLE_TITLES = {
    "Article 69a : Assessment of the passport regime — " + REG_ID,
    "Article 69-a : Other review — " + REG_ID,
}

ACKS = {
    "EKB_C4F_D9_D6_REAL_RECOVERY_ACK": "YES",
    "EKB_C4F_D9_D6_STATE_MIGRATION_ACK": "YES",
    "EKB_C4F_D9_D6_TITLE_RENAME_ACK": "YES",
    "EKB_C4F_D9_D6_TWO_ARTICLE_CREATE_ACK": "YES",
    "EKB_C4F_D9_D6_FRESH_TOKEN_ACK": "YES",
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


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    fd, temp_name = tempfile.mkstemp(
        prefix=path.name + ".",
        suffix=".tmp",
        dir=str(path.parent),
    )
    temp = Path(temp_name)

    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())

        os.replace(temp, path)

    finally:
        if temp.exists():
            temp.unlink()


def atomic_write_json(path: Path, payload: Any) -> None:
    atomic_write_bytes(
        path,
        canonical_json_bytes(payload),
    )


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


def response_summary(response) -> dict[str, Any]:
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


def request_get(session, url: str, params=None) -> dict[str, Any]:
    response = session.get(
        url,
        params=params,
        timeout=30,
    )
    return response_summary(response)


def request_put_json(
    session,
    url: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    response = session.put(
        url,
        json=payload,
        timeout=30,
    )
    return response_summary(response)


def request_post_json(
    session,
    url: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    response = session.post(
        url,
        json=payload,
        timeout=30,
    )
    return response_summary(response)


def v2_page_summary(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None

    version = payload.get("version") or {}
    body = payload.get("body") or {}
    storage = body.get("storage") or {}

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
        "version": version.get("number"),
        "storage_value": (
            None
            if not isinstance(storage, dict)
            else storage.get("value")
        ),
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

    segment = ast.get_source_segment(source, method)

    if segment is None:
        raise RuntimeError(
            "Could not recover control-plane method source"
        )

    return text_digest(segment)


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


def semantic_gate() -> dict[str, bool]:
    d9 = load_json(D9_EVIDENCE)
    d3v2 = load_json(D9_D3_V2_EVIDENCE)
    d4v2 = load_json(D9_D4_V2_EVIDENCE)
    d5 = load_json(D9_D5_EVIDENCE)

    return {
        "historical_D9_RED_preserved": (
            d9.get("status") == "RED"
            and d9.get("classification")
            == "GUARDED_REAL_PARTIAL_C4F_RECOVERY_RED"
            and d9.get("c4f_state_sha256_final")
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
        ),
        "D9_D3_V2_patch_green": (
            d3v2.get("status") == "PATCH_APPLIED_GUARDED_GREEN"
            and d3v2.get("classification")
            == "GUARDED_CONFLUENCE_255_VISIBLE_TITLE_CAP_PATCH_V2_GREEN"
            and d3v2.get("production_sha256_final")
            == EXPECTED_HASHES["modules/confluencer.py"]
        ),
        "D9_D4_V2_independent_green": (
            d4v2.get("status") == "GREEN"
            and d4v2.get("classification")
            == "DISTINCT_POST_PATCH_CONFLUENCE_255_TITLE_BEHAVIORAL_GREEN_V2"
            and d4v2.get("production_sha256_final")
            == EXPECTED_HASHES["modules/confluencer.py"]
        ),
        "D9_D5_real_getonly_preflight_green": (
            d5.get("status") == "GREEN"
            and d5.get("classification")
            == "REAL_POST_D9_D4_RECOVERY_PREFLIGHT_AND_TEMP_MIGRATION_GREEN"
            and d5.get("network_write_attempts") == []
            and d5.get("production_sha256_final")
            == EXPECTED_HASHES["modules/confluencer.py"]
            and d5.get("c4f_state_sha256_final")
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
            and d5.get("stage4_sums_sha256_final")
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt"
            ]
        ),
    }


class RealV2CreateOnlyArticleDelegate:
    """
    Real Confluence delegate restricted to the two exact recovered Article pages.
    """

    def __init__(
        self,
        session,
        base_url: str,
        expected_titles: set[str],
        expected_parent_id: str,
        space_id: str,
        journal_append,
    ):
        self.session = session
        self.base_url = str(base_url).rstrip("/")
        self.expected_titles = set(expected_titles)
        self.expected_parent_id = str(expected_parent_id)
        self.space_id = str(space_id)
        self.journal_append = journal_append
        self.calls: list[dict[str, Any]] = []
        self.created_page_ids: list[str] = []

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        title = str(title)
        body = str(body)
        parent_id = str(parent_id)

        if title not in self.expected_titles:
            raise RuntimeError(
                "D9-D6 delegate refused unexpected Article title: "
                + repr(title)
            )

        if parent_id != self.expected_parent_id:
            raise RuntimeError(
                "D9-D6 delegate refused unexpected parent_id: "
                + repr(parent_id)
            )

        if any(
            row["title"] == title
            for row in self.calls
        ):
            raise RuntimeError(
                "D9-D6 delegate refused duplicate Article create: "
                + repr(title)
            )

        availability = title_exact_search(
            self.session,
            self.base_url,
            title,
        )

        if not (
            availability["http_status"] == 200
            and availability["exact"] == []
        ):
            raise RuntimeError(
                "Article title is no longer free immediately before POST: "
                + repr(title)
                + " -> "
                + repr(availability)
            )

        payload = {
            "spaceId": self.space_id,
            "status": "current",
            "title": title,
            "parentId": parent_id,
            "body": {
                "representation": "storage",
                "value": body,
            },
        }

        self.journal_append(
            "ARTICLE_POST_START",
            {
                "title": title,
                "title_length": len(title),
                "parent_id": parent_id,
                "body_sha256": text_digest(body),
            },
        )

        response = request_post_json(
            self.session,
            self.base_url + "/api/v2/pages",
            payload,
        )

        page = v2_page_summary(
            response.get("json")
        )

        checks = {
            "http_200": response["status_code"] == 200,
            "page_present": page is not None,
            "title_exact": (
                page is not None
                and page["title"] == title
            ),
            "space_exact": (
                page is not None
                and page["space_id"] == self.space_id
            ),
            "parent_exact": (
                page is not None
                and page["parent_id"] == parent_id
            ),
            "status_current": (
                page is not None
                and page["status"] == "current"
            ),
            "id_nonempty": (
                page is not None
                and bool(page["id"])
            ),
        }

        if not all(checks.values()):
            self.journal_append(
                "ARTICLE_POST_RED",
                {
                    "title": title,
                    "http_status": response["status_code"],
                    "response_page": page,
                    "checks": checks,
                },
            )

            raise RuntimeError(
                "Real v2 Article POST failed guarded checks for "
                + repr(title)
                + ": "
                + repr(checks)
            )

        page_id = page["id"]

        if (
            page_id in EXPECTED_SUCCESS_PAGE_IDS
            or page_id in self.created_page_ids
        ):
            raise RuntimeError(
                "Real v2 Article POST returned an invalid/reused page ID: "
                + page_id
            )

        readback = request_get(
            self.session,
            self.base_url + "/api/v2/pages/" + page_id,
            params={
                "body-format": "storage",
            },
        )
        read_page = v2_page_summary(
            readback.get("json")
        )

        read_checks = {
            "http_200": readback["status_code"] == 200,
            "id_exact": (
                read_page is not None
                and read_page["id"] == page_id
            ),
            "title_exact": (
                read_page is not None
                and read_page["title"] == title
            ),
            "space_exact": (
                read_page is not None
                and read_page["space_id"] == self.space_id
            ),
            "parent_exact": (
                read_page is not None
                and read_page["parent_id"] == parent_id
            ),
            "status_current": (
                read_page is not None
                and read_page["status"] == "current"
            ),
        }

        if not all(read_checks.values()):
            self.journal_append(
                "ARTICLE_POST_READBACK_RED",
                {
                    "page_id": page_id,
                    "title": title,
                    "readback": read_page,
                    "checks": read_checks,
                },
            )

            raise RuntimeError(
                "Real v2 Article POST readback failed for page "
                + page_id
            )

        row = {
            "title": title,
            "title_length": len(title),
            "parent_id": parent_id,
            "page_id": page_id,
            "body_sha256": text_digest(body),
            "post_checks": checks,
            "readback_checks": read_checks,
        }

        self.calls.append(row)
        self.created_page_ids.append(page_id)

        self.journal_append(
            "ARTICLE_POST_GREEN",
            row,
        )

        return (
            page_id,
            "created",
        )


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
            "D9-D6 final restart replayed a delegate unexpectedly"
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
        "P1-07C4F-D9-D6 — GUARDED REAL POST-D9-D5 CONFLUENCE RECOVERY"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime(
        "%Y%m%dT%H%M%S.%fZ"
    )

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D9-D6",
        "run_id": run_id,
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "error": None,
        "network_requests": [],
        "network_writes": [],
        "secrets": {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        },
    }

    state_backup_written = False
    journal_written = False
    remote_write_reached = False
    checkpoint_migration_reached = False
    article_resume_reached = False

    import requests

    original_request = requests.sessions.Session.request
    network_rows: list[dict[str, Any]] = []
    write_rows: list[dict[str, Any]] = []

    allowed_title_put_urls = {
        TARGET_URL
        + "/api/v2/pages/"
        + REGULATION_PAGE_ID
        + "/title",
        TARGET_URL
        + "/api/v2/pages/"
        + CHAPTER_PAGE_ID
        + "/title",
    }
    allowed_post_url = TARGET_URL + "/api/v2/pages"

    def guarded_request(
        session,
        method,
        url,
        *args,
        **kwargs,
    ):
        nonlocal remote_write_reached

        method_upper = str(method).upper()
        cleaned = clean_url(url)

        network_rows.append(
            {
                "method": method_upper,
                "url": cleaned,
            }
        )

        if method_upper == "GET":
            return original_request(
                session,
                method,
                url,
                *args,
                **kwargs,
            )

        if method_upper == "PUT":
            if cleaned not in allowed_title_put_urls:
                raise AssertionError(
                    "D9-D6 blocked unexpected PUT endpoint: "
                    + cleaned
                )

            remote_write_reached = True
            write_rows.append(
                {
                    "method": "PUT",
                    "url": cleaned,
                }
            )

            return original_request(
                session,
                method,
                url,
                *args,
                **kwargs,
            )

        if method_upper == "POST":
            if cleaned != allowed_post_url:
                raise AssertionError(
                    "D9-D6 blocked unexpected POST endpoint: "
                    + cleaned
                )

            remote_write_reached = True
            write_rows.append(
                {
                    "method": "POST",
                    "url": cleaned,
                }
            )

            return original_request(
                session,
                method,
                url,
                *args,
                **kwargs,
            )

        raise AssertionError(
            "D9-D6 blocked HTTP method: "
            + method_upper
        )

    requests.sessions.Session.request = guarded_request

    protected_paths = [
        PRODUCTION,
        PREPATCH_BACKUP,
        C4F_STATE_D9_BACKUP,
        STAGE4_SUMS,
        D9_EVIDENCE,
        D9_JOURNAL,
        D9_D3_V2_EVIDENCE,
        D9_D4_V2_EVIDENCE,
        D9_D5_EVIDENCE,
    ]

    protected_before = {
        str(path): path.read_bytes()
        for path in protected_paths
    }

    state_before_bytes = C4F_STATE.read_bytes()

    journal: dict[str, Any] = {
        "phase": "P1-07C4F-D9-D6",
        "run_id": run_id,
        "status": "INITIALIZING",
        "history": [],
        "secrets": {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        },
    }

    def journal_append(
        phase: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        nonlocal journal_written

        row = {
            "at_utc": datetime.now(
                timezone.utc
            ).isoformat(),
            "phase": phase,
        }

        if details:
            row["details"] = details

        journal["history"].append(row)
        journal["status"] = phase

        atomic_write_json(
            JOURNAL,
            journal,
        )
        journal_written = True

    try:
        print()
        print(
            "1. OPERATOR ACK / FROZEN CHAIN / PRE-RUN SINGLE-USE GATES"
        )
        print("-" * 120)

        ack_checks = {
            name: os.environ.get(
                name,
                "",
            ).strip().upper()
            == expected
            for name, expected in ACKS.items()
        }

        for name, passed in ack_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(ack_checks.values()):
            raise RuntimeError(
                "All D9-D6 explicit operator acknowledgements are required"
            )

        if OUTPUT_DIR.exists():
            raise RuntimeError(
                "D9-D6 output/journal directory already exists; "
                "refusing single-use rerun"
            )

        if C4F_STATE_D9_D6_BACKUP.exists():
            raise RuntimeError(
                "D9-D6 state backup already exists; refusing rerun"
            )

        frozen = {}
        frozen_green = True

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
                "Frozen D9-D6 predecessor chain changed"
            )

        gates = semantic_gate()

        for name, passed in gates.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(gates.values()):
            raise RuntimeError(
                "D9-D6 semantic predecessor chain failed"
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
                "Certified PublicationControlPlane method hash changed"
            )

        evidence["operator_acknowledgements"] = {
            name: passed
            for name, passed in ack_checks.items()
        }
        evidence["frozen_hashes"] = frozen
        evidence["semantic_gate"] = gates
        evidence["control_plane_method_sha256"] = cp_hash
        evidence["checks"][
            "operator_and_frozen_chain_green"
        ] = True

        print()
        print(
            "2. REAL CHECKPOINT / CURRENT DESIRED TITLE CONTRACT"
        )
        print("-" * 120)

        confluencer = importlib.import_module(
            "modules.confluencer"
        )
        publish_regulation = (
            confluencer.publish_regulation
        )
        control_cls = (
            confluencer.PublicationControlPlane
        )
        visible_title_fn = (
            confluencer._confluence_visible_title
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
            if isinstance(row, dict)
            and row.get("status") == "SUCCESS"
        }
        exhausted_rows = {
            key: row
            for key, row in operations.items()
            if isinstance(row, dict)
            and row.get("status") == "EXHAUSTED"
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
            == EXPECTED_SUCCESS_PAGE_IDS
            and set(exhausted_rows)
            == EXPECTED_EXHAUSTED_KEYS
        )

        print(
            "operations:",
            len(operations),
        )
        print(
            "SUCCESS:",
            len(success_rows),
        )
        print(
            "EXHAUSTED:",
            len(exhausted_rows),
        )
        print(
            "state exact shape:",
            "PASS"
            if state_shape_green
            else "FAIL",
        )

        if not state_shape_green:
            raise RuntimeError(
                "Real checkpoint shape is no longer exact pre-D9-D6"
            )

        desired_title_by_key = {
            key: visible_title_fn(
                str(
                    row.get("title")
                    or ""
                ),
                REG_ID,
            )
            for key, row in operations.items()
        }

        desired_lengths = {
            key: len(title)
            for key, title in desired_title_by_key.items()
        }

        article_desired = {
            desired_title_by_key[key]
            for key in EXPECTED_EXHAUSTED_KEYS
        }

        title_checks = {
            "four_distinct_titles":
                len(
                    set(
                        desired_title_by_key.values()
                    )
                )
                == 4,
            "all_255_or_less":
                all(
                    length <= 255
                    for length in desired_lengths.values()
                ),
            "max_exact_255":
                max(
                    desired_lengths.values()
                )
                == 255,
            "exactly_one_255":
                sum(
                    1
                    for length in desired_lengths.values()
                    if length == 255
                )
                == 1,
            "all_full_reg_id_suffix":
                all(
                    title.endswith(
                        " — " + REG_ID
                    )
                    for title in desired_title_by_key.values()
                ),
            "all_crlf_free":
                all(
                    "\r" not in title
                    and "\n" not in title
                    for title in desired_title_by_key.values()
                ),
            "article_titles_exact":
                article_desired
                == EXPECTED_ARTICLE_TITLES,
        }

        for name, passed in title_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(title_checks.values()):
            raise RuntimeError(
                "Current <=255 desired title contract changed"
            )

        structural_key_by_page_id = {
            str(row.get("page_id")): key
            for key, row in success_rows.items()
        }

        if set(
            structural_key_by_page_id
        ) != EXPECTED_SUCCESS_PAGE_IDS:
            raise RuntimeError(
                "Could not map structural SUCCESS operation keys by page ID"
            )

        evidence["desired_titles"] = (
            desired_title_by_key
        )
        evidence["desired_title_lengths"] = (
            desired_lengths
        )
        evidence["checks"][
            "real_checkpoint_and_title_contract_green"
        ] = True

        print()
        print(
            "3. ENVIRONMENT / AUTHENTICATION / GET-ONLY PREWRITE PREFLIGHT"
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
                env["url"]
                == TARGET_URL,
            "space_key_exact":
                env["space_key"]
                == TARGET_SPACE_KEY,
            "user_exact":
                env["user"]
                == TARGET_USER,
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

        if not all(env_checks.values()):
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
                "Content-Type": "application/json",
            }
        )

        current_user = request_get(
            session,
            env["url"]
            + "/rest/api/user/current",
        )

        if current_user["status_code"] != 200:
            raise RuntimeError(
                "Authentication is not GREEN"
            )

        print(
            "current user HTTP:",
            current_user["status_code"],
        )

        pre_remote = {}

        for page_id in [
            REGULATION_PAGE_ID,
            CHAPTER_PAGE_ID,
        ]:
            operation_key = structural_key_by_page_id[
                page_id
            ]
            row = success_rows[
                operation_key
            ]

            response = request_get(
                session,
                env["url"]
                + "/api/v2/pages/"
                + page_id,
            )
            page = v2_page_summary(
                response.get("json")
            )

            old_title = (
                str(
                    row.get("title")
                    or ""
                )
                .replace("\r\n", " ")
                .replace("\r", " ")
                .replace("\n", " ")
            )

            checks = {
                "http_200":
                    response["status_code"]
                    == 200,
                "id_exact":
                    (
                        page is not None
                        and page["id"]
                        == page_id
                    ),
                "status_current":
                    (
                        page is not None
                        and page["status"]
                        == "current"
                    ),
                "space_exact":
                    (
                        page is not None
                        and page["space_id"]
                        == TARGET_SPACE_ID
                    ),
                "parent_exact":
                    (
                        page is not None
                        and page["parent_id"]
                        == EXPECTED_PARENT_BY_STRUCTURAL_PAGE_ID[
                            page_id
                        ]
                    ),
                "old_title_exact":
                    (
                        page is not None
                        and page["title"]
                        == old_title
                    ),
                "not_already_desired":
                    (
                        page is not None
                        and page["title"]
                        != desired_title_by_key[
                            operation_key
                        ]
                    ),
            }

            row_green = all(
                checks.values()
            )

            pre_remote[
                page_id
            ] = {
                "operation_key":
                    operation_key,
                "remote":
                    page,
                "old_title":
                    old_title,
                "desired_title":
                    desired_title_by_key[
                        operation_key
                    ],
                "checks":
                    checks,
            }

            print(
                page_id,
                "PREWRITE",
                "PASS"
                if row_green
                else "FAIL",
            )

            if not row_green:
                raise RuntimeError(
                    "Structural page prewrite readback failed: "
                    + page_id
                )

        title_preflight = {}

        for operation_key, desired_title in (
            desired_title_by_key.items()
        ):
            availability = title_exact_search(
                session,
                env["url"],
                desired_title,
            )

            free = (
                availability["http_status"]
                == 200
                and availability["exact"]
                == []
            )

            title_preflight[
                operation_key
            ] = {
                "title":
                    desired_title,
                "length":
                    len(desired_title),
                "availability":
                    availability,
                "free":
                    free,
            }

            print(
                len(desired_title),
                repr(desired_title),
                "FREE"
                if free
                else "NOT FREE",
            )

            if not free:
                raise RuntimeError(
                    "Desired title is no longer free before D9-D6 write: "
                    + repr(desired_title)
                )

        if write_rows != []:
            raise RuntimeError(
                "Unexpected write occurred during prewrite phase"
            )

        evidence["environment"] = {
            "url": env["url"],
            "space_key": env["space_key"],
            "space_id": TARGET_SPACE_ID,
            "user": env["user"],
            "token_present": True,
            "token_recorded": False,
        }
        evidence["prewrite_structural_readback"] = (
            pre_remote
        )
        evidence["prewrite_title_availability"] = (
            title_preflight
        )
        evidence["checks"][
            "real_prewrite_getonly_preflight_green"
        ] = True

        print()
        print(
            "4. PRE-WRITE STATE BACKUP / RECOVERY JOURNAL"
        )
        print("-" * 120)

        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=False,
        )

        shutil.copyfile(
            C4F_STATE,
            C4F_STATE_D9_D6_BACKUP,
        )
        state_backup_written = True

        backup_sha = digest(
            C4F_STATE_D9_D6_BACKUP
        )

        if (
            backup_sha
            != EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
        ):
            raise RuntimeError(
                "D9-D6 pre-recovery checkpoint backup hash mismatch"
            )

        journal["pre_recovery_state_sha256"] = (
            backup_sha
        )
        journal["production_sha256"] = (
            digest(PRODUCTION)
        )
        journal["desired_titles"] = (
            desired_title_by_key
        )
        journal["structural_page_ids"] = [
            REGULATION_PAGE_ID,
            CHAPTER_PAGE_ID,
        ]

        journal_append(
            "PREWRITE_BACKUP_GREEN",
            {
                "state_backup":
                    str(
                        C4F_STATE_D9_D6_BACKUP.relative_to(
                            ROOT
                        )
                    ),
                "state_backup_sha256":
                    backup_sha,
                "network_writes_so_far":
                    list(
                        write_rows
                    ),
            },
        )

        print(
            "state backup SHA256:",
            backup_sha,
        )
        print(
            "journal:",
            JOURNAL.relative_to(
                ROOT
            ),
        )

        print()
        print(
            "5. REAL TITLE-ONLY RENAME 1/2 — REGULATION"
        )
        print("-" * 120)

        regulation_key = (
            structural_key_by_page_id[
                REGULATION_PAGE_ID
            ]
        )
        regulation_title = (
            desired_title_by_key[
                regulation_key
            ]
        )

        journal_append(
            "REGULATION_TITLE_PUT_START",
            {
                "page_id":
                    REGULATION_PAGE_ID,
                "title_length":
                    len(
                        regulation_title
                    ),
                "title":
                    regulation_title,
            },
        )

        rename1 = request_put_json(
            session,
            env["url"]
            + "/api/v2/pages/"
            + REGULATION_PAGE_ID
            + "/title",
            {
                "status": "current",
                "title": regulation_title,
            },
        )

        rename1_page = v2_page_summary(
            rename1.get("json")
        )

        rename1_response_checks = {
            "http_200":
                rename1["status_code"]
                == 200,
            "id_exact":
                (
                    rename1_page is not None
                    and rename1_page["id"]
                    == REGULATION_PAGE_ID
                ),
            "title_exact":
                (
                    rename1_page is not None
                    and rename1_page["title"]
                    == regulation_title
                ),
            "space_exact":
                (
                    rename1_page is not None
                    and rename1_page["space_id"]
                    == TARGET_SPACE_ID
                ),
            "parent_exact":
                (
                    rename1_page is not None
                    and rename1_page["parent_id"]
                    == ROOT_PAGE_ID
                ),
            "status_current":
                (
                    rename1_page is not None
                    and rename1_page["status"]
                    == "current"
                ),
        }

        for name, passed in (
            rename1_response_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            rename1_response_checks.values()
        ):
            journal_append(
                "REGULATION_TITLE_PUT_RED",
                {
                    "http_status":
                        rename1["status_code"],
                    "page":
                        rename1_page,
                    "checks":
                        rename1_response_checks,
                },
            )
            raise RuntimeError(
                "Regulation title-only PUT failed"
            )

        rename1_read = request_get(
            session,
            env["url"]
            + "/api/v2/pages/"
            + REGULATION_PAGE_ID,
        )
        rename1_read_page = v2_page_summary(
            rename1_read.get("json")
        )

        rename1_read_checks = {
            "http_200":
                rename1_read["status_code"]
                == 200,
            "id_exact":
                (
                    rename1_read_page is not None
                    and rename1_read_page["id"]
                    == REGULATION_PAGE_ID
                ),
            "title_exact":
                (
                    rename1_read_page is not None
                    and rename1_read_page["title"]
                    == regulation_title
                ),
            "space_exact":
                (
                    rename1_read_page is not None
                    and rename1_read_page["space_id"]
                    == TARGET_SPACE_ID
                ),
            "parent_exact":
                (
                    rename1_read_page is not None
                    and rename1_read_page["parent_id"]
                    == ROOT_PAGE_ID
                ),
            "status_current":
                (
                    rename1_read_page is not None
                    and rename1_read_page["status"]
                    == "current"
                ),
        }

        if not all(
            rename1_read_checks.values()
        ):
            journal_append(
                "REGULATION_TITLE_READBACK_RED",
                {
                    "page":
                        rename1_read_page,
                    "checks":
                        rename1_read_checks,
                },
            )
            raise RuntimeError(
                "Regulation title readback failed after PUT"
            )

        journal_append(
            "REGULATION_TITLE_GREEN",
            {
                "page_id":
                    REGULATION_PAGE_ID,
                "title":
                    regulation_title,
                "response_checks":
                    rename1_response_checks,
                "readback_checks":
                    rename1_read_checks,
            },
        )

        print(
            "regulation title-only rename + readback: PASS"
        )

        print()
        print(
            "6. REAL TITLE-ONLY RENAME 2/2 — CHAPTER"
        )
        print("-" * 120)

        chapter_key = (
            structural_key_by_page_id[
                CHAPTER_PAGE_ID
            ]
        )
        chapter_title = (
            desired_title_by_key[
                chapter_key
            ]
        )

        journal_append(
            "CHAPTER_TITLE_PUT_START",
            {
                "page_id":
                    CHAPTER_PAGE_ID,
                "title_length":
                    len(
                        chapter_title
                    ),
                "title":
                    chapter_title,
            },
        )

        rename2 = request_put_json(
            session,
            env["url"]
            + "/api/v2/pages/"
            + CHAPTER_PAGE_ID
            + "/title",
            {
                "status": "current",
                "title": chapter_title,
            },
        )

        rename2_page = v2_page_summary(
            rename2.get("json")
        )

        rename2_response_checks = {
            "http_200":
                rename2["status_code"]
                == 200,
            "id_exact":
                (
                    rename2_page is not None
                    and rename2_page["id"]
                    == CHAPTER_PAGE_ID
                ),
            "title_exact":
                (
                    rename2_page is not None
                    and rename2_page["title"]
                    == chapter_title
                ),
            "space_exact":
                (
                    rename2_page is not None
                    and rename2_page["space_id"]
                    == TARGET_SPACE_ID
                ),
            "parent_exact":
                (
                    rename2_page is not None
                    and rename2_page["parent_id"]
                    == REGULATION_PAGE_ID
                ),
            "status_current":
                (
                    rename2_page is not None
                    and rename2_page["status"]
                    == "current"
                ),
        }

        for name, passed in (
            rename2_response_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            rename2_response_checks.values()
        ):
            journal_append(
                "CHAPTER_TITLE_PUT_RED",
                {
                    "http_status":
                        rename2["status_code"],
                    "page":
                        rename2_page,
                    "checks":
                        rename2_response_checks,
                },
            )
            raise RuntimeError(
                "Chapter title-only PUT failed"
            )

        rename2_read = request_get(
            session,
            env["url"]
            + "/api/v2/pages/"
            + CHAPTER_PAGE_ID,
        )
        rename2_read_page = v2_page_summary(
            rename2_read.get("json")
        )

        rename2_read_checks = {
            "http_200":
                rename2_read["status_code"]
                == 200,
            "id_exact":
                (
                    rename2_read_page is not None
                    and rename2_read_page["id"]
                    == CHAPTER_PAGE_ID
                ),
            "title_exact":
                (
                    rename2_read_page is not None
                    and rename2_read_page["title"]
                    == chapter_title
                ),
            "space_exact":
                (
                    rename2_read_page is not None
                    and rename2_read_page["space_id"]
                    == TARGET_SPACE_ID
                ),
            "parent_exact":
                (
                    rename2_read_page is not None
                    and rename2_read_page["parent_id"]
                    == REGULATION_PAGE_ID
                ),
            "status_current":
                (
                    rename2_read_page is not None
                    and rename2_read_page["status"]
                    == "current"
                ),
        }

        if not all(
            rename2_read_checks.values()
        ):
            journal_append(
                "CHAPTER_TITLE_READBACK_RED",
                {
                    "page":
                        rename2_read_page,
                    "checks":
                        rename2_read_checks,
                },
            )
            raise RuntimeError(
                "Chapter title readback failed after PUT"
            )

        journal_append(
            "CHAPTER_TITLE_GREEN",
            {
                "page_id":
                    CHAPTER_PAGE_ID,
                "title":
                    chapter_title,
                "response_checks":
                    rename2_response_checks,
                "readback_checks":
                    rename2_read_checks,
            },
        )

        print(
            "chapter title-only rename + readback: PASS"
        )

        evidence["structural_title_renames"] = {
            REGULATION_PAGE_ID: {
                "operation_key":
                    regulation_key,
                "desired_title":
                    regulation_title,
                "put_response_checks":
                    rename1_response_checks,
                "readback_checks":
                    rename1_read_checks,
            },
            CHAPTER_PAGE_ID: {
                "operation_key":
                    chapter_key,
                "desired_title":
                    chapter_title,
                "put_response_checks":
                    rename2_response_checks,
                "readback_checks":
                    rename2_read_checks,
            },
        }
        evidence["checks"][
            "exact_two_structural_title_renames_green"
        ] = True

        print()
        print(
            "7. EXPLICIT REAL CHECKPOINT MIGRATION"
        )
        print("-" * 120)

        if digest(
            C4F_STATE_D9_D6_BACKUP
        ) != EXPECTED_HASHES[
            "tests_manual/test_p1_07c4f/real_publication_state.json"
        ]:
            raise RuntimeError(
                "D9-D6 backup changed before checkpoint migration"
            )

        migrated = copy.deepcopy(
            real_state
        )

        for operation_key, row in (
            migrated.get("operations")
            or {}
        ).items():
            original = copy.deepcopy(
                row
            )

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
                    "Existing recovery_history is not a list for "
                    + operation_key
                )

            recovery_history.append(
                {
                    "phase":
                        "P1-07C4F-D9-D6-REAL",
                    "reason":
                        (
                            "guarded real recovery after independently "
                            "certified Confluence <=255 title fix"
                        ),
                    "previous": {
                        key: value
                        for key, value
                        in original.items()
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

            if (
                original.get("status")
                == "SUCCESS"
            ):
                row["status"] = "SUCCESS"
                row["attempts"] = (
                    original.get("attempts")
                )
                row["page_id"] = (
                    original.get("page_id")
                )
                row["action"] = (
                    original.get("action")
                )
                row["last_http_status"] = (
                    original.get(
                        "last_http_status"
                    )
                )
                row["last_error"] = (
                    original.get("last_error")
                )

            elif (
                original.get("status")
                == "EXHAUSTED"
            ):
                row["status"] = "FAILED"
                row["attempts"] = 0
                row["page_id"] = None
                row["action"] = None
                row["last_http_status"] = None
                row["last_error"] = (
                    "EXPLICIT_REARM_AFTER_D9_D4_CONFLUENCE_255_TITLE_FIX"
                )

            else:
                raise RuntimeError(
                    "Unexpected pre-recovery operation status: "
                    + operation_key
                    + " -> "
                    + repr(
                        original.get("status")
                    )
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
                len(migrated_ops)
                == 4,
            "operation_key_set_preserved":
                set(migrated_ops)
                == set(operations),
            "two_success":
                len(migrated_success)
                == 2,
            "two_failed_rearmed":
                len(migrated_failed)
                == 2,
            "failed_keys_exact":
                set(migrated_failed)
                == EXPECTED_EXHAUSTED_KEYS,
            "success_page_ids_preserved":
                {
                    str(
                        row.get("page_id")
                    )
                    for row in migrated_success.values()
                }
                == EXPECTED_SUCCESS_PAGE_IDS,
            "rearmed_attempts_zero":
                all(
                    row.get("attempts") == 0
                    for row in migrated_failed.values()
                ),
            "rearmed_page_ids_none":
                all(
                    row.get("page_id") is None
                    for row in migrated_failed.values()
                ),
            "all_titles_desired":
                all(
                    row.get("title")
                    == desired_title_by_key[key]
                    for key, row in migrated_ops.items()
                ),
            "all_recovery_history_present":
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

        for name, passed in (
            migration_checks.items()
        ):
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
                "Real checkpoint migration shape failed before write"
            )

        journal_append(
            "REAL_CHECKPOINT_MIGRATION_START",
            {
                "pre_state_sha256":
                    digest(C4F_STATE),
                "backup_sha256":
                    digest(
                        C4F_STATE_D9_D6_BACKUP
                    ),
                "migration_checks":
                    migration_checks,
            },
        )

        atomic_write_json(
            C4F_STATE,
            migrated,
        )
        checkpoint_migration_reached = True

        migrated_state_sha = digest(
            C4F_STATE
        )
        migrated_readback = load_json(
            C4F_STATE
        )

        if (
            migrated_readback
            != migrated
        ):
            raise RuntimeError(
                "Real checkpoint does not equal validated migrated payload"
            )

        journal_append(
            "REAL_CHECKPOINT_MIGRATION_GREEN",
            {
                "migrated_state_sha256":
                    migrated_state_sha,
            },
        )

        evidence["checkpoint_migration"] = {
            "checks":
                migration_checks,
            "migrated_state_sha256":
                migrated_state_sha,
        }
        evidence["checks"][
            "explicit_real_checkpoint_migration_green"
        ] = True

        print(
            "migrated real state SHA256:",
            migrated_state_sha,
        )

        print()
        print(
            "8. REAL TWO-ARTICLE RESUME THROUGH CURRENT PRODUCTION CONTROL PLANE"
        )
        print("-" * 120)

        delegate = RealV2CreateOnlyArticleDelegate(
            session=session,
            base_url=env["url"],
            expected_titles=EXPECTED_ARTICLE_TITLES,
            expected_parent_id=CHAPTER_PAGE_ID,
            space_id=TARGET_SPACE_ID,
            journal_append=journal_append,
        )
        bypass = BypassSentinel()

        cp = control_cls(
            client=delegate,
            state_path=C4F_STATE,
            max_pages=2,
            max_retries=2,
            dry_run=False,
            sleep_fn=lambda seconds: None,
        )

        journal_append(
            "ARTICLE_RESUME_START",
            {
                "expected_titles":
                    sorted(
                        EXPECTED_ARTICLE_TITLES
                    ),
                "expected_parent_id":
                    CHAPTER_PAGE_ID,
                "max_pages":
                    2,
                "max_retries":
                    2,
            },
        )

        article_resume_reached = True

        result = publish_regulation(
            reg_id=REG_ID,
            json_chunked_path=C4F_SUBSET,
            client=bypass,
            root_page_id=ROOT_PAGE_ID,
            control_plane=cp,
        )

        final_state_bytes = (
            C4F_STATE.read_bytes()
        )
        final_state = load_json(
            C4F_STATE
        )
        final_ops = (
            final_state.get("operations")
            or {}
        )

        delegate_titles = {
            row["title"]
            for row in delegate.calls
        }
        delegate_page_ids = {
            row["page_id"]
            for row in delegate.calls
        }

        article_resume_checks = {
            "result_all_four_created_semantics":
                result
                == {
                    "created": 4,
                    "updated": 0,
                    "failed": 0,
                },
            "delegate_exact_two_calls":
                len(delegate.calls)
                == 2,
            "delegate_titles_exact":
                delegate_titles
                == EXPECTED_ARTICLE_TITLES,
            "delegate_parents_exact":
                all(
                    row["parent_id"]
                    == CHAPTER_PAGE_ID
                    for row in delegate.calls
                ),
            "delegate_page_ids_two_distinct":
                len(delegate_page_ids)
                == 2,
            "bypass_zero":
                bypass.calls
                == [],
            "final_four_success":
                (
                    len(final_ops)
                    == 4
                    and all(
                        row.get("status")
                        == "SUCCESS"
                        for row in final_ops.values()
                    )
                ),
            "structural_success_ids_preserved":
                {
                    str(
                        final_ops[key].get(
                            "page_id"
                        )
                    )
                    for key in migrated_success
                }
                == EXPECTED_SUCCESS_PAGE_IDS,
            "article_page_ids_match_delegate":
                {
                    str(
                        final_ops[key].get(
                            "page_id"
                        )
                    )
                    for key in EXPECTED_EXHAUSTED_KEYS
                }
                == delegate_page_ids,
            "all_manifest_titles_desired":
                all(
                    final_ops[key].get("title")
                    == desired_title_by_key[key]
                    for key in final_ops
                ),
            "recovery_history_preserved":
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
                    for row in final_ops.values()
                ),
        }

        for name, passed in (
            article_resume_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            article_resume_checks.values()
        ):
            journal_append(
                "ARTICLE_RESUME_RED",
                {
                    "result":
                        result,
                    "delegate_calls":
                        delegate.calls,
                    "checks":
                        article_resume_checks,
                    "state_sha256":
                        digest(C4F_STATE),
                },
            )
            raise RuntimeError(
                "Real two-Article resume failed guarded checks"
            )

        journal_append(
            "ARTICLE_RESUME_GREEN",
            {
                "result":
                    result,
                "delegate_calls":
                    delegate.calls,
                "final_state_sha256":
                    digest(C4F_STATE),
                "checks":
                    article_resume_checks,
            },
        )

        evidence["article_resume"] = {
            "result":
                result,
            "delegate_calls":
                delegate.calls,
            "checks":
                article_resume_checks,
            "state_sha256":
                digest(C4F_STATE),
        }
        evidence["checks"][
            "real_two_article_resume_green"
        ] = True

        print()
        print(
            "9. INDEPENDENT REAL READBACK OF ALL FOUR RECOVERED PAGES"
        )
        print("-" * 120)

        expected_page_by_key = {
            key: str(
                final_ops[key].get("page_id")
            )
            for key in final_ops
        }

        expected_parent_by_key = {}

        for key in final_ops:
            if key == regulation_key:
                expected_parent_by_key[key] = (
                    ROOT_PAGE_ID
                )
            elif key == chapter_key:
                expected_parent_by_key[key] = (
                    REGULATION_PAGE_ID
                )
            elif key in EXPECTED_EXHAUSTED_KEYS:
                expected_parent_by_key[key] = (
                    CHAPTER_PAGE_ID
                )
            else:
                raise RuntimeError(
                    "Unexpected final operation key: "
                    + key
                )

        final_readback = {}
        final_readback_green = True

        for key in final_ops:
            page_id = expected_page_by_key[
                key
            ]
            expected_title = (
                desired_title_by_key[
                    key
                ]
            )
            expected_parent = (
                expected_parent_by_key[
                    key
                ]
            )

            response = request_get(
                session,
                env["url"]
                + "/api/v2/pages/"
                + page_id,
                params={
                    "body-format":
                        "storage",
                },
            )

            page = v2_page_summary(
                response.get("json")
            )

            checks = {
                "http_200":
                    response["status_code"]
                    == 200,
                "id_exact":
                    (
                        page is not None
                        and page["id"]
                        == page_id
                    ),
                "title_exact":
                    (
                        page is not None
                        and page["title"]
                        == expected_title
                    ),
                "space_exact":
                    (
                        page is not None
                        and page["space_id"]
                        == TARGET_SPACE_ID
                    ),
                "parent_exact":
                    (
                        page is not None
                        and page["parent_id"]
                        == expected_parent
                    ),
                "status_current":
                    (
                        page is not None
                        and page["status"]
                        == "current"
                    ),
            }

            if key in EXPECTED_EXHAUSTED_KEYS:
                checks["article_storage_body_present"] = (
                    page is not None
                    and isinstance(
                        page.get(
                            "storage_value"
                        ),
                        str,
                    )
                    and bool(
                        page.get(
                            "storage_value"
                        )
                    )
                )

            row_green = all(
                checks.values()
            )

            final_readback_green = (
                final_readback_green
                and row_green
            )

            final_readback[
                key
            ] = {
                "page_id":
                    page_id,
                "expected_title":
                    expected_title,
                "expected_parent_id":
                    expected_parent,
                "remote":
                    page,
                "checks":
                    checks,
            }

            print(
                key,
                "->",
                page_id,
                "PASS"
                if row_green
                else "FAIL",
            )

        all_page_ids = set(
            expected_page_by_key.values()
        )

        if len(all_page_ids) != 4:
            final_readback_green = False
            print(
                "four distinct page IDs: FAIL"
            )
        else:
            print(
                "four distinct page IDs: PASS"
            )

        title_bijection = {}
        title_bijection_green = True

        for key, expected_title in (
            desired_title_by_key.items()
        ):
            search = title_exact_search(
                session,
                env["url"],
                expected_title,
            )

            expected_id = (
                expected_page_by_key[
                    key
                ]
            )

            exact_ids = {
                row["id"]
                for row in search["exact"]
            }

            passed = (
                search["http_status"]
                == 200
                and exact_ids
                == {
                    expected_id
                }
                and len(
                    search["exact"]
                )
                == 1
            )

            title_bijection_green = (
                title_bijection_green
                and passed
            )

            title_bijection[
                key
            ] = {
                "title":
                    expected_title,
                "expected_page_id":
                    expected_id,
                "search":
                    search,
                "pass":
                    passed,
            }

            print(
                "title bijection",
                expected_id,
                "PASS"
                if passed
                else "FAIL",
            )

        if not (
            final_readback_green
            and title_bijection_green
            and len(all_page_ids)
            == 4
        ):
            journal_append(
                "FINAL_REAL_READBACK_RED",
                {
                    "readback":
                        final_readback,
                    "title_bijection":
                        title_bijection,
                },
            )
            raise RuntimeError(
                "Final real 4-page readback/bijection failed"
            )

        journal_append(
            "FINAL_REAL_READBACK_GREEN",
            {
                "page_ids":
                    sorted(
                        all_page_ids
                    ),
                "title_bijection":
                    title_bijection,
            },
        )

        evidence["final_real_readback"] = (
            final_readback
        )
        evidence["final_title_bijection"] = (
            title_bijection
        )
        evidence["checks"][
            "final_four_page_real_readback_green"
        ] = True
        evidence["checks"][
            "final_four_title_space_bijection_green"
        ] = True

        print()
        print(
            "10. REAL FINAL CHECKPOINT RESTART — ZERO REPLAY"
        )
        print("-" * 120)

        before_restart_bytes = (
            C4F_STATE.read_bytes()
        )

        restart_delegate = (
            RestartMustNotDelegate()
        )
        restart_bypass = (
            BypassSentinel()
        )

        restart_cp = control_cls(
            client=restart_delegate,
            state_path=C4F_STATE,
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

        after_restart_bytes = (
            C4F_STATE.read_bytes()
        )

        restart_checks = {
            "restart_result_exact":
                restart_result
                == result,
            "restart_delegate_zero":
                restart_delegate.calls
                == [],
            "restart_bypass_zero":
                restart_bypass.calls
                == [],
            "restart_state_byte_identical":
                after_restart_bytes
                == before_restart_bytes,
        }

        for name, passed in (
            restart_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            restart_checks.values()
        ):
            journal_append(
                "FINAL_RESTART_RED",
                {
                    "restart_result":
                        restart_result,
                    "checks":
                        restart_checks,
                },
            )
            raise RuntimeError(
                "Real recovered checkpoint restart is not idempotent"
            )

        journal_append(
            "FINAL_RESTART_GREEN",
            {
                "restart_result":
                    restart_result,
                "state_sha256":
                    digest(C4F_STATE),
                "checks":
                    restart_checks,
            },
        )

        evidence["restart"] = {
            "result":
                restart_result,
            "checks":
                restart_checks,
            "state_sha256":
                digest(C4F_STATE),
        }
        evidence["checks"][
            "real_final_restart_zero_replay_green"
        ] = True

        print()
        print(
            "11. FINAL MUTATION BUDGET / IMMUTABILITY SEAL"
        )
        print("-" * 120)

        put_rows = [
            row
            for row in write_rows
            if row["method"] == "PUT"
        ]
        post_rows = [
            row
            for row in write_rows
            if row["method"] == "POST"
        ]

        final_checks = {
            "exact_two_title_puts":
                (
                    len(put_rows)
                    == 2
                    and {
                        row["url"]
                        for row in put_rows
                    }
                    == allowed_title_put_urls
                ),
            "exact_two_page_posts":
                (
                    len(post_rows)
                    == 2
                    and all(
                        row["url"]
                        == allowed_post_url
                        for row in post_rows
                    )
                ),
            "zero_delete":
                not any(
                    row["method"]
                    == "DELETE"
                    for row in network_rows
                ),
            "zero_patch":
                not any(
                    row["method"]
                    == "PATCH"
                    for row in network_rows
                ),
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
            "historical_d9_backup_byte_identical":
                C4F_STATE_D9_BACKUP.read_bytes()
                == protected_before[
                    str(C4F_STATE_D9_BACKUP)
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
            "d9_d3_v2_evidence_byte_identical":
                D9_D3_V2_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_D3_V2_EVIDENCE)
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
            "d9_d6_backup_exact_original":
                digest(
                    C4F_STATE_D9_D6_BACKUP
                )
                == EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ],
            "final_state_changed_from_original":
                C4F_STATE.read_bytes()
                != state_before_bytes,
            "final_state_four_success":
                (
                    len(
                        load_json(
                            C4F_STATE
                        ).get(
                            "operations"
                        )
                        or {}
                    )
                    == 4
                    and all(
                        row.get("status")
                        == "SUCCESS"
                        for row in (
                            load_json(
                                C4F_STATE
                            ).get(
                                "operations"
                            )
                            or {}
                        ).values()
                    )
                ),
        }

        for name, passed in (
            final_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            final_checks.values()
        ):
            journal_append(
                "FINAL_SEAL_RED",
                {
                    "checks":
                        final_checks,
                    "network_writes":
                        write_rows,
                    "final_state_sha256":
                        digest(C4F_STATE),
                },
            )
            raise RuntimeError(
                "D9-D6 final mutation/immutability seal failed"
            )

        evidence["mutation_budget"] = {
            "writes":
                write_rows,
            "put_count":
                len(put_rows),
            "post_count":
                len(post_rows),
        }
        evidence["immutability"] = (
            final_checks
        )
        evidence["checks"][
            "final_mutation_budget_and_immutability_green"
        ] = True

        all_green = all(
            value is True
            for value in evidence["checks"].values()
        )

        if not all_green:
            raise RuntimeError(
                "At least one D9-D6 final evidence check is not GREEN"
            )

        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "GUARDED_REAL_POST_D9_D5_CONFLUENCE_RECOVERY_GREEN"
        )
        evidence["decision"] = (
            "The historical partial C4F publication has been explicitly "
            "recovered without rollback: the two existing structural pages "
            "were title-only renamed using Confluence REST v2, the historical "
            "checkpoint was migrated with preserved recovery history, exactly "
            "two Article pages were created under the existing chapter through "
            "the certified PublicationControlPlane, all four desired titles "
            "were read back as a one-to-one page mapping, and a max_pages=0 "
            "restart replayed nothing. Historical D9 remains immutable."
        )

        journal_append(
            "D9_D6_GREEN_COMPLETE",
            {
                "classification":
                    evidence[
                        "classification"
                    ],
                "final_state_sha256":
                    digest(C4F_STATE),
                "network_writes":
                    write_rows,
            },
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
            "GUARDED_REAL_POST_D9_D5_CONFLUENCE_RECOVERY_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D9-D6 RED:",
            evidence["error"],
        )
        print(
            "State backup written:",
            state_backup_written,
        )
        print(
            "Journal written:",
            journal_written,
        )
        print(
            "Remote write reached:",
            remote_write_reached,
        )
        print(
            "Checkpoint migration reached:",
            checkpoint_migration_reached,
        )
        print(
            "Article resume reached:",
            article_resume_reached,
        )

        if journal_written:
            try:
                journal_append(
                    "D9_D6_RED_PRESERVED",
                    {
                        "error":
                            evidence["error"],
                        "remote_write_reached":
                            remote_write_reached,
                        "checkpoint_migration_reached":
                            checkpoint_migration_reached,
                        "article_resume_reached":
                            article_resume_reached,
                        "current_state_sha256":
                            (
                                digest(C4F_STATE)
                                if C4F_STATE.is_file()
                                else None
                            ),
                        "network_writes":
                            write_rows,
                    },
                )
            except Exception as journal_exc:
                print(
                    "WARNING: failed to append RED journal row:",
                    repr(journal_exc),
                )

        if remote_write_reached or checkpoint_migration_reached:
            print(
                "IMPORTANT: preserve current remote/state/backup/journal/evidence "
                "exactly. DO NOT rerun D9-D6 and DO NOT rollback automatically."
            )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence["state_backup_written"] = (
            state_backup_written
        )
        evidence["journal_written"] = (
            journal_written
        )
        evidence["remote_write_reached"] = (
            remote_write_reached
        )
        evidence["checkpoint_migration_reached"] = (
            checkpoint_migration_reached
        )
        evidence["article_resume_reached"] = (
            article_resume_reached
        )
        evidence["network_requests"] = (
            network_rows
        )
        evidence["network_writes"] = (
            write_rows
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
            digest(
                C4F_STATE_D9_D6_BACKUP
            )
            if C4F_STATE_D9_D6_BACKUP.is_file()
            else None
        )
        evidence["stage4_sums_sha256_final"] = (
            digest(STAGE4_SUMS)
            if STAGE4_SUMS.is_file()
            else None
        )
        evidence["d9_d6_journal_sha256_final"] = (
            digest(JOURNAL)
            if JOURNAL.is_file()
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
                + "_guarded_real_post_d9_d5_confluence_recovery.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite D9-D6 evidence"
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
            digest(
                evidence_path
            ),
        )
        print(
            "Journal:",
            (
                str(
                    JOURNAL.relative_to(
                        ROOT
                    )
                )
                if JOURNAL.exists()
                else None
            ),
        )
        print(
            "Journal SHA256:",
            evidence[
                "d9_d6_journal_sha256_final"
            ],
        )
        print(
            "Network writes:",
            write_rows,
        )
        print(
            "Production SHA256:",
            evidence[
                "production_sha256_final"
            ],
        )
        print(
            "C4F state SHA256:",
            evidence[
                "c4f_state_sha256_final"
            ],
        )
        print(
            "D9-D6 state backup SHA256:",
            evidence[
                "d9_d6_backup_sha256_final"
            ],
        )
        print(
            "Stage4 sums SHA256:",
            evidence[
                "stage4_sums_sha256_final"
            ],
        )

    return (
        0
        if evidence["status"] == "GREEN"
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
