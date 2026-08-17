"""
P1-07C7-D1 — FULL-CORPUS GET-ONLY PARENT-HIERARCHY DIAGNOSIS

ZERO MUTATIONS.

Context
-------
C7-V1 independently proved:
- 5,966 desired page IDs are present in the target space;
- 5,966 desired titles exist exactly once;
- all desired pages are current and in space 65718;
- the first exact persisted-parent mismatch was:
    title:
      CHAPTER IIIOPERATING CONDITIONS FOR AIFMs :
      OPERATING CONDITIONS FOR AIFMs — 02013R0231-20240212
    persisted/requested parent_id = 3510110
    remote parent_id              = 3412402

Historical C6 CREATE behavior sent parentId but did not certify parentId in the
HTTP-200 response before persisting SUCCESS. Therefore raw checkpoint parent_id
cannot be accepted as the sole hierarchy oracle.

D1 independently reconstructs the semantic hierarchy from CURRENT
publish_regulation + frozen Stage4:
    title -> expected parent title (or ROOT)

It then compares, for ALL 5,966 desired pages:
A. product semantic parent title
B. persisted checkpoint parent title/id
C. actual remote Confluence parent title/id

This classifies each discrepancy as:
- EXACT_ALL_THREE
- CHECKPOINT_STALE_REMOTE_MATCHES_PRODUCT
- REMOTE_WRONG_CHECKPOINT_MATCHES_PRODUCT
- BOTH_DIFFER_FROM_PRODUCT
- ROOT variants
- parent outside desired set

No POST/PUT/PATCH/DELETE is permitted.

This diagnosis does NOT repair either Confluence or checkpoints.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import sys
from typing import Any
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

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c7_d1"
EVIDENCE = OUTPUT_DIR / "full_corpus_parent_hierarchy_diagnosis.json"

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"
ROOT_PAGE_ID = "65825"

EXPECTED_DOCS = 256
EXPECTED_OPS = 5966
INVENTORY_LIMIT = 100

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
}

ACKS = {
    "EKB_C7_D1_PARENT_DIAG_GETONLY_ACK": "YES",
    "EKB_C7_D1_ZERO_MUTATION_ACK": "YES",
    "EKB_C7_FRESH_TOKEN_ACK": "YES",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    result = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise RuntimeError(
                    f"Non-object JSONL {path} line {line_no}"
                )
            result.append(row)
    return result


def clean_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme and parsed.netloc:
        return parsed.scheme + "://" + parsed.netloc + parsed.path
    return str(url).split("?", 1)[0]


def resolve_next(value: str) -> str:
    value = str(value)
    if value.startswith(("http://", "https://")):
        return value
    parsed = urlparse(TARGET_URL)
    origin = parsed.scheme + "://" + parsed.netloc
    if value.startswith("/wiki/"):
        return origin + value
    if value.startswith("/api/"):
        return TARGET_URL + value
    return urljoin(TARGET_URL.rstrip("/") + "/", value)


def next_link(payload: Any) -> str | None:
    if not isinstance(payload, dict):
        return None
    links = payload.get("_links") or {}
    if not isinstance(links, dict):
        return None
    nxt = links.get("next")
    return None if not nxt else str(nxt)


def find_chunked_file(reg_id: str) -> Path:
    matches = list(
        STAGE4_ROOT.glob(f"{reg_id}/json/*_chunked.json")
    )
    if len(matches) != 1:
        raise RuntimeError(
            f"{reg_id}: expected one Stage4 file, got {len(matches)}"
        )
    return matches[0]


class HierarchyCP:
    """
    Independent local hierarchy recorder.

    Every operation receives a deterministic synthetic page id. A later
    operation's synthetic parent can therefore be resolved back to the exact
    parent visible title emitted by CURRENT publish_regulation.
    """

    def __init__(self, reg_id: str):
        self.reg_id = reg_id
        self.counter = 0
        self.rows: list[dict[str, Any]] = []
        self.by_synth_id: dict[str, dict[str, Any]] = {}

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        synth_id = f"D1:{self.reg_id}:{self.counter:05d}"
        parent_id = str(parent_id)

        if parent_id == ROOT_PAGE_ID:
            parent_title = None
            parent_kind = "ROOT"
        else:
            parent = self.by_synth_id.get(parent_id)
            if parent is None:
                raise RuntimeError(
                    f"{self.reg_id}: local semantic parent {parent_id!r} "
                    "was not a prior synthetic operation"
                )
            parent_title = parent["title"]
            parent_kind = "PAGE"

        row = {
            "reg_id": self.reg_id,
            "title": str(title),
            "operation_key": str(operation_key),
            "semantic_parent_kind": parent_kind,
            "semantic_parent_title": parent_title,
            "synthetic_page_id": synth_id,
            "synthetic_parent_id": parent_id,
        }
        self.rows.append(row)
        self.by_synth_id[synth_id] = row
        return (synth_id, "created")


class NoBypassClient:
    def create_or_update_page(self, *args, **kwargs):
        raise AssertionError(
            "publish_regulation bypassed D1 hierarchy control plane"
        )


def build_semantic_hierarchy(module) -> dict[str, dict[str, Any]]:
    result = {}

    paths = sorted(
        STAGE4_ROOT.glob("*/json/*_chunked.json")
    )
    if len(paths) != EXPECTED_DOCS:
        raise RuntimeError(
            f"Expected 256 Stage4 files, got {len(paths)}"
        )

    for index, path in enumerate(paths, 1):
        reg_id = path.parents[1].name
        cp = HierarchyCP(reg_id)

        published = module.publish_regulation(
            reg_id=reg_id,
            json_chunked_path=path,
            client=NoBypassClient(),
            root_page_id=ROOT_PAGE_ID,
            control_plane=cp,
        )

        if int(published.get("failed", 0)) != 0:
            raise RuntimeError(
                f"{reg_id}: local hierarchy planning failed"
            )

        for row in cp.rows:
            title = row["title"]
            if title in result:
                raise RuntimeError(
                    "Global local semantic title duplicate: "
                    + repr(title)
                )
            result[title] = row

        if index % 50 == 0 or index == len(paths):
            print(
                f"semantic hierarchy planned {index}/{len(paths)}; "
                f"pages={len(result)}"
            )

    if len(result) != EXPECTED_OPS:
        raise RuntimeError(
            f"Expected 5966 semantic rows, got {len(result)}"
        )

    return result


def load_state_maps():
    by_title = {}
    id_to_title = {}

    paths = sorted(STATES_DIR.glob("*.json"))
    if len(paths) != EXPECTED_DOCS:
        raise RuntimeError(
            f"Expected 256 state files, got {len(paths)}"
        )

    for path in paths:
        reg_id = path.stem
        state = load_json(path)
        operations = state.get("operations") or {}

        for key, row in operations.items():
            if not isinstance(row, dict):
                continue

            title = str(row.get("title") or "")
            page_id = str(row.get("page_id") or "")
            parent_id = str(row.get("parent_id") or "")

            if row.get("status") != "SUCCESS":
                raise RuntimeError(
                    f"{reg_id}: non-SUCCESS state row remains"
                )
            if not title or not page_id or not parent_id:
                raise RuntimeError(
                    f"{reg_id}: incomplete SUCCESS row {key!r}"
                )
            if title in by_title:
                raise RuntimeError(
                    "Persisted title duplicate: " + repr(title)
                )
            if page_id in id_to_title:
                raise RuntimeError(
                    "Persisted page id duplicate: " + page_id
                )

            item = {
                "reg_id": reg_id,
                "operation_key": str(key),
                "title": title,
                "page_id": page_id,
                "parent_id": parent_id,
            }
            by_title[title] = item
            id_to_title[page_id] = title

    if len(by_title) != EXPECTED_OPS:
        raise RuntimeError(
            f"Expected 5966 state rows, got {len(by_title)}"
        )

    return by_title, id_to_title


def paginate_inventory(session):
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
    seen = set()
    api_pages = 0

    while url:
        api_pages += 1
        response = session.get(
            url,
            params=params,
            timeout=60,
        )
        response.raise_for_status()
        payload = response.json()
        rows = payload.get("results") or []

        for raw in rows:
            if not isinstance(raw, dict):
                raise RuntimeError("Invalid inventory row")

            page_id = str(raw.get("id") or "")
            if not page_id:
                raise RuntimeError("Inventory row missing id")
            if page_id in seen:
                raise RuntimeError(
                    "Inventory duplicate id " + page_id
                )
            seen.add(page_id)

            result.append(
                {
                    "id": page_id,
                    "title": str(raw.get("title") or ""),
                    "space_id": str(raw.get("spaceId") or ""),
                    "status": str(raw.get("status") or ""),
                    "parent_id": (
                        None
                        if raw.get("parentId") is None
                        else str(raw.get("parentId"))
                    ),
                }
            )

        if api_pages % 10 == 0:
            print(
                "inventory:",
                len(result),
                "pages; API pages:",
                api_pages,
            )

        nxt = next_link(payload)
        if nxt:
            url = resolve_next(nxt)
            params = None
        else:
            url = None

    print("inventory complete:", len(result))
    return result


def journal_rows_for_title(title: str) -> list[dict[str, Any]]:
    rows = []
    with JOURNAL.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            if (
                isinstance(row, dict)
                and str(row.get("title") or "") == title
            ):
                rows.append(row)
    return rows


def classify(
    *,
    semantic_parent_id: str,
    checkpoint_parent_id: str,
    remote_parent_id: str | None,
) -> str:
    remote_parent_id = "" if remote_parent_id is None else remote_parent_id

    semantic_eq_checkpoint = semantic_parent_id == checkpoint_parent_id
    semantic_eq_remote = semantic_parent_id == remote_parent_id
    checkpoint_eq_remote = checkpoint_parent_id == remote_parent_id

    if semantic_eq_checkpoint and semantic_eq_remote:
        return "EXACT_ALL_THREE"

    if semantic_eq_remote and not checkpoint_eq_remote:
        return "CHECKPOINT_STALE_REMOTE_MATCHES_PRODUCT"

    if semantic_eq_checkpoint and not semantic_eq_remote:
        return "REMOTE_WRONG_CHECKPOINT_MATCHES_PRODUCT"

    if checkpoint_eq_remote and not semantic_eq_checkpoint:
        return "PRODUCT_ORACLE_DIFFERS_FROM_BOTH"

    return "ALL_THREE_DIFFER"


def write_evidence(payload):
    if OUTPUT_DIR.exists():
        raise RuntimeError(
            "D1 output directory already exists; refusing rerun"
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


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C7-D1 — FULL-CORPUS GET-ONLY "
        "PARENT-HIERARCHY DIAGNOSIS"
    )
    print("=" * 120)

    evidence = {
        "phase": "P1-07C7-D1",
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "classification_counts": {},
        "mismatches": [],
        "first_c7_failure_detail": None,
        "network_requests": [],
        "network_write_attempts": [],
        "error": None,
    }

    import requests

    original_request = requests.sessions.Session.request
    network_requests = []
    blocked_writes = []

    def get_only_request(session, method, url, *args, **kwargs):
        method = str(method).upper()
        row = {
            "method": method,
            "url": clean_url(url),
        }
        network_requests.append(row)

        if method != "GET":
            blocked_writes.append({**row, "blocked": True})
            raise AssertionError(
                "D1 is GET-only; blocked " + method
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
        print("1. ACK / FROZEN CHAIN")
        print("-" * 120)

        for name, expected in ACKS.items():
            passed = os.environ.get(name, "") == expected
            print(name + ":", "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Missing acknowledgement " + name + "=YES"
                )

        for path, expected in EXPECTED_HASHES.items():
            actual = digest(path)
            passed = actual == expected
            print(
                path.relative_to(ROOT),
                "PASS" if passed else "FAIL",
            )
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch "
                    + str(path.relative_to(ROOT))
                    + " actual="
                    + actual
                )

        c7 = load_json(C7_V1_EVIDENCE)
        c7_gate = (
            c7.get("status") == "RED"
            and c7.get("classification")
            == "P1_07C7_INDEPENDENT_REAL_GETONLY_SEAL_RED"
            and "PARENT_ID_MISMATCH"
            in str(c7.get("error") or "")
            and c7.get("network_write_attempts") == []
            and c7.get("production_sha256_final")
            == EXPECTED_HASHES[PRODUCTION]
        )
        print("C7-V1 parent mismatch RED exact:", "PASS" if c7_gate else "FAIL")
        if not c7_gate:
            raise RuntimeError("C7-V1 RED semantic gate failed")

        evidence["checks"]["frozen_chain_green"] = True
        evidence["checks"]["c7_v1_parent_red_exact"] = True

        print()
        print("2. INDEPENDENT PRODUCT SEMANTIC HIERARCHY")
        print("-" * 120)

        module = importlib.import_module("modules.confluencer")
        semantic = build_semantic_hierarchy(module)
        state_by_title, state_id_to_title = load_state_maps()

        manifest_titles = {
            str(row["title"])
            for row in load_jsonl(V4_MANIFEST)
        }

        local_checks = {
            "semantic_5966":
                len(semantic) == EXPECTED_OPS,
            "state_5966":
                len(state_by_title) == EXPECTED_OPS,
            "manifest_5966":
                len(manifest_titles) == EXPECTED_OPS,
            "semantic_state_titles_exact":
                set(semantic) == set(state_by_title),
            "semantic_manifest_titles_exact":
                set(semantic) == manifest_titles,
        }

        for name, passed in local_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(local_checks.values()):
            raise RuntimeError(
                "Local semantic hierarchy title surface mismatch"
            )

        evidence["checks"].update(local_checks)

        print()
        print("3. AUTH / FULL REMOTE INVENTORY — GET ONLY")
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

        env = {
            "url_exact": url == TARGET_URL,
            "space_key_exact": space_key == TARGET_SPACE_KEY,
            "user_exact": user == TARGET_USER,
            "token_present": bool(password),
        }
        for name, passed in env.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(env.values()):
            raise RuntimeError("Environment/auth variable gate failed")

        session = requests.Session()
        session.auth = (user, password)
        session.headers.update({"Accept": "application/json"})

        auth = session.get(
            TARGET_URL + "/rest/api/user/current",
            timeout=30,
        )
        print("current user HTTP:", auth.status_code)
        if auth.status_code != 200:
            raise RuntimeError("Authentication failed")

        inventory = paginate_inventory(session)
        remote_by_id = {
            row["id"]: row
            for row in inventory
        }
        remote_by_title = defaultdict(list)
        for row in inventory:
            remote_by_title[row["title"]].append(row)

        evidence["checks"]["environment_auth_green"] = True
        evidence["checks"]["remote_inventory_loaded"] = True

        print()
        print("4. FULL 5,966-PAGE THREE-WAY PARENT CLASSIFICATION")
        print("-" * 120)

        mismatches = []
        classes = Counter()

        for title in sorted(semantic):
            semantic_row = semantic[title]
            state_row = state_by_title[title]
            remote_matches = remote_by_title.get(title, [])

            if len(remote_matches) != 1:
                raise RuntimeError(
                    "Desired title remote count changed since C7-V1: "
                    + repr((title, len(remote_matches)))
                )

            remote = remote_matches[0]

            if remote["id"] != state_row["page_id"]:
                raise RuntimeError(
                    "Desired title page_id changed since C7-V1: "
                    + repr(title)
                )

            expected_parent_title = semantic_row[
                "semantic_parent_title"
            ]

            if semantic_row["semantic_parent_kind"] == "ROOT":
                semantic_parent_id = ROOT_PAGE_ID
                semantic_parent_title_display = "<ROOT>"
            else:
                semantic_parent_title_display = str(
                    expected_parent_title
                )
                semantic_parent_state = state_by_title.get(
                    semantic_parent_title_display
                )
                if semantic_parent_state is None:
                    raise RuntimeError(
                        "Semantic parent title absent from state: "
                        + repr(
                            (
                                title,
                                semantic_parent_title_display,
                            )
                        )
                    )
                semantic_parent_id = semantic_parent_state[
                    "page_id"
                ]

            checkpoint_parent_id = state_row["parent_id"]
            remote_parent_id = remote["parent_id"]

            checkpoint_parent_title = (
                "<ROOT>"
                if checkpoint_parent_id == ROOT_PAGE_ID
                else state_id_to_title.get(
                    checkpoint_parent_id,
                    "<OUTSIDE_DESIRED:"
                    + checkpoint_parent_id
                    + ">",
                )
            )

            if remote_parent_id == ROOT_PAGE_ID:
                remote_parent_title = "<ROOT>"
            elif remote_parent_id is None:
                remote_parent_title = "<NONE>"
            else:
                remote_parent_title = (
                    remote_by_id.get(remote_parent_id, {}).get("title")
                    or "<OUTSIDE_INVENTORY:"
                    + str(remote_parent_id)
                    + ">"
                )

            cls = classify(
                semantic_parent_id=semantic_parent_id,
                checkpoint_parent_id=checkpoint_parent_id,
                remote_parent_id=remote_parent_id,
            )
            classes[cls] += 1

            if cls != "EXACT_ALL_THREE":
                detail = {
                    "reg_id": state_row["reg_id"],
                    "title": title,
                    "page_id": state_row["page_id"],
                    "classification": cls,
                    "semantic_parent": {
                        "id": semantic_parent_id,
                        "title": semantic_parent_title_display,
                    },
                    "checkpoint_parent": {
                        "id": checkpoint_parent_id,
                        "title": checkpoint_parent_title,
                    },
                    "remote_parent": {
                        "id": remote_parent_id,
                        "title": remote_parent_title,
                    },
                    "journal_rows_for_title": journal_rows_for_title(
                        title
                    ),
                }
                mismatches.append(detail)

        print("classification counts:")
        for name, count in sorted(classes.items()):
            print(" ", name, count)

        print("total parent mismatches:", len(mismatches))

        for detail in mismatches[:20]:
            print()
            print("MISMATCH:", detail["title"])
            print(
                " semantic :",
                detail["semantic_parent"]["id"],
                repr(detail["semantic_parent"]["title"]),
            )
            print(
                " checkpoint:",
                detail["checkpoint_parent"]["id"],
                repr(detail["checkpoint_parent"]["title"]),
            )
            print(
                " remote   :",
                detail["remote_parent"]["id"],
                repr(detail["remote_parent"]["title"]),
            )
            print(" class    :", detail["classification"])

        target_title = (
            "CHAPTER IIIOPERATING CONDITIONS FOR AIFMs : "
            "OPERATING CONDITIONS FOR AIFMs — "
            "02013R0231-20240212"
        )
        target = next(
            (
                row
                for row in mismatches
                if row["title"] == target_title
            ),
            None,
        )

        evidence["classification_counts"] = dict(classes)
        evidence["mismatch_count"] = len(mismatches)
        evidence["mismatches"] = mismatches
        evidence["first_c7_failure_detail"] = target

        exact_total = classes["EXACT_ALL_THREE"]
        checkpoint_stale = classes[
            "CHECKPOINT_STALE_REMOTE_MATCHES_PRODUCT"
        ]
        remote_wrong = classes[
            "REMOTE_WRONG_CHECKPOINT_MATCHES_PRODUCT"
        ]
        product_both = classes[
            "PRODUCT_ORACLE_DIFFERS_FROM_BOTH"
        ]
        all_three = classes["ALL_THREE_DIFFER"]

        diagnosis_checks = {
            "classified_5966":
                sum(classes.values()) == EXPECTED_OPS,
            "first_c7_failure_found":
                target is not None,
            "zero_http_writes":
                blocked_writes == [],
            "all_network_requests_get":
                all(
                    row["method"] == "GET"
                    for row in network_requests
                ),
        }

        for name, passed in diagnosis_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")
        if not all(diagnosis_checks.values()):
            raise RuntimeError("D1 diagnosis completeness failed")

        evidence["checks"].update(diagnosis_checks)

        # Classification intentionally distinguishes a clean remote hierarchy
        # from a genuine remote hierarchy defect.
        if (
            remote_wrong == 0
            and product_both == 0
            and all_three == 0
        ):
            evidence["status"] = "GREEN"
            evidence["classification"] = (
                "REMOTE_SEMANTIC_HIERARCHY_GREEN_WITH_"
                "CHECKPOINT_PARENT_DIVERGENCE_DIAGNOSED_D1"
            )
            evidence["decision"] = (
                "Every remote parent matches the independent CURRENT product "
                "semantic hierarchy. Any raw checkpoint-parent discrepancies "
                "are stale checkpoint metadata and require a separate local "
                "checkpoint reconciliation decision before final C7 rerun."
            )
        else:
            evidence["status"] = "RED"
            evidence["classification"] = (
                "REMOTE_PARENT_HIERARCHY_PRODUCT_MISMATCH_CONFIRMED_D1"
            )
            evidence["decision"] = (
                "At least one actual remote parent differs from the "
                "independent CURRENT product semantic hierarchy. Do not "
                "repair blindly; freeze this diagnosis and design a bounded "
                "remote hierarchy correction RED/GREEN workflow."
            )

        evidence["summary"] = {
            "exact_all_three": exact_total,
            "checkpoint_stale_remote_matches_product":
                checkpoint_stale,
            "remote_wrong_checkpoint_matches_product":
                remote_wrong,
            "product_oracle_differs_from_both":
                product_both,
            "all_three_differ":
                all_three,
            "remote_inventory_current_pages":
                len(inventory),
        }

        print()
        print("classification:", evidence["classification"])
        print("decision:", evidence["decision"])

    except Exception as exc:
        evidence["status"] = "HARNESS_RED"
        evidence["classification"] = (
            "P1_07C7_D1_PARENT_DIAG_HARNESS_RED"
        )
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        evidence["decision"] = (
            "Preserve D1 evidence. No Confluence/checkpoint mutations were "
            "authorized or performed."
        )
        print()
        print("D1 HARNESS RED:", evidence["error"])

    finally:
        requests.sessions.Session.request = original_request
        evidence["network_requests"] = network_requests
        evidence["network_write_attempts"] = blocked_writes
        evidence["network_request_count"] = len(network_requests)
        evidence["network_write_attempt_count"] = len(blocked_writes)
        evidence["production_sha256_final"] = digest(PRODUCTION)
        evidence["progress_sha256_final"] = digest(PROGRESS)
        evidence["journal_sha256_final"] = digest(JOURNAL)

        write_evidence(evidence)

        print()
        print("Evidence:", EVIDENCE.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE))
        print("Network requests:", len(network_requests), "(GET only)")
        print("Network write attempts:", len(blocked_writes))
        print("Production SHA256:", digest(PRODUCTION))

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
