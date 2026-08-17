"""
P1-07C5-D1 — TARGETED GET-ONLY CERTIFIED C4F ADOPTION ANATOMY

Distinct diagnostic after P1-07C5 RED.

Purpose:
- Freeze the exact C5 RED.
- Re-plan ONLY the AIFMD full Stage4 document with current production.
- Compare its four planned operations with the four certified C4F final-state
  operations and the four live Confluence pages.
- Print every adoption sub-check independently.
- Use GET /api/v2/pages?space-id=65718 for the inventory cross-check.
- NO remote writes.
"""

from __future__ import annotations

import ast
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import importlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import unicodedata
from urllib.parse import urlparse
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
STAGE4_ROOT = ROOT / "tests_manual" / "test_p1_07c1c" / "stage4_worktree"
STAGE4_SUMS = ROOT / "tests_manual" / "test_p1_07c1c" / "STAGE4_CHUNKED_SHA256SUMS.txt"
C4F_STATE = ROOT / "tests_manual" / "test_p1_07c4f" / "real_publication_state.json"

C5_HARNESS = ROOT / "tests_manual" / "test_p1_07c5_full_confluence_rollout_preflight_getonly_fasttrack.py"
C5_EVIDENCE = ROOT / "tests_manual" / "test_p1_07c5" / "full_rollout_preflight.json"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c5_d1"
EVIDENCE_PATH = OUTPUT_DIR / "targeted_certified_c4f_adoption_anatomy.json"

EXPECTED_PRODUCTION_SHA256 = "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821"
EXPECTED_STAGE4_SHA256 = "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0"
EXPECTED_C4F_STATE_SHA256 = "ec1b58ea653449f4f530b630e61891573bf536239b4d026757ed53395e2415f3"
EXPECTED_C5_HARNESS_SHA256 = "7a939af7660080ec3d5cecc27cb4ca94591fc1f1d04349c11a8d12e425b08e0f"
EXPECTED_C5_EVIDENCE_SHA256 = "95958abe4a05c517359fb7bfe64437ae11ec828d676a6d03768ef18d70356a23"
EXPECTED_CP_METHOD_SHA256 = "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_ID = "65718"
TARGET_SPACE_KEY = "ekbspace"
TARGET_USER = "poubelletest100@gmail.com"

ROOT_PAGE_ID = "65825"
AIFMD_REG_ID = "02011L0061-20260416"

CERTIFIED_PARENT_BY_PAGE_ID = {
    "3047427": "2981890",
    "3080230": "3047427",
    "3440641": "3080230",
    "3375106": "3080230",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(str(value).encode("utf-8")).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def canonical_json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n"
    ).encode("utf-8")


def clean_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme and parsed.netloc:
        return parsed.scheme + "://" + parsed.netloc + parsed.path
    return str(url).split("?", 1)[0]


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
        self.tokens = []

    def _av(self, value):
        return None if value is None else normalize_charrefs(value)

    def handle_starttag(self, tag, attrs):
        self.tokens.append(
            (
                "START",
                str(tag).lower(),
                tuple(sorted((str(k).lower(), self._av(v)) for k, v in attrs)),
            )
        )

    def handle_startendtag(self, tag, attrs):
        self.tokens.append(
            (
                "EMPTY",
                str(tag).lower(),
                tuple(sorted((str(k).lower(), self._av(v)) for k, v in attrs)),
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


def strict_tokens(value: str):
    p = StorageTokenizer()
    p.feed(str(value))
    p.close()
    return p.tokens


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
        raise RuntimeError("PublicationControlPlane.create_or_update_page missing")

    segment = ast.get_source_segment(source, method)
    if segment is None:
        raise RuntimeError("Could not recover CP method source")
    return text_digest(segment)


class Bypass:
    def __init__(self):
        self.calls = []

    def create_or_update_page(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        raise AssertionError("publish_regulation bypassed planning control plane")


class PlanCP:
    def __init__(self):
        self.rows = []
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        pid = f"D1:{self.counter}"
        self.rows.append(
            {
                "call_index": self.counter,
                "operation_key": str(operation_key),
                "title": str(title),
                "body": str(body),
                "body_sha256": text_digest(str(body)),
                "parent_id_raw": str(parent_id),
                "synthetic_page_id": pid,
            }
        )
        return (pid, "created")


def safe_json(response):
    try:
        return response.json()
    except Exception:
        return None


def get_json(session, url, params=None):
    response = session.get(url, params=params, timeout=30)
    return {
        "status_code": response.status_code,
        "url": clean_url(response.url),
        "json": safe_json(response),
        "text_prefix": response.text[:500],
    }


def page_summary(payload):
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


def find_aifmd_file():
    exact = list(
        STAGE4_ROOT.glob(
            f"{AIFMD_REG_ID}/json/*_chunked.json"
        )
    )
    if len(exact) == 1:
        return exact[0]

    candidates = [
        p
        for p in STAGE4_ROOT.glob("*/json/*_chunked.json")
        if "2011L0061" in p.parents[1].name
    ]

    if len(candidates) != 1:
        raise RuntimeError(
            "Could not identify exactly one AIFMD Stage4 file: "
            + repr([str(p.relative_to(ROOT)) for p in candidates])
        )

    return candidates[0]


def main() -> int:
    print("=" * 120)
    print("P1-07C5-D1 — TARGETED GET-ONLY CERTIFIED C4F ADOPTION ANATOMY")
    print("=" * 120)

    if OUTPUT_DIR.exists():
        raise RuntimeError(
            "P1-07C5-D1 output directory already exists; refusing rerun"
        )

    evidence = {
        "phase": "P1-07C5-D1",
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "network_requests": [],
        "network_write_attempts": [],
        "error": None,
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
        row = {"method": method, "url": clean_url(url)}
        network_requests.append(row)

        if method != "GET":
            write_attempts.append(row)
            raise AssertionError("P1-07C5-D1 IS GET-ONLY")

        return original_request(session, method, url, *args, **kwargs)

    requests.sessions.Session.request = guarded_request

    protected = [
        PRODUCTION,
        STAGE4_SUMS,
        C4F_STATE,
        C5_HARNESS,
        C5_EVIDENCE,
    ]
    before = {str(p): p.read_bytes() for p in protected}

    try:
        print()
        print("1. FROZEN C5 RED")
        print("-" * 120)

        expected = {
            PRODUCTION: EXPECTED_PRODUCTION_SHA256,
            STAGE4_SUMS: EXPECTED_STAGE4_SHA256,
            C4F_STATE: EXPECTED_C4F_STATE_SHA256,
            C5_HARNESS: EXPECTED_C5_HARNESS_SHA256,
            C5_EVIDENCE: EXPECTED_C5_EVIDENCE_SHA256,
        }

        for path, expected_sha in expected.items():
            actual = digest(path)
            passed = actual == expected_sha
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: " + str(path.relative_to(ROOT))
                )

        c5 = load_json(C5_EVIDENCE)
        c5_gate = (
            c5.get("status") == "RED"
            and c5.get("classification")
            == "FULL_CONFLUENCE_ROLLOUT_PREFLIGHT_RED"
            and "Certified C4F adoption validation failed"
            in str(c5.get("error") or "")
            and c5.get("network_write_attempts") == []
            and c5.get("production_sha256_final")
            == EXPECTED_PRODUCTION_SHA256
            and c5.get("c4f_final_state_sha256_final")
            == EXPECTED_C4F_STATE_SHA256
        )
        print("C5 exact adoption RED preserved:", "PASS" if c5_gate else "FAIL")
        if not c5_gate:
            raise RuntimeError("C5 semantic RED gate failed")

        cp_hash = module_cp_method_hash(
            PRODUCTION.read_text(encoding="utf-8")
        )
        print("PublicationControlPlane method SHA256:", cp_hash)
        if cp_hash != EXPECTED_CP_METHOD_SHA256:
            raise RuntimeError("CP method changed")

        evidence["checks"]["frozen_c5_red_green"] = True

        print()
        print("2. FULL AIFMD DOCUMENT PLAN ONLY")
        print("-" * 120)

        aifmd_path = find_aifmd_file()
        reg_id = aifmd_path.parents[1].name

        print("AIFMD path:", aifmd_path.relative_to(ROOT))
        print("AIFMD reg_id:", reg_id)

        module = importlib.import_module("modules.confluencer")
        cp = PlanCP()
        bypass = Bypass()

        result = module.publish_regulation(
            reg_id=reg_id,
            json_chunked_path=aifmd_path,
            client=bypass,
            root_page_id=ROOT_PAGE_ID,
            control_plane=cp,
        )

        plan_rows = cp.rows
        plan_by_title = {row["title"]: row for row in plan_rows}

        print("AIFMD planned operations:", len(plan_rows))
        print("publish result:", result)
        print("bypass calls:", len(bypass.calls))

        if bypass.calls:
            raise RuntimeError("Planning bypass detected")

        final_state = load_json(C4F_STATE)
        final_ops = final_state.get("operations") or {}

        c4f_by_title = {
            str(row.get("title") or ""): {
                "operation_key": key,
                "page_id": str(row.get("page_id")),
                "row": row,
            }
            for key, row in final_ops.items()
        }

        print("C4F certified titles:", len(c4f_by_title))

        if len(c4f_by_title) != 4:
            raise RuntimeError("C4F final state no longer has four unique titles")

        evidence["aifmd"] = {
            "path": aifmd_path.relative_to(ROOT).as_posix(),
            "reg_id": reg_id,
            "planned_operation_count": len(plan_rows),
            "publish_result": result,
        }
        evidence["checks"]["aifmd_full_plan_green"] = True

        print()
        print("3. AUTH + GLOBAL SPACE-ID INVENTORY")
        print("-" * 120)

        url = (
            os.environ.get("EKB_CONFLUENCE_URL", TARGET_URL).strip().rstrip("/")
            or TARGET_URL
        )
        space_key = (
            os.environ.get("EKB_CONFLUENCE_SPACE_KEY", TARGET_SPACE_KEY).strip()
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
            raise RuntimeError("Environment/token gate failed")

        session = requests.Session()
        session.auth = (user, password)
        session.headers.update({"Accept": "application/json"})

        auth = get_json(session, url + "/rest/api/user/current")
        print("current user HTTP:", auth["status_code"])
        if auth["status_code"] != 200:
            raise RuntimeError("Authentication failed")

        inventory_response = get_json(
            session,
            url + "/api/v2/pages",
            params={
                "space-id": TARGET_SPACE_ID,
                "status": "current",
                "limit": 100,
            },
        )
        if inventory_response["status_code"] != 200:
            raise RuntimeError(
                "Global pages inventory failed: "
                + str(inventory_response["status_code"])
            )

        inventory_payload = inventory_response.get("json") or {}
        inventory = inventory_payload.get("results") or []

        print("global inventory first page count:", len(inventory))
        print("global inventory next link:", repr(
            (inventory_payload.get("_links") or {}).get("next")
        ))

        exact_index = {}
        fold_index = {}

        for item in inventory:
            if not isinstance(item, dict):
                continue
            row = {
                "id": str(item.get("id") or ""),
                "title": str(item.get("title") or ""),
                "space_id": str(item.get("spaceId") or ""),
                "parent_id": (
                    None
                    if item.get("parentId") is None
                    else str(item.get("parentId"))
                ),
            }
            exact_index.setdefault(row["title"], []).append(row)
            fold_index.setdefault(collision_key(row["title"]), []).append(row)

        evidence["checks"]["auth_inventory_green"] = True

        print()
        print("4. FOUR CERTIFIED PAGES — EVERY SUB-CHECK")
        print("-" * 120)

        all_rows = {}
        all_metadata_green = True

        for title, certified in sorted(c4f_by_title.items()):
            page_id = certified["page_id"]
            plan_row = plan_by_title.get(title)

            response = get_json(
                session,
                url + "/api/v2/pages/" + page_id,
                params={"body-format": "storage"},
            )
            remote = page_summary(response.get("json"))
            remote_storage = (
                None if remote is None else remote.get("storage_value")
            )

            exact_matches = exact_index.get(title, [])
            folded_matches = fold_index.get(collision_key(title), [])

            expected_tokens = (
                None
                if plan_row is None
                else strict_tokens(plan_row["body"])
            )
            remote_tokens = (
                None
                if not isinstance(remote_storage, str)
                else strict_tokens(remote_storage)
            )

            checks = {
                "plan_title_found": plan_row is not None,
                "local_reg_id_exact": (
                    plan_row is not None
                    and reg_id == AIFMD_REG_ID
                ),
                "operation_key_exact": (
                    plan_row is not None
                    and plan_row["operation_key"]
                    == certified["operation_key"]
                ),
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
                "remote_id_exact": (
                    remote is not None and remote["id"] == page_id
                ),
                "remote_title_exact": (
                    remote is not None and remote["title"] == title
                ),
                "remote_space_exact": (
                    remote is not None and remote["space_id"] == TARGET_SPACE_ID
                ),
                "remote_status_current": (
                    remote is not None and remote["status"] == "current"
                ),
                "remote_parent_exact_certified": (
                    remote is not None
                    and remote["parent_id"]
                    == CERTIFIED_PARENT_BY_PAGE_ID[page_id]
                ),
                "remote_storage_present": (
                    isinstance(remote_storage, str) and bool(remote_storage)
                ),
                "remote_storage_strict_structural_exact": (
                    expected_tokens is not None
                    and remote_tokens is not None
                    and expected_tokens == remote_tokens
                ),
            }

            failed = [
                name for name, passed in checks.items() if not passed
            ]
            green = not failed
            all_metadata_green = all_metadata_green and green

            print()
            print(page_id, repr(title))
            print("  plan operation_key:", None if plan_row is None else repr(plan_row["operation_key"]))
            print("  C4F operation_key:", repr(certified["operation_key"]))
            print("  exact inventory IDs:", [r["id"] for r in exact_matches])
            print("  folded inventory IDs:", [r["id"] for r in folded_matches])
            print("  remote parent:", None if remote is None else repr(remote["parent_id"]))
            print("  expected parent:", repr(CERTIFIED_PARENT_BY_PAGE_ID[page_id]))
            print("  plan body SHA:", None if plan_row is None else plan_row["body_sha256"])
            print("  remote raw body SHA:", (
                None
                if not isinstance(remote_storage, str)
                else text_digest(remote_storage)
            ))
            print("  plan structural SHA:", (
                None
                if expected_tokens is None
                else text_digest(repr(expected_tokens))
            ))
            print("  remote structural SHA:", (
                None
                if remote_tokens is None
                else text_digest(repr(remote_tokens))
            ))

            for name, passed in checks.items():
                print("  " + name + ":", "PASS" if passed else "FAIL")

            print("  FAILED CHECKS:", failed)

            all_rows[title] = {
                "page_id": page_id,
                "plan_operation_key": (
                    None if plan_row is None else plan_row["operation_key"]
                ),
                "certified_operation_key": certified["operation_key"],
                "exact_inventory_ids": [r["id"] for r in exact_matches],
                "folded_inventory_ids": [r["id"] for r in folded_matches],
                "remote_parent_id": (
                    None if remote is None else remote["parent_id"]
                ),
                "expected_parent_id": CERTIFIED_PARENT_BY_PAGE_ID[page_id],
                "plan_body_sha256": (
                    None if plan_row is None else plan_row["body_sha256"]
                ),
                "remote_body_sha256": (
                    None
                    if not isinstance(remote_storage, str)
                    else text_digest(remote_storage)
                ),
                "plan_structural_sha256": (
                    None
                    if expected_tokens is None
                    else text_digest(repr(expected_tokens))
                ),
                "remote_structural_sha256": (
                    None
                    if remote_tokens is None
                    else text_digest(repr(remote_tokens))
                ),
                "checks": checks,
                "failed_checks": failed,
            }

        evidence["adoption_anatomy"] = all_rows
        evidence["checks"]["four_page_anatomy_completed"] = True

        print()
        print("5. DIAGNOSTIC CLASSIFICATION")
        print("-" * 120)

        failed_counter = {}
        for row in all_rows.values():
            for name in row["failed_checks"]:
                failed_counter[name] = failed_counter.get(name, 0) + 1

        print("failed check counts:", failed_counter)

        if all_metadata_green:
            classification = "C5_ADOPTION_ORACLE_UNEXPECTEDLY_ALL_GREEN_DIAGNOSTIC"
            status = "GREEN"
        else:
            classification = "C5_CERTIFIED_C4F_ADOPTION_FAILURE_ANATOMY_CAPTURED"
            status = "GREEN"

        evidence["failed_check_counts"] = failed_counter
        evidence["status"] = status
        evidence["classification"] = classification
        evidence["decision"] = (
            "Use failed_check_counts and per-page sub-checks to build one "
            "distinct corrected P1-07C5-V2. No product patch and no Confluence "
            "write is authorized by this diagnostic."
        )

        print("classification:", classification)

        print()
        print("6. IMMUTABILITY / GET-ONLY")
        print("-" * 120)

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
            "c5_harness_byte_identical": (
                C5_HARNESS.read_bytes() == before[str(C5_HARNESS)]
            ),
            "c5_evidence_byte_identical": (
                C5_EVIDENCE.read_bytes() == before[str(C5_EVIDENCE)]
            ),
            "zero_write_attempts": write_attempts == [],
            "network_all_get": all(
                row["method"] == "GET" for row in network_requests
            ),
        }

        for name, passed in final_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(final_checks.values()):
            raise RuntimeError("D1 final immutability seal failed")

        evidence["immutability"] = final_checks
        evidence["checks"]["immutability_getonly_green"] = True

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = "C5_D1_DIAGNOSTIC_RED"
        evidence["error"] = f"{type(exc).__name__}: {exc}"

        print()
        print("P1-07C5-D1 RED:", evidence["error"])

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
            raise RuntimeError("Refusing to overwrite C5-D1 evidence")

        EVIDENCE_PATH.write_bytes(canonical_json_bytes(evidence))

        print()
        print("Evidence:", EVIDENCE_PATH.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE_PATH))
        print("Network requests:", network_requests)
        print("Network write attempts:", write_attempts)
        print("Production SHA256:", evidence["production_sha256_final"])
        print("C4F state SHA256:", evidence["c4f_state_sha256_final"])
        print("Stage4 sums SHA256:", evidence["stage4_sums_sha256_final"])

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
