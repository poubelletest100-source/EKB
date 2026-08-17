"""
P1-07C4F-D9-D6-V2 — GUARDED REAL CONTINUATION AFTER CONFIRMED FIRST PUT

REAL-WRITE HARNESS.

Historical D9-D6 MUST NOT be rerun.

Frozen live state proven by D9-D6-D1:
- page 3047427:
    desired 255-char regulation title already live
    parentId = 2981890
    version = 2
- page 3080230:
    still old Chapter title
    parentId = 3047427
- desired Chapter title is free
- both desired Article titles are free
- real checkpoint is still the original partial 2 SUCCESS / 2 EXHAUSTED state
- no checkpoint migration has occurred yet

D9-D6-D1 classification:
    REAL_D9_D6_FIRST_PUT_SUCCESS_HARNESS_RESPONSE_PARENT_RED_CONFIRMED

D9-D6-D1 evidence:
    tests_manual/test_p1_07c4f_d9_d6_d1/runs/
    20260817T163938.618005Z_real_getonly_first_put_response_parent_anatomy.json
SHA256:
    8b5506ac2240b0670ad3941d1a02b7053663275cb79db8c0c1cdec26c85a4367

Current production:
    modules/confluencer.py
SHA256:
    499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821

Allowed REAL continuation mutations
-----------------------------------
Exactly:
    1 PUT
        /wiki/api/v2/pages/3080230/title
    2 POST
        /wiki/api/v2/pages
        (Article 69a, Article 69-a)

Explicitly forbidden:
    PUT /wiki/api/v2/pages/3047427/title
    any other PUT
    any other POST
    PATCH
    DELETE

Response-oracle rule
--------------------
The title-only PUT response is NOT trusted for hierarchy because the first real
D9-D6 PUT returned parentId=None while an independent GET proved the actual
parent remained correct.

Therefore:
- PUT response validates HTTP/id/title/space/status only;
- independent GET immediately after PUT is the hierarchy oracle.

The same conservative pattern is used for Article POST:
- POST response validates HTTP/id/title/space/status;
- independent GET by returned page ID validates parent/status/title/space and
  body presence.

Mutation sequence
-----------------
0. Freeze all predecessor hashes and explicit operator acknowledgements.
1. GET-only mixed-state preflight:
   - 3047427 already desired and parent 2981890;
   - 3080230 still old and parent 3047427;
   - desired regulation title bijects 3047427;
   - desired Chapter + 2 Article titles free.
2. Create a NEW continuation-state backup and immutable continuation journal.
3. PUT ONLY 3080230/title; independent GET certifies parent=3047427.
4. Atomically migrate REAL checkpoint:
   - preserve operation keys;
   - preserve structural page IDs 3047427/3080230;
   - update all manifest titles to CURRENT desired titles;
   - append recovery_history;
   - re-arm exactly 2 EXHAUSTED Article rows to FAILED attempts=0.
5. Run CURRENT publish_regulation() + PublicationControlPlane with max_pages=2.
   Delegate is REST-v2 CREATE-ONLY, exact 2 Article titles, parent=3080230.
6. Independent GET readback all 4 pages and exact space-wide title bijection.
7. Restart same final real checkpoint with max_pages=0:
   zero delegate calls, byte-identical checkpoint.
8. Seal exact mutation budget and immutability.

Failure semantics
-----------------
NO rollback.
NO deletion.
NO state reset.
If any write is reached and the harness becomes RED:
    preserve current remote/checkpoint/backup/journal/evidence exactly;
    DO NOT rerun this harness;
    diagnose via a new distinct harness.

Expected GREEN classification:
    GUARDED_REAL_D9_D6_CONTINUATION_RECOVERY_GREEN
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
CONTINUATION_BACKUP = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json.p1_07c4f_d9_d6_v2_pre_continuation.bak"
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

D9_D6_D1_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6_d1_real_getonly_first_put_response_parent_anatomy.py"
)
D9_D6_D1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6_d1"
    / "runs"
    / "20260817T163938.618005Z_real_getonly_first_put_response_parent_anatomy.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6_v2"
)
RUNS_DIR = OUTPUT_DIR / "runs"
JOURNAL = OUTPUT_DIR / "real_continuation_journal.json"


EXPECTED_ORIGINAL_STATE_SHA256 = (
    "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    "modules/confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak":
        "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        EXPECTED_ORIGINAL_STATE_SHA256,
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_pre_recovery.bak":
        EXPECTED_ORIGINAL_STATE_SHA256,
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_d6_pre_recovery.bak":
        EXPECTED_ORIGINAL_STATE_SHA256,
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
    "tests_manual/test_p1_07c4f_d9_d6_d1_real_getonly_first_put_response_parent_anatomy.py":
        "99d37ff508e9df920e5ba138a317b96bf97ca56055adbad9e1b4b03c48c1382d",
    "tests_manual/test_p1_07c4f_d9_d6_d1/runs/20260817T163938.618005Z_real_getonly_first_put_response_parent_anatomy.json":
        "8b5506ac2240b0670ad3941d1a02b7053663275cb79db8c0c1cdec26c85a4367",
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

ACKS = {
    "EKB_C4F_D9_D6_V2_CONTINUATION_ACK": "YES",
    "EKB_C4F_D9_D6_V2_STATE_MIGRATION_ACK": "YES",
    "EKB_C4F_D9_D6_V2_CHAPTER_RENAME_ACK": "YES",
    "EKB_C4F_D9_D6_V2_TWO_ARTICLE_CREATE_ACK": "YES",
    "EKB_C4F_D9_D6_V2_FRESH_TOKEN_ACK": "YES",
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

    segment = ast.get_source_segment(source, method)

    if segment is None:
        raise RuntimeError(
            "Could not recover control-plane method source"
        )

    return text_digest(segment)


def semantic_gate() -> dict[str, bool]:
    d9d6 = load_json(D9_D6_EVIDENCE)
    d1 = load_json(D9_D6_D1_EVIDENCE)

    return {
        "historical_D9_D6_RED_preserved": (
            d9d6.get("status") == "RED"
            and d9d6.get("classification")
            == "GUARDED_REAL_POST_D9_D5_CONFLUENCE_RECOVERY_RED"
            and d9d6.get("network_writes")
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
            and d9d6.get("checkpoint_migration_reached")
            is False
            and d9d6.get("article_resume_reached")
            is False
            and d9d6.get("c4f_state_sha256_final")
            == EXPECTED_ORIGINAL_STATE_SHA256
        ),
        "D9_D6_D1_GETONLY_GREEN": (
            d1.get("status") == "GREEN"
            and d1.get("classification")
            == "REAL_D9_D6_FIRST_PUT_SUCCESS_HARNESS_RESPONSE_PARENT_RED_CONFIRMED"
            and d1.get("network_write_attempts") == []
            and d1.get("c4f_state_sha256_final")
            == EXPECTED_ORIGINAL_STATE_SHA256
        ),
        "D9_D6_D1_live_regulation_correct": (
            (
                d1.get(
                    "live_regulation_after_first_put"
                )
                or {}
            ).get("checks", {}).get(
                "live_parent_exact_root"
            )
            is True
            and (
                d1.get(
                    "live_regulation_after_first_put"
                )
                or {}
            ).get("checks", {}).get(
                "live_title_is_desired_255"
            )
            is True
        ),
        "D9_D6_D1_safe_continuation_green": (
            (
                d1.get("checks")
                or {}
            ).get("safe_continuation_plan_green")
            is True
            and (
                d1.get("checks")
                or {}
            ).get(
                "temp_continuation_migration_resume_green"
            )
            is True
            and (
                d1.get("checks")
                or {}
            ).get(
                "temp_continuation_restart_zero_replay_green"
            )
            is True
        ),
    }


class RealV2CreateOnlyArticleDelegate:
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
                "V2 continuation refused unexpected Article title: "
                + repr(title)
            )

        if parent_id != self.expected_parent_id:
            raise RuntimeError(
                "V2 continuation refused unexpected Article parent: "
                + repr(parent_id)
            )

        if any(
            row["title"] == title
            for row in self.calls
        ):
            raise RuntimeError(
                "V2 continuation refused duplicate Article create: "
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
                "Article title not free immediately before POST: "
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

        # Do NOT trust parentId in the immediate POST response as a hierarchy
        # oracle. The independent GET below is authoritative.
        response_checks = {
            "http_200": (
                response["status_code"] == 200
            ),
            "page_present": (
                page is not None
            ),
            "id_nonempty": (
                page is not None
                and bool(page["id"])
            ),
            "title_exact": (
                page is not None
                and page["title"] == title
            ),
            "space_exact": (
                page is not None
                and page["space_id"] == self.space_id
            ),
            "status_current": (
                page is not None
                and page["status"] == "current"
            ),
        }

        if not all(response_checks.values()):
            self.journal_append(
                "ARTICLE_POST_RESPONSE_RED",
                {
                    "title": title,
                    "http_status": response["status_code"],
                    "page": page,
                    "checks": response_checks,
                },
            )
            raise RuntimeError(
                "Article POST response failed guarded checks for "
                + repr(title)
            )

        page_id = page["id"]

        if (
            page_id in {
                REGULATION_PAGE_ID,
                CHAPTER_PAGE_ID,
            }
            or page_id in self.created_page_ids
        ):
            raise RuntimeError(
                "Article POST returned invalid/reused page ID: "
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
            "http_200": (
                readback["status_code"] == 200
            ),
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
                and read_page["parent_id"]
                == self.expected_parent_id
            ),
            "status_current": (
                read_page is not None
                and read_page["status"] == "current"
            ),
            "storage_body_present": (
                read_page is not None
                and isinstance(
                    read_page.get("storage_value"),
                    str,
                )
                and bool(
                    read_page.get("storage_value")
                )
            ),
        }

        if not all(read_checks.values()):
            self.journal_append(
                "ARTICLE_POST_READBACK_RED",
                {
                    "page_id": page_id,
                    "title": title,
                    "response_parent_id": (
                        None
                        if page is None
                        else page["parent_id"]
                    ),
                    "readback": read_page,
                    "checks": read_checks,
                },
            )
            raise RuntimeError(
                "Article POST independent GET readback failed: "
                + page_id
            )

        row = {
            "title": title,
            "title_length": len(title),
            "page_id": page_id,
            "parent_id": parent_id,
            "response_parent_id": (
                None
                if page is None
                else page["parent_id"]
            ),
            "body_sha256": text_digest(body),
            "response_checks": response_checks,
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
            "Final real continuation restart replayed a delegate"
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
            "publish_regulation bypassed supplied PublicationControlPlane"
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D9-D6-V2 — GUARDED REAL CONTINUATION AFTER CONFIRMED FIRST PUT"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime(
        "%Y%m%dT%H%M%S.%fZ"
    )

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D9-D6-V2",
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

    continuation_backup_written = False
    journal_written = False
    remote_write_reached = False
    checkpoint_migration_reached = False
    article_resume_reached = False

    import requests

    original_request = (
        requests.sessions.Session.request
    )
    network_rows: list[dict[str, Any]] = []
    write_rows: list[dict[str, Any]] = []

    allowed_chapter_put_url = (
        TARGET_URL
        + "/api/v2/pages/"
        + CHAPTER_PAGE_ID
        + "/title"
    )
    forbidden_regulation_put_url = (
        TARGET_URL
        + "/api/v2/pages/"
        + REGULATION_PAGE_ID
        + "/title"
    )
    allowed_post_url = (
        TARGET_URL
        + "/api/v2/pages"
    )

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
            if cleaned == forbidden_regulation_put_url:
                raise AssertionError(
                    "V2 continuation HARD-BLOCKED replay of already successful regulation PUT"
                )

            if cleaned != allowed_chapter_put_url:
                raise AssertionError(
                    "V2 continuation blocked unexpected PUT endpoint: "
                    + cleaned
                )

            if any(
                row["method"] == "PUT"
                for row in write_rows
            ):
                raise AssertionError(
                    "V2 continuation blocked second PUT"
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
                    "V2 continuation blocked unexpected POST endpoint: "
                    + cleaned
                )

            if sum(
                1
                for row in write_rows
                if row["method"] == "POST"
            ) >= 2:
                raise AssertionError(
                    "V2 continuation blocked third POST"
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
            "V2 continuation blocked HTTP method: "
            + method_upper
        )

    requests.sessions.Session.request = (
        guarded_request
    )

    protected_paths = [
        PRODUCTION,
        PREPATCH_BACKUP,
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
        D9_D6_D1_HARNESS,
        D9_D6_D1_EVIDENCE,
    ]

    protected_before = {
        str(path): path.read_bytes()
        for path in protected_paths
    }

    state_before_bytes = (
        C4F_STATE.read_bytes()
    )

    journal: dict[str, Any] = {
        "phase": "P1-07C4F-D9-D6-V2",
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
            "1. ACKNOWLEDGEMENTS / SINGLE-USE / FROZEN CHAIN"
        )
        print("-" * 120)

        ack_checks = {
            name: (
                os.environ.get(
                    name,
                    "",
                ).strip().upper()
                == expected
            )
            for name, expected in ACKS.items()
        }

        for name, passed in ack_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            ack_checks.values()
        ):
            raise RuntimeError(
                "All V2 continuation acknowledgements are required"
            )

        if OUTPUT_DIR.exists():
            raise RuntimeError(
                "V2 continuation output directory already exists; refusing rerun"
            )

        if CONTINUATION_BACKUP.exists():
            raise RuntimeError(
                "V2 continuation backup already exists; refusing rerun"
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
                "Frozen V2 continuation chain changed"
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
                "V2 continuation semantic predecessor gate failed"
            )

        production_source = (
            PRODUCTION.read_text(
                encoding="utf-8"
            )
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

        evidence["operator_acknowledgements"] = (
            ack_checks
        )
        evidence["frozen_hashes"] = frozen
        evidence["semantic_gate"] = gates
        evidence["control_plane_method_sha256"] = (
            cp_hash
        )
        evidence["checks"][
            "operator_single_use_frozen_chain_green"
        ] = True

        print()
        print(
            "2. REAL CHECKPOINT / CURRENT DESIRED TITLES"
        )
        print("-" * 120)

        if digest(C4F_STATE) != EXPECTED_ORIGINAL_STATE_SHA256:
            raise RuntimeError(
                "Real checkpoint changed before V2 continuation"
            )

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
            "original partial state exact:",
            "PASS"
            if state_shape_green
            else "FAIL",
        )

        if not state_shape_green:
            raise RuntimeError(
                "Real checkpoint shape is not exact original partial state"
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

        title_checks = {
            "regulation_exact_255":
                len(regulation_desired) == 255,
            "chapter_exact_100":
                len(chapter_desired) == 100,
            "article_titles_exact":
                article_desired
                == EXPECTED_ARTICLE_TITLES,
            "four_unique_desired":
                len(
                    set(
                        desired_title_by_key.values()
                    )
                )
                == 4,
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
                "Current desired title contract changed"
            )

        evidence["desired_titles"] = (
            desired_title_by_key
        )
        evidence["checks"][
            "checkpoint_and_desired_titles_green"
        ] = True

        print()
        print(
            "3. ENVIRONMENT / AUTH / MIXED-STATE GET-ONLY PREFLIGHT"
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

        if not all(env_checks.values()):
            raise RuntimeError(
                "Confluence environment/token gate failed"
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
                "Authentication not GREEN"
            )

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
            "title_already_desired":
                (
                    reg_page is not None
                    and reg_page["title"]
                    == regulation_desired
                ),
            "space_exact":
                (
                    reg_page is not None
                    and reg_page["space_id"]
                    == TARGET_SPACE_ID
                ),
            "parent_exact_root":
                (
                    reg_page is not None
                    and reg_page["parent_id"]
                    == ROOT_PAGE_ID
                ),
            "status_current":
                (
                    reg_page is not None
                    and reg_page["status"]
                    == "current"
                ),
        }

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
            "still_old_title":
                (
                    chapter_page is not None
                    and chapter_page["title"]
                    == old_chapter_title
                ),
            "not_yet_desired":
                (
                    chapter_page is not None
                    and chapter_page["title"]
                    != chapter_desired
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
            "status_current":
                (
                    chapter_page is not None
                    and chapter_page["status"]
                    == "current"
                ),
        }

        for prefix, checks in [
            ("regulation", reg_checks),
            ("chapter", chapter_checks),
        ]:
            for name, passed in checks.items():
                print(
                    prefix
                    + "_"
                    + name
                    + ":",
                    "PASS"
                    if passed
                    else "FAIL",
                )

        if not (
            all(reg_checks.values())
            and all(chapter_checks.values())
        ):
            raise RuntimeError(
                "Mixed-state page readback changed"
            )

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
        article_searches = {
            title: title_exact_search(
                session,
                env["url"],
                title,
            )
            for title in sorted(
                EXPECTED_ARTICLE_TITLES
            )
        }

        occupancy_checks = {
            "desired_regulation_bijects_3047427": (
                reg_search["http_status"] == 200
                and len(reg_search["exact"]) == 1
                and reg_search["exact"][0]["id"]
                == REGULATION_PAGE_ID
            ),
            "desired_chapter_free": (
                chapter_search["http_status"] == 200
                and chapter_search["exact"] == []
            ),
            "desired_articles_free": (
                all(
                    search["http_status"] == 200
                    and search["exact"] == []
                    for search
                    in article_searches.values()
                )
            ),
            "zero_writes_prewrite": (
                write_rows == []
            ),
        }

        for name, passed in occupancy_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(occupancy_checks.values()):
            raise RuntimeError(
                "Mixed-state title occupancy changed"
            )

        evidence["mixed_state_preflight"] = {
            "regulation_page": reg_page,
            "regulation_checks": reg_checks,
            "chapter_page": chapter_page,
            "chapter_checks": chapter_checks,
            "occupancy_checks": occupancy_checks,
        }
        evidence["environment"] = {
            "url": env["url"],
            "space_key": env["space_key"],
            "space_id": TARGET_SPACE_ID,
            "user": env["user"],
            "token_present": True,
            "token_recorded": False,
        }
        evidence["checks"][
            "mixed_state_getonly_prewrite_green"
        ] = True

        print()
        print(
            "4. CONTINUATION BACKUP / JOURNAL"
        )
        print("-" * 120)

        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=False,
        )

        shutil.copyfile(
            C4F_STATE,
            CONTINUATION_BACKUP,
        )
        continuation_backup_written = True

        if (
            digest(CONTINUATION_BACKUP)
            != EXPECTED_ORIGINAL_STATE_SHA256
        ):
            raise RuntimeError(
                "Continuation backup hash mismatch"
            )

        journal["pre_continuation_state_sha256"] = (
            EXPECTED_ORIGINAL_STATE_SHA256
        )
        journal["production_sha256"] = (
            digest(PRODUCTION)
        )
        journal["confirmed_existing_regulation_page"] = {
            "page_id": REGULATION_PAGE_ID,
            "title": regulation_desired,
            "parent_id": ROOT_PAGE_ID,
        }
        journal["desired_titles"] = (
            desired_title_by_key
        )

        journal_append(
            "PREWRITE_CONTINUATION_BACKUP_GREEN",
            {
                "backup_path":
                    str(
                        CONTINUATION_BACKUP.relative_to(
                            ROOT
                        )
                    ),
                "backup_sha256":
                    digest(
                        CONTINUATION_BACKUP
                    ),
                "writes_so_far":
                    list(write_rows),
            },
        )

        print(
            "continuation backup SHA256:",
            digest(
                CONTINUATION_BACKUP
            ),
        )
        print(
            "journal:",
            JOURNAL.relative_to(
                ROOT
            ),
        )

        print()
        print(
            "5. REAL REMAINING TITLE-ONLY PUT — CHAPTER ONLY"
        )
        print("-" * 120)

        journal_append(
            "CHAPTER_TITLE_PUT_START",
            {
                "page_id":
                    CHAPTER_PAGE_ID,
                "title":
                    chapter_desired,
                "title_length":
                    len(chapter_desired),
            },
        )

        rename = request_put_json(
            session,
            env["url"]
            + "/api/v2/pages/"
            + CHAPTER_PAGE_ID
            + "/title",
            {
                "status": "current",
                "title": chapter_desired,
            },
        )

        rename_page = v2_page_summary(
            rename.get("json")
        )

        # Intentionally no parentId assertion on the PUT response.
        put_response_checks = {
            "http_200":
                rename["status_code"] == 200,
            "id_exact":
                (
                    rename_page is not None
                    and rename_page["id"]
                    == CHAPTER_PAGE_ID
                ),
            "title_exact":
                (
                    rename_page is not None
                    and rename_page["title"]
                    == chapter_desired
                ),
            "space_exact":
                (
                    rename_page is not None
                    and rename_page["space_id"]
                    == TARGET_SPACE_ID
                ),
            "status_current":
                (
                    rename_page is not None
                    and rename_page["status"]
                    == "current"
                ),
        }

        for name, passed in put_response_checks.items():
            print(
                "put_response_"
                + name
                + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            put_response_checks.values()
        ):
            journal_append(
                "CHAPTER_TITLE_PUT_RESPONSE_RED",
                {
                    "http_status":
                        rename["status_code"],
                    "page":
                        rename_page,
                    "checks":
                        put_response_checks,
                },
            )
            raise RuntimeError(
                "Chapter title-only PUT response failed"
            )

        chapter_read = request_get(
            session,
            env["url"]
            + "/api/v2/pages/"
            + CHAPTER_PAGE_ID,
        )
        chapter_read_page = v2_page_summary(
            chapter_read.get("json")
        )

        chapter_read_checks = {
            "http_200":
                chapter_read["status_code"] == 200,
            "id_exact":
                (
                    chapter_read_page is not None
                    and chapter_read_page["id"]
                    == CHAPTER_PAGE_ID
                ),
            "title_exact":
                (
                    chapter_read_page is not None
                    and chapter_read_page["title"]
                    == chapter_desired
                ),
            "space_exact":
                (
                    chapter_read_page is not None
                    and chapter_read_page["space_id"]
                    == TARGET_SPACE_ID
                ),
            "parent_exact_regulation":
                (
                    chapter_read_page is not None
                    and chapter_read_page["parent_id"]
                    == REGULATION_PAGE_ID
                ),
            "status_current":
                (
                    chapter_read_page is not None
                    and chapter_read_page["status"]
                    == "current"
                ),
            "version_present":
                (
                    chapter_read_page is not None
                    and isinstance(
                        chapter_read_page["version"],
                        int,
                    )
                ),
        }

        for name, passed in chapter_read_checks.items():
            print(
                "chapter_get_"
                + name
                + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            chapter_read_checks.values()
        ):
            journal_append(
                "CHAPTER_TITLE_GET_READBACK_RED",
                {
                    "put_response_parent_id":
                        (
                            None
                            if rename_page is None
                            else rename_page["parent_id"]
                        ),
                    "readback":
                        chapter_read_page,
                    "checks":
                        chapter_read_checks,
                },
            )
            raise RuntimeError(
                "Chapter independent GET readback failed"
            )

        journal_append(
            "CHAPTER_TITLE_GREEN",
            {
                "page_id":
                    CHAPTER_PAGE_ID,
                "title":
                    chapter_desired,
                "put_response_parent_id":
                    (
                        None
                        if rename_page is None
                        else rename_page["parent_id"]
                    ),
                "readback_parent_id":
                    chapter_read_page["parent_id"],
                "put_response_checks":
                    put_response_checks,
                "readback_checks":
                    chapter_read_checks,
            },
        )

        evidence["chapter_title_continuation"] = {
            "put_response_parent_id":
                (
                    None
                    if rename_page is None
                    else rename_page["parent_id"]
                ),
            "put_response_checks":
                put_response_checks,
            "readback":
                chapter_read_page,
            "readback_checks":
                chapter_read_checks,
        }
        evidence["checks"][
            "remaining_chapter_title_rename_green"
        ] = True

        print()
        print(
            "6. EXPLICIT REAL CHECKPOINT MIGRATION"
        )
        print("-" * 120)

        if (
            digest(C4F_STATE)
            != EXPECTED_ORIGINAL_STATE_SHA256
        ):
            raise RuntimeError(
                "Checkpoint changed before explicit continuation migration"
            )

        if (
            digest(CONTINUATION_BACKUP)
            != EXPECTED_ORIGINAL_STATE_SHA256
        ):
            raise RuntimeError(
                "Continuation backup changed before migration"
            )

        migrated = copy.deepcopy(
            real_state
        )

        for operation_key, row in (
            migrated.get("operations")
            or {}
        ).items():
            original = copy.deepcopy(row)

            history = row.get(
                "recovery_history"
            )

            if history is None:
                history = []
            elif not isinstance(
                history,
                list,
            ):
                raise RuntimeError(
                    "Existing recovery_history is not a list"
                )

            history.append(
                {
                    "phase":
                        "P1-07C4F-D9-D6-V2-REAL-CONTINUATION",
                    "reason":
                        (
                            "explicit continuation after D9-D6-D1 confirmed "
                            "the first regulation title PUT succeeded live"
                        ),
                    "previous": {
                        key: value
                        for key, value in original.items()
                        if key != "recovery_history"
                    },
                }
            )

            row["recovery_history"] = (
                history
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
                row["last_http_status"] = (
                    original.get(
                        "last_http_status"
                    )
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
                    "EXPLICIT_REARM_AFTER_D9_D6_D1_CONFIRMED_FIRST_PUT"
                )

            else:
                raise RuntimeError(
                    "Unexpected original operation status: "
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
                len(migrated_ops) == 4,
            "operation_keys_preserved":
                set(migrated_ops)
                == set(operations),
            "two_success":
                len(migrated_success) == 2,
            "two_failed_rearmed":
                len(migrated_failed) == 2,
            "failed_keys_exact":
                set(migrated_failed)
                == EXPECTED_EXHAUSTED_KEYS,
            "structural_page_ids_preserved":
                {
                    str(row.get("page_id"))
                    for row in migrated_success.values()
                }
                == {
                    REGULATION_PAGE_ID,
                    CHAPTER_PAGE_ID,
                },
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
            "all_manifest_titles_desired":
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
                "Continuation checkpoint migration shape failed"
            )

        journal_append(
            "REAL_CHECKPOINT_MIGRATION_START",
            {
                "pre_state_sha256":
                    digest(C4F_STATE),
                "backup_sha256":
                    digest(CONTINUATION_BACKUP),
                "checks":
                    migration_checks,
            },
        )

        atomic_write_json(
            C4F_STATE,
            migrated,
        )
        checkpoint_migration_reached = True

        migrated_readback = load_json(
            C4F_STATE
        )

        if migrated_readback != migrated:
            raise RuntimeError(
                "Written real checkpoint does not equal validated migrated payload"
            )

        migrated_sha = digest(
            C4F_STATE
        )

        journal_append(
            "REAL_CHECKPOINT_MIGRATION_GREEN",
            {
                "migrated_state_sha256":
                    migrated_sha,
            },
        )

        evidence["checkpoint_migration"] = {
            "checks":
                migration_checks,
            "migrated_state_sha256":
                migrated_sha,
        }
        evidence["checks"][
            "explicit_real_checkpoint_migration_green"
        ] = True

        print(
            "migrated state SHA256:",
            migrated_sha,
        )

        print()
        print(
            "7. CURRENT PRODUCTION CONTROL-PLANE — EXACTLY TWO ARTICLE CREATES"
        )
        print("-" * 120)

        delegate = (
            RealV2CreateOnlyArticleDelegate(
                session=session,
                base_url=env["url"],
                expected_titles=EXPECTED_ARTICLE_TITLES,
                expected_parent_id=CHAPTER_PAGE_ID,
                space_id=TARGET_SPACE_ID,
                journal_append=journal_append,
            )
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
                "max_pages": 2,
                "max_retries": 2,
                "expected_parent_id":
                    CHAPTER_PAGE_ID,
                "expected_titles":
                    sorted(
                        EXPECTED_ARTICLE_TITLES
                    ),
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

        delegate_page_ids = {
            row["page_id"]
            for row in delegate.calls
        }

        article_resume_checks = {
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
            "delegate_titles_exact": (
                {
                    row["title"]
                    for row in delegate.calls
                }
                == EXPECTED_ARTICLE_TITLES
            ),
            "delegate_parents_exact": (
                all(
                    row["parent_id"]
                    == CHAPTER_PAGE_ID
                    for row in delegate.calls
                )
            ),
            "delegate_page_ids_two_distinct": (
                len(delegate_page_ids) == 2
            ),
            "bypass_zero": (
                bypass.calls == []
            ),
            "final_four_success": (
                len(final_ops) == 4
                and all(
                    row.get("status") == "SUCCESS"
                    for row in final_ops.values()
                )
            ),
            "structural_ids_preserved": (
                {
                    str(
                        final_ops[key].get(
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
            "article_ids_match_delegate": (
                {
                    str(
                        final_ops[key].get(
                            "page_id"
                        )
                    )
                    for key in EXPECTED_EXHAUSTED_KEYS
                }
                == delegate_page_ids
            ),
            "all_manifest_titles_desired": (
                all(
                    final_ops[key].get("title")
                    == desired_title_by_key[key]
                    for key in final_ops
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
                    for row in final_ops.values()
                )
            ),
        }

        for name, passed in article_resume_checks.items():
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
                "Two-Article continuation resume failed"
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
            "8. INDEPENDENT FINAL REAL READBACK — FOUR PAGES / FOUR TITLES"
        )
        print("-" * 120)

        expected_page_by_key = {
            key: str(
                final_ops[key].get(
                    "page_id"
                )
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
                    "Unexpected final operation key"
                )

        final_readback = {}
        all_readback_green = True

        for key in final_ops:
            page_id = expected_page_by_key[
                key
            ]
            title = desired_title_by_key[
                key
            ]
            parent = expected_parent_by_key[
                key
            ]

            response = request_get(
                session,
                env["url"]
                + "/api/v2/pages/"
                + page_id,
                params={
                    "body-format": "storage",
                },
            )
            page = v2_page_summary(
                response.get("json")
            )

            checks = {
                "http_200":
                    response["status_code"] == 200,
                "id_exact":
                    (
                        page is not None
                        and page["id"] == page_id
                    ),
                "title_exact":
                    (
                        page is not None
                        and page["title"] == title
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
                        == parent
                    ),
                "status_current":
                    (
                        page is not None
                        and page["status"]
                        == "current"
                    ),
            }

            if key in EXPECTED_EXHAUSTED_KEYS:
                checks[
                    "article_storage_body_present"
                ] = (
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

            green = all(
                checks.values()
            )
            all_readback_green = (
                all_readback_green
                and green
            )

            final_readback[key] = {
                "page_id": page_id,
                "expected_title": title,
                "expected_parent_id": parent,
                "remote": page,
                "checks": checks,
            }

            print(
                page_id,
                "PASS"
                if green
                else "FAIL",
            )

        all_ids = set(
            expected_page_by_key.values()
        )

        four_distinct_ids = (
            len(all_ids) == 4
        )

        print(
            "four distinct page IDs:",
            "PASS"
            if four_distinct_ids
            else "FAIL",
        )

        title_bijection = {}
        title_bijection_green = True

        for key, title in (
            desired_title_by_key.items()
        ):
            search = title_exact_search(
                session,
                env["url"],
                title,
            )
            expected_id = (
                expected_page_by_key[key]
            )
            exact_ids = {
                row["id"]
                for row in search["exact"]
            }

            passed = (
                search["http_status"] == 200
                and len(search["exact"]) == 1
                and exact_ids == {
                    expected_id
                }
            )

            title_bijection_green = (
                title_bijection_green
                and passed
            )

            title_bijection[key] = {
                "title": title,
                "expected_page_id":
                    expected_id,
                "search": search,
                "pass": passed,
            }

            print(
                "title bijection",
                expected_id,
                "PASS"
                if passed
                else "FAIL",
            )

        if not (
            all_readback_green
            and four_distinct_ids
            and title_bijection_green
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
                "Final four-page readback/bijection failed"
            )

        journal_append(
            "FINAL_REAL_READBACK_GREEN",
            {
                "page_ids":
                    sorted(all_ids),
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
            "final_four_page_readback_green"
        ] = True
        evidence["checks"][
            "final_four_title_bijection_green"
        ] = True

        print()
        print(
            "9. FINAL REAL RESTART — ZERO REPLAY"
        )
        print("-" * 120)

        before_restart = (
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

        after_restart = (
            C4F_STATE.read_bytes()
        )

        restart_checks = {
            "restart_result_exact":
                restart_result == result,
            "restart_delegate_zero":
                restart_delegate.calls == [],
            "restart_bypass_zero":
                restart_bypass.calls == [],
            "restart_state_byte_identical":
                after_restart == before_restart,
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
                "Final real restart not idempotent"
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
            "final_real_restart_zero_replay_green"
        ] = True

        print()
        print(
            "10. FINAL MUTATION BUDGET / IMMUTABILITY SEAL"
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

        current_final_state = load_json(
            C4F_STATE
        )
        current_final_ops = (
            current_final_state.get(
                "operations"
            )
            or {}
        )

        final_checks = {
            "exact_one_put":
                (
                    put_rows
                    == [
                        {
                            "method": "PUT",
                            "url":
                                allowed_chapter_put_url,
                        }
                    ]
                ),
            "regulation_put_not_replayed":
                not any(
                    row["url"]
                    == forbidden_regulation_put_url
                    for row in write_rows
                ),
            "exact_two_posts":
                (
                    len(post_rows) == 2
                    and all(
                        row["url"]
                        == allowed_post_url
                        for row in post_rows
                    )
                ),
            "zero_patch":
                not any(
                    row["method"] == "PATCH"
                    for row in network_rows
                ),
            "zero_delete":
                not any(
                    row["method"] == "DELETE"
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
                D9_STATE_BACKUP.read_bytes()
                == protected_before[
                    str(D9_STATE_BACKUP)
                ],
            "historical_d9_d6_backup_byte_identical":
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
            "d9_d6_d1_harness_byte_identical":
                D9_D6_D1_HARNESS.read_bytes()
                == protected_before[
                    str(D9_D6_D1_HARNESS)
                ],
            "d9_d6_d1_evidence_byte_identical":
                D9_D6_D1_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_D6_D1_EVIDENCE)
                ],
            "continuation_backup_exact_original":
                digest(
                    CONTINUATION_BACKUP
                )
                == EXPECTED_ORIGINAL_STATE_SHA256,
            "final_state_changed_from_original":
                C4F_STATE.read_bytes()
                != state_before_bytes,
            "final_state_four_success":
                (
                    len(current_final_ops) == 4
                    and all(
                        row.get("status") == "SUCCESS"
                        for row in current_final_ops.values()
                    )
                ),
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
                "V2 continuation final seal failed"
            )

        evidence["mutation_budget"] = {
            "writes": write_rows,
            "put_count": len(put_rows),
            "post_count": len(post_rows),
        }
        evidence["immutability"] = (
            final_checks
        )
        evidence["checks"][
            "mutation_budget_and_immutability_green"
        ] = True

        if not all(
            value is True
            for value in evidence[
                "checks"
            ].values()
        ):
            raise RuntimeError(
                "At least one V2 continuation final evidence check is not GREEN"
            )

        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "GUARDED_REAL_D9_D6_CONTINUATION_RECOVERY_GREEN"
        )
        evidence["decision"] = (
            "The real partial C4F recovery is completed without replaying the "
            "already successful regulation rename. The remaining Chapter page "
            "was title-only renamed and independently read back with its parent "
            "preserved, the checkpoint was explicitly migrated with recovery "
            "history, exactly two Article pages were created under page "
            "3080230 through the certified PublicationControlPlane, all four "
            "desired titles biject to four real pages with correct hierarchy, "
            "and a max_pages=0 restart replayed nothing."
        )

        journal_append(
            "D9_D6_V2_GREEN_COMPLETE",
            {
                "classification":
                    evidence["classification"],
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
            "GUARDED_REAL_D9_D6_CONTINUATION_RECOVERY_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D9-D6-V2 RED:",
            evidence["error"],
        )
        print(
            "Continuation backup written:",
            continuation_backup_written,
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
                    "D9_D6_V2_RED_PRESERVED",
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
                    "WARNING: could not append RED journal row:",
                    repr(journal_exc),
                )

        if (
            remote_write_reached
            or checkpoint_migration_reached
        ):
            print(
                "IMPORTANT: preserve remote/state/backup/journal/evidence exactly. "
                "DO NOT rerun V2 continuation and DO NOT rollback automatically."
            )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence["continuation_backup_written"] = (
            continuation_backup_written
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
        evidence[
            "continuation_backup_sha256_final"
        ] = (
            digest(CONTINUATION_BACKUP)
            if CONTINUATION_BACKUP.is_file()
            else None
        )
        evidence["stage4_sums_sha256_final"] = (
            digest(STAGE4_SUMS)
            if STAGE4_SUMS.is_file()
            else None
        )
        evidence["journal_sha256_final"] = (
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
                + "_guarded_real_d9_d6_continuation_recovery.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite V2 continuation evidence"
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
            evidence["journal_sha256_final"],
        )
        print(
            "Network writes:",
            write_rows,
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
            "Continuation backup SHA256:",
            evidence[
                "continuation_backup_sha256_final"
            ],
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
