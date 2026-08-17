"""
P1-07C5-V2 — FULL CONFLUENCE ROLLOUT PREFLIGHT (GET-ONLY FAST-TRACK)

Corrected after C5 RED / C5-D1 anatomy.

C5-D1 facts reproduced and sealed here:
- all 4 certified C4F titles biject to their exact real page IDs;
- all 4 live parents/status/space are correct for the historical bounded pilot;
- full AIFMD planning differs from the bounded C4F subset:
    * Regulation 3047427: body differs AND desired full-rollout parent is root 65825
      instead of pilot container 2981890 -> UPDATE_EXISTING_C4F
    * Chapter 3080230: body exact, desired parent already 3047427 -> ADOPT_EXISTING_C4F
    * Article 69-a 3440641: full body differs -> UPDATE_EXISTING_C4F
    * Article 69a 3375106: full body differs -> UPDATE_EXISTING_C4F
- the original C5 requirement "operation_key exact for all 4" was invalid for the
  Regulation because its operation identity contains the requested parent ID.
- the original C5 synthetic planner also made the Chapter key artificial.
  V2 therefore returns certified real page IDs during planning so descendant
  operation keys are the same keys that the real rollout will see.

Nominal full-rollout classification:
    CREATE                = 5906
    UPDATE_EXISTING_C4F   = 3
    ADOPT_EXISTING_C4F    = 1
    BLOCKERS              = 0
    TOTAL                 = 5910
    REAL MUTATIONS C6     = 5909

No remote writes are performed here.

Artifacts for P1-07C6:
    full_rollout_preflight_v2.json
    full_rollout_manifest_v2.jsonl
    full_rollout_batches_v2.json
    space_inventory_v2.jsonl
    c4f_existing_pages_v2.json
"""

from __future__ import annotations

import ast
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import importlib
import json
import os
from pathlib import Path
import sys
from typing import Any
import unicodedata
from urllib.parse import urljoin, urlparse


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

D9_D7_V3_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c4f_d9_d7_v3" / "runs"
    / "20260817T170847.793945Z_independent_real_c4f_recovery_final_seal_v3.json"
)

C5_V1_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c5_full_confluence_rollout_preflight_getonly_fasttrack.py"
)
C5_V1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c5" / "full_rollout_preflight.json"
)
C5_D1_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c5_d1_targeted_getonly_certified_c4f_adoption_anatomy.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c5_v2"
EVIDENCE_PATH = OUTPUT_DIR / "full_rollout_preflight_v2.json"
MANIFEST_PATH = OUTPUT_DIR / "full_rollout_manifest_v2.jsonl"
BATCHES_PATH = OUTPUT_DIR / "full_rollout_batches_v2.json"
INVENTORY_PATH = OUTPUT_DIR / "space_inventory_v2.jsonl"
C4F_EXISTING_PATH = OUTPUT_DIR / "c4f_existing_pages_v2.json"


EXPECTED_PRODUCTION_SHA256 = (
    "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821"
)
EXPECTED_STAGE4_SHA256 = (
    "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0"
)
EXPECTED_C4F_STATE_SHA256 = (
    "ec1b58ea653449f4f530b630e61891573bf536239b4d026757ed53395e2415f3"
)
EXPECTED_D9_D7_V3_EVIDENCE_SHA256 = (
    "73e4d0173663ef60426cec5735c795ef10ac4eea7174db2e4f2bc81736d34249"
)
EXPECTED_C5_V1_HARNESS_SHA256 = (
    "7a939af7660080ec3d5cecc27cb4ca94591fc1f1d04349c11a8d12e425b08e0f"
)
EXPECTED_C5_V1_EVIDENCE_SHA256 = (
    "95958abe4a05c517359fb7bfe64437ae11ec828d676a6d03768ef18d70356a23"
)
EXPECTED_C5_D1_HARNESS_SHA256 = (
    "46bb75a4a3ac2fd6a84120ecc369d01a76d5f090f65f3785ad1bd5f6201351e0"
)
EXPECTED_CP_METHOD_SHA256 = (
    "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"
)

EXPECTED_DOCS = 256
EXPECTED_OPS = 5910
EXPECTED_CREATE = 5906
EXPECTED_UPDATE = 3
EXPECTED_ADOPT = 1
EXPECTED_MUTATIONS = 5909

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"

ROOT_PAGE_ID = "65825"
ROOT_PAGE_TITLE = "ekb_space"

PILOT_CONTAINER_PAGE_ID = "2981890"
AIFMD_REG_ID = "02011L0061-20260416"

CERTIFIED_PAGE_IDS = {
    "3047427",
    "3080230",
    "3440641",
    "3375106",
}

EXPECTED_CURRENT_PARENT_BY_PAGE_ID = {
    "3047427": PILOT_CONTAINER_PAGE_ID,
    "3080230": "3047427",
    "3440641": "3080230",
    "3375106": "3080230",
}

# Desired FINAL full-rollout hierarchy.
EXPECTED_DESIRED_PARENT_BY_PAGE_ID = {
    "3047427": ROOT_PAGE_ID,
    "3080230": "3047427",
    "3440641": "3080230",
    "3375106": "3080230",
}

DEFAULT_INVENTORY_LIMIT = 100
DEFAULT_BATCH_TARGET_MUTATIONS = 500


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(str(value).encode("utf-8")).hexdigest()


def canonical_json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n"
    ).encode("utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite artifact: " + str(path.relative_to(ROOT))
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_json_bytes(payload))


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite artifact: " + str(path.relative_to(ROOT))
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
            for row in rows
        ),
        encoding="utf-8",
        newline="",
    )


def clean_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme and parsed.netloc:
        return parsed.scheme + "://" + parsed.netloc + parsed.path
    return str(url).split("?", 1)[0]


def origin(url: str) -> str:
    parsed = urlparse(str(url))
    return parsed.scheme + "://" + parsed.netloc


def collision_key(value: str) -> str:
    return unicodedata.normalize("NFC", str(value)).casefold()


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


def module_cp_method_hash(source: str) -> str:
    tree = ast.parse(source)

    cls = next(
        (
            node
            for node in tree.body
            if isinstance(node, ast.ClassDef)
            and node.name == "PublicationControlPlane"
        ),
        None,
    )
    if cls is None:
        raise RuntimeError("PublicationControlPlane missing")

    method = next(
        (
            node
            for node in cls.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == "create_or_update_page"
        ),
        None,
    )
    if method is None:
        raise RuntimeError(
            "PublicationControlPlane.create_or_update_page missing"
        )

    segment = ast.get_source_segment(source, method)
    if segment is None:
        raise RuntimeError("Could not recover CP method source")

    return text_digest(segment)


class BypassSentinel:
    def __init__(self):
        self.calls = []

    def create_or_update_page(self, *args, **kwargs):
        self.calls.append(
            {
                "args": [repr(x) for x in args],
                "kwargs": {str(k): repr(v) for k, v in kwargs.items()},
            }
        )
        raise AssertionError("publish_regulation bypassed planning control plane")


class ExistingAwarePlanningCP:
    """
    Planning-only control plane.

    For the four certified C4F titles, return the real certified page ID.
    This makes descendant operation keys match what C6 will actually compute.
    For every other planned page, return a deterministic synthetic ID.
    """

    def __init__(
        self,
        reg_id: str,
        rows: list[dict[str, Any]],
        certified_id_by_title: dict[str, str],
    ):
        self.reg_id = str(reg_id)
        self.rows = rows
        self.certified_id_by_title = certified_id_by_title
        self.counter = 0
        self.calls = []

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1

        title = str(title)
        body = str(body)
        parent_id = str(parent_id)

        if title in self.certified_id_by_title:
            returned_page_id = self.certified_id_by_title[title]
            returned_kind = "REAL_CERTIFIED_EXISTING"
        else:
            returned_page_id = (
                "C5V2:"
                + self.reg_id
                + ":"
                + str(self.counter)
            )
            returned_kind = "SYNTHETIC"

        row = {
            "reg_id": self.reg_id,
            "call_index": self.counter,
            "operation_key": str(operation_key),
            "composite_operation_key": (
                self.reg_id + "::" + str(operation_key)
            ),
            "title": title,
            "title_length": len(title),
            "body": body,
            "body_length": len(body),
            "body_sha256": text_digest(body),
            "body_nonempty": bool(body),
            "parent_id_raw": parent_id,
            "returned_page_id": returned_page_id,
            "returned_page_id_kind": returned_kind,
        }

        self.calls.append(row)
        self.rows.append(row)

        return (returned_page_id, "created")


def resolve_parent_refs(document_rows: list[dict[str, Any]]) -> None:
    by_returned_id = {
        row["returned_page_id"]: row
        for row in document_rows
    }

    for row in document_rows:
        raw = row["parent_id_raw"]

        if raw == ROOT_PAGE_ID:
            row["parent_ref_type"] = "ROOT"
            row["parent_operation_key"] = None
            row["desired_parent_page_id"] = ROOT_PAGE_ID
            continue

        parent_row = by_returned_id.get(raw)

        if parent_row is None:
            raise RuntimeError(
                "Could not resolve planning parent "
                + repr(raw)
                + " for "
                + row["composite_operation_key"]
            )

        row["parent_ref_type"] = "OPERATION"
        row["parent_operation_key"] = parent_row["operation_key"]

        if parent_row["returned_page_id_kind"] == "REAL_CERTIFIED_EXISTING":
            row["desired_parent_page_id"] = parent_row["returned_page_id"]
        else:
            row["desired_parent_page_id"] = None


def safe_json(response) -> Any:
    try:
        return response.json()
    except Exception:
        return None


def get_json(session, url: str, params=None) -> dict[str, Any]:
    response = session.get(url, params=params, timeout=30)
    return {
        "status_code": response.status_code,
        "url": str(response.url),
        "json": safe_json(response),
        "text_prefix": response.text[:500],
    }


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


def inventory_all_pages(
    session,
    base_url: str,
    space_id: str,
    limit: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Use the global GET /api/v2/pages?space-id=... endpoint, following _links.next.
    """
    current_url = base_url + "/api/v2/pages"
    params = {
        "space-id": space_id,
        "status": "current",
        "limit": int(limit),
    }

    rows = []
    request_rows = []
    seen = set()

    while current_url:
        marker = (
            current_url,
            json.dumps(params, sort_keys=True) if params else "",
        )
        if marker in seen:
            raise RuntimeError("Confluence inventory pagination loop")
        seen.add(marker)

        response = get_json(
            session,
            current_url,
            params=params,
        )

        request_rows.append(
            {
                "status_code": response["status_code"],
                "url": clean_url(response["url"]),
            }
        )

        if response["status_code"] != 200:
            raise RuntimeError(
                "Confluence inventory HTTP "
                + str(response["status_code"])
                + ": "
                + str(response["text_prefix"])
            )

        payload = response.get("json") or {}
        results = payload.get("results") or []

        for item in results:
            if not isinstance(item, dict):
                continue
            rows.append(
                {
                    "id": str(item.get("id") or ""),
                    "status": str(item.get("status") or ""),
                    "title": str(item.get("title") or ""),
                    "space_id": str(item.get("spaceId") or ""),
                    "parent_id": (
                        None
                        if item.get("parentId") is None
                        else str(item.get("parentId"))
                    ),
                    "version": (
                        (item.get("version") or {}).get("number")
                    ),
                }
            )

        next_link = (payload.get("_links") or {}).get("next")

        if not next_link:
            current_url = None
            params = None
        else:
            next_link = str(next_link)
            if next_link.startswith("http://") or next_link.startswith("https://"):
                current_url = next_link
            else:
                current_url = urljoin(origin(base_url), next_link)
            params = None

    return rows, request_rows


def local_collision_groups(
    rows: list[dict[str, Any]],
    *,
    casefold: bool,
) -> list[dict[str, Any]]:
    grouped = defaultdict(list)

    for row in rows:
        key = (
            collision_key(row["title"])
            if casefold
            else row["title"]
        )
        grouped[key].append(row)

    result = []

    for key, members in grouped.items():
        if len(members) <= 1:
            continue
        result.append(
            {
                "key": key,
                "count": len(members),
                "members": [
                    {
                        "reg_id": m["reg_id"],
                        "operation_key": m["operation_key"],
                        "title": m["title"],
                    }
                    for m in members
                ],
            }
        )

    return result


def build_batches(
    rows_by_doc: dict[str, list[dict[str, Any]]],
    target_mutations: int,
) -> list[dict[str, Any]]:
    batches = []
    current_docs = []
    current_ops = 0
    current_create = 0
    current_update = 0
    current_adopt = 0

    def flush():
        nonlocal current_docs
        nonlocal current_ops
        nonlocal current_create
        nonlocal current_update
        nonlocal current_adopt

        if not current_docs:
            return

        batches.append(
            {
                "batch_index": len(batches) + 1,
                "reg_ids": list(current_docs),
                "document_count": len(current_docs),
                "planned_operations": current_ops,
                "create_operations": current_create,
                "update_operations": current_update,
                "adopt_operations": current_adopt,
                "planned_mutations": current_create + current_update,
            }
        )

        current_docs = []
        current_ops = 0
        current_create = 0
        current_update = 0
        current_adopt = 0

    for reg_id in sorted(rows_by_doc):
        rows = rows_by_doc[reg_id]

        create_count = sum(
            1 for row in rows if row["rollout_action"] == "CREATE"
        )
        update_count = sum(
            1 for row in rows if row["rollout_action"] == "UPDATE_EXISTING_C4F"
        )
        adopt_count = sum(
            1 for row in rows if row["rollout_action"] == "ADOPT_EXISTING_C4F"
        )
        mutations = create_count + update_count

        if (
            current_docs
            and current_create + current_update + mutations > target_mutations
        ):
            flush()

        current_docs.append(reg_id)
        current_ops += len(rows)
        current_create += create_count
        current_update += update_count
        current_adopt += adopt_count

    flush()
    return batches


def main() -> int:
    print("=" * 120)
    print("P1-07C5-V2 — FULL CONFLUENCE ROLLOUT PREFLIGHT (GET-ONLY FAST-TRACK)")
    print("=" * 120)

    if OUTPUT_DIR.exists():
        raise RuntimeError(
            "P1-07C5-V2 output directory already exists; refusing rerun"
        )

    evidence = {
        "phase": "P1-07C5-V2",
        "status": "RUNNING",
        "classification": None,
        "rollout_ready": False,
        "checks": {},
        "network_requests": [],
        "network_write_attempts": [],
        "error": None,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "secrets": {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        },
    }

    import requests

    original_request = requests.sessions.Session.request
    network_requests = []
    write_attempts = []

    def guarded_request(session, method, url, *args, **kwargs):
        method = str(method).upper()
        row = {
            "method": method,
            "url": clean_url(url),
        }
        network_requests.append(row)

        if method != "GET":
            write_attempts.append(row)
            raise AssertionError("P1-07C5-V2 IS GET-ONLY")

        return original_request(session, method, url, *args, **kwargs)

    requests.sessions.Session.request = guarded_request

    protected = [
        PRODUCTION,
        STAGE4_SUMS,
        C4F_STATE,
        D9_D7_V3_EVIDENCE,
        C5_V1_HARNESS,
        C5_V1_EVIDENCE,
        C5_D1_HARNESS,
    ]
    before = {str(p): p.read_bytes() for p in protected}

    try:
        print()
        print("1. FROZEN CERTIFIED / RED CHAIN")
        print("-" * 120)

        expected_hashes = {
            PRODUCTION: EXPECTED_PRODUCTION_SHA256,
            STAGE4_SUMS: EXPECTED_STAGE4_SHA256,
            C4F_STATE: EXPECTED_C4F_STATE_SHA256,
            D9_D7_V3_EVIDENCE: EXPECTED_D9_D7_V3_EVIDENCE_SHA256,
            C5_V1_HARNESS: EXPECTED_C5_V1_HARNESS_SHA256,
            C5_V1_EVIDENCE: EXPECTED_C5_V1_EVIDENCE_SHA256,
            C5_D1_HARNESS: EXPECTED_C5_D1_HARNESS_SHA256,
        }

        for path, expected_sha in expected_hashes.items():
            actual = digest(path)
            passed = actual == expected_sha
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: " + str(path.relative_to(ROOT))
                )

        c5_v1 = load_json(C5_V1_EVIDENCE)
        c5_red = (
            c5_v1.get("status") == "RED"
            and c5_v1.get("classification")
            == "FULL_CONFLUENCE_ROLLOUT_PREFLIGHT_RED"
            and "Certified C4F adoption validation failed"
            in str(c5_v1.get("error") or "")
            and c5_v1.get("network_write_attempts") == []
        )

        print("C5-V1 exact adoption RED preserved:", "PASS" if c5_red else "FAIL")
        if not c5_red:
            raise RuntimeError("C5-V1 RED semantic gate failed")

        d9 = load_json(D9_D7_V3_EVIDENCE)
        seal_green = (
            d9.get("status") == "GREEN"
            and d9.get("classification")
            == "INDEPENDENT_REAL_C4F_RECOVERY_FINAL_SEAL_GREEN_V3"
            and d9.get("network_write_attempts") == []
        )
        print("D9-D7-V3 final seal:", "PASS" if seal_green else "FAIL")
        if not seal_green:
            raise RuntimeError("D9-D7-V3 final seal gate failed")

        cp_hash = module_cp_method_hash(
            PRODUCTION.read_text(encoding="utf-8")
        )
        print("PublicationControlPlane method SHA256:", cp_hash)

        if cp_hash != EXPECTED_CP_METHOD_SHA256:
            raise RuntimeError("Certified CP method changed")

        evidence["checks"]["frozen_chain_green"] = True
        evidence["control_plane_method_sha256"] = cp_hash

        print()
        print("2. CURRENT CERTIFIED C4F STATE")
        print("-" * 120)

        c4f_state = load_json(C4F_STATE)
        c4f_ops = c4f_state.get("operations") or {}

        state_checks = {
            "schema_version_1": c4f_state.get("schema_version") == 1,
            "exact_four_operations": len(c4f_ops) == 4,
            "all_four_success": all(
                row.get("status") == "SUCCESS"
                for row in c4f_ops.values()
            ),
            "exact_four_distinct_page_ids": (
                {
                    str(row.get("page_id"))
                    for row in c4f_ops.values()
                }
                == CERTIFIED_PAGE_IDS
            ),
        }

        for name, passed in state_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(state_checks.values()):
            raise RuntimeError("Final C4F state changed")

        certified_by_title = {
            str(row.get("title") or ""): {
                "old_operation_key": key,
                "page_id": str(row.get("page_id")),
                "row": row,
            }
            for key, row in c4f_ops.items()
        }

        if len(certified_by_title) != 4:
            raise RuntimeError("C4F titles are not four unique titles")

        certified_id_by_title = {
            title: entry["page_id"]
            for title, entry in certified_by_title.items()
        }

        evidence["checks"]["certified_c4f_state_green"] = True

        print()
        print("3. SEALED STAGE4 FULL LOCAL PLAN — EXISTING-AWARE")
        print("-" * 120)

        chunked_files = sorted(
            STAGE4_ROOT.glob("*/json/*_chunked.json")
        )
        reg_ids = [path.parents[1].name for path in chunked_files]

        if not (
            len(chunked_files) == EXPECTED_DOCS
            and len(set(reg_ids)) == EXPECTED_DOCS
        ):
            raise RuntimeError("Stage4 discovery is not exact 256")

        module = importlib.import_module("modules.confluencer")
        publish_regulation = module.publish_regulation

        all_rows = []
        document_results = []
        failures = []
        bypass_calls = []

        for index, path in enumerate(chunked_files, start=1):
            reg_id = path.parents[1].name
            before_count = len(all_rows)

            cp = ExistingAwarePlanningCP(
                reg_id=reg_id,
                rows=all_rows,
                certified_id_by_title=certified_id_by_title,
            )
            bypass = BypassSentinel()

            try:
                result = publish_regulation(
                    reg_id=reg_id,
                    json_chunked_path=path,
                    client=bypass,
                    root_page_id=ROOT_PAGE_ID,
                    control_plane=cp,
                )
            except Exception as exc:
                failures.append(
                    {
                        "reg_id": reg_id,
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
                continue

            bypass_calls.extend(bypass.calls)

            doc_rows = all_rows[before_count:]
            resolve_parent_refs(doc_rows)

            op_keys = [row["operation_key"] for row in doc_rows]

            if len(op_keys) != len(set(op_keys)):
                failures.append(
                    {
                        "reg_id": reg_id,
                        "error": "duplicate operation_key in document",
                    }
                )

            document_results.append(
                {
                    "reg_id": reg_id,
                    "path": path.relative_to(ROOT).as_posix(),
                    "operation_count": len(doc_rows),
                    "result": result,
                }
            )

            if index % 25 == 0 or index == len(chunked_files):
                print(
                    f"planned {index}/{len(chunked_files)}; operations={len(all_rows)}"
                )

        exact_collisions = local_collision_groups(
            all_rows,
            casefold=False,
        )
        folded_collisions = local_collision_groups(
            all_rows,
            casefold=True,
        )

        plan_checks = {
            "all_256_documents_planned": (
                len(document_results) == EXPECTED_DOCS and failures == []
            ),
            "exact_5910_operations": len(all_rows) == EXPECTED_OPS,
            "bypass_zero": bypass_calls == [],
            "all_bodies_nonempty": all(row["body_nonempty"] for row in all_rows),
            "all_titles_255_or_less": all(
                row["title_length"] <= 255 for row in all_rows
            ),
            "max_title_255": max(row["title_length"] for row in all_rows) == 255,
            "composite_keys_unique": (
                len(
                    {
                        row["composite_operation_key"]
                        for row in all_rows
                    }
                )
                == EXPECTED_OPS
            ),
            "zero_exact_title_collisions": exact_collisions == [],
            "zero_casefold_title_collisions": folded_collisions == [],
        }

        for name, passed in plan_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(plan_checks.values()):
            raise RuntimeError("Full existing-aware local plan failed")

        plan_by_title = {
            row["title"]: row
            for row in all_rows
        }

        # Check that existing-aware planning stabilizes the descendant keys.
        key_alignment = {}

        for title, certified in certified_by_title.items():
            plan_row = plan_by_title.get(title)

            if plan_row is None:
                raise RuntimeError("Certified title missing from full plan: " + title)

            page_id = certified["page_id"]
            old_key = certified["old_operation_key"]
            new_key = plan_row["operation_key"]

            if page_id == "3047427":
                # Regulation intentionally changes identity because desired parent
                # changes from pilot container 2981890 to final root 65825.
                expected_relationship = (
                    old_key.startswith("page:2981890:")
                    and new_key.startswith("page:65825:")
                )
                mode = "EXPECTED_PARENT_IDENTITY_MIGRATION"
            else:
                expected_relationship = new_key == old_key
                mode = "STABLE_OPERATION_KEY"

            key_alignment[page_id] = {
                "mode": mode,
                "old_operation_key": old_key,
                "new_operation_key": new_key,
                "pass": expected_relationship,
            }

            print(
                "key alignment",
                page_id,
                mode,
                "PASS" if expected_relationship else "FAIL",
            )

        if not all(row["pass"] for row in key_alignment.values()):
            raise RuntimeError("Existing-aware operation-key alignment failed")

        evidence["stage4"] = {
            "document_count": len(chunked_files),
            "planned_operations": len(all_rows),
            "max_title_length": max(row["title_length"] for row in all_rows),
            "document_results": document_results,
            "failures": failures,
            "exact_title_collisions": exact_collisions,
            "casefold_title_collisions": folded_collisions,
            "existing_key_alignment": key_alignment,
        }
        evidence["checks"]["full_existing_aware_plan_green"] = True

        print()
        print("4. ENVIRONMENT / AUTH / ROOT")
        print("-" * 120)

        url = (
            os.environ.get("EKB_CONFLUENCE_URL", TARGET_URL).strip().rstrip("/")
            or TARGET_URL
        )
        space_key = (
            os.environ.get(
                "EKB_CONFLUENCE_SPACE_KEY",
                TARGET_SPACE_KEY,
            ).strip()
            or TARGET_SPACE_KEY
        )
        user = (
            os.environ.get("EKB_CONFLUENCE_USER", TARGET_USER).strip()
            or TARGET_USER
        )
        password = os.environ.get("EKB_CONFLUENCE_PASSWORD", "")

        env_checks = {
            "url_exact": url == TARGET_URL,
            "space_key_exact": space_key == TARGET_SPACE_KEY,
            "user_exact": user == TARGET_USER,
            "token_present": bool(password),
        }

        for name, passed in env_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(env_checks.values()):
            raise RuntimeError("Confluence environment/token gate failed")

        session = requests.Session()
        session.auth = (user, password)
        session.headers.update({"Accept": "application/json"})

        auth = get_json(session, url + "/rest/api/user/current")
        print("current user HTTP:", auth["status_code"])
        if auth["status_code"] != 200:
            raise RuntimeError("Authentication failed")

        root_response = get_json(
            session,
            url + "/api/v2/pages/" + ROOT_PAGE_ID,
        )
        root = page_summary(root_response.get("json"))

        root_checks = {
            "root_http_200": root_response["status_code"] == 200,
            "root_id_exact": root is not None and root["id"] == ROOT_PAGE_ID,
            "root_title_exact": (
                root is not None and root["title"] == ROOT_PAGE_TITLE
            ),
            "root_space_exact": (
                root is not None and root["space_id"] == TARGET_SPACE_ID
            ),
            "root_status_current": (
                root is not None and root["status"] == "current"
            ),
        }

        for name, passed in root_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(root_checks.values()):
            raise RuntimeError("Root page changed")

        evidence["environment"] = {
            "url": url,
            "space_key": space_key,
            "space_id": TARGET_SPACE_ID,
            "user": user,
            "token_recorded": False,
        }
        evidence["checks"]["environment_root_green"] = True

        print()
        print("5. ONE GLOBAL PAGINATED SPACE INVENTORY")
        print("-" * 120)

        limit = int(
            os.environ.get(
                "EKB_CONFLUENCE_PREFLIGHT_INVENTORY_LIMIT",
                str(DEFAULT_INVENTORY_LIMIT),
            )
        )

        inventory, inventory_requests = inventory_all_pages(
            session=session,
            base_url=url,
            space_id=TARGET_SPACE_ID,
            limit=limit,
        )

        ids = [row["id"] for row in inventory]

        inventory_checks = {
            "inventory_nonempty": bool(inventory),
            "page_ids_unique": len(ids) == len(set(ids)),
            "all_space_exact": all(
                row["space_id"] == TARGET_SPACE_ID
                for row in inventory
            ),
            "all_status_current": all(
                row["status"] == "current"
                for row in inventory
            ),
            "root_in_inventory": ROOT_PAGE_ID in set(ids),
            "all_four_certified_ids_in_inventory": CERTIFIED_PAGE_IDS.issubset(
                set(ids)
            ),
        }

        for name, passed in inventory_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        print("inventory pages:", len(inventory))
        print("inventory GET pages:", len(inventory_requests))

        if not all(inventory_checks.values()):
            raise RuntimeError("Global space inventory failed integrity")

        exact_index = defaultdict(list)
        folded_index = defaultdict(list)

        for row in inventory:
            exact_index[row["title"]].append(row)
            folded_index[collision_key(row["title"])].append(row)

        evidence["inventory"] = {
            "page_count": len(inventory),
            "request_page_count": len(inventory_requests),
            "request_summaries": inventory_requests,
        }
        evidence["checks"]["global_inventory_green"] = True

        print()
        print("6. FOUR EXISTING C4F PAGES — FULL-ROLLOUT ACTIONS")
        print("-" * 120)

        existing_details = {}
        existing_green = True

        for title, certified in sorted(certified_by_title.items()):
            page_id = certified["page_id"]
            plan_row = plan_by_title[title]

            response = get_json(
                session,
                url + "/api/v2/pages/" + page_id,
                params={"body-format": "storage"},
            )
            remote = page_summary(response.get("json"))

            remote_storage = (
                None if remote is None else remote["storage_value"]
            )

            expected_tokens = strict_tokens(plan_row["body"])
            remote_tokens = (
                None
                if not isinstance(remote_storage, str)
                else strict_tokens(remote_storage)
            )

            exact_matches = exact_index.get(title, [])
            folded_matches = folded_index.get(collision_key(title), [])

            desired_parent = EXPECTED_DESIRED_PARENT_BY_PAGE_ID[page_id]
            current_expected_parent = EXPECTED_CURRENT_PARENT_BY_PAGE_ID[page_id]

            body_exact = (
                remote_tokens is not None
                and remote_tokens == expected_tokens
            )
            parent_already_desired = (
                remote is not None
                and remote["parent_id"] == desired_parent
            )

            if body_exact and parent_already_desired:
                action = "ADOPT_EXISTING_C4F"
            else:
                action = "UPDATE_EXISTING_C4F"

            checks = {
                "inventory_exact_title_one": len(exact_matches) == 1,
                "inventory_exact_page_id": (
                    len(exact_matches) == 1
                    and exact_matches[0]["id"] == page_id
                ),
                "inventory_folded_title_one": len(folded_matches) == 1,
                "inventory_folded_page_id": (
                    len(folded_matches) == 1
                    and folded_matches[0]["id"] == page_id
                ),
                "get_http_200": response["status_code"] == 200,
                "remote_id_exact": remote is not None and remote["id"] == page_id,
                "remote_title_exact": (
                    remote is not None and remote["title"] == title
                ),
                "remote_space_exact": (
                    remote is not None and remote["space_id"] == TARGET_SPACE_ID
                ),
                "remote_status_current": (
                    remote is not None and remote["status"] == "current"
                ),
                "remote_current_parent_matches_certified_history": (
                    remote is not None
                    and remote["parent_id"] == current_expected_parent
                ),
                "remote_storage_present": (
                    isinstance(remote_storage, str) and bool(remote_storage)
                ),
                "action_is_expected": (
                    (page_id == "3080230" and action == "ADOPT_EXISTING_C4F")
                    or (
                        page_id in {"3047427", "3440641", "3375106"}
                        and action == "UPDATE_EXISTING_C4F"
                    )
                ),
            }

            row_green = all(checks.values())
            existing_green = existing_green and row_green

            existing_details[page_id] = {
                "title": title,
                "old_operation_key": certified["old_operation_key"],
                "new_operation_key": plan_row["operation_key"],
                "current_parent_page_id": (
                    None if remote is None else remote["parent_id"]
                ),
                "desired_parent_page_id": desired_parent,
                "current_version": (
                    None if remote is None else remote["version"]
                ),
                "desired_body_sha256": plan_row["body_sha256"],
                "remote_raw_body_sha256": (
                    None
                    if not isinstance(remote_storage, str)
                    else text_digest(remote_storage)
                ),
                "desired_structural_sha256": text_digest(
                    repr(expected_tokens)
                ),
                "remote_structural_sha256": (
                    None
                    if remote_tokens is None
                    else text_digest(repr(remote_tokens))
                ),
                "body_strict_structural_exact": body_exact,
                "parent_already_desired": parent_already_desired,
                "rollout_action": action,
                "checks": checks,
            }

            print()
            print(page_id, action, repr(title))
            print(
                "  body_strict_structural_exact:",
                "PASS" if body_exact else "DIFF",
            )
            print(
                "  parent_already_desired:",
                "PASS" if parent_already_desired else "DIFF",
            )
            print(
                "  current parent:",
                None if remote is None else remote["parent_id"],
            )
            print("  desired parent:", desired_parent)
            for name, passed in checks.items():
                print("  " + name + ":", "PASS" if passed else "FAIL")

        if not existing_green:
            raise RuntimeError("Existing C4F full-rollout action validation failed")

        action_counter_existing = Counter(
            row["rollout_action"]
            for row in existing_details.values()
        )

        existing_count_checks = {
            "exact_three_updates": (
                action_counter_existing["UPDATE_EXISTING_C4F"] == 3
            ),
            "exact_one_adopt": (
                action_counter_existing["ADOPT_EXISTING_C4F"] == 1
            ),
        }

        for name, passed in existing_count_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(existing_count_checks.values()):
            raise RuntimeError("Existing C4F expected action counts changed")

        evidence["existing_c4f"] = existing_details
        evidence["checks"]["existing_c4f_actions_green"] = True

        print()
        print("7. CLASSIFY ALL 5,910 OPERATIONS")
        print("-" * 120)

        blockers = []
        counts = Counter()

        existing_title_to_action = {
            details["title"]: details["rollout_action"]
            for details in existing_details.values()
        }
        existing_title_to_id = {
            details["title"]: page_id
            for page_id, details in existing_details.items()
        }

        for row in all_rows:
            title = row["title"]

            if title in existing_title_to_action:
                action = existing_title_to_action[title]
                existing_page_ids = [existing_title_to_id[title]]

            else:
                exact_matches = exact_index.get(title, [])
                folded_matches = folded_index.get(collision_key(title), [])

                if exact_matches:
                    action = "BLOCKING_EXACT_TITLE"
                    existing_page_ids = [
                        page["id"] for page in exact_matches
                    ]
                elif folded_matches:
                    action = "BLOCKING_CASEFOLD_TITLE"
                    existing_page_ids = [
                        page["id"] for page in folded_matches
                    ]
                else:
                    action = "CREATE"
                    existing_page_ids = []

            row["rollout_action"] = action
            row["existing_page_ids"] = existing_page_ids

            counts[action] += 1

            if action.startswith("BLOCKING_"):
                blockers.append(
                    {
                        "reg_id": row["reg_id"],
                        "operation_key": row["operation_key"],
                        "title": title,
                        "action": action,
                        "existing_page_ids": existing_page_ids,
                    }
                )

        classification_checks = {
            "create_5906": counts["CREATE"] == EXPECTED_CREATE,
            "update_3": counts["UPDATE_EXISTING_C4F"] == EXPECTED_UPDATE,
            "adopt_1": counts["ADOPT_EXISTING_C4F"] == EXPECTED_ADOPT,
            "zero_blockers": blockers == [],
            "total_5910": sum(counts.values()) == EXPECTED_OPS,
            "mutations_5909": (
                counts["CREATE"] + counts["UPDATE_EXISTING_C4F"]
                == EXPECTED_MUTATIONS
            ),
        }

        for name, passed in classification_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        print("classification counts:", dict(sorted(counts.items())))
        print("blockers:", len(blockers))

        if not all(classification_checks.values()):
            raise RuntimeError("Full rollout classification is not nominal")

        evidence["classification_counts"] = dict(sorted(counts.items()))
        evidence["blockers"] = blockers
        evidence["checks"]["full_rollout_classification_green"] = True

        print()
        print("8. FAST-TRACK BATCH PLAN")
        print("-" * 120)

        rows_by_doc = defaultdict(list)
        for row in all_rows:
            rows_by_doc[row["reg_id"]].append(row)

        target_mutations = int(
            os.environ.get(
                "EKB_CONFLUENCE_FULL_BATCH_TARGET",
                str(DEFAULT_BATCH_TARGET_MUTATIONS),
            )
        )

        batches = build_batches(
            rows_by_doc=rows_by_doc,
            target_mutations=target_mutations,
        )

        batch_checks = {
            "all_256_docs_once": (
                len(
                    [
                        reg_id
                        for batch in batches
                        for reg_id in batch["reg_ids"]
                    ]
                )
                == len(
                    {
                        reg_id
                        for batch in batches
                        for reg_id in batch["reg_ids"]
                    }
                )
                == EXPECTED_DOCS
            ),
            "operations_sum_5910": (
                sum(batch["planned_operations"] for batch in batches)
                == EXPECTED_OPS
            ),
            "creates_sum_5906": (
                sum(batch["create_operations"] for batch in batches)
                == EXPECTED_CREATE
            ),
            "updates_sum_3": (
                sum(batch["update_operations"] for batch in batches)
                == EXPECTED_UPDATE
            ),
            "adopts_sum_1": (
                sum(batch["adopt_operations"] for batch in batches)
                == EXPECTED_ADOPT
            ),
            "mutations_sum_5909": (
                sum(batch["planned_mutations"] for batch in batches)
                == EXPECTED_MUTATIONS
            ),
        }

        for name, passed in batch_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(batch_checks.values()):
            raise RuntimeError("Batch plan integrity failed")

        print("batch target mutations:", target_mutations)
        print("planned batches:", len(batches))

        for batch in batches:
            print(
                "batch "
                + str(batch["batch_index"])
                + ": docs="
                + str(batch["document_count"])
                + " mutations="
                + str(batch["planned_mutations"])
                + " creates="
                + str(batch["create_operations"])
                + " updates="
                + str(batch["update_operations"])
                + " adopts="
                + str(batch["adopt_operations"])
            )

        evidence["batch_plan"] = {
            "batch_target_mutations": target_mutations,
            "batch_count": len(batches),
            "batches": batches,
        }
        evidence["checks"]["batch_plan_green"] = True

        print()
        print("9. WRITE C6 INPUT ARTIFACTS + GET-ONLY SEAL")
        print("-" * 120)

        manifest_rows = []

        for row in all_rows:
            compact = {
                key: value
                for key, value in row.items()
                if key not in {
                    "body",
                    "parent_id_raw",
                    "returned_page_id",
                }
            }

            if row["title"] in existing_title_to_id:
                page_id = existing_title_to_id[row["title"]]
                compact["existing_page_id"] = page_id
                compact["current_version"] = existing_details[page_id][
                    "current_version"
                ]
                compact["desired_parent_page_id"] = existing_details[page_id][
                    "desired_parent_page_id"
                ]
                compact["body_strict_structural_exact_preflight"] = (
                    existing_details[page_id][
                        "body_strict_structural_exact"
                    ]
                )

            manifest_rows.append(compact)

        inventory_rows = sorted(
            inventory,
            key=lambda row: (row["title"], row["id"]),
        )

        batches_payload = {
            "schema_version": 2,
            "root_page_id": ROOT_PAGE_ID,
            "root_page_title": ROOT_PAGE_TITLE,
            "expected_operations": EXPECTED_OPS,
            "expected_creates": EXPECTED_CREATE,
            "expected_updates": EXPECTED_UPDATE,
            "expected_adopts": EXPECTED_ADOPT,
            "expected_mutations": EXPECTED_MUTATIONS,
            "batch_target_mutations": target_mutations,
            "batch_count": len(batches),
            "batches": batches,
        }

        c4f_existing_payload = {
            "schema_version": 2,
            "source_c4f_state_sha256": EXPECTED_C4F_STATE_SHA256,
            "source_final_seal_sha256": EXPECTED_D9_D7_V3_EVIDENCE_SHA256,
            "pages": existing_details,
        }

        OUTPUT_DIR.mkdir(parents=True, exist_ok=False)

        write_jsonl(MANIFEST_PATH, manifest_rows)
        write_json(BATCHES_PATH, batches_payload)
        write_jsonl(INVENTORY_PATH, inventory_rows)
        write_json(C4F_EXISTING_PATH, c4f_existing_payload)

        evidence["artifacts"] = {
            "manifest": {
                "path": MANIFEST_PATH.relative_to(ROOT).as_posix(),
                "rows": len(manifest_rows),
                "sha256": digest(MANIFEST_PATH),
            },
            "batches": {
                "path": BATCHES_PATH.relative_to(ROOT).as_posix(),
                "sha256": digest(BATCHES_PATH),
            },
            "inventory": {
                "path": INVENTORY_PATH.relative_to(ROOT).as_posix(),
                "rows": len(inventory_rows),
                "sha256": digest(INVENTORY_PATH),
            },
            "c4f_existing": {
                "path": C4F_EXISTING_PATH.relative_to(ROOT).as_posix(),
                "sha256": digest(C4F_EXISTING_PATH),
            },
        }

        final_checks = {
            "production_byte_identical": (
                PRODUCTION.read_bytes() == before[str(PRODUCTION)]
            ),
            "stage4_byte_identical": (
                STAGE4_SUMS.read_bytes() == before[str(STAGE4_SUMS)]
            ),
            "c4f_state_byte_identical": (
                C4F_STATE.read_bytes() == before[str(C4F_STATE)]
            ),
            "d9_d7_v3_evidence_byte_identical": (
                D9_D7_V3_EVIDENCE.read_bytes()
                == before[str(D9_D7_V3_EVIDENCE)]
            ),
            "c5_v1_harness_byte_identical": (
                C5_V1_HARNESS.read_bytes()
                == before[str(C5_V1_HARNESS)]
            ),
            "c5_v1_evidence_byte_identical": (
                C5_V1_EVIDENCE.read_bytes()
                == before[str(C5_V1_EVIDENCE)]
            ),
            "c5_d1_harness_byte_identical": (
                C5_D1_HARNESS.read_bytes()
                == before[str(C5_D1_HARNESS)]
            ),
            "zero_network_write_attempts": write_attempts == [],
            "network_all_get": all(
                row["method"] == "GET"
                for row in network_requests
            ),
        }

        for name, passed in final_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(final_checks.values()):
            raise RuntimeError("C5-V2 final immutability/GET-only seal failed")

        evidence["immutability"] = final_checks
        evidence["checks"]["immutability_getonly_green"] = True

        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "FULL_CONFLUENCE_ROLLOUT_PREFLIGHT_GREEN_V2"
        )
        evidence["rollout_ready"] = True
        evidence["decision"] = (
            "P1-07C6 may start directly. Execute 5,906 creates and exactly 3 "
            "known C4F updates; adopt Chapter page 3080230 without a write. "
            "For Regulation page 3047427 the update must set parentId=65825 "
            "and the current full Stage4 body in one versioned page update. "
            "For Article pages 3440641 and 3375106 update only to the current "
            "full Stage4 body while preserving parent 3080230. No other "
            "pre-existing title is eligible for update/adoption."
        )

        print()
        print("classification:", evidence["classification"])
        print("rollout_ready:", evidence["rollout_ready"])
        print("CREATE:", counts["CREATE"])
        print("UPDATE_EXISTING_C4F:", counts["UPDATE_EXISTING_C4F"])
        print("ADOPT_EXISTING_C4F:", counts["ADOPT_EXISTING_C4F"])
        print("BLOCKERS:", len(blockers))
        print("REAL MUTATIONS:", EXPECTED_MUTATIONS)
        print("planned batches:", len(batches))

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = (
            "FULL_CONFLUENCE_ROLLOUT_PREFLIGHT_V2_RED"
        )
        evidence["rollout_ready"] = False
        evidence["error"] = f"{type(exc).__name__}: {exc}"

        print()
        print("P1-07C5-V2 RED:", evidence["error"])
        print("No P1-07C6 write is authorized.")

    finally:
        requests.sessions.Session.request = original_request

        evidence["network_requests"] = network_requests
        evidence["network_write_attempts"] = write_attempts
        evidence["production_sha256_final"] = (
            digest(PRODUCTION) if PRODUCTION.is_file() else None
        )
        evidence["stage4_sums_sha256_final"] = (
            digest(STAGE4_SUMS) if STAGE4_SUMS.is_file() else None
        )
        evidence["c4f_state_sha256_final"] = (
            digest(C4F_STATE) if C4F_STATE.is_file() else None
        )
        evidence["finished_at_utc"] = datetime.now(
            timezone.utc
        ).isoformat()
        evidence["secrets"] = {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        }

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        if EVIDENCE_PATH.exists():
            raise RuntimeError("Refusing to overwrite C5-V2 evidence")

        EVIDENCE_PATH.write_bytes(canonical_json_bytes(evidence))

        print()
        print("Evidence:", EVIDENCE_PATH.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE_PATH))

        for artifact in [
            MANIFEST_PATH,
            BATCHES_PATH,
            INVENTORY_PATH,
            C4F_EXISTING_PATH,
        ]:
            if artifact.exists():
                print(artifact.name + " SHA256:", digest(artifact))

        print("Network requests:", len(network_requests))
        print("Network write attempts:", write_attempts)
        print("Production SHA256:", evidence["production_sha256_final"])
        print("C4F state SHA256:", evidence["c4f_state_sha256_final"])
        print("Stage4 sums SHA256:", evidence["stage4_sums_sha256_final"])

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
