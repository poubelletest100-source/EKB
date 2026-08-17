"""
P1-07C7-V2 — INDEPENDENT REAL CONFLUENCE GET-ONLY FINAL RESEAL

ZERO CONFLUENCE MUTATIONS.
ZERO production/checkpoint mutations.

Authorized by:
- D8-V3 distinct local behavioral GREEN;
- C6-V4 first real full-GREEN run;
- C6-V4-S1 read-only seal recovering the harmless duplicate-rerun history;
- C7-V1 immutable GET-only RED on one parent mismatch;
- D1 full-corpus GET-only diagnosis proving exactly one remote hierarchy defect;
- D2 guarded single-PUT GREEN repairing only that parent, with body/title/page_id preserved.

Purpose
-------
Independently certify the FINAL REAL Confluence state against the frozen local
5,966-operation target.

C7 does NOT accept COMPLETED.json alone as proof. It independently checks:

LOCAL
-----
1. frozen code/evidence/manifest/progress/journal/completed hashes;
2. 256 document states / 5,966 SUCCESS / 0 FAILED / 0 EXHAUSTED;
3. exact title -> page_id -> parent_id mapping from persisted SUCCESS states;
4. V4 manifest = 5,966 titles, 5,961 CREATE + 4 UPDATE + 1 ADOPT;
5. 56 shard children and exact 8-parent D6 distribution.

REMOTE — GET ONLY
-----------------
6. authenticate read-only;
7. paginate the current pages in target space;
8. every desired title exists exactly once in the space;
9. every desired title maps to the exact persisted page_id;
10. every desired page has exact current status, space and parent_id;
11. parent closure: every desired parent is either the root page or another
    desired persisted page;
12. reconstruct every desired body locally from CURRENT production and Stage4;
13. prove every locally reconstructed body matches the V4 manifest hash/size;
14. fetch remote storage bodies in bounded GET batches;
15. compare remote storage to expected storage using a strict structural HTML
    token oracle (tag names, attrs, text, comments, declarations), tolerant
    only to irrelevant source serialization such as attribute order/charrefs;
16. explicitly prove the 56 Part pages are children of the exact 8 Annex parent
    page IDs with part counts:
        32017R1486  3
        32018R0688 12
        32019R0439 11
        32021R1971  6
        32021R2017  6
        32022R0951  6
        32023R0313  6
        32024R0348  6

Efficiency
----------
- inventory is cursor-paginated from the target space;
- body GETs use /api/v2/pages with repeated id parameters in bounded groups;
- missing/bodiless batch results fall back to individual GET by id;
- expected large bodies are held only one document at a time.

Any HTTP method other than GET is blocked before requests is allowed to send it.

Expected GREEN classification:
    INDEPENDENT_REAL_CONFLUENCE_FINAL_GETONLY_SEAL_GREEN_C7_V2

Required environment:
    EKB_CONFLUENCE_URL=https://poubelletest100.atlassian.net/wiki
    EKB_CONFLUENCE_SPACE_KEY=ekbspace
    EKB_CONFLUENCE_USER=poubelletest100@gmail.com
    EKB_CONFLUENCE_PASSWORD=<fresh unexposed token>

Required acknowledgements:
    EKB_C7_FINAL_GETONLY_AUDIT_ACK=YES
    EKB_C7_TARGET_5966_ACK=YES
    EKB_C7_ZERO_MUTATION_ACK=YES
    EKB_C7_FRESH_TOKEN_ACK=YES
"""

from __future__ import annotations

from collections import Counter, defaultdict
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

D6_TARGET = (
    ROOT / "tests_manual" / "test_p1_07c6_d6"
    / "target_oversized_annex_shards.jsonl"
)
D8_V3_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d8_v3"
    / "distinct_post_patch_oversized_annex_sharding_behavioral_green.json"
)

C6_DIR = ROOT / "tests_manual" / "test_p1_07c6"
STATES_DIR = C6_DIR / "document_states"
V4_MANIFEST = C6_DIR / "continuation_manifest_v4.jsonl"
V4_BATCHES = C6_DIR / "continuation_batches_v4.json"
V4_META = C6_DIR / "continuation_meta_v4.json"
PROGRESS = C6_DIR / "progress.json"
JOURNAL = C6_DIR / "mutation_journal.jsonl"
COMPLETED = C6_DIR / "COMPLETED.json"

V4_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_v4_guarded_sharded_annex_continuation_auto_rollout.py"
)
V4_FIRST_GREEN_RUN = (
    C6_DIR / "runs"
    / "20260817T205549.636677Z_p1_07c6_v4_sharded_continuation_auto_rollout.json"
)
V4_DUPLICATE_RED_RUN = (
    C6_DIR / "runs"
    / "20260817T213018.629743Z_p1_07c6_v4_sharded_continuation_auto_rollout.json"
)
S1_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_v4_s1_readonly_postrun_duplicate_invocation_recovery_seal.py"
)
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
D2_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c7_d2_guarded_single_remote_parent_hierarchy_repair.py"
)
D2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c7_d2"
    / "guarded_single_remote_parent_repair.json"
)
D2_INTENT = (
    ROOT / "tests_manual" / "test_p1_07c7_d2"
    / "repair_intent.json"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c7_v2"
EVIDENCE = OUTPUT_DIR / "independent_real_confluence_final_getonly_seal_v2.json"

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"
ROOT_PAGE_ID = "65825"

EXPECTED_DOCS = 256
EXPECTED_OPS = 5966
EXPECTED_CREATE = 5961
EXPECTED_UPDATE = 4
EXPECTED_ADOPT = 1
EXPECTED_SHARD_CHILDREN = 56
EXPECTED_SHARD_PARENTS = 8
EXPECTED_BATCHES = 13
BODY_LIMIT = 4 * 1024 * 1024

EXPECTED_PART_COUNTS = {
    "32017R1486": 3,
    "32018R0688": 12,
    "32019R0439": 11,
    "32021R1971": 6,
    "32021R2017": 6,
    "32022R0951": 6,
    "32023R0313": 6,
    "32024R0348": 6,
}

EXPECTED_HASHES = {
    PRODUCTION:
        "ce72fb6a215af60f2429bc8aa70c91d90b3f9b9c0ef4c7a5160d96fa23c86004",
    STAGE4_SUMS:
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    D6_TARGET:
        "e0740d7d8cbeb2d9d64fc044ce63343395c45be89ceb2d740bb42d51eaeab5bc",
    D8_V3_EVIDENCE:
        "7eb6780efcc98ba54aa30d4ae475322b5bd2bbf2308fa255b25f639b49bb55b4",
    V4_HARNESS:
        "95da41465fb906dd90bb1f4f00d710b62177a884544df70802bd836eed08400a",
    V4_MANIFEST:
        "86d09dbd88c3260f41383501fec45b262feb9555f36fba4e92c0d935c66fdd83",
    V4_META:
        "1e449993b08fb6252efa124e7bbef688bb730874da5cc876d45697f68e9e522d",
    PROGRESS:
        "03e2cfb9c28821a973e340583500aaf06f320dcb8630d657269a591458dcd57b",
    JOURNAL:
        "a971ad83d868b8a6178b258b9ce78a1c2b7df171e63d2f2b34749c61aae19842",
    COMPLETED:
        "2ecd0044b183cd25e7d2929dacf743dd165f8228bcdf2d803caee94fa004530c",
    V4_FIRST_GREEN_RUN:
        "bf8bae7a56d3f02905aa06d03d2bb2c55e2bf896e9dc0a3d1615052c17bd9ba7",
    V4_DUPLICATE_RED_RUN:
        "02b954272a92329c5ca16ae5a4ddaa2b0fb7e4042ff1c78399b3639488a2b77f",
    S1_HARNESS:
        "667e1511e6487804944a54592e0041aa22328c6dab11a975bb4212b2641a4e89",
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
    D2_HARNESS:
        "16158700012ce449f88462e39506346043c5b841fcb2b48d91da8aa4a139656c",
    D2_EVIDENCE:
        "16213fd566e11815914861d527a50f63f068e7173b1a79005b14bcc4cef8e4c1",
    D2_INTENT:
        "1a220a0ab886e16320ec9c0b0fef0f68df2c58ea07b291750f5f97e63f3a4753",
}

ACKS = {
    "EKB_C7_V2_FINAL_GETONLY_RESEAL_ACK": "YES",
    "EKB_C7_V2_TARGET_5966_ACK": "YES",
    "EKB_C7_V2_ZERO_MUTATION_ACK": "YES",
    "EKB_C7_V2_D2_REPAIR_FROZEN_ACK": "YES",
    "EKB_C7_V2_FRESH_TOKEN_ACK": "YES",
}

INVENTORY_LIMIT = 100
BODY_BATCH_MAX_PAGES = 25
BODY_BATCH_MAX_EXPECTED_BYTES = 16 * 1024 * 1024


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(str(value).encode("utf-8")).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise RuntimeError(
                    f"Non-object JSONL at {path} line {line_no}"
                )
            rows.append(row)
    return rows


def write_evidence(payload: dict[str, Any]) -> None:
    if OUTPUT_DIR.exists():
        raise RuntimeError(
            "C7-V2 output directory already exists; refusing rerun"
        )
    OUTPUT_DIR.mkdir(parents=True)
    EVIDENCE.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )


def clean_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme and parsed.netloc:
        return parsed.scheme + "://" + parsed.netloc + parsed.path
    return str(url).split("?", 1)[0]


def find_chunked_file(reg_id: str) -> Path:
    matches = list(
        STAGE4_ROOT.glob(f"{reg_id}/json/*_chunked.json")
    )
    if len(matches) != 1:
        raise RuntimeError(
            f"{reg_id}: expected exactly one Stage4 chunked file, "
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


def strict_structure_equal(expected: str, actual: str) -> bool:
    return strict_tokens(expected) == strict_tokens(actual)


def page_summary(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None

    body = payload.get("body") or {}
    storage = body.get("storage") or {}
    version = payload.get("version") or {}

    page_id = str(payload.get("id") or "")
    if not page_id:
        return None

    return {
        "id": page_id,
        "status": str(payload.get("status") or ""),
        "title": str(payload.get("title") or ""),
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


class BodyCaptureCP:
    """
    Capture visible title/body from CURRENT publish_regulation only.

    Synthetic page IDs are used only to let local children plan successfully.
    Runtime parent identity is independently taken from persisted C6 state.
    """

    def __init__(self, reg_id: str):
        self.reg_id = reg_id
        self.rows: list[dict[str, Any]] = []
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        page_id = f"C7LOCAL:{self.reg_id}:{self.counter:05d}"
        body = str(body)

        self.rows.append(
            {
                "title": str(title),
                "operation_key": str(operation_key),
                "body": body,
                "body_sha256": text_digest(body),
                "body_utf8_bytes": len(body.encode("utf-8")),
                "synthetic_parent_id": str(parent_id),
                "synthetic_page_id": page_id,
            }
        )
        return (page_id, "created")


class NoBypassClient:
    def create_or_update_page(self, *args, **kwargs):
        raise AssertionError(
            "CURRENT publish_regulation bypassed C7 capture control plane"
        )


def reconstruct_expected_document(
    module,
    reg_id: str,
) -> dict[str, dict[str, Any]]:
    cp = BodyCaptureCP(reg_id)

    result = module.publish_regulation(
        reg_id=reg_id,
        json_chunked_path=find_chunked_file(reg_id),
        client=NoBypassClient(),
        root_page_id=ROOT_PAGE_ID,
        control_plane=cp,
    )

    if int(result.get("failed", 0)) != 0:
        raise RuntimeError(
            f"{reg_id}: local C7 reconstruction returned failures"
        )

    by_title = {}
    for row in cp.rows:
        title = row["title"]
        if title in by_title:
            raise RuntimeError(
                f"{reg_id}: duplicate locally reconstructed title {title!r}"
            )
        by_title[title] = row

    return by_title


def load_state_title_map() -> tuple[
    dict[str, dict[str, Any]],
    dict[str, list[dict[str, Any]]],
]:
    by_title = {}
    by_reg = defaultdict(list)

    paths = sorted(STATES_DIR.glob("*.json"))
    if len(paths) != EXPECTED_DOCS:
        raise RuntimeError(
            f"Expected 256 state files, got {len(paths)}"
        )

    for path in paths:
        reg_id = path.stem
        state = load_json(path)
        operations = state.get("operations") or {}

        if not isinstance(operations, dict):
            raise RuntimeError(
                f"{reg_id}: state operations is not an object"
            )

        for operation_key, row in operations.items():
            if not isinstance(row, dict):
                raise RuntimeError(
                    f"{reg_id}: non-object state row {operation_key!r}"
                )

            title = str(row.get("title") or "")
            page_id = str(row.get("page_id") or "")
            parent_id = str(row.get("parent_id") or "")
            status = str(row.get("status") or "")

            if not title:
                raise RuntimeError(
                    f"{reg_id}: empty persisted title"
                )
            if title in by_title:
                raise RuntimeError(
                    "Global persisted title duplicate: " + repr(title)
                )
            if status != "SUCCESS":
                raise RuntimeError(
                    f"{reg_id}: non-SUCCESS persisted operation {title!r}"
                )
            if not page_id:
                raise RuntimeError(
                    f"{reg_id}: SUCCESS row without page_id {title!r}"
                )
            if not parent_id:
                raise RuntimeError(
                    f"{reg_id}: SUCCESS row without parent_id {title!r}"
                )

            item = {
                "reg_id": reg_id,
                "operation_key": str(operation_key),
                "title": title,
                "page_id": page_id,
                "parent_id": parent_id,
                "status": status,
                "action": row.get("action"),
                "attempts": row.get("attempts"),
            }

            by_title[title] = item
            by_reg[reg_id].append(item)

    return by_title, dict(by_reg)


def next_link(payload: Any) -> str | None:
    if not isinstance(payload, dict):
        return None
    links = payload.get("_links") or {}
    if not isinstance(links, dict):
        return None
    value = links.get("next")
    if not value:
        return None
    return str(value)


def resolve_confluence_next(value: str) -> str:
    """
    Resolve Atlassian cursor links whether returned as:
      /wiki/api/v2/...
      /api/v2/...
      https://.../wiki/api/v2/...
    """
    value = str(value)

    if value.startswith("http://") or value.startswith("https://"):
        return value

    origin = (
        urlparse(TARGET_URL).scheme
        + "://"
        + urlparse(TARGET_URL).netloc
    )

    if value.startswith("/wiki/"):
        return origin + value

    if value.startswith("/api/"):
        return TARGET_URL + value

    return urljoin(TARGET_URL.rstrip("/") + "/", value)


def paginate_space_inventory(session) -> list[dict[str, Any]]:
    url = (
        TARGET_URL
        + "/api/v2/spaces/"
        + TARGET_SPACE_ID
        + "/pages"
    )
    params = {
        "status": "current",
        "limit": INVENTORY_LIMIT,
    }

    result = []
    seen_ids = set()
    page_no = 0

    while url:
        page_no += 1
        response = session.get(
            url,
            params=params,
            timeout=60,
        )
        response.raise_for_status()
        payload = response.json()

        rows = payload.get("results") or []
        if not isinstance(rows, list):
            raise RuntimeError(
                "Space inventory response results is not a list"
            )

        for raw in rows:
            page = page_summary(raw)
            if page is None:
                raise RuntimeError(
                    "Invalid page row in space inventory"
                )
            if page["id"] in seen_ids:
                raise RuntimeError(
                    "Space inventory duplicate page ID: " + page["id"]
                )
            seen_ids.add(page["id"])
            result.append(page)

        if page_no % 10 == 0:
            print(
                "space inventory pages:",
                len(result),
                "API pages:",
                page_no,
            )

        nxt = next_link(payload)
        if nxt:
            url = resolve_confluence_next(nxt)
            params = None
        else:
            url = None

    print(
        "space inventory complete:",
        len(result),
        "current pages",
    )
    return result


def get_page_by_id(session, page_id: str) -> dict[str, Any]:
    response = session.get(
        TARGET_URL + "/api/v2/pages/" + str(page_id),
        params={"body-format": "storage"},
        timeout=90,
    )
    response.raise_for_status()

    page = page_summary(response.json())
    if page is None:
        raise RuntimeError(
            "Invalid page-by-id response for " + str(page_id)
        )

    if not isinstance(page["storage_value"], str):
        raise RuntimeError(
            "Page-by-id storage body missing for " + str(page_id)
        )

    return page


def fetch_body_batch(
    session,
    expected_ids: list[str],
) -> dict[str, dict[str, Any]]:
    if not expected_ids:
        return {}

    params: list[tuple[str, str]] = []
    for page_id in expected_ids:
        params.append(("id", str(page_id)))
    params.extend(
        [
            ("status", "current"),
            ("body-format", "storage"),
            ("limit", str(max(1, len(expected_ids)))),
        ]
    )

    url = TARGET_URL + "/api/v2/pages"
    result: dict[str, dict[str, Any]] = {}
    page_count = 0

    while url:
        page_count += 1
        response = session.get(
            url,
            params=params,
            timeout=120,
        )
        response.raise_for_status()
        payload = response.json()
        rows = payload.get("results") or []

        if not isinstance(rows, list):
            raise RuntimeError(
                "Batch body response results is not a list"
            )

        for raw in rows:
            page = page_summary(raw)
            if page is None:
                continue
            if page["id"] not in expected_ids:
                raise RuntimeError(
                    "Batch body GET returned unrequested page ID "
                    + page["id"]
                )
            result[page["id"]] = page

        nxt = next_link(payload)
        if nxt:
            url = resolve_confluence_next(nxt)
            params = None
        else:
            url = None

        if page_count > 10:
            raise RuntimeError(
                "Unexpected excessive pagination for one bounded ID batch"
            )

    # Some Confluence responses may omit bodies in multi-page results even
    # when body-format is requested, or omit an ID. Use individual GET only
    # for those missing/bodiless IDs; this remains GET-only.
    for page_id in expected_ids:
        row = result.get(page_id)
        if (
            row is None
            or not isinstance(row.get("storage_value"), str)
        ):
            result[page_id] = get_page_by_id(
                session,
                page_id,
            )

    if set(result) != set(expected_ids):
        raise RuntimeError(
            "Could not fetch exact requested page ID batch"
        )

    return result


def bounded_body_batches(
    state_rows: list[dict[str, Any]],
    manifest_by_title: dict[str, dict[str, Any]],
) -> list[list[str]]:
    groups = []
    current = []
    current_bytes = 0

    for state_row in state_rows:
        title = state_row["title"]
        manifest_row = manifest_by_title[title]
        expected_bytes = int(
            manifest_row.get("body_utf8_bytes") or 0
        )

        if expected_bytes > BODY_LIMIT:
            raise RuntimeError(
                "Manifest body exceeds 4 MiB in C7: " + repr(title)
            )

        if (
            current
            and (
                len(current) >= BODY_BATCH_MAX_PAGES
                or current_bytes + expected_bytes
                > BODY_BATCH_MAX_EXPECTED_BYTES
            )
        ):
            groups.append(current)
            current = []
            current_bytes = 0

        current.append(state_row["page_id"])
        current_bytes += expected_bytes

    if current:
        groups.append(current)

    return groups


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C7-V2 — INDEPENDENT REAL CONFLUENCE "
        "GET-ONLY FINAL RESEAL"
    )
    print("=" * 120)

    evidence: dict[str, Any] = {
        "phase": "P1-07C7-V2",
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "remote": {},
        "failures": [],
        "network_requests": [],
        "network_write_attempts": [],
        "error": None,
    }

    import requests

    original_request = requests.sessions.Session.request
    network_requests = []
    blocked_write_attempts = []

    def get_only_request(
        session,
        method,
        url,
        *args,
        **kwargs,
    ):
        method_upper = str(method).upper()
        row = {
            "method": method_upper,
            "url": clean_url(url),
        }
        network_requests.append(row)

        if method_upper != "GET":
            blocked_write_attempts.append(
                {**row, "blocked": True}
            )
            raise AssertionError(
                "C7-V2 is GET-only; blocked HTTP "
                + method_upper
            )

        return original_request(
            session,
            method,
            url,
            *args,
            **kwargs,
        )

    requests.sessions.Session.request = get_only_request

    try:
        print()
        print("1. ACK / FROZEN LOCAL SEAL")
        print("-" * 120)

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

        if digest(V4_BATCHES) != load_json(V4_META).get(
            "v4_batches_sha256"
        ):
            raise RuntimeError(
                "V4 batches no longer match V4 meta"
            )

        s1 = load_json(S1_EVIDENCE)
        s1_gate = (
            s1.get("status") == "GREEN"
            and s1.get("classification")
            == (
                "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GREEN_V4_"
                "RECOVERED_AFTER_HARMLESS_DUPLICATE_RERUN"
            )
            and all(
                value is True
                for value in (s1.get("checks") or {}).values()
            )
        )
        print("C6-V4-S1 semantic GREEN:", "PASS" if s1_gate else "FAIL")
        if not s1_gate:
            raise RuntimeError(
                "C6-V4-S1 semantic GREEN gate failed"
            )

        c7v1 = load_json(C7_V1_EVIDENCE)
        c7v1_gate = (
            c7v1.get("status") == "RED"
            and c7v1.get("classification")
            == "P1_07C7_INDEPENDENT_REAL_GETONLY_SEAL_RED"
            and "PARENT_ID_MISMATCH" in str(c7v1.get("error") or "")
            and c7v1.get("network_write_attempts") == []
            and c7v1.get("production_sha256_final")
            == EXPECTED_HASHES[PRODUCTION]
        )
        print("C7-V1 immutable parent RED:", "PASS" if c7v1_gate else "FAIL")
        if not c7v1_gate:
            raise RuntimeError("C7-V1 immutable parent RED gate failed")

        d1 = load_json(D1_EVIDENCE)
        d1_counts = d1.get("classification_counts") or {}
        d1_gate = (
            d1.get("status") == "RED"
            and d1.get("classification")
            == "REMOTE_PARENT_HIERARCHY_PRODUCT_MISMATCH_CONFIRMED_D1"
            and d1.get("mismatch_count") == 1
            and d1_counts.get("EXACT_ALL_THREE") == 5965
            and d1_counts.get("REMOTE_WRONG_CHECKPOINT_MATCHES_PRODUCT") == 1
            and d1.get("network_write_attempts") == []
            and d1.get("production_sha256_final")
            == EXPECTED_HASHES[PRODUCTION]
        )
        print("D1 unique remote hierarchy RED:", "PASS" if d1_gate else "FAIL")
        if not d1_gate:
            raise RuntimeError("D1 unique remote hierarchy RED gate failed")

        d2 = load_json(D2_EVIDENCE)
        d2_checks = d2.get("checks") or {}
        d2_target = d2.get("target") or {}
        d2_gate = (
            d2.get("status") == "GREEN"
            and d2.get("classification")
            == "GUARDED_SINGLE_REMOTE_PARENT_HIERARCHY_REPAIR_GREEN_D2"
            and bool(d2_checks)
            and all(value is True for value in d2_checks.values())
            and d2.get("remote_mutation_reached") is True
            and d2.get("network_write_attempt_count") == 1
            and d2.get("repair_intent_sha256")
            == EXPECTED_HASHES[D2_INTENT]
            and d2_target.get("wrong_parent_id") == "3412402"
            and d2_target.get("desired_parent_id") == "3510110"
            and d2.get("production_sha256_final")
            == EXPECTED_HASHES[PRODUCTION]
            and d2.get("progress_sha256_final")
            == EXPECTED_HASHES[PROGRESS]
            and d2.get("journal_sha256_final")
            == EXPECTED_HASHES[JOURNAL]
            and d2.get("completed_sha256_final")
            == EXPECTED_HASHES[COMPLETED]
        )
        print("D2 guarded single-parent repair GREEN:", "PASS" if d2_gate else "FAIL")
        if not d2_gate:
            raise RuntimeError("D2 guarded repair GREEN gate failed")

        evidence["checks"]["frozen_local_chain_green"] = True
        evidence["checks"]["c6_v4_s1_semantic_green"] = True
        evidence["checks"]["c7_v1_parent_red_preserved"] = True
        evidence["checks"]["d1_unique_remote_parent_red_preserved"] = True
        evidence["checks"]["d2_single_parent_repair_green"] = True

        print()
        print("2. LOCAL 5,966 SUCCESS / IDENTITY CONTRACT")
        print("-" * 120)

        manifest = load_jsonl(V4_MANIFEST)
        manifest_by_title = {}
        manifest_by_reg = defaultdict(list)

        for row in manifest:
            title = str(row.get("title") or "")
            reg_id = str(row.get("reg_id") or "")
            if title in manifest_by_title:
                raise RuntimeError(
                    "Manifest title duplicate " + repr(title)
                )
            manifest_by_title[title] = row
            manifest_by_reg[reg_id].append(row)

        counts = Counter(
            row.get("rollout_action")
            for row in manifest
        )

        state_by_title, state_by_reg = load_state_title_map()

        progress = load_json(PROGRESS)
        completed = load_json(COMPLETED)

        local_checks = {
            "manifest_rows_5966":
                len(manifest) == EXPECTED_OPS,
            "manifest_titles_unique":
                len(manifest_by_title) == EXPECTED_OPS,
            "manifest_docs_256":
                len(manifest_by_reg) == EXPECTED_DOCS,
            "manifest_create_5961":
                counts["CREATE"] == EXPECTED_CREATE,
            "manifest_update_4":
                counts["UPDATE_EXISTING_C4F"] == EXPECTED_UPDATE,
            "manifest_adopt_1":
                counts["ADOPT_EXISTING_C4F"] == EXPECTED_ADOPT,
            "state_titles_5966_unique":
                len(state_by_title) == EXPECTED_OPS,
            "state_docs_256":
                len(state_by_reg) == EXPECTED_DOCS,
            "manifest_state_title_sets_exact":
                set(manifest_by_title) == set(state_by_title),
            "progress_256_complete":
                progress.get("documents_complete") == EXPECTED_DOCS,
            "progress_5966_success":
                progress.get("success_operations") == EXPECTED_OPS,
            "progress_0_failed":
                progress.get("failed_operations") == 0,
            "progress_0_exhausted":
                progress.get("exhausted_operations") == 0,
            "progress_13_batches":
                progress.get("completed_batch_count")
                == EXPECTED_BATCHES,
            "completed_green_exact":
                completed.get("status") == "GREEN"
                and completed.get("classification")
                == "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GREEN_V4",
        }

        desired_ids = {
            row["page_id"]
            for row in state_by_title.values()
        }

        local_checks["state_page_ids_unique"] = (
            len(desired_ids) == EXPECTED_OPS
        )

        desired_parent_ids = {
            row["parent_id"]
            for row in state_by_title.values()
        }
        local_checks["parent_closure_exact"] = all(
            parent_id == ROOT_PAGE_ID
            or parent_id in desired_ids
            for parent_id in desired_parent_ids
        )

        for name, passed in local_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(local_checks.values()):
            raise RuntimeError(
                "Local C7 identity contract failed"
            )

        d6_rows = load_jsonl(D6_TARGET)
        shard_parent_by_reg = {
            str(row["reg_id"]): str(row["parent_visible_title"])
            for row in d6_rows
        }

        shard_children = []
        part_counts = {}
        shard_failures = []

        for target in d6_rows:
            reg_id = str(target["reg_id"])
            parent_title = str(target["parent_visible_title"])
            parent_state = state_by_title.get(parent_title)
            if parent_state is None:
                shard_failures.append(
                    {
                        "reg_id": reg_id,
                        "kind": "MISSING_PARENT_STATE",
                    }
                )
                continue

            children = list(target["children"])
            part_counts[reg_id] = len(children)

            for child in children:
                child_title = str(child["visible_title"])
                child_state = state_by_title.get(child_title)
                if child_state is None:
                    shard_failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "MISSING_CHILD_STATE",
                            "title": child_title,
                        }
                    )
                    continue

                shard_children.append(child_title)

                if (
                    child_state["parent_id"]
                    != parent_state["page_id"]
                ):
                    shard_failures.append(
                        {
                            "reg_id": reg_id,
                            "kind": "LOCAL_SHARD_PARENT_MISMATCH",
                            "title": child_title,
                            "actual_parent":
                                child_state["parent_id"],
                            "expected_parent":
                                parent_state["page_id"],
                        }
                    )

        shard_local_checks = {
            "shard_parent_count_8":
                len(shard_parent_by_reg)
                == EXPECTED_SHARD_PARENTS,
            "shard_child_count_56":
                len(shard_children)
                == EXPECTED_SHARD_CHILDREN,
            "part_count_map_exact":
                part_counts == EXPECTED_PART_COUNTS,
            "local_shard_hierarchy_exact":
                shard_failures == [],
        }

        for name, passed in shard_local_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(shard_local_checks.values()):
            raise RuntimeError(
                "Local shard hierarchy contract failed: "
                + repr(shard_failures[:10])
            )

        evidence["checks"].update(local_checks)
        evidence["checks"].update(shard_local_checks)

        print()
        print("3. ENVIRONMENT / AUTH — GET ONLY")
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
            "user_exact": user == TARGET_USER,
            "token_present": bool(password),
        }

        for name, passed in env_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(env_checks.values()):
            raise RuntimeError(
                "C7 environment/auth variables gate failed"
            )

        session = requests.Session()
        session.auth = (user, password)
        session.headers.update(
            {"Accept": "application/json"}
        )

        auth = session.get(
            TARGET_URL + "/rest/api/user/current",
            timeout=30,
        )
        print("current user HTTP:", auth.status_code)
        if auth.status_code != 200:
            raise RuntimeError(
                "C7 Confluence authentication failed"
            )

        evidence["checks"]["environment_auth_green"] = True

        print()
        print("4. PAGINATED CURRENT-SPACE INVENTORY / BIJECTION")
        print("-" * 120)

        inventory = paginate_space_inventory(session)
        inventory_by_id = {}
        inventory_by_title = defaultdict(list)

        for page in inventory:
            inventory_by_id[page["id"]] = page
            inventory_by_title[page["title"]].append(page)

        inventory_failures = []

        for title, state_row in state_by_title.items():
            matches = inventory_by_title.get(title, [])

            if len(matches) != 1:
                inventory_failures.append(
                    {
                        "title": title,
                        "kind": "TITLE_COUNT_NOT_ONE",
                        "count": len(matches),
                    }
                )
                continue

            remote = matches[0]

            if remote["id"] != state_row["page_id"]:
                inventory_failures.append(
                    {
                        "title": title,
                        "kind": "PAGE_ID_MISMATCH",
                        "expected": state_row["page_id"],
                        "actual": remote["id"],
                    }
                )

            if remote["status"] != "current":
                inventory_failures.append(
                    {
                        "title": title,
                        "kind": "STATUS_NOT_CURRENT",
                        "actual": remote["status"],
                    }
                )

            if remote["space_id"] != TARGET_SPACE_ID:
                inventory_failures.append(
                    {
                        "title": title,
                        "kind": "SPACE_ID_MISMATCH",
                        "actual": remote["space_id"],
                    }
                )

            if remote["parent_id"] != state_row["parent_id"]:
                inventory_failures.append(
                    {
                        "title": title,
                        "kind": "PARENT_ID_MISMATCH",
                        "expected": state_row["parent_id"],
                        "actual": remote["parent_id"],
                    }
                )

        missing_ids = desired_ids - set(inventory_by_id)

        inventory_checks = {
            "all_5966_expected_ids_in_space":
                not missing_ids,
            "all_5966_desired_titles_exactly_once":
                not any(
                    failure["kind"] == "TITLE_COUNT_NOT_ONE"
                    for failure in inventory_failures
                ),
            "all_5966_page_ids_exact":
                not any(
                    failure["kind"] == "PAGE_ID_MISMATCH"
                    for failure in inventory_failures
                ),
            "all_5966_current":
                not any(
                    failure["kind"] == "STATUS_NOT_CURRENT"
                    for failure in inventory_failures
                ),
            "all_5966_space_id_exact":
                not any(
                    failure["kind"] == "SPACE_ID_MISMATCH"
                    for failure in inventory_failures
                ),
            "all_5966_parent_ids_exact":
                not any(
                    failure["kind"] == "PARENT_ID_MISMATCH"
                    for failure in inventory_failures
                ),
            "inventory_no_desired_failures":
                not inventory_failures,
        }

        for name, passed in inventory_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(inventory_checks.values()):
            evidence["failures"].extend(
                inventory_failures[:100]
            )
            raise RuntimeError(
                "C7 remote inventory/bijection failed; first failures="
                + repr(inventory_failures[:10])
            )

        unrelated_current_pages = [
            page
            for page in inventory
            if page["id"] not in desired_ids
        ]

        print(
            "desired current pages:",
            EXPECTED_OPS,
        )
        print(
            "other current pages in space:",
            len(unrelated_current_pages),
        )

        evidence["checks"].update(inventory_checks)
        evidence["remote"]["space_current_page_count"] = len(
            inventory
        )
        evidence["remote"]["desired_current_page_count"] = (
            EXPECTED_OPS
        )
        evidence["remote"]["other_current_page_count"] = len(
            unrelated_current_pages
        )

        print()
        print("5. INDEPENDENT LOCAL BODY RECONSTRUCTION + REMOTE STORAGE AUDIT")
        print("-" * 120)

        current_module = importlib.import_module(
            "modules.confluencer"
        )

        body_failures = []
        checked_bodies = 0
        batch_get_count = 0
        individual_fallback_count = 0
        max_remote_body_bytes = 0

        for doc_index, reg_id in enumerate(
            sorted(manifest_by_reg),
            start=1,
        ):
            expected_by_title = reconstruct_expected_document(
                current_module,
                reg_id,
            )

            manifest_rows = manifest_by_reg[reg_id]
            state_rows = state_by_reg[reg_id]

            manifest_titles = {
                row["title"]
                for row in manifest_rows
            }

            if set(expected_by_title) != manifest_titles:
                body_failures.append(
                    {
                        "reg_id": reg_id,
                        "kind":
                            "LOCAL_RECONSTRUCTION_TITLE_SET_MISMATCH",
                        "expected_count":
                            len(expected_by_title),
                        "manifest_count":
                            len(manifest_titles),
                    }
                )
                break

            for title, reconstructed in expected_by_title.items():
                manifest_row = manifest_by_title[title]

                if (
                    reconstructed["body_sha256"]
                    != manifest_row["body_sha256"]
                    or reconstructed["body_utf8_bytes"]
                    != int(manifest_row["body_utf8_bytes"])
                ):
                    body_failures.append(
                        {
                            "reg_id": reg_id,
                            "title": title,
                            "kind":
                                "LOCAL_BODY_DOES_NOT_MATCH_V4_MANIFEST",
                        }
                    )
                    break

            if body_failures:
                break

            batches = bounded_body_batches(
                state_rows,
                manifest_by_title,
            )

            remote_by_id = {}

            for ids in batches:
                before_requests = len(network_requests)
                fetched = fetch_body_batch(
                    session,
                    ids,
                )
                after_requests = len(network_requests)

                batch_get_count += 1
                if after_requests - before_requests > 1:
                    individual_fallback_count += (
                        after_requests - before_requests - 1
                    )

                remote_by_id.update(fetched)

            if (
                set(remote_by_id)
                != {
                    row["page_id"]
                    for row in state_rows
                }
            ):
                body_failures.append(
                    {
                        "reg_id": reg_id,
                        "kind":
                            "REMOTE_BODY_FETCH_ID_SET_MISMATCH",
                    }
                )
                break

            for state_row in state_rows:
                title = state_row["title"]
                remote = remote_by_id[state_row["page_id"]]
                reconstructed = expected_by_title[title]
                remote_body = remote.get("storage_value")

                if not isinstance(remote_body, str):
                    body_failures.append(
                        {
                            "reg_id": reg_id,
                            "title": title,
                            "kind": "REMOTE_STORAGE_BODY_MISSING",
                        }
                    )
                    break

                max_remote_body_bytes = max(
                    max_remote_body_bytes,
                    len(remote_body.encode("utf-8")),
                )

                if (
                    remote["title"] != title
                    or remote["id"] != state_row["page_id"]
                    or remote["parent_id"]
                    != state_row["parent_id"]
                    or remote["space_id"]
                    != TARGET_SPACE_ID
                    or remote["status"] != "current"
                ):
                    body_failures.append(
                        {
                            "reg_id": reg_id,
                            "title": title,
                            "kind":
                                "REMOTE_PAGE_IDENTITY_CHANGED_BETWEEN_INVENTORY_AND_BODY_GET",
                        }
                    )
                    break

                if not strict_structure_equal(
                    reconstructed["body"],
                    remote_body,
                ):
                    body_failures.append(
                        {
                            "reg_id": reg_id,
                            "title": title,
                            "kind":
                                "REMOTE_STORAGE_STRICT_STRUCTURE_MISMATCH",
                            "expected_body_sha256":
                                reconstructed["body_sha256"],
                            "remote_raw_body_sha256":
                                text_digest(remote_body),
                        }
                    )
                    break

                checked_bodies += 1

            if body_failures:
                break

            if doc_index % 25 == 0 or doc_index == EXPECTED_DOCS:
                print(
                    f"body-audited {doc_index}/{EXPECTED_DOCS}; "
                    f"pages={checked_bodies}/{EXPECTED_OPS}; "
                    f"GET-batches={batch_get_count}"
                )

            # Release large expected/remote bodies before the next document.
            del expected_by_title
            del remote_by_id

        body_checks = {
            "body_pages_checked_5966":
                checked_bodies == EXPECTED_OPS,
            "body_failures_zero":
                body_failures == [],
        }

        for name, passed in body_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(body_checks.values()):
            evidence["failures"].extend(
                body_failures[:100]
            )
            raise RuntimeError(
                "C7 remote body audit failed: "
                + repr(body_failures[:10])
            )

        evidence["checks"].update(body_checks)
        evidence["remote"]["body_pages_checked"] = checked_bodies
        evidence["remote"]["body_batch_get_count"] = batch_get_count
        evidence["remote"]["individual_body_fallback_get_count"] = (
            individual_fallback_count
        )
        evidence["remote"]["max_remote_storage_body_utf8_bytes"] = (
            max_remote_body_bytes
        )

        print()
        print("6. EXPLICIT REMOTE SHARD HIERARCHY SEAL")
        print("-" * 120)

        remote_shard_failures = []
        remote_part_counts = {}

        for target in d6_rows:
            reg_id = str(target["reg_id"])
            parent_title = str(target["parent_visible_title"])
            parent_state = state_by_title[parent_title]
            parent_inventory = inventory_by_id[
                parent_state["page_id"]
            ]

            children = target["children"]
            remote_part_counts[reg_id] = len(children)

            for child in children:
                child_title = str(child["visible_title"])
                child_state = state_by_title[child_title]
                child_inventory = inventory_by_id[
                    child_state["page_id"]
                ]

                if (
                    child_inventory["parent_id"]
                    != parent_inventory["id"]
                    or child_state["parent_id"]
                    != parent_inventory["id"]
                ):
                    remote_shard_failures.append(
                        {
                            "reg_id": reg_id,
                            "title": child_title,
                            "kind":
                                "REMOTE_SHARD_PARENT_RELATION_MISMATCH",
                            "parent_page_id":
                                parent_inventory["id"],
                            "remote_parent":
                                child_inventory["parent_id"],
                            "state_parent":
                                child_state["parent_id"],
                        }
                    )

        remote_shard_checks = {
            "remote_8_shard_parents":
                len(d6_rows) == EXPECTED_SHARD_PARENTS,
            "remote_56_shard_children":
                sum(remote_part_counts.values())
                == EXPECTED_SHARD_CHILDREN,
            "remote_part_count_map_exact":
                remote_part_counts == EXPECTED_PART_COUNTS,
            "remote_all_shard_parent_relations_exact":
                remote_shard_failures == [],
        }

        for name, passed in remote_shard_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(remote_shard_checks.values()):
            evidence["failures"].extend(
                remote_shard_failures[:100]
            )
            raise RuntimeError(
                "C7 explicit remote shard hierarchy failed"
            )

        evidence["checks"].update(remote_shard_checks)
        evidence["remote"]["shard_part_counts"] = (
            remote_part_counts
        )

        print()
        print("7. FINAL ZERO-MUTATION / IMMUTABILITY SEAL")
        print("-" * 120)

        final_hash_checks = {}
        for path, expected_sha in EXPECTED_HASHES.items():
            passed = digest(path) == expected_sha
            final_hash_checks[
                str(path.relative_to(ROOT))
            ] = passed
            print(
                path.relative_to(ROOT),
                "PASS" if passed else "FAIL",
            )

        final_checks = {
            "all_frozen_local_artifacts_unchanged":
                all(final_hash_checks.values()),
            "blocked_write_attempts_zero":
                blocked_write_attempts == [],
            "all_http_requests_GET":
                all(
                    row["method"] == "GET"
                    for row in network_requests
                ),
            "zero_confluence_mutations": True,
            "final_failures_zero":
                evidence["failures"] == [],
        }

        for name, passed in final_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(final_checks.values()):
            raise RuntimeError(
                "C7-V2 final zero-mutation/immutability seal failed"
            )

        evidence["checks"].update(final_checks)
        evidence["local_hash_checks"] = final_hash_checks
        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "INDEPENDENT_REAL_CONFLUENCE_FINAL_GETONLY_SEAL_GREEN_C7_V2"
        )
        evidence["decision"] = (
            "P1-07 Confluence rollout is independently CLOSED/GREEN after "
            "the single D2 remote parent repair. The complete 5,966-page "
            "desired state is present exactly once by desired title, with "
            "persisted page IDs/parents and strict storage bodies matching "
            "CURRENT production. End-to-end pipeline review and code-freeze "
            "review are authorized."
        )

        print()
        print(
            "classification:",
            evidence["classification"],
        )
        print("P1-07 CONFLUENCE CLOSED/GREEN V2: YES")
        print("E2E PIPELINE REVIEW AUTHORIZED: YES")
        print("CODE FREEZE REVIEW AUTHORIZED: YES")

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = (
            "P1_07C7_V2_INDEPENDENT_REAL_GETONLY_SEAL_RED"
        )
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        evidence["decision"] = (
            "Do not mutate Confluence or reset C6. Preserve the completed "
            "rollout and inspect the first failed GET-only certification "
            "invariant."
        )

        print()
        print("C7-V2 RED:", evidence["error"])
        print("P1-07 CONFLUENCE CLOSED/GREEN V2: NOT YET CERTIFIED")

    finally:
        requests.sessions.Session.request = original_request

        evidence["network_requests"] = network_requests
        evidence["network_write_attempts"] = blocked_write_attempts
        evidence["network_request_count"] = len(
            network_requests
        )
        evidence["network_write_attempt_count"] = len(
            blocked_write_attempts
        )
        evidence["production_sha256_final"] = digest(PRODUCTION)
        evidence["progress_sha256_final"] = digest(PROGRESS)
        evidence["journal_sha256_final"] = digest(JOURNAL)
        evidence["completed_sha256_final"] = digest(COMPLETED)

        write_evidence(evidence)

        print()
        print("Evidence:", EVIDENCE.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE))
        print(
            "Network requests:",
            len(network_requests),
            "(all must be GET)",
        )
        print(
            "Network write attempts:",
            len(blocked_write_attempts),
        )
        print(
            "Production SHA256:",
            evidence["production_sha256_final"],
        )

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
