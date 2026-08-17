from __future__ import annotations

"""
P1-07C3B — BOUNDED REAL CONFLUENCE WRITE PILOT

FIRST REAL CONFLUENCE MUTATION IN THE P1-07 DOWNSTREAM CAMPAIGN.

Purpose
-------
Create exactly three new pages at most in the real Confluence target:

    ekb_space                           existing homepage id=65825
    └── EKB_RPC_PILOT_AIFMD_069A       new bounded pilot container
        ├── Article 69a : Assessment of the passport regime
        └── Article 69-a : Other review

The two Article pages are built from the sealed Stage4 AIFMD corpus using the
REAL patched production helpers:
    confluencer._group_chunks_by_article(...)
    confluencer._build_article_body(...)

This is deliberately NOT a full publish_regulation() run: the independently
GREEN C2C dry-run proved that full AIFMD publication would create 87 pages.
The first real write is bounded to 3 page creations maximum.

Hard safety rules
-----------------
- frozen C2/C3A V3 evidence must be exact;
- real target must be the known ekbspace/homepage 65825;
- AIFMD source must come from the sealed C1C Stage4 corpus;
- exactly two Article_number=069A logical Article pages must exist;
- they must be distinct metadata.id source objects with chunk counts 1 and 4;
- pilot container MUST be absent before starting;
- create-only: PUT/PATCH/DELETE are fail-closed;
- POST is wrapped and only three exact page creations are authorized;
- no fourth POST can leave the process;
- no update path is allowed;
- on any partial write failure, DO NOT delete or roll back real pages;
  preserve the partial real state as forensic evidence and stop;
- no Stage4 invocation;
- no production code modification;
- token/password is never printed or serialized.

Read-back certification after successful creation
-------------------------------------------------
Every created page is re-read through REST v2 and checked for:
- exact page id/title;
- exact spaceId=65718;
- exact parentId;
- current status;
- Article body exact equality with production-generated storage HTML;
- metadata table first;
- metadata.id exact provenance;
- Article_number=069A;
- legal text present;
- zero title duplication under the pilot parent.

Local evidence:
    tests_manual/test_p1_07c3b/bounded_real_write_pilot_evidence.json

IMPORTANT
---------
Successful C3B proves the bounded real-write path only. It does NOT authorize a
5,073-page bulk publication by itself. A separate post-write independent seal
should follow before expanding scope.
"""

from hashlib import sha256
import html
import json
from pathlib import Path
import sys
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import confluencer


# -------------------------------------------------------------------------------------------------
# FROZEN REAL TARGET
# -------------------------------------------------------------------------------------------------

EXPECTED_BASE_URL = "https://poubelletest100.atlassian.net/wiki"
EXPECTED_USER = "poubelletest100@gmail.com"
EXPECTED_SPACE_KEY = "ekbspace"
EXPECTED_SPACE_ID = "65718"
EXPECTED_HOMEPAGE_ID = "65825"
EXPECTED_HOMEPAGE_TITLE = "ekb_space"

PILOT_TITLE = "EKB_RPC_PILOT_AIFMD_069A"

AIFMD_DOCUMENT = "02011L0061-20260416"
AIFMD_ARTICLE_NUMBER = "069A"

EXPECTED_ARTICLES = [
    {
        "title":
            "Article 69a : Assessment of the passport regime",
        "metadata_id":
            "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
            "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69a > 069A",
        "chunk_count":
            1,
    },
    {
        "title":
            "Article 69-a : Other review",
        "metadata_id":
            "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
            "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69-a > 069A",
        "chunk_count":
            4,
    },
]

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76",
    "modules/confluencer.py.p1_07c2b_v2_pre_patch.bak":
        "266e3e46c6cc566b4d9ebf33b8d1a837bb5cf38fc6c8420025ba898a66692805",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c2c_independent_post_patch_confluencer_behavioral_green.py":
        "1fdc81171d5aae925321969f3b57cfee180913f2e12e8b0d289c903216b293d0",
    "tests_manual/test_p1_07c3a_v3_real_confluence_read_only_reproducibility.py":
        "9447140022ea27d170eca6458d1199b3d3c1638356a4b8da31aca2c69ff30ab4",
    "tests_manual/test_p1_07c3a_v3/real_confluence_read_only_reproducibility_green.json":
        "b10bf5c31684e660f98a774970a6c89e29bb5022f0d87e4300d1c2a39586a737",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

C2C_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2c"
    / "independent_post_patch_behavioral_green.json"
)

EXPECTED_C2C_EVIDENCE_SHA256 = (
    "42efc2a08411a1210eb0f86bbabe8d3b8b18c40339680867096f5791c1e46555"
)

C3A_V3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3a_v3"
    / "real_confluence_read_only_reproducibility_green.json"
)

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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "bounded_real_write_pilot_evidence.json"
)


# -------------------------------------------------------------------------------------------------
# BASIC HELPERS
# -------------------------------------------------------------------------------------------------

def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_evidence(payload: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )


def logical_content_type(metadata: dict[str, Any]) -> str:
    return str(
        metadata.get("content_type", "article")
        or "article"
    ).strip().casefold()


def safe_config_snapshot() -> dict[str, Any]:
    return {
        "CONFLUENCE_ENABLED":
            bool(config.CONFLUENCE_ENABLED),
        "CONFLUENCE_URL":
            str(config.CONFLUENCE_URL),
        "CONFLUENCE_SPACE_KEY":
            str(config.CONFLUENCE_SPACE_KEY),
        "CONFLUENCE_ROOT_TITLE":
            str(config.CONFLUENCE_ROOT_TITLE),
        "CONFLUENCE_USER":
            str(config.CONFLUENCE_USER),
        "CONFLUENCE_USER_SUFFIX":
            str(config.CONFLUENCE_USER_SUFFIX),
        "CONFLUENCE_VERIFY_SSL":
            bool(config.CONFLUENCE_VERIFY_SSL),
        "password_configured":
            bool(config.CONFLUENCE_PASSWORD),
    }


def evidence_green(
    path: Path,
    expected_sha: str,
    expected_phase: str,
    expected_status: str,
) -> dict[str, Any]:
    if not path.is_file():
        return {
            "green": False,
            "reason": "missing",
            "sha256": None,
        }

    actual_sha = digest(path)
    payload = load_json(path)
    checks = payload.get("checks") or {}

    green = (
        actual_sha == expected_sha
        and payload.get("phase") == expected_phase
        and payload.get("status") == expected_status
        and bool(checks)
        and all(value is True for value in checks.values())
        and payload.get("failures") == []
    )

    return {
        "green": green,
        "sha256": actual_sha,
        "status": payload.get("status"),
    }


def parse_stage4_sums() -> dict[str, str]:
    result = {}

    for line_number, line in enumerate(
        STAGE4_SUMS.read_text(encoding="utf-8").splitlines(),
        start=1,
    ):
        if not line.strip():
            continue

        if "  " not in line:
            raise RuntimeError(
                f"Invalid Stage4 checksum line {line_number}: {line!r}"
            )

        hash_value, relative = line.split("  ", 1)
        relative = relative.strip().replace("\\", "/")
        result[relative] = hash_value.strip().lower()

    return result


def find_aifmd_stage4() -> tuple[Path, str, str]:
    sums = parse_stage4_sums()

    matches = [
        (relative, expected_hash)
        for relative, expected_hash in sums.items()
        if relative.startswith(AIFMD_DOCUMENT + "/")
        and relative.endswith("_chunked.json")
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one sealed AIFMD Stage4 file, got {len(matches)}."
        )

    relative, expected_hash = matches[0]
    path = STAGE4_ROOT / Path(relative)

    if not path.is_file():
        raise RuntimeError(
            f"Sealed AIFMD Stage4 file missing: {path}"
        )

    actual_hash = digest(path)

    if actual_hash != expected_hash:
        raise RuntimeError(
            "Sealed AIFMD Stage4 hash mismatch."
        )

    return path, expected_hash, actual_hash


def article_page_title(
    page_key: Any,
    chunks: list[dict[str, Any]],
) -> str:
    metadata = chunks[0].get("metadata", {})
    return str(
        metadata.get("Article_Title")
        or metadata.get("Article_number")
        or page_key
    )[:240]


def select_aifmd_articles(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    grouped = confluencer._group_chunks_by_article(chunks)

    selected = []

    for page_key, page_chunks in grouped.items():
        if not page_chunks:
            continue

        metadata = page_chunks[0].get("metadata", {})

        if logical_content_type(metadata) != "article":
            continue

        if str(metadata.get("Article_number", "") or "").strip().upper() != AIFMD_ARTICLE_NUMBER:
            continue

        ids = []
        for chunk in page_chunks:
            metadata_id = str(
                chunk.get("metadata", {}).get("id", "")
                or ""
            )
            if metadata_id and metadata_id not in ids:
                ids.append(metadata_id)

        selected.append(
            {
                "page_key":
                    page_key,
                "title":
                    article_page_title(page_key, page_chunks),
                "metadata_ids":
                    ids,
                "chunk_count":
                    len(page_chunks),
                "chunks":
                    page_chunks,
                "body":
                    confluencer._build_article_body(page_chunks),
            }
        )

    by_title = {
        row["title"]: row
        for row in selected
    }

    ordered = []

    for expected in EXPECTED_ARTICLES:
        row = by_title.get(expected["title"])

        if row is None:
            raise RuntimeError(
                f"Expected AIFMD pilot Article missing: {expected['title']}"
            )

        ordered.append(row)

    if len(selected) != 2:
        raise RuntimeError(
            f"Expected exactly 2 AIFMD 069A Article pages, got {len(selected)}."
        )

    return ordered


def validate_article_model(
    articles: list[dict[str, Any]],
) -> dict[str, Any]:
    failures = []

    if len(articles) != 2:
        failures.append("ARTICLE_COUNT")

    for row, expected in zip(articles, EXPECTED_ARTICLES):
        if row["title"] != expected["title"]:
            failures.append(
                f"TITLE:{expected['title']}"
            )

        if row["metadata_ids"] != [expected["metadata_id"]]:
            failures.append(
                f"METADATA_ID:{expected['title']}"
            )

        if row["chunk_count"] != expected["chunk_count"]:
            failures.append(
                f"CHUNK_COUNT:{expected['title']}"
            )

        body = row["body"]

        if not body.lstrip().startswith("<table><tbody>"):
            failures.append(
                f"METADATA_TABLE_FIRST:{expected['title']}"
            )

        escaped_id = html.escape(
            expected["metadata_id"]
        ).replace("\n", "<br/>")

        if escaped_id not in body:
            failures.append(
                f"METADATA_ID_NOT_VISIBLE:{expected['title']}"
            )

        if ">Article_number</th><td>069A</td>" not in body:
            failures.append(
                f"ARTICLE_NUMBER_NOT_VISIBLE:{expected['title']}"
            )

        if "</table>\n<p>" not in body:
            failures.append(
                f"LEGAL_TEXT_AFTER_TABLE:{expected['title']}"
            )

        nonempty_texts = [
            str(chunk.get("text", "") or "")
            for chunk in row["chunks"]
            if str(chunk.get("text", "") or "")
        ]

        if not nonempty_texts:
            failures.append(
                f"NO_LEGAL_TEXT:{expected['title']}"
            )
        else:
            first_text = html.escape(
                nonempty_texts[0]
            ).replace("\n", "<br/>")

            if first_text not in body:
                failures.append(
                    f"LEGAL_TEXT_NOT_RETAINED:{expected['title']}"
                )

    distinct_ids = {
        row["metadata_ids"][0]
        for row in articles
        if len(row["metadata_ids"]) == 1
    }

    if len(distinct_ids) != 2:
        failures.append("DISTINCT_IDS")

    return {
        "green": not failures,
        "failures": failures,
        "titles": [row["title"] for row in articles],
        "metadata_ids": [
            row["metadata_ids"][0]
            if len(row["metadata_ids"]) == 1
            else row["metadata_ids"]
            for row in articles
        ],
        "chunk_counts": [
            row["chunk_count"]
            for row in articles
        ],
    }


def pilot_parent_body() -> str:
    return (
        "<h1>EKB RPC bounded real-write pilot</h1>"
        "<p>This page was created by P1-07C3B as a deliberately bounded "
        "Confluence integration pilot.</p>"
        "<table><tbody>"
        "<tr><th>pilot</th><td>P1-07C3B</td></tr>"
        "<tr><th>source_document</th><td>02011L0061-20260416</td></tr>"
        "<tr><th>source_article_number</th><td>069A</td></tr>"
        "<tr><th>expected_article_pages</th><td>2</td></tr>"
        "</tbody></table>"
    )


def fail_mutation(*args, **kwargs):
    raise AssertionError(
        "P1-07C3B fail-closed: forbidden PUT/PATCH/DELETE mutation route invoked."
    )


def read_v2_page(
    client: confluencer.ConfluenceClient,
    page_id: str,
) -> tuple[int, dict[str, Any]]:
    response = client._session.get(
        f"{client.base_url}/api/v2/pages/{page_id}",
        params={
            "body-format": "storage",
        },
        headers={
            "Accept": "application/json",
        },
        timeout=config.REQUEST_TIMEOUT,
    )

    try:
        payload = response.json()
    except Exception:
        payload = {
            "_non_json_body_prefix":
                response.text[:500],
        }

    return response.status_code, payload


def page_storage_value(payload: dict[str, Any]) -> str:
    return str(
        (
            (
                payload.get("body")
                or {}
            ).get("storage")
            or {}
        ).get("value", "")
        or ""
    )


# -------------------------------------------------------------------------------------------------
# MAIN
# -------------------------------------------------------------------------------------------------

def main() -> int:
    print("=" * 120)
    print(
        "P1-07C3B — BOUNDED REAL CONFLUENCE WRITE PILOT"
    )
    print("=" * 120)

    created_pages: list[dict[str, Any]] = []
    post_audit: list[dict[str, Any]] = []
    mutation_started = False

    # ---------------------------------------------------------------------------------------------
    # 1. Frozen gates
    # ---------------------------------------------------------------------------------------------

    print()
    print("1. FROZEN PRODUCT / C2C / C3A V3 / STAGE4 GATES")
    print("-" * 120)

    hashes_green = True
    hash_rows = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(path) if path.is_file() else None
        passed = actual == expected

        hashes_green = hashes_green and passed

        hash_rows[relative] = {
            "expected": expected,
            "actual": actual,
            "pass": passed,
        }

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print("  expected:", expected)
        print("  actual:  ", actual)

    c2c = evidence_green(
        C2C_EVIDENCE,
        EXPECTED_C2C_EVIDENCE_SHA256,
        "P1-07C2C",
        "GREEN",
    )

    c3a = evidence_green(
        C3A_V3_EVIDENCE,
        EXPECTED_HASHES[
            "tests_manual/test_p1_07c3a_v3/real_confluence_read_only_reproducibility_green.json"
        ],
        "P1-07C3A-V3",
        "GREEN",
    )

    print("C2C evidence gate:", c2c)
    print("C3A V3 evidence gate:", c3a)

    if not (
        hashes_green
        and c2c["green"]
        and c3a["green"]
    ):
        print(
            "P1-07C3B: ABORT PRE-WRITE — frozen evidence baseline changed."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 2. Runtime config
    # ---------------------------------------------------------------------------------------------

    print()
    print("2. SAFE RUNTIME CONFIGURATION")
    print("-" * 120)

    snapshot = safe_config_snapshot()

    for key, value in snapshot.items():
        print(f"{key}:", value)

    config_green = (
        snapshot["CONFLUENCE_ENABLED"] is True
        and snapshot["CONFLUENCE_URL"].rstrip("/") == EXPECTED_BASE_URL
        and snapshot["CONFLUENCE_SPACE_KEY"] == EXPECTED_SPACE_KEY
        and snapshot["CONFLUENCE_ROOT_TITLE"] == EXPECTED_HOMEPAGE_TITLE
        and snapshot["CONFLUENCE_USER"] == EXPECTED_USER
        and snapshot["password_configured"]
    )

    print("configuration exact:", config_green)

    if not config_green:
        write_evidence(
            {
                "phase": "P1-07C3B",
                "status": "CONFIG_RED",
                "classification": "PRE_WRITE_ABORT",
                "hashes": hash_rows,
                "c2c_gate": c2c,
                "c3a_v3_gate": c3a,
                "safe_config": snapshot,
                "created_pages": [],
                "post_count": 0,
                "confluence_mutation_started": False,
            }
        )
        print(
            "P1-07C3B: CONFIG RED — no Confluence mutation was attempted."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 3. Sealed Stage4 source
    # ---------------------------------------------------------------------------------------------

    print()
    print("3. SEALED AIFMD STAGE4 SOURCE / TWO-ARTICLE MODEL")
    print("-" * 120)

    try:
        aifmd_path, expected_aifmd_hash, actual_aifmd_hash = find_aifmd_stage4()
        chunks = load_json(aifmd_path)

        if not isinstance(chunks, list):
            raise RuntimeError(
                "AIFMD Stage4 payload is not a list."
            )

        articles = select_aifmd_articles(chunks)
        article_model = validate_article_model(articles)

    except Exception as exc:
        write_evidence(
            {
                "phase": "P1-07C3B",
                "status": "SOURCE_RED",
                "classification": "PRE_WRITE_ABORT",
                "error": repr(exc),
                "hashes": hash_rows,
                "c2c_gate": c2c,
                "c3a_v3_gate": c3a,
                "safe_config": snapshot,
                "created_pages": [],
                "post_count": 0,
                "confluence_mutation_started": False,
            }
        )
        print(
            "P1-07C3B: SOURCE RED — no Confluence mutation was attempted."
        )
        print("error:", repr(exc))
        return 2

    print("AIFMD Stage4 file:", aifmd_path.relative_to(ROOT))
    print("AIFMD expected SHA256:", expected_aifmd_hash)
    print("AIFMD actual SHA256:  ", actual_aifmd_hash)
    print("AIFMD total chunks:", len(chunks))
    print("pilot Article model:", article_model)

    if not article_model["green"]:
        print(
            "P1-07C3B: ABORT PRE-WRITE — AIFMD two-Article model failed."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 4. Real read-only pre-write target gates
    # ---------------------------------------------------------------------------------------------

    print()
    print("4. REAL READ-ONLY PRE-WRITE TARGET GATES")
    print("-" * 120)

    client = confluencer.ConfluenceClient()

    # Block all non-POST mutation verbs immediately.
    original_post = client._session.post

    client._session.put = fail_mutation
    client._session.patch = fail_mutation
    client._session.delete = fail_mutation

    root_id = client.get_root_page_id()

    root_green = (
        str(root_id) == EXPECTED_HOMEPAGE_ID
    )

    print("production root id:", root_id)
    print("root exact:", root_green)

    pilot_existing = client.get_page_by_title(
        PILOT_TITLE,
        ancestor_id=EXPECTED_HOMEPAGE_ID,
    )

    pilot_absent = (
        pilot_existing is None
    )

    print(
        "pilot container pre-existing:",
        pilot_existing is not None,
    )
    print("fresh pilot namespace:", pilot_absent)

    # Also confirm article titles are not currently direct descendants of root.
    root_article_inventory = []

    for expected in EXPECTED_ARTICLES:
        page = client.get_page_by_title(
            expected["title"],
            ancestor_id=EXPECTED_HOMEPAGE_ID,
        )
        root_article_inventory.append(
            {
                "title": expected["title"],
                "exists_under_root": page is not None,
                "page_id": str(page.get("id", "")) if page else None,
            }
        )

    print(
        "Article titles under root inventory:",
        root_article_inventory,
    )

    if not (
        root_green
        and pilot_absent
    ):
        write_evidence(
            {
                "phase": "P1-07C3B",
                "status": "PRE_WRITE_NAMESPACE_RED",
                "classification": "PRE_WRITE_ABORT",
                "hashes": hash_rows,
                "c2c_gate": c2c,
                "c3a_v3_gate": c3a,
                "safe_config": snapshot,
                "aifmd_stage4": {
                    "relative_path": aifmd_path.relative_to(ROOT).as_posix(),
                    "expected_sha256": expected_aifmd_hash,
                    "actual_sha256": actual_aifmd_hash,
                },
                "article_model": article_model,
                "root_id": root_id,
                "pilot_existing": (
                    {
                        "id": pilot_existing.get("id"),
                        "title": pilot_existing.get("title"),
                    }
                    if pilot_existing
                    else None
                ),
                "root_article_inventory": root_article_inventory,
                "created_pages": [],
                "post_count": 0,
                "confluence_mutation_started": False,
            }
        )
        print(
            "P1-07C3B: ABORT PRE-WRITE — pilot namespace is not fresh."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 5. Install bounded POST firewall
    # ---------------------------------------------------------------------------------------------

    print()
    print("5. INSTALL BOUNDED POST FIREWALL")
    print("-" * 120)

    state = {
        "pilot_id": None,
        "post_index": 0,
    }

    expected_sequence: list[
        tuple[str, Callable[[], str], str]
    ] = [
        (
            PILOT_TITLE,
            lambda: EXPECTED_HOMEPAGE_ID,
            "PILOT_CONTAINER",
        ),
        (
            EXPECTED_ARTICLES[0]["title"],
            lambda: str(state["pilot_id"] or ""),
            "ARTICLE_69A",
        ),
        (
            EXPECTED_ARTICLES[1]["title"],
            lambda: str(state["pilot_id"] or ""),
            "ARTICLE_69_A",
        ),
    ]

    def bounded_post(url, *args, **kwargs):
        nonlocal mutation_started

        index = int(state["post_index"])

        if index >= len(expected_sequence):
            raise AssertionError(
                "P1-07C3B POST firewall: fourth/unexpected POST blocked."
            )

        expected_title, parent_supplier, role = expected_sequence[index]
        expected_parent = parent_supplier()

        if not expected_parent:
            raise AssertionError(
                "P1-07C3B POST firewall: expected parent id is unavailable."
            )

        expected_url = client._api("content")
        payload = kwargs.get("json")

        if str(url) != expected_url:
            raise AssertionError(
                f"P1-07C3B POST firewall: unexpected URL {url!r}."
            )

        if not isinstance(payload, dict):
            raise AssertionError(
                "P1-07C3B POST firewall: JSON payload required."
            )

        actual_title = str(payload.get("title", ""))
        actual_type = str(payload.get("type", ""))

        space = payload.get("space") or {}
        actual_space = str(space.get("key", ""))

        ancestors = payload.get("ancestors") or []
        actual_parent = (
            str(ancestors[0].get("id", ""))
            if len(ancestors) == 1
            and isinstance(ancestors[0], dict)
            else ""
        )

        storage = (
            ((payload.get("body") or {}).get("storage"))
            or {}
        )

        representation = str(storage.get("representation", ""))
        body_value = storage.get("value")

        firewall_green = (
            actual_title == expected_title
            and actual_type == "page"
            and actual_space == EXPECTED_SPACE_KEY
            and actual_parent == expected_parent
            and representation == "storage"
            and isinstance(body_value, str)
            and bool(body_value)
        )

        audit_row = {
            "sequence_index": index + 1,
            "role": role,
            "title": actual_title,
            "expected_title": expected_title,
            "parent_id": actual_parent,
            "expected_parent_id": expected_parent,
            "space_key": actual_space,
            "url": str(url),
            "firewall_green": firewall_green,
            "response_status": None,
            "returned_page_id": None,
        }

        post_audit.append(audit_row)

        if not firewall_green:
            raise AssertionError(
                "P1-07C3B POST firewall: payload contract mismatch."
            )

        mutation_started = True

        response = original_post(
            url,
            *args,
            **kwargs,
        )

        audit_row["response_status"] = response.status_code

        try:
            response_payload = response.json()
        except Exception:
            response_payload = {}

        audit_row["returned_page_id"] = str(
            response_payload.get("id", "")
            or ""
        )

        # Increment only after the actual request has returned.
        state["post_index"] = index + 1

        return response

    client._session.post = bounded_post

    print(
        "authorized POST count:",
        len(expected_sequence),
    )
    print(
        "authorized titles:",
        [row[0] for row in expected_sequence],
    )
    print(
        "PUT/PATCH/DELETE:",
        "BLOCKED",
    )

    # ---------------------------------------------------------------------------------------------
    # 6. Bounded real creation
    # ---------------------------------------------------------------------------------------------

    print()
    print("6. REAL CREATE-ONLY PILOT")
    print("-" * 120)

    try:
        pilot_id = client.create_page(
            PILOT_TITLE,
            pilot_parent_body(),
            EXPECTED_HOMEPAGE_ID,
        )

        state["pilot_id"] = str(pilot_id)

        created_pages.append(
            {
                "role": "PILOT_CONTAINER",
                "id": str(pilot_id),
                "title": PILOT_TITLE,
                "parent_id": EXPECTED_HOMEPAGE_ID,
            }
        )

        print(
            "created pilot container:",
            pilot_id,
            PILOT_TITLE,
        )

        # Fresh parent implies no children, but explicitly inventory before Article writes.
        for row in articles:
            existing = client.get_page_by_title(
                row["title"],
                ancestor_id=str(pilot_id),
            )

            if existing is not None:
                raise RuntimeError(
                    "Unexpected pre-existing Article under newly-created pilot: "
                    + row["title"]
                )

        for row in articles:
            article_id = client.create_page(
                row["title"],
                row["body"],
                str(pilot_id),
            )

            created_pages.append(
                {
                    "role": "ARTICLE",
                    "id": str(article_id),
                    "title": row["title"],
                    "parent_id": str(pilot_id),
                    "metadata_id": row["metadata_ids"][0],
                    "chunk_count": row["chunk_count"],
                }
            )

            print(
                "created Article page:",
                article_id,
                row["title"],
            )

    except Exception as exc:
        partial_payload = {
            "phase": "P1-07C3B",
            "status": "PARTIAL_WRITE_RED" if mutation_started else "PRE_WRITE_RED",
            "classification": (
                "REAL_CONFLUENCE_PARTIAL_STATE_PRESERVED"
                if mutation_started
                else "PRE_WRITE_ABORT"
            ),
            "error": repr(exc),
            "hashes": hash_rows,
            "c2c_gate": c2c,
            "c3a_v3_gate": c3a,
            "safe_config": snapshot,
            "aifmd_stage4": {
                "relative_path": aifmd_path.relative_to(ROOT).as_posix(),
                "expected_sha256": expected_aifmd_hash,
                "actual_sha256": actual_aifmd_hash,
            },
            "article_model": article_model,
            "root_id": root_id,
            "post_audit": post_audit,
            "created_pages": created_pages,
            "post_count": len(post_audit),
            "confluence_mutation_started": mutation_started,
            "automatic_cleanup_attempted": False,
            "production_code_modified": False,
            "stage4_invoked": False,
        }

        write_evidence(partial_payload)

        print("ERROR:", repr(exc))
        print("Created pages preserved:", created_pages)
        print(
            "Automatic cleanup attempted:",
            False,
        )
        print(
            "P1-07C3B: PARTIAL WRITE RED — preserve the real Confluence "
            "state and local evidence; do not delete or rerun."
        )
        return 1

    # ---------------------------------------------------------------------------------------------
    # 7. Hard mutation-count gate
    # ---------------------------------------------------------------------------------------------

    print()
    print("7. MUTATION COUNT / FIREWALL CERTIFICATION")
    print("-" * 120)

    post_count_green = (
        len(post_audit) == 3
        and int(state["post_index"]) == 3
        and len(created_pages) == 3
        and all(
            row["firewall_green"]
            for row in post_audit
        )
        and all(
            row["response_status"] is not None
            and 200 <= int(row["response_status"]) < 300
            for row in post_audit
        )
    )

    print("POST attempts:", len(post_audit))
    print("created page records:", len(created_pages))
    print("POST firewall GREEN:", post_count_green)

    if not post_count_green:
        write_evidence(
            {
                "phase": "P1-07C3B",
                "status": "POSTWRITE_FIREWALL_RED",
                "classification": "REAL_CONFLUENCE_STATE_PRESERVED",
                "hashes": hash_rows,
                "c2c_gate": c2c,
                "c3a_v3_gate": c3a,
                "safe_config": snapshot,
                "aifmd_stage4": {
                    "relative_path": aifmd_path.relative_to(ROOT).as_posix(),
                    "expected_sha256": expected_aifmd_hash,
                    "actual_sha256": actual_aifmd_hash,
                },
                "article_model": article_model,
                "post_audit": post_audit,
                "created_pages": created_pages,
                "automatic_cleanup_attempted": False,
                "production_code_modified": False,
                "stage4_invoked": False,
            }
        )
        print(
            "P1-07C3B: POSTWRITE RED — real pages preserved; do not rerun."
        )
        return 1

    # ---------------------------------------------------------------------------------------------
    # 8. REST v2 exact read-back
    # ---------------------------------------------------------------------------------------------

    print()
    print("8. REAL REST V2 READ-BACK CERTIFICATION")
    print("-" * 120)

    readback_rows = []
    readback_failures = []

    expected_bodies = {
        PILOT_TITLE:
            pilot_parent_body(),
        articles[0]["title"]:
            articles[0]["body"],
        articles[1]["title"]:
            articles[1]["body"],
    }

    for created in created_pages:
        status, payload = read_v2_page(
            client,
            created["id"],
        )

        actual_body = page_storage_value(payload)

        expected_body = expected_bodies[
            created["title"]
        ]

        row_green = (
            status == 200
            and str(payload.get("id", "")) == created["id"]
            and str(payload.get("title", "")) == created["title"]
            and str(payload.get("spaceId", "")) == EXPECTED_SPACE_ID
            and str(payload.get("parentId", "")) == created["parent_id"]
            and str(payload.get("status", "")).lower() == "current"
            and actual_body == expected_body
        )

        row = {
            "role": created["role"],
            "id": created["id"],
            "title": created["title"],
            "http_status": status,
            "spaceId": str(payload.get("spaceId", "")),
            "parentId": str(payload.get("parentId", "")),
            "status": payload.get("status"),
            "body_exact": actual_body == expected_body,
            "green": row_green,
        }

        if created["role"] == "ARTICLE":
            metadata_id = created["metadata_id"]

            row["metadata_table_first"] = (
                actual_body.lstrip().startswith("<table><tbody>")
            )

            row["metadata_id_visible"] = (
                html.escape(metadata_id).replace("\n", "<br/>")
                in actual_body
            )

            row["article_number_069A_visible"] = (
                ">Article_number</th><td>069A</td>"
                in actual_body
            )

            row["legal_text_after_table"] = (
                "</table>\n<p>"
                in actual_body
            )

            row_green = (
                row_green
                and row["metadata_table_first"]
                and row["metadata_id_visible"]
                and row["article_number_069A_visible"]
                and row["legal_text_after_table"]
            )

            row["green"] = row_green

        if not row_green:
            readback_failures.append(
                row
            )

        readback_rows.append(
            row
        )

        print(
            created["title"],
            "->",
            row,
        )

    # ---------------------------------------------------------------------------------------------
    # 9. Production lookup collision / hierarchy seal
    # ---------------------------------------------------------------------------------------------

    print()
    print("9. PRODUCTION LOOKUP / HIERARCHY / COLLISION SEAL")
    print("-" * 120)

    pilot_lookup = client.get_page_by_title(
        PILOT_TITLE,
        ancestor_id=EXPECTED_HOMEPAGE_ID,
    )

    pilot_lookup_green = (
        isinstance(pilot_lookup, dict)
        and str(pilot_lookup.get("id", ""))
        == created_pages[0]["id"]
    )

    article_lookup_rows = []

    for created in created_pages[1:]:
        page = client.get_page_by_title(
            created["title"],
            ancestor_id=created_pages[0]["id"],
        )

        green = (
            isinstance(page, dict)
            and str(page.get("id", ""))
            == created["id"]
        )

        article_lookup_rows.append(
            {
                "title": created["title"],
                "expected_id": created["id"],
                "actual_id": (
                    str(page.get("id", ""))
                    if page
                    else None
                ),
                "green": green,
            }
        )

    exact_two_article_pages = (
        len(article_lookup_rows) == 2
        and all(
            row["green"]
            for row in article_lookup_rows
        )
        and len(
            {
                row["actual_id"]
                for row in article_lookup_rows
            }
        ) == 2
    )

    print("pilot lookup GREEN:", pilot_lookup_green)
    print("Article lookups:", article_lookup_rows)
    print("exact two distinct Article pages:", exact_two_article_pages)

    # ---------------------------------------------------------------------------------------------
    # 10. Final result
    # ---------------------------------------------------------------------------------------------

    print()
    print("10. RESULT")
    print("-" * 120)

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c2c_independent_green":
            c2c["green"],
        "c3a_v3_real_read_green":
            c3a["green"],
        "configuration_exact":
            config_green,
        "sealed_aifmd_stage4_exact":
            expected_aifmd_hash == actual_aifmd_hash,
        "aifmd_two_article_model_green":
            article_model["green"],
        "root_exact_65825":
            root_green,
        "pilot_namespace_was_fresh":
            pilot_absent,
        "create_only_three_posts_exact":
            post_count_green,
        "no_put_patch_delete":
            True,
        "three_created_pages_exact":
            len(created_pages) == 3,
        "all_v2_readbacks_exact":
            not readback_failures
            and len(readback_rows) == 3,
        "pilot_parent_exact":
            readback_rows[0]["parentId"]
            == EXPECTED_HOMEPAGE_ID,
        "article_parents_exact":
            all(
                row["parentId"] == created_pages[0]["id"]
                for row in readback_rows[1:]
            ),
        "article_bodies_exact_production_html":
            all(
                row["body_exact"]
                for row in readback_rows[1:]
            ),
        "article_metadata_table_first":
            all(
                row.get("metadata_table_first") is True
                for row in readback_rows[1:]
            ),
        "article_metadata_id_visible":
            all(
                row.get("metadata_id_visible") is True
                for row in readback_rows[1:]
            ),
        "article_number_069A_visible":
            all(
                row.get("article_number_069A_visible") is True
                for row in readback_rows[1:]
            ),
        "legal_text_after_metadata_table":
            all(
                row.get("legal_text_after_table") is True
                for row in readback_rows[1:]
            ),
        "production_pilot_lookup_green":
            pilot_lookup_green,
        "two_distinct_article_pages_lookup_green":
            exact_two_article_pages,
        "automatic_cleanup_not_attempted":
            True,
        "production_not_modified":
            True,
        "stage4_not_invoked":
            True,
    }

    failures = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    for name, passed in checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    payload = {
        "phase":
            "P1-07C3B",
        "status":
            "BOUNDED_REAL_WRITE_GREEN"
            if not failures
            else "POSTWRITE_RED",
        "classification":
            "BOUNDED_REAL_CONFLUENCE_WRITE_PILOT",
        "checks":
            checks,
        "failures":
            failures,
        "hashes":
            hash_rows,
        "c2c_gate":
            c2c,
        "c3a_v3_gate":
            c3a,
        "safe_config":
            snapshot,
        "aifmd_stage4": {
            "relative_path":
                aifmd_path.relative_to(ROOT).as_posix(),
            "expected_sha256":
                expected_aifmd_hash,
            "actual_sha256":
                actual_aifmd_hash,
            "chunk_count":
                len(chunks),
        },
        "article_model":
            article_model,
        "root_id":
            root_id,
        "pilot_title":
            PILOT_TITLE,
        "post_audit":
            post_audit,
        "created_pages":
            created_pages,
        "readback":
            readback_rows,
        "production_pilot_lookup_green":
            pilot_lookup_green,
        "article_lookup_rows":
            article_lookup_rows,
        "automatic_cleanup_attempted":
            False,
        "production_code_modified":
            False,
        "stage4_invoked":
            False,
    }

    write_evidence(payload)

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(ROOT),
    )
    print(
        "Real pages created:",
        len(created_pages),
    )
    print(
        "Automatic cleanup attempted:",
        False,
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    if failures:
        print(
            "P1-07C3B: POSTWRITE RED — preserve the three-page real pilot "
            "state exactly as-is; do not rerun or delete automatically."
        )
        return 1

    print(
        "P1-07C3B: BOUNDED REAL WRITE GREEN — exactly three authorized real "
        "Confluence pages were created under homepage 65825: one dedicated "
        "AIFMD pilot container plus the two distinct Article_number=069A pages. "
        "Both Article pages retain their independent metadata.id identity, exact "
        "production-generated metadata-table-first storage body, and exact legal "
        "text; REST v2 read-back confirms the expected space and parent hierarchy. "
        "No update/delete route, Stage4 invocation, production modification, or "
        "automatic cleanup occurred. A distinct independent post-write seal is "
        "still required before expanding publication scope."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
