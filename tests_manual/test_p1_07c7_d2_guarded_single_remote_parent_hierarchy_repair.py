"""
P1-07C7-D2 — GUARDED SINGLE REMOTE PARENT HIERARCHY REPAIR

THIS SCRIPT PERFORMS EXACTLY ONE REAL CONFLUENCE PUT IF ALL PREFLIGHTS PASS.

RED basis
---------
D1 full-corpus GET-only diagnosis proved:
    EXACT_ALL_THREE                         5965
    REMOTE_WRONG_CHECKPOINT_MATCHES_PRODUCT   1

Unique defect:
    document: 02013R0231-20240212
    page: CHAPTER III OPERATING CONDITIONS FOR AIFMs
    product/checkpoint desired parent: 3510110 (Regulation page)
    remote wrong parent:              3412402 (CHAPTER I page)

Repair contract
---------------
- one target page only, discovered from sealed D1 evidence;
- same page_id;
- same exact visible title;
- same exact storage body;
- same space/status;
- ONLY parentId changes 3412402 -> 3510110;
- version increments exactly by one;
- one PUT maximum;
- independent GET readback after PUT;
- no C6 checkpoint/progress/journal/completed mutation;
- no POST/PATCH/DELETE;
- no other PUT URL/page/title.

Crash safety
------------
Before the real PUT, D2 writes an immutable repair_intent.json containing:
- target page ID/title;
- old/new parent;
- current/next version;
- exact body hash;
- frozen local hashes.

If that intent file already exists, D2 refuses to run. Therefore a crash after
the PUT cannot be followed by an unsafe blind replay of the same harness.

Expected GREEN:
    GUARDED_SINGLE_REMOTE_PARENT_HIERARCHY_REPAIR_GREEN_D2
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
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

C6_DIR = ROOT / "tests_manual" / "test_p1_07c6"
STATES_DIR = C6_DIR / "document_states"
V4_MANIFEST = C6_DIR / "continuation_manifest_v4.jsonl"
PROGRESS = C6_DIR / "progress.json"
JOURNAL = C6_DIR / "mutation_journal.jsonl"
COMPLETED = C6_DIR / "COMPLETED.json"

S1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_v4_s1_postrun_seal"
    / "v4_postrun_duplicate_invocation_recovery_seal.json"
)

C7_V1_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c7_independent_real_confluence_final_getonly_seal.py"
)
C7_V1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c7"
    / "independent_real_confluence_final_getonly_seal.json"
)

D1_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c7_d1_full_corpus_getonly_parent_hierarchy_diagnosis.py"
)
D1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c7_d1"
    / "full_corpus_parent_hierarchy_diagnosis.json"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c7_d2"
INTENT = OUTPUT_DIR / "repair_intent.json"
EVIDENCE = OUTPUT_DIR / "guarded_single_remote_parent_repair.json"

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"

TARGET_REG_ID = "02013R0231-20240212"
TARGET_TITLE = (
    "CHAPTER IIIOPERATING CONDITIONS FOR AIFMs : "
    "OPERATING CONDITIONS FOR AIFMs — "
    "02013R0231-20240212"
)
DESIRED_PARENT_ID = "3510110"
WRONG_PARENT_ID = "3412402"

EXPECTED_HASHES = {
    PRODUCTION:
        "ce72fb6a215af60f2429bc8aa70c91d90b3f9b9c0ef4c7a5160d96fa23c86004",
    STAGE4_SUMS:
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    V4_MANIFEST:
        "86d09dbd88c3260f41383501fec45b262feb9555f36fba4e92c0d935c66fdd83",
    PROGRESS:
        "03e2cfb9c28821a973e340583500aaf06f320dcb8630d657269a591458dcd57b",
    JOURNAL:
        "a971ad83d868b8a6178b258b9ce78a1c2b7df171e63d2f2b34749c61aae19842",
    COMPLETED:
        "2ecd0044b183cd25e7d2929dacf743dd165f8228bcdf2d803caee94fa004530c",
    S1_EVIDENCE:
        "f16495f683c8ccdee7c064d728accecfa3ba67737799ee5b32cb980b7a8a1c94",
    C7_V1_HARNESS:
        "395e2b992d6057e7faa21c9dcd1de836511e36cc3afbdcfb14000efaa096e121",
    C7_V1_EVIDENCE:
        "63f67fa0c69db3ab2cbb3fca81248df02c1d3a862ee2c2973252ea4a4aa4db1d",
    D1_HARNESS:
        "b2b60f9932cf77bf395a8ee9ee0c5247ca6780530caa808fbfc6896493b37d2c",
    D1_EVIDENCE:
        "6a3e9836c70eb569c25e3ff190ead8a81556e7e67dfc8f42b86d73e3d1982b8a",
}

ACKS = {
    "EKB_C7_D2_SINGLE_PARENT_REPAIR_ACK": "YES",
    "EKB_C7_D2_EXACT_ONE_PUT_ACK": "YES",
    "EKB_C7_D2_PRESERVE_BODY_TITLE_PAGE_ID_ACK": "YES",
    "EKB_C7_D2_NO_CHECKPOINT_MUTATION_ACK": "YES",
    "EKB_C7_FRESH_TOKEN_ACK": "YES",
}


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(str(value).encode("utf-8")).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise RuntimeError(
                    f"Non-object JSONL {path} line {line_no}"
                )
            rows.append(row)
    return rows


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


def write_json_once(path: Path, payload: Any) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite immutable D2 artifact: "
            + str(path.relative_to(ROOT))
        )
    path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        mode="wb",
        dir=str(path.parent),
        prefix=path.name + ".",
        suffix=".tmp",
        delete=False,
    ) as handle:
        tmp = Path(handle.name)
        handle.write(canonical_json_bytes(payload))
        handle.flush()
        os.fsync(handle.fileno())

    os.replace(tmp, path)


def clean_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme and parsed.netloc:
        return parsed.scheme + "://" + parsed.netloc + parsed.path
    return str(url).split("?", 1)[0]


def find_chunked_file() -> Path:
    matches = list(
        STAGE4_ROOT.glob(
            f"{TARGET_REG_ID}/json/*_chunked.json"
        )
    )
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one Stage4 file for {TARGET_REG_ID}, "
            f"got {len(matches)}"
        )
    return matches[0]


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
        self.tokens.append(
            ("COMMENT", normalize_newlines_nfc(data))
        )

    def handle_decl(self, decl):
        self.tokens.append(
            ("DECL", normalize_newlines_nfc(decl))
        )

    def unknown_decl(self, data):
        self.tokens.append(
            ("UNKNOWN_DECL", normalize_newlines_nfc(data))
        )


def strict_tokens(value: str) -> list[Any]:
    parser = StorageTokenizer()
    parser.feed(str(value))
    parser.close()
    return parser.tokens


def strict_structure_equal(a: str, b: str) -> bool:
    return strict_tokens(a) == strict_tokens(b)


class CaptureCP:
    def __init__(self):
        self.counter = 0
        self.body: str | None = None
        self.operation_key: str | None = None
        self.parent_id: str | None = None

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        synth = f"D2LOCAL:{self.counter:05d}"

        if str(title) == TARGET_TITLE:
            if self.body is not None:
                raise RuntimeError(
                    "Target title emitted more than once locally"
                )
            self.body = str(body)
            self.operation_key = str(operation_key)
            self.parent_id = str(parent_id)

        return (synth, "created")


class NoBypassClient:
    def create_or_update_page(self, *args, **kwargs):
        raise AssertionError(
            "publish_regulation bypassed D2 capture control plane"
        )


def reconstruct_target_body() -> tuple[str, str, str]:
    module = importlib.import_module("modules.confluencer")
    cp = CaptureCP()

    result = module.publish_regulation(
        reg_id=TARGET_REG_ID,
        json_chunked_path=find_chunked_file(),
        client=NoBypassClient(),
        root_page_id="65825",
        control_plane=cp,
    )

    if int(result.get("failed", 0)) != 0:
        raise RuntimeError(
            "Local target document reconstruction returned failures"
        )

    if (
        cp.body is None
        or cp.operation_key is None
        or cp.parent_id is None
    ):
        raise RuntimeError(
            "Target title not emitted completely by CURRENT product"
        )

    return cp.body, cp.operation_key, cp.parent_id


def normalized_operation_tail(
    operation_key: str,
    parent_id: str,
) -> tuple[str, str]:
    operation_key = str(operation_key)
    parent_id = str(parent_id)

    if operation_key.startswith("source:"):
        return ("source", operation_key[len("source:"):])

    prefix = "page:" + parent_id + ":"
    if not operation_key.startswith(prefix):
        raise RuntimeError(
            "Fallback operation_key does not embed expected parent_id: "
            + repr(
                {
                    "operation_key": operation_key,
                    "parent_id": parent_id,
                }
            )
        )

    return ("page", operation_key[len(prefix):])


def find_state_target() -> tuple[str, dict[str, Any], Path]:
    path = STATES_DIR / (TARGET_REG_ID + ".json")
    state = load_json(path)
    operations = state.get("operations") or {}

    matches = [
        (str(key), row)
        for key, row in operations.items()
        if isinstance(row, dict)
        and str(row.get("title") or "") == TARGET_TITLE
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one persisted target state row, got {len(matches)}"
        )

    key, row = matches[0]
    return key, row, path


def manifest_target() -> dict[str, Any]:
    rows = [
        row
        for row in load_jsonl(V4_MANIFEST)
        if str(row.get("title") or "") == TARGET_TITLE
    ]
    if len(rows) != 1:
        raise RuntimeError(
            f"Expected one V4 manifest target row, got {len(rows)}"
        )
    return rows[0]


def response_page(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise RuntimeError("Invalid Confluence page JSON")

    body = payload.get("body") or {}
    storage = body.get("storage") or {}
    version = payload.get("version") or {}

    page = {
        "id": str(payload.get("id") or ""),
        "title": str(payload.get("title") or ""),
        "status": str(payload.get("status") or ""),
        "space_id": str(payload.get("spaceId") or ""),
        "parent_id": (
            None
            if payload.get("parentId") is None
            else str(payload.get("parentId"))
        ),
        "version": (
            version.get("number")
            if isinstance(version, dict)
            else None
        ),
        "storage_value": (
            storage.get("value")
            if isinstance(storage, dict)
            else None
        ),
    }

    if not page["id"]:
        raise RuntimeError("Confluence page JSON missing id")
    return page


def get_page(session, page_id: str) -> dict[str, Any]:
    response = session.get(
        TARGET_URL + "/api/v2/pages/" + str(page_id),
        params={"body-format": "storage"},
        timeout=60,
    )
    response.raise_for_status()
    return response_page(response.json())


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C7-D2 — GUARDED SINGLE REMOTE "
        "PARENT HIERARCHY REPAIR"
    )
    print("=" * 120)

    evidence: dict[str, Any] = {
        "phase": "P1-07C7-D2",
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "target": {},
        "network_requests": [],
        "network_write_attempts": [],
        "remote_mutation_reached": False,
        "error": None,
    }

    import requests

    original_request = requests.sessions.Session.request
    requests_seen: list[dict[str, Any]] = []
    writes_seen: list[dict[str, Any]] = []

    target_page_id_holder = {"value": None}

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
        requests_seen.append(row)

        if method_upper == "GET":
            return original_request(
                session,
                method,
                url,
                *args,
                **kwargs,
            )

        if method_upper != "PUT":
            blocked = {**row, "blocked": True}
            writes_seen.append(blocked)
            raise AssertionError(
                "D2 blocks every non-GET method except one exact PUT"
            )

        page_id = str(target_page_id_holder["value"] or "")
        expected_url = (
            TARGET_URL + "/api/v2/pages/" + page_id
        )

        payload = kwargs.get("json") or {}
        body = str(
            ((payload.get("body") or {}).get("value"))
            if isinstance(payload, dict)
            else ""
        )

        put_row = {
            **row,
            "page_id": str(payload.get("id") or ""),
            "title": str(payload.get("title") or ""),
            "space_id": str(payload.get("spaceId") or ""),
            "parent_id": str(payload.get("parentId") or ""),
            "version_number": (
                ((payload.get("version") or {}).get("number"))
                if isinstance(payload, dict)
                else None
            ),
            "body_sha256": text_digest(body),
            "body_utf8_bytes": len(body.encode("utf-8")),
        }

        if writes_seen:
            put_row["blocked"] = True
            writes_seen.append(put_row)
            raise AssertionError(
                "D2 allows at most one PUT attempt"
            )

        if cleaned != expected_url:
            put_row["blocked"] = True
            writes_seen.append(put_row)
            raise AssertionError(
                "D2 PUT URL is not exact target page"
            )

        writes_seen.append(put_row)

        response = original_request(
            session,
            method,
            url,
            *args,
            **kwargs,
        )
        put_row["http_status"] = response.status_code
        try:
            put_row["response_json"] = response.json()
        except Exception:
            put_row["response_json"] = None
            put_row["response_text"] = response.text[:1000]

        return response

    requests.sessions.Session.request = guarded_request

    protected_before = {
        str(path): path.read_bytes()
        for path in EXPECTED_HASHES
    }

    try:
        print()
        print("1. ACK / FROZEN RED CHAIN")
        print("-" * 120)

        if OUTPUT_DIR.exists():
            raise RuntimeError(
                "D2 output directory already exists; refusing rerun"
            )

        for name, expected in ACKS.items():
            passed = os.environ.get(name, "") == expected
            print(name + ":", "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Missing acknowledgement " + name + "=YES"
                )

        for path, expected_sha in EXPECTED_HASHES.items():
            actual = digest(path)
            passed = actual == expected_sha
            print(
                path.relative_to(ROOT),
                "PASS" if passed else "FAIL",
            )
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: "
                    + str(path.relative_to(ROOT))
                    + " actual="
                    + actual
                )

        d1 = load_json(D1_EVIDENCE)
        classes = d1.get("classification_counts") or {}
        mismatches = d1.get("mismatches") or []

        d1_gate = (
            d1.get("status") == "RED"
            and d1.get("classification")
            == "REMOTE_PARENT_HIERARCHY_PRODUCT_MISMATCH_CONFIRMED_D1"
            and d1.get("mismatch_count") == 1
            and classes.get("EXACT_ALL_THREE") == 5965
            and classes.get(
                "REMOTE_WRONG_CHECKPOINT_MATCHES_PRODUCT"
            ) == 1
            and len(mismatches) == 1
            and d1.get("network_write_attempts") == []
        )

        print("D1 unique remote hierarchy RED exact:", "PASS" if d1_gate else "FAIL")
        if not d1_gate:
            raise RuntimeError(
                "D1 unique remote hierarchy RED semantic gate failed"
            )

        mismatch = mismatches[0]

        mismatch_gate = (
            mismatch.get("reg_id") == TARGET_REG_ID
            and mismatch.get("title") == TARGET_TITLE
            and mismatch.get("classification")
            == "REMOTE_WRONG_CHECKPOINT_MATCHES_PRODUCT"
            and str(
                (mismatch.get("semantic_parent") or {}).get("id")
            ) == DESIRED_PARENT_ID
            and str(
                (mismatch.get("checkpoint_parent") or {}).get("id")
            ) == DESIRED_PARENT_ID
            and str(
                (mismatch.get("remote_parent") or {}).get("id")
            ) == WRONG_PARENT_ID
        )

        print("D1 exact target mismatch:", "PASS" if mismatch_gate else "FAIL")
        if not mismatch_gate:
            raise RuntimeError(
                "D1 mismatch identity does not equal frozen D2 target"
            )

        target_page_id = str(mismatch.get("page_id") or "")
        if not target_page_id:
            raise RuntimeError(
                "D1 mismatch has no target page_id"
            )
        target_page_id_holder["value"] = target_page_id

        evidence["checks"]["frozen_red_chain_green"] = True
        evidence["checks"]["d1_unique_target_red_exact"] = True

        print()
        print("2. LOCAL PRODUCT / CHECKPOINT / MANIFEST TARGET")
        print("-" * 120)

        (
            expected_body,
            expected_operation_key,
            local_synthetic_parent_id,
        ) = reconstruct_target_body()

        state_key, state_row, state_path = (
            find_state_target()
        )
        manifest_row = manifest_target()

        local_operation_identity = normalized_operation_tail(
            expected_operation_key,
            local_synthetic_parent_id,
        )
        persisted_operation_identity = normalized_operation_tail(
            state_key,
            DESIRED_PARENT_ID,
        )

        local_checks = {
            "state_status_SUCCESS":
                state_row.get("status") == "SUCCESS",
            "state_page_id_exact":
                str(state_row.get("page_id") or "")
                == target_page_id,
            "state_parent_desired":
                str(state_row.get("parent_id") or "")
                == DESIRED_PARENT_ID,
            "state_operation_identity_normalized_exact":
                persisted_operation_identity
                == local_operation_identity,
            "manifest_reg_id_exact":
                str(manifest_row.get("reg_id") or "")
                == TARGET_REG_ID,
            "manifest_body_sha_exact":
                str(manifest_row.get("body_sha256") or "")
                == text_digest(expected_body),
            "manifest_body_size_exact":
                int(manifest_row.get("body_utf8_bytes") or 0)
                == len(expected_body.encode("utf-8")),
        }

        for name, passed in local_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(local_checks.values()):
            raise RuntimeError(
                "Local product/checkpoint/manifest target gate failed"
            )

        evidence["checks"].update(local_checks)

        print()
        print("3. ENVIRONMENT / REMOTE PRE-MUTATION GET CERTIFICATION")
        print("-" * 120)

        url = os.environ.get(
            "EKB_CONFLUENCE_URL", ""
        ).strip().rstrip("/")
        space_key = os.environ.get(
            "EKB_CONFLUENCE_SPACE_KEY", ""
        ).strip()
        user = os.environ.get(
            "EKB_CONFLUENCE_USER", ""
        ).strip()
        password = os.environ.get(
            "EKB_CONFLUENCE_PASSWORD", ""
        )

        env_checks = {
            "url_exact": url == TARGET_URL,
            "space_key_exact":
                space_key == TARGET_SPACE_KEY,
            "user_exact":
                user == TARGET_USER,
            "token_present": bool(password),
        }

        for name, passed in env_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(env_checks.values()):
            raise RuntimeError(
                "D2 environment/token gate failed"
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
            TARGET_URL + "/rest/api/user/current",
            timeout=30,
        )
        print("current user HTTP:", auth.status_code)
        if auth.status_code != 200:
            raise RuntimeError(
                "D2 authentication failed"
            )

        remote = get_page(session, target_page_id)
        desired_parent = get_page(
            session,
            DESIRED_PARENT_ID,
        )
        wrong_parent = get_page(
            session,
            WRONG_PARENT_ID,
        )

        expected_semantic_parent_title = str(
            (mismatch.get("semantic_parent") or {}).get("title")
            or ""
        )
        expected_wrong_parent_title = str(
            (mismatch.get("remote_parent") or {}).get("title")
            or ""
        )

        preflight_checks = {
            "target_id_exact":
                remote["id"] == target_page_id,
            "target_title_exact":
                remote["title"] == TARGET_TITLE,
            "target_space_exact":
                remote["space_id"] == TARGET_SPACE_ID,
            "target_status_current":
                remote["status"] == "current",
            "target_wrong_parent_still_exact":
                remote["parent_id"] == WRONG_PARENT_ID,
            "target_version_int":
                isinstance(remote["version"], int),
            "target_storage_present":
                isinstance(remote["storage_value"], str),
            "target_storage_structure_matches_product":
                isinstance(remote["storage_value"], str)
                and strict_structure_equal(
                    expected_body,
                    remote["storage_value"],
                ),
            "desired_parent_id_exact":
                desired_parent["id"] == DESIRED_PARENT_ID,
            "desired_parent_title_exact":
                desired_parent["title"]
                == expected_semantic_parent_title,
            "desired_parent_space_current":
                desired_parent["space_id"] == TARGET_SPACE_ID
                and desired_parent["status"] == "current",
            "wrong_parent_id_exact":
                wrong_parent["id"] == WRONG_PARENT_ID,
            "wrong_parent_title_exact":
                wrong_parent["title"]
                == expected_wrong_parent_title,
            "wrong_parent_space_current":
                wrong_parent["space_id"] == TARGET_SPACE_ID
                and wrong_parent["status"] == "current",
        }

        for name, passed in preflight_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(preflight_checks.values()):
            raise RuntimeError(
                "Remote pre-mutation certification failed"
            )

        current_version = int(remote["version"])
        next_version = current_version + 1

        evidence["checks"].update(env_checks)
        evidence["checks"].update(preflight_checks)
        evidence["target"] = {
            "reg_id": TARGET_REG_ID,
            "title": TARGET_TITLE,
            "page_id": target_page_id,
            "local_synthetic_operation_key":
                expected_operation_key,
            "persisted_operation_key":
                state_key,
            "normalized_operation_identity":
                local_operation_identity,
            "wrong_parent_id": WRONG_PARENT_ID,
            "desired_parent_id": DESIRED_PARENT_ID,
            "current_version": current_version,
            "next_version": next_version,
            "expected_body_sha256":
                text_digest(expected_body),
            "expected_body_utf8_bytes":
                len(expected_body.encode("utf-8")),
            "remote_raw_body_sha256":
                text_digest(remote["storage_value"]),
            "checkpoint_state_path":
                str(state_path.relative_to(ROOT)),
            "checkpoint_state_sha256":
                digest(state_path),
        }

        print()
        print("4. IMMUTABLE REPAIR INTENT — BEFORE PUT")
        print("-" * 120)

        intent = {
            "schema_version": 1,
            "phase": "P1-07C7-D2",
            "created_at_utc": now_utc(),
            "script_sha256": digest(Path(__file__).resolve()),
            "d1_evidence_sha256": digest(D1_EVIDENCE),
            "target": evidence["target"],
            "mutation_contract": {
                "method": "PUT",
                "url":
                    TARGET_URL + "/api/v2/pages/" + target_page_id,
                "page_id": target_page_id,
                "title": TARGET_TITLE,
                "space_id": TARGET_SPACE_ID,
                "old_parent_id": WRONG_PARENT_ID,
                "new_parent_id": DESIRED_PARENT_ID,
                "body_sha256": text_digest(expected_body),
                "from_version": current_version,
                "to_version": next_version,
                "max_put_attempts": 1,
            },
            "frozen_local_hashes": {
                str(path.relative_to(ROOT)): digest(path)
                for path in EXPECTED_HASHES
            },
        }

        write_json_once(INTENT, intent)
        print("repair intent:", INTENT.relative_to(ROOT))
        print("repair intent SHA256:", digest(INTENT))

        print()
        print("5. EXACT ONE GUARDED PUT")
        print("-" * 120)

        payload = {
            "id": target_page_id,
            "status": "current",
            "title": TARGET_TITLE,
            "spaceId": TARGET_SPACE_ID,
            "parentId": DESIRED_PARENT_ID,
            "body": {
                "representation": "storage",
                "value": expected_body,
            },
            "version": {
                "number": next_version,
                "message":
                    "P1-07C7-D2 single certified parent hierarchy repair",
            },
        }

        # From this exact point onward, the mutation may have reached the
        # server even if the client later sees a transport exception.
        evidence["remote_mutation_reached"] = True

        response = session.put(
            TARGET_URL + "/api/v2/pages/" + target_page_id,
            json=payload,
            timeout=60,
        )

        print("PUT HTTP:", response.status_code)

        if response.status_code != 200:
            try:
                error_payload = response.json()
            except Exception:
                error_payload = response.text[:2000]
            raise RuntimeError(
                "D2 PUT failed HTTP "
                + str(response.status_code)
                + " payload="
                + repr(error_payload)
            )

        put_page = response_page(response.json())

        put_response_checks = {
            "put_response_id_exact":
                put_page["id"] == target_page_id,
            "put_response_title_exact":
                put_page["title"] == TARGET_TITLE,
            "put_response_space_exact":
                put_page["space_id"] == TARGET_SPACE_ID,
            "put_response_status_current":
                put_page["status"] == "current",
            "put_response_parent_now_desired":
                put_page["parent_id"] == DESIRED_PARENT_ID,
            "put_response_version_exact":
                put_page["version"] == next_version,
        }

        for name, passed in put_response_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(put_response_checks.values()):
            raise RuntimeError(
                "D2 PUT response invariant failed"
            )

        evidence["checks"].update(put_response_checks)

        print()
        print("6. INDEPENDENT GET READBACK")
        print("-" * 120)

        readback = get_page(
            session,
            target_page_id,
        )

        readback_checks = {
            "readback_id_exact":
                readback["id"] == target_page_id,
            "readback_title_exact":
                readback["title"] == TARGET_TITLE,
            "readback_space_exact":
                readback["space_id"] == TARGET_SPACE_ID,
            "readback_status_current":
                readback["status"] == "current",
            "readback_parent_desired":
                readback["parent_id"] == DESIRED_PARENT_ID,
            "readback_version_exact":
                readback["version"] == next_version,
            "readback_storage_present":
                isinstance(readback["storage_value"], str),
            "readback_storage_structure_exact":
                isinstance(readback["storage_value"], str)
                and strict_structure_equal(
                    expected_body,
                    readback["storage_value"],
                ),
        }

        for name, passed in readback_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(readback_checks.values()):
            raise RuntimeError(
                "D2 independent GET readback failed"
            )

        evidence["checks"].update(readback_checks)
        evidence["target"]["readback_raw_body_sha256"] = (
            text_digest(readback["storage_value"])
        )

        print()
        print("7. LOCAL IMMUTABILITY / MUTATION BUDGET")
        print("-" * 120)

        immutability = {}
        for path in EXPECTED_HASHES:
            passed = (
                path.read_bytes()
                == protected_before[str(path)]
            )
            immutability[
                str(path.relative_to(ROOT))
            ] = passed
            print(
                path.relative_to(ROOT),
                "PASS" if passed else "FAIL",
            )

        actual_puts = [
            row
            for row in writes_seen
            if row["method"] == "PUT"
            and not row.get("blocked")
        ]

        mutation_checks = {
            "exactly_one_put_attempt":
                len(actual_puts) == 1,
            "zero_post":
                not any(
                    row["method"] == "POST"
                    for row in writes_seen
                ),
            "zero_patch":
                not any(
                    row["method"] == "PATCH"
                    for row in writes_seen
                ),
            "zero_delete":
                not any(
                    row["method"] == "DELETE"
                    for row in writes_seen
                ),
            "zero_blocked_write_attempts":
                not any(
                    row.get("blocked")
                    for row in writes_seen
                ),
            "put_target_page_exact":
                len(actual_puts) == 1
                and actual_puts[0]["page_id"]
                == target_page_id,
            "put_parent_exact":
                len(actual_puts) == 1
                and actual_puts[0]["parent_id"]
                == DESIRED_PARENT_ID,
            "put_title_exact":
                len(actual_puts) == 1
                and actual_puts[0]["title"]
                == TARGET_TITLE,
            "put_body_exact":
                len(actual_puts) == 1
                and actual_puts[0]["body_sha256"]
                == text_digest(expected_body),
            "put_version_exact":
                len(actual_puts) == 1
                and actual_puts[0]["version_number"]
                == next_version,
            "all_frozen_local_artifacts_unchanged":
                all(immutability.values()),
        }

        for name, passed in mutation_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(mutation_checks.values()):
            raise RuntimeError(
                "D2 mutation budget/immutability failed"
            )

        evidence["checks"].update(mutation_checks)
        evidence["local_immutability"] = immutability
        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "GUARDED_SINGLE_REMOTE_PARENT_HIERARCHY_REPAIR_GREEN_D2"
        )
        evidence["decision"] = (
            "Exactly one remote parent hierarchy defect was repaired in "
            "place. C6 checkpoints were already semantically correct and "
            "remain byte-identical. A new distinct C7-V2 full GET-only seal "
            "is required before P1-07 closure."
        )

        print()
        print(
            "classification:",
            evidence["classification"],
        )
        print("REMOTE PARENT REPAIR GREEN: YES")
        print("C7-V2 FULL GET-ONLY RESEAL REQUIRED: YES")

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = (
            "P1_07C7_D2_GUARDED_SINGLE_PARENT_REPAIR_RED"
        )
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        evidence["decision"] = (
            "Preserve D2 intent/evidence and current remote state exactly. "
            "If the PUT was reached, DO NOT rerun D2; diagnose with a new "
            "distinct recovery harness."
        )

        print()
        print("D2 RED:", evidence["error"])
        print(
            "remote mutation reached:",
            evidence["remote_mutation_reached"],
        )

    finally:
        requests.sessions.Session.request = original_request

        evidence["network_requests"] = requests_seen
        evidence["network_write_attempts"] = writes_seen
        evidence["network_request_count"] = len(requests_seen)
        evidence["network_write_attempt_count"] = len(writes_seen)
        evidence["production_sha256_final"] = digest(PRODUCTION)
        evidence["progress_sha256_final"] = digest(PROGRESS)
        evidence["journal_sha256_final"] = digest(JOURNAL)
        evidence["completed_sha256_final"] = digest(COMPLETED)
        evidence["repair_intent_sha256"] = (
            digest(INTENT)
            if INTENT.exists()
            else None
        )
        evidence["finished_at_utc"] = now_utc()

        if not EVIDENCE.exists():
            EVIDENCE.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            EVIDENCE.write_bytes(
                canonical_json_bytes(evidence)
            )

        print()
        print("Evidence:", EVIDENCE.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE))
        print(
            "Repair intent:",
            INTENT.relative_to(ROOT)
            if INTENT.exists()
            else "<not written>",
        )
        if INTENT.exists():
            print("Repair intent SHA256:", digest(INTENT))
        print("Network requests:", len(requests_seen))
        print("Write attempts:", len(writes_seen))
        print("Production SHA256:", digest(PRODUCTION))

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
