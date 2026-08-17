from __future__ import annotations

"""
P1-07C3B2 — INDEPENDENT REAL POST-WRITE CONFLUENCE GREEN SEAL

Purpose
-------
Independently certify the three EXISTING real Confluence pages created by the
historical bounded C3B pilot, after C3B1 proved that Confluence canonicalizes
storage HTML while preserving semantics.

This harness is deliberately READ-ONLY and does NOT reuse C3B/C3B1 behavioral
helpers as the certification oracle.

Historical real pages
---------------------
Homepage:
    65825   ekb_space

Pilot container:
    2981890 EKB_RPC_PILOT_AIFMD_069A

Article pages:
    3080195 Article 69a : Assessment of the passport regime
    3080211 Article 69-a : Other review

Independent oracle
------------------
The expected Article contract is reconstructed directly from the sealed AIFMD
Stage4 chunk corpus:
- logical Article type: missing/blank content_type means Article;
- authoritative source-object identity: metadata.id;
- select exactly the two Article_number=069A source objects;
- reconstruct stable page metadata rows independently;
- reconstruct exact legal paragraph sequence from chunk_index order;
- compare semantic table rows and legal paragraphs against the REAL Confluence
  storage body after Confluence-safe parsing/newline normalization.

This harness does NOT call these production helpers to derive the oracle:
    confluencer._group_chunks_by_article
    confluencer._publication_group_key
    confluencer._page_metadata_rows
    confluencer._build_article_body

Real Confluence surface checks
------------------------------
Using REST v2 GET only:
- page 2981890 is current, spaceId=65718, parentId=65825;
- pages 3080195 / 3080211 are current, spaceId=65718, parentId=2981890;
- pilot direct children are EXACTLY those two Article pages;
- pilot descendants are EXACTLY those two pages (no extra descendant content);
- each Article body starts with the metadata table;
- metadata table rows are exact vs independent Stage4 oracle;
- excluded chunk-local fields are absent;
- metadata.id is exact and distinct;
- Article_number is 069A on both;
- legal paragraphs are exact, in chunk_index order;
- chunk counts are exactly 1 and 4;
- no page-per-chunk split exists.

Safety
------
- POST / PUT / PATCH / DELETE blocked on the real session;
- product write helpers blocked;
- no production code modification;
- no Stage4 invocation;
- no cleanup/delete;
- only local C3B2 evidence JSON is written.

A GREEN result closes the first bounded real Confluence write pilot. It still
does NOT authorize an immediate 5,073-page bulk publication; expansion should
remain staged/batched with explicit operational controls.
"""

from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import confluencer


# =================================================================================================
# Frozen target / forensic chain
# =================================================================================================

EXPECTED_BASE_URL = "https://poubelletest100.atlassian.net/wiki"
EXPECTED_USER = "poubelletest100@gmail.com"
EXPECTED_SPACE_KEY = "ekbspace"
EXPECTED_SPACE_ID = "65718"
EXPECTED_HOMEPAGE_ID = "65825"
EXPECTED_HOMEPAGE_TITLE = "ekb_space"

PILOT_ID = "2981890"
PILOT_TITLE = "EKB_RPC_PILOT_AIFMD_069A"

AIFMD_DOCUMENT = "02011L0061-20260416"
AIFMD_ARTICLE_NUMBER = "069A"

EXPECTED_ARTICLES = [
    {
        "title":
            "Article 69a : Assessment of the passport regime",
        "page_id":
            "3080195",
        "metadata_id":
            "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
            "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69a > 069A",
        "chunk_count":
            1,
        "chunk_indexes":
            [0],
    },
    {
        "title":
            "Article 69-a : Other review",
        "page_id":
            "3080211",
        "metadata_id":
            "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
            "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69-a > 069A",
        "chunk_count":
            4,
        "chunk_indexes":
            [0, 1, 2, 3],
    },
]

EXCLUDED_PAGE_METADATA_KEYS = {
    "chunk_index",
    "chunk_total",
    "source_char_start",
    "source_char_end",
    "legal_address_occurrences",
}

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c2c_independent_post_patch_confluencer_behavioral_green.py":
        "1fdc81171d5aae925321969f3b57cfee180913f2e12e8b0d289c903216b293d0",
    "tests_manual/test_p1_07c3a_v3_real_confluence_read_only_reproducibility.py":
        "9447140022ea27d170eca6458d1199b3d3c1638356a4b8da31aca2c69ff30ab4",
    "tests_manual/test_p1_07c3a_v3/real_confluence_read_only_reproducibility_green.json":
        "b10bf5c31684e660f98a774970a6c89e29bb5022f0d87e4300d1c2a39586a737",
    "tests_manual/test_p1_07c3b_bounded_real_confluence_write_pilot.py":
        "b0185056b91247350745222cd8e8cdb3b535e0aa2966bca605cfcd07ecdd6798",
    "tests_manual/test_p1_07c3b1_real_confluence_storage_body_normalization_anatomy.py":
        "3a3251893a549c4ea613ecad9f6be54793aef5b07dfc3ad151776a588d8a27fc",
    "tests_manual/test_p1_07c3b1/real_storage_body_normalization_anatomy.json":
        "d92fe34e24be41b75072d25be2f02412d5b4da652b0aae21175698f7cfd7e5d4",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

C3B_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b"
    / "bounded_real_write_pilot_evidence.json"
)

EXPECTED_C3B_EVIDENCE_SHA256 = (
    "4fb4a048aca51948ad48d69fe55794ddae15f75ece7a742307852090ea48c754"
)

C3B1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b1"
    / "real_storage_body_normalization_anatomy.json"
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
    / "test_p1_07c3b2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "independent_real_post_write_green.json"
)


# =================================================================================================
# Basic helpers
# =================================================================================================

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


def normalize_newlines(value: str) -> str:
    return value.replace("\r\n", "\n").replace("\r", "\n")


def logical_content_type(metadata: dict[str, Any]) -> str:
    return str(
        metadata.get("content_type", "article")
        or "article"
    ).strip().casefold()


def fail_mutation(*args, **kwargs):
    raise AssertionError(
        "P1-07C3B2 READ-ONLY violation: mutation route invoked."
    )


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


# =================================================================================================
# Forensic evidence gates
# =================================================================================================

def c3b_gate() -> dict[str, Any]:
    if not C3B_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C3B evidence missing",
        }

    actual_sha = digest(C3B_EVIDENCE)
    payload = load_json(C3B_EVIDENCE)
    checks = payload.get("checks") or {}

    false_checks = sorted(
        key
        for key, value in checks.items()
        if value is False
    )

    created = payload.get("created_pages") or []

    created_map = {
        str(row.get("title", "")):
            str(row.get("id", ""))
        for row in created
        if isinstance(row, dict)
    }

    expected_created = {
        PILOT_TITLE:
            PILOT_ID,
        EXPECTED_ARTICLES[0]["title"]:
            EXPECTED_ARTICLES[0]["page_id"],
        EXPECTED_ARTICLES[1]["title"]:
            EXPECTED_ARTICLES[1]["page_id"],
    }

    green = (
        actual_sha == EXPECTED_C3B_EVIDENCE_SHA256
        and payload.get("phase") == "P1-07C3B"
        and payload.get("status") == "POSTWRITE_RED"
        and payload.get("classification")
        == "BOUNDED_REAL_CONFLUENCE_WRITE_PILOT"
        and false_checks
        == [
            "all_v2_readbacks_exact",
            "article_bodies_exact_production_html",
        ]
        and created_map == expected_created
        and payload.get("automatic_cleanup_attempted") is False
        and payload.get("production_code_modified") is False
        and payload.get("stage4_invoked") is False
    )

    return {
        "green":
            green,
        "sha256":
            actual_sha,
        "false_checks":
            false_checks,
        "created_pages":
            created_map,
    }


def c3b1_gate() -> dict[str, Any]:
    if not C3B1_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C3B1 evidence missing",
        }

    actual_sha = digest(C3B1_EVIDENCE)
    payload = load_json(C3B1_EVIDENCE)

    green = (
        actual_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b1/real_storage_body_normalization_anatomy.json"
        ]
        and payload.get("phase") == "P1-07C3B1"
        and payload.get("status") == "GREEN_DIAGNOSTIC"
        and payload.get("classification")
        == "HARNESS_RECONCILIATION_CANDIDATE_CONFLUENCE_STORAGE_CANONICALIZATION"
        and payload.get("semantic_preservation_green") is True
        and payload.get("confluence_mutation_invoked") is False
        and payload.get("network_mode") == "GET_ONLY"
        and payload.get("production_code_modified") is False
        and payload.get("stage4_invoked") is False
    )

    return {
        "green":
            green,
        "sha256":
            actual_sha,
        "status":
            payload.get("status"),
        "classification":
            payload.get("classification"),
    }


# =================================================================================================
# Sealed Stage4 independent oracle
# =================================================================================================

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

        if relative in result:
            raise RuntimeError(
                f"Duplicate Stage4 checksum entry: {relative}"
            )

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
            f"Expected exactly one AIFMD Stage4 file, got {len(matches)}."
        )

    relative, expected_hash = matches[0]
    path = STAGE4_ROOT / Path(relative)

    if not path.is_file():
        raise RuntimeError(
            f"Missing sealed AIFMD Stage4 file: {path}"
        )

    actual_hash = digest(path)

    if actual_hash != expected_hash:
        raise RuntimeError(
            "Sealed AIFMD Stage4 checksum mismatch."
        )

    return path, expected_hash, actual_hash


def independent_article_oracle(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Build the expected two AIFMD Article pages directly from metadata.id.

    No production Confluence grouping/body helper is called here.
    """
    by_id: dict[str, list[tuple[int, dict[str, Any]]]] = {}

    for encounter_index, chunk in enumerate(chunks):
        metadata = chunk.get("metadata", {})

        if logical_content_type(metadata) != "article":
            continue

        if str(
            metadata.get("Article_number", "")
            or ""
        ).strip().upper() != AIFMD_ARTICLE_NUMBER:
            continue

        metadata_id = str(
            metadata.get("id", "")
            or ""
        ).strip()

        if not metadata_id:
            raise RuntimeError(
                "Selected AIFMD 069A chunk missing metadata.id."
            )

        by_id.setdefault(
            metadata_id,
            [],
        ).append(
            (
                encounter_index,
                chunk,
            )
        )

    if set(by_id) != {
        row["metadata_id"]
        for row in EXPECTED_ARTICLES
    }:
        raise RuntimeError(
            "Independent AIFMD 069A metadata.id set changed."
        )

    output = []

    for expected in EXPECTED_ARTICLES:
        rows = by_id[
            expected["metadata_id"]
        ]

        page_chunks = [
            chunk
            for _, chunk in rows
        ]

        titles = {
            str(
                chunk.get("metadata", {}).get(
                    "Article_Title",
                    "",
                )
                or ""
            )
            for chunk in page_chunks
        }

        numbers = {
            str(
                chunk.get("metadata", {}).get(
                    "Article_number",
                    "",
                )
                or ""
            )
            for chunk in page_chunks
        }

        ids = {
            str(
                chunk.get("metadata", {}).get(
                    "id",
                    "",
                )
                or ""
            )
            for chunk in page_chunks
        }

        if titles != {expected["title"]}:
            raise RuntimeError(
                f"Title instability for {expected['metadata_id']}"
            )

        if numbers != {AIFMD_ARTICLE_NUMBER}:
            raise RuntimeError(
                f"Article_number instability for {expected['metadata_id']}"
            )

        if ids != {expected["metadata_id"]}:
            raise RuntimeError(
                f"metadata.id instability for {expected['metadata_id']}"
            )

        ordered_chunks = sorted(
            page_chunks,
            key=lambda chunk: int(
                chunk.get("metadata", {}).get(
                    "chunk_index",
                    0,
                )
            ),
        )

        chunk_indexes = [
            int(
                chunk.get("metadata", {}).get(
                    "chunk_index",
                    0,
                )
            )
            for chunk in ordered_chunks
        ]

        if chunk_indexes != expected["chunk_indexes"]:
            raise RuntimeError(
                f"chunk_index domain changed for {expected['title']}: "
                f"{chunk_indexes!r}"
            )

        if len(ordered_chunks) != expected["chunk_count"]:
            raise RuntimeError(
                f"chunk count changed for {expected['title']}"
            )

        first_metadata = ordered_chunks[0].get(
            "metadata",
            {},
        )

        metadata_rows = []

        for key, value in first_metadata.items():
            if key in EXCLUDED_PAGE_METADATA_KEYS:
                continue

            if key == "id":
                rendered = expected["metadata_id"]

            elif isinstance(
                value,
                (
                    dict,
                    list,
                    tuple,
                    set,
                ),
            ):
                rendered = json.dumps(
                    value,
                    ensure_ascii=False,
                    sort_keys=True,
                    default=str,
                )

            else:
                rendered = str(
                    value
                    if value is not None
                    else ""
                )

            metadata_rows.append(
                (
                    str(key),
                    normalize_newlines(rendered),
                )
            )

        if not any(
            key == "id"
            for key, _ in metadata_rows
        ):
            metadata_rows.insert(
                0,
                (
                    "id",
                    expected["metadata_id"],
                ),
            )

        legal_paragraphs = [
            normalize_newlines(
                str(
                    chunk.get("text", "")
                    or ""
                )
            )
            for chunk in ordered_chunks
        ]

        if any(
            not paragraph
            for paragraph in legal_paragraphs
        ):
            raise RuntimeError(
                f"Unexpected empty selected Article chunk: {expected['title']}"
            )

        output.append(
            {
                "title":
                    expected["title"],
                "page_id":
                    expected["page_id"],
                "metadata_id":
                    expected["metadata_id"],
                "chunk_count":
                    len(ordered_chunks),
                "chunk_indexes":
                    chunk_indexes,
                "metadata_rows":
                    metadata_rows,
                "legal_paragraphs":
                    legal_paragraphs,
            }
        )

    return output


# =================================================================================================
# Semantic storage parser
# =================================================================================================

class PageStorageParser(HTMLParser):
    """
    Parse the Confluence storage body semantically.

    - captures the FIRST table's <tr><th>...</th><td>...</td></tr> rows;
    - converts <br>, <br/>, <br /> to '\n';
    - captures each <p> AFTER the first table as one legal paragraph.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)

        self.table_seen = False
        self.in_first_table = False
        self.first_table_closed = False

        self.in_tr = False
        self.in_th = False
        self.in_td = False

        self.current_th: list[str] = []
        self.current_td: list[str] = []
        self.metadata_rows: list[tuple[str, str]] = []

        self.in_legal_p = False
        self.current_p: list[str] = []
        self.legal_paragraphs: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        name = tag.casefold()

        if name == "table" and not self.table_seen:
            self.table_seen = True
            self.in_first_table = True
            return

        if self.in_first_table:
            if name == "tr":
                self.in_tr = True
                self.current_th = []
                self.current_td = []
            elif name == "th" and self.in_tr:
                self.in_th = True
            elif name == "td" and self.in_tr:
                self.in_td = True
            elif name == "br":
                if self.in_th:
                    self.current_th.append("\n")
                if self.in_td:
                    self.current_td.append("\n")
            return

        if self.first_table_closed:
            if name == "p":
                self.in_legal_p = True
                self.current_p = []
            elif name == "br" and self.in_legal_p:
                self.current_p.append("\n")

    def handle_startendtag(self, tag: str, attrs) -> None:
        if tag.casefold() == "br":
            if self.in_first_table:
                if self.in_th:
                    self.current_th.append("\n")
                if self.in_td:
                    self.current_td.append("\n")
            elif self.first_table_closed and self.in_legal_p:
                self.current_p.append("\n")

    def handle_endtag(self, tag: str) -> None:
        name = tag.casefold()

        if self.in_first_table:
            if name == "th":
                self.in_th = False

            elif name == "td":
                self.in_td = False

            elif name == "tr":
                if self.in_tr:
                    self.metadata_rows.append(
                        (
                            normalize_newlines(
                                "".join(
                                    self.current_th
                                )
                            ),
                            normalize_newlines(
                                "".join(
                                    self.current_td
                                )
                            ),
                        )
                    )

                self.in_tr = False
                self.in_th = False
                self.in_td = False
                self.current_th = []
                self.current_td = []

            elif name == "table":
                self.in_first_table = False
                self.first_table_closed = True

            return

        if self.first_table_closed and name == "p" and self.in_legal_p:
            self.legal_paragraphs.append(
                normalize_newlines(
                    "".join(
                        self.current_p
                    )
                )
            )
            self.in_legal_p = False
            self.current_p = []

    def handle_data(self, data: str) -> None:
        if self.in_first_table:
            if self.in_th:
                self.current_th.append(data)
            if self.in_td:
                self.current_td.append(data)

        elif self.first_table_closed and self.in_legal_p:
            self.current_p.append(data)


def parse_storage_semantics(
    storage_body: str,
) -> dict[str, Any]:
    parser = PageStorageParser()
    parser.feed(storage_body)
    parser.close()

    return {
        "starts_with_table":
            storage_body.lstrip().lower().startswith("<table"),
        "metadata_rows":
            parser.metadata_rows,
        "legal_paragraphs":
            parser.legal_paragraphs,
    }


# =================================================================================================
# Real read-only REST helpers
# =================================================================================================

def response_json(response) -> Any:
    try:
        return response.json()
    except Exception:
        return {
            "_non_json_body_prefix":
                response.text[:500],
        }


def get_page(
    client: confluencer.ConfluenceClient,
    page_id: str,
) -> tuple[int, dict[str, Any]]:
    response = client._session.get(
        f"{client.base_url}/api/v2/pages/{page_id}",
        params={
            "body-format":
                "storage",
        },
        headers={
            "Accept":
                "application/json",
        },
        timeout=config.REQUEST_TIMEOUT,
    )

    return (
        response.status_code,
        response_json(response),
    )


def get_all_paginated_results(
    client: confluencer.ConfluenceClient,
    first_url: str,
    params: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[int]]:
    """
    Follow the v2 JSON _links.next path. All calls remain GET-only.
    """
    results: list[dict[str, Any]] = []
    statuses: list[int] = []

    url = first_url
    current_params: dict[str, Any] | None = dict(params)

    for _ in range(20):
        response = client._session.get(
            url,
            params=current_params,
            headers={
                "Accept":
                    "application/json",
            },
            timeout=config.REQUEST_TIMEOUT,
        )

        statuses.append(
            response.status_code
        )

        payload = response_json(
            response
        )

        if response.status_code != 200:
            return results, statuses

        if not isinstance(payload, dict):
            return results, statuses

        page_results = payload.get("results") or []

        if not isinstance(page_results, list):
            return results, statuses

        results.extend(
            row
            for row in page_results
            if isinstance(row, dict)
        )

        links = payload.get("_links") or {}
        next_value = links.get("next")

        if not next_value:
            return results, statuses

        next_text = str(next_value)

        if next_text.startswith("http://") or next_text.startswith("https://"):
            url = next_text
        else:
            # Atlassian v2 normally returns a context-relative next path.
            if next_text.startswith("/wiki/"):
                url = (
                    client.base_url.removesuffix("/wiki")
                    + next_text
                )
            elif next_text.startswith("/"):
                url = (
                    client.base_url
                    + next_text
                )
            else:
                url = (
                    client.base_url
                    + "/"
                    + next_text
                )

        current_params = None

    raise RuntimeError(
        "Pagination exceeded 20 pages; aborting."
    )


def storage_value(payload: dict[str, Any]) -> str:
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


# =================================================================================================
# Main
# =================================================================================================

def main() -> int:
    print("=" * 120)
    print(
        "P1-07C3B2 — INDEPENDENT REAL POST-WRITE CONFLUENCE GREEN SEAL"
    )
    print("=" * 120)

    # ---------------------------------------------------------------------------------------------
    # 1. Frozen chain
    # ---------------------------------------------------------------------------------------------

    print()
    print("1. FROZEN PRODUCT / C3B / C3B1 / STAGE4 GATES")
    print("-" * 120)

    hashes_green = True
    hash_rows = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = (
            digest(path)
            if path.is_file()
            else None
        )
        passed = (
            actual == expected
        )

        hashes_green = (
            hashes_green
            and passed
        )

        hash_rows[relative] = {
            "expected":
                expected,
            "actual":
                actual,
            "pass":
                passed,
        }

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  expected:",
            expected,
        )
        print(
            "  actual:  ",
            actual,
        )

    c3b = c3b_gate()
    c3b1 = c3b1_gate()

    print(
        "C3B forensic gate:",
        c3b,
    )
    print(
        "C3B1 diagnostic gate:",
        c3b1,
    )

    if not (
        hashes_green
        and c3b["green"]
        and c3b1["green"]
    ):
        print(
            "P1-07C3B2: ABORT — frozen forensic chain changed."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 2. Config / firewall
    # ---------------------------------------------------------------------------------------------

    print()
    print("2. SAFE REAL TARGET / GET-ONLY FIREWALL")
    print("-" * 120)

    snapshot = safe_config_snapshot()

    for key, value in snapshot.items():
        print(
            f"{key}:",
            value,
        )

    config_green = (
        snapshot["CONFLUENCE_ENABLED"] is True
        and snapshot["CONFLUENCE_URL"].rstrip("/")
        == EXPECTED_BASE_URL
        and snapshot["CONFLUENCE_SPACE_KEY"]
        == EXPECTED_SPACE_KEY
        and snapshot["CONFLUENCE_ROOT_TITLE"]
        == EXPECTED_HOMEPAGE_TITLE
        and snapshot["CONFLUENCE_USER"]
        == EXPECTED_USER
        and snapshot["password_configured"]
    )

    print(
        "configuration exact:",
        config_green,
    )

    if not config_green:
        print(
            "P1-07C3B2: CONFIG RED — no network request sent."
        )
        return 2

    client = confluencer.ConfluenceClient()

    client._session.post = fail_mutation
    client._session.put = fail_mutation
    client._session.patch = fail_mutation
    client._session.delete = fail_mutation

    client.create_page = fail_mutation
    client.update_page = fail_mutation
    client.create_or_update_page = fail_mutation

    print(
        "POST/PUT/PATCH/DELETE blocked:",
        True,
    )
    print(
        "product write helpers blocked:",
        True,
    )

    # ---------------------------------------------------------------------------------------------
    # 3. Independent Stage4 oracle
    # ---------------------------------------------------------------------------------------------

    print()
    print("3. INDEPENDENT SEALED STAGE4 ORACLE")
    print("-" * 120)

    aifmd_path, aifmd_expected_hash, aifmd_actual_hash = (
        find_aifmd_stage4()
    )

    chunks = load_json(
        aifmd_path
    )

    if not isinstance(chunks, list):
        print(
            "P1-07C3B2: SOURCE RED — AIFMD Stage4 payload is not a list."
        )
        return 2

    oracle = independent_article_oracle(
        chunks
    )

    print(
        "AIFMD Stage4:",
        aifmd_path.relative_to(ROOT),
    )
    print(
        "AIFMD expected SHA256:",
        aifmd_expected_hash,
    )
    print(
        "AIFMD actual SHA256:  ",
        aifmd_actual_hash,
    )
    print(
        "AIFMD total chunks:",
        len(chunks),
    )
    print(
        "independent Article oracle:",
        [
            {
                "title":
                    row["title"],
                "page_id":
                    row["page_id"],
                "metadata_id":
                    row["metadata_id"],
                "chunk_count":
                    row["chunk_count"],
                "chunk_indexes":
                    row["chunk_indexes"],
                "metadata_row_count":
                    len(row["metadata_rows"]),
            }
            for row in oracle
        ],
    )

    # ---------------------------------------------------------------------------------------------
    # 4. Real page identities / bodies
    # ---------------------------------------------------------------------------------------------

    print()
    print("4. REAL REST V2 PAGE IDENTITY / SEMANTIC BODY CERTIFICATION")
    print("-" * 120)

    pilot_status, pilot_payload = get_page(
        client,
        PILOT_ID,
    )

    pilot_green = (
        pilot_status == 200
        and str(pilot_payload.get("id", ""))
        == PILOT_ID
        and str(pilot_payload.get("title", ""))
        == PILOT_TITLE
        and str(pilot_payload.get("spaceId", ""))
        == EXPECTED_SPACE_ID
        and str(pilot_payload.get("parentId", ""))
        == EXPECTED_HOMEPAGE_ID
        and str(pilot_payload.get("status", "")).casefold()
        == "current"
    )

    print(
        "pilot page:",
        {
            "http_status":
                pilot_status,
            "id":
                pilot_payload.get("id"),
            "title":
                pilot_payload.get("title"),
            "spaceId":
                pilot_payload.get("spaceId"),
            "parentId":
                pilot_payload.get("parentId"),
            "status":
                pilot_payload.get("status"),
            "green":
                pilot_green,
        },
    )

    page_rows = []
    page_failures = []

    for expected in oracle:
        status, payload = get_page(
            client,
            expected["page_id"],
        )

        body = storage_value(
            payload
        )

        parsed = parse_storage_semantics(
            body
        )

        actual_metadata_rows = [
            (
                normalize_newlines(key),
                normalize_newlines(value),
            )
            for key, value in (
                parsed["metadata_rows"]
            )
        ]

        actual_legal_paragraphs = [
            normalize_newlines(value)
            for value in (
                parsed["legal_paragraphs"]
            )
        ]

        excluded_present = sorted(
            set(
                key
                for key, _ in actual_metadata_rows
            )
            & EXCLUDED_PAGE_METADATA_KEYS
        )

        metadata_dict = {
            key:
                value
            for key, value in (
                actual_metadata_rows
            )
        }

        identity_green = (
            status == 200
            and str(payload.get("id", ""))
            == expected["page_id"]
            and str(payload.get("title", ""))
            == expected["title"]
            and str(payload.get("spaceId", ""))
            == EXPECTED_SPACE_ID
            and str(payload.get("parentId", ""))
            == PILOT_ID
            and str(payload.get("status", "")).casefold()
            == "current"
        )

        metadata_rows_green = (
            actual_metadata_rows
            == expected["metadata_rows"]
        )

        legal_paragraphs_green = (
            actual_legal_paragraphs
            == expected["legal_paragraphs"]
        )

        page_green = (
            identity_green
            and parsed["starts_with_table"]
            and metadata_rows_green
            and not excluded_present
            and metadata_dict.get("id")
            == expected["metadata_id"]
            and metadata_dict.get("Article_number")
            == AIFMD_ARTICLE_NUMBER
            and metadata_dict.get("Article_Title")
            == expected["title"]
            and legal_paragraphs_green
            and len(actual_legal_paragraphs)
            == expected["chunk_count"]
        )

        row = {
            "page_id":
                expected["page_id"],
            "title":
                expected["title"],
            "http_status":
                status,
            "spaceId":
                str(payload.get("spaceId", "")),
            "parentId":
                str(payload.get("parentId", "")),
            "status":
                payload.get("status"),
            "identity_green":
                identity_green,
            "metadata_table_first":
                parsed["starts_with_table"],
            "metadata_rows_exact":
                metadata_rows_green,
            "expected_metadata_row_count":
                len(expected["metadata_rows"]),
            "actual_metadata_row_count":
                len(actual_metadata_rows),
            "excluded_chunk_local_fields_present":
                excluded_present,
            "metadata_id_exact":
                metadata_dict.get("id")
                == expected["metadata_id"],
            "article_number_069A_exact":
                metadata_dict.get("Article_number")
                == AIFMD_ARTICLE_NUMBER,
            "article_title_exact":
                metadata_dict.get("Article_Title")
                == expected["title"],
            "expected_chunk_count":
                expected["chunk_count"],
            "expected_chunk_indexes":
                expected["chunk_indexes"],
            "actual_legal_paragraph_count":
                len(actual_legal_paragraphs),
            "legal_paragraphs_exact_and_ordered":
                legal_paragraphs_green,
            "green":
                page_green,
        }

        page_rows.append(
            row
        )

        if not page_green:
            page_failures.append(
                {
                    "row":
                        row,
                    "expected_metadata_rows":
                        expected["metadata_rows"],
                    "actual_metadata_rows":
                        actual_metadata_rows,
                    "expected_legal_paragraphs":
                        expected["legal_paragraphs"],
                    "actual_legal_paragraphs":
                        actual_legal_paragraphs,
                }
            )

        print(
            expected["title"],
            "->",
            row,
        )

    # ---------------------------------------------------------------------------------------------
    # 5. Real hierarchy surface
    # ---------------------------------------------------------------------------------------------

    print()
    print("5. REAL PILOT SUBTREE SURFACE SEAL")
    print("-" * 120)

    direct_children_url = (
        f"{client.base_url}/api/v2/pages/{PILOT_ID}/direct-children"
    )

    direct_children, direct_statuses = get_all_paginated_results(
        client,
        direct_children_url,
        {
            "limit":
                250,
        },
    )

    descendants_url = (
        f"{client.base_url}/api/v2/pages/{PILOT_ID}/descendants"
    )

    descendants, descendant_statuses = get_all_paginated_results(
        client,
        descendants_url,
        {
            "limit":
                250,
            "depth":
                10,
        },
    )

    expected_child_map = {
        row["page_id"]:
            row["title"]
        for row in EXPECTED_ARTICLES
    }

    direct_child_map = {
        str(row.get("id", "")):
            {
                "title":
                    str(row.get("title", "")),
                "type":
                    str(row.get("type", "")),
                "spaceId":
                    str(row.get("spaceId", "")),
                "status":
                    str(row.get("status", "")),
            }
        for row in direct_children
    }

    descendant_map = {
        str(row.get("id", "")):
            {
                "title":
                    str(row.get("title", "")),
                "type":
                    str(row.get("type", "")),
                "parentId":
                    str(row.get("parentId", "")),
                "depth":
                    row.get("depth"),
                "status":
                    str(row.get("status", "")),
            }
        for row in descendants
    }

    direct_children_green = (
        direct_statuses
        and all(
            status == 200
            for status in direct_statuses
        )
        and set(direct_child_map)
        == set(expected_child_map)
        and all(
            direct_child_map[page_id]["title"]
            == expected_child_map[page_id]
            and direct_child_map[page_id]["type"].casefold()
            == "page"
            and direct_child_map[page_id]["spaceId"]
            == EXPECTED_SPACE_ID
            and direct_child_map[page_id]["status"].casefold()
            == "current"
            for page_id in expected_child_map
        )
    )

    descendants_green = (
        descendant_statuses
        and all(
            status == 200
            for status in descendant_statuses
        )
        and set(descendant_map)
        == set(expected_child_map)
        and all(
            descendant_map[page_id]["title"]
            == expected_child_map[page_id]
            and descendant_map[page_id]["type"].casefold()
            == "page"
            and descendant_map[page_id]["parentId"]
            == PILOT_ID
            and descendant_map[page_id]["status"].casefold()
            == "current"
            for page_id in expected_child_map
        )
    )

    print(
        "direct children HTTP statuses:",
        direct_statuses,
    )
    print(
        "direct children:",
        direct_child_map,
    )
    print(
        "direct children exact two-page surface:",
        direct_children_green,
    )
    print(
        "descendant HTTP statuses:",
        descendant_statuses,
    )
    print(
        "descendants:",
        descendant_map,
    )
    print(
        "descendants exact two-page subtree:",
        descendants_green,
    )

    # ---------------------------------------------------------------------------------------------
    # 6. Independent source/page identity closure
    # ---------------------------------------------------------------------------------------------

    print()
    print("6. INDEPENDENT ARTICLE IDENTITY CLOSURE")
    print("-" * 120)

    oracle_ids = [
        row["metadata_id"]
        for row in oracle
    ]

    actual_page_ids = [
        row["page_id"]
        for row in page_rows
    ]

    exact_two_metadata_ids = (
        len(oracle_ids) == 2
        and len(set(oracle_ids)) == 2
    )

    exact_two_real_pages = (
        len(actual_page_ids) == 2
        and len(set(actual_page_ids)) == 2
    )

    chunk_counts = [
        row["chunk_count"]
        for row in oracle
    ]

    no_page_per_chunk_split = (
        sorted(chunk_counts)
        == [1, 4]
        and exact_two_real_pages
        and direct_children_green
        and descendants_green
    )

    print(
        "distinct source metadata.id count:",
        len(set(oracle_ids)),
    )
    print(
        "distinct real Article page count:",
        len(set(actual_page_ids)),
    )
    print(
        "chunk counts:",
        chunk_counts,
    )
    print(
        "no page-per-chunk split:",
        no_page_per_chunk_split,
    )

    # ---------------------------------------------------------------------------------------------
    # 7. Post-run immutable recheck
    # ---------------------------------------------------------------------------------------------

    print()
    print("7. POST-RUN LOCAL IMMUTABILITY RECHECK")
    print("-" * 120)

    post_hash_rows = {}
    post_hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = (
            digest(path)
            if path.is_file()
            else None
        )
        passed = (
            actual == expected
        )

        post_hashes_green = (
            post_hashes_green
            and passed
        )

        post_hash_rows[
            relative
        ] = {
            "expected":
                expected,
            "actual":
                actual,
            "pass":
                passed,
        }

    post_c3b_sha = (
        digest(C3B_EVIDENCE)
        if C3B_EVIDENCE.is_file()
        else None
    )

    post_c3b1_sha = (
        digest(C3B1_EVIDENCE)
        if C3B1_EVIDENCE.is_file()
        else None
    )

    forensic_evidence_unchanged = (
        post_c3b_sha
        == EXPECTED_C3B_EVIDENCE_SHA256
        and post_c3b1_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b1/real_storage_body_normalization_anatomy.json"
        ]
    )

    post_aifmd_hash = digest(
        aifmd_path
    )

    stage4_unchanged = (
        post_aifmd_hash
        == aifmd_expected_hash
    )

    print(
        "post-run frozen hashes GREEN:",
        post_hashes_green,
    )
    print(
        "C3B/C3B1 evidence unchanged:",
        forensic_evidence_unchanged,
    )
    print(
        "sealed AIFMD Stage4 unchanged:",
        stage4_unchanged,
    )

    # ---------------------------------------------------------------------------------------------
    # 8. Final
    # ---------------------------------------------------------------------------------------------

    print()
    print("8. RESULT")
    print("-" * 120)

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c3b_forensic_red_exact":
            c3b["green"],
        "c3b1_green_diagnostic_exact":
            c3b1["green"],
        "configuration_exact":
            config_green,
        "sealed_aifmd_stage4_exact":
            aifmd_expected_hash
            == aifmd_actual_hash,
        "independent_two_source_objects_exact":
            exact_two_metadata_ids,
        "pilot_page_identity_exact":
            pilot_green,
        "both_article_page_identities_exact":
            not page_failures
            and all(
                row["identity_green"]
                for row in page_rows
            ),
        "both_metadata_tables_first":
            all(
                row["metadata_table_first"]
                for row in page_rows
            ),
        "both_metadata_row_sets_exact":
            all(
                row["metadata_rows_exact"]
                for row in page_rows
            ),
        "chunk_local_fields_absent":
            all(
                not row[
                    "excluded_chunk_local_fields_present"
                ]
                for row in page_rows
            ),
        "both_metadata_ids_exact_and_distinct":
            (
                exact_two_metadata_ids
                and all(
                    row["metadata_id_exact"]
                    for row in page_rows
                )
            ),
        "both_article_number_069A_exact":
            all(
                row["article_number_069A_exact"]
                for row in page_rows
            ),
        "both_article_titles_exact":
            all(
                row["article_title_exact"]
                for row in page_rows
            ),
        "legal_paragraphs_exact_and_ordered":
            all(
                row[
                    "legal_paragraphs_exact_and_ordered"
                ]
                for row in page_rows
            ),
        "chunk_counts_1_and_4_exact":
            sorted(chunk_counts)
            == [1, 4],
        "pilot_direct_children_exactly_two_articles":
            direct_children_green,
        "pilot_descendant_subtree_exactly_two_articles":
            descendants_green,
        "exact_two_real_article_pages":
            exact_two_real_pages,
        "no_page_per_chunk_split":
            no_page_per_chunk_split,
        "post_run_frozen_hashes_green":
            post_hashes_green,
        "c3b_c3b1_evidence_unchanged":
            forensic_evidence_unchanged,
        "sealed_stage4_unchanged":
            stage4_unchanged,
        "get_only_network_mode":
            True,
        "no_confluence_mutation":
            True,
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
            "P1-07C3B2",
        "status":
            "GREEN"
            if not failures
            else "RED",
        "classification":
            "INDEPENDENT_REAL_POST_WRITE_CONFLUENCE_CERTIFICATION",
        "checks":
            checks,
        "failures":
            failures,
        "hashes_pre":
            hash_rows,
        "hashes_post":
            post_hash_rows,
        "c3b_gate":
            c3b,
        "c3b1_gate":
            c3b1,
        "safe_config":
            snapshot,
        "aifmd_stage4": {
            "relative_path":
                aifmd_path.relative_to(ROOT).as_posix(),
            "expected_sha256":
                aifmd_expected_hash,
            "actual_sha256_pre":
                aifmd_actual_hash,
            "actual_sha256_post":
                post_aifmd_hash,
            "total_chunks":
                len(chunks),
        },
        "independent_oracle": [
            {
                "title":
                    row["title"],
                "page_id":
                    row["page_id"],
                "metadata_id":
                    row["metadata_id"],
                "chunk_count":
                    row["chunk_count"],
                "chunk_indexes":
                    row["chunk_indexes"],
                "metadata_row_count":
                    len(row["metadata_rows"]),
            }
            for row in oracle
        ],
        "pilot_page": {
            "http_status":
                pilot_status,
            "id":
                str(pilot_payload.get("id", "")),
            "title":
                str(pilot_payload.get("title", "")),
            "spaceId":
                str(pilot_payload.get("spaceId", "")),
            "parentId":
                str(pilot_payload.get("parentId", "")),
            "status":
                pilot_payload.get("status"),
            "green":
                pilot_green,
        },
        "article_pages":
            page_rows,
        "article_page_failures":
            page_failures,
        "direct_children": {
            "http_statuses":
                direct_statuses,
            "results":
                direct_child_map,
            "green":
                direct_children_green,
        },
        "descendants": {
            "http_statuses":
                descendant_statuses,
            "results":
                descendant_map,
            "green":
                descendants_green,
        },
        "network_mode":
            "GET_ONLY",
        "confluence_mutation_invoked":
            False,
        "automatic_cleanup_attempted":
            False,
        "production_code_modified":
            False,
        "stage4_invoked":
            False,
    }

    write_evidence(
        payload
    )

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(ROOT),
    )
    print(
        "Confluence mutation invoked:",
        False,
    )
    print(
        "Network mode:",
        "GET ONLY",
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
            "P1-07C3B2: RED — preserve the existing real pilot subtree "
            "exactly as-is; do not rerun C3B and do not mutate/delete pages."
        )
        return 1

    print(
        "P1-07C3B2: GREEN / INDEPENDENT REAL POST-WRITE CONFLUENCE CERTIFIED — "
        "the existing three-page pilot subtree is independently verified from "
        "the sealed Stage4 source: exactly two distinct metadata.id Article "
        "objects map to exactly two real Article pages under pilot 2981890, "
        "with chunk counts 1 and 4, exact metadata-table semantics, exact "
        "Article_number=069A provenance, exact ordered legal paragraphs, and "
        "no extra direct child or descendant content. The historical C3B "
        "byte-exact RED is therefore reconciled as a storage-canonicalization "
        "harness contract issue, not an Article identity/content product defect. "
        "No Confluence mutation, cleanup, production modification, or Stage4 "
        "invocation occurred."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
