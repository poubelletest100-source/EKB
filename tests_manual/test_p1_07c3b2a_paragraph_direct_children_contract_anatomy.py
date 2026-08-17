from __future__ import annotations

"""
P1-07C3B2A — PARAGRAPH + DIRECT-CHILDREN CONTRACT ANATOMY

READ-ONLY diagnostic after immutable C3B2 HARNESS RED.

Purpose
-------
C3B2 independently verified the existing real Confluence pilot, but four final
checks failed. Inspection of the C3B2 output shows that the four failures derive
from only two test contracts:

A. Paragraph contract
   - real Article page identity = GREEN;
   - metadata rows = exact;
   - paragraph counts = exact (1 and 4);
   - but legal paragraphs were compared character-for-character after only
     CR/LF normalization.

B. direct-children contract
   - the returned direct-child set is exactly the two expected Article pages;
   - the REST v2 direct-children payload did not expose spaceId in the observed
     rows;
   - C3B2 nevertheless required direct_child.spaceId == 65718;
   - individual GET /api/v2/pages/{id} already exposes spaceId and parentId.

This harness:
1. freezes the historical C3B/C3B1/C3B2 chain;
2. independently reconstructs the five expected legal paragraphs directly from
   sealed Stage4 chunks grouped by metadata.id;
3. GETs the two existing Article pages only;
4. computes exact per-paragraph anatomy:
      exact
      newline-normalized
      NBSP-normalized
      horizontal-whitespace-normalized
      all-whitespace-normalized
      non-whitespace-character-stream exact
      first differing codepoint/context
      SequenceMatcher opcode summary
5. audits direct-children semantically WITHOUT inventing a mandatory spaceId
   field, while separately requiring spaceId=65718 and parentId=2981890 from
   individual page GETs;
6. performs no Confluence mutation, no Stage4 execution, no production edit.

This is a diagnostic, not the final replacement independent GREEN seal.
If GREEN, preserve C3B2 immutable and create a distinct C3B2 V2 harness with
the reconciled contracts.
"""

from collections import Counter
from difflib import SequenceMatcher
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
# Frozen target
# =================================================================================================

EXPECTED_BASE_URL = "https://poubelletest100.atlassian.net/wiki"
EXPECTED_USER = "poubelletest100@gmail.com"
EXPECTED_SPACE_KEY = "ekbspace"
EXPECTED_SPACE_ID = "65718"
EXPECTED_HOMEPAGE_ID = "65825"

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

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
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
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

C3B2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b2"
    / "independent_real_post_write_green.json"
)

EXPECTED_C3B2_FALSE_CHECKS = {
    "both_article_page_identities_exact",
    "legal_paragraphs_exact_and_ordered",
    "pilot_direct_children_exactly_two_articles",
    "no_page_per_chunk_split",
}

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
    / "test_p1_07c3b2a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "paragraph_and_direct_children_contract_anatomy.json"
)


# =================================================================================================
# General helpers
# =================================================================================================

def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def digest_text(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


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
        "P1-07C3B2A READ-ONLY violation: mutation route invoked."
    )


def logical_content_type(metadata: dict[str, Any]) -> str:
    return str(
        metadata.get("content_type", "article")
        or "article"
    ).strip().casefold()


def normalize_newlines(value: str) -> str:
    return value.replace("\r\n", "\n").replace("\r", "\n")


def normalize_nbsp(value: str) -> str:
    return (
        value
        .replace("\u00a0", " ")
        .replace("\u202f", " ")
    )


def normalize_horizontal_ws(value: str) -> str:
    value = normalize_newlines(value)
    value = normalize_nbsp(value)
    return re.sub(r"[ \t\f\v]+", " ", value)


def normalize_all_ws(value: str) -> str:
    value = normalize_newlines(value)
    value = normalize_nbsp(value)
    return re.sub(r"\s+", " ", value).strip()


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


# =================================================================================================
# Frozen C3B2 forensic gate
# =================================================================================================

def c3b2_gate() -> dict[str, Any]:
    if not C3B2_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C3B2 evidence missing",
        }

    actual_sha = digest(C3B2_EVIDENCE)
    payload = load_json(C3B2_EVIDENCE)
    checks = payload.get("checks") or {}

    false_checks = {
        key
        for key, value in checks.items()
        if value is False
    }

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

    direct_results = (
        (
            payload.get("direct_children")
            or {}
        ).get("results")
        or {}
    )

    descendant_results = (
        (
            payload.get("descendants")
            or {}
        ).get("results")
        or {}
    )

    expected_ids = {
        row["page_id"]
        for row in EXPECTED_ARTICLES
    }

    green = (
        actual_sha
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c3b2/independent_real_post_write_green.json"
        ]
        and payload.get("phase") == "P1-07C3B2"
        and payload.get("status") == "RED"
        and payload.get("classification")
        == "INDEPENDENT_REAL_POST_WRITE_CONFLUENCE_CERTIFICATION"
        and false_checks == EXPECTED_C3B2_FALSE_CHECKS
        and identity_flags == [True, True]
        and metadata_flags == [True, True]
        and paragraph_counts == [1, 4]
        and set(direct_results) == expected_ids
        and set(descendant_results) == expected_ids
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
            sorted(false_checks),
        "identity_flags":
            identity_flags,
        "metadata_flags":
            metadata_flags,
        "paragraph_counts":
            paragraph_counts,
        "direct_child_ids":
            sorted(direct_results),
        "descendant_ids":
            sorted(descendant_results),
    }


# =================================================================================================
# Independent Stage4 paragraph oracle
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
            f"Expected one AIFMD Stage4 file, got {len(matches)}."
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
            "AIFMD Stage4 checksum mismatch."
        )

    return path, expected_hash, actual_hash


def independent_paragraph_oracle(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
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

    expected_id_set = {
        row["metadata_id"]
        for row in EXPECTED_ARTICLES
    }

    if set(by_id) != expected_id_set:
        raise RuntimeError(
            "Independent AIFMD 069A metadata.id set changed."
        )

    output = []

    for expected in EXPECTED_ARTICLES:
        page_chunks = sorted(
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
            for chunk in page_chunks
        ]

        if chunk_indexes != expected["chunk_indexes"]:
            raise RuntimeError(
                f"chunk_index domain changed for {expected['title']}: "
                f"{chunk_indexes!r}"
            )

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

        if titles != {expected["title"]}:
            raise RuntimeError(
                f"Article title instability for {expected['metadata_id']}"
            )

        paragraphs = [
            normalize_newlines(
                str(
                    chunk.get("text", "")
                    or ""
                )
            )
            for chunk in page_chunks
        ]

        if any(
            paragraph == ""
            for paragraph in paragraphs
        ):
            raise RuntimeError(
                f"Empty selected Article paragraph: {expected['title']}"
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
                "paragraphs":
                    paragraphs,
            }
        )

    return output


# =================================================================================================
# Storage parser
# =================================================================================================

class LegalParagraphParser(HTMLParser):
    """
    Capture <p> elements appearing after the first table.
    HTMLParser(convert_charrefs=True) intentionally decodes &nbsp; -> U+00A0.
    <br>, <br/>, <br /> become '\n'.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.first_table_seen = False
        self.first_table_closed = False
        self.in_p = False
        self.current: list[str] = []
        self.paragraphs: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        name = tag.casefold()

        if name == "table" and not self.first_table_seen:
            self.first_table_seen = True
            return

        if self.first_table_seen and not self.first_table_closed:
            return

        if self.first_table_closed:
            if name == "p":
                self.in_p = True
                self.current = []
            elif name == "br" and self.in_p:
                self.current.append("\n")

    def handle_startendtag(self, tag: str, attrs) -> None:
        if (
            tag.casefold() == "br"
            and self.first_table_closed
            and self.in_p
        ):
            self.current.append("\n")

    def handle_endtag(self, tag: str) -> None:
        name = tag.casefold()

        if (
            name == "table"
            and self.first_table_seen
            and not self.first_table_closed
        ):
            self.first_table_closed = True
            return

        if (
            name == "p"
            and self.first_table_closed
            and self.in_p
        ):
            self.paragraphs.append(
                normalize_newlines(
                    "".join(
                        self.current
                    )
                )
            )
            self.in_p = False
            self.current = []

    def handle_data(self, data: str) -> None:
        if self.first_table_closed and self.in_p:
            self.current.append(data)


def parse_legal_paragraphs(storage_body: str) -> list[str]:
    parser = LegalParagraphParser()
    parser.feed(storage_body)
    parser.close()
    return parser.paragraphs


# =================================================================================================
# Paragraph anatomy
# =================================================================================================

def codepoint_context(value: str, index: int, radius: int = 50) -> dict[str, Any]:
    left = max(0, index - radius)
    right = min(len(value), index + radius)

    snippet = value[left:right]

    codepoints = [
        {
            "offset":
                left + offset,
            "char_repr":
                repr(ch),
            "ord":
                ord(ch),
            "hex":
                f"U+{ord(ch):04X}",
        }
        for offset, ch in enumerate(snippet)
    ]

    return {
        "start":
            left,
        "end":
            right,
        "repr":
            repr(snippet),
        "codepoints":
            codepoints,
    }


def first_difference(expected: str, actual: str) -> dict[str, Any]:
    limit = min(
        len(expected),
        len(actual),
    )

    index = None

    for i in range(limit):
        if expected[i] != actual[i]:
            index = i
            break

    if index is None and len(expected) != len(actual):
        index = limit

    if index is None:
        return {
            "index":
                None,
            "expected":
                None,
            "actual":
                None,
        }

    return {
        "index":
            index,
        "expected":
            codepoint_context(
                expected,
                index,
            ),
        "actual":
            codepoint_context(
                actual,
                index,
            ),
    }


def sequence_summary(expected: str, actual: str) -> dict[str, Any]:
    matcher = SequenceMatcher(
        None,
        expected,
        actual,
        autojunk=False,
    )

    opcodes = matcher.get_opcodes()
    counts = Counter(
        tag
        for tag, *_ in opcodes
    )

    deltas = []

    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "equal":
            continue

        deltas.append(
            {
                "tag":
                    tag,
                "expected_range":
                    [i1, i2],
                "actual_range":
                    [j1, j2],
                "expected_repr":
                    repr(
                        expected[i1:i2]
                    ),
                "actual_repr":
                    repr(
                        actual[j1:j2]
                    ),
                "expected_codepoints":
                    [
                        f"U+{ord(ch):04X}"
                        for ch in expected[i1:i2]
                    ],
                "actual_codepoints":
                    [
                        f"U+{ord(ch):04X}"
                        for ch in actual[j1:j2]
                    ],
            }
        )

    return {
        "ratio":
            matcher.ratio(),
        "opcode_counts":
            dict(counts),
        "non_equal_count":
            len(deltas),
        "deltas":
            deltas[:80],
    }


def paragraph_anatomy(
    expected: str,
    actual: str,
) -> dict[str, Any]:
    expected_nl = normalize_newlines(expected)
    actual_nl = normalize_newlines(actual)

    expected_nbsp = normalize_nbsp(expected_nl)
    actual_nbsp = normalize_nbsp(actual_nl)

    expected_hws = normalize_horizontal_ws(expected_nl)
    actual_hws = normalize_horizontal_ws(actual_nl)

    expected_all_ws = normalize_all_ws(expected_nl)
    actual_all_ws = normalize_all_ws(actual_nl)

    expected_non_ws = non_whitespace_stream(expected_nl)
    actual_non_ws = non_whitespace_stream(actual_nl)

    return {
        "expected_length":
            len(expected),
        "actual_length":
            len(actual),
        "length_delta":
            len(actual) - len(expected),
        "expected_sha256":
            digest_text(expected),
        "actual_sha256":
            digest_text(actual),
        "exact":
            expected == actual,
        "newline_normalized_exact":
            expected_nl == actual_nl,
        "nbsp_normalized_exact":
            expected_nbsp == actual_nbsp,
        "horizontal_whitespace_normalized_exact":
            expected_hws == actual_hws,
        "all_whitespace_normalized_exact":
            expected_all_ws == actual_all_ws,
        "non_whitespace_character_stream_exact":
            expected_non_ws == actual_non_ws,
        "expected_non_whitespace_sha256":
            digest_text(expected_non_ws),
        "actual_non_whitespace_sha256":
            digest_text(actual_non_ws),
        "first_difference":
            first_difference(
                expected,
                actual,
            ),
        "sequence_matcher":
            sequence_summary(
                expected,
                actual,
            ),
    }


# =================================================================================================
# Real REST helpers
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
    current_params: dict[str, Any] | None = dict(params)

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

        page_results = payload.get("results") or []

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

        next_text = str(next_value)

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
        "P1-07C3B2A — PARAGRAPH + DIRECT-CHILDREN CONTRACT ANATOMY"
    )
    print("=" * 120)

    # ---------------------------------------------------------------------------------------------
    # 1. Frozen chain
    # ---------------------------------------------------------------------------------------------

    print()
    print("1. FROZEN C3B2 FORENSIC CHAIN")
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

        hash_rows[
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

    c3b2 = c3b2_gate()

    print(
        "C3B2 immutable RED gate:",
        c3b2,
    )

    if not (
        hashes_green
        and c3b2["green"]
    ):
        print(
            "P1-07C3B2A: ABORT — frozen C3B2 forensic contract changed."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 2. Config + firewall
    # ---------------------------------------------------------------------------------------------

    print()
    print("2. REAL TARGET / GET-ONLY FIREWALL")
    print("-" * 120)

    config_green = (
        bool(config.CONFLUENCE_ENABLED)
        and str(config.CONFLUENCE_URL).rstrip("/")
        == EXPECTED_BASE_URL
        and str(config.CONFLUENCE_SPACE_KEY)
        == EXPECTED_SPACE_KEY
        and str(config.CONFLUENCE_USER)
        == EXPECTED_USER
        and bool(config.CONFLUENCE_PASSWORD)
    )

    print(
        "configuration exact:",
        config_green,
    )

    if not config_green:
        print(
            "P1-07C3B2A: CONFIG RED — no network request sent."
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
    # 3. Independent paragraph oracle
    # ---------------------------------------------------------------------------------------------

    print()
    print("3. SEALED STAGE4 INDEPENDENT FIVE-PARAGRAPH ORACLE")
    print("-" * 120)

    aifmd_path, aifmd_expected_hash, aifmd_actual_hash = (
        find_aifmd_stage4()
    )

    chunks = load_json(
        aifmd_path
    )

    if not isinstance(chunks, list):
        print(
            "P1-07C3B2A: SOURCE RED — AIFMD Stage4 is not a list."
        )
        return 2

    oracle = independent_paragraph_oracle(
        chunks
    )

    total_expected_paragraphs = sum(
        len(row["paragraphs"])
        for row in oracle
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
        "Article oracle:",
        [
            {
                "title":
                    row["title"],
                "page_id":
                    row["page_id"],
                "metadata_id":
                    row["metadata_id"],
                "chunk_indexes":
                    row["chunk_indexes"],
                "paragraph_count":
                    len(row["paragraphs"]),
            }
            for row in oracle
        ],
    )
    print(
        "total expected legal paragraphs:",
        total_expected_paragraphs,
    )

    if total_expected_paragraphs != 5:
        print(
            "P1-07C3B2A: SOURCE RED — expected exactly 5 legal paragraphs."
        )
        return 2

    # ---------------------------------------------------------------------------------------------
    # 4. Per-paragraph real anatomy
    # ---------------------------------------------------------------------------------------------

    print()
    print("4. REAL GET-ONLY FIVE-PARAGRAPH CHARACTER ANATOMY")
    print("-" * 120)

    page_rows = []
    paragraph_rows = []
    page_identity_failures = []

    for expected in oracle:
        status, payload = get_page(
            client,
            expected["page_id"],
        )

        page_identity_green = (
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

        if not page_identity_green:
            page_identity_failures.append(
                expected["page_id"]
            )

        actual_paragraphs = parse_legal_paragraphs(
            storage_value(payload)
        )

        count_green = (
            len(actual_paragraphs)
            == len(expected["paragraphs"])
        )

        page_row = {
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
                page_identity_green,
            "expected_paragraph_count":
                len(expected["paragraphs"]),
            "actual_paragraph_count":
                len(actual_paragraphs),
            "paragraph_count_green":
                count_green,
        }

        page_rows.append(
            page_row
        )

        print()
        print(
            "PAGE:",
            expected["page_id"],
            expected["title"],
        )
        print(
            "identity GREEN:",
            page_identity_green,
        )
        print(
            "paragraph count expected/actual:",
            len(expected["paragraphs"]),
            len(actual_paragraphs),
        )

        if not count_green:
            continue

        for local_index, (
            expected_paragraph,
            actual_paragraph,
        ) in enumerate(
            zip(
                expected["paragraphs"],
                actual_paragraphs,
            )
        ):
            anatomy = paragraph_anatomy(
                expected_paragraph,
                actual_paragraph,
            )

            row = {
                "page_id":
                    expected["page_id"],
                "title":
                    expected["title"],
                "chunk_index":
                    expected["chunk_indexes"][local_index],
                "paragraph_position":
                    local_index,
                "anatomy":
                    anatomy,
            }

            paragraph_rows.append(
                row
            )

            print()
            print(
                "  PARAGRAPH",
                local_index,
                "chunk_index",
                expected["chunk_indexes"][local_index],
            )
            print(
                "    length expected/actual/delta:",
                anatomy["expected_length"],
                anatomy["actual_length"],
                anatomy["length_delta"],
            )
            print(
                "    exact:",
                anatomy["exact"],
            )
            print(
                "    newline_normalized_exact:",
                anatomy["newline_normalized_exact"],
            )
            print(
                "    nbsp_normalized_exact:",
                anatomy["nbsp_normalized_exact"],
            )
            print(
                "    horizontal_whitespace_normalized_exact:",
                anatomy["horizontal_whitespace_normalized_exact"],
            )
            print(
                "    all_whitespace_normalized_exact:",
                anatomy["all_whitespace_normalized_exact"],
            )
            print(
                "    non_whitespace_character_stream_exact:",
                anatomy["non_whitespace_character_stream_exact"],
            )
            print(
                "    first_difference:",
                anatomy["first_difference"],
            )
            print(
                "    sequence_matcher:",
                anatomy["sequence_matcher"],
            )

    # ---------------------------------------------------------------------------------------------
    # 5. direct-children contract anatomy
    # ---------------------------------------------------------------------------------------------

    print()
    print("5. REAL DIRECT-CHILDREN CONTRACT ANATOMY")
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
                "spaceId_present":
                    "spaceId" in row,
                "spaceId_value":
                    row.get("spaceId"),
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

    direct_set_green = (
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

    descendant_set_green = (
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

    individual_page_space_parent_green = (
        not page_identity_failures
        and len(page_rows) == 2
        and all(
            row["spaceId"] == EXPECTED_SPACE_ID
            and row["parentId"] == PILOT_ID
            for row in page_rows
        )
    )

    direct_spaceid_presence = {
        page_id:
            {
                "present":
                    row["spaceId_present"],
                "value":
                    row["spaceId_value"],
            }
        for page_id, row in direct_by_id.items()
    }

    print(
        "direct-children HTTP statuses:",
        direct_statuses,
    )
    print(
        "direct children:",
        direct_by_id,
    )
    print(
        "direct child set/title/type/status exact:",
        direct_set_green,
    )
    print(
        "direct child spaceId presence:",
        direct_spaceid_presence,
    )
    print(
        "individual GET page spaceId=65718 + parentId=2981890:",
        individual_page_space_parent_green,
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
        "descendant set/title/type/status/parent/depth exact:",
        descendant_set_green,
    )

    # ---------------------------------------------------------------------------------------------
    # 6. Classification
    # ---------------------------------------------------------------------------------------------

    print()
    print("6. CLASSIFICATION SIGNAL")
    print("-" * 120)

    all_five_present = (
        len(paragraph_rows) == 5
    )

    all_non_ws_exact = (
        all_five_present
        and all(
            row["anatomy"][
                "non_whitespace_character_stream_exact"
            ]
            for row in paragraph_rows
        )
    )

    all_whitespace_normalized_exact = (
        all_five_present
        and all(
            row["anatomy"][
                "all_whitespace_normalized_exact"
            ]
            for row in paragraph_rows
        )
    )

    paragraph_contract_reconciled = (
        not page_identity_failures
        and all(
            row["paragraph_count_green"]
            for row in page_rows
        )
        and all_non_ws_exact
    )

    direct_children_contract_reconciled = (
        direct_set_green
        and descendant_set_green
        and individual_page_space_parent_green
    )

    no_extra_pages_proved = (
        direct_set_green
        and descendant_set_green
        and set(direct_by_id)
        == set(expected_by_id)
        and set(descendant_by_id)
        == set(expected_by_id)
    )

    if (
        paragraph_contract_reconciled
        and direct_children_contract_reconciled
        and no_extra_pages_proved
    ):
        classification = (
            "GREEN_DIAGNOSTIC_C3B2_FALSE_NEGATIVES_RECONCILED"
        )
        status = "GREEN_DIAGNOSTIC"
    else:
        classification = (
            "RED_DIAGNOSTIC_UNRESOLVED_PRODUCT_OR_HARNESS_DIFFERENCE"
        )
        status = "RED_DIAGNOSTIC"

    print(
        "five paragraphs present:",
        all_five_present,
    )
    print(
        "all five all-whitespace-normalized exact:",
        all_whitespace_normalized_exact,
    )
    print(
        "all five non-whitespace character streams exact:",
        all_non_ws_exact,
    )
    print(
        "paragraph contract reconciled:",
        paragraph_contract_reconciled,
    )
    print(
        "direct-children contract reconciled:",
        direct_children_contract_reconciled,
    )
    print(
        "no extra pages proved:",
        no_extra_pages_proved,
    )
    print(
        "classification:",
        classification,
    )

    # ---------------------------------------------------------------------------------------------
    # 7. Post-run immutability
    # ---------------------------------------------------------------------------------------------

    print()
    print("7. POST-RUN IMMUTABILITY")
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
        "sealed AIFMD Stage4 unchanged:",
        stage4_unchanged,
    )

    # ---------------------------------------------------------------------------------------------
    # 8. Evidence/result
    # ---------------------------------------------------------------------------------------------

    print()
    print("8. RESULT")
    print("-" * 120)

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c3b2_immutable_red_exact":
            c3b2["green"],
        "sealed_aifmd_stage4_exact":
            aifmd_expected_hash
            == aifmd_actual_hash,
        "exact_five_expected_paragraphs":
            total_expected_paragraphs == 5,
        "both_real_page_identities_exact":
            not page_identity_failures,
        "actual_paragraph_counts_1_and_4_exact":
            [row["actual_paragraph_count"] for row in page_rows]
            == [1, 4],
        "all_five_paragraphs_present":
            all_five_present,
        "all_non_whitespace_character_streams_exact":
            all_non_ws_exact,
        "paragraph_contract_reconciled":
            paragraph_contract_reconciled,
        "direct_child_ids_titles_types_status_exact":
            direct_set_green,
        "individual_get_space_parent_exact":
            individual_page_space_parent_green,
        "descendant_subtree_exact":
            descendant_set_green,
        "no_extra_pilot_pages":
            no_extra_pages_proved,
        "direct_children_contract_reconciled":
            direct_children_contract_reconciled,
        "post_run_frozen_hashes_green":
            post_hashes_green,
        "sealed_stage4_unchanged":
            stage4_unchanged,
        "get_only_network_mode":
            True,
        "no_confluence_mutation":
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
            "P1-07C3B2A",
        "status":
            status,
        "classification":
            classification,
        "checks":
            checks,
        "failures":
            failures,
        "hashes_pre":
            hash_rows,
        "hashes_post":
            post_hash_rows,
        "c3b2_gate":
            c3b2,
        "aifmd_stage4": {
            "relative_path":
                aifmd_path.relative_to(ROOT).as_posix(),
            "expected_sha256":
                aifmd_expected_hash,
            "actual_sha256_pre":
                aifmd_actual_hash,
            "actual_sha256_post":
                post_aifmd_hash,
        },
        "page_rows":
            page_rows,
        "paragraph_rows":
            paragraph_rows,
        "direct_children": {
            "http_statuses":
                direct_statuses,
            "rows":
                direct_by_id,
            "semantic_set_green":
                direct_set_green,
            "spaceId_presence":
                direct_spaceid_presence,
        },
        "individual_page_space_parent_green":
            individual_page_space_parent_green,
        "descendants": {
            "http_statuses":
                descendant_statuses,
            "rows":
                descendant_by_id,
            "semantic_subtree_green":
                descendant_set_green,
        },
        "paragraph_contract": {
            "all_five_present":
                all_five_present,
            "all_whitespace_normalized_exact":
                all_whitespace_normalized_exact,
            "all_non_whitespace_character_streams_exact":
                all_non_ws_exact,
            "reconciled":
                paragraph_contract_reconciled,
        },
        "direct_children_contract": {
            "reconciled":
                direct_children_contract_reconciled,
            "no_extra_pages_proved":
                no_extra_pages_proved,
        },
        "network_mode":
            "GET_ONLY",
        "confluence_mutation_invoked":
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
        "Production code modified:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    if status == "GREEN_DIAGNOSTIC":
        print(
            "P1-07C3B2A: GREEN DIAGNOSTIC — the immutable C3B2 RED is explained "
            "by two harness contracts. The five real legal paragraphs preserve "
            "their non-whitespace character streams in exact chunk order, and the "
            "pilot subtree contains exactly the two expected Article pages. The "
            "direct-children payload is certified by its own returned fields, while "
            "spaceId=65718 and parentId=2981890 are certified separately by direct "
            "GET /api/v2/pages/{id}. Preserve C3B2 and C3B2A; create a distinct "
            "reconciled independent C3B2 V2 seal before closing the real write pilot."
        )
        return 0

    print(
        "P1-07C3B2A: RED DIAGNOSTIC — at least one paragraph or hierarchy "
        "difference remains unexplained. Preserve all real pages and immutable "
        "evidence; do not patch or rerun the write pilot."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
