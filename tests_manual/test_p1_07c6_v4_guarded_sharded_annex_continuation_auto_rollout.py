"""
P1-07C6-V4 — GUARDED SHARDED-ANNEX CONTINUATION OF REAL CONFLUENCE ROLLOUT

THIS SCRIPT MAY PERFORM REAL CONFLUENCE WRITES.

Authorized by the local GREEN chain:
- D6 clean PRODUCT RED for oversized Annex sharding;
- D7-V2 guarded production patch;
- D8-V3 distinct full-corpus behavioral GREEN.

Current frozen partial state:
    138 / 256 documents complete
    4,422 / 5,910 historical operations SUCCESS
    0 FAILED
    1 EXHAUSTED
    blocker = 32018R0688 / ANNEX I

New target after sharding:
    256 documents
    5,966 logical operations
    5,961 CREATE
    4 UPDATE
    1 ADOPT
    5,965 mutation-class operations in the V4 manifest

Why 4 UPDATE operations:
- the historical C5-V2 manifest already contained 3 certified existing-page updates;
- 32017R1486 / ANNEX I was already created successfully as an 8.212 MiB
  monolithic page before the rollout stopped. V4 converts that one existing
  page in place to the small Annex parent/index, then creates 3 child Parts.

Why 32018R0688 is different:
- its old monolithic ANNEX I is EXHAUSTED locally;
- V3 GET proved the exact title absent remotely;
- V4 rechecks absence, rearms exactly that one source-key operation, then
  creates the small parent/index plus 12 Part children.

Safety model
------------
BEFORE any local checkpoint migration or remote mutation, V4:
1. freezes production, Stage4, C5, C6-V3, D6/D7/D8 and current progress/journal;
2. locally reconstructs the CURRENT 5,966-page manifest;
3. proves exact relation to C5-V2:
       5,902 existing non-oversized bodies unchanged,
       8 oversized parent bodies match D6,
       56 Part children match D6;
4. authenticates read-only;
5. GET-certifies all 8 oversized parent titles:
       32017R1486 parent exists exactly once at the checkpoint page_id,
       the other 7 parent titles are absent;
6. GET-certifies all 56 Part titles absent;
7. GET-certifies the existing 32017R1486 parent body still equals the frozen
   PRE-PATCH monolithic body and records its current version.

ONLY THEN V4:
8. writes immutable V4 manifest/batches;
9. backs up current progress, journal and the two affected document states;
10. rearms exactly:
       32017R1486 / ANNEX I: SUCCESS -> FAILED attempts=0, preserving page_id;
       32018R0688 / ANNEX I: EXHAUSTED -> FAILED attempts=0;
11. updates progress to the 5,966 target and appends one migration journal row;
12. auto-runs all 13 batches, skipping persisted SUCCESS work.

HTTP mutation guard
-------------------
- DELETE and PATCH are always blocked.
- POST is allowed only for exact V4 CREATE titles.
- PUT is allowed only for exact V4 UPDATE title -> page_id mappings.
- Every other HTTP method except GET is blocked.
- No rollback/reset/delete is performed.
- First non-GREEN document stops the rollout and preserves state.

Failure semantics
-----------------
If this harness reaches state migration or any remote mutation and then becomes
RED/PARTIAL, DO NOT rerun this same V4 script. Preserve evidence/state and use
a new distinct continuation harness.

Required environment
--------------------
Existing Confluence variables:
    EKB_CONFLUENCE_URL
    EKB_CONFLUENCE_SPACE_KEY
    EKB_CONFLUENCE_USER
    EKB_CONFLUENCE_PASSWORD   (fresh/unexposed token)

New acknowledgements:
    EKB_C6_V4_SHARDED_CONTINUATION_ACK=YES
    EKB_C6_V4_TARGET_5966_ACK=YES
    EKB_C6_V4_UPDATE_32017R1486_ACK=YES
    EKB_C6_V4_REARM_32018R0688_ACK=YES
    EKB_C6_V4_PRESERVE_EXISTING_SUCCESS_ACK=YES
    EKB_C6_V4_AUTORUN_REMAINDER_ACK=YES
    EKB_C6_V4_FRESH_TOKEN_ACK=YES
"""

from __future__ import annotations

from collections import Counter, defaultdict
import copy
from datetime import datetime, timezone
from hashlib import sha256
import importlib
import importlib.machinery
import importlib.util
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
PREPATCH_PRODUCTION = (
    ROOT / "modules"
    / "confluencer.py.p1_07c6_d7_v2_pre_oversized_annex_sharding.bak"
)
STAGE4_ROOT = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "stage4_worktree"
)
STAGE4_SUMS = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

C4F_STATE = (
    ROOT / "tests_manual" / "test_p1_07c4f" / "real_publication_state.json"
)

C5_V2_MANIFEST = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_manifest_v2.jsonl"
)
C5_V2_BATCHES = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_batches_v2.json"
)
C5_V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_preflight_v2.json"
)

C6_DIR = ROOT / "tests_manual" / "test_p1_07c6"
STATES_DIR = C6_DIR / "document_states"
RUNS_DIR = C6_DIR / "runs"
JOURNAL_PATH = C6_DIR / "mutation_journal.jsonl"
PROGRESS_PATH = C6_DIR / "progress.json"
COMPLETED_PATH = C6_DIR / "COMPLETED.json"
ROLLOUT_META = C6_DIR / "rollout_meta.json"
CONTINUATION_META_V3 = C6_DIR / "continuation_meta_v3.json"

C6_V2_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_v2_guarded_continuation_after_parent_manifest_red.py"
)
C6_V3_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_v3_guarded_single_annex_http400_continuation.py"
)
C6_V3_EVIDENCE = (
    RUNS_DIR
    / "20260817T191806.557334Z_p1_07c6_v3_guarded_single_annex_http400_continuation.json"
)
C6_V2_LATEST_EVIDENCE = (
    RUNS_DIR
    / "20260817T191807.608696Z_p1_07c6_v2_guarded_continuation_auto_rollout.json"
)

D6_TARGET = (
    ROOT / "tests_manual" / "test_p1_07c6_d6"
    / "target_oversized_annex_shards.jsonl"
)
D7_V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d7_v2"
    / "guarded_oversized_annex_sharding_patch.json"
)
D8_V3_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_d8_v3_distinct_post_patch_oversized_annex_sharding_behavioral_green.py"
)
D8_V3_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d8_v3"
    / "distinct_post_patch_oversized_annex_sharding_behavioral_green.json"
)

V4_MANIFEST = C6_DIR / "continuation_manifest_v4.jsonl"
V4_BATCHES = C6_DIR / "continuation_batches_v4.json"
V4_META = C6_DIR / "continuation_meta_v4.json"

PROGRESS_BACKUP = (
    C6_DIR / "progress.json.p1_07c6_v4_pre_shard_continuation.bak"
)
JOURNAL_BACKUP = (
    C6_DIR / "mutation_journal.jsonl.p1_07c6_v4_pre_shard_continuation.bak"
)

REG_32017 = "32017R1486"
REG_32018 = "32018R0688"
STATE_32017 = STATES_DIR / (REG_32017 + ".json")
STATE_32018 = STATES_DIR / (REG_32018 + ".json")
STATE_BACKUP_32017 = (
    STATES_DIR
    / (REG_32017 + ".json.p1_07c6_v4_pre_shard_continuation.bak")
)
STATE_BACKUP_32018 = (
    STATES_DIR
    / (REG_32018 + ".json.p1_07c6_v4_pre_shard_continuation.bak")
)

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"
ROOT_PAGE_ID = "65825"

EXPECTED_DOCS = 256
EXPECTED_OLD_OPS = 5910
EXPECTED_NEW_OPS = 5966
EXPECTED_NEW_CHILDREN = 56
EXPECTED_OVERSIZED_PARENTS = 8
EXPECTED_NEW_CREATE = 5961
EXPECTED_NEW_UPDATE = 4
EXPECTED_NEW_ADOPT = 1
EXPECTED_MUTATION_CLASS_OPS = 5965
EXPECTED_BATCHES = 13
BODY_LIMIT = 4 * 1024 * 1024

OLD_UPDATE_PAGE_IDS = {
    "3047427",
    "3440641",
    "3375106",
}

EXPECTED_HASHES = {
    PRODUCTION:
        "ce72fb6a215af60f2429bc8aa70c91d90b3f9b9c0ef4c7a5160d96fa23c86004",
    PREPATCH_PRODUCTION:
        "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    STAGE4_SUMS:
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    C4F_STATE:
        "ec1b58ea653449f4f530b630e61891573bf536239b4d026757ed53395e2415f3",
    C5_V2_MANIFEST:
        "353b08025d558c3dad270e0e221175bdd08bca421da0fbfaa155c04c2e1a2fd1",
    C5_V2_BATCHES:
        "069c90758ad066d5b28b390e5136aefb68df526d5780bb572745a6df48ae2752",
    C5_V2_EVIDENCE:
        "95257d5424f3f08cee31437baa2ad4fde200b1101bdf6ac1a70f3af071eb1d30",
    C6_V2_HARNESS:
        "5a5525e163187b7d7bc54cd11cf74cc760a267be3ddbafd090009561c3c758a3",
    C6_V3_HARNESS:
        "f820a3cec05ba8075cdff04c06dfb90365b1e95dd470b4481b9a80df4f0d3e85",
    C6_V3_EVIDENCE:
        "ad41bacd6e02d513fa3f76b3986545c7efcf992f0682318f09df516d3178df16",
    C6_V2_LATEST_EVIDENCE:
        "3dbecdbc0d51d2bb4004170d7a89ceb3c37a0b0881058fb264a2db5788cad81c",
    CONTINUATION_META_V3:
        "3538e93bcddc05c49dd4d83b6e21ad0362ea4f611ce2b075ded156d8a70e5c76",
    D6_TARGET:
        "e0740d7d8cbeb2d9d64fc044ce63343395c45be89ceb2d740bb42d51eaeab5bc",
    D7_V2_EVIDENCE:
        "ee64c477f52c703325f1f543c439ea7162afd53cc69583dcb5b8cfd9b335c998",
    D8_V3_HARNESS:
        "781946ac53aa730aa9e7e1e9eccfe18b63a3047df2a44d3c57de192c3b94915b",
    D8_V3_EVIDENCE:
        "7eb6780efcc98ba54aa30d4ae475322b5bd2bbf2308fa255b25f639b49bb55b4",
    PROGRESS_PATH:
        "35bb6304f3addc20d843ef0215e33b121155a75acafd0443a1cbb3e2f7bcef6e",
    JOURNAL_PATH:
        "e8dcff49f0f23eb69e1e3b513387dc7609c05ef93621dc1a5d482c8c0a5e38e9",
}

ACKS = {
    "EKB_C6_V4_SHARDED_CONTINUATION_ACK": "YES",
    "EKB_C6_V4_TARGET_5966_ACK": "YES",
    "EKB_C6_V4_UPDATE_32017R1486_ACK": "YES",
    "EKB_C6_V4_REARM_32018R0688_ACK": "YES",
    "EKB_C6_V4_PRESERVE_EXISTING_SUCCESS_ACK": "YES",
    "EKB_C6_V4_AUTORUN_REMAINDER_ACK": "YES",
    "EKB_C6_V4_FRESH_TOKEN_ACK": "YES",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(str(value).encode("utf-8")).hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def clean_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme and parsed.netloc:
        return parsed.scheme + "://" + parsed.netloc + parsed.path
    return str(url).split("?", 1)[0]


def canonical_json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n"
    ).encode("utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise RuntimeError(
                    f"Non-object JSONL row at {path} line {line_no}"
                )
            rows.append(value)
    return rows


def atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = canonical_json_bytes(payload)

    with tempfile.NamedTemporaryFile(
        mode="wb",
        dir=str(path.parent),
        prefix=path.name + ".",
        suffix=".tmp",
        delete=False,
    ) as handle:
        temp_path = Path(handle.name)
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())

    os.replace(temp_path, path)


def write_json_once(path: Path, payload: Any) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite immutable artifact: "
            + str(path.relative_to(ROOT))
        )
    atomic_write_json(path, payload)


def write_jsonl_once(path: Path, rows: list[dict[str, Any]]) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite immutable artifact: "
            + str(path.relative_to(ROOT))
        )

    path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="",
        dir=str(path.parent),
        prefix=path.name + ".",
        suffix=".tmp",
        delete=False,
    ) as handle:
        temp_path = Path(handle.name)
        for row in rows:
            handle.write(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                )
                + "\n"
            )
        handle.flush()
        os.fsync(handle.fileno())

    os.replace(temp_path, path)


def append_journal(row: dict[str, Any]) -> None:
    line = (
        json.dumps(row, ensure_ascii=False, sort_keys=True)
        + "\n"
    ).encode("utf-8")
    with JOURNAL_PATH.open("ab") as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())


def import_source(path: Path, name: str):
    loader = importlib.machinery.SourceFileLoader(
        name,
        str(path),
    )
    spec = importlib.util.spec_from_loader(name, loader)
    if spec is None:
        raise RuntimeError("Could not import source: " + str(path))
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def import_v2_module():
    return import_source(
        C6_V2_HARNESS,
        "_ekb_c6_v4_frozen_v2_engine",
    )


def find_chunked_file(reg_id: str) -> Path:
    matches = list(
        STAGE4_ROOT.glob(f"{reg_id}/json/*_chunked.json")
    )
    if len(matches) != 1:
        raise RuntimeError(
            f"{reg_id}: expected exactly one Stage4 file, got {len(matches)}"
        )
    return matches[0]


def state_path_for(reg_id: str) -> Path:
    return STATES_DIR / (reg_id + ".json")


def combined_state_digest() -> str:
    rows = []
    for path in sorted(STATES_DIR.glob("*.json")):
        rows.append(path.name + " " + digest(path))
    return text_digest("\n".join(rows) + ("\n" if rows else ""))


class PlanningCP:
    """
    Body-discarding local planner.

    It records only hashes/sizes and deterministic synthetic hierarchy IDs,
    so building the 5,966-row V4 manifest does not retain hundreds of MiB.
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
        body = str(body)
        page_id = f"V4PLAN:{self.reg_id}:{self.counter:05d}"

        self.rows.append(
            {
                "reg_id": self.reg_id,
                "operation_key": str(operation_key),
                "title": str(title),
                "parent_id": str(parent_id),
                "page_id": page_id,
                "body_sha256": text_digest(body),
                "body_utf8_bytes": len(body.encode("utf-8")),
                "body_chars": len(body),
            }
        )
        return (page_id, "created")


class BodyCaptureCP:
    def __init__(self, wanted_title: str):
        self.wanted_title = wanted_title
        self.counter = 0
        self.body: str | None = None
        self.title: str | None = None
        self.parent_id: str | None = None

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        page_id = f"V4OLD:{self.counter:05d}"
        title = str(title)

        if title == self.wanted_title:
            if self.body is not None:
                raise RuntimeError(
                    "Prepatch capture saw target title more than once"
                )
            self.body = str(body)
            self.title = title
            self.parent_id = str(parent_id)

        return (page_id, "created")


class NoBypassClient:
    def create_or_update_page(self, *args, **kwargs):
        raise AssertionError(
            "publish_regulation bypassed the supplied V4 control plane"
        )


def load_d6_oracle() -> tuple[
    dict[tuple[str, str], dict[str, Any]],
    set[str],
]:
    rows = load_jsonl(D6_TARGET)
    parents = {}
    children = set()

    for row in rows:
        key = (
            str(row["reg_id"]),
            str(row["parent_visible_title"]),
        )
        if key in parents:
            raise RuntimeError("Duplicate D6 parent identity: " + repr(key))
        parents[key] = row

        for child in row["children"]:
            title = str(child["visible_title"])
            if title in children:
                raise RuntimeError(
                    "Duplicate D6 child title: " + repr(title)
                )
            children.add(title)

    if len(parents) != EXPECTED_OVERSIZED_PARENTS:
        raise RuntimeError("D6 must contain exactly 8 oversized parents")
    if len(children) != EXPECTED_NEW_CHILDREN:
        raise RuntimeError("D6 must contain exactly 56 Part children")

    return parents, children


def build_v4_manifest_base(
    current_module,
) -> tuple[
    list[dict[str, Any]],
    dict[str, list[dict[str, Any]]],
    dict[tuple[str, str], dict[str, Any]],
]:
    old_rows = load_jsonl(C5_V2_MANIFEST)
    if len(old_rows) != EXPECTED_OLD_OPS:
        raise RuntimeError("C5-V2 manifest no longer has 5,910 rows")

    old_by_title = {}
    for row in old_rows:
        title = str(row["title"])
        if title in old_by_title:
            raise RuntimeError("C5-V2 global title duplicate: " + title)
        old_by_title[title] = row

    d6_parents, d6_children = load_d6_oracle()
    d6_parent_titles = {
        title
        for (_, title) in d6_parents
    }

    manifest: list[dict[str, Any]] = []
    manifest_by_reg: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen_titles = set()
    new_child_seen = set()
    normal_existing = 0
    max_body = 0

    stage4_files = sorted(
        STAGE4_ROOT.glob("*/json/*_chunked.json")
    )
    if len(stage4_files) != EXPECTED_DOCS:
        raise RuntimeError(
            f"Expected 256 Stage4 files, got {len(stage4_files)}"
        )

    for index, path in enumerate(stage4_files, start=1):
        reg_id = path.parents[1].name
        cp = PlanningCP(reg_id)

        result = current_module.publish_regulation(
            reg_id=reg_id,
            json_chunked_path=path,
            client=NoBypassClient(),
            root_page_id=ROOT_PAGE_ID,
            control_plane=cp,
        )

        if int(result.get("failed", 0)) != 0:
            raise RuntimeError(
                f"Local V4 planning failed for {reg_id}: {result!r}"
            )

        for planned in cp.rows:
            title = planned["title"]

            if title in seen_titles:
                raise RuntimeError(
                    "Current production global title duplicate: "
                    + repr(title)
                )
            seen_titles.add(title)

            max_body = max(
                max_body,
                int(planned["body_utf8_bytes"]),
            )

            if title in old_by_title:
                row = copy.deepcopy(old_by_title[title])
                row["body_sha256"] = planned["body_sha256"]
                row["body_utf8_bytes"] = planned["body_utf8_bytes"]
                row["body_chars"] = planned["body_chars"]
                row["planner_operation_key_v4"] = planned["operation_key"]
                row["planner_parent_id_v4"] = planned["parent_id"]
                row["v4_origin"] = "C5_EXISTING_TITLE"

                if title not in d6_parent_titles:
                    if (
                        str(old_by_title[title].get("body_sha256") or "")
                        != planned["body_sha256"]
                    ):
                        raise RuntimeError(
                            "Non-oversized existing body changed since C5: "
                            + repr(title)
                        )
                    normal_existing += 1
                else:
                    oracle = d6_parents[(reg_id, title)]
                    if (
                        planned["body_sha256"]
                        != oracle["target_parent_body_sha256"]
                        or planned["body_utf8_bytes"]
                        != oracle["target_parent_body_utf8_bytes"]
                    ):
                        raise RuntimeError(
                            "Oversized parent does not match D6 oracle: "
                            + repr(title)
                        )

            else:
                if title not in d6_children:
                    raise RuntimeError(
                        "New post-patch title is not a D6 shard child: "
                        + repr(title)
                    )

                new_child_seen.add(title)

                expected_child = None
                for parent in d6_parents.values():
                    for child in parent["children"]:
                        if child["visible_title"] == title:
                            expected_child = child
                            break
                    if expected_child is not None:
                        break

                if expected_child is None:
                    raise RuntimeError(
                        "Could not resolve D6 oracle for child " + repr(title)
                    )

                if (
                    planned["body_sha256"]
                    != expected_child["body_sha256"]
                    or planned["body_utf8_bytes"]
                    != expected_child["body_utf8_bytes"]
                ):
                    raise RuntimeError(
                        "Shard child body does not match D6 oracle: "
                        + repr(title)
                    )

                row = {
                    "schema_version": 4,
                    "reg_id": reg_id,
                    "title": title,
                    "title_length": len(title),
                    "body_sha256": planned["body_sha256"],
                    "body_utf8_bytes": planned["body_utf8_bytes"],
                    "body_chars": planned["body_chars"],
                    "rollout_action": "CREATE",
                    "existing_page_id": None,
                    "current_version": None,
                    "desired_parent_page_id": None,
                    "parent_ref_type": "RUNTIME_SUCCESS_PARENT",
                    "operation_key": planned["operation_key"],
                    "planner_operation_key_v4": planned["operation_key"],
                    "planner_parent_id_v4": planned["parent_id"],
                    "composite_operation_key":
                        reg_id + "::" + title,
                    "v4_origin": "D6_DERIVED_SHARD_CHILD",
                }

            manifest.append(row)
            manifest_by_reg[reg_id].append(row)

        if index % 50 == 0 or index == len(stage4_files):
            print(
                f"planned {index}/{len(stage4_files)}; "
                f"manifest_rows={len(manifest)}"
            )

    checks = {
        "manifest_5966": len(manifest) == EXPECTED_NEW_OPS,
        "documents_256": len(manifest_by_reg) == EXPECTED_DOCS,
        "titles_unique": len(seen_titles) == EXPECTED_NEW_OPS,
        "normal_existing_5902": normal_existing == 5902,
        "new_children_56": new_child_seen == d6_children,
        "all_bodies_lte_4MiB": max_body <= BODY_LIMIT,
    }

    if not all(checks.values()):
        raise RuntimeError(
            "V4 local manifest base checks failed: " + repr(checks)
        )

    return manifest, manifest_by_reg, d6_parents


def finalize_special_32017_update(
    manifest_rows: list[dict[str, Any]],
    *,
    page_id: str,
    current_version: int,
    parent_title: str,
) -> None:
    matches = [
        row
        for row in manifest_rows
        if row["reg_id"] == REG_32017
        and row["title"] == parent_title
    ]

    if len(matches) != 1:
        raise RuntimeError(
            "Expected exactly one V4 32017 oversized parent row"
        )

    row = matches[0]

    if row.get("rollout_action") != "CREATE":
        raise RuntimeError(
            "32017 oversized parent was not CREATE in historical C5 manifest"
        )

    row["rollout_action"] = "UPDATE_EXISTING_C4F"
    row["existing_page_id"] = str(page_id)
    row["current_version"] = int(current_version)
    row["v4_origin"] = "PREVIOUSLY_CREATED_OVERSIZED_PARENT_UPDATE"


def manifest_maps(
    manifest_rows: list[dict[str, Any]],
) -> tuple[
    dict[str, list[dict[str, Any]]],
    dict[str, dict[str, Any]],
]:
    by_reg: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_title = {}

    for row in manifest_rows:
        by_reg[row["reg_id"]].append(row)

        if row["title"] in by_title:
            raise RuntimeError(
                "Duplicate V4 global title " + repr(row["title"])
            )
        by_title[row["title"]] = row

    return by_reg, by_title


def build_v4_batches(
    manifest_by_reg: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    payload = load_json(C5_V2_BATCHES)
    old_batches = payload.get("batches") or []

    if len(old_batches) != EXPECTED_BATCHES:
        raise RuntimeError("Historical C5 batches no longer contain 13 batches")

    seen = []
    batches = []

    for old in old_batches:
        reg_ids = list(old["reg_ids"])
        seen.extend(reg_ids)

        planned_mutations = sum(
            1
            for reg_id in reg_ids
            for row in manifest_by_reg[reg_id]
            if row["rollout_action"]
            in {"CREATE", "UPDATE_EXISTING_C4F"}
        )

        batches.append(
            {
                "batch_index": int(old["batch_index"]),
                "reg_ids": reg_ids,
                "planned_mutations": planned_mutations,
            }
        )

    if (
        len(seen) != EXPECTED_DOCS
        or len(set(seen)) != EXPECTED_DOCS
        or set(seen) != set(manifest_by_reg)
    ):
        raise RuntimeError(
            "Historical batch reg_id surface is not exact for V4"
        )

    return batches


def build_progress(
    v2,
    manifest_by_reg: dict[str, list[dict[str, Any]]],
    batches: list[dict[str, Any]],
) -> dict[str, Any]:
    docs = {}
    total_success = 0
    total_failed = 0
    total_exhausted = 0
    total_state_ops = 0

    for reg_id in sorted(manifest_by_reg):
        anatomy = v2.state_anatomy(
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
        "schema_version": 4,
        "updated_at_utc": now_utc(),
        "documents_total": len(manifest_by_reg),
        "documents_complete": completed_docs,
        "logical_operations_total": EXPECTED_NEW_OPS,
        "state_operations_present": total_state_ops,
        "success_operations": total_success,
        "failed_operations": total_failed,
        "exhausted_operations": total_exhausted,
        "completed_batches": completed_batches,
        "completed_batch_count": len(completed_batches),
        "document_states": docs,
        "combined_state_digest": combined_state_digest(),
    }


def find_state_row_by_title(
    state: dict[str, Any],
    title: str,
) -> tuple[str, dict[str, Any]]:
    operations = state.get("operations") or {}
    matches = [
        (key, row)
        for key, row in operations.items()
        if isinstance(row, dict)
        and str(row.get("title") or "") == title
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one state row for {title!r}, got {len(matches)}"
        )

    return matches[0]


def response_json(response) -> Any:
    try:
        return response.json()
    except Exception:
        return None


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
        "title": str(payload.get("title") or ""),
        "space_id": str(payload.get("spaceId") or ""),
        "status": str(payload.get("status") or ""),
        "parent_id": (
            None
            if payload.get("parentId") is None
            else str(payload.get("parentId"))
        ),
        "storage_value": (
            storage.get("value")
            if isinstance(storage, dict)
            else None
        ),
        "version": (
            version.get("number")
            if isinstance(version, dict)
            else None
        ),
    }


def get_page(session, page_id: str) -> dict[str, Any]:
    response = session.get(
        TARGET_URL + "/api/v2/pages/" + str(page_id),
        params={"body-format": "storage"},
        timeout=30,
    )
    if response.status_code != 200:
        response.raise_for_status()

    page = page_summary(response_json(response))
    if page is None:
        raise RuntimeError("Invalid PageSingle for page " + str(page_id))
    return page


def search_exact_title(
    session,
    title: str,
) -> list[dict[str, Any]]:
    response = session.get(
        TARGET_URL + "/api/v2/pages",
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

    return [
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


def capture_prepatch_32017_body(
    parent_title: str,
) -> str:
    old_module = import_source(
        PREPATCH_PRODUCTION,
        "_ekb_c6_v4_prepatch_confluencer",
    )
    capture = BodyCaptureCP(parent_title)

    result = old_module.publish_regulation(
        reg_id=REG_32017,
        json_chunked_path=find_chunked_file(REG_32017),
        client=NoBypassClient(),
        root_page_id=ROOT_PAGE_ID,
        control_plane=capture,
    )

    if int(result.get("failed", 0)) != 0:
        raise RuntimeError(
            "Prepatch 32017 local body reconstruction failed"
        )
    if capture.body is None:
        raise RuntimeError(
            "Could not capture prepatch 32017 Annex I body"
        )

    return capture.body


def migrate_two_states(
    *,
    parent_32017: str,
    parent_32018: str,
    remote_32017_page_id: str,
) -> dict[str, Any]:
    for path in [
        STATE_BACKUP_32017,
        STATE_BACKUP_32018,
        PROGRESS_BACKUP,
        JOURNAL_BACKUP,
        V4_META,
    ]:
        if path.exists():
            raise RuntimeError(
                "V4 single-use artifact already exists: "
                + str(path.relative_to(ROOT))
            )

    shutil.copy2(STATE_32017, STATE_BACKUP_32017)
    shutil.copy2(STATE_32018, STATE_BACKUP_32018)
    shutil.copy2(PROGRESS_PATH, PROGRESS_BACKUP)
    shutil.copy2(JOURNAL_PATH, JOURNAL_BACKUP)

    before_32017_sha = digest(STATE_32017)
    before_32018_sha = digest(STATE_32018)

    state17 = load_json(STATE_32017)
    state18 = load_json(STATE_32018)

    key17, row17 = find_state_row_by_title(
        state17,
        parent_32017,
    )
    key18, row18 = find_state_row_by_title(
        state18,
        parent_32018,
    )

    if row17.get("status") != "SUCCESS":
        raise RuntimeError(
            "32017 Annex I must be SUCCESS before V4 rearm"
        )
    if str(row17.get("page_id") or "") != str(remote_32017_page_id):
        raise RuntimeError(
            "32017 state page_id differs from remote certified page"
        )

    if row18.get("status") != "EXHAUSTED":
        raise RuntimeError(
            "32018 Annex I must be EXHAUSTED before V4 rearm"
        )
    if row18.get("page_id") not in {None, ""}:
        raise RuntimeError(
            "32018 exhausted Annex unexpectedly has page_id"
        )

    row17["status"] = "FAILED"
    row17["attempts"] = 0
    row17["last_http_status"] = None
    row17["last_error"] = None
    row17["action"] = None
    # Preserve the already-real page_id intentionally. The control plane
    # will rewrite the row to SUCCESS with the same ID after the guarded PUT.

    row18["status"] = "FAILED"
    row18["attempts"] = 0
    row18["page_id"] = None
    row18["last_http_status"] = None
    row18["last_error"] = None
    row18["action"] = None

    state17["operations"][key17] = row17
    state18["operations"][key18] = row18

    atomic_write_json(STATE_32017, state17)
    atomic_write_json(STATE_32018, state18)

    return {
        "32017": {
            "operation_key": key17,
            "pre_sha256": before_32017_sha,
            "backup_sha256": digest(STATE_BACKUP_32017),
            "post_sha256": digest(STATE_32017),
            "transition": "SUCCESS_TO_FAILED_ATTEMPTS_0_PRESERVE_PAGE_ID",
        },
        "32018": {
            "operation_key": key18,
            "pre_sha256": before_32018_sha,
            "backup_sha256": digest(STATE_BACKUP_32018),
            "post_sha256": digest(STATE_32018),
            "transition": "EXHAUSTED_TO_FAILED_ATTEMPTS_0",
        },
        "progress_backup_sha256": digest(PROGRESS_BACKUP),
        "journal_backup_sha256": digest(JOURNAL_BACKUP),
    }


def eligible_operation_count(
    state_path: Path,
    manifest_rows: list[dict[str, Any]],
) -> int:
    expected_titles = {
        row["title"]
        for row in manifest_rows
        if row["rollout_action"]
        in {"CREATE", "UPDATE_EXISTING_C4F"}
    }

    if not state_path.exists():
        return len(expected_titles)

    state = load_json(state_path)
    operations = state.get("operations") or {}

    success_titles = {
        str(row.get("title") or "")
        for row in operations.values()
        if isinstance(row, dict)
        and row.get("status") == "SUCCESS"
    }

    return len(expected_titles - success_titles)


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C6-V4 — GUARDED SHARDED-ANNEX CONTINUATION "
        "OF REAL CONFLUENCE ROLLOUT"
    )
    print("=" * 120)

    script_path = Path(__file__).resolve()
    script_sha = digest(script_path)
    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S.%fZ"
    )

    evidence = {
        "phase": "P1-07C6-V4",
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
        "migration": None,
        "local_state_migration_applied": False,
        "error": None,
        "secrets": {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        },
    }

    import requests

    original_request = requests.sessions.Session.request
    network_requests: list[dict[str, Any]] = []
    mutation_attempts: list[dict[str, Any]] = []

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
            mutation_attempts.append({**row, "blocked": True})
            raise AssertionError(
                "P1-07C6-V4 globally blocks DELETE/PATCH"
            )

        mutation_row = None

        if method_upper == "POST":
            if cleaned != TARGET_URL + "/api/v2/pages":
                mutation_attempts.append({**row, "blocked": True})
                raise AssertionError(
                    "V4 POST URL blocked: " + cleaned
                )

            payload = kwargs.get("json") or {}
            title = str(payload.get("title") or "")
            body = str(
                ((payload.get("body") or {}).get("value"))
                if isinstance(payload, dict)
                else ""
            )
            body_bytes = len(body.encode("utf-8"))

            if title not in create_titles_global:
                mutation_attempts.append(
                    {**row, "title": title, "blocked": True}
                )
                raise AssertionError(
                    "V4 POST title not in exact CREATE allowlist: "
                    + repr(title)
                )

            if len(title) > 255:
                mutation_attempts.append(
                    {
                        **row,
                        "title": title,
                        "title_length": len(title),
                        "blocked": True,
                    }
                )
                raise AssertionError(
                    "V4 POST title exceeds 255 chars"
                )

            if body_bytes > BODY_LIMIT:
                mutation_attempts.append(
                    {
                        **row,
                        "title": title,
                        "body_utf8_bytes": body_bytes,
                        "blocked": True,
                    }
                )
                raise AssertionError(
                    "V4 POST body exceeds 4 MiB application limit"
                )

            mutation_row = {
                **row,
                "title": title,
                "title_length": len(title),
                "body_chars": len(body),
                "body_utf8_bytes": body_bytes,
                "body_sha256": text_digest(body),
            }
            mutation_attempts.append(mutation_row)

        elif method_upper == "PUT":
            prefix = TARGET_URL + "/api/v2/pages/"
            if not cleaned.startswith(prefix):
                mutation_attempts.append({**row, "blocked": True})
                raise AssertionError(
                    "V4 PUT URL blocked: " + cleaned
                )

            page_id = cleaned[len(prefix):]
            payload = kwargs.get("json") or {}
            title = str(payload.get("title") or "")
            body = str(
                ((payload.get("body") or {}).get("value"))
                if isinstance(payload, dict)
                else ""
            )
            body_bytes = len(body.encode("utf-8"))

            if (
                "/" in page_id
                or update_title_to_page.get(title) != page_id
            ):
                mutation_attempts.append(
                    {
                        **row,
                        "title": title,
                        "page_id": page_id,
                        "blocked": True,
                    }
                )
                raise AssertionError(
                    "V4 PUT title/page mapping not allowlisted"
                )

            if len(title) > 255:
                mutation_attempts.append(
                    {
                        **row,
                        "title": title,
                        "page_id": page_id,
                        "title_length": len(title),
                        "blocked": True,
                    }
                )
                raise AssertionError(
                    "V4 PUT title exceeds 255 chars"
                )

            if body_bytes > BODY_LIMIT:
                mutation_attempts.append(
                    {
                        **row,
                        "title": title,
                        "page_id": page_id,
                        "body_utf8_bytes": body_bytes,
                        "blocked": True,
                    }
                )
                raise AssertionError(
                    "V4 PUT body exceeds 4 MiB application limit"
                )

            mutation_row = {
                **row,
                "title": title,
                "page_id": page_id,
                "title_length": len(title),
                "body_chars": len(body),
                "body_utf8_bytes": body_bytes,
                "body_sha256": text_digest(body),
            }
            mutation_attempts.append(mutation_row)

        elif method_upper != "GET":
            mutation_attempts.append({**row, "blocked": True})
            raise AssertionError(
                "V4 blocks unsupported method " + method_upper
            )

        response = original_request(
            session,
            method,
            url,
            *args,
            **kwargs,
        )

        if mutation_row is not None:
            mutation_row["http_status"] = response.status_code
            mutation_row["retry_after"] = response.headers.get(
                "Retry-After"
            )
            mutation_row["rate_limit_near"] = response.headers.get(
                "X-RateLimit-NearLimit"
            )

            if response.status_code != 200:
                try:
                    mutation_row["error_json"] = response.json()
                except Exception:
                    mutation_row["error_json"] = None
                    mutation_row["error_text"] = str(
                        response.text
                    )[:1000]

                print(
                    "[C6-V4 HTTP ERROR DETAIL]",
                    "method=", method_upper,
                    "status=", response.status_code,
                    "title=", repr(mutation_row.get("title")),
                    "body_utf8_bytes=",
                    mutation_row.get("body_utf8_bytes"),
                )
                if mutation_row.get("error_json") is not None:
                    print(
                        "[C6-V4 HTTP ERROR JSON]",
                        json.dumps(
                            mutation_row["error_json"],
                            ensure_ascii=False,
                            sort_keys=True,
                        ),
                    )

        return response

    requests.sessions.Session.request = guarded_request

    protected_paths = list(EXPECTED_HASHES)
    protected_before = {
        str(path): path.read_bytes()
        for path in protected_paths
    }

    v2 = None

    try:
        print()
        print("1. ACKNOWLEDGEMENTS / FROZEN CHAIN")
        print("-" * 120)

        for name, expected in ACKS.items():
            actual = os.environ.get(name, "")
            passed = actual == expected
            print(name + ":", "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Missing acknowledgement " + name + "=YES"
                )

        for path, expected_sha in EXPECTED_HASHES.items():
            actual_sha = digest(path)
            passed = actual_sha == expected_sha
            print(
                path.relative_to(ROOT),
                "PASS" if passed else "FAIL",
            )
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: "
                    + str(path.relative_to(ROOT))
                    + " actual="
                    + actual_sha
                )

        if COMPLETED_PATH.exists():
            raise RuntimeError(
                "COMPLETED.json already exists; V4 is continuation-only"
            )

        for path in [
            V4_MANIFEST,
            V4_BATCHES,
            V4_META,
            PROGRESS_BACKUP,
            JOURNAL_BACKUP,
            STATE_BACKUP_32017,
            STATE_BACKUP_32018,
        ]:
            if path.exists():
                raise RuntimeError(
                    "V4 single-use artifact already exists: "
                    + str(path.relative_to(ROOT))
                )

        d8 = load_json(D8_V3_EVIDENCE)
        d8_checks = d8.get("checks") or {}
        d8_green = (
            d8.get("status") == "GREEN"
            and d8.get("classification")
            == "DISTINCT_POST_PATCH_OVERSIZED_ANNEX_SHARDING_BEHAVIORAL_GREEN_V3"
            and bool(d8_checks)
            and all(value is True for value in d8_checks.values())
            and d8.get("production_sha256")
            == EXPECTED_HASHES[PRODUCTION]
        )
        print("D8-V3 semantic GREEN:", "PASS" if d8_green else "FAIL")
        if not d8_green:
            raise RuntimeError("D8-V3 semantic GREEN gate failed")

        current_progress = load_json(PROGRESS_PATH)
        progress_gate = (
            current_progress.get("logical_operations_total") == 5910
            and current_progress.get("documents_complete") == 138
            and current_progress.get("success_operations") == 4422
            and current_progress.get("failed_operations") == 0
            and current_progress.get("exhausted_operations") == 1
            and current_progress.get("combined_state_digest")
            == combined_state_digest()
        )
        print("current C6 partial progress exact:", "PASS" if progress_gate else "FAIL")
        if not progress_gate:
            raise RuntimeError(
                "Current C6 progress/state surface changed"
            )

        evidence["checks"]["frozen_chain_green"] = True
        evidence["checks"]["current_partial_138_4422_0_1_green"] = True

        print()
        print("2. LOCAL RECONSTRUCTION OF V4 5,966-PAGE MANIFEST")
        print("-" * 120)

        v2 = import_v2_module()
        current_module = importlib.import_module(
            "modules.confluencer"
        )

        manifest_rows, manifest_by_reg_base, d6_parents = (
            build_v4_manifest_base(current_module)
        )

        parent_32017 = next(
            title
            for (reg_id, title) in d6_parents
            if reg_id == REG_32017
        )
        parent_32018 = next(
            title
            for (reg_id, title) in d6_parents
            if reg_id == REG_32018
        )

        old_manifest = load_jsonl(C5_V2_MANIFEST)
        old_by_reg: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in old_manifest:
            old_by_reg[row["reg_id"]].append(row)

        old17 = v2.state_anatomy(
            STATE_32017,
            old_by_reg[REG_32017],
        )
        old18 = v2.state_anatomy(
            STATE_32018,
            old_by_reg[REG_32018],
        )

        current_state_checks = {
            "32017_old_ops_12_all_success": (
                old17["operation_count"] == 12
                and old17["expected_operation_count"] == 12
                and old17["success"] == 12
                and old17["all_success"]
            ),
            "32018_old_ops_12_11_success_1_exhausted": (
                old18["operation_count"] == 12
                and old18["expected_operation_count"] == 12
                and old18["success"] == 11
                and old18["failed"] == 0
                and old18["exhausted"] == 1
            ),
        }

        for name, passed in current_state_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(current_state_checks.values()):
            raise RuntimeError(
                "Affected historical state anatomy changed"
            )

        state17 = load_json(STATE_32017)
        state18 = load_json(STATE_32018)
        _, row17 = find_state_row_by_title(
            state17,
            parent_32017,
        )
        _, row18 = find_state_row_by_title(
            state18,
            parent_32018,
        )

        page17_id = str(row17.get("page_id") or "")
        if not page17_id:
            raise RuntimeError(
                "32017 Annex I SUCCESS row has no page_id"
            )

        if row18.get("status") != "EXHAUSTED":
            raise RuntimeError(
                "32018 target row is no longer EXHAUSTED"
            )

        evidence["checks"]["local_v4_manifest_base_green"] = True
        evidence["checks"]["affected_state_anatomy_green"] = True

        print()
        print("3. ENVIRONMENT / AUTH + READ-ONLY REMOTE SHARD PREFLIGHT")
        print("-" * 120)

        url = os.environ.get(
            "EKB_CONFLUENCE_URL",
            "",
        ).strip().rstrip("/")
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
            "fresh_token_present": bool(password),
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
            raise RuntimeError(
                "Confluence authentication failed"
            )

        remote_parent_inventory = {}
        for (reg_id, title), target in sorted(
            d6_parents.items()
        ):
            matches = search_exact_title(
                session,
                title,
            )
            remote_parent_inventory[reg_id] = {
                "title": title,
                "matches": matches,
            }

            expected_count = 1 if reg_id == REG_32017 else 0
            print(
                reg_id,
                "parent exact-title matches:",
                len(matches),
                "expected:",
                expected_count,
            )

            if len(matches) != expected_count:
                raise RuntimeError(
                    f"{reg_id}: oversized parent remote count changed"
                )

        remote17_match = (
            remote_parent_inventory[REG_32017]["matches"][0]
        )
        if remote17_match["id"] != page17_id:
            raise RuntimeError(
                "32017 remote exact-title page_id differs from checkpoint"
            )

        page17 = get_page(
            session,
            page17_id,
        )

        if (
            page17["title"] != parent_32017
            or page17["space_id"] != TARGET_SPACE_ID
            or page17["status"] != "current"
        ):
            raise RuntimeError(
                "32017 existing Annex remote identity invariant failed"
            )

        state17_parent_id = str(row17.get("parent_id") or "")
        if page17["parent_id"] != state17_parent_id:
            raise RuntimeError(
                "32017 remote parent differs from persisted runtime parent"
            )

        if not isinstance(page17["version"], int):
            raise RuntimeError(
                "32017 existing Annex current version is not int"
            )

        old17_body = capture_prepatch_32017_body(
            parent_32017,
        )

        if not isinstance(page17.get("storage_value"), str):
            raise RuntimeError(
                "32017 remote storage body missing"
            )

        if (
            v2.strict_tokens(page17["storage_value"])
            != v2.strict_tokens(old17_body)
        ):
            raise RuntimeError(
                "32017 remote body is no longer the certified prepatch monolith"
            )

        child_titles = sorted(
            {
                str(child["visible_title"])
                for target in d6_parents.values()
                for child in target["children"]
            }
        )

        if len(child_titles) != EXPECTED_NEW_CHILDREN:
            raise RuntimeError("D6 child title count changed")

        for index, title in enumerate(
            child_titles,
            start=1,
        ):
            matches = search_exact_title(
                session,
                title,
            )
            if matches:
                raise RuntimeError(
                    "Shard child title already exists remotely: "
                    + repr(title)
                )

            if index % 10 == 0 or index == len(child_titles):
                print(
                    "Part title absence preflight:",
                    str(index) + "/" + str(len(child_titles)),
                )

        finalize_special_32017_update(
            manifest_rows,
            page_id=page17_id,
            current_version=page17["version"],
            parent_title=parent_32017,
        )

        manifest_by_reg, manifest_by_title = (
            manifest_maps(manifest_rows)
        )

        counts = Counter(
            row["rollout_action"]
            for row in manifest_rows
        )

        manifest_checks = {
            "rows_5966":
                len(manifest_rows) == EXPECTED_NEW_OPS,
            "create_5961":
                counts["CREATE"] == EXPECTED_NEW_CREATE,
            "update_4":
                counts["UPDATE_EXISTING_C4F"]
                == EXPECTED_NEW_UPDATE,
            "adopt_1":
                counts["ADOPT_EXISTING_C4F"]
                == EXPECTED_NEW_ADOPT,
            "titles_unique":
                len(manifest_by_title) == EXPECTED_NEW_OPS,
            "documents_256":
                len(manifest_by_reg) == EXPECTED_DOCS,
            "special_update_page_not_old_three":
                page17_id not in OLD_UPDATE_PAGE_IDS,
        }

        for name, passed in manifest_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(manifest_checks.values()):
            raise RuntimeError(
                "Final V4 manifest checks failed: "
                + repr(manifest_checks)
            )

        batches = build_v4_batches(
            manifest_by_reg,
        )

        create_titles_global.update(
            row["title"]
            for row in manifest_rows
            if row["rollout_action"] == "CREATE"
        )
        update_title_to_page.update(
            {
                row["title"]: str(row["existing_page_id"])
                for row in manifest_rows
                if row["rollout_action"]
                == "UPDATE_EXISTING_C4F"
            }
        )

        if set(update_title_to_page.values()) != (
            OLD_UPDATE_PAGE_IDS | {page17_id}
        ):
            raise RuntimeError(
                "V4 exact four-page PUT allowlist mismatch"
            )

        evidence["remote_preflight"] = {
            "oversized_parent_inventory":
                remote_parent_inventory,
            "part_titles_absent": len(child_titles),
            "32017_existing_page_id": page17_id,
            "32017_existing_version": page17["version"],
            "32017_existing_parent_id": page17["parent_id"],
            "32017_prepatch_body_sha256":
                text_digest(old17_body),
            "32017_remote_storage_sha256":
                text_digest(page17["storage_value"]),
        }
        evidence["checks"]["environment_auth_green"] = True
        evidence["checks"]["remote_8_parent_inventory_green"] = True
        evidence["checks"]["remote_56_part_titles_absent_green"] = True
        evidence["checks"]["32017_remote_monolith_exact_green"] = True
        evidence["checks"]["final_v4_manifest_counts_green"] = True

        print()
        print("4. WRITE IMMUTABLE V4 MANIFEST/BATCHES + GUARDED STATE MIGRATION")
        print("-" * 120)

        write_jsonl_once(
            V4_MANIFEST,
            manifest_rows,
        )
        write_json_once(
            V4_BATCHES,
            {
                "schema_version": 4,
                "target_operations": EXPECTED_NEW_OPS,
                "batches": batches,
            },
        )

        print("V4 manifest SHA256:", digest(V4_MANIFEST))
        print("V4 batches SHA256:", digest(V4_BATCHES))

        migration = migrate_two_states(
            parent_32017=parent_32017,
            parent_32018=parent_32018,
            remote_32017_page_id=page17_id,
        )
        evidence["local_state_migration_applied"] = True

        post_migration_progress = build_progress(
            v2,
            manifest_by_reg,
            batches,
        )

        migration_progress_checks = {
            "docs_complete_137":
                post_migration_progress["documents_complete"] == 137,
            "success_4421":
                post_migration_progress["success_operations"] == 4421,
            "failed_2":
                post_migration_progress["failed_operations"] == 2,
            "exhausted_0":
                post_migration_progress["exhausted_operations"] == 0,
            "target_5966":
                post_migration_progress["logical_operations_total"]
                == EXPECTED_NEW_OPS,
        }

        for name, passed in migration_progress_checks.items():
            print(
                "post-migration " + name + ":",
                "PASS" if passed else "FAIL",
            )

        if not all(migration_progress_checks.values()):
            raise RuntimeError(
                "Unexpected post-migration progress anatomy: "
                + repr(post_migration_progress)
            )

        atomic_write_json(
            PROGRESS_PATH,
            post_migration_progress,
        )

        migrated_at = now_utc()
        append_journal(
            {
                "event":
                    "LOCAL_STATE_SHARDED_ANNEX_CONTINUATION_MIGRATION_V4",
                "at_utc": migrated_at,
                "reason": (
                    "D8-V3 certified 5,966 target; update already-created "
                    "32017R1486 ANNEX I in place and rearm absent "
                    "32018R0688 ANNEX I; preserve all other SUCCESS rows"
                ),
                "32017": migration["32017"],
                "32018": migration["32018"],
                "remote_write": False,
            }
        )

        meta = {
            "schema_version": 4,
            "script_sha256": script_sha,
            "created_at_utc": migrated_at,
            "production_sha256": digest(PRODUCTION),
            "d8_v3_evidence_sha256": digest(D8_V3_EVIDENCE),
            "historical_progress_sha256":
                EXPECTED_HASHES[PROGRESS_PATH],
            "historical_journal_sha256":
                EXPECTED_HASHES[JOURNAL_PATH],
            "v4_manifest_sha256": digest(V4_MANIFEST),
            "v4_batches_sha256": digest(V4_BATCHES),
            "target_operations": EXPECTED_NEW_OPS,
            "target_create": EXPECTED_NEW_CREATE,
            "target_update": EXPECTED_NEW_UPDATE,
            "target_adopt": EXPECTED_NEW_ADOPT,
            "32017_parent_title": parent_32017,
            "32017_page_id": page17_id,
            "32017_pre_migration_state_sha256":
                migration["32017"]["pre_sha256"],
            "32017_backup_sha256":
                migration["32017"]["backup_sha256"],
            "32018_parent_title": parent_32018,
            "32018_pre_migration_state_sha256":
                migration["32018"]["pre_sha256"],
            "32018_backup_sha256":
                migration["32018"]["backup_sha256"],
            "progress_backup_sha256":
                migration["progress_backup_sha256"],
            "journal_backup_sha256":
                migration["journal_backup_sha256"],
            "post_migration_progress_sha256":
                digest(PROGRESS_PATH),
            "post_migration_combined_state_digest":
                combined_state_digest(),
        }

        write_json_once(
            V4_META,
            meta,
        )

        evidence["migration"] = migration
        evidence["checks"]["guarded_two_state_migration_green"] = True
        evidence["checks"]["post_migration_137_4421_2_0_green"] = True
        evidence["checks"]["immutable_v4_manifest_batches_meta_written"] = True

        print("V4 continuation meta SHA256:", digest(V4_META))
        print(
            "progress before network mutations: docs "
            + str(post_migration_progress["documents_complete"])
            + "/"
            + str(EXPECTED_DOCS)
            + ", SUCCESS "
            + str(post_migration_progress["success_operations"])
            + "/"
            + str(EXPECTED_NEW_OPS)
        )

        print()
        print("5. AUTO-RUN ALL 13 BATCHES AGAINST V4 MANIFEST")
        print("-" * 120)

        publish_regulation = current_module.publish_regulation
        control_cls = current_module.PublicationControlPlane

        stop_requested = False

        for batch in batches:
            batch_index = int(batch["batch_index"])
            reg_ids = list(batch["reg_ids"])
            evidence["batches_started"].append(batch_index)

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

            for doc_position, reg_id in enumerate(
                reg_ids,
                start=1,
            ):
                rows = manifest_by_reg[reg_id]
                state_path = state_path_for(reg_id)

                v2.seed_aifmd_adopt_if_needed(
                    reg_id=reg_id,
                    state_path=state_path,
                    manifest_rows=rows,
                )

                before = v2.state_anatomy(
                    state_path,
                    rows,
                )

                if before["all_success"]:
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

                eligible = eligible_operation_count(
                    state_path,
                    rows,
                )

                if eligible <= 0:
                    raise RuntimeError(
                        f"{reg_id}: non-GREEN anatomy but zero eligible operations"
                    )

                evidence["documents_attempted"].append(
                    reg_id
                )

                delegate = v2.RealRolloutDelegate(
                    session=session,
                    base_url=url,
                    reg_id=reg_id,
                    state_path=state_path,
                    manifest_by_title={
                        row["title"]: row
                        for row in rows
                    },
                    create_titles=create_titles_global,
                    allowed_update_page_ids=set(
                        update_title_to_page.values()
                    ),
                )

                cp = control_cls(
                    client=delegate,
                    state_path=state_path,
                    max_pages=eligible,
                    max_retries=2,
                    dry_run=False,
                )

                print(
                    "  "
                    + reg_id
                    + " "
                    + str(doc_position)
                    + "/"
                    + str(len(reg_ids))
                    + " ops="
                    + str(len(rows))
                    + " eligible="
                    + str(eligible)
                )

                try:
                    result = publish_regulation(
                        reg_id=reg_id,
                        json_chunked_path=find_chunked_file(
                            reg_id
                        ),
                        client=delegate,
                        root_page_id=ROOT_PAGE_ID,
                        control_plane=cp,
                    )
                except Exception as exc:
                    append_journal(
                        {
                            "event":
                                "DOCUMENT_INVOCATION_EXCEPTION_V4",
                            "at_utc": now_utc(),
                            "reg_id": reg_id,
                            "error":
                                f"{type(exc).__name__}: {exc}",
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

                after = v2.state_anatomy(
                    state_path,
                    rows,
                )

                print(
                    "  "
                    + reg_id
                    + " result="
                    + repr(result)
                    + " success="
                    + str(after["success"])
                    + "/"
                    + str(after["expected_operation_count"])
                    + " failed="
                    + str(after["failed"])
                    + " exhausted="
                    + str(after["exhausted"])
                )

                if not after["all_success"]:
                    stop_requested = True
                    break

                progress = build_progress(
                    v2,
                    manifest_by_reg,
                    batches,
                )
                atomic_write_json(
                    PROGRESS_PATH,
                    progress,
                )

            progress = build_progress(
                v2,
                manifest_by_reg,
                batches,
            )
            atomic_write_json(
                PROGRESS_PATH,
                progress,
            )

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
                + str(EXPECTED_NEW_OPS)
                + " failed="
                + str(progress["failed_operations"])
                + " exhausted="
                + str(progress["exhausted_operations"])
            )

            if stop_requested:
                print(
                    "AUTO-ROLLOUT STOPPED at first non-GREEN document. "
                    "Preserve V4 state/journal/evidence; do not rerun this "
                    "same V4 harness after mutation."
                )
                break

        print()
        print("6. FINAL / PARTIAL STATE SEAL")
        print("-" * 120)

        final_progress = build_progress(
            v2,
            manifest_by_reg,
            batches,
        )
        atomic_write_json(
            PROGRESS_PATH,
            final_progress,
        )

        protected_checks = {
            "production_byte_identical":
                PRODUCTION.read_bytes()
                == protected_before[str(PRODUCTION)],
            "stage4_byte_identical":
                STAGE4_SUMS.read_bytes()
                == protected_before[str(STAGE4_SUMS)],
            "c4f_state_byte_identical":
                C4F_STATE.read_bytes()
                == protected_before[str(C4F_STATE)],
            "c5_manifest_byte_identical":
                C5_V2_MANIFEST.read_bytes()
                == protected_before[str(C5_V2_MANIFEST)],
            "c5_batches_byte_identical":
                C5_V2_BATCHES.read_bytes()
                == protected_before[str(C5_V2_BATCHES)],
            "d8_v3_evidence_byte_identical":
                D8_V3_EVIDENCE.read_bytes()
                == protected_before[str(D8_V3_EVIDENCE)],
            "zero_delete_requests":
                not any(
                    row["method"] == "DELETE"
                    for row in mutation_attempts
                ),
            "zero_patch_requests":
                not any(
                    row["method"] == "PATCH"
                    for row in mutation_attempts
                ),
            "post_titles_subset_v4_create_allowlist":
                all(
                    row.get("title") in create_titles_global
                    for row in mutation_attempts
                    if row["method"] == "POST"
                    and not row.get("blocked")
                ),
            "put_title_page_subset_v4_allowlist":
                all(
                    update_title_to_page.get(
                        row.get("title")
                    )
                    == row.get("page_id")
                    for row in mutation_attempts
                    if row["method"] == "PUT"
                    and not row.get("blocked")
                ),
        }

        for name, passed in protected_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(protected_checks.values()):
            raise RuntimeError(
                "V4 final immutability/mutation guard failed"
            )

        evidence["checks"].update(
            protected_checks
        )
        evidence["final_progress"] = final_progress
        evidence["v4_manifest_sha256"] = digest(V4_MANIFEST)
        evidence["v4_batches_sha256"] = digest(V4_BATCHES)
        evidence["v4_meta_sha256"] = digest(V4_META)

        full_green = (
            final_progress["documents_complete"] == EXPECTED_DOCS
            and final_progress["success_operations"]
            == EXPECTED_NEW_OPS
            and final_progress["failed_operations"] == 0
            and final_progress["exhausted_operations"] == 0
            and final_progress["completed_batch_count"]
            == EXPECTED_BATCHES
        )

        if full_green:
            completed_payload = {
                "schema_version": 4,
                "status": "GREEN",
                "classification":
                    "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GREEN_V4",
                "completed_at_utc": now_utc(),
                "production_sha256": digest(PRODUCTION),
                "d8_v3_evidence_sha256":
                    digest(D8_V3_EVIDENCE),
                "v4_manifest_sha256":
                    digest(V4_MANIFEST),
                "v4_batches_sha256":
                    digest(V4_BATCHES),
                "v4_meta_sha256":
                    digest(V4_META),
                "logical_operations": EXPECTED_NEW_OPS,
                "create_operations": EXPECTED_NEW_CREATE,
                "update_operations": EXPECTED_NEW_UPDATE,
                "adopt_operations": EXPECTED_NEW_ADOPT,
                "documents": EXPECTED_DOCS,
                "batches": EXPECTED_BATCHES,
                "combined_state_digest":
                    final_progress["combined_state_digest"],
                "journal_sha256":
                    digest(JOURNAL_PATH),
            }

            write_json_once(
                COMPLETED_PATH,
                completed_payload,
            )

            evidence["status"] = "GREEN"
            evidence["classification"] = (
                "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GREEN_V4"
            )
            evidence["decision"] = (
                "All 256 documents / 5,966 V4 logical operations are "
                "SUCCESS. C7 independent GET-only final seal is authorized."
            )

            print()
            print(
                "classification: "
                "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GREEN_V4"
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
            print("C7 AUTHORIZED: YES")

        else:
            evidence["status"] = "PARTIAL_RED"
            evidence["classification"] = (
                "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_PARTIAL_PERSISTED_V4"
            )
            evidence["decision"] = (
                "V4 rollout is not complete. Preserve all checkpoints, "
                "manifest, meta, journal and remote state exactly. "
                "Do not rerun V4 after mutation; diagnose first non-GREEN doc."
            )

            print()
            print(
                "classification: "
                "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_PARTIAL_PERSISTED_V4"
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
            print("C7 AUTHORIZED: NO")

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = (
            "FULL_REAL_CONFLUENCE_SHARDED_AUTO_ROLLOUT_GUARDED_RED_V4"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )
        evidence["decision"] = (
            "Preserve C6 state/journal/V4 artifacts exactly. "
            "No rollback/reset. If migration or mutation was reached, "
            "do not rerun this same V4 harness."
        )

        print()
        print("P1-07C6-V4 RED:", evidence["error"])
        print("C7 AUTHORIZED: NO")

    finally:
        requests.sessions.Session.request = original_request

        evidence["network_requests"] = network_requests
        evidence["network_write_attempts"] = mutation_attempts
        evidence["network_request_count"] = len(
            network_requests
        )
        evidence["network_mutation_attempt_count"] = len(
            mutation_attempts
        )
        evidence["remote_mutation_reached"] = any(
            not row.get("blocked")
            for row in mutation_attempts
            if row.get("method") in {"POST", "PUT"}
        )
        evidence["production_sha256_final"] = (
            digest(PRODUCTION)
            if PRODUCTION.exists()
            else None
        )
        evidence["progress_sha256_final"] = (
            digest(PROGRESS_PATH)
            if PROGRESS_PATH.exists()
            else None
        )
        evidence["journal_sha256_final"] = (
            digest(JOURNAL_PATH)
            if JOURNAL_PATH.exists()
            else None
        )
        evidence["completed_sha256_final"] = (
            digest(COMPLETED_PATH)
            if COMPLETED_PATH.exists()
            else None
        )
        evidence["v4_manifest_sha256_final"] = (
            digest(V4_MANIFEST)
            if V4_MANIFEST.exists()
            else None
        )
        evidence["v4_batches_sha256_final"] = (
            digest(V4_BATCHES)
            if V4_BATCHES.exists()
            else None
        )
        evidence["v4_meta_sha256_final"] = (
            digest(V4_META)
            if V4_META.exists()
            else None
        )
        evidence["finished_at_utc"] = now_utc()
        evidence["secrets"] = {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        }

        RUNS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )
        run_path = (
            RUNS_DIR
            / (
                run_id
                + "_p1_07c6_v4_sharded_continuation_auto_rollout.json"
            )
        )

        if run_path.exists():
            raise RuntimeError(
                "Refusing to overwrite V4 run evidence"
            )

        run_path.write_bytes(
            canonical_json_bytes(evidence)
        )

        print()
        print(
            "Run evidence:",
            run_path.relative_to(ROOT),
        )
        print(
            "Run evidence SHA256:",
            digest(run_path),
        )
        print(
            "V4 manifest:",
            V4_MANIFEST.relative_to(ROOT)
            if V4_MANIFEST.exists()
            else "<not written>",
        )
        if V4_MANIFEST.exists():
            print(
                "V4 manifest SHA256:",
                digest(V4_MANIFEST),
            )
        print(
            "V4 meta:",
            V4_META.relative_to(ROOT)
            if V4_META.exists()
            else "<not written>",
        )
        if V4_META.exists():
            print(
                "V4 meta SHA256:",
                digest(V4_META),
            )
        print(
            "Progress SHA256:",
            evidence["progress_sha256_final"],
        )
        print(
            "Journal SHA256:",
            evidence["journal_sha256_final"],
        )
        print(
            "COMPLETED:",
            COMPLETED_PATH.relative_to(ROOT)
            if COMPLETED_PATH.exists()
            else "<not complete>",
        )
        if COMPLETED_PATH.exists():
            print(
                "COMPLETED SHA256:",
                digest(COMPLETED_PATH),
            )
        print(
            "Network requests:",
            len(network_requests),
        )
        print(
            "Mutation attempts:",
            len(mutation_attempts),
        )
        print(
            "Production SHA256:",
            evidence["production_sha256_final"],
        )

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
