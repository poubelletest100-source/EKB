"""
P1-07C5 — FULL CONFLUENCE ROLLOUT PREFLIGHT (GET-ONLY, FAST-TRACK)

Goal
----
Prepare the complete 256-document / 5,910-operation Stage4 corpus for the
full real Confluence rollout without performing any write.

Fast-track design
-----------------
- Reconstruct ALL 5,910 planned page operations locally by invoking the
  CURRENT real publish_regulation() with a recording control plane.
- Inventory the target Confluence space ONCE with cursor pagination.
- Build exact-title and NFC+casefold indexes locally.
- Do NOT issue one title-search GET per planned page.
- Reuse the 4 already-certified real C4F pages only if they still match the
  current local plan and strict structural storage-body oracle.
- Produce deterministic artifacts for P1-07C6:
    full_rollout_manifest.jsonl
    full_rollout_batches.json
    certified_c4f_seed_state.json
    space_inventory.jsonl
    full_rollout_preflight.json

Expected nominal classification
-------------------------------
    FULL_CONFLUENCE_ROLLOUT_PREFLIGHT_GREEN

Expected nominal counts
-----------------------
    Stage4 documents:           256
    planned page operations:   5910
    ADOPT_CERTIFIED_C4F:          4
    CREATE:                    5906
    blockers:                     0

Important hierarchy note
------------------------
The 4 certified C4F pages live under the historical bounded pilot container
page 2981890, itself under the real EKB root page 65825. The full rollout
preflight explicitly adopts this already-certified AIFMD subtree rather than
replaying or moving those pages. Every other top-level regulation is planned
under root page 65825.

Safety
------
- HTTP method guard permits GET only.
- Production, Stage4 and the final C4F checkpoint remain byte-identical.
- No Confluence state is mutated.
- The API token is never written to evidence.
- Existing historical RED/GREEN evidence remains immutable.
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
import re
import sys
from typing import Any
import unicodedata
from urllib.parse import urljoin, urlparse


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"

STAGE4_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "stage4_worktree"
)
STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

C4F_FINAL_STATE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json"
)

D9_D7_V3_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d7_v3_independent_real_getonly_final_recovery_seal.py"
)
D9_D7_V3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d7_v3"
    / "runs"
    / "20260817T170847.793945Z_independent_real_c4f_recovery_final_seal_v3.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c5"
)

EVIDENCE_PATH = (
    OUTPUT_DIR
    / "full_rollout_preflight.json"
)
MANIFEST_PATH = (
    OUTPUT_DIR
    / "full_rollout_manifest.jsonl"
)
BATCHES_PATH = (
    OUTPUT_DIR
    / "full_rollout_batches.json"
)
INVENTORY_PATH = (
    OUTPUT_DIR
    / "space_inventory.jsonl"
)
CERTIFIED_SEED_PATH = (
    OUTPUT_DIR
    / "certified_c4f_seed_state.json"
)


EXPECTED_PRODUCTION_SHA256 = (
    "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821"
)
EXPECTED_STAGE4_SHA256 = (
    "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0"
)
EXPECTED_FINAL_C4F_STATE_SHA256 = (
    "ec1b58ea653449f4f530b630e61891573bf536239b4d026757ed53395e2415f3"
)
EXPECTED_D9_D7_V3_HARNESS_SHA256 = (
    "e1c4c16f4a3deb4efee0ed7c5a470971b8d3564aea2ec16c86bd6e8e090adaa4"
)
EXPECTED_D9_D7_V3_EVIDENCE_SHA256 = (
    "73e4d0173663ef60426cec5735c795ef10ac4eea7174db2e4f2bc81736d34249"
)
EXPECTED_CP_METHOD_SHA256 = (
    "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"
)

EXPECTED_DOCS = 256
EXPECTED_PAGE_OPERATIONS = 5910
EXPECTED_CERTIFIED_ADOPTS = 4
EXPECTED_CREATES = 5906

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"

ROOT_PAGE_ID = "65825"
ROOT_PAGE_TITLE = "ekb_space"

PILOT_CONTAINER_PAGE_ID = "2981890"
PILOT_CONTAINER_TITLE = "EKB_RPC_PILOT_AIFMD_069A"

AIFMD_REG_ID = "02011L0061-20260416"

CERTIFIED_C4F_PARENT_BY_PAGE_ID = {
    "3047427": PILOT_CONTAINER_PAGE_ID,
    "3080230": "3047427",
    "3440641": "3080230",
    "3375106": "3080230",
}

DEFAULT_INVENTORY_LIMIT = 100
DEFAULT_BATCH_TARGET = 500


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(str(value).encode("utf-8")).hexdigest()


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


def write_json_no_overwrite(
    path: Path,
    payload: Any,
) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite existing artifact: "
            + str(path.relative_to(ROOT))
        )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    path.write_bytes(
        canonical_json_bytes(payload)
    )


def write_jsonl_no_overwrite(
    path: Path,
    rows: list[dict[str, Any]],
) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite existing artifact: "
            + str(path.relative_to(ROOT))
        )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    content = "".join(
        json.dumps(
            row,
            ensure_ascii=False,
            sort_keys=True,
        )
        + "\n"
        for row in rows
    )
    path.write_text(
        content,
        encoding="utf-8",
        newline="",
    )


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


def origin_from_base_url(base_url: str) -> str:
    parsed = urlparse(str(base_url))
    return (
        parsed.scheme
        + "://"
        + parsed.netloc
    )


def collision_key(value: str) -> str:
    return unicodedata.normalize(
        "NFC",
        str(value),
    ).casefold()


def normalize_newlines_nfc(value: str) -> str:
    return unicodedata.normalize(
        "NFC",
        str(value)
        .replace("\r\n", "\n")
        .replace("\r", "\n"),
    )


def normalize_charrefs(value: str) -> str:
    return unescape(
        normalize_newlines_nfc(value)
    )


class StorageTokenizer(HTMLParser):
    """
    Strict structural storage oracle certified by P1-07C4F-D9-D7-D1/V3.

    Neutralizes representation only:
    - <br/> vs <br />
    - tag-name case through HTMLParser normalization
    - attribute order
    - character references
    - NFC/newline differences
    - whitespace-only data nodes between tags

    Does NOT collapse non-whitespace text and does NOT weaken attribute values.
    """

    def __init__(self):
        super().__init__(
            convert_charrefs=True
        )
        self.tokens: list[Any] = []

    def _attr_value(
        self,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None
        return normalize_charrefs(
            value
        )

    def handle_starttag(
        self,
        tag,
        attrs,
    ):
        normalized_attrs = tuple(
            sorted(
                (
                    str(name).lower(),
                    self._attr_value(value),
                )
                for name, value
                in attrs
            )
        )
        self.tokens.append(
            (
                "START",
                str(tag).lower(),
                normalized_attrs,
            )
        )

    def handle_startendtag(
        self,
        tag,
        attrs,
    ):
        normalized_attrs = tuple(
            sorted(
                (
                    str(name).lower(),
                    self._attr_value(value),
                )
                for name, value
                in attrs
            )
        )
        self.tokens.append(
            (
                "EMPTY",
                str(tag).lower(),
                normalized_attrs,
            )
        )

    def handle_endtag(
        self,
        tag,
    ):
        self.tokens.append(
            (
                "END",
                str(tag).lower(),
            )
        )

    def handle_data(
        self,
        data,
    ):
        value = normalize_newlines_nfc(
            data
        )

        if value.strip() == "":
            return

        self.tokens.append(
            (
                "DATA",
                value,
            )
        )

    def handle_entityref(
        self,
        name,
    ):
        self.handle_data(
            unescape(
                "&"
                + str(name)
                + ";"
            )
        )

    def handle_charref(
        self,
        name,
    ):
        self.handle_data(
            unescape(
                "&#"
                + str(name)
                + ";"
            )
        )

    def handle_comment(
        self,
        data,
    ):
        self.tokens.append(
            (
                "COMMENT",
                normalize_newlines_nfc(
                    data
                ),
            )
        )

    def handle_decl(
        self,
        decl,
    ):
        self.tokens.append(
            (
                "DECL",
                normalize_newlines_nfc(
                    decl
                ),
            )
        )

    def unknown_decl(
        self,
        data,
    ):
        self.tokens.append(
            (
                "UNKNOWN_DECL",
                normalize_newlines_nfc(
                    data
                ),
            )
        )


def strict_storage_tokens(
    value: str,
) -> list[Any]:
    parser = StorageTokenizer()
    parser.feed(
        str(value)
    )
    parser.close()
    return parser.tokens


def module_cp_method_hash(
    source: str,
) -> str:
    tree = ast.parse(
        source
    )

    classes = {
        node.name:
            node
        for node
        in tree.body
        if isinstance(
            node,
            ast.ClassDef,
        )
    }

    cls = classes.get(
        "PublicationControlPlane"
    )
    if cls is None:
        raise RuntimeError(
            "PublicationControlPlane missing"
        )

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
            and node.name
            == "create_or_update_page"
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

    return text_digest(
        segment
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
                "args":
                    [
                        repr(value)
                        for value
                        in args
                    ],
                "kwargs":
                    {
                        str(key):
                            repr(value)
                        for key, value
                        in kwargs.items()
                    },
            }
        )

        raise AssertionError(
            "publish_regulation bypassed supplied planning control plane"
        )


class PlanningControlPlane:
    def __init__(
        self,
        reg_id: str,
        rows: list[dict[str, Any]],
    ):
        self.reg_id = str(
            reg_id
        )
        self.rows = rows
        self.calls = []
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1

        body_text = str(
            body
        )

        synthetic_page_id = (
            "C5:"
            + self.reg_id
            + ":"
            + str(
                self.counter
            )
        )

        row = {
            "reg_id":
                self.reg_id,
            "call_index":
                self.counter,
            "operation_key":
                str(
                    operation_key
                ),
            "composite_operation_key":
                (
                    self.reg_id
                    + "::"
                    + str(
                        operation_key
                    )
                ),
            "title":
                str(
                    title
                ),
            "title_length":
                len(
                    str(
                        title
                    )
                ),
            "body":
                body_text,
            "body_length":
                len(
                    body_text
                ),
            "body_sha256":
                text_digest(
                    body_text
                ),
            "body_nonempty":
                bool(
                    body_text
                ),
            "parent_id_raw":
                str(
                    parent_id
                ),
            "synthetic_page_id":
                synthetic_page_id,
        }

        self.calls.append(
            row
        )
        self.rows.append(
            row
        )

        return (
            synthetic_page_id,
            "created",
        )


def finalize_document_parent_refs(
    document_rows: list[dict[str, Any]],
) -> None:
    by_synthetic_id = {
        row[
            "synthetic_page_id"
        ]:
            row
        for row
        in document_rows
    }

    for row in document_rows:
        parent_raw = row[
            "parent_id_raw"
        ]

        if parent_raw == ROOT_PAGE_ID:
            row[
                "parent_ref_type"
            ] = "ROOT"
            row[
                "parent_operation_key"
            ] = None
            row[
                "planned_parent_page_id"
            ] = ROOT_PAGE_ID

        elif parent_raw in by_synthetic_id:
            parent_row = by_synthetic_id[
                parent_raw
            ]
            row[
                "parent_ref_type"
            ] = "OPERATION"
            row[
                "parent_operation_key"
            ] = parent_row[
                "operation_key"
            ]
            row[
                "planned_parent_page_id"
            ] = None

        else:
            raise RuntimeError(
                "Unresolved synthetic planning parent "
                + repr(
                    parent_raw
                )
                + " for "
                + row[
                    "composite_operation_key"
                ]
            )


def grouped_duplicate_count(
    rows: list[dict[str, Any]],
    *,
    field: str,
    casefold: bool = False,
) -> tuple[
    int,
    list[dict[str, Any]],
]:
    groups: dict[
        str,
        list[dict[str, Any]],
    ] = defaultdict(
        list
    )

    for row in rows:
        value = str(
            row[
                field
            ]
        )
        key = (
            collision_key(
                value
            )
            if casefold
            else value
        )
        groups[
            key
        ].append(
            row
        )

    collisions = []

    for key, members in groups.items():
        if len(
            members
        ) <= 1:
            continue

        collisions.append(
            {
                "key":
                    key,
                "count":
                    len(
                        members
                    ),
                "members":
                    [
                        {
                            "reg_id":
                                member[
                                    "reg_id"
                                ],
                            "call_index":
                                member[
                                    "call_index"
                                ],
                            "operation_key":
                                member[
                                    "operation_key"
                                ],
                            "title":
                                member[
                                    "title"
                                ],
                        }
                        for member
                        in members
                    ],
            }
        )

    return (
        len(
            collisions
        ),
        collisions,
    )


def safe_json(
    response,
) -> Any:
    try:
        return response.json()
    except Exception:
        return None


def get_json(
    session,
    url: str,
    *,
    params=None,
) -> dict[str, Any]:
    response = session.get(
        url,
        params=params,
        timeout=30,
    )

    payload = safe_json(
        response
    )

    return {
        "status_code":
            response.status_code,
        "url":
            str(
                response.url
            ),
        "json":
            payload,
        "text_prefix":
            (
                None
                if payload is not None
                else response.text[
                    :500
                ]
            ),
    }


def page_summary(
    payload: Any,
) -> dict[str, Any] | None:
    if not isinstance(
        payload,
        dict,
    ):
        return None

    body = (
        payload.get(
            "body"
        )
        or {}
    )
    storage = (
        body.get(
            "storage"
        )
        or {}
    )
    version = (
        payload.get(
            "version"
        )
        or {}
    )

    return {
        "id":
            str(
                payload.get(
                    "id"
                )
                or ""
            ),
        "status":
            str(
                payload.get(
                    "status"
                )
                or ""
            ),
        "title":
            str(
                payload.get(
                    "title"
                )
                or ""
            ),
        "space_id":
            str(
                payload.get(
                    "spaceId"
                )
                or ""
            ),
        "parent_id":
            (
                None
                if payload.get(
                    "parentId"
                )
                is None
                else str(
                    payload.get(
                        "parentId"
                    )
                )
            ),
        "version":
            version.get(
                "number"
            ),
        "storage_value":
            (
                None
                if not isinstance(
                    storage,
                    dict,
                )
                else storage.get(
                    "value"
                )
            ),
    }


def inventory_space_pages(
    session,
    base_url: str,
    space_id: str,
    limit: int,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    origin = origin_from_base_url(
        base_url
    )

    next_url = (
        base_url
        + "/api/v2/spaces/"
        + str(
            space_id
        )
        + "/pages"
    )
    next_params = {
        "status":
            "current",
        "limit":
            int(
                limit
            ),
    }

    pages: list[
        dict[str, Any]
    ] = []
    requests_log = []
    seen_next = set()

    while next_url:
        marker = (
            str(
                next_url
            ),
            json.dumps(
                next_params,
                sort_keys=True,
            )
            if next_params
            else "",
        )

        if marker in seen_next:
            raise RuntimeError(
                "Pagination loop detected for Confluence space inventory"
            )

        seen_next.add(
            marker
        )

        response = get_json(
            session,
            next_url,
            params=next_params,
        )

        requests_log.append(
            {
                "status_code":
                    response[
                        "status_code"
                    ],
                "url":
                    clean_url(
                        response[
                            "url"
                        ]
                    ),
            }
        )

        if (
            response[
                "status_code"
            ]
            != 200
        ):
            raise RuntimeError(
                "Confluence space inventory HTTP "
                + str(
                    response[
                        "status_code"
                    ]
                )
                + ": "
                + str(
                    response.get(
                        "text_prefix"
                    )
                )
            )

        payload = (
            response.get(
                "json"
            )
            or {}
        )

        results = (
            payload.get(
                "results"
            )
            or []
        )

        for item in results:
            if not isinstance(
                item,
                dict,
            ):
                continue

            pages.append(
                {
                    "id":
                        str(
                            item.get(
                                "id"
                            )
                            or ""
                        ),
                    "status":
                        str(
                            item.get(
                                "status"
                            )
                            or ""
                        ),
                    "title":
                        str(
                            item.get(
                                "title"
                            )
                            or ""
                        ),
                    "space_id":
                        str(
                            item.get(
                                "spaceId"
                            )
                            or ""
                        ),
                    "parent_id":
                        (
                            None
                            if item.get(
                                "parentId"
                            )
                            is None
                            else str(
                                item.get(
                                    "parentId"
                                )
                            )
                        ),
                    "version":
                        (
                            (
                                item.get(
                                    "version"
                                )
                                or {}
                            ).get(
                                "number"
                            )
                        ),
                }
            )

        next_value = (
            (
                payload.get(
                    "_links"
                )
                or {}
            ).get(
                "next"
            )
        )

        if not next_value:
            next_url = None
            next_params = None
            continue

        next_value = str(
            next_value
        )

        if next_value.startswith(
            "http://"
        ) or next_value.startswith(
            "https://"
        ):
            next_url = next_value
        else:
            next_url = urljoin(
                origin,
                next_value,
            )

        next_params = None

    return (
        pages,
        requests_log,
    )


def build_batch_plan(
    document_rows: dict[
        str,
        list[dict[str, Any]],
    ],
    batch_target: int,
) -> list[dict[str, Any]]:
    batches = []
    current_docs = []
    current_create = 0
    current_adopt = 0
    current_ops = 0

    def flush():
        nonlocal current_docs
        nonlocal current_create
        nonlocal current_adopt
        nonlocal current_ops

        if not current_docs:
            return

        batches.append(
            {
                "batch_index":
                    len(
                        batches
                    )
                    + 1,
                "reg_ids":
                    list(
                        current_docs
                    ),
                "document_count":
                    len(
                        current_docs
                    ),
                "planned_operations":
                    current_ops,
                "create_operations":
                    current_create,
                "adopt_operations":
                    current_adopt,
            }
        )

        current_docs = []
        current_create = 0
        current_adopt = 0
        current_ops = 0

    for reg_id in sorted(
        document_rows
    ):
        rows = document_rows[
            reg_id
        ]

        create_count = sum(
            1
            for row in rows
            if row[
                "rollout_action"
            ]
            == "CREATE"
        )
        adopt_count = sum(
            1
            for row in rows
            if row[
                "rollout_action"
            ]
            == "ADOPT_CERTIFIED_C4F"
        )

        if (
            current_docs
            and current_create
            + create_count
            > batch_target
        ):
            flush()

        current_docs.append(
            reg_id
        )
        current_create += (
            create_count
        )
        current_adopt += (
            adopt_count
        )
        current_ops += len(
            rows
        )

    flush()

    return batches


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C5 — FULL CONFLUENCE ROLLOUT PREFLIGHT (GET-ONLY FAST-TRACK)"
    )
    print("=" * 120)

    if OUTPUT_DIR.exists():
        raise RuntimeError(
            "P1-07C5 output directory already exists; refusing single-use rerun"
        )

    evidence: dict[
        str,
        Any,
    ] = {
        "phase":
            "P1-07C5",
        "status":
            "RUNNING",
        "classification":
            None,
        "rollout_ready":
            False,
        "started_at_utc":
            datetime.now(
                timezone.utc
            ).isoformat(),
        "checks":
            {},
        "network_requests":
            [],
        "network_write_attempts":
            [],
        "error":
            None,
        "secrets": {
            "api_token_recorded":
                False,
            "authorization_header_recorded":
                False,
        },
    }

    import requests

    original_request = (
        requests.sessions.Session.request
    )
    network_requests = []
    write_attempts = []

    def guarded_request(
        session,
        method,
        url,
        *args,
        **kwargs,
    ):
        method_upper = str(
            method
        ).upper()

        row = {
            "method":
                method_upper,
            "url":
                clean_url(
                    url
                ),
        }
        network_requests.append(
            row
        )

        if method_upper != "GET":
            write_attempts.append(
                row
            )
            raise AssertionError(
                "P1-07C5 IS GET-ONLY; non-GET request blocked"
            )

        return original_request(
            session,
            method,
            url,
            *args,
            **kwargs,
        )

    requests.sessions.Session.request = (
        guarded_request
    )

    protected_paths = [
        PRODUCTION,
        STAGE4_SUMS,
        C4F_FINAL_STATE,
        D9_D7_V3_HARNESS,
        D9_D7_V3_EVIDENCE,
    ]

    protected_before = {
        str(
            path
        ):
            path.read_bytes()
        for path
        in protected_paths
    }

    try:
        print()
        print(
            "1. FROZEN CERTIFIED CHAIN"
        )
        print("-" * 120)

        expected_hashes = {
            str(
                PRODUCTION.relative_to(
                    ROOT
                )
            ).replace(
                "\\",
                "/",
            ):
                EXPECTED_PRODUCTION_SHA256,
            str(
                STAGE4_SUMS.relative_to(
                    ROOT
                )
            ).replace(
                "\\",
                "/",
            ):
                EXPECTED_STAGE4_SHA256,
            str(
                C4F_FINAL_STATE.relative_to(
                    ROOT
                )
            ).replace(
                "\\",
                "/",
            ):
                EXPECTED_FINAL_C4F_STATE_SHA256,
            str(
                D9_D7_V3_HARNESS.relative_to(
                    ROOT
                )
            ).replace(
                "\\",
                "/",
            ):
                EXPECTED_D9_D7_V3_HARNESS_SHA256,
            str(
                D9_D7_V3_EVIDENCE.relative_to(
                    ROOT
                )
            ).replace(
                "\\",
                "/",
            ):
                EXPECTED_D9_D7_V3_EVIDENCE_SHA256,
        }

        frozen = {}
        frozen_green = True

        for relative, expected in (
            expected_hashes.items()
        ):
            path = ROOT / relative
            actual = (
                digest(
                    path
                )
                if path.is_file()
                else None
            )
            passed = (
                actual
                == expected
            )

            frozen[
                relative
            ] = {
                "expected":
                    expected,
                "actual":
                    actual,
                "pass":
                    passed,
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
                "Frozen certified chain changed"
            )

        seal = load_json(
            D9_D7_V3_EVIDENCE
        )

        seal_green = (
            seal.get(
                "status"
            )
            == "GREEN"
            and seal.get(
                "classification"
            )
            == "INDEPENDENT_REAL_C4F_RECOVERY_FINAL_SEAL_GREEN_V3"
            and seal.get(
                "production_sha256_final"
            )
            == EXPECTED_PRODUCTION_SHA256
            and seal.get(
                "c4f_state_sha256_final"
            )
            == EXPECTED_FINAL_C4F_STATE_SHA256
            and seal.get(
                "stage4_sums_sha256_final"
            )
            == EXPECTED_STAGE4_SHA256
            and seal.get(
                "network_write_attempts"
            )
            == []
        )

        print(
            "D9-D7-V3 final seal:",
            "PASS"
            if seal_green
            else "FAIL",
        )

        if not seal_green:
            raise RuntimeError(
                "D9-D7-V3 final seal semantic gate failed"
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

        if (
            cp_hash
            != EXPECTED_CP_METHOD_SHA256
        ):
            raise RuntimeError(
                "Certified PublicationControlPlane method changed"
            )

        evidence[
            "frozen_hashes"
        ] = frozen
        evidence[
            "control_plane_method_sha256"
        ] = cp_hash
        evidence[
            "checks"
        ][
            "frozen_certified_chain_green"
        ] = True

        print()
        print(
            "2. SEALED STAGE4 DISCOVERY + FULL LOCAL PLAN"
        )
        print("-" * 120)

        chunked_files = sorted(
            STAGE4_ROOT.glob(
                "*/json/*_chunked.json"
            )
        )

        reg_ids = [
            path.parents[
                1
            ].name
            for path
            in chunked_files
        ]

        discovery_green = (
            len(
                chunked_files
            )
            == EXPECTED_DOCS
            and len(
                set(
                    reg_ids
                )
            )
            == EXPECTED_DOCS
        )

        print(
            "documents:",
            len(
                chunked_files
            ),
        )
        print(
            "unique reg_ids:",
            len(
                set(
                    reg_ids
                )
            ),
        )
        print(
            "discovery:",
            "PASS"
            if discovery_green
            else "FAIL",
        )

        if not discovery_green:
            raise RuntimeError(
                "Stage4 discovery differs from sealed 256-document corpus"
            )

        module = importlib.import_module(
            "modules.confluencer"
        )
        publish_regulation = getattr(
            module,
            "publish_regulation",
        )

        all_rows: list[
            dict[str, Any]
        ] = []
        document_results = []
        failures = []
        bypass_calls = []

        for index, path in enumerate(
            chunked_files,
            start=1,
        ):
            reg_id = path.parents[
                1
            ].name

            before_count = len(
                all_rows
            )

            cp = PlanningControlPlane(
                reg_id=reg_id,
                rows=all_rows,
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
                        "reg_id":
                            reg_id,
                        "path":
                            path.relative_to(
                                ROOT
                            ).as_posix(),
                        "error":
                            (
                                f"{type(exc).__name__}: {exc}"
                            ),
                    }
                )
                continue

            bypass_calls.extend(
                bypass.calls
            )

            document_rows = all_rows[
                before_count:
            ]
            finalize_document_parent_refs(
                document_rows
            )

            per_doc_keys = [
                row[
                    "operation_key"
                ]
                for row
                in document_rows
            ]

            per_doc_unique = (
                len(
                    per_doc_keys
                )
                == len(
                    set(
                        per_doc_keys
                    )
                )
            )

            document_results.append(
                {
                    "reg_id":
                        reg_id,
                    "path":
                        path.relative_to(
                            ROOT
                        ).as_posix(),
                    "result":
                        result,
                    "operation_count":
                        len(
                            document_rows
                        ),
                    "operation_keys_unique":
                        per_doc_unique,
                }
            )

            if not per_doc_unique:
                failures.append(
                    {
                        "reg_id":
                            reg_id,
                        "error":
                            "Duplicate operation_key inside document",
                    }
                )

            if (
                index % 25
                == 0
                or index
                == len(
                    chunked_files
                )
            ):
                print(
                    "planned "
                    + str(
                        index
                    )
                    + "/"
                    + str(
                        len(
                            chunked_files
                        )
                    )
                    + "; operations="
                    + str(
                        len(
                            all_rows
                        )
                    )
                )

        plan_checks = {
            "all_documents_planned":
                (
                    len(
                        document_results
                    )
                    == EXPECTED_DOCS
                    and failures
                    == []
                ),
            "exact_5910_operations":
                len(
                    all_rows
                )
                == EXPECTED_PAGE_OPERATIONS,
            "bypass_zero":
                bypass_calls
                == [],
            "all_bodies_nonempty":
                all(
                    row[
                        "body_nonempty"
                    ]
                    for row
                    in all_rows
                ),
            "all_titles_255_or_less":
                all(
                    row[
                        "title_length"
                    ]
                    <= 255
                    for row
                    in all_rows
                ),
            "max_title_exact_255":
                max(
                    row[
                        "title_length"
                    ]
                    for row
                    in all_rows
                )
                == 255,
            "all_composite_operation_keys_unique":
                (
                    len(
                        {
                            row[
                                "composite_operation_key"
                            ]
                            for row
                            in all_rows
                        }
                    )
                    == len(
                        all_rows
                    )
                ),
        }

        exact_collision_count, exact_collisions = (
            grouped_duplicate_count(
                all_rows,
                field="title",
                casefold=False,
            )
        )
        casefold_collision_count, casefold_collisions = (
            grouped_duplicate_count(
                all_rows,
                field="title",
                casefold=True,
            )
        )

        plan_checks[
            "zero_local_exact_title_collisions"
        ] = (
            exact_collision_count
            == 0
        )
        plan_checks[
            "zero_local_nfc_casefold_title_collisions"
        ] = (
            casefold_collision_count
            == 0
        )

        for name, passed in (
            plan_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            plan_checks.values()
        ):
            raise RuntimeError(
                "Full local 5,910-operation planning contract failed"
            )

        evidence[
            "stage4"
        ] = {
            "document_count":
                len(
                    chunked_files
                ),
            "unique_reg_id_count":
                len(
                    set(
                        reg_ids
                    )
                ),
            "planned_operations":
                len(
                    all_rows
                ),
            "document_results":
                document_results,
            "failures":
                failures,
            "exact_title_collision_count":
                exact_collision_count,
            "casefold_title_collision_count":
                casefold_collision_count,
            "exact_title_collisions":
                exact_collisions,
            "casefold_title_collisions":
                casefold_collisions,
            "max_title_length":
                max(
                    row[
                        "title_length"
                    ]
                    for row
                    in all_rows
                ),
        }
        evidence[
            "checks"
        ][
            "full_local_plan_green"
        ] = True

        print()
        print(
            "3. ENVIRONMENT + ROOT / PILOT READBACK"
        )
        print("-" * 120)

        env_url = (
            os.environ.get(
                "EKB_CONFLUENCE_URL",
                TARGET_URL,
            ).strip().rstrip(
                "/"
            )
            or TARGET_URL
        )
        env_space_key = (
            os.environ.get(
                "EKB_CONFLUENCE_SPACE_KEY",
                TARGET_SPACE_KEY,
            ).strip()
            or TARGET_SPACE_KEY
        )
        env_user = (
            os.environ.get(
                "EKB_CONFLUENCE_USER",
                TARGET_USER,
            ).strip()
            or TARGET_USER
        )
        token = os.environ.get(
            "EKB_CONFLUENCE_PASSWORD",
            "",
        )

        environment_checks = {
            "url_exact":
                env_url
                == TARGET_URL,
            "space_key_exact":
                env_space_key
                == TARGET_SPACE_KEY,
            "user_exact":
                env_user
                == TARGET_USER,
            "token_present":
                bool(
                    token
                ),
        }

        for name, passed in (
            environment_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            environment_checks.values()
        ):
            raise RuntimeError(
                "Confluence environment/token gate failed"
            )

        session = requests.Session()
        session.auth = (
            env_user,
            token,
        )
        session.headers.update(
            {
                "Accept":
                    "application/json",
            }
        )

        auth = get_json(
            session,
            env_url
            + "/rest/api/user/current",
        )

        print(
            "current user HTTP:",
            auth[
                "status_code"
            ],
        )

        if (
            auth[
                "status_code"
            ]
            != 200
        ):
            raise RuntimeError(
                "Confluence authentication is not GREEN"
            )

        root_response = get_json(
            session,
            env_url
            + "/api/v2/pages/"
            + ROOT_PAGE_ID,
        )
        root_page = page_summary(
            root_response.get(
                "json"
            )
        )

        pilot_response = get_json(
            session,
            env_url
            + "/api/v2/pages/"
            + PILOT_CONTAINER_PAGE_ID,
        )
        pilot_page = page_summary(
            pilot_response.get(
                "json"
            )
        )

        root_checks = {
            "root_http_200":
                root_response[
                    "status_code"
                ]
                == 200,
            "root_id_exact":
                (
                    root_page
                    is not None
                    and root_page[
                        "id"
                    ]
                    == ROOT_PAGE_ID
                ),
            "root_title_exact":
                (
                    root_page
                    is not None
                    and root_page[
                        "title"
                    ]
                    == ROOT_PAGE_TITLE
                ),
            "root_space_exact":
                (
                    root_page
                    is not None
                    and root_page[
                        "space_id"
                    ]
                    == TARGET_SPACE_ID
                ),
            "root_status_current":
                (
                    root_page
                    is not None
                    and root_page[
                        "status"
                    ]
                    == "current"
                ),
            "pilot_http_200":
                pilot_response[
                    "status_code"
                ]
                == 200,
            "pilot_id_exact":
                (
                    pilot_page
                    is not None
                    and pilot_page[
                        "id"
                    ]
                    == PILOT_CONTAINER_PAGE_ID
                ),
            "pilot_title_exact":
                (
                    pilot_page
                    is not None
                    and pilot_page[
                        "title"
                    ]
                    == PILOT_CONTAINER_TITLE
                ),
            "pilot_parent_is_root":
                (
                    pilot_page
                    is not None
                    and pilot_page[
                        "parent_id"
                    ]
                    == ROOT_PAGE_ID
                ),
            "pilot_space_exact":
                (
                    pilot_page
                    is not None
                    and pilot_page[
                        "space_id"
                    ]
                    == TARGET_SPACE_ID
                ),
            "pilot_status_current":
                (
                    pilot_page
                    is not None
                    and pilot_page[
                        "status"
                    ]
                    == "current"
                ),
        }

        for name, passed in (
            root_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            root_checks.values()
        ):
            raise RuntimeError(
                "Root/pilot container real hierarchy changed"
            )

        evidence[
            "environment"
        ] = {
            "url":
                env_url,
            "space_key":
                env_space_key,
            "space_id":
                TARGET_SPACE_ID,
            "user":
                env_user,
            "token_recorded":
                False,
        }
        evidence[
            "root_page"
        ] = root_page
        evidence[
            "pilot_container"
        ] = pilot_page
        evidence[
            "checks"
        ][
            "root_and_pilot_real_hierarchy_green"
        ] = True

        print()
        print(
            "4. SINGLE PAGINATED SPACE INVENTORY"
        )
        print("-" * 120)

        inventory_limit = int(
            os.environ.get(
                "EKB_CONFLUENCE_PREFLIGHT_INVENTORY_LIMIT",
                str(
                    DEFAULT_INVENTORY_LIMIT
                ),
            )
        )

        inventory, inventory_requests = (
            inventory_space_pages(
                session=session,
                base_url=env_url,
                space_id=TARGET_SPACE_ID,
                limit=inventory_limit,
            )
        )

        inventory_ids = [
            row[
                "id"
            ]
            for row
            in inventory
        ]

        inventory_checks = {
            "inventory_nonempty":
                bool(
                    inventory
                ),
            "all_inventory_space_exact":
                all(
                    row[
                        "space_id"
                    ]
                    == TARGET_SPACE_ID
                    for row
                    in inventory
                ),
            "all_inventory_current":
                all(
                    row[
                        "status"
                    ]
                    == "current"
                    for row
                    in inventory
                ),
            "inventory_page_ids_unique":
                (
                    len(
                        inventory_ids
                    )
                    == len(
                        set(
                            inventory_ids
                        )
                    )
                ),
            "root_in_inventory":
                ROOT_PAGE_ID
                in set(
                    inventory_ids
                ),
            "pilot_in_inventory":
                PILOT_CONTAINER_PAGE_ID
                in set(
                    inventory_ids
                ),
        }

        for name, passed in (
            inventory_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        print(
            "inventory pages:",
            len(
                inventory
            ),
        )
        print(
            "inventory GET pages:",
            len(
                inventory_requests
            ),
        )

        if not all(
            inventory_checks.values()
        ):
            raise RuntimeError(
                "Space inventory integrity failed"
            )

        exact_index: dict[
            str,
            list[dict[str, Any]],
        ] = defaultdict(
            list
        )
        casefold_index: dict[
            str,
            list[dict[str, Any]],
        ] = defaultdict(
            list
        )

        for page in inventory:
            exact_index[
                page[
                    "title"
                ]
            ].append(
                page
            )
            casefold_index[
                collision_key(
                    page[
                        "title"
                    ]
                )
            ].append(
                page
            )

        evidence[
            "inventory"
        ] = {
            "page_count":
                len(
                    inventory
                ),
            "request_page_count":
                len(
                    inventory_requests
                ),
            "request_summaries":
                inventory_requests,
            "exact_title_group_count":
                len(
                    exact_index
                ),
            "casefold_title_group_count":
                len(
                    casefold_index
                ),
        }
        evidence[
            "checks"
        ][
            "single_paginated_space_inventory_green"
        ] = True

        print()
        print(
            "5. CERTIFIED C4F ADOPTION VALIDATION"
        )
        print("-" * 120)

        final_state = load_json(
            C4F_FINAL_STATE
        )
        final_ops = (
            final_state.get(
                "operations"
            )
            or {}
        )

        if not (
            final_state.get(
                "schema_version"
            )
            == 1
            and len(
                final_ops
            )
            == 4
            and all(
                row.get(
                    "status"
                )
                == "SUCCESS"
                for row
                in final_ops.values()
            )
        ):
            raise RuntimeError(
                "Final C4F checkpoint no longer has exact 4 SUCCESS shape"
            )

        c4f_by_title = {
            str(
                row.get(
                    "title"
                )
                or ""
            ):
                {
                    "operation_key":
                        key,
                    "row":
                        row,
                    "page_id":
                        str(
                            row.get(
                                "page_id"
                            )
                        ),
                }
            for key, row
            in final_ops.items()
        }

        if len(
            c4f_by_title
        ) != EXPECTED_CERTIFIED_ADOPTS:
            raise RuntimeError(
                "Certified C4F final state does not have four unique titles"
            )

        plan_by_title = {
            row[
                "title"
            ]:
                row
            for row
            in all_rows
        }

        adoption_validation = {}
        adoption_green = True

        for title, certified in sorted(
            c4f_by_title.items()
        ):
            page_id = certified[
                "page_id"
            ]

            if title not in plan_by_title:
                adoption_validation[
                    title
                ] = {
                    "pass":
                        False,
                    "reason":
                        "Certified title missing from full local plan",
                }
                adoption_green = False
                continue

            plan_row = plan_by_title[
                title
            ]

            exact_matches = exact_index.get(
                title,
                [],
            )

            remote_response = get_json(
                session,
                env_url
                + "/api/v2/pages/"
                + page_id,
                params={
                    "body-format":
                        "storage",
                },
            )
            remote_page = page_summary(
                remote_response.get(
                    "json"
                )
            )

            expected_parent = (
                CERTIFIED_C4F_PARENT_BY_PAGE_ID.get(
                    page_id
                )
            )

            expected_tokens = (
                strict_storage_tokens(
                    plan_row[
                        "body"
                    ]
                )
            )
            remote_storage = (
                None
                if remote_page
                is None
                else remote_page.get(
                    "storage_value"
                )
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

            checks = {
                "local_reg_id_aifmd":
                    plan_row[
                        "reg_id"
                    ]
                    == AIFMD_REG_ID,
                "operation_key_exact":
                    plan_row[
                        "operation_key"
                    ]
                    == certified[
                        "operation_key"
                    ],
                "inventory_exact_title_one":
                    (
                        len(
                            exact_matches
                        )
                        == 1
                    ),
                "inventory_page_id_exact":
                    (
                        len(
                            exact_matches
                        )
                        == 1
                        and exact_matches[
                            0
                        ][
                            "id"
                        ]
                        == page_id
                    ),
                "get_http_200":
                    remote_response[
                        "status_code"
                    ]
                    == 200,
                "remote_id_exact":
                    (
                        remote_page
                        is not None
                        and remote_page[
                            "id"
                        ]
                        == page_id
                    ),
                "remote_title_exact":
                    (
                        remote_page
                        is not None
                        and remote_page[
                            "title"
                        ]
                        == title
                    ),
                "remote_space_exact":
                    (
                        remote_page
                        is not None
                        and remote_page[
                            "space_id"
                        ]
                        == TARGET_SPACE_ID
                    ),
                "remote_status_current":
                    (
                        remote_page
                        is not None
                        and remote_page[
                            "status"
                        ]
                        == "current"
                    ),
                "remote_parent_exact_certified":
                    (
                        remote_page
                        is not None
                        and expected_parent
                        is not None
                        and remote_page[
                            "parent_id"
                        ]
                        == expected_parent
                    ),
                "remote_storage_present":
                    isinstance(
                        remote_storage,
                        str,
                    )
                    and bool(
                        remote_storage
                    ),
                "remote_storage_strict_structural_exact":
                    (
                        remote_tokens
                        is not None
                        and remote_tokens
                        == expected_tokens
                    ),
            }

            row_green = all(
                checks.values()
            )
            adoption_green = (
                adoption_green
                and row_green
            )

            adoption_validation[
                title
            ] = {
                "page_id":
                    page_id,
                "operation_key":
                    certified[
                        "operation_key"
                    ],
                "planned_reg_id":
                    plan_row[
                        "reg_id"
                    ],
                "expected_parent_page_id":
                    expected_parent,
                "remote_parent_page_id":
                    (
                        None
                        if remote_page
                        is None
                        else remote_page[
                            "parent_id"
                        ]
                    ),
                "expected_body_sha256":
                    plan_row[
                        "body_sha256"
                    ],
                "expected_structural_sha256":
                    text_digest(
                        repr(
                            expected_tokens
                        )
                    ),
                "remote_structural_sha256":
                    (
                        None
                        if remote_tokens
                        is None
                        else text_digest(
                            repr(
                                remote_tokens
                            )
                        )
                    ),
                "checks":
                    checks,
                "pass":
                    row_green,
            }

            print(
                page_id,
                "PASS"
                if row_green
                else "FAIL",
                repr(
                    title
                ),
            )

        if not adoption_green:
            raise RuntimeError(
                "Certified C4F adoption validation failed"
            )

        evidence[
            "certified_c4f_adoption"
        ] = {
            "count":
                len(
                    adoption_validation
                ),
            "rows":
                adoption_validation,
        }
        evidence[
            "checks"
        ][
            "certified_c4f_adoption_green"
        ] = True

        print()
        print(
            "6. LOCAL CLASSIFICATION AGAINST SPACE INVENTORY"
        )
        print("-" * 120)

        blockers = []
        action_counts = Counter()

        certified_page_ids = {
            entry[
                "page_id"
            ]
            for entry
            in c4f_by_title.values()
        }

        for row in all_rows:
            title = row[
                "title"
            ]
            exact_matches = exact_index.get(
                title,
                [],
            )
            folded_matches = casefold_index.get(
                collision_key(
                    title
                ),
                [],
            )

            certified = c4f_by_title.get(
                title
            )

            if certified is not None:
                expected_id = certified[
                    "page_id"
                ]

                if (
                    len(
                        exact_matches
                    )
                    == 1
                    and exact_matches[
                        0
                    ][
                        "id"
                    ]
                    == expected_id
                    and adoption_validation[
                        title
                    ][
                        "pass"
                    ]
                ):
                    action = (
                        "ADOPT_CERTIFIED_C4F"
                    )
                    existing_page_ids = [
                        expected_id
                    ]
                else:
                    action = (
                        "BLOCKING_CERTIFIED_C4F_MISMATCH"
                    )
                    existing_page_ids = [
                        page[
                            "id"
                        ]
                        for page
                        in exact_matches
                    ]

            elif exact_matches:
                action = (
                    "BLOCKING_EXACT_TITLE"
                )
                existing_page_ids = [
                    page[
                        "id"
                    ]
                    for page
                    in exact_matches
                ]

            elif folded_matches:
                action = (
                    "BLOCKING_CASEFOLD_TITLE"
                )
                existing_page_ids = [
                    page[
                        "id"
                    ]
                    for page
                    in folded_matches
                ]

            else:
                action = "CREATE"
                existing_page_ids = []

            row[
                "rollout_action"
            ] = action
            row[
                "existing_page_ids"
            ] = existing_page_ids

            action_counts[
                action
            ] += 1

            if action.startswith(
                "BLOCKING_"
            ):
                blockers.append(
                    {
                        "reg_id":
                            row[
                                "reg_id"
                            ],
                        "call_index":
                            row[
                                "call_index"
                            ],
                        "operation_key":
                            row[
                                "operation_key"
                            ],
                        "title":
                            title,
                        "action":
                            action,
                        "existing_page_ids":
                            existing_page_ids,
                    }
                )

        create_count = action_counts[
            "CREATE"
        ]
        adopt_count = action_counts[
            "ADOPT_CERTIFIED_C4F"
        ]
        blocker_count = len(
            blockers
        )

        classification_checks = {
            "exact_four_certified_adopts":
                adopt_count
                == EXPECTED_CERTIFIED_ADOPTS,
            "exact_5906_creates":
                create_count
                == EXPECTED_CREATES,
            "zero_blockers":
                blocker_count
                == 0,
            "action_total_exact_5910":
                sum(
                    action_counts.values()
                )
                == EXPECTED_PAGE_OPERATIONS,
            "no_unexpected_certified_page_title_use":
                (
                    {
                        page_id
                        for row
                        in all_rows
                        if row[
                            "rollout_action"
                        ]
                        == "ADOPT_CERTIFIED_C4F"
                        for page_id
                        in row[
                            "existing_page_ids"
                        ]
                    }
                    == certified_page_ids
                ),
        }

        for name, passed in (
            classification_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        print(
            "action counts:",
            dict(
                sorted(
                    action_counts.items()
                )
            ),
        )
        print(
            "blockers:",
            blocker_count,
        )

        rollout_ready = all(
            classification_checks.values()
        )

        evidence[
            "classification_counts"
        ] = dict(
            sorted(
                action_counts.items()
            )
        )
        evidence[
            "blockers"
        ] = blockers
        evidence[
            "checks"
        ][
            "rollout_classification_nominal_green"
        ] = rollout_ready

        if not rollout_ready:
            raise RuntimeError(
                "Full rollout inventory classification is not nominal-ready"
            )

        print()
        print(
            "7. FAST-TRACK BATCH PLAN"
        )
        print("-" * 120)

        batch_target = int(
            os.environ.get(
                "EKB_CONFLUENCE_FULL_BATCH_TARGET",
                str(
                    DEFAULT_BATCH_TARGET
                ),
            )
        )

        document_rows: dict[
            str,
            list[dict[str, Any]],
        ] = defaultdict(
            list
        )

        for row in all_rows:
            document_rows[
                row[
                    "reg_id"
                ]
            ].append(
                row
            )

        batches = build_batch_plan(
            document_rows=document_rows,
            batch_target=batch_target,
        )

        batch_checks = {
            "all_256_documents_in_batches":
                (
                    sum(
                        batch[
                            "document_count"
                        ]
                        for batch
                        in batches
                    )
                    == EXPECTED_DOCS
                ),
            "batch_operations_sum_5910":
                (
                    sum(
                        batch[
                            "planned_operations"
                        ]
                        for batch
                        in batches
                    )
                    == EXPECTED_PAGE_OPERATIONS
                ),
            "batch_creates_sum_5906":
                (
                    sum(
                        batch[
                            "create_operations"
                        ]
                        for batch
                        in batches
                    )
                    == EXPECTED_CREATES
                ),
            "batch_adopts_sum_4":
                (
                    sum(
                        batch[
                            "adopt_operations"
                        ]
                        for batch
                        in batches
                    )
                    == EXPECTED_CERTIFIED_ADOPTS
                ),
            "every_document_exactly_once":
                (
                    len(
                        [
                            reg_id
                            for batch
                            in batches
                            for reg_id
                            in batch[
                                "reg_ids"
                            ]
                        ]
                    )
                    == len(
                        set(
                            reg_id
                            for batch
                            in batches
                            for reg_id
                            in batch[
                                "reg_ids"
                            ]
                        )
                    )
                    == EXPECTED_DOCS
                ),
        }

        for name, passed in (
            batch_checks.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            batch_checks.values()
        ):
            raise RuntimeError(
                "Fast-track batch plan integrity failed"
            )

        print(
            "batch target creates:",
            batch_target,
        )
        print(
            "planned batches:",
            len(
                batches
            ),
        )

        for batch in batches:
            print(
                "batch "
                + str(
                    batch[
                        "batch_index"
                    ]
                )
                + ": docs="
                + str(
                    batch[
                        "document_count"
                    ]
                )
                + " creates="
                + str(
                    batch[
                        "create_operations"
                    ]
                )
                + " adopts="
                + str(
                    batch[
                        "adopt_operations"
                    ]
                )
                + " ops="
                + str(
                    batch[
                        "planned_operations"
                    ]
                )
            )

        evidence[
            "batch_plan"
        ] = {
            "batch_target_create_operations":
                batch_target,
            "batch_count":
                len(
                    batches
                ),
            "batches":
                batches,
        }
        evidence[
            "checks"
        ][
            "fast_track_batch_plan_green"
        ] = True

        print()
        print(
            "8. ARTIFACT WRITE + IMMUTABILITY / ZERO-WRITE SEAL"
        )
        print("-" * 120)

        # Strip raw bodies from the rollout manifest to keep it compact.
        manifest_rows = []

        for row in all_rows:
            manifest_rows.append(
                {
                    key:
                        value
                    for key, value
                    in row.items()
                    if key
                    not in {
                        "body",
                        "parent_id_raw",
                        "synthetic_page_id",
                    }
                }
            )

        inventory_rows = sorted(
            inventory,
            key=lambda row: (
                row[
                    "title"
                ],
                row[
                    "id"
                ],
            ),
        )

        certified_seed = {
            "schema_version":
                1,
            "source":
                "P1-07C4F final certified checkpoint",
            "source_sha256":
                EXPECTED_FINAL_C4F_STATE_SHA256,
            "reg_id":
                AIFMD_REG_ID,
            "operations":
                final_ops,
        }

        batches_payload = {
            "schema_version":
                1,
            "root_page_id":
                ROOT_PAGE_ID,
            "root_page_title":
                ROOT_PAGE_TITLE,
            "pilot_container_page_id":
                PILOT_CONTAINER_PAGE_ID,
            "batch_target_create_operations":
                batch_target,
            "batch_count":
                len(
                    batches
                ),
            "batches":
                batches,
        }

        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=False,
        )

        write_jsonl_no_overwrite(
            MANIFEST_PATH,
            manifest_rows,
        )
        write_json_no_overwrite(
            BATCHES_PATH,
            batches_payload,
        )
        write_jsonl_no_overwrite(
            INVENTORY_PATH,
            inventory_rows,
        )
        write_json_no_overwrite(
            CERTIFIED_SEED_PATH,
            certified_seed,
        )

        artifact_hashes = {
            "full_rollout_manifest.jsonl":
                digest(
                    MANIFEST_PATH
                ),
            "full_rollout_batches.json":
                digest(
                    BATCHES_PATH
                ),
            "space_inventory.jsonl":
                digest(
                    INVENTORY_PATH
                ),
            "certified_c4f_seed_state.json":
                digest(
                    CERTIFIED_SEED_PATH
                ),
        }

        evidence[
            "artifacts"
        ] = {
            "manifest":
                {
                    "path":
                        MANIFEST_PATH.relative_to(
                            ROOT
                        ).as_posix(),
                    "rows":
                        len(
                            manifest_rows
                        ),
                    "sha256":
                        artifact_hashes[
                            "full_rollout_manifest.jsonl"
                        ],
                },
            "batches":
                {
                    "path":
                        BATCHES_PATH.relative_to(
                            ROOT
                        ).as_posix(),
                    "sha256":
                        artifact_hashes[
                            "full_rollout_batches.json"
                        ],
                },
            "inventory":
                {
                    "path":
                        INVENTORY_PATH.relative_to(
                            ROOT
                        ).as_posix(),
                    "rows":
                        len(
                            inventory_rows
                        ),
                    "sha256":
                        artifact_hashes[
                            "space_inventory.jsonl"
                        ],
                },
            "certified_seed":
                {
                    "path":
                        CERTIFIED_SEED_PATH.relative_to(
                            ROOT
                        ).as_posix(),
                    "sha256":
                        artifact_hashes[
                            "certified_c4f_seed_state.json"
                        ],
                },
        }

        final_immutability = {
            "production_byte_identical":
                PRODUCTION.read_bytes()
                == protected_before[
                    str(
                        PRODUCTION
                    )
                ],
            "stage4_sums_byte_identical":
                STAGE4_SUMS.read_bytes()
                == protected_before[
                    str(
                        STAGE4_SUMS
                    )
                ],
            "c4f_final_state_byte_identical":
                C4F_FINAL_STATE.read_bytes()
                == protected_before[
                    str(
                        C4F_FINAL_STATE
                    )
                ],
            "d9_d7_v3_harness_byte_identical":
                D9_D7_V3_HARNESS.read_bytes()
                == protected_before[
                    str(
                        D9_D7_V3_HARNESS
                    )
                ],
            "d9_d7_v3_evidence_byte_identical":
                D9_D7_V3_EVIDENCE.read_bytes()
                == protected_before[
                    str(
                        D9_D7_V3_EVIDENCE
                    )
                ],
            "zero_network_write_attempts":
                write_attempts
                == [],
            "network_all_get":
                all(
                    row[
                        "method"
                    ]
                    == "GET"
                    for row
                    in network_requests
                ),
        }

        for name, passed in (
            final_immutability.items()
        ):
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            final_immutability.values()
        ):
            raise RuntimeError(
                "P1-07C5 final immutability/GET-only seal failed"
            )

        evidence[
            "immutability"
        ] = final_immutability
        evidence[
            "checks"
        ][
            "immutability_getonly_green"
        ] = True

        evidence[
            "rollout_ready"
        ] = True
        evidence[
            "status"
        ] = "GREEN"
        evidence[
            "classification"
        ] = (
            "FULL_CONFLUENCE_ROLLOUT_PREFLIGHT_GREEN"
        )
        evidence[
            "decision"
        ] = (
            "P1-07C6 may start directly from this sealed manifest/batch plan. "
            "Use per-document persistent checkpoints; seed AIFMD "
            "02011L0061-20260416 with the four certified C4F SUCCESS operations; "
            "do not replay or move those four pages; create exactly the 5,906 "
            "remaining planned pages in resumable automatic batches."
        )

        print()
        print(
            "classification:",
            evidence[
                "classification"
            ],
        )
        print(
            "rollout_ready:",
            evidence[
                "rollout_ready"
            ],
        )
        print(
            "CREATE:",
            create_count,
        )
        print(
            "ADOPT_CERTIFIED_C4F:",
            adopt_count,
        )
        print(
            "BLOCKERS:",
            blocker_count,
        )
        print(
            "planned batches:",
            len(
                batches
            ),
        )

    except Exception as exc:
        evidence[
            "status"
        ] = "RED"
        evidence[
            "classification"
        ] = (
            "FULL_CONFLUENCE_ROLLOUT_PREFLIGHT_RED"
        )
        evidence[
            "rollout_ready"
        ] = False
        evidence[
            "error"
        ] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C5 RED:",
            evidence[
                "error"
            ],
        )
        print(
            "No full rollout write is authorized."
        )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence[
            "network_requests"
        ] = network_requests
        evidence[
            "network_write_attempts"
        ] = write_attempts
        evidence[
            "production_sha256_final"
        ] = (
            digest(
                PRODUCTION
            )
            if PRODUCTION.is_file()
            else None
        )
        evidence[
            "stage4_sums_sha256_final"
        ] = (
            digest(
                STAGE4_SUMS
            )
            if STAGE4_SUMS.is_file()
            else None
        )
        evidence[
            "c4f_final_state_sha256_final"
        ] = (
            digest(
                C4F_FINAL_STATE
            )
            if C4F_FINAL_STATE.is_file()
            else None
        )
        evidence[
            "finished_at_utc"
        ] = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )
        evidence[
            "secrets"
        ] = {
            "api_token_recorded":
                False,
            "authorization_header_recorded":
                False,
        }

        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        if EVIDENCE_PATH.exists():
            raise RuntimeError(
                "Refusing to overwrite P1-07C5 evidence"
            )

        EVIDENCE_PATH.write_bytes(
            canonical_json_bytes(
                evidence
            )
        )

        print()
        print(
            "Evidence:",
            EVIDENCE_PATH.relative_to(
                ROOT
            ),
        )
        print(
            "Evidence SHA256:",
            digest(
                EVIDENCE_PATH
            ),
        )

        for artifact in [
            MANIFEST_PATH,
            BATCHES_PATH,
            INVENTORY_PATH,
            CERTIFIED_SEED_PATH,
        ]:
            if artifact.exists():
                print(
                    artifact.name
                    + " SHA256:",
                    digest(
                        artifact
                    ),
                )

        print(
            "Network requests:",
            len(
                network_requests
            ),
        )
        print(
            "Network write attempts:",
            write_attempts,
        )
        print(
            "Production SHA256:",
            evidence[
                "production_sha256_final"
            ],
        )
        print(
            "C4F final state SHA256:",
            evidence[
                "c4f_final_state_sha256_final"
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
        if evidence[
            "status"
        ]
        == "GREEN"
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
