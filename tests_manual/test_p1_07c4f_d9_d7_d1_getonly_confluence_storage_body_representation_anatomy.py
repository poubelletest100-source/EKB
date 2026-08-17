"""
P1-07C4F-D9-D7-D1 — GET-ONLY CONFLUENCE STORAGE BODY REPRESENTATION ANATOMY

Context
-------
D9-D7 independent final seal turned RED ONLY because the two real Article
storage bodies were not byte-identical to the bodies reconstructed locally
from current production.

Everything else in D9-D7 was GREEN up to that point:
- frozen chain;
- final checkpoint anatomy;
- current production Article-body reconstruction;
- authentication;
- regulation/chapter readback;
- both Article IDs/titles/space/parents/status/versions;
- Article storage body present;
- zero remote writes.

D9-D7 evidence:
    tests_manual/test_p1_07c4f_d9_d7/runs/
    20260817T165229.383703Z_independent_real_c4f_recovery_final_seal.json
SHA256:
    d75e81ad48e0ef1cb2c162061a486781140b9d6c9c312609395d10257a33baaf

Purpose
-------
GET ONLY. No product patch. No checkpoint mutation.

For the two real Articles:
1. Reconstruct the expected storage body using CURRENT production and a TEMP
   checkpoint.
2. GET the real Confluence storage body.
3. Compare progressively:
   A. raw bytes/string equality;
   B. Unicode NFC + newline normalization;
   C. HTML-character-reference normalization;
   D. lexical storage token stream with:
      - tags normalized to lowercase;
      - attributes sorted;
      - character references decoded;
      - CR/LF normalized;
      - NO text whitespace collapsing;
      - whitespace-only data nodes between tags ignored;
   E. same token stream with whitespace collapsed only in ordinary text nodes;
   F. normalized visible text;
   G. ordered tag-name stream and tag multiset.
4. Record first raw and first token differences with bounded excerpts.
5. Preserve all real artifacts byte-identical and block every non-GET request.

Classification
--------------
If BOTH Articles are equal at level D:
    CONFLUENCE_STORAGE_SERIALIZATION_ONLY_HARNESS_RED_CONFIRMED

If level D differs but BOTH are equal at level E AND visible text is equal:
    CONFLUENCE_STORAGE_WHITESPACE_NORMALIZATION_HARNESS_RED_CONFIRMED

Otherwise:
    CONFLUENCE_STORAGE_BODY_DIFFERENCE_REQUIRES_FURTHER_DIAGNOSIS_RED

This harness intentionally does NOT certify weaker visible-text-only equality
as final GREEN because structural differences could still be material.
"""

from __future__ import annotations

import ast
import copy
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import importlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any
import unicodedata
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
PREPATCH_BACKUP = (
    ROOT / "modules" /
    "confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak"
)

C4F_STATE = (
    ROOT / "tests_manual" / "test_p1_07c4f" /
    "real_publication_state.json"
)
D9_STATE_BACKUP = (
    ROOT / "tests_manual" / "test_p1_07c4f" /
    "real_publication_state.json.p1_07c4f_d9_pre_recovery.bak"
)
D9_D6_STATE_BACKUP = (
    ROOT / "tests_manual" / "test_p1_07c4f" /
    "real_publication_state.json.p1_07c4f_d9_d6_pre_recovery.bak"
)
D9_D6_V2_STATE_BACKUP = (
    ROOT / "tests_manual" / "test_p1_07c4f" /
    "real_publication_state.json.p1_07c4f_d9_d6_v2_pre_continuation.bak"
)
C4F_SUBSET = (
    ROOT / "tests_manual" / "test_p1_07c4f" /
    "aifmd_069A_subset_chunked.json"
)

STAGE4_SUMS = (
    ROOT / "tests_manual" / "test_p1_07c1c" /
    "STAGE4_CHUNKED_SHA256SUMS.txt"
)

D9_D6_V2_HARNESS = (
    ROOT / "tests_manual" /
    "test_p1_07c4f_d9_d6_v2_guarded_real_continuation_after_confirmed_first_put.py"
)
D9_D6_V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c4f_d9_d6_v2" / "runs" /
    "20260817T164643.138215Z_guarded_real_d9_d6_continuation_recovery.json"
)
D9_D6_V2_JOURNAL = (
    ROOT / "tests_manual" / "test_p1_07c4f_d9_d6_v2" /
    "real_continuation_journal.json"
)

D9_D7_HARNESS = (
    ROOT / "tests_manual" /
    "test_p1_07c4f_d9_d7_independent_real_getonly_final_recovery_seal.py"
)
D9_D7_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c4f_d9_d7" / "runs" /
    "20260817T165229.383703Z_independent_real_c4f_recovery_final_seal.json"
)

OUTPUT_DIR = (
    ROOT / "tests_manual" /
    "test_p1_07c4f_d9_d7_d1"
)
RUNS_DIR = OUTPUT_DIR / "runs"

EXPECTED_PRODUCTION_SHA256 = (
    "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821"
)
EXPECTED_PREPATCH_SHA256 = (
    "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952"
)
EXPECTED_ORIGINAL_STATE_SHA256 = (
    "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34"
)
EXPECTED_FINAL_STATE_SHA256 = (
    "ec1b58ea653449f4f530b630e61891573bf536239b4d026757ed53395e2415f3"
)
EXPECTED_STAGE4_SHA256 = (
    "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0"
)
EXPECTED_CP_METHOD_SHA256 = (
    "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        EXPECTED_PRODUCTION_SHA256,
    "modules/confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak":
        EXPECTED_PREPATCH_SHA256,
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        EXPECTED_FINAL_STATE_SHA256,
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_pre_recovery.bak":
        EXPECTED_ORIGINAL_STATE_SHA256,
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_d6_pre_recovery.bak":
        EXPECTED_ORIGINAL_STATE_SHA256,
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_d6_v2_pre_continuation.bak":
        EXPECTED_ORIGINAL_STATE_SHA256,
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        EXPECTED_STAGE4_SHA256,
    "tests_manual/test_p1_07c4f_d9_d6_v2_guarded_real_continuation_after_confirmed_first_put.py":
        "480af811ad58bcbd0f2efc077f757a1da7d26896c6cacce0474ee5f9378b746c",
    "tests_manual/test_p1_07c4f_d9_d6_v2/runs/20260817T164643.138215Z_guarded_real_d9_d6_continuation_recovery.json":
        "8cb49ed4037441e5be2aaba1b2399d0b99e99e8b9ddb9d5ba66f06f6dac2b508",
    "tests_manual/test_p1_07c4f_d9_d6_v2/real_continuation_journal.json":
        "b433fb89f7f1aac39cf660beb5c593f96af9b53cebf608a5f67e30761f9a4908",
    "tests_manual/test_p1_07c4f_d9_d7_independent_real_getonly_final_recovery_seal.py":
        "09ec6625ef1cad0c4531ea0801e522b64e329d5d45f3b28918a8ff85660d55d2",
    "tests_manual/test_p1_07c4f_d9_d7/runs/20260817T165229.383703Z_independent_real_c4f_recovery_final_seal.json":
        "d75e81ad48e0ef1cb2c162061a486781140b9d6c9c312609395d10257a33baaf",
}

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
ARTICLE_KEYS = {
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
            None if payload is not None else response.text[:500]
        ),
    }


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
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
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
            "Could not recover PublicationControlPlane method source"
        )

    return text_digest(segment)


def normalize_newlines_nfc(value: str) -> str:
    return unicodedata.normalize(
        "NFC",
        str(value).replace("\r\n", "\n").replace("\r", "\n"),
    )


def normalize_charrefs(value: str) -> str:
    return unescape(
        normalize_newlines_nfc(value)
    )


def collapse_ws(value: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        normalize_charrefs(value),
    ).strip()


def bounded_excerpt(value: str, index: int, radius: int = 160) -> str:
    value = str(value)
    if index < 0:
        index = 0
    start = max(0, index - radius)
    end = min(len(value), index + radius)
    return value[start:end]


def first_diff(a: str, b: str) -> dict[str, Any] | None:
    limit = min(len(a), len(b))

    for index in range(limit):
        if a[index] != b[index]:
            return {
                "index": index,
                "expected_char": repr(a[index]),
                "remote_char": repr(b[index]),
                "expected_excerpt": bounded_excerpt(a, index),
                "remote_excerpt": bounded_excerpt(b, index),
            }

    if len(a) != len(b):
        return {
            "index": limit,
            "expected_char": (
                "<EOF>" if limit >= len(a) else repr(a[limit])
            ),
            "remote_char": (
                "<EOF>" if limit >= len(b) else repr(b[limit])
            ),
            "expected_excerpt": bounded_excerpt(a, limit),
            "remote_excerpt": bounded_excerpt(b, limit),
        }

    return None


class StorageTokenizer(HTMLParser):
    """
    Lexical/canonical tokenizer for Confluence storage fragments.

    It deliberately does not try to validate XHTML/XML. It normalizes:
    - tag names to lower-case (HTMLParser behavior);
    - attribute order;
    - character references;
    - Unicode NFC / newlines;
    - optional text-node whitespace collapsing.

    Whitespace-only data nodes between markup tokens are ignored.

    Attribute VALUES keep their internal whitespace except newline/NFC/entity
    normalization; this prevents silently weakening important values.
    """

    def __init__(self, collapse_text_ws: bool):
        super().__init__(convert_charrefs=True)
        self.collapse_text_ws = bool(collapse_text_ws)
        self.tokens: list[Any] = []
        self.tag_names: list[str] = []
        self.visible_data: list[str] = []

    def norm_attr_value(self, value: str | None) -> str | None:
        if value is None:
            return None
        return normalize_charrefs(value)

    def handle_starttag(self, tag, attrs):
        attrs_norm = tuple(
            sorted(
                (
                    str(name).lower(),
                    self.norm_attr_value(value),
                )
                for name, value in attrs
            )
        )
        tag = str(tag).lower()
        self.tokens.append(("START", tag, attrs_norm))
        self.tag_names.append(tag)

    def handle_startendtag(self, tag, attrs):
        attrs_norm = tuple(
            sorted(
                (
                    str(name).lower(),
                    self.norm_attr_value(value),
                )
                for name, value in attrs
            )
        )
        tag = str(tag).lower()
        self.tokens.append(("EMPTY", tag, attrs_norm))
        self.tag_names.append(tag)

    def handle_endtag(self, tag):
        tag = str(tag).lower()
        self.tokens.append(("END", tag))

    def handle_data(self, data):
        value = normalize_newlines_nfc(data)
        if value.strip() == "":
            # formatting-only whitespace between tags
            return

        if self.collapse_text_ws:
            value = re.sub(r"\s+", " ", value)

        self.tokens.append(("DATA", value))
        self.visible_data.append(value)

    def handle_entityref(self, name):
        # convert_charrefs=True normally resolves this in data/attrs.
        self.handle_data(unescape("&" + str(name) + ";"))

    def handle_charref(self, name):
        self.handle_data(unescape("&#" + str(name) + ";"))

    def handle_comment(self, data):
        # comments are retained: if Confluence adds/removes a comment,
        # structural canonical equality should not silently ignore it.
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


def tokenize(value: str, collapse_text_ws: bool) -> StorageTokenizer:
    parser = StorageTokenizer(
        collapse_text_ws=collapse_text_ws
    )
    parser.feed(str(value))
    parser.close()
    return parser


def first_token_diff(a: list[Any], b: list[Any]) -> dict[str, Any] | None:
    limit = min(len(a), len(b))

    for index in range(limit):
        if a[index] != b[index]:
            return {
                "index": index,
                "expected_token": repr(a[index])[:1000],
                "remote_token": repr(b[index])[:1000],
                "expected_context": [
                    repr(x)[:500]
                    for x in a[max(0, index - 2): index + 3]
                ],
                "remote_context": [
                    repr(x)[:500]
                    for x in b[max(0, index - 2): index + 3]
                ],
            }

    if len(a) != len(b):
        return {
            "index": limit,
            "expected_token": (
                "<EOF>" if limit >= len(a) else repr(a[limit])[:1000]
            ),
            "remote_token": (
                "<EOF>" if limit >= len(b) else repr(b[limit])[:1000]
            ),
            "expected_context": [
                repr(x)[:500]
                for x in a[max(0, limit - 2): limit + 3]
            ],
            "remote_context": [
                repr(x)[:500]
                for x in b[max(0, limit - 2): limit + 3]
            ],
        }

    return None


class RecordingDelegate:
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
        body_text = str(body)

        self.calls.append(
            {
                "title": str(title),
                "parent_id": str(parent_id),
                "body": body_text,
                "body_sha256": text_digest(body_text),
            }
        )

        return (
            f"d9d7d1-local-{self.counter}",
            "created",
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


def semantic_gate() -> dict[str, bool]:
    d7 = load_json(D9_D7_EVIDENCE)

    return {
        "D9_D7_exact_RED_classification": (
            d7.get("status") == "RED"
            and d7.get("classification")
            == "INDEPENDENT_REAL_C4F_RECOVERY_FINAL_SEAL_RED"
        ),
        "D9_D7_error_exact_stage": (
            "Independent four-page real readback failed"
            in str(d7.get("error") or "")
        ),
        "D9_D7_zero_write_attempts": (
            d7.get("network_write_attempts") == []
        ),
        "D9_D7_production_unchanged": (
            d7.get("production_sha256_final")
            == EXPECTED_PRODUCTION_SHA256
        ),
        "D9_D7_final_state_unchanged": (
            d7.get("c4f_state_sha256_final")
            == EXPECTED_FINAL_STATE_SHA256
        ),
        "D9_D7_stage4_unchanged": (
            d7.get("stage4_sums_sha256_final")
            == EXPECTED_STAGE4_SHA256
        ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D9-D7-D1 — GET-ONLY CONFLUENCE STORAGE BODY REPRESENTATION ANATOMY"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S.%fZ")

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D9-D7-D1",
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
                "D9-D7-D1 IS GET-ONLY; non-GET request blocked"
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
        D9_D6_V2_STATE_BACKUP,
        STAGE4_SUMS,
        D9_D6_V2_HARNESS,
        D9_D6_V2_EVIDENCE,
        D9_D6_V2_JOURNAL,
        D9_D7_HARNESS,
        D9_D7_EVIDENCE,
    ]

    protected_before = {
        str(path): path.read_bytes()
        for path in protected_paths
    }

    try:
        print()
        print("1. FROZEN D9-D7 RED / FINAL RECOVERY CHAIN")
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

        if not frozen_green:
            raise RuntimeError(
                "Frozen D9-D7-D1 predecessor hash chain changed"
            )

        gates = semantic_gate()

        for name, passed in gates.items():
            print(
                name + ":",
                "PASS" if passed else "FAIL",
            )

        if not all(gates.values()):
            raise RuntimeError(
                "D9-D7 RED semantic gate failed"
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
                "Certified PublicationControlPlane method changed"
            )

        evidence["frozen_hashes"] = frozen
        evidence["semantic_gate"] = gates
        evidence["control_plane_method_sha256"] = cp_hash
        evidence["checks"][
            "frozen_d9_d7_red_chain_green"
        ] = True

        print()
        print("2. FINAL CHECKPOINT / LOCAL EXPECTED BODY RECONSTRUCTION")
        print("-" * 120)

        confluencer = importlib.import_module(
            "modules.confluencer"
        )
        publish_regulation = confluencer.publish_regulation
        control_cls = confluencer.PublicationControlPlane

        final_state = load_json(C4F_STATE)
        operations = final_state.get("operations") or {}

        checkpoint_checks = {
            "schema_version_1":
                final_state.get("schema_version") == 1,
            "exact_four_operations":
                len(operations) == 4,
            "all_four_success":
                all(
                    row.get("status") == "SUCCESS"
                    for row in operations.values()
                ),
            "article_keys_present":
                ARTICLE_KEYS.issubset(set(operations)),
            "final_state_sha_exact":
                digest(C4F_STATE)
                == EXPECTED_FINAL_STATE_SHA256,
        }

        for name, passed in checkpoint_checks.items():
            print(
                name + ":",
                "PASS" if passed else "FAIL",
            )

        if not all(checkpoint_checks.values()):
            raise RuntimeError(
                "Final checkpoint changed before body anatomy"
            )

        article_page_by_key = {
            key: str(operations[key].get("page_id"))
            for key in ARTICLE_KEYS
        }
        article_title_by_key = {
            key: str(operations[key].get("title") or "")
            for key in ARTICLE_KEYS
        }

        if (
            len(set(article_page_by_key.values())) != 2
            or set(article_title_by_key.values())
            != EXPECTED_ARTICLE_TITLES
        ):
            raise RuntimeError(
                "Final Article IDs/titles are not exact"
            )

        reconstruction_state = copy.deepcopy(final_state)

        for key in ARTICLE_KEYS:
            row = reconstruction_state["operations"][key]
            row["status"] = "FAILED"
            row["attempts"] = 0
            row["page_id"] = None
            row["action"] = None
            row["last_http_status"] = None
            row["last_error"] = (
                "D9_D7_D1_LOCAL_RECONSTRUCTION_ONLY"
            )

        recorder = RecordingDelegate()
        bypass = BypassSentinel()

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4f_d9_d7_d1_body_"
        ) as td:
            temp_state = Path(td) / "state.json"
            temp_state.write_bytes(
                canonical_json_bytes(
                    reconstruction_state
                )
            )

            cp = control_cls(
                client=recorder,
                state_path=temp_state,
                max_pages=2,
                max_retries=2,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            reconstruction_result = publish_regulation(
                reg_id=REG_ID,
                json_chunked_path=C4F_SUBSET,
                client=bypass,
                root_page_id=ROOT_PAGE_ID,
                control_plane=cp,
            )

        expected_by_title = {
            row["title"]: row
            for row in recorder.calls
        }

        reconstruction_checks = {
            "exact_two_calls":
                len(recorder.calls) == 2,
            "titles_exact":
                set(expected_by_title)
                == EXPECTED_ARTICLE_TITLES,
            "parents_both_chapter":
                all(
                    row["parent_id"] == CHAPTER_PAGE_ID
                    for row in recorder.calls
                ),
            "bodies_nonempty":
                all(
                    bool(row["body"])
                    for row in recorder.calls
                ),
            "bypass_zero":
                bypass.calls == [],
            "result_all_four_semantics":
                reconstruction_result
                == {
                    "created": 4,
                    "updated": 0,
                    "failed": 0,
                },
        }

        for name, passed in reconstruction_checks.items():
            print(
                name + ":",
                "PASS" if passed else "FAIL",
            )

        if not all(reconstruction_checks.values()):
            raise RuntimeError(
                "Local current body reconstruction failed"
            )

        evidence["checkpoint_checks"] = checkpoint_checks
        evidence["reconstruction_checks"] = reconstruction_checks
        evidence["checks"][
            "current_expected_body_reconstruction_green"
        ] = True

        print()
        print("3. ENVIRONMENT / AUTHENTICATION")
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
                env["space_key"] == TARGET_SPACE_KEY,
            "user_exact":
                env["user"] == TARGET_USER,
            "token_present":
                bool(env["password"]),
        }

        for name, passed in env_checks.items():
            print(
                name + ":",
                "PASS" if passed else "FAIL",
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
            {"Accept": "application/json"}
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
        print("4. REAL GET-ONLY STORAGE BODY ANATOMY — TWO ARTICLES")
        print("-" * 120)

        comparisons = {}
        level_d_all = True
        level_e_all = True
        visible_text_all = True
        page_metadata_all = True

        for key in sorted(ARTICLE_KEYS):
            page_id = article_page_by_key[key]
            title = article_title_by_key[key]
            expected = expected_by_title[title]["body"]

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

            remote = (
                None
                if page is None
                else page.get("storage_value")
            )

            metadata_checks = {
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
                        == CHAPTER_PAGE_ID
                    ),
                "status_current":
                    (
                        page is not None
                        and page["status"] == "current"
                    ),
                "version_exact_1":
                    (
                        page is not None
                        and page["version"] == 1
                    ),
                "storage_present":
                    isinstance(remote, str)
                    and bool(remote),
            }

            page_metadata_green = all(
                metadata_checks.values()
            )
            page_metadata_all = (
                page_metadata_all
                and page_metadata_green
            )

            if not page_metadata_green:
                raise RuntimeError(
                    "Article metadata/readback changed for page "
                    + page_id
                )

            remote = str(remote)

            expected_b = expected.encode("utf-8")
            remote_b = remote.encode("utf-8")

            expected_nl = normalize_newlines_nfc(expected)
            remote_nl = normalize_newlines_nfc(remote)

            expected_charrefs = normalize_charrefs(expected)
            remote_charrefs = normalize_charrefs(remote)

            strict_expected = tokenize(
                expected,
                collapse_text_ws=False,
            )
            strict_remote = tokenize(
                remote,
                collapse_text_ws=False,
            )

            ws_expected = tokenize(
                expected,
                collapse_text_ws=True,
            )
            ws_remote = tokenize(
                remote,
                collapse_text_ws=True,
            )

            strict_equal = (
                strict_expected.tokens
                == strict_remote.tokens
            )
            ws_equal = (
                ws_expected.tokens
                == ws_remote.tokens
            )

            expected_visible = collapse_ws(
                "".join(
                    strict_expected.visible_data
                )
            )
            remote_visible = collapse_ws(
                "".join(
                    strict_remote.visible_data
                )
            )
            visible_equal = (
                expected_visible
                == remote_visible
            )

            tag_stream_equal = (
                strict_expected.tag_names
                == strict_remote.tag_names
            )
            tag_multiset_equal = (
                Counter(strict_expected.tag_names)
                == Counter(strict_remote.tag_names)
            )

            checks = {
                "A_raw_exact":
                    expected == remote,
                "B_newline_nfc_exact":
                    expected_nl == remote_nl,
                "C_charref_normalized_exact":
                    expected_charrefs
                    == remote_charrefs,
                "D_strict_structural_tokens_exact":
                    strict_equal,
                "E_ws_collapsed_structural_tokens_exact":
                    ws_equal,
                "F_visible_text_exact":
                    visible_equal,
                "G_ordered_tag_stream_exact":
                    tag_stream_equal,
                "G_tag_multiset_exact":
                    tag_multiset_equal,
            }

            level_d_all = (
                level_d_all and strict_equal
            )
            level_e_all = (
                level_e_all and ws_equal
            )
            visible_text_all = (
                visible_text_all
                and visible_equal
            )

            raw_diff = first_diff(
                expected,
                remote,
            )
            strict_token_diff = first_token_diff(
                strict_expected.tokens,
                strict_remote.tokens,
            )
            ws_token_diff = first_token_diff(
                ws_expected.tokens,
                ws_remote.tokens,
            )

            comparison = {
                "page_id": page_id,
                "operation_key": key,
                "title": title,
                "metadata_checks":
                    metadata_checks,
                "expected": {
                    "length_chars": len(expected),
                    "length_bytes": len(expected_b),
                    "sha256": sha256(
                        expected_b
                    ).hexdigest(),
                    "strict_token_count":
                        len(strict_expected.tokens),
                    "ws_token_count":
                        len(ws_expected.tokens),
                    "tag_count":
                        len(strict_expected.tag_names),
                    "visible_text_sha256":
                        text_digest(expected_visible),
                    "visible_text_length":
                        len(expected_visible),
                },
                "remote": {
                    "length_chars": len(remote),
                    "length_bytes": len(remote_b),
                    "sha256": sha256(
                        remote_b
                    ).hexdigest(),
                    "strict_token_count":
                        len(strict_remote.tokens),
                    "ws_token_count":
                        len(ws_remote.tokens),
                    "tag_count":
                        len(strict_remote.tag_names),
                    "visible_text_sha256":
                        text_digest(remote_visible),
                    "visible_text_length":
                        len(remote_visible),
                },
                "checks": checks,
                "first_raw_difference":
                    raw_diff,
                "first_strict_token_difference":
                    strict_token_diff,
                "first_ws_token_difference":
                    ws_token_diff,
                "tag_count_delta": {
                    tag: (
                        Counter(
                            strict_remote.tag_names
                        )[tag]
                        - Counter(
                            strict_expected.tag_names
                        )[tag]
                    )
                    for tag in sorted(
                        set(strict_expected.tag_names)
                        | set(strict_remote.tag_names)
                    )
                    if (
                        Counter(
                            strict_remote.tag_names
                        )[tag]
                        != Counter(
                            strict_expected.tag_names
                        )[tag]
                    )
                },
            }

            comparisons[key] = comparison

            print()
            print(
                page_id,
                repr(title),
            )
            print(
                "  expected chars/bytes/SHA:",
                len(expected),
                len(expected_b),
                sha256(expected_b).hexdigest(),
            )
            print(
                "  remote   chars/bytes/SHA:",
                len(remote),
                len(remote_b),
                sha256(remote_b).hexdigest(),
            )

            for name, passed in checks.items():
                print(
                    "  "
                    + name
                    + ":",
                    "PASS" if passed else "FAIL",
                )

            if raw_diff is not None:
                print(
                    "  first raw diff index:",
                    raw_diff["index"],
                )
                print(
                    "  expected excerpt repr:",
                    repr(
                        raw_diff["expected_excerpt"]
                    ),
                )
                print(
                    "  remote excerpt repr:",
                    repr(
                        raw_diff["remote_excerpt"]
                    ),
                )

            if strict_token_diff is not None:
                print(
                    "  first strict token diff:",
                    strict_token_diff["index"],
                )
                print(
                    "  expected token:",
                    strict_token_diff[
                        "expected_token"
                    ],
                )
                print(
                    "  remote token:",
                    strict_token_diff[
                        "remote_token"
                    ],
                )

            if comparison["tag_count_delta"]:
                print(
                    "  tag count delta:",
                    comparison["tag_count_delta"],
                )

        evidence["article_body_comparisons"] = comparisons
        evidence["checks"][
            "two_article_metadata_still_green"
        ] = page_metadata_all

        if not page_metadata_all:
            raise RuntimeError(
                "Article metadata changed during body anatomy"
            )

        print()
        print("5. REPRESENTATION CLASSIFICATION")
        print("-" * 120)

        print(
            "both_level_D_strict_structural_equal:",
            "PASS" if level_d_all else "FAIL",
        )
        print(
            "both_level_E_ws_structural_equal:",
            "PASS" if level_e_all else "FAIL",
        )
        print(
            "both_visible_text_equal:",
            "PASS" if visible_text_all else "FAIL",
        )

        if level_d_all:
            classification = (
                "CONFLUENCE_STORAGE_SERIALIZATION_ONLY_HARNESS_RED_CONFIRMED"
            )
            status = "GREEN"
            decision = (
                "Both real Article storage bodies are structurally identical "
                "to current-production bodies under a canonical tokenization "
                "that preserves all non-whitespace text and attribute values. "
                "D9-D7 raw byte equality is therefore a representation-only "
                "HARNESS false negative. A distinct final seal V2 may replace "
                "raw body equality with this strict structural canonical oracle."
            )
        elif (
            level_e_all
            and visible_text_all
        ):
            classification = (
                "CONFLUENCE_STORAGE_WHITESPACE_NORMALIZATION_HARNESS_RED_CONFIRMED"
            )
            status = "GREEN"
            decision = (
                "Both real Article storage bodies match current-production "
                "structure once ordinary text-node whitespace is normalized, "
                "and visible text is exact. D9-D7 is a storage-whitespace "
                "representation HARNESS false negative. Before final closure, "
                "a distinct V2 seal should use the evidenced whitespace-aware "
                "structural oracle rather than raw bytes."
            )
        else:
            classification = (
                "CONFLUENCE_STORAGE_BODY_DIFFERENCE_REQUIRES_FURTHER_DIAGNOSIS_RED"
            )
            status = "RED"
            decision = (
                "The body difference is not proven to be serialization-only "
                "under the conservative structural oracles used here. Preserve "
                "the completed recovery and all evidence; inspect the bounded "
                "first token differences before defining any weaker oracle."
            )

        evidence["status"] = status
        evidence["classification"] = classification
        evidence["decision"] = decision
        evidence["checks"][
            "body_anatomy_completed"
        ] = True

        print(
            "classification:",
            classification,
        )
        print(
            "decision:",
            decision,
        )

        print()
        print("6. IMMUTABILITY / GET-ONLY SEAL")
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
            "final_checkpoint_byte_identical":
                C4F_STATE.read_bytes()
                == protected_before[
                    str(C4F_STATE)
                ],
            "historical_d9_backup_byte_identical":
                D9_STATE_BACKUP.read_bytes()
                == protected_before[
                    str(D9_STATE_BACKUP)
                ],
            "d9_d6_backup_byte_identical":
                D9_D6_STATE_BACKUP.read_bytes()
                == protected_before[
                    str(D9_D6_STATE_BACKUP)
                ],
            "d9_d6_v2_backup_byte_identical":
                D9_D6_V2_STATE_BACKUP.read_bytes()
                == protected_before[
                    str(D9_D6_V2_STATE_BACKUP)
                ],
            "stage4_byte_identical":
                STAGE4_SUMS.read_bytes()
                == protected_before[
                    str(STAGE4_SUMS)
                ],
            "d9_d6_v2_harness_byte_identical":
                D9_D6_V2_HARNESS.read_bytes()
                == protected_before[
                    str(D9_D6_V2_HARNESS)
                ],
            "d9_d6_v2_evidence_byte_identical":
                D9_D6_V2_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_D6_V2_EVIDENCE)
                ],
            "d9_d6_v2_journal_byte_identical":
                D9_D6_V2_JOURNAL.read_bytes()
                == protected_before[
                    str(D9_D6_V2_JOURNAL)
                ],
            "d9_d7_harness_byte_identical":
                D9_D7_HARNESS.read_bytes()
                == protected_before[
                    str(D9_D7_HARNESS)
                ],
            "d9_d7_evidence_byte_identical":
                D9_D7_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_D7_EVIDENCE)
                ],
            "zero_remote_write_attempts":
                write_attempts == [],
            "network_all_get":
                all(
                    row["method"] == "GET"
                    for row in network_rows
                ),
        }

        for name, passed in final_checks.items():
            print(
                name + ":",
                "PASS" if passed else "FAIL",
            )

        if not all(final_checks.values()):
            raise RuntimeError(
                "D9-D7-D1 immutability/GET-only seal failed"
            )

        evidence["immutability"] = final_checks
        evidence["checks"][
            "immutability_and_getonly_green"
        ] = True

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = (
            "D9_D7_D1_BODY_REPRESENTATION_DIAGNOSTIC_HARNESS_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D9-D7-D1 RED:",
            evidence["error"],
        )
        print(
            "Preserve completed recovery and all evidence exactly; no write is authorized."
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
                + "_getonly_confluence_storage_body_representation_anatomy.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite D9-D7-D1 evidence"
            )

        evidence_path.write_bytes(
            canonical_json_bytes(
                evidence
            )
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
