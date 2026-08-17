from __future__ import annotations

"""
P1-07C3B2 V2 — RECONCILED INDEPENDENT REAL POST-WRITE CONFLUENCE GREEN SEAL

Final purpose
-------------
Independently certify the EXISTING real Confluence pilot created by C3B, while
preserving all historical RED/diagnostic artifacts immutable.

Historical chain
----------------
C3B:
    POSTWRITE RED because body.storage was compared byte-for-byte.

C3B1:
    GREEN DIAGNOSTIC proving Confluence canonicalizes storage HTML while
    preserving metadata rows and visible legal text.

C3B2:
    HARNESS RED because:
      1. legal paragraphs were compared too strictly after insufficient
         whitespace normalization;
      2. direct-children rows were incorrectly required to expose spaceId.

C3B2A:
    GREEN DIAGNOSTIC proving:
      - all five legal paragraphs preserve exact non-whitespace character
        streams in exact chunk order;
      - all five are exact after full whitespace normalization;
      - direct-children returns exactly the two expected Article pages, but
        does not expose spaceId;
      - direct page GETs independently prove spaceId=65718 and parentId=2981890;
      - descendants are exactly the same two pages at depth=1;
      - no extra page exists.

This V2 harness is a DISTINCT independent certification. It does NOT rerun C3B,
does NOT mutate Confluence, and does NOT edit production.

Authoritative source oracle
---------------------------
The expected Article identity/content is reconstructed directly from the sealed
AIFMD Stage4 corpus, using metadata.id as authoritative source-object identity.

Expected mapping:
    metadata.id A
        Article 69a : Assessment of the passport regime
        Article_number = 069A
        chunk indexes = [0]
        real page = 3080195

    metadata.id B
        Article 69-a : Other review
        Article_number = 069A
        chunk indexes = [0,1,2,3]
        real page = 3080211

Real Confluence hierarchy:
    65825  ekb_space
    └── 2981890  EKB_RPC_PILOT_AIFMD_069A
        ├── 3080195  Article 69a : Assessment of the passport regime
        └── 3080211  Article 69-a : Other review

Reconciled certification contracts
----------------------------------
Article identity:
    exact page id/title/spaceId/parentId/status from GET /api/v2/pages/{id}.

Metadata table:
    first structure is table;
    exact ordered metadata rows vs independent Stage4 oracle;
    metadata.id exact;
    Article_number exact;
    Article_Title exact;
    chunk-local fields excluded.

Legal content:
    exact paragraph count = chunk count;
    exact paragraph ordering = chunk_index order;
    each paragraph:
        exact after full whitespace normalization;
        exact non-whitespace character stream;
    therefore no non-whitespace legal character is added, removed, or reordered.

Pilot surface:
    direct-children endpoint:
        exact IDs/titles/type/status only from fields actually returned.
    individual page GETs:
        exact spaceId=65718 and parentId=2981890.
    descendants endpoint:
        exact same two pages, parentId=2981890, depth=1.
    no extra direct child or descendant content.
    exactly two real Article pages for five source chunks => no page-per-chunk split.

Safety:
    POST/PUT/PATCH/DELETE blocked;
    create_page/update_page/create_or_update_page blocked;
    no automatic cleanup;
    no production modification;
    no Stage4 invocation;
    only local V2 evidence JSON is written.

A GREEN result closes the FIRST BOUNDED REAL CONFLUENCE WRITE PILOT.
It does not by itself authorize immediate bulk publication of all 5,073 logical
pages. Expansion remains a separate staged operational problem.
"""

from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import confluencer


# =================================================================================================
# Frozen real target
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
ARTICLE_NUMBER = "069A"

EXPECTED_ARTICLES = [
    {
        "title":
            "Article 69a : Assessment of the passport regime",
        "page_id":
            "3080195",
        "metadata_id":
            "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
            "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69a > 069A",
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


# =================================================================================================
# Frozen forensic chain
# =================================================================================================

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
    "tests_manual/test_p1_07c3b_bounded_real_confluence_write_pilot.py":
        "b0185056b91247350745222cd8e8cdb3b535e0aa2966bca605cfcd07ecdd6798",
    "tests_manual/test_p1_07c3b1_real_confluence_storage_body_normalization_anatomy.py":
        "3a3251893a549c4ea613ecad9f6be54793aef5b07dfc3ad151776a588d8a27fc",
    "tests_manual/test_p1_07c3b1/real_storage_body_normalization_anatomy.json":
        "d92fe34e24be41b75072d25be2f02412d5b4da652b0aae21175698f7cfd7e5d4",
    "tests_manual/test_p1_07c3b2_independent_real_post_write_confluence_green.py":
        "eece374f601f0d956b93db876ef63ffe4484940e950dd5b00791b6ef6b39ce22",
    "tests_manual/test_p1_07c3b2/independent_real_post_write_green.json":
        "860562ada81ea44fe3115e18b9b36c3c4fa88bed8aab2fa4783b28059a7e5a5c",
    "tests_manual/test_p1_07c3b2a_paragraph_direct_children_contract_anatomy.py":
        "d248748d902bd39916da6c0bb59698cdc31184fb780559a3592be22df4132ea7",
    "tests_manual/test_p1_07c3b2a/paragraph_and_direct_children_contract_anatomy.json":
        "2b49e747209225dc685b228d94730653c245573d553d65ac5a7cd9c4c2975e2c",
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

C3B2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b2"
    / "independent_real_post_write_green.json"
)

C3B2A_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b2a"
    / "paragraph_and_direct_children_contract_anatomy.json"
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
    / "test_p1_07c3b2_v2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "reconciled_independent_real_post_write_green.json"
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


def fail_mutation(*args, **kwargs):
    raise AssertionError(
        "P1-07C3B2 V2 READ-ONLY violation: mutation route invoked."
    )


def logical_content_type(metadata: dict[str, Any]) -> str:
    return str(
        metadata.get("content_type", "article")
        or "article"
    ).strip().casefold()


def normalize_newlines(value: str) -> str:
    return (
        value
        .replace("\r\n", "\n")
        .replace("\r", "\n")
    )


def normalize_nbsp(value: str) -> str:
    return (
        value
        .replace("\u00a0", " ")
        .replace("\u202f", " ")
    )


def normalize_all_whitespace(value: str) -> str:
    value = normalize_newlines(value)
    value = normalize_nbsp(value)
    return re.sub(
        r"\s+",
        " ",
        value,
    ).strip()


def non_whitespace_stream(value: str) -> str:
    value = normalize_newlines(value)
    return "".join(
        ch
        for ch in value
        if not ch.isspace()
    )


def response_json(response) -> Any:
    try:
        return response.json()
    except Exception:
        return {
            "_non_json_body_prefix":
                response.text[:500],
        }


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
# Historical forensic gates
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


def c3b2_gate() -> dict[str, Any]:
    if not C3B2_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C3B2 evidence missing",
        }

    actual_sha = digest(C3B2_EVIDENCE)
    payload = load_json(C3B2_EVIDENCE)
    checks = payload.get("checks") or {}

    false_checks = sorted(
        key
        for key, value in checks.items()
        if value is False
    )

    expected_false_checks = [
        "both_article_page_identities_exact",
        "legal_paragraphs_exact_and_ordered",
        "no_page_per_chunk_split",
        "pilot_direct_children_exactly_two_articles",
    ]

    article_pages = payload.get("article_pages") or []

    identity_flags = [
        bool(row.get("identity_green"))
        for row in article_pages
        if isinstance(row, dict)
    ]

    metadata_flags = [
        bool(row.get("metadata_rows_exact"))
        for row in article_pages
        if isinstance(row, dict)
    ]

    paragraph_counts = [
        int(row.get("actual_legal_paragraph_count", -1))
        for row in article_pages
        if isinstance(row, dict)
    ]

    green = (
        actual_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b2/independent_real_post_write_green.json"
        ]
        and payload.get("phase") == "P1-07C3B2"
        and payload.get("status") == "RED"
        and payload.get("classification")
        == "INDEPENDENT_REAL_POST_WRITE_CONFLUENCE_CERTIFICATION"
        and false_checks == expected_false_checks
        and identity_flags == [True, True]
        and metadata_flags == [True, True]
        and paragraph_counts == [1, 4]
        and payload.get("confluence_mutation_invoked") is False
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
        "identity_flags":
            identity_flags,
        "metadata_flags":
            metadata_flags,
        "paragraph_counts":
            paragraph_counts,
    }


def c3b2a_gate() -> dict[str, Any]:
    if not C3B2A_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C3B2A evidence missing",
        }

    actual_sha = digest(C3B2A_EVIDENCE)
    payload = load_json(C3B2A_EVIDENCE)
    checks = payload.get("checks") or {}

    green = (
        actual_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b2a/paragraph_and_direct_children_contract_anatomy.json"
        ]
        and payload.get("phase") == "P1-07C3B2A"
        and payload.get("status") == "GREEN_DIAGNOSTIC"
        and payload.get("classification")
        == "GREEN_DIAGNOSTIC_C3B2_FALSE_NEGATIVES_RECONCILED"
        and bool(checks)
        and all(value is True for value in checks.values())
        and payload.get("failures") == []
        and (
            (
                payload.get("paragraph_contract")
                or {}
            ).get("reconciled")
            is True
        )
        and (
            (
                payload.get("direct_children_contract")
                or {}
            ).get("reconciled")
            is True
        )
        and (
            (
                payload.get("direct_children_contract")
                or {}
            ).get("no_extra_pages_proved")
            is True
        )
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


def render_metadata_value(value: Any) -> str:
    if isinstance(
        value,
        (
            dict,
            list,
            tuple,
            set,
        ),
    ):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        )

    return str(
        value
        if value is not None
        else ""
    )


def independent_article_oracle(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Reconstruct the expected pages directly from sealed Stage4 source objects.

    Authoritative grouping: metadata.id.
    No production Confluence grouping/body helper is called.
    """
    by_id: dict[str, list[dict[str, Any]]] = {}

    for chunk in chunks:
        metadata = chunk.get("metadata", {})

        if logical_content_type(metadata) != "article":
            continue

        if str(
            metadata.get("Article_number", "")
            or ""
        ).strip().upper() != ARTICLE_NUMBER:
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
            chunk
        )

    expected_ids = {
        row["metadata_id"]
        for row in EXPECTED_ARTICLES
    }

    if set(by_id) != expected_ids:
        raise RuntimeError(
            "Independent AIFMD 069A metadata.id set changed."
        )

    output = []

    for expected in EXPECTED_ARTICLES:
        ordered_chunks = sorted(
            by_id[
                expected["metadata_id"]
            ],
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

        ids = {
            str(
                chunk.get("metadata", {}).get(
                    "id",
                    "",
                )
                or ""
            )
            for chunk in ordered_chunks
        }

        titles = {
            str(
                chunk.get("metadata", {}).get(
                    "Article_Title",
                    "",
                )
                or ""
            )
            for chunk in ordered_chunks
        }

        numbers = {
            str(
                chunk.get("metadata", {}).get(
                    "Article_number",
                    "",
                )
                or ""
            )
            for chunk in ordered_chunks
        }

        if ids != {expected["metadata_id"]}:
            raise RuntimeError(
                f"metadata.id instability for {expected['title']}"
            )

        if titles != {expected["title"]}:
            raise RuntimeError(
                f"Article_Title instability for {expected['title']}"
            )

        if numbers != {ARTICLE_NUMBER}:
            raise RuntimeError(
                f"Article_number instability for {expected['title']}"
            )

        first_metadata = ordered_chunks[0].get(
            "metadata",
            {},
        )

        metadata_rows = []

        for key, value in first_metadata.items():
            if key in EXCLUDED_PAGE_METADATA_KEYS:
                continue

            rendered = render_metadata_value(
                value
            )

            metadata_rows.append(
                (
                    str(key),
                    normalize_newlines(
                        rendered
                    ),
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
            paragraph == ""
            for paragraph in legal_paragraphs
        ):
            raise RuntimeError(
                f"Unexpected empty legal paragraph for {expected['title']}"
            )

        output.append(
            {
                "title":
                    expected["title"],
                "page_id":
                    expected["page_id"],
                "metadata_id":
                    expected["metadata_id"],
                "chunk_indexes":
                    chunk_indexes,
                "chunk_count":
                    len(ordered_chunks),
                "metadata_rows":
                    metadata_rows,
                "legal_paragraphs":
                    legal_paragraphs,
            }
        )

    return output


# =================================================================================================
# Confluence storage semantic parser
# =================================================================================================

class StorageSemanticParser(HTMLParser):
    """
    Parse:
    - FIRST table as ordered metadata rows;
    - all <p> elements after that table as legal paragraphs.

    HTMLParser(convert_charrefs=True) normalizes HTML entities such as &nbsp;
    to their Unicode character representation. <br> variants become '\n'.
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

        self.in_p = False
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
                self.in_p = True
                self.current_p = []

            elif name == "br" and self.in_p:
                self.current_p.append("\n")

    def handle_startendtag(self, tag: str, attrs) -> None:
        if tag.casefold() != "br":
            return

        if self.in_first_table:
            if self.in_th:
                self.current_th.append("\n")
            if self.in_td:
                self.current_td.append("\n")

        elif self.first_table_closed and self.in_p:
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

        if (
            self.first_table_closed
            and name == "p"
            and self.in_p
        ):
            self.legal_paragraphs.append(
                normalize_newlines(
                    "".join(
                        self.current_p
                    )
                )
            )
            self.in_p = False
            self.current_p = []

    def handle_data(self, data: str) -> None:
        if self.in_first_table:
            if self.in_th:
                self.current_th.append(data)
            if self.in_td:
                self.current_td.append(data)

        elif self.first_table_closed and self.in_p:
            self.current_p.append(data)


def parse_storage_semantics(
    storage_body: str,
) -> dict[str, Any]:
    parser = StorageSemanticParser()
    parser.feed(storage_body)
    parser.close()

    return {
        "starts_with_table":
            storage_body.lstrip().casefold().startswith("<table"),
        "metadata_rows":
            parser.metadata_rows,
        "legal_paragraphs":
            parser.legal_paragraphs,
    }


# =================================================================================================
# Real REST GET helpers
# =================================================================================================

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


def get_all_results(
    client: confluencer.ConfluenceClient,
    url: str,
    params: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[int]]:
    results = []
    statuses = []

    current_url = url
    current_params: dict[str, Any] | None = dict(
        params
    )

    for _ in range(20):
        response = client._session.get(
            current_url,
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

        page_results = (
            payload.get("results")
            or []
        )

        if not isinstance(page_results, list):
            return results, statuses

        results.extend(
            row
            for row in page_results
            if isinstance(row, dict)
        )

        next_value = (
            payload.get("_links")
            or {}
        ).get("next")

        if not next_value:
            return results, statuses

        next_text = str(
            next_value
        )

        if next_text.startswith("http://") or next_text.startswith("https://"):
            current_url = next_text

        elif next_text.startswith("/wiki/"):
            current_url = (
                client.base_url.removesuffix("/wiki")
                + next_text
            )

        elif next_text.startswith("/"):
            current_url = (
                client.base_url
                + next_text
            )

        else:
            current_url = (
                client.base_url
                + "/"
                + next_text
            )

        current_params = None

    raise RuntimeError(
        "Pagination exceeded 20 pages."
    )


# =================================================================================================
# Main
# =================================================================================================

def main() -> int:
    print("=" * 120)
    print(
        "P1-07C3B2 V2 — RECONCILED INDEPENDENT REAL POST-WRITE CONFLUENCE GREEN SEAL"
    )
    print("=" * 120)

    # ---------------------------------------------------------------------------------------------
    # 1. Frozen historical chain
    # ---------------------------------------------------------------------------------------------

    print()
    print("1. FROZEN PRODUCT / HISTORICAL RED / DIAGNOSTIC CHAIN")
    print("-" * 120)

    hashes_green = True
    hash_rows_pre = {}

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

        hash_rows_pre[
            relative
        ] = {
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
    c3b2 = c3b2_gate()
    c3b2a = c3b2a_gate()

    print(
        "C3B historical POSTWRITE RED gate:",
        c3b,
    )
    print(
        "C3B1 GREEN diagnostic gate:",
        c3b1,
    )
    print(
        "C3B2 immutable HARNESS RED gate:",
        c3b2,
    )
    print(
        "C3B2A GREEN reconciliation gate:",
        c3b2a,
    )

    if not (
        hashes_green
        and c3b["green"]
        and c3b1["green"]
        and c3b2["green"]
        and c3b2a["green"]
    ):
        print(
            "P1-07C3B2 V2: ABORT — frozen historical/diagnostic chain changed."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 2. Runtime target / GET-only firewall
    # ---------------------------------------------------------------------------------------------

    print()
    print("2. REAL TARGET / GET-ONLY FIREWALL")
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
            "P1-07C3B2 V2: CONFIG RED — no network request sent."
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
        "create/update helpers blocked:",
        True,
    )

    # ---------------------------------------------------------------------------------------------
    # 3. Independent sealed Stage4 oracle
    # ---------------------------------------------------------------------------------------------

    print()
    print("3. INDEPENDENT SEALED STAGE4 ARTICLE ORACLE")
    print("-" * 120)

    aifmd_path, aifmd_expected_hash, aifmd_actual_hash = (
        find_aifmd_stage4()
    )

    chunks = load_json(
        aifmd_path
    )

    if not isinstance(chunks, list):
        print(
            "P1-07C3B2 V2: SOURCE RED — AIFMD Stage4 payload is not a list."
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
                "legal_paragraph_count":
                    len(row["legal_paragraphs"]),
            }
            for row in oracle
        ],
    )

    oracle_metadata_ids = [
        row["metadata_id"]
        for row in oracle
    ]

    exact_two_source_objects = (
        len(oracle) == 2
        and len(set(oracle_metadata_ids)) == 2
    )

    expected_chunk_counts = [
        row["chunk_count"]
        for row in oracle
    ]

    expected_total_paragraphs = sum(
        len(row["legal_paragraphs"])
        for row in oracle
    )

    print(
        "distinct source metadata.id count:",
        len(set(oracle_metadata_ids)),
    )
    print(
        "chunk counts:",
        expected_chunk_counts,
    )
    print(
        "total legal paragraphs:",
        expected_total_paragraphs,
    )

    # ---------------------------------------------------------------------------------------------
    # 4. Pilot page identity
    # ---------------------------------------------------------------------------------------------

    print()
    print("4. REAL PILOT PAGE IDENTITY")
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
        "pilot:",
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

    # ---------------------------------------------------------------------------------------------
    # 5. Real Article semantic certification
    # ---------------------------------------------------------------------------------------------

    print()
    print("5. REAL ARTICLE IDENTITY / METADATA / LEGAL CONTENT CERTIFICATION")
    print("-" * 120)

    article_rows = []
    article_failures = []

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
            for key, value in parsed["metadata_rows"]
        ]

        actual_legal_paragraphs = [
            normalize_newlines(value)
            for value in parsed["legal_paragraphs"]
        ]

        metadata_dict = {
            key:
                value
            for key, value in actual_metadata_rows
        }

        excluded_present = sorted(
            set(
                key
                for key, _ in actual_metadata_rows
            )
            & EXCLUDED_PAGE_METADATA_KEYS
        )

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

        paragraph_count_green = (
            len(actual_legal_paragraphs)
            == len(expected["legal_paragraphs"])
            == expected["chunk_count"]
        )

        paragraph_details = []

        if paragraph_count_green:
            for chunk_index, expected_text, actual_text in zip(
                expected["chunk_indexes"],
                expected["legal_paragraphs"],
                actual_legal_paragraphs,
            ):
                all_ws_exact = (
                    normalize_all_whitespace(expected_text)
                    == normalize_all_whitespace(actual_text)
                )

                non_ws_exact = (
                    non_whitespace_stream(expected_text)
                    == non_whitespace_stream(actual_text)
                )

                paragraph_details.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "expected_length":
                            len(expected_text),
                        "actual_length":
                            len(actual_text),
                        "all_whitespace_normalized_exact":
                            all_ws_exact,
                        "non_whitespace_character_stream_exact":
                            non_ws_exact,
                    }
                )

        paragraph_order_content_green = (
            paragraph_count_green
            and len(paragraph_details)
            == expected["chunk_count"]
            and all(
                row["all_whitespace_normalized_exact"]
                and row["non_whitespace_character_stream_exact"]
                for row in paragraph_details
            )
        )

        page_green = (
            identity_green
            and parsed["starts_with_table"]
            and metadata_rows_green
            and not excluded_present
            and metadata_dict.get("id")
            == expected["metadata_id"]
            and metadata_dict.get("Article_number")
            == ARTICLE_NUMBER
            and metadata_dict.get("Article_Title")
            == expected["title"]
            and paragraph_order_content_green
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
                == ARTICLE_NUMBER,
            "article_title_exact":
                metadata_dict.get("Article_Title")
                == expected["title"],
            "expected_chunk_indexes":
                expected["chunk_indexes"],
            "expected_chunk_count":
                expected["chunk_count"],
            "actual_legal_paragraph_count":
                len(actual_legal_paragraphs),
            "paragraph_count_exact":
                paragraph_count_green,
            "paragraph_details":
                paragraph_details,
            "legal_paragraph_order_content_reconciled":
                paragraph_order_content_green,
            "green":
                page_green,
        }

        article_rows.append(
            row
        )

        if not page_green:
            article_failures.append(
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
    # 6. Pilot subtree exact surface
    # ---------------------------------------------------------------------------------------------

    print()
    print("6. REAL PILOT SUBTREE EXACT SURFACE")
    print("-" * 120)

    direct_children, direct_statuses = get_all_results(
        client,
        f"{client.base_url}/api/v2/pages/{PILOT_ID}/direct-children",
        {
            "limit":
                250,
        },
    )

    descendants, descendant_statuses = get_all_results(
        client,
        f"{client.base_url}/api/v2/pages/{PILOT_ID}/descendants",
        {
            "limit":
                250,
            "depth":
                10,
        },
    )

    expected_by_id = {
        row["page_id"]:
            row["title"]
        for row in EXPECTED_ARTICLES
    }

    direct_by_id = {
        str(row.get("id", "")):
            {
                "title":
                    str(row.get("title", "")),
                "type":
                    str(row.get("type", "")),
                "status":
                    str(row.get("status", "")),
                "raw_keys":
                    sorted(
                        str(key)
                        for key in row.keys()
                    ),
            }
        for row in direct_children
    }

    descendant_by_id = {
        str(row.get("id", "")):
            {
                "title":
                    str(row.get("title", "")),
                "type":
                    str(row.get("type", "")),
                "status":
                    str(row.get("status", "")),
                "parentId":
                    str(row.get("parentId", "")),
                "depth":
                    row.get("depth"),
                "raw_keys":
                    sorted(
                        str(key)
                        for key in row.keys()
                    ),
            }
        for row in descendants
    }

    direct_children_green = (
        direct_statuses
        and all(
            status == 200
            for status in direct_statuses
        )
        and set(direct_by_id)
        == set(expected_by_id)
        and all(
            direct_by_id[page_id]["title"]
            == expected_by_id[page_id]
            and direct_by_id[page_id]["type"].casefold()
            == "page"
            and direct_by_id[page_id]["status"].casefold()
            == "current"
            for page_id in expected_by_id
        )
    )

    direct_page_space_parent_green = (
        len(article_rows) == 2
        and all(
            row["identity_green"]
            and row["spaceId"] == EXPECTED_SPACE_ID
            and row["parentId"] == PILOT_ID
            for row in article_rows
        )
    )

    descendants_green = (
        descendant_statuses
        and all(
            status == 200
            for status in descendant_statuses
        )
        and set(descendant_by_id)
        == set(expected_by_id)
        and all(
            descendant_by_id[page_id]["title"]
            == expected_by_id[page_id]
            and descendant_by_id[page_id]["type"].casefold()
            == "page"
            and descendant_by_id[page_id]["status"].casefold()
            == "current"
            and descendant_by_id[page_id]["parentId"]
            == PILOT_ID
            and int(
                descendant_by_id[page_id]["depth"]
            ) == 1
            for page_id in expected_by_id
        )
    )

    no_extra_pages = (
        direct_children_green
        and descendants_green
        and set(direct_by_id)
        == set(expected_by_id)
        and set(descendant_by_id)
        == set(expected_by_id)
    )

    exact_two_real_article_pages = (
        len(article_rows) == 2
        and len(
            {
                row["page_id"]
                for row in article_rows
            }
        ) == 2
        and set(
            row["page_id"]
            for row in article_rows
        )
        == set(expected_by_id)
    )

    no_page_per_chunk_split = (
        sorted(expected_chunk_counts)
        == [1, 4]
        and expected_total_paragraphs == 5
        and exact_two_real_article_pages
        and no_extra_pages
    )

    print(
        "direct-children HTTP statuses:",
        direct_statuses,
    )
    print(
        "direct children:",
        direct_by_id,
    )
    print(
        "direct child IDs/titles/type/status exact:",
        direct_children_green,
    )
    print(
        "individual page GET spaceId/parentId exact:",
        direct_page_space_parent_green,
    )
    print(
        "descendant HTTP statuses:",
        descendant_statuses,
    )
    print(
        "descendants:",
        descendant_by_id,
    )
    print(
        "descendant subtree exact:",
        descendants_green,
    )
    print(
        "no extra pages:",
        no_extra_pages,
    )
    print(
        "exact two real Article pages:",
        exact_two_real_article_pages,
    )
    print(
        "no page-per-chunk split:",
        no_page_per_chunk_split,
    )

    # ---------------------------------------------------------------------------------------------
    # 7. Cross-layer identity closure
    # ---------------------------------------------------------------------------------------------

    print()
    print("7. CROSS-LAYER ARTICLE IDENTITY CLOSURE")
    print("-" * 120)

    real_page_ids = [
        row["page_id"]
        for row in article_rows
    ]

    article_identity_bijection_green = (
        exact_two_source_objects
        and exact_two_real_article_pages
        and len(real_page_ids) == 2
        and len(set(real_page_ids)) == 2
        and all(
            row["metadata_id_exact"]
            for row in article_rows
        )
    )

    article_number_collision_safely_preserved = (
        all(
            row["article_number_069A_exact"]
            for row in article_rows
        )
        and len(set(oracle_metadata_ids)) == 2
        and len(set(real_page_ids)) == 2
    )

    print(
        "source metadata.id count:",
        len(set(oracle_metadata_ids)),
    )
    print(
        "real Article page count:",
        len(set(real_page_ids)),
    )
    print(
        "metadata.id -> page bijection:",
        article_identity_bijection_green,
    )
    print(
        "same Article_number 069A preserved across two distinct pages:",
        article_number_collision_safely_preserved,
    )

    # ---------------------------------------------------------------------------------------------
    # 8. Post-run immutable recheck
    # ---------------------------------------------------------------------------------------------

    print()
    print("8. POST-RUN IMMUTABILITY RECHECK")
    print("-" * 120)

    hash_rows_post = {}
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

        hash_rows_post[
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

    post_c3b2_sha = (
        digest(C3B2_EVIDENCE)
        if C3B2_EVIDENCE.is_file()
        else None
    )

    post_c3b2a_sha = (
        digest(C3B2A_EVIDENCE)
        if C3B2A_EVIDENCE.is_file()
        else None
    )

    historical_evidence_unchanged = (
        post_c3b_sha
        == EXPECTED_C3B_EVIDENCE_SHA256
        and post_c3b1_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b1/real_storage_body_normalization_anatomy.json"
        ]
        and post_c3b2_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b2/independent_real_post_write_green.json"
        ]
        and post_c3b2a_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b2a/paragraph_and_direct_children_contract_anatomy.json"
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
        "historical C3B/C3B1/C3B2/C3B2A evidence unchanged:",
        historical_evidence_unchanged,
    )
    print(
        "sealed AIFMD Stage4 unchanged:",
        stage4_unchanged,
    )

    # ---------------------------------------------------------------------------------------------
    # 9. Final certification
    # ---------------------------------------------------------------------------------------------

    print()
    print("9. RESULT")
    print("-" * 120)

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c3b_historical_postwrite_red_exact":
            c3b["green"],
        "c3b1_storage_canonicalization_diagnostic_green":
            c3b1["green"],
        "c3b2_historical_harness_red_exact":
            c3b2["green"],
        "c3b2a_reconciliation_diagnostic_green":
            c3b2a["green"],
        "configuration_exact":
            config_green,
        "sealed_aifmd_stage4_exact":
            aifmd_expected_hash
            == aifmd_actual_hash,
        "exact_two_independent_source_objects":
            exact_two_source_objects,
        "pilot_page_identity_exact":
            pilot_green,
        "both_article_page_identities_exact":
            len(article_rows) == 2
            and all(
                row["identity_green"]
                for row in article_rows
            ),
        "both_metadata_tables_first":
            all(
                row["metadata_table_first"]
                for row in article_rows
            ),
        "both_metadata_rows_exact":
            all(
                row["metadata_rows_exact"]
                for row in article_rows
            ),
        "chunk_local_fields_absent":
            all(
                not row[
                    "excluded_chunk_local_fields_present"
                ]
                for row in article_rows
            ),
        "both_metadata_ids_exact_and_distinct":
            exact_two_source_objects
            and all(
                row["metadata_id_exact"]
                for row in article_rows
            ),
        "both_article_number_069A_exact":
            all(
                row["article_number_069A_exact"]
                for row in article_rows
            ),
        "both_article_titles_exact":
            all(
                row["article_title_exact"]
                for row in article_rows
            ),
        "paragraph_counts_1_and_4_exact":
            [
                row["actual_legal_paragraph_count"]
                for row in article_rows
            ]
            == [1, 4],
        "all_five_legal_paragraphs_present":
            sum(
                row["actual_legal_paragraph_count"]
                for row in article_rows
            )
            == 5,
        "all_legal_paragraphs_whitespace_reconciled":
            all(
                row[
                    "legal_paragraph_order_content_reconciled"
                ]
                for row in article_rows
            ),
        "all_non_whitespace_legal_characters_exact":
            all(
                detail[
                    "non_whitespace_character_stream_exact"
                ]
                for row in article_rows
                for detail in row["paragraph_details"]
            ),
        "all_legal_paragraph_order_exact_by_chunk_index":
            all(
                [
                    detail["chunk_index"]
                    for detail in row["paragraph_details"]
                ]
                == row["expected_chunk_indexes"]
                for row in article_rows
            ),
        "direct_child_ids_titles_types_status_exact":
            direct_children_green,
        "individual_page_get_space_parent_exact":
            direct_page_space_parent_green,
        "descendant_subtree_exact":
            descendants_green,
        "no_extra_pilot_pages":
            no_extra_pages,
        "exact_two_real_article_pages":
            exact_two_real_article_pages,
        "no_page_per_chunk_split":
            no_page_per_chunk_split,
        "metadata_id_to_real_page_bijection":
            article_identity_bijection_green,
        "same_069A_label_two_distinct_pages_preserved":
            article_number_collision_safely_preserved,
        "post_run_frozen_hashes_green":
            post_hashes_green,
        "historical_evidence_unchanged":
            historical_evidence_unchanged,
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
            "P1-07C3B2-V2",
        "status":
            "GREEN"
            if not failures
            else "RED",
        "classification":
            "RECONCILED_INDEPENDENT_REAL_POST_WRITE_CONFLUENCE_CERTIFICATION",
        "checks":
            checks,
        "failures":
            failures,
        "hashes_pre":
            hash_rows_pre,
        "hashes_post":
            hash_rows_post,
        "c3b_gate":
            c3b,
        "c3b1_gate":
            c3b1,
        "c3b2_gate":
            c3b2,
        "c3b2a_gate":
            c3b2a,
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
                "chunk_indexes":
                    row["chunk_indexes"],
                "chunk_count":
                    row["chunk_count"],
                "metadata_row_count":
                    len(row["metadata_rows"]),
                "legal_paragraph_count":
                    len(row["legal_paragraphs"]),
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
            article_rows,
        "article_failures":
            article_failures,
        "direct_children": {
            "http_statuses":
                direct_statuses,
            "results":
                direct_by_id,
            "green":
                direct_children_green,
        },
        "individual_page_space_parent_green":
            direct_page_space_parent_green,
        "descendants": {
            "http_statuses":
                descendant_statuses,
            "results":
                descendant_by_id,
            "green":
                descendants_green,
        },
        "no_extra_pages":
            no_extra_pages,
        "cross_layer_identity": {
            "distinct_source_metadata_ids":
                len(set(oracle_metadata_ids)),
            "distinct_real_article_pages":
                len(set(real_page_ids)),
            "metadata_id_to_page_bijection_green":
                article_identity_bijection_green,
            "same_069A_label_two_distinct_pages_preserved":
                article_number_collision_safely_preserved,
        },
        "historical_evidence_sha256_post": {
            "c3b":
                post_c3b_sha,
            "c3b1":
                post_c3b1_sha,
            "c3b2":
                post_c3b2_sha,
            "c3b2a":
                post_c3b2a_sha,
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
            "P1-07C3B2 V2: RED — preserve the existing three-page pilot "
            "subtree and all historical evidence exactly as-is; do not rerun "
            "the original write pilot and do not mutate/delete pages."
        )
        return 1

    print(
        "P1-07C3B2 V2: GREEN / RECONCILED INDEPENDENT REAL POST-WRITE "
        "CONFLUENCE CERTIFIED — the first bounded real Confluence write pilot "
        "is independently closed GREEN against the sealed Stage4 source. Two "
        "distinct metadata.id Article source objects sharing Article_number=069A "
        "map bijectively to exactly two distinct real Confluence Article pages "
        "under pilot 2981890, with chunk counts 1 and 4, exact ordered metadata "
        "rows, exact metadata.id/Article_number/Article_Title provenance, five "
        "legal paragraphs preserved in exact chunk order with exact non-whitespace "
        "character streams and whitespace-reconciled content, and no extra direct "
        "child or descendant page. Historical C3B and C3B2 RED artifacts remain "
        "immutable and are reconciled as harness-contract false negatives caused "
        "by Confluence storage canonicalization and a non-existent direct-children "
        "spaceId field. No Confluence mutation, cleanup, production modification, "
        "or Stage4 invocation occurred."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
