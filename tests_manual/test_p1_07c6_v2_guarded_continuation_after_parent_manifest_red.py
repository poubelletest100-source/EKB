"""
P1-07C6-V2 — GUARDED CONTINUATION OF FULL REAL CONFLUENCE AUTO-ROLLOUT

THIS SCRIPT PERFORMS REAL CONFLUENCE WRITES.

Frozen C5-V2 contract
---------------------
256 Stage4 documents / 5,910 logical page operations:
    CREATE               5,906
    UPDATE_EXISTING_C4F      3
    ADOPT_EXISTING_C4F       1
    BLOCKERS                  0
    REAL MUTATIONS        5,909

Known existing pages:
    3047427 Regulation -> UPDATE body + move parent to root 65825
    3080230 Chapter    -> ADOPT without write
    3440641 Article    -> UPDATE full Stage4 body, keep parent 3080230
    3375106 Article    -> UPDATE full Stage4 body, keep parent 3080230

Fast-track behavior
-------------------
- One launcher processes all 13 C5-V2 batches sequentially.
- Persistent state is per document.
- Re-running THIS SAME SCRIPT resumes from persistent SUCCESS operations.
- It never resets or deletes a checkpoint.
- It stops immediately if a document finishes with FAILED/EXHAUSTED or an
  invariant fails.
- It uses the certified production PublicationControlPlane with max_retries=2.
- It journals mutation intent before every POST/PUT.
- If a previous invocation crashed after a remote mutation but before the
  control-plane checkpoint write, the next delegate call performs GET-only
  recovery before deciding whether another mutation is needed.
- DELETE/PATCH/title-only PUT are globally blocked.
- PUT is allowed only for the three C5-V2 certified existing page IDs.
- POST is allowed only for titles classified CREATE by C5-V2.
- No rollback is performed.

Official API paths used
-----------------------
POST /wiki/api/v2/pages
PUT  /wiki/api/v2/pages/{id}
GET  /wiki/api/v2/pages/{id}?body-format=storage
GET  /wiki/api/v2/pages?space-id=...&title=...  (only for in-doubt recovery)

Persistent artifacts
--------------------
tests_manual/test_p1_07c6/
    rollout_meta.json
    mutation_journal.jsonl
    progress.json
    document_states/<reg_id>.json
    runs/<timestamp>_p1_07c6_run.json
    COMPLETED.json                  (created only after full success)

Required acknowledgements
-------------------------
EKB_C6_FULL_ROLLOUT_ACK=YES
EKB_C6_5909_MUTATIONS_ACK=YES
EKB_C6_THREE_EXISTING_UPDATES_ACK=YES
EKB_C6_AUTORUN_ALL_BATCHES_ACK=YES
EKB_C6_FRESH_TOKEN_ACK=YES
EKB_C6_V2_PARENT_MANIFEST_RECOVERY_ACK=YES
EKB_C6_V2_PRESERVE_7_SUCCESS_ACK=YES
EKB_C6_V2_REARM_40_EXHAUSTED_ACK=YES
"""

from __future__ import annotations

import copy
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import importlib
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import time
from typing import Any
import unicodedata
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"

STAGE4_ROOT = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "stage4_worktree"
)
STAGE4_SUMS = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

C4F_STATE = (
    ROOT / "tests_manual" / "test_p1_07c4f" / "real_publication_state.json"
)

C5_V2_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c5_v2_full_confluence_rollout_preflight_getonly_fasttrack.py"
)
C5_V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_preflight_v2.json"
)
C5_V2_MANIFEST = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_manifest_v2.jsonl"
)
C5_V2_BATCHES = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_batches_v2.json"
)
C5_V2_INVENTORY = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "space_inventory_v2.jsonl"
)
C5_V2_EXISTING = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "c4f_existing_pages_v2.json"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c6"
META_PATH = OUTPUT_DIR / "rollout_meta.json"
JOURNAL_PATH = OUTPUT_DIR / "mutation_journal.jsonl"
PROGRESS_PATH = OUTPUT_DIR / "progress.json"
STATES_DIR = OUTPUT_DIR / "document_states"
RUNS_DIR = OUTPUT_DIR / "runs"
COMPLETED_PATH = OUTPUT_DIR / "COMPLETED.json"

C6_V1_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_full_real_confluence_auto_rollout_resumable_fasttrack.py"
)
C6_V1_RUN_EVIDENCE = (
    OUTPUT_DIR / "runs"
    / "20260817T175312.311113Z_p1_07c6_full_real_confluence_auto_rollout.json"
)
FIRST_PARTIAL_REG_ID = "02002L0087-20240109"
FIRST_PARTIAL_STATE = STATES_DIR / (FIRST_PARTIAL_REG_ID + ".json")
FIRST_PARTIAL_BACKUP = (
    STATES_DIR
    / (
        FIRST_PARTIAL_REG_ID
        + ".json.p1_07c6_v2_pre_parent_manifest_recovery.bak"
    )
)
CONTINUATION_META_PATH = OUTPUT_DIR / "continuation_meta_v2.json"

EXPECTED_C6_V1_HARNESS_SHA256 = (
    "abc1bc2d7d18a627f9db274a010beee8c396fbe801bae456d67f7aed955df070"
)
EXPECTED_C6_V1_RUN_EVIDENCE_SHA256 = (
    "fe63e61945e9f32847449082fdc84a7ce5bdd3397bc2e6c9c930cdb0aba404b2"
)
EXPECTED_C6_V1_JOURNAL_SHA256 = (
    "67e2f0ead7665a87acd588190b82bf52351ea613d9f8ef9495e321e183b67ce1"
)
EXPECTED_C6_V1_PROGRESS_SHA256 = (
    "0e950d76529eec051ba35db6f60ba0dd7b9eacba836a48643291c04f3d2fc0a4"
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

EXPECTED_C5_V2_HARNESS_SHA256 = (
    "45f0f9f2a14d06dc570f340163e522edb17af2523f5c9af9941f77bad64d55b6"
)
EXPECTED_C5_V2_EVIDENCE_SHA256 = (
    "95257d5424f3f08cee31437baa2ad4fde200b1101bdf6ac1a70f3af071eb1d30"
)
EXPECTED_C5_V2_MANIFEST_SHA256 = (
    "353b08025d558c3dad270e0e221175bdd08bca421da0fbfaa155c04c2e1a2fd1"
)
EXPECTED_C5_V2_BATCHES_SHA256 = (
    "069c90758ad066d5b28b390e5136aefb68df526d5780bb572745a6df48ae2752"
)
EXPECTED_C5_V2_INVENTORY_SHA256 = (
    "167d6dc2fd58cf34028438abca9a7ad9127a5f81e6b0d39871b033be805bf967"
)
EXPECTED_C5_V2_EXISTING_SHA256 = (
    "ebe4dafee0ff50c811bbc39503a96ce52c5ff6103b686f560f1013a29004a76e"
)

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"
ROOT_PAGE_ID = "65825"

EXPECTED_DOCS = 256
EXPECTED_OPS = 5910
EXPECTED_CREATE = 5906
EXPECTED_UPDATE = 3
EXPECTED_ADOPT = 1
EXPECTED_MUTATIONS = 5909
EXPECTED_BATCHES = 13

ALLOWED_UPDATE_PAGE_IDS = {
    "3047427",
    "3440641",
    "3375106",
}
ADOPT_PAGE_ID = "3080230"
AIFMD_REG_ID = "02011L0061-20260416"

ACKS = {
    "EKB_C6_FULL_ROLLOUT_ACK": "YES",
    "EKB_C6_5909_MUTATIONS_ACK": "YES",
    "EKB_C6_THREE_EXISTING_UPDATES_ACK": "YES",
    "EKB_C6_AUTORUN_ALL_BATCHES_ACK": "YES",
    "EKB_C6_FRESH_TOKEN_ACK": "YES",
    "EKB_C6_V2_PARENT_MANIFEST_RECOVERY_ACK": "YES",
    "EKB_C6_V2_PRESERVE_7_SUCCESS_ACK": "YES",
    "EKB_C6_V2_REARM_40_EXHAUSTED_ACK": "YES",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(str(value).encode("utf-8")).hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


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
        temp_path = Path(fh.name)
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())

    os.replace(temp_path, path)


def write_json_once(path: Path, payload: Any) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite immutable artifact: "
            + str(path.relative_to(ROOT))
        )
    atomic_write_json(path, payload)


def append_journal(row: dict[str, Any]) -> None:
    JOURNAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    line = (
        json.dumps(row, ensure_ascii=False, sort_keys=True)
        + "\n"
    ).encode("utf-8")

    with JOURNAL_PATH.open("ab") as fh:
        fh.write(line)
        fh.flush()
        os.fsync(fh.fileno())


def clean_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme and parsed.netloc:
        return parsed.scheme + "://" + parsed.netloc + parsed.path
    return str(url).split("?", 1)[0]


def normalize_newlines_nfc(value: str) -> str:
    return unicodedata.normalize(
        "NFC",
        str(value).replace("\r\n", "\n").replace("\r", "\n"),
    )


def normalize_charrefs(value: str) -> str:
    return unescape(normalize_newlines_nfc(value))


class StorageTokenizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tokens: list[Any] = []

    def _av(self, value):
        return None if value is None else normalize_charrefs(value)

    def handle_starttag(self, tag, attrs):
        self.tokens.append(
            (
                "START",
                str(tag).lower(),
                tuple(
                    sorted(
                        (str(name).lower(), self._av(value))
                        for name, value in attrs
                    )
                ),
            )
        )

    def handle_startendtag(self, tag, attrs):
        self.tokens.append(
            (
                "EMPTY",
                str(tag).lower(),
                tuple(
                    sorted(
                        (str(name).lower(), self._av(value))
                        for name, value in attrs
                    )
                ),
            )
        )

    def handle_endtag(self, tag):
        self.tokens.append(("END", str(tag).lower()))

    def handle_data(self, data):
        value = normalize_newlines_nfc(data)
        if value.strip() == "":
            return
        self.tokens.append(("DATA", value))

    def handle_comment(self, data):
        self.tokens.append(("COMMENT", normalize_newlines_nfc(data)))

    def handle_decl(self, decl):
        self.tokens.append(("DECL", normalize_newlines_nfc(decl)))

    def unknown_decl(self, data):
        self.tokens.append(("UNKNOWN_DECL", normalize_newlines_nfc(data)))


def strict_tokens(value: str) -> list[Any]:
    parser = StorageTokenizer()
    parser.feed(str(value))
    parser.close()
    return parser.tokens


def page_summary(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None

    body = payload.get("body") or {}
    storage = body.get("storage") or {}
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
        "version": version.get("number"),
        "storage_value": (
            None
            if not isinstance(storage, dict)
            else storage.get("value")
        ),
    }


def response_json(response) -> Any:
    try:
        return response.json()
    except Exception:
        return None


def find_chunked_file(reg_id: str) -> Path:
    direct = list(
        STAGE4_ROOT.glob(
            f"{reg_id}/json/*_chunked.json"
        )
    )
    if len(direct) != 1:
        raise RuntimeError(
            f"{reg_id}: expected exactly one Stage4 chunked file, got {len(direct)}"
        )
    return direct[0]


def read_journal_index() -> dict[str, dict[str, Any]]:
    """
    Last journal row per title, plus whether an unresolved/in-doubt mutation
    history exists.
    """
    if not JOURNAL_PATH.exists():
        return {}

    rows = load_jsonl(JOURNAL_PATH)
    index: dict[str, dict[str, Any]] = {}

    for row in rows:
        title = str(row.get("title") or "")
        if not title:
            continue
        current = index.setdefault(
            title,
            {
                "rows": [],
                "last": None,
            },
        )
        current["rows"].append(row)
        current["last"] = row

    return index


class NonRetryableMutationError(RuntimeError):
    pass


class RealRolloutDelegate:
    def __init__(
        self,
        *,
        session,
        base_url: str,
        reg_id: str,
        state_path: Path,
        manifest_by_title: dict[str, dict[str, Any]],
        create_titles: set[str],
        allowed_update_page_ids: set[str],
    ):
        self.session = session
        self.base_url = base_url
        self.reg_id = reg_id
        self.state_path = state_path
        self.manifest_by_title = manifest_by_title
        self.create_titles = create_titles
        self.allowed_update_page_ids = allowed_update_page_ids
        self.calls: list[dict[str, Any]] = []
        self.blocked_titles: set[str] = set()

        # Runtime-real hierarchy oracle. Preload every SUCCESS page_id already
        # persisted for this document so resumed children may safely target it.
        self.known_page_ids: set[str] = set()

        if self.state_path.exists():
            state = load_json(self.state_path)
            operations = state.get("operations") or {}

            for state_row in operations.values():
                if not isinstance(state_row, dict):
                    continue
                if state_row.get("status") != "SUCCESS":
                    continue
                page_id = state_row.get("page_id")
                if page_id is not None:
                    self.known_page_ids.add(str(page_id))

    def _manifest(self, title: str) -> dict[str, Any]:
        row = self.manifest_by_title.get(str(title))
        if row is None:
            raise NonRetryableMutationError(
                "Title not present in sealed C5-V2 manifest: " + repr(title)
            )
        return row

    def _validate_runtime_parent(
        self,
        *,
        row: dict[str, Any],
        parent_id: str,
    ) -> str:
        """
        Validate the REAL parent_id produced by the frozen production runtime.

        C5-V2 used synthetic planning IDs for new pages. Those synthetic IDs
        are valid only for local planning and MUST NOT be resolved against the
        real persistent state.

        Strong runtime rules:
        - explicit desired_parent_page_id -> exact match;
        - ROOT rows -> exact root 65825;
        - every other child -> parent must be a page ID already known SUCCESS
          for this document (preloaded from state or returned by this delegate).
        """
        parent_id = str(parent_id)

        explicit = row.get("desired_parent_page_id")
        if explicit:
            expected = str(explicit)
            if parent_id != expected:
                raise NonRetryableMutationError(
                    "Explicit desired parent mismatch for "
                    + repr(row["title"])
                    + ": received="
                    + repr(parent_id)
                    + " expected="
                    + repr(expected)
                )
            return parent_id

        if row.get("parent_ref_type") == "ROOT":
            if parent_id != ROOT_PAGE_ID:
                raise NonRetryableMutationError(
                    "Root parent mismatch for "
                    + repr(row["title"])
                    + ": received="
                    + repr(parent_id)
                    + " expected="
                    + repr(ROOT_PAGE_ID)
                )
            return parent_id

        if parent_id not in self.known_page_ids:
            raise NonRetryableMutationError(
                "Runtime parent page_id is not a prior SUCCESS/returned page "
                "for this document: "
                + repr(parent_id)
                + " title="
                + repr(row["title"])
            )

        return parent_id

    def _get_page(self, page_id: str) -> dict[str, Any]:
        response = self.session.get(
            self.base_url + "/api/v2/pages/" + str(page_id),
            params={"body-format": "storage"},
            timeout=30,
        )

        if response.status_code != 200:
            response.raise_for_status()

        page = page_summary(response_json(response))
        if page is None:
            raise RuntimeError("Invalid GET page JSON for " + str(page_id))
        return page

    def _search_exact_title(self, title: str) -> list[dict[str, Any]]:
        response = self.session.get(
            self.base_url + "/api/v2/pages",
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

        payload = response_json(response) or {}
        results = payload.get("results") or []

        exact = []
        for item in results:
            if not isinstance(item, dict):
                continue
            if str(item.get("title") or "") != title:
                continue
            exact.append(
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
            )

        return exact

    def _remote_matches(
        self,
        *,
        page: dict[str, Any],
        title: str,
        body: str,
        parent_id: str,
    ) -> bool:
        storage = page.get("storage_value")
        return (
            page.get("title") == title
            and page.get("space_id") == TARGET_SPACE_ID
            and page.get("status") == "current"
            and page.get("parent_id") == str(parent_id)
            and isinstance(storage, str)
            and strict_tokens(storage) == strict_tokens(body)
        )

    def _journal_rows_for_title(self, title: str) -> list[dict[str, Any]]:
        index = read_journal_index()
        entry = index.get(title)
        if not entry:
            return []
        return list(entry.get("rows") or [])

    def _has_prior_intent(self, title: str) -> bool:
        return any(
            row.get("event") == "MUTATION_INTENT"
            for row in self._journal_rows_for_title(title)
        )

    def _recover_create_if_needed(
        self,
        *,
        row: dict[str, Any],
        title: str,
        body: str,
        parent_id: str,
    ) -> tuple[str, str] | None:
        if not self._has_prior_intent(title):
            return None

        exact = self._search_exact_title(title)

        if not exact:
            return None

        if len(exact) != 1:
            raise NonRetryableMutationError(
                "In-doubt CREATE title has "
                + str(len(exact))
                + " exact matches: "
                + repr(title)
            )

        page_id = exact[0]["id"]
        page = self._get_page(page_id)

        if not self._remote_matches(
            page=page,
            title=title,
            body=body,
            parent_id=parent_id,
        ):
            raise NonRetryableMutationError(
                "In-doubt CREATE exact title exists but does not match desired "
                "page: "
                + repr(title)
            )

        append_journal(
            {
                "event": "RECOVERED_REMOTE_SUCCESS",
                "at_utc": now_utc(),
                "reg_id": self.reg_id,
                "operation_key": row["operation_key"],
                "action": "CREATE",
                "title": title,
                "page_id": page_id,
                "reason": "prior intent + exact remote page structurally matched",
            }
        )
        self.known_page_ids.add(str(page_id))
        return (page_id, "created")

    def _recover_update_if_needed(
        self,
        *,
        row: dict[str, Any],
        title: str,
        body: str,
        parent_id: str,
        page_id: str,
    ) -> tuple[str, str] | None:
        if not self._has_prior_intent(title):
            return None

        page = self._get_page(page_id)

        if self._remote_matches(
            page=page,
            title=title,
            body=body,
            parent_id=parent_id,
        ):
            append_journal(
                {
                    "event": "RECOVERED_REMOTE_SUCCESS",
                    "at_utc": now_utc(),
                    "reg_id": self.reg_id,
                    "operation_key": row["operation_key"],
                    "action": "UPDATE_EXISTING_C4F",
                    "title": title,
                    "page_id": page_id,
                    "reason": "prior intent + existing page already matches desired",
                }
            )
            self.known_page_ids.add(str(page_id))
            return (page_id, "updated")

        initial_version = row.get("current_version")
        remote_version = page.get("version")

        if initial_version is not None and remote_version != initial_version:
            raise NonRetryableMutationError(
                "In-doubt UPDATE page changed externally and does not match "
                "desired state; refusing overwrite. page_id="
                + page_id
                + " expected_initial_version="
                + repr(initial_version)
                + " remote_version="
                + repr(remote_version)
            )

        return None

    def _create(
        self,
        *,
        row: dict[str, Any],
        title: str,
        body: str,
        parent_id: str,
    ) -> tuple[str, str]:
        recovered = self._recover_create_if_needed(
            row=row,
            title=title,
            body=body,
            parent_id=parent_id,
        )
        if recovered is not None:
            return recovered

        append_journal(
            {
                "event": "MUTATION_INTENT",
                "at_utc": now_utc(),
                "reg_id": self.reg_id,
                "operation_key": row["operation_key"],
                "action": "CREATE",
                "title": title,
                "parent_id": parent_id,
                "body_sha256": text_digest(body),
            }
        )

        payload = {
            "spaceId": TARGET_SPACE_ID,
            "status": "current",
            "title": title,
            "parentId": str(parent_id),
            "body": {
                "representation": "storage",
                "value": body,
            },
        }

        try:
            response = self.session.post(
                self.base_url + "/api/v2/pages",
                json=payload,
                timeout=45,
            )
        except Exception as exc:
            append_journal(
                {
                    "event": "MUTATION_TRANSPORT_EXCEPTION",
                    "at_utc": now_utc(),
                    "reg_id": self.reg_id,
                    "operation_key": row["operation_key"],
                    "action": "CREATE",
                    "title": title,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            raise

        if response.status_code != 200:
            append_journal(
                {
                    "event": "MUTATION_HTTP_NON_200",
                    "at_utc": now_utc(),
                    "reg_id": self.reg_id,
                    "operation_key": row["operation_key"],
                    "action": "CREATE",
                    "title": title,
                    "http_status": response.status_code,
                    "retry_after": response.headers.get("Retry-After"),
                    "rate_limit_near": response.headers.get(
                        "X-RateLimit-NearLimit"
                    ),
                }
            )

            if 400 <= response.status_code < 500 and response.status_code != 429:
                self.blocked_titles.add(title)

            response.raise_for_status()

        payload_response = response_json(response)
        page = page_summary(payload_response)

        if page is None:
            raise RuntimeError("CREATE response did not contain a PageSingle")

        page_id = page["id"]

        response_checks = {
            "id_present": bool(page_id),
            "title_exact": page["title"] == title,
            "space_exact": page["space_id"] == TARGET_SPACE_ID,
            "status_current": page["status"] == "current",
        }

        if not all(response_checks.values()):
            raise NonRetryableMutationError(
                "CREATE response invariant failed for "
                + repr(title)
                + ": "
                + repr(response_checks)
            )

        append_journal(
            {
                "event": "REMOTE_SUCCESS",
                "at_utc": now_utc(),
                "reg_id": self.reg_id,
                "operation_key": row["operation_key"],
                "action": "CREATE",
                "title": title,
                "page_id": page_id,
                "parent_id_requested": parent_id,
                "http_status": response.status_code,
                "rate_limit_near": response.headers.get(
                    "X-RateLimit-NearLimit"
                ),
            }
        )

        self.known_page_ids.add(str(page_id))
        return (page_id, "created")

    def _update_existing(
        self,
        *,
        row: dict[str, Any],
        title: str,
        body: str,
        parent_id: str,
    ) -> tuple[str, str]:
        page_id = str(row.get("existing_page_id") or "")

        if page_id not in self.allowed_update_page_ids:
            raise NonRetryableMutationError(
                "UPDATE target is not in frozen C5-V2 allowlist: " + page_id
            )

        recovered = self._recover_update_if_needed(
            row=row,
            title=title,
            body=body,
            parent_id=parent_id,
            page_id=page_id,
        )
        if recovered is not None:
            return recovered

        current = self._get_page(page_id)

        if current["id"] != page_id:
            raise NonRetryableMutationError("UPDATE GET id mismatch")

        if current["title"] != title:
            raise NonRetryableMutationError(
                "UPDATE GET title changed for page " + page_id
            )

        if current["space_id"] != TARGET_SPACE_ID:
            raise NonRetryableMutationError(
                "UPDATE GET space changed for page " + page_id
            )

        if current["status"] != "current":
            raise NonRetryableMutationError(
                "UPDATE GET status not current for page " + page_id
            )

        current_version = current.get("version")

        if not isinstance(current_version, int):
            raise NonRetryableMutationError(
                "UPDATE GET version missing/int invalid for page " + page_id
            )

        initial_version = row.get("current_version")

        if (
            not self._has_prior_intent(title)
            and initial_version is not None
            and current_version != initial_version
        ):
            raise NonRetryableMutationError(
                "UPDATE page version changed since C5-V2 preflight: page_id="
                + page_id
                + " expected="
                + repr(initial_version)
                + " current="
                + repr(current_version)
            )

        append_journal(
            {
                "event": "MUTATION_INTENT",
                "at_utc": now_utc(),
                "reg_id": self.reg_id,
                "operation_key": row["operation_key"],
                "action": "UPDATE_EXISTING_C4F",
                "title": title,
                "page_id": page_id,
                "from_version": current_version,
                "to_version": current_version + 1,
                "current_parent_id": current["parent_id"],
                "desired_parent_id": parent_id,
                "body_sha256": text_digest(body),
            }
        )

        payload = {
            "id": page_id,
            "status": "current",
            "title": title,
            "spaceId": TARGET_SPACE_ID,
            "parentId": str(parent_id),
            "body": {
                "representation": "storage",
                "value": body,
            },
            "version": {
                "number": current_version + 1,
                "message": "P1-07C6 full rollout",
            },
        }

        try:
            response = self.session.put(
                self.base_url + "/api/v2/pages/" + page_id,
                json=payload,
                timeout=45,
            )
        except Exception as exc:
            append_journal(
                {
                    "event": "MUTATION_TRANSPORT_EXCEPTION",
                    "at_utc": now_utc(),
                    "reg_id": self.reg_id,
                    "operation_key": row["operation_key"],
                    "action": "UPDATE_EXISTING_C4F",
                    "title": title,
                    "page_id": page_id,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            raise

        if response.status_code != 200:
            append_journal(
                {
                    "event": "MUTATION_HTTP_NON_200",
                    "at_utc": now_utc(),
                    "reg_id": self.reg_id,
                    "operation_key": row["operation_key"],
                    "action": "UPDATE_EXISTING_C4F",
                    "title": title,
                    "page_id": page_id,
                    "http_status": response.status_code,
                    "retry_after": response.headers.get("Retry-After"),
                    "rate_limit_near": response.headers.get(
                        "X-RateLimit-NearLimit"
                    ),
                }
            )

            if 400 <= response.status_code < 500 and response.status_code != 429:
                self.blocked_titles.add(title)

            response.raise_for_status()

        response_page = page_summary(response_json(response))

        if response_page is None:
            raise RuntimeError("UPDATE response did not contain a PageSingle")

        response_checks = {
            "id_exact": response_page["id"] == page_id,
            "title_exact": response_page["title"] == title,
            "space_exact": response_page["space_id"] == TARGET_SPACE_ID,
            "status_current": response_page["status"] == "current",
        }

        if not all(response_checks.values()):
            raise NonRetryableMutationError(
                "UPDATE response invariant failed for page "
                + page_id
                + ": "
                + repr(response_checks)
            )

        # Only three updates exist; independently GET-read them after PUT.
        readback = self._get_page(page_id)

        if not self._remote_matches(
            page=readback,
            title=title,
            body=body,
            parent_id=parent_id,
        ):
            raise NonRetryableMutationError(
                "UPDATE independent GET readback mismatch for page " + page_id
            )

        append_journal(
            {
                "event": "REMOTE_SUCCESS",
                "at_utc": now_utc(),
                "reg_id": self.reg_id,
                "operation_key": row["operation_key"],
                "action": "UPDATE_EXISTING_C4F",
                "title": title,
                "page_id": page_id,
                "parent_id": parent_id,
                "version": readback["version"],
                "http_status": response.status_code,
                "rate_limit_near": response.headers.get(
                    "X-RateLimit-NearLimit"
                ),
            }
        )

        self.known_page_ids.add(str(page_id))
        return (page_id, "updated")

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        title = str(title)
        body = str(body)
        parent_id = str(parent_id)

        if title in self.blocked_titles:
            raise NonRetryableMutationError(
                "Title is locally blocked after a non-retryable HTTP response: "
                + repr(title)
            )

        row = self._manifest(title)

        if row["reg_id"] != self.reg_id:
            raise NonRetryableMutationError(
                "Manifest reg_id mismatch for title " + repr(title)
            )

        if text_digest(body) != row["body_sha256"]:
            raise NonRetryableMutationError(
                "Body SHA differs from sealed C5-V2 manifest for " + repr(title)
            )

        self._validate_runtime_parent(
            row=row,
            parent_id=parent_id,
        )

        action = row["rollout_action"]

        self.calls.append(
            {
                "title": title,
                "action": action,
                "parent_id": parent_id,
            }
        )

        if action == "CREATE":
            if title not in self.create_titles:
                raise NonRetryableMutationError(
                    "CREATE title is not in frozen global CREATE allowlist"
                )
            return self._create(
                row=row,
                title=title,
                body=body,
                parent_id=parent_id,
            )

        if action == "UPDATE_EXISTING_C4F":
            return self._update_existing(
                row=row,
                title=title,
                body=body,
                parent_id=parent_id,
            )

        if action == "ADOPT_EXISTING_C4F":
            raise NonRetryableMutationError(
                "ADOPT operation reached delegate; it must be seeded SUCCESS: "
                + repr(title)
            )

        raise NonRetryableMutationError(
            "Unsupported rollout_action: " + repr(action)
        )


def state_path_for(reg_id: str) -> Path:
    return STATES_DIR / (reg_id + ".json")


def seed_aifmd_adopt_if_needed(
    *,
    reg_id: str,
    state_path: Path,
    manifest_rows: list[dict[str, Any]],
) -> None:
    if reg_id != AIFMD_REG_ID:
        return

    adopt_rows = [
        row
        for row in manifest_rows
        if row["rollout_action"] == "ADOPT_EXISTING_C4F"
    ]

    if len(adopt_rows) != 1:
        raise RuntimeError(
            "AIFMD must have exactly one ADOPT_EXISTING_C4F row"
        )

    adopt = adopt_rows[0]

    if str(adopt.get("existing_page_id") or "") != ADOPT_PAGE_ID:
        raise RuntimeError("AIFMD adopt page ID is not 3080230")

    if state_path.exists():
        return

    old_state = load_json(C4F_STATE)
    old_ops = old_state.get("operations") or {}
    source_row = old_ops.get(adopt["operation_key"])

    if not isinstance(source_row, dict):
        raise RuntimeError(
            "Could not seed Chapter SUCCESS from certified C4F state"
        )

    if source_row.get("status") != "SUCCESS":
        raise RuntimeError("Certified Chapter source row is not SUCCESS")

    if str(source_row.get("page_id")) != ADOPT_PAGE_ID:
        raise RuntimeError("Certified Chapter page ID mismatch")

    if str(source_row.get("title") or "") != adopt["title"]:
        raise RuntimeError("Certified Chapter title mismatch")

    seed = {
        "schema_version": 1,
        "operations": {
            adopt["operation_key"]: copy.deepcopy(source_row),
        },
    }

    atomic_write_json(state_path, seed)


def state_anatomy(
    state_path: Path,
    manifest_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Runtime state certification by stable title identity.

    C5-V2 planning operation keys for newly created structural pages contain
    synthetic parent IDs. Real runtime operation keys contain real Confluence
    parent IDs. Therefore structural operation_key equality is NOT a stable
    rollout oracle.

    C5-V2 already certified all 5,910 visible titles globally unique. Within a
    document, exact title identity + status + persisted page_id is therefore
    the stable certification surface.
    """
    expected_by_title = {
        row["title"]: row
        for row in manifest_rows
    }

    if len(expected_by_title) != len(manifest_rows):
        raise RuntimeError(
            "Manifest rows for document do not have unique titles"
        )

    if not state_path.exists():
        return {
            "exists": False,
            "operation_count": 0,
            "success": 0,
            "failed": 0,
            "exhausted": 0,
            "other": 0,
            "unexpected_titles": [],
            "missing_titles": sorted(expected_by_title),
            "duplicate_titles": [],
            "success_without_page_id": [],
            "exact_title_set": False,
            "all_success": False,
        }

    state = load_json(state_path)
    operations = state.get("operations") or {}

    statuses = Counter()
    title_to_rows: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    malformed_keys = []

    for key, row in operations.items():
        if not isinstance(row, dict):
            malformed_keys.append(key)
            continue

        status = str(row.get("status") or "")
        statuses[status] += 1

        title = str(row.get("title") or "")
        title_to_rows[title].append((key, row))

    actual_titles = set(title_to_rows)
    expected_titles = set(expected_by_title)

    unexpected_titles = sorted(actual_titles - expected_titles)
    missing_titles = sorted(expected_titles - actual_titles)
    duplicate_titles = sorted(
        title
        for title, rows in title_to_rows.items()
        if len(rows) != 1
    )

    success_without_page_id = sorted(
        title
        for title, rows in title_to_rows.items()
        for _, row in rows
        if row.get("status") == "SUCCESS"
        and row.get("page_id") is None
    )

    exact_title_set = (
        not malformed_keys
        and not unexpected_titles
        and not missing_titles
        and not duplicate_titles
        and len(operations) == len(expected_by_title)
    )

    return {
        "exists": True,
        "schema_version": state.get("schema_version"),
        "operation_count": len(operations),
        "expected_operation_count": len(expected_by_title),
        "success": statuses.get("SUCCESS", 0),
        "failed": statuses.get("FAILED", 0),
        "exhausted": statuses.get("EXHAUSTED", 0),
        "other": sum(
            count
            for status, count in statuses.items()
            if status not in {"SUCCESS", "FAILED", "EXHAUSTED"}
        ),
        "malformed_keys": malformed_keys,
        "unexpected_titles": unexpected_titles,
        "missing_titles": missing_titles,
        "duplicate_titles": duplicate_titles,
        "success_without_page_id": success_without_page_id,
        "exact_title_set": exact_title_set,
        "all_success": (
            exact_title_set
            and statuses.get("SUCCESS", 0) == len(expected_by_title)
            and statuses.get("FAILED", 0) == 0
            and statuses.get("EXHAUSTED", 0) == 0
            and not success_without_page_id
        ),
    }



def combined_state_digest() -> str:
    rows = []

    for path in sorted(STATES_DIR.glob("*.json")):
        rows.append(
            path.name + " " + digest(path)
        )

    return text_digest("\n".join(rows) + ("\n" if rows else ""))


def build_progress(
    manifest_by_reg: dict[str, list[dict[str, Any]]],
    batches: list[dict[str, Any]],
) -> dict[str, Any]:
    docs = {}
    total_success = 0
    total_failed = 0
    total_exhausted = 0
    total_state_ops = 0

    for reg_id in sorted(manifest_by_reg):
        anatomy = state_anatomy(
            state_path_for(reg_id),
            manifest_by_reg[reg_id],
        )
        docs[reg_id] = anatomy
        total_success += anatomy["success"]
        total_failed += anatomy["failed"]
        total_exhausted += anatomy["exhausted"]
        total_state_ops += anatomy["operation_count"]

    completed_docs = sum(
        1
        for anatomy in docs.values()
        if anatomy["all_success"]
    )

    completed_batches = []

    for batch in batches:
        if all(
            docs[reg_id]["all_success"]
            for reg_id in batch["reg_ids"]
        ):
            completed_batches.append(batch["batch_index"])

    return {
        "updated_at_utc": now_utc(),
        "documents_total": len(manifest_by_reg),
        "documents_complete": completed_docs,
        "logical_operations_total": EXPECTED_OPS,
        "state_operations_present": total_state_ops,
        "success_operations": total_success,
        "failed_operations": total_failed,
        "exhausted_operations": total_exhausted,
        "completed_batches": completed_batches,
        "completed_batch_count": len(completed_batches),
        "document_states": docs,
        "combined_state_digest": combined_state_digest(),
    }


def validate_historical_v1_meta() -> dict[str, Any]:
    meta = load_json(META_PATH)

    expected = {
        "schema_version": 1,
        "script_sha256": EXPECTED_C6_V1_HARNESS_SHA256,
        "production_sha256": EXPECTED_PRODUCTION_SHA256,
        "stage4_sums_sha256": EXPECTED_STAGE4_SHA256,
        "c4f_state_sha256": EXPECTED_C4F_STATE_SHA256,
        "c5_v2_harness_sha256": EXPECTED_C5_V2_HARNESS_SHA256,
        "c5_v2_evidence_sha256": EXPECTED_C5_V2_EVIDENCE_SHA256,
        "c5_v2_manifest_sha256": EXPECTED_C5_V2_MANIFEST_SHA256,
        "c5_v2_batches_sha256": EXPECTED_C5_V2_BATCHES_SHA256,
        "c5_v2_inventory_sha256": EXPECTED_C5_V2_INVENTORY_SHA256,
        "c5_v2_existing_sha256": EXPECTED_C5_V2_EXISTING_SHA256,
        "expected_docs": EXPECTED_DOCS,
        "expected_ops": EXPECTED_OPS,
        "expected_create": EXPECTED_CREATE,
        "expected_update": EXPECTED_UPDATE,
        "expected_adopt": EXPECTED_ADOPT,
        "expected_mutations": EXPECTED_MUTATIONS,
        "root_page_id": ROOT_PAGE_ID,
        "space_id": TARGET_SPACE_ID,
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
            "Historical C6 rollout_meta.json changed: " + repr(mismatches)
        )

    return meta


def exact_legacy_partial_anatomy() -> dict[str, Any]:
    if not FIRST_PARTIAL_STATE.exists():
        raise RuntimeError("Expected first partial C6 document state is missing")

    state = load_json(FIRST_PARTIAL_STATE)
    operations = state.get("operations") or {}

    if state.get("schema_version") != 1:
        raise RuntimeError("First partial state schema_version is not 1")

    if len(operations) != 47:
        raise RuntimeError(
            "First partial state must have exactly 47 operations, got "
            + str(len(operations))
        )

    success_rows = []
    exhausted_rows = []
    other_rows = []

    signature = "Parent operation absent from state: page:C5V2:"

    for key, row in operations.items():
        if not isinstance(row, dict):
            other_rows.append((key, row))
            continue

        status = row.get("status")

        if status == "SUCCESS":
            success_rows.append((key, row))
        elif status == "EXHAUSTED":
            exhausted_rows.append((key, row))
        else:
            other_rows.append((key, row))

    if len(success_rows) != 7:
        raise RuntimeError(
            "Legacy partial state must have exactly 7 SUCCESS, got "
            + str(len(success_rows))
        )

    if len(exhausted_rows) != 40:
        raise RuntimeError(
            "Legacy partial state must have exactly 40 EXHAUSTED, got "
            + str(len(exhausted_rows))
        )

    if other_rows:
        raise RuntimeError(
            "Legacy partial state contains unexpected statuses/rows: "
            + repr([key for key, _ in other_rows])
        )

    success_page_ids = [
        str(row.get("page_id"))
        for _, row in success_rows
        if row.get("page_id") is not None
    ]

    if len(success_page_ids) != 7 or len(set(success_page_ids)) != 7:
        raise RuntimeError(
            "The 7 legacy SUCCESS rows must have 7 distinct page_ids"
        )

    bad_exhausted = []

    for key, row in exhausted_rows:
        serialized = json.dumps(row, ensure_ascii=False, sort_keys=True)
        if signature not in serialized:
            bad_exhausted.append(key)

    if bad_exhausted:
        raise RuntimeError(
            "Not all 40 EXHAUSTED rows have the synthetic-parent failure signature: "
            + repr(bad_exhausted[:10])
        )

    return {
        "state": state,
        "success_keys": [key for key, _ in success_rows],
        "success_page_ids": success_page_ids,
        "exhausted_keys": [key for key, _ in exhausted_rows],
        "state_sha256": digest(FIRST_PARTIAL_STATE),
    }


def validate_v1_partial_evidence() -> dict[str, Any]:
    if digest(C6_V1_HARNESS) != EXPECTED_C6_V1_HARNESS_SHA256:
        raise RuntimeError("Historical C6-V1 harness hash changed")

    if digest(C6_V1_RUN_EVIDENCE) != EXPECTED_C6_V1_RUN_EVIDENCE_SHA256:
        raise RuntimeError("Historical C6-V1 run evidence hash changed")

    if digest(JOURNAL_PATH) != EXPECTED_C6_V1_JOURNAL_SHA256:
        raise RuntimeError("Historical C6-V1 mutation journal hash changed")

    if digest(PROGRESS_PATH) != EXPECTED_C6_V1_PROGRESS_SHA256:
        raise RuntimeError("Historical C6-V1 progress hash changed")

    run = load_json(C6_V1_RUN_EVIDENCE)

    checks = {
        "classification_partial_persisted": (
            run.get("classification")
            == "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_PARTIAL_PERSISTED"
        ),
        "status_partial_red": run.get("status") == "PARTIAL_RED",
        "mutation_attempts_7": (
            run.get("network_mutation_attempt_count") == 7
        ),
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
    }

    if not all(checks.values()):
        raise RuntimeError(
            "Historical C6-V1 partial evidence semantic gate failed: "
            + repr(checks)
        )

    return checks


def migrate_legacy_parent_manifest_exhausted_once(
    *,
    current_script_sha: str,
) -> dict[str, Any]:
    """
    First V2 invocation only:
    - freeze V1 partial evidence;
    - backup the first document state byte-for-byte;
    - preserve 7 SUCCESS exactly;
    - rearm exactly 40 synthetic-parent EXHAUSTED rows to FAILED/attempts=0;
    - write continuation_meta_v2.json.

    Subsequent V2 invocations validate continuation_meta and do not remigrate.
    """
    if CONTINUATION_META_PATH.exists():
        continuation = load_json(CONTINUATION_META_PATH)

        expected = {
            "schema_version": 2,
            "script_sha256": current_script_sha,
            "historical_c6_v1_harness_sha256": EXPECTED_C6_V1_HARNESS_SHA256,
            "historical_c6_v1_run_evidence_sha256": EXPECTED_C6_V1_RUN_EVIDENCE_SHA256,
            "pre_recovery_journal_sha256": EXPECTED_C6_V1_JOURNAL_SHA256,
            "pre_recovery_progress_sha256": EXPECTED_C6_V1_PROGRESS_SHA256,
            "first_partial_reg_id": FIRST_PARTIAL_REG_ID,
            "rearmed_exhausted_count": 40,
            "preserved_success_count": 7,
        }

        mismatches = {
            key: {"expected": value, "actual": continuation.get(key)}
            for key, value in expected.items()
            if continuation.get(key) != value
        }

        if mismatches:
            raise RuntimeError(
                "Existing C6-V2 continuation_meta mismatch: " + repr(mismatches)
            )

        backup_sha = continuation.get("pre_recovery_state_sha256")

        if not FIRST_PARTIAL_BACKUP.exists():
            raise RuntimeError("C6-V2 pre-recovery state backup is missing")

        if digest(FIRST_PARTIAL_BACKUP) != backup_sha:
            raise RuntimeError("C6-V2 pre-recovery state backup hash changed")

        return {
            "mode": "RESUME_EXISTING_V2_CONTINUATION",
            "continuation_meta": continuation,
        }

    validate_v1_partial_evidence()
    anatomy = exact_legacy_partial_anatomy()

    if FIRST_PARTIAL_BACKUP.exists():
        raise RuntimeError(
            "C6-V2 backup exists without continuation_meta; refusing implicit recovery"
        )

    FIRST_PARTIAL_BACKUP.write_bytes(FIRST_PARTIAL_STATE.read_bytes())

    if digest(FIRST_PARTIAL_BACKUP) != anatomy["state_sha256"]:
        raise RuntimeError("C6-V2 backup hash differs from pre-recovery state")

    state = copy.deepcopy(anatomy["state"])
    operations = state["operations"]
    migrated_at = now_utc()

    for key in anatomy["exhausted_keys"]:
        row = operations[key]
        previous = copy.deepcopy(row)

        history = row.get("recovery_history")
        if not isinstance(history, list):
            history = []

        history.append(
            {
                "at_utc": migrated_at,
                "reason": (
                    "P1-07C6-V2: rearm synthetic C5V2 parent-key harness/orchestrator "
                    "failure; no remote mutation was attempted for this operation"
                ),
                "previous": previous,
            }
        )

        row["recovery_history"] = history
        row["status"] = "FAILED"
        row["attempts"] = 0
        row["page_id"] = None
        row["action"] = None

        for optional_key in (
            "last_http_status",
            "http_status",
        ):
            if optional_key in row:
                row[optional_key] = None

        row["last_error"] = (
            "P1-07C6-V2_REARMED_SYNTHETIC_PARENT_MANIFEST_ORCHESTRATOR_RED"
        )

    # Preserve the 7 SUCCESS rows byte-semantically.
    original_ops = anatomy["state"]["operations"]

    for key in anatomy["success_keys"]:
        if operations[key] != original_ops[key]:
            raise RuntimeError("A preserved SUCCESS row changed during migration")

    atomic_write_json(FIRST_PARTIAL_STATE, state)

    migrated = state_anatomy(
        FIRST_PARTIAL_STATE,
        [
            row
            for row in load_jsonl(C5_V2_MANIFEST)
            if row["reg_id"] == FIRST_PARTIAL_REG_ID
        ],
    )

    if not (
        migrated["operation_count"] == 47
        and migrated["success"] == 7
        and migrated["failed"] == 40
        and migrated["exhausted"] == 0
    ):
        raise RuntimeError(
            "C6-V2 migrated state anatomy is not 7 SUCCESS + 40 FAILED: "
            + repr(migrated)
        )

    continuation = {
        "schema_version": 2,
        "created_at_utc": migrated_at,
        "script_sha256": current_script_sha,
        "historical_c6_v1_harness_sha256": EXPECTED_C6_V1_HARNESS_SHA256,
        "historical_c6_v1_run_evidence_sha256": EXPECTED_C6_V1_RUN_EVIDENCE_SHA256,
        "pre_recovery_journal_sha256": EXPECTED_C6_V1_JOURNAL_SHA256,
        "pre_recovery_progress_sha256": EXPECTED_C6_V1_PROGRESS_SHA256,
        "first_partial_reg_id": FIRST_PARTIAL_REG_ID,
        "pre_recovery_state_sha256": anatomy["state_sha256"],
        "backup_path": FIRST_PARTIAL_BACKUP.relative_to(ROOT).as_posix(),
        "backup_sha256": digest(FIRST_PARTIAL_BACKUP),
        "preserved_success_count": 7,
        "preserved_success_page_ids": sorted(anatomy["success_page_ids"]),
        "rearmed_exhausted_count": 40,
        "post_migration_state_sha256": digest(FIRST_PARTIAL_STATE),
    }

    write_json_once(CONTINUATION_META_PATH, continuation)

    append_journal(
        {
            "event": "LOCAL_STATE_RECOVERY_MIGRATION",
            "at_utc": migrated_at,
            "reg_id": FIRST_PARTIAL_REG_ID,
            "reason": (
                "Rearmed exactly 40 EXHAUSTED operations caused by synthetic "
                "C5V2 parent operation keys; preserved 7 SUCCESS operations"
            ),
            "pre_recovery_state_sha256": anatomy["state_sha256"],
            "backup_sha256": digest(FIRST_PARTIAL_BACKUP),
            "post_migration_state_sha256": digest(FIRST_PARTIAL_STATE),
            "remote_write": False,
        }
    )

    return {
        "mode": "FIRST_V2_MIGRATION_APPLIED",
        "continuation_meta": continuation,
    }



def main() -> int:
    print("=" * 120)
    print("P1-07C6-V2 — GUARDED CONTINUATION OF FULL REAL CONFLUENCE AUTO-ROLLOUT")
    print("=" * 120)

    script_path = Path(__file__).resolve()
    script_sha = digest(script_path)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")

    run_evidence = {
        "phase": "P1-07C6-V2",
        "run_id": run_id,
        "script_sha256": script_sha,
        "status": "RUNNING",
        "classification": None,
        "started_at_utc": now_utc(),
        "checks": {},
        "network_requests": [],
        "network_write_attempts": [],
        "batches_started": [],
        "documents_attempted": [],
        "error": None,
        "secrets": {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        },
    }

    import requests

    network_requests: list[dict[str, Any]] = []
    mutation_attempts: list[dict[str, Any]] = []
    original_request = requests.sessions.Session.request

    create_titles_global: set[str] = set()
    update_title_to_page: dict[str, str] = {}

    def guarded_request(
        session,
        method,
        url,
        *args,
        **kwargs,
    ):
        method_upper = str(method).upper()
        cleaned = clean_url(url)

        row = {
            "method": method_upper,
            "url": cleaned,
        }
        network_requests.append(row)

        if method_upper in {"DELETE", "PATCH"}:
            mutation_attempts.append(row)
            raise AssertionError(
                "P1-07C6 globally blocks DELETE/PATCH"
            )

        if method_upper == "POST":
            allowed_url = TARGET_URL + "/api/v2/pages"

            if cleaned != allowed_url:
                mutation_attempts.append(row)
                raise AssertionError(
                    "P1-07C6 POST URL blocked: " + cleaned
                )

            payload = kwargs.get("json") or {}
            title = str(payload.get("title") or "")

            if title not in create_titles_global:
                mutation_attempts.append(
                    {
                        **row,
                        "title": title,
                        "blocked": True,
                    }
                )
                raise AssertionError(
                    "P1-07C6 POST title is not in frozen CREATE allowlist"
                )

            mutation_attempts.append(
                {
                    **row,
                    "title": title,
                }
            )

        elif method_upper == "PUT":
            prefix = TARGET_URL + "/api/v2/pages/"

            if not cleaned.startswith(prefix):
                mutation_attempts.append(row)
                raise AssertionError(
                    "P1-07C6 PUT URL blocked: " + cleaned
                )

            page_id = cleaned[len(prefix):]

            if "/" in page_id or page_id not in ALLOWED_UPDATE_PAGE_IDS:
                mutation_attempts.append(
                    {
                        **row,
                        "page_id": page_id,
                        "blocked": True,
                    }
                )
                raise AssertionError(
                    "P1-07C6 PUT target is not one of the exact three certified pages"
                )

            payload = kwargs.get("json") or {}
            title = str(payload.get("title") or "")

            if update_title_to_page.get(title) != page_id:
                mutation_attempts.append(
                    {
                        **row,
                        "page_id": page_id,
                        "title": title,
                        "blocked": True,
                    }
                )
                raise AssertionError(
                    "P1-07C6 PUT title/page allowlist mismatch"
                )

            mutation_attempts.append(
                {
                    **row,
                    "page_id": page_id,
                    "title": title,
                }
            )

        elif method_upper != "GET":
            mutation_attempts.append(row)
            raise AssertionError(
                "P1-07C6 blocks unsupported HTTP method " + method_upper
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
        STAGE4_SUMS,
        C4F_STATE,
        C5_V2_HARNESS,
        C5_V2_EVIDENCE,
        C5_V2_MANIFEST,
        C5_V2_BATCHES,
        C5_V2_INVENTORY,
        C5_V2_EXISTING,
        C6_V1_HARNESS,
        C6_V1_RUN_EVIDENCE,
    ]
    protected_before = {
        str(path): path.read_bytes()
        for path in protected_paths
    }

    try:
        print()
        print("1. ACKNOWLEDGEMENTS / FROZEN C5-V2 CONTRACT")
        print("-" * 120)

        for name, expected in ACKS.items():
            actual = os.environ.get(name, "")
            passed = actual == expected
            print(name + ":", "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    f"{name} must equal {expected!r}"
                )

        frozen = {
            PRODUCTION: EXPECTED_PRODUCTION_SHA256,
            STAGE4_SUMS: EXPECTED_STAGE4_SHA256,
            C4F_STATE: EXPECTED_C4F_STATE_SHA256,
            C5_V2_HARNESS: EXPECTED_C5_V2_HARNESS_SHA256,
            C5_V2_EVIDENCE: EXPECTED_C5_V2_EVIDENCE_SHA256,
            C5_V2_MANIFEST: EXPECTED_C5_V2_MANIFEST_SHA256,
            C5_V2_BATCHES: EXPECTED_C5_V2_BATCHES_SHA256,
            C5_V2_INVENTORY: EXPECTED_C5_V2_INVENTORY_SHA256,
            C5_V2_EXISTING: EXPECTED_C5_V2_EXISTING_SHA256,
        }

        for path, expected_sha in frozen.items():
            actual = digest(path)
            passed = actual == expected_sha
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: " + str(path.relative_to(ROOT))
                )

        c5 = load_json(C5_V2_EVIDENCE)
        c5_green = (
            c5.get("status") == "GREEN"
            and c5.get("classification")
            == "FULL_CONFLUENCE_ROLLOUT_PREFLIGHT_GREEN_V2"
            and c5.get("rollout_ready") is True
            and c5.get("network_write_attempts") == []
            and c5.get("classification_counts")
            == {
                "ADOPT_EXISTING_C4F": 1,
                "CREATE": 5906,
                "UPDATE_EXISTING_C4F": 3,
            }
        )
        print("C5-V2 semantic GREEN:", "PASS" if c5_green else "FAIL")

        if not c5_green:
            raise RuntimeError("C5-V2 semantic GREEN gate failed")

        # Historical partial rollout evidence is immutable and is the only
        # state this V2 continuation is authorized to recover from.
        if digest(C6_V1_HARNESS) != EXPECTED_C6_V1_HARNESS_SHA256:
            raise RuntimeError("Historical C6-V1 harness hash changed")
        if digest(C6_V1_RUN_EVIDENCE) != EXPECTED_C6_V1_RUN_EVIDENCE_SHA256:
            raise RuntimeError("Historical C6-V1 run evidence hash changed")

        print("historical C6-V1 harness: PASS")
        print("historical C6-V1 partial evidence: PASS")

        run_evidence["checks"]["frozen_c5_v2_green"] = True
        run_evidence["checks"]["historical_c6_v1_partial_frozen"] = True

        print()
        print("2. LOAD SEALED MANIFEST / BATCHES")
        print("-" * 120)

        manifest_rows = load_jsonl(C5_V2_MANIFEST)
        batches_payload = load_json(C5_V2_BATCHES)
        batches = batches_payload.get("batches") or []

        counts = Counter(
            row.get("rollout_action")
            for row in manifest_rows
        )

        manifest_checks = {
            "rows_5910": len(manifest_rows) == EXPECTED_OPS,
            "create_5906": counts["CREATE"] == EXPECTED_CREATE,
            "update_3": counts["UPDATE_EXISTING_C4F"] == EXPECTED_UPDATE,
            "adopt_1": counts["ADOPT_EXISTING_C4F"] == EXPECTED_ADOPT,
            "batch_count_13": len(batches) == EXPECTED_BATCHES,
            "all_titles_unique": (
                len({row["title"] for row in manifest_rows})
                == EXPECTED_OPS
            ),
            "all_composite_keys_unique": (
                len(
                    {
                        row["composite_operation_key"]
                        for row in manifest_rows
                    }
                )
                == EXPECTED_OPS
            ),
        }

        for name, passed in manifest_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(manifest_checks.values()):
            raise RuntimeError("C5-V2 manifest/batch anatomy changed")

        manifest_by_reg: dict[str, list[dict[str, Any]]] = defaultdict(list)
        manifest_by_title: dict[str, dict[str, Any]] = {}

        for row in manifest_rows:
            manifest_by_reg[row["reg_id"]].append(row)
            manifest_by_title[row["title"]] = row

        if len(manifest_by_reg) != EXPECTED_DOCS:
            raise RuntimeError("Manifest does not contain 256 reg_ids")

        create_titles_global.update(
            row["title"]
            for row in manifest_rows
            if row["rollout_action"] == "CREATE"
        )

        update_title_to_page.update(
            {
                row["title"]: str(row["existing_page_id"])
                for row in manifest_rows
                if row["rollout_action"] == "UPDATE_EXISTING_C4F"
            }
        )

        if set(update_title_to_page.values()) != ALLOWED_UPDATE_PAGE_IDS:
            raise RuntimeError("Frozen three UPDATE page IDs mismatch")

        run_evidence["checks"]["manifest_batch_contract_green"] = True

        print()
        print("3. ENVIRONMENT / AUTH")
        print("-" * 120)

        url = (
            os.environ.get("EKB_CONFLUENCE_URL", "").strip().rstrip("/")
        )
        space_key = os.environ.get(
            "EKB_CONFLUENCE_SPACE_KEY",
            "",
        ).strip()
        user = os.environ.get(
            "EKB_CONFLUENCE_USER",
            "",
        ).strip()
        password = os.environ.get(
            "EKB_CONFLUENCE_PASSWORD",
            "",
        )

        env_checks = {
            "url_exact": url == TARGET_URL,
            "space_key_exact": space_key == TARGET_SPACE_KEY,
            "user_exact": user == TARGET_USER,
            "token_present": bool(password),
        }

        for name, passed in env_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(env_checks.values()):
            raise RuntimeError(
                "Confluence environment/token gate failed"
            )

        session = requests.Session()
        session.auth = (user, password)
        session.headers.update(
            {
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
        )

        auth = session.get(
            url + "/rest/api/user/current",
            timeout=30,
        )

        print("current user HTTP:", auth.status_code)

        if auth.status_code != 200:
            raise RuntimeError("Confluence authentication failed")

        run_evidence["checks"]["environment_auth_green"] = True

        print()
        print("4. VALIDATE HISTORICAL PARTIAL + GUARDED STATE RECOVERY")
        print("-" * 120)

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        STATES_DIR.mkdir(parents=True, exist_ok=True)
        RUNS_DIR.mkdir(parents=True, exist_ok=True)

        if not META_PATH.exists():
            raise RuntimeError(
                "Historical C6 rollout_meta.json is missing; V2 is continuation-only"
            )

        meta = validate_historical_v1_meta()
        print("historical V1 rollout_meta: PASS")
        print("rollout created_at_utc:", meta.get("created_at_utc"))

        recovery = migrate_legacy_parent_manifest_exhausted_once(
            current_script_sha=script_sha,
        )

        print("C6-V2 recovery mode:", recovery["mode"])
        print(
            "preserved SUCCESS:",
            recovery["continuation_meta"]["preserved_success_count"],
        )
        print(
            "rearmed EXHAUSTED:",
            recovery["continuation_meta"]["rearmed_exhausted_count"],
        )

        run_evidence["continuation_recovery"] = recovery
        run_evidence["checks"]["guarded_parent_manifest_recovery_green"] = True

        initial_progress = build_progress(
            manifest_by_reg,
            batches,
        )
        atomic_write_json(PROGRESS_PATH, initial_progress)

        print(
            "progress before run: docs "
            + str(initial_progress["documents_complete"])
            + "/"
            + str(EXPECTED_DOCS)
            + ", SUCCESS ops "
            + str(initial_progress["success_operations"])
            + "/"
            + str(EXPECTED_OPS)
        )

        if COMPLETED_PATH.exists():
            completed = load_json(COMPLETED_PATH)
            if (
                completed.get("status") == "GREEN"
                and completed.get("classification")
                == "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_GREEN_V2"
            ):
                print("C6 already completed GREEN; no mutation will be replayed.")
            else:
                raise RuntimeError(
                    "COMPLETED.json exists but is not exact GREEN"
                )

        run_evidence["checks"]["resumable_run_initialized_green"] = True

        print()
        print("5. AUTO-RUN ALL 13 BATCHES")
        print("-" * 120)

        confluencer = importlib.import_module("modules.confluencer")
        publish_regulation = confluencer.publish_regulation
        control_cls = confluencer.PublicationControlPlane

        stop_requested = False

        for batch in batches:
            batch_index = int(batch["batch_index"])
            reg_ids = list(batch["reg_ids"])

            run_evidence["batches_started"].append(batch_index)

            print()
            print(
                "BATCH "
                + str(batch_index)
                + "/"
                + str(len(batches))
                + " — docs="
                + str(len(reg_ids))
                + " planned_mutations="
                + str(batch["planned_mutations"])
            )

            for doc_position, reg_id in enumerate(reg_ids, start=1):
                rows = manifest_by_reg[reg_id]
                state_path = state_path_for(reg_id)

                seed_aifmd_adopt_if_needed(
                    reg_id=reg_id,
                    state_path=state_path,
                    manifest_rows=rows,
                )

                before_anatomy = state_anatomy(
                    state_path,
                    rows,
                )

                if before_anatomy["all_success"]:
                    print(
                        "  "
                        + reg_id
                        + " "
                        + str(doc_position)
                        + "/"
                        + str(len(reg_ids))
                        + " SKIP already complete"
                    )
                    continue

                if (
                    before_anatomy["exhausted"] > 0
                    or before_anatomy["failed"] > 0
                ):
                    print(
                        "  "
                        + reg_id
                        + " RESUME from persisted non-success state"
                    )

                expected_mutations_doc = sum(
                    1
                    for row in rows
                    if row["rollout_action"]
                    in {
                        "CREATE",
                        "UPDATE_EXISTING_C4F",
                    }
                )

                run_evidence["documents_attempted"].append(reg_id)

                delegate = RealRolloutDelegate(
                    session=session,
                    base_url=url,
                    reg_id=reg_id,
                    state_path=state_path,
                    manifest_by_title={
                        row["title"]: row
                        for row in rows
                    },
                    create_titles=create_titles_global,
                    allowed_update_page_ids=ALLOWED_UPDATE_PAGE_IDS,
                )

                cp = control_cls(
                    client=delegate,
                    state_path=state_path,
                    max_pages=max(1, expected_mutations_doc),
                    max_retries=2,
                    dry_run=False,
                )

                chunked_path = find_chunked_file(reg_id)

                print(
                    "  "
                    + reg_id
                    + " "
                    + str(doc_position)
                    + "/"
                    + str(len(reg_ids))
                    + " ops="
                    + str(len(rows))
                    + " mutations="
                    + str(expected_mutations_doc)
                )

                try:
                    result = publish_regulation(
                        reg_id=reg_id,
                        json_chunked_path=chunked_path,
                        client=delegate,
                        root_page_id=ROOT_PAGE_ID,
                        control_plane=cp,
                    )
                except Exception as exc:
                    append_journal(
                        {
                            "event": "DOCUMENT_INVOCATION_EXCEPTION",
                            "at_utc": now_utc(),
                            "reg_id": reg_id,
                            "error": f"{type(exc).__name__}: {exc}",
                        }
                    )
                    print(
                        "  "
                        + reg_id
                        + " EXCEPTION "
                        + f"{type(exc).__name__}: {exc}"
                    )
                    stop_requested = True
                    break

                after_anatomy = state_anatomy(
                    state_path,
                    rows,
                )

                print(
                    "  "
                    + reg_id
                    + " result="
                    + repr(result)
                    + " success="
                    + str(after_anatomy["success"])
                    + "/"
                    + str(after_anatomy["expected_operation_count"])
                    + " failed="
                    + str(after_anatomy["failed"])
                    + " exhausted="
                    + str(after_anatomy["exhausted"])
                )

                if not after_anatomy["all_success"]:
                    stop_requested = True
                    break

                progress = build_progress(
                    manifest_by_reg,
                    batches,
                )
                atomic_write_json(PROGRESS_PATH, progress)

            progress = build_progress(
                manifest_by_reg,
                batches,
            )
            atomic_write_json(PROGRESS_PATH, progress)

            print(
                "BATCH "
                + str(batch_index)
                + " checkpoint: docs_complete="
                + str(progress["documents_complete"])
                + "/"
                + str(EXPECTED_DOCS)
                + " success_ops="
                + str(progress["success_operations"])
                + "/"
                + str(EXPECTED_OPS)
                + " failed="
                + str(progress["failed_operations"])
                + " exhausted="
                + str(progress["exhausted_operations"])
            )

            if stop_requested:
                print(
                    "AUTO-ROLLOUT STOPPED at first non-GREEN document. "
                    "Persistent state/journal preserved; rerun this same script "
                    "only after inspecting the run evidence."
                )
                break

        print()
        print("6. FINAL / PARTIAL STATE SEAL")
        print("-" * 120)

        final_progress = build_progress(
            manifest_by_reg,
            batches,
        )
        atomic_write_json(PROGRESS_PATH, final_progress)

        protected_checks = {
            "production_byte_identical": (
                PRODUCTION.read_bytes()
                == protected_before[str(PRODUCTION)]
            ),
            "stage4_byte_identical": (
                STAGE4_SUMS.read_bytes()
                == protected_before[str(STAGE4_SUMS)]
            ),
            "c4f_state_byte_identical": (
                C4F_STATE.read_bytes()
                == protected_before[str(C4F_STATE)]
            ),
            "c5_v2_harness_byte_identical": (
                C5_V2_HARNESS.read_bytes()
                == protected_before[str(C5_V2_HARNESS)]
            ),
            "c5_v2_evidence_byte_identical": (
                C5_V2_EVIDENCE.read_bytes()
                == protected_before[str(C5_V2_EVIDENCE)]
            ),
            "c5_v2_manifest_byte_identical": (
                C5_V2_MANIFEST.read_bytes()
                == protected_before[str(C5_V2_MANIFEST)]
            ),
            "c5_v2_batches_byte_identical": (
                C5_V2_BATCHES.read_bytes()
                == protected_before[str(C5_V2_BATCHES)]
            ),
            "c5_v2_inventory_byte_identical": (
                C5_V2_INVENTORY.read_bytes()
                == protected_before[str(C5_V2_INVENTORY)]
            ),
            "c5_v2_existing_byte_identical": (
                C5_V2_EXISTING.read_bytes()
                == protected_before[str(C5_V2_EXISTING)]
            ),
            "historical_c6_v1_harness_byte_identical": (
                C6_V1_HARNESS.read_bytes()
                == protected_before[str(C6_V1_HARNESS)]
            ),
            "historical_c6_v1_evidence_byte_identical": (
                C6_V1_RUN_EVIDENCE.read_bytes()
                == protected_before[str(C6_V1_RUN_EVIDENCE)]
            ),
            "zero_delete_requests": all(
                row["method"] != "DELETE"
                for row in mutation_attempts
            ),
            "zero_patch_requests": all(
                row["method"] != "PATCH"
                for row in mutation_attempts
            ),
            "put_targets_subset_exact_three": all(
                (
                    row["method"] != "PUT"
                    or row.get("page_id") in ALLOWED_UPDATE_PAGE_IDS
                )
                for row in mutation_attempts
            ),
            "post_titles_subset_create_allowlist": all(
                (
                    row["method"] != "POST"
                    or row.get("title") in create_titles_global
                )
                for row in mutation_attempts
            ),
        }

        for name, passed in protected_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(protected_checks.values()):
            raise RuntimeError(
                "C6 protected artifact/mutation allowlist seal failed"
            )

        full_green = (
            final_progress["documents_complete"] == EXPECTED_DOCS
            and final_progress["success_operations"] == EXPECTED_OPS
            and final_progress["failed_operations"] == 0
            and final_progress["exhausted_operations"] == 0
            and final_progress["completed_batch_count"] == EXPECTED_BATCHES
        )

        run_evidence["progress_final"] = final_progress
        run_evidence["protected_checks"] = protected_checks
        run_evidence["checks"]["protected_artifacts_green"] = True

        if full_green:
            completed_payload = {
                "status": "GREEN",
                "classification": "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_GREEN_V2",
                "completed_at_utc": now_utc(),
                "script_sha256": script_sha,
                "production_sha256": EXPECTED_PRODUCTION_SHA256,
                "stage4_sums_sha256": EXPECTED_STAGE4_SHA256,
                "c5_v2_evidence_sha256": EXPECTED_C5_V2_EVIDENCE_SHA256,
                "c5_v2_manifest_sha256": EXPECTED_C5_V2_MANIFEST_SHA256,
                "logical_operations": EXPECTED_OPS,
                "create_operations": EXPECTED_CREATE,
                "update_operations": EXPECTED_UPDATE,
                "adopt_operations": EXPECTED_ADOPT,
                "planned_mutations": EXPECTED_MUTATIONS,
                "documents": EXPECTED_DOCS,
                "batches": EXPECTED_BATCHES,
                "combined_state_digest": final_progress[
                    "combined_state_digest"
                ],
                "journal_sha256": (
                    digest(JOURNAL_PATH)
                    if JOURNAL_PATH.exists()
                    else None
                ),
            }

            if COMPLETED_PATH.exists():
                existing = load_json(COMPLETED_PATH)
                if existing != completed_payload:
                    # completion timestamp differs across rerun; preserve old exact
                    # completed file instead of overwriting.
                    completed_payload = existing
            else:
                write_json_once(
                    COMPLETED_PATH,
                    completed_payload,
                )

            run_evidence["status"] = "GREEN"
            run_evidence["classification"] = (
                "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_GREEN_V2"
            )
            run_evidence["decision"] = (
                "All 256 documents / 5,910 logical operations are SUCCESS in "
                "persistent per-document checkpoints after guarded recovery of "
                "the synthetic-parent orchestrator RED. C7 independent GET-only "
                "full seal is authorized."
            )

            print()
            print(
                "classification: FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_GREEN_V2"
            )
            print(
                "documents_complete:",
                final_progress["documents_complete"],
            )
            print(
                "success_operations:",
                final_progress["success_operations"],
            )
            print(
                "failed_operations:",
                final_progress["failed_operations"],
            )
            print(
                "exhausted_operations:",
                final_progress["exhausted_operations"],
            )
            print(
                "completed_batches:",
                final_progress["completed_batch_count"],
            )

        else:
            run_evidence["status"] = "PARTIAL_RED"
            run_evidence["classification"] = (
                "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_PARTIAL_PERSISTED_V2"
            )
            run_evidence["decision"] = (
                "The rollout is not complete. Persistent checkpoints and "
                "mutation journal are preserved. Do not delete/reset them. "
                "Inspect the first non-GREEN document before resuming."
            )

            print()
            print(
                "classification: FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_PARTIAL_PERSISTED_V2"
            )
            print(
                "documents_complete:",
                final_progress["documents_complete"],
            )
            print(
                "success_operations:",
                final_progress["success_operations"],
            )
            print(
                "failed_operations:",
                final_progress["failed_operations"],
            )
            print(
                "exhausted_operations:",
                final_progress["exhausted_operations"],
            )

    except Exception as exc:
        run_evidence["status"] = "RED"
        run_evidence["classification"] = (
            "FULL_REAL_CONFLUENCE_AUTO_ROLLOUT_GUARDED_RED_V2"
        )
        run_evidence["error"] = f"{type(exc).__name__}: {exc}"
        run_evidence["decision"] = (
            "Preserve all C6 state/journal/output exactly. No rollback/reset. "
            "If any mutation was attempted, diagnose before any rerun."
        )

        print()
        print(
            "P1-07C6-V2 RED:",
            run_evidence["error"],
        )

    finally:
        requests.sessions.Session.request = original_request

        run_evidence["network_requests"] = network_requests
        run_evidence["network_write_attempts"] = mutation_attempts
        run_evidence["network_request_count"] = len(network_requests)
        run_evidence["network_mutation_attempt_count"] = len(
            mutation_attempts
        )
        run_evidence["production_sha256_final"] = (
            digest(PRODUCTION)
            if PRODUCTION.is_file()
            else None
        )
        run_evidence["stage4_sums_sha256_final"] = (
            digest(STAGE4_SUMS)
            if STAGE4_SUMS.is_file()
            else None
        )
        run_evidence["c4f_state_sha256_final"] = (
            digest(C4F_STATE)
            if C4F_STATE.is_file()
            else None
        )
        run_evidence["journal_sha256_final"] = (
            digest(JOURNAL_PATH)
            if JOURNAL_PATH.exists()
            else None
        )
        run_evidence["progress_sha256_final"] = (
            digest(PROGRESS_PATH)
            if PROGRESS_PATH.exists()
            else None
        )
        run_evidence["completed_sha256_final"] = (
            digest(COMPLETED_PATH)
            if COMPLETED_PATH.exists()
            else None
        )
        run_evidence["continuation_meta_sha256_final"] = (
            digest(CONTINUATION_META_PATH)
            if CONTINUATION_META_PATH.exists()
            else None
        )
        run_evidence["first_partial_backup_sha256_final"] = (
            digest(FIRST_PARTIAL_BACKUP)
            if FIRST_PARTIAL_BACKUP.exists()
            else None
        )
        run_evidence["finished_at_utc"] = now_utc()
        run_evidence["secrets"] = {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        }

        RUNS_DIR.mkdir(parents=True, exist_ok=True)
        run_path = (
            RUNS_DIR
            / (
                run_id
                + "_p1_07c6_v2_guarded_continuation_auto_rollout.json"
            )
        )

        if run_path.exists():
            raise RuntimeError("Refusing to overwrite C6 run evidence")

        run_path.write_bytes(
            canonical_json_bytes(run_evidence)
        )

        print()
        print("Run evidence:", run_path.relative_to(ROOT))
        print("Run evidence SHA256:", digest(run_path))
        print(
            "Mutation journal:",
            JOURNAL_PATH.relative_to(ROOT)
            if JOURNAL_PATH.exists()
            else "<none>",
        )
        if JOURNAL_PATH.exists():
            print("Mutation journal SHA256:", digest(JOURNAL_PATH))
        print(
            "Progress:",
            PROGRESS_PATH.relative_to(ROOT)
            if PROGRESS_PATH.exists()
            else "<none>",
        )
        if PROGRESS_PATH.exists():
            print("Progress SHA256:", digest(PROGRESS_PATH))
        print(
            "Continuation meta:",
            CONTINUATION_META_PATH.relative_to(ROOT)
            if CONTINUATION_META_PATH.exists()
            else "<missing>",
        )
        if CONTINUATION_META_PATH.exists():
            print("Continuation meta SHA256:", digest(CONTINUATION_META_PATH))
        print(
            "Pre-recovery state backup:",
            FIRST_PARTIAL_BACKUP.relative_to(ROOT)
            if FIRST_PARTIAL_BACKUP.exists()
            else "<missing>",
        )
        if FIRST_PARTIAL_BACKUP.exists():
            print("Pre-recovery state backup SHA256:", digest(FIRST_PARTIAL_BACKUP))

        print(
            "COMPLETED:",
            COMPLETED_PATH.relative_to(ROOT)
            if COMPLETED_PATH.exists()
            else "<not complete>",
        )
        if COMPLETED_PATH.exists():
            print("COMPLETED SHA256:", digest(COMPLETED_PATH))
        print("Network requests:", len(network_requests))
        print("Mutation attempts:", len(mutation_attempts))
        print(
            "Production SHA256:",
            run_evidence["production_sha256_final"],
        )
        print(
            "C4F state SHA256:",
            run_evidence["c4f_state_sha256_final"],
        )
        print(
            "Stage4 sums SHA256:",
            run_evidence["stage4_sums_sha256_final"],
        )

    return 0 if run_evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
