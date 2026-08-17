"""
P1-07C4F-D9-D7-V3 — INDEPENDENT REAL GET-ONLY FINAL RECOVERY SEAL

Purpose
-------
Final independent certification of the completed real C4F AIFMD recovery after
D9-D6-V2.

D9-D6-V2 is already GREEN:
    GUARDED_REAL_D9_D6_CONTINUATION_RECOVERY_GREEN

This D9-D7-V3 harness performs NO remote writes.

It independently certifies:
1. Frozen production / Stage4 / historical RED-GREEN chain.
2. Final real checkpoint:
   - schema_version=1;
   - exactly 4 operations;
   - all 4 SUCCESS;
   - exact structural IDs 3047427 / 3080230;
   - exactly 2 distinct Article page IDs;
   - all titles are the CURRENT production desired titles;
   - recovery_history exists on all rows.
3. Current expected Article bodies are reconstructed locally using the REAL
   current publish_regulation() on a TEMP state only.
4. Real Confluence GET-only readback:
   - regulation page 3047427;
   - chapter page 3080230;
   - the two Article page IDs from final checkpoint;
   - exact title / space / parent / status;
   - expected versions:
       regulation = 2
       chapter    = 2
       Articles   = 1
   - Article storage bodies exactly match the locally reconstructed current
     production bodies.
5. Space-wide exact title bijection:
   each of the four desired titles resolves to exactly its expected page ID.
6. Local TEMP copy of final checkpoint:
   CURRENT publish_regulation() with max_pages=0 performs zero delegate calls
   and leaves the TEMP state byte-identical.
7. Real artifacts remain byte-identical; all remote traffic is GET-only.

No rollback / delete / patch / update is authorized.

Expected classification:
    INDEPENDENT_REAL_C4F_RECOVERY_FINAL_SEAL_GREEN
"""

from __future__ import annotations

import ast
import copy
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
D9_D6_V2_STATE_BACKUP = (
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

D9_D6_V2_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6_v2_guarded_real_continuation_after_confirmed_first_put.py"
)
D9_D6_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6_v2"
    / "runs"
    / "20260817T164643.138215Z_guarded_real_d9_d6_continuation_recovery.json"
)
D9_D6_V2_JOURNAL = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d6_v2"
    / "real_continuation_journal.json"
)

D9_D7_V1_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d7_independent_real_getonly_final_recovery_seal.py"
)
D9_D7_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d7"
    / "runs"
    / "20260817T165229.383703Z_independent_real_c4f_recovery_final_seal.json"
)
D9_D7_D1_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d7_d1_getonly_confluence_storage_body_representation_anatomy.py"
)
D9_D7_D1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d7_d1"
    / "runs"
    / "20260817T165707.790452Z_getonly_confluence_storage_body_representation_anatomy.json"
)

D9_D7_V2_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d7_v2_independent_real_getonly_final_recovery_seal.py"
)
D9_D7_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d7_v2"
    / "runs"
    / "20260817T170316.335909Z_independent_real_c4f_recovery_final_seal_v2.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d7_v3"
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
    "tests_manual/test_p1_07c4f_d9_d7_d1_getonly_confluence_storage_body_representation_anatomy.py":
        "48e26e3b774f092f004edd8339e15fdca43422161020e651d1fc814dc0a7c3c1",
    "tests_manual/test_p1_07c4f_d9_d7_d1/runs/20260817T165707.790452Z_getonly_confluence_storage_body_representation_anatomy.json":
        "97ade1604630793b4d289b205655b894a33f8a2423b0b1c1d310b3b248ac40d8",
    "tests_manual/test_p1_07c4f_d9_d7_v2_independent_real_getonly_final_recovery_seal.py":
        "01681ffb680e3e0c7b99957535ab321784420ab6a80f77d8d8fa2c0704bc4c8a",
    "tests_manual/test_p1_07c4f_d9_d7_v2/runs/20260817T170316.335909Z_independent_real_c4f_recovery_final_seal_v2.json":
        "70b1c27ddcc05a11751a67cbb57cd5596faef43b9db74a97646b838794175740",
}

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"

REG_ID = "02011L0061-20260416"
ROOT_PAGE_ID = "2981890"
REGULATION_PAGE_ID = "3047427"
CHAPTER_PAGE_ID = "3080230"

EXPECTED_ARTICLE_PAGE_IDS = {
    "3440641",
    "3375106",
}
EXPECTED_ALL_PAGE_IDS = {
    REGULATION_PAGE_ID,
    CHAPTER_PAGE_ID,
    *EXPECTED_ARTICLE_PAGE_IDS,
}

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
            None
            if payload is not None
            else response.text[:500]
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


def normalize_newlines_nfc(value: str) -> str:
    return unicodedata.normalize(
        "NFC",
        str(value).replace("\r\n", "\n").replace("\r", "\n"),
    )


def normalize_charrefs(value: str) -> str:
    return unescape(
        normalize_newlines_nfc(value)
    )


class StorageTokenizer(HTMLParser):
    """
    Exact D9-D7-D1 level-D structural oracle.

    It normalizes representation only:
    - tag names to lower-case;
    - attribute order;
    - character references;
    - Unicode NFC/newlines;
    - formatting-only whitespace data nodes between tags.

    It DOES NOT collapse non-whitespace text and DOES NOT weaken attribute
    values. Thus <br/> and <br /> are equivalent, while structural/textual
    changes remain detectable.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tokens: list[Any] = []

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
        self.tokens.append(
            (
                "START",
                str(tag).lower(),
                attrs_norm,
            )
        )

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
        self.tokens.append(
            (
                "EMPTY",
                str(tag).lower(),
                attrs_norm,
            )
        )

    def handle_endtag(self, tag):
        self.tokens.append(
            (
                "END",
                str(tag).lower(),
            )
        )

    def handle_data(self, data):
        value = normalize_newlines_nfc(data)

        if value.strip() == "":
            return

        self.tokens.append(
            (
                "DATA",
                value,
            )
        )

    def handle_entityref(self, name):
        self.handle_data(
            unescape(
                "&" + str(name) + ";"
            )
        )

    def handle_charref(self, name):
        self.handle_data(
            unescape(
                "&#" + str(name) + ";"
            )
        )

    def handle_comment(self, data):
        self.tokens.append(
            (
                "COMMENT",
                normalize_newlines_nfc(data),
            )
        )

    def handle_decl(self, decl):
        self.tokens.append(
            (
                "DECL",
                normalize_newlines_nfc(decl),
            )
        )

    def unknown_decl(self, data):
        self.tokens.append(
            (
                "UNKNOWN_DECL",
                normalize_newlines_nfc(data),
            )
        )


def strict_storage_tokens(value: str) -> list[Any]:
    parser = StorageTokenizer()
    parser.feed(str(value))
    parser.close()
    return parser.tokens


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
            f"d9d7-local-{self.counter}",
            "created",
        )


class MustNotDelegate:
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
            "D9-D7 zero-replay delegate was unexpectedly called"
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
    v2 = load_json(
        D9_D6_V2_EVIDENCE
    )
    d7_v1 = load_json(
        D9_D7_V1_EVIDENCE
    )
    d7_d1 = load_json(
        D9_D7_D1_EVIDENCE
    )
    d7_v2 = load_json(
        D9_D7_V2_EVIDENCE
    )

    return {
        "D9_D7_V2_execution_environment_RED_preserved": (
            d7_v2.get("status") == "RED"
            and d7_v2.get("classification")
            == "INDEPENDENT_REAL_C4F_RECOVERY_FINAL_SEAL_V2_RED"
            and "Confluence environment/token gate failed"
            in str(d7_v2.get("error") or "")
            and d7_v2.get("network_requests") == []
            and d7_v2.get("network_write_attempts") == []
            and d7_v2.get("production_sha256_final")
            == EXPECTED_PRODUCTION_SHA256
            and d7_v2.get("c4f_state_sha256_final")
            == EXPECTED_FINAL_STATE_SHA256
            and d7_v2.get("stage4_sums_sha256_final")
            == EXPECTED_STAGE4_SHA256
        ),
        "D9_D7_V1_exact_body_representation_RED_preserved": (
            d7_v1.get("status") == "RED"
            and d7_v1.get("classification")
            == "INDEPENDENT_REAL_C4F_RECOVERY_FINAL_SEAL_RED"
            and "Independent four-page real readback failed"
            in str(d7_v1.get("error") or "")
            and d7_v1.get("network_write_attempts") == []
            and d7_v1.get("c4f_state_sha256_final")
            == EXPECTED_FINAL_STATE_SHA256
        ),
        "D9_D7_D1_strict_structural_oracle_GREEN": (
            d7_d1.get("status") == "GREEN"
            and d7_d1.get("classification")
            == "CONFLUENCE_STORAGE_SERIALIZATION_ONLY_HARNESS_RED_CONFIRMED"
            and d7_d1.get("network_write_attempts") == []
            and d7_d1.get("c4f_state_sha256_final")
            == EXPECTED_FINAL_STATE_SHA256
            and (
                d7_d1.get("checks")
                or {}
            ).get("body_anatomy_completed")
            is True
        ),
        "D9_D6_V2_GREEN": (
            v2.get("status") == "GREEN"
            and v2.get("classification")
            == "GUARDED_REAL_D9_D6_CONTINUATION_RECOVERY_GREEN"
        ),
        "D9_D6_V2_exact_mutation_budget": (
            (
                v2.get("mutation_budget")
                or {}
            ).get("put_count")
            == 1
            and (
                v2.get("mutation_budget")
                or {}
            ).get("post_count")
            == 2
        ),
        "D9_D6_V2_final_state_exact_hash": (
            v2.get("c4f_state_sha256_final")
            == EXPECTED_FINAL_STATE_SHA256
        ),
        "D9_D6_V2_production_exact_hash": (
            v2.get("production_sha256_final")
            == EXPECTED_PRODUCTION_SHA256
        ),
        "D9_D6_V2_stage4_exact_hash": (
            v2.get("stage4_sums_sha256_final")
            == EXPECTED_STAGE4_SHA256
        ),
        "D9_D6_V2_continuation_backup_exact_original": (
            v2.get("continuation_backup_sha256_final")
            == EXPECTED_ORIGINAL_STATE_SHA256
        ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D9-D7-V3 — INDEPENDENT REAL GET-ONLY FINAL RECOVERY SEAL"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime(
        "%Y%m%dT%H%M%S.%fZ"
    )

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D9-D7-V3",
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
                "D9-D7-V3 IS GET-ONLY; non-GET request blocked"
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
        D9_EVIDENCE,
        D9_JOURNAL,
        D9_D4_V2_EVIDENCE,
        D9_D5_EVIDENCE,
        D9_D6_HARNESS,
        D9_D6_EVIDENCE,
        D9_D6_JOURNAL,
        D9_D6_D1_HARNESS,
        D9_D6_D1_EVIDENCE,
        D9_D6_V2_HARNESS,
        D9_D6_V2_EVIDENCE,
        D9_D6_V2_JOURNAL,
        D9_D7_V1_HARNESS,
        D9_D7_V1_EVIDENCE,
        D9_D7_D1_HARNESS,
        D9_D7_D1_EVIDENCE,
        D9_D7_V2_HARNESS,
        D9_D7_V2_EVIDENCE,
    ]

    protected_before = {
        str(path): path.read_bytes()
        for path in protected_paths
    }

    try:
        print()
        print(
            "1. FROZEN FINAL RECOVERY CHAIN"
        )
        print("-" * 120)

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
                "Frozen final recovery chain changed"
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
                "D9-D6-V2 semantic final-green gate failed"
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
                "Certified PublicationControlPlane method changed"
            )

        evidence["frozen_hashes"] = frozen
        evidence["semantic_gate"] = gates
        evidence["control_plane_method_sha256"] = cp_hash
        evidence["checks"][
            "frozen_final_recovery_chain_green"
        ] = True

        print()
        print(
            "2. FINAL REAL CHECKPOINT ANATOMY"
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

        final_state = load_json(
            C4F_STATE
        )
        operations = (
            final_state.get("operations")
            or {}
        )

        if len(operations) != 4:
            raise RuntimeError(
                "Final checkpoint does not have exactly 4 operations"
            )

        structural_key_by_page_id = {
            str(row.get("page_id")): key
            for key, row in operations.items()
            if str(row.get("page_id"))
            in {
                REGULATION_PAGE_ID,
                CHAPTER_PAGE_ID,
            }
        }

        if set(
            structural_key_by_page_id
        ) != {
            REGULATION_PAGE_ID,
            CHAPTER_PAGE_ID,
        }:
            raise RuntimeError(
                "Could not identify exact structural page operations"
            )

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

        if not ARTICLE_KEYS.issubset(
            set(operations)
        ):
            raise RuntimeError(
                "Final checkpoint missing expected Article operation keys"
            )

        desired_title_by_key = {
            key: visible_title_fn(
                str(
                    (
                        row.get("recovery_history")
                        or [{}]
                    )[-1]
                    .get("previous", {})
                    .get(
                        "title",
                        row.get("title")
                        or "",
                    )
                ),
                REG_ID,
            )
            for key, row in operations.items()
        }

        # The final manifest already stores the current desired visible titles.
        # As an independent consistency check, recompute current visible titles
        # from the historical pre-recovery title snapshot in recovery_history.
        title_checks = {
            key: (
                str(row.get("title") or "")
                == desired_title_by_key[key]
            )
            for key, row in operations.items()
        }

        article_page_ids = {
            str(
                operations[key].get("page_id")
            )
            for key in ARTICLE_KEYS
        }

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
            "regulation_page_id_exact":
                str(
                    operations[
                        regulation_key
                    ].get("page_id")
                )
                == REGULATION_PAGE_ID,
            "chapter_page_id_exact":
                str(
                    operations[
                        chapter_key
                    ].get("page_id")
                )
                == CHAPTER_PAGE_ID,
            "two_article_ids_distinct":
                len(article_page_ids) == 2,
            "article_ids_exact_observed_final":
                article_page_ids
                == EXPECTED_ARTICLE_PAGE_IDS,
            "four_page_ids_distinct":
                len(
                    {
                        str(
                            row.get("page_id")
                        )
                        for row in operations.values()
                    }
                )
                == 4,
            "all_titles_recomputed_current_exact":
                all(
                    title_checks.values()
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
                    for row in operations.values()
                ),
            "final_state_sha_exact":
                digest(C4F_STATE)
                == EXPECTED_FINAL_STATE_SHA256,
        }

        for name, passed in checkpoint_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            checkpoint_checks.values()
        ):
            raise RuntimeError(
                "Final real checkpoint anatomy is not exact"
            )

        expected_page_by_key = {
            key: str(row.get("page_id"))
            for key, row in operations.items()
        }

        expected_parent_by_key = {}
        for key in operations:
            if key == regulation_key:
                expected_parent_by_key[key] = (
                    ROOT_PAGE_ID
                )
            elif key == chapter_key:
                expected_parent_by_key[key] = (
                    REGULATION_PAGE_ID
                )
            elif key in ARTICLE_KEYS:
                expected_parent_by_key[key] = (
                    CHAPTER_PAGE_ID
                )
            else:
                raise RuntimeError(
                    "Unexpected operation key"
                )

        expected_version_by_key = {
            regulation_key: 2,
            chapter_key: 2,
        }
        for key in ARTICLE_KEYS:
            expected_version_by_key[key] = 1

        evidence["final_checkpoint"] = {
            "checks": checkpoint_checks,
            "page_id_by_operation_key":
                expected_page_by_key,
            "desired_title_by_operation_key":
                desired_title_by_key,
            "expected_parent_by_operation_key":
                expected_parent_by_key,
            "expected_version_by_operation_key":
                expected_version_by_key,
        }
        evidence["checks"][
            "final_checkpoint_anatomy_green"
        ] = True

        print()
        print(
            "3. LOCALLY RECONSTRUCT CURRENT EXPECTED ARTICLE BODIES"
        )
        print("-" * 120)

        reconstruction_state = copy.deepcopy(
            final_state
        )

        for key in ARTICLE_KEYS:
            row = reconstruction_state[
                "operations"
            ][key]
            row["status"] = "FAILED"
            row["attempts"] = 0
            row["page_id"] = None
            row["action"] = None
            row["last_http_status"] = None
            row["last_error"] = (
                "D9_D7_LOCAL_BODY_RECONSTRUCTION_ONLY"
            )

        recorder = RecordingDelegate()
        bypass = BypassSentinel()

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4f_d9_d7_body_"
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

        expected_body_by_title = {
            row["title"]: row
            for row in recorder.calls
        }

        reconstruction_checks = {
            "exact_two_delegate_calls":
                len(recorder.calls) == 2,
            "titles_exact_articles":
                set(
                    expected_body_by_title
                )
                == EXPECTED_ARTICLE_TITLES,
            "parents_both_chapter":
                all(
                    row["parent_id"]
                    == CHAPTER_PAGE_ID
                    for row in recorder.calls
                ),
            "bodies_nonempty":
                all(
                    bool(row["body"])
                    for row in recorder.calls
                ),
            "bypass_zero":
                bypass.calls == [],
            "result_semantics_all_four":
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
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            reconstruction_checks.values()
        ):
            raise RuntimeError(
                "Could not independently reconstruct exact Article bodies"
            )

        evidence["article_body_reconstruction"] = {
            "checks": reconstruction_checks,
            "expected_body_sha256_by_title": {
                title: row["body_sha256"]
                for title, row in (
                    expected_body_by_title.items()
                )
            },
        }
        evidence["checks"][
            "article_body_reconstruction_green"
        ] = True

        print()
        print(
            "4. ENVIRONMENT / AUTHENTICATION"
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
            "5. INDEPENDENT REAL GET READBACK — 4 PAGES"
        )
        print("-" * 120)

        real_readback = {}
        readback_green = True

        for key, row in operations.items():
            page_id = expected_page_by_key[key]
            expected_title = desired_title_by_key[key]
            expected_parent = expected_parent_by_key[key]
            expected_version = expected_version_by_key[key]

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
                "version_exact":
                    (
                        page is not None
                        and page["version"]
                        == expected_version
                    ),
            }

            remote_body_sha = None
            expected_body_sha = None

            expected_body_raw_sha = None
            remote_body_raw_sha = None
            expected_structural_sha = None
            remote_structural_sha = None
            expected_structural_token_count = None
            remote_structural_token_count = None

            if key in ARTICLE_KEYS:
                expected_body = (
                    expected_body_by_title[
                        expected_title
                    ]["body"]
                )

                remote_storage = (
                    None
                    if page is None
                    else page.get(
                        "storage_value"
                    )
                )

                expected_body_raw_sha = text_digest(
                    expected_body
                )
                remote_body_raw_sha = (
                    None
                    if not isinstance(
                        remote_storage,
                        str,
                    )
                    else text_digest(
                        remote_storage
                    )
                )

                expected_tokens = strict_storage_tokens(
                    expected_body
                )
                remote_tokens = (
                    None
                    if not isinstance(
                        remote_storage,
                        str,
                    )
                    else strict_storage_tokens(
                        remote_storage
                    )
                )

                expected_structural_token_count = len(
                    expected_tokens
                )
                remote_structural_token_count = (
                    None
                    if remote_tokens is None
                    else len(remote_tokens)
                )

                expected_structural_sha = text_digest(
                    repr(expected_tokens)
                )
                remote_structural_sha = (
                    None
                    if remote_tokens is None
                    else text_digest(
                        repr(remote_tokens)
                    )
                )

                checks[
                    "article_storage_body_present"
                ] = (
                    isinstance(
                        remote_storage,
                        str,
                    )
                    and bool(remote_storage)
                )
                checks[
                    "article_storage_strict_structural_current_production_exact"
                ] = (
                    remote_tokens is not None
                    and remote_tokens
                    == expected_tokens
                )
                checks[
                    "article_storage_strict_structural_sha_exact"
                ] = (
                    remote_structural_sha
                    == expected_structural_sha
                )

            row_green = all(
                checks.values()
            )
            readback_green = (
                readback_green
                and row_green
            )

            real_readback[key] = {
                "page_id": page_id,
                "expected_title": expected_title,
                "expected_parent_id":
                    expected_parent,
                "expected_version":
                    expected_version,
                "remote": page,
                "expected_body_raw_sha256":
                    expected_body_raw_sha,
                "remote_body_raw_sha256":
                    remote_body_raw_sha,
                "expected_structural_token_sha256":
                    expected_structural_sha,
                "remote_structural_token_sha256":
                    remote_structural_sha,
                "expected_structural_token_count":
                    expected_structural_token_count,
                "remote_structural_token_count":
                    remote_structural_token_count,
                "checks": checks,
            }

            print(
                page_id,
                "PASS"
                if row_green
                else "FAIL",
            )
            for name, passed in checks.items():
                print(
                    "  "
                    + name
                    + ":",
                    "PASS"
                    if passed
                    else "FAIL",
                )

        if not readback_green:
            raise RuntimeError(
                "Independent four-page real readback failed"
            )

        evidence["real_page_readback"] = (
            real_readback
        )
        evidence["checks"][
            "four_page_real_readback_green"
        ] = True
        evidence["checks"][
            "two_article_bodies_strict_structural_current_production_green"
        ] = True

        print()
        print(
            "6. SPACE-WIDE EXACT FOUR-TITLE BIJECTION"
        )
        print("-" * 120)

        title_bijection = {}
        bijection_green = True

        for key, expected_title in (
            desired_title_by_key.items()
        ):
            search = title_exact_search(
                session,
                env["url"],
                expected_title,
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

            bijection_green = (
                bijection_green
                and passed
            )

            title_bijection[key] = {
                "title": expected_title,
                "expected_page_id":
                    expected_id,
                "search": search,
                "pass": passed,
            }

            print(
                expected_id,
                "PASS"
                if passed
                else "FAIL",
            )

        if not bijection_green:
            raise RuntimeError(
                "Space-wide four-title bijection failed"
            )

        evidence["title_bijection"] = (
            title_bijection
        )
        evidence["checks"][
            "space_wide_four_title_bijection_green"
        ] = True

        print()
        print(
            "7. TEMP FINAL CHECKPOINT RESTART — ZERO REPLAY"
        )
        print("-" * 120)

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4f_d9_d7_restart_"
        ) as td:
            temp_state = Path(td) / "state.json"
            temp_state.write_bytes(
                C4F_STATE.read_bytes()
            )

            before = temp_state.read_bytes()

            delegate = MustNotDelegate()
            bypass = BypassSentinel()

            cp = control_cls(
                client=delegate,
                state_path=temp_state,
                max_pages=0,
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

            after = temp_state.read_bytes()

        restart_checks = {
            "result_exact_four_created_semantics":
                result
                == {
                    "created": 4,
                    "updated": 0,
                    "failed": 0,
                },
            "delegate_zero":
                delegate.calls == [],
            "bypass_zero":
                bypass.calls == [],
            "temp_state_byte_identical":
                before == after,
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
                "Independent final-state restart is not idempotent"
            )

        evidence["restart"] = {
            "result": result,
            "checks": restart_checks,
        }
        evidence["checks"][
            "independent_final_restart_zero_replay_green"
        ] = True

        print()
        print(
            "8. IMMUTABILITY / GET-ONLY FINAL SEAL"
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
            "d9_d7_v1_harness_byte_identical":
                D9_D7_V1_HARNESS.read_bytes()
                == protected_before[
                    str(D9_D7_V1_HARNESS)
                ],
            "d9_d7_v1_evidence_byte_identical":
                D9_D7_V1_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_D7_V1_EVIDENCE)
                ],
            "d9_d7_d1_harness_byte_identical":
                D9_D7_D1_HARNESS.read_bytes()
                == protected_before[
                    str(D9_D7_D1_HARNESS)
                ],
            "d9_d7_d1_evidence_byte_identical":
                D9_D7_D1_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_D7_D1_EVIDENCE)
                ],
            "d9_d7_v2_harness_byte_identical":
                D9_D7_V2_HARNESS.read_bytes()
                == protected_before[
                    str(D9_D7_V2_HARNESS)
                ],
            "d9_d7_v2_evidence_byte_identical":
                D9_D7_V2_EVIDENCE.read_bytes()
                == protected_before[
                    str(D9_D7_V2_EVIDENCE)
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
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            final_checks.values()
        ):
            raise RuntimeError(
                "Independent final immutability/GET-only seal failed"
            )

        evidence["immutability"] = (
            final_checks
        )
        evidence["checks"][
            "immutability_and_getonly_final_seal_green"
        ] = True

        if not all(
            value is True
            for value in evidence[
                "checks"
            ].values()
        ):
            raise RuntimeError(
                "At least one D9-D7 final evidence check is not GREEN"
            )

        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "INDEPENDENT_REAL_C4F_RECOVERY_FINAL_SEAL_GREEN_V3"
        )
        evidence["decision"] = (
            "The real bounded C4F recovery is independently sealed. The final "
            "checkpoint has exactly four SUCCESS operations and four distinct "
            "real page IDs; regulation, chapter, Article 69a and Article 69-a "
            "have the exact current production titles, expected hierarchy and "
            "expected versions; both Article storage bodies match the bodies "
            "independently reconstructed from current production under the "
            "strict structural canonical oracle proven by D9-D7-D1 (with no "
            "non-whitespace text or attribute-value weakening); each "
            "title bijects to exactly one page in the target space; a temp-copy "
            "restart with max_pages=0 replays nothing; and this seal performed "
            "GET requests only."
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
            "INDEPENDENT_REAL_C4F_RECOVERY_FINAL_SEAL_V3_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D9-D7-V3 RED:",
            evidence["error"],
        )
        print(
            "No write is authorized. Preserve the completed recovery and all "
            "evidence exactly; diagnose with a distinct harness."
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
                + "_independent_real_c4f_recovery_final_seal_v3.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite D9-D7-V3 evidence"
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
