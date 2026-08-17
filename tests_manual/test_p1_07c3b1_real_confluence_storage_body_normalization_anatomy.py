from __future__ import annotations

"""
P1-07C3B1 — REAL CONFLUENCE STORAGE-BODY NORMALIZATION ANATOMY

Classification intent
---------------------
C3B created exactly three authorized pages, but the two Article REST-v2
read-backs were not byte-for-byte equal to the production-generated storage
HTML while all identity/presentation presence controls remained GREEN.

This harness is a READ-ONLY forensic diagnostic. It must NOT:
- recreate the pilot;
- update any page;
- delete any page;
- invoke Stage4;
- modify production.

It:
1. freezes the production/C2C/C3A/C3B harness chain;
2. reads the immutable C3B evidence and requires POSTWRITE_RED with the exact
   three created page IDs from the historical run;
3. re-seals the AIFMD Stage4 source;
4. independently selects the two AIFMD 069A Article logical pages;
5. rebuilds the exact production bodies with _build_article_body();
6. GETs the already-created real pages via REST v2 only;
7. reports byte/string differences precisely;
8. tests narrow normalization hypotheses without changing the pages;
9. proves whether metadata rows and legal text survived semantically.

Historical real pages from C3B:
- pilot container: 2981890
- Article 69a:    3080195
- Article 69-a:  3080211
"""

from collections import Counter
from difflib import SequenceMatcher
from hashlib import sha256
from html.parser import HTMLParser
import html
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import confluencer


EXPECTED_BASE_URL = "https://poubelletest100.atlassian.net/wiki"
EXPECTED_USER = "poubelletest100@gmail.com"
EXPECTED_SPACE_KEY = "ekbspace"
EXPECTED_SPACE_ID = "65718"
EXPECTED_HOMEPAGE_ID = "65825"

AIFMD_DOCUMENT = "02011L0061-20260416"
AIFMD_ARTICLE_NUMBER = "069A"

PILOT_ID = "2981890"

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
    },
]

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
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

C3B_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b"
    / "bounded_real_write_pilot_evidence.json"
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
    / "test_p1_07c3b1"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "real_storage_body_normalization_anatomy.json"
)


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
        "P1-07C3B1 READ-ONLY violation: mutation route invoked."
    )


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
        result[
            relative.strip().replace("\\", "/")
        ] = hash_value.strip().lower()

    return result


def find_aifmd_stage4() -> tuple[Path, str]:
    sums = parse_stage4_sums()

    matches = [
        (relative, expected_hash)
        for relative, expected_hash in sums.items()
        if relative.startswith(AIFMD_DOCUMENT + "/")
        and relative.endswith("_chunked.json")
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one AIFMD Stage4 chunked file, got {len(matches)}."
        )

    relative, expected_hash = matches[0]
    path = STAGE4_ROOT / Path(relative)

    if not path.is_file():
        raise RuntimeError(
            f"Missing sealed AIFMD Stage4 file: {path}"
        )

    actual = digest(path)

    if actual != expected_hash:
        raise RuntimeError(
            "AIFMD Stage4 checksum mismatch."
        )

    return path, expected_hash


def logical_content_type(metadata: dict[str, Any]) -> str:
    return str(
        metadata.get("content_type", "article")
        or "article"
    ).strip().casefold()


def article_title(page_key: Any, chunks: list[dict[str, Any]]) -> str:
    metadata = chunks[0].get("metadata", {})
    return str(
        metadata.get("Article_Title")
        or metadata.get("Article_number")
        or page_key
    )[:240]


def select_articles(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    grouped = confluencer._group_chunks_by_article(chunks)
    found = {}

    for page_key, page_chunks in grouped.items():
        if not page_chunks:
            continue

        metadata = page_chunks[0].get("metadata", {})

        if logical_content_type(metadata) != "article":
            continue

        if str(
            metadata.get("Article_number", "")
            or ""
        ).strip().upper() != AIFMD_ARTICLE_NUMBER:
            continue

        title = article_title(page_key, page_chunks)

        ids = []
        for chunk in page_chunks:
            metadata_id = str(
                chunk.get("metadata", {}).get("id", "")
                or ""
            )
            if metadata_id and metadata_id not in ids:
                ids.append(metadata_id)

        found[title] = {
            "title":
                title,
            "metadata_ids":
                ids,
            "chunks":
                page_chunks,
            "chunk_count":
                len(page_chunks),
            "expected_body":
                confluencer._build_article_body(page_chunks),
        }

    ordered = []

    for expected in EXPECTED_ARTICLES:
        row = found.get(expected["title"])

        if row is None:
            raise RuntimeError(
                f"Missing Article model for {expected['title']}"
            )

        if row["metadata_ids"] != [expected["metadata_id"]]:
            raise RuntimeError(
                f"metadata.id mismatch for {expected['title']}"
            )

        if row["chunk_count"] != expected["chunk_count"]:
            raise RuntimeError(
                f"chunk count mismatch for {expected['title']}"
            )

        row["page_id"] = expected["page_id"]
        ordered.append(row)

    if len(found) != 2:
        raise RuntimeError(
            f"Expected exactly two 069A Article pages, got {len(found)}."
        )

    return ordered


class VisibleTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.casefold() == "br":
            self.parts.append("\n")

    def handle_startendtag(self, tag: str, attrs) -> None:
        if tag.casefold() == "br":
            self.parts.append("\n")


def visible_text(value: str) -> str:
    parser = VisibleTextParser()
    parser.feed(value)
    parser.close()
    return "".join(parser.parts)


def compact_visible_text(value: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        visible_text(value),
    ).strip()


def normalize_newlines(value: str) -> str:
    return value.replace("\r\n", "\n").replace("\r", "\n")


def normalize_br(value: str) -> str:
    return re.sub(
        r"<br\s*/?>",
        "<br>",
        value,
        flags=re.IGNORECASE,
    )


def normalize_intertag_ws(value: str) -> str:
    return re.sub(
        r">\s+<",
        "><",
        value,
    )


def normalize_common(value: str) -> str:
    value = normalize_newlines(value)
    value = normalize_br(value)
    value = normalize_intertag_ws(value)
    return value.strip()


def first_difference(a: str, b: str) -> dict[str, Any]:
    limit = min(len(a), len(b))
    index = None

    for i in range(limit):
        if a[i] != b[i]:
            index = i
            break

    if index is None and len(a) != len(b):
        index = limit

    if index is None:
        return {
            "index": None,
            "expected_context": None,
            "actual_context": None,
        }

    left = max(0, index - 160)
    right_a = min(len(a), index + 320)
    right_b = min(len(b), index + 320)

    return {
        "index":
            index,
        "expected_context":
            repr(a[left:right_a]),
        "actual_context":
            repr(b[left:right_b]),
    }


def opcode_summary(a: str, b: str) -> dict[str, Any]:
    matcher = SequenceMatcher(
        None,
        a,
        b,
        autojunk=False,
    )

    opcodes = matcher.get_opcodes()
    counts = Counter(op[0] for op in opcodes)

    non_equal = [
        {
            "tag": tag,
            "a_start": i1,
            "a_end": i2,
            "b_start": j1,
            "b_end": j2,
            "expected": repr(a[i1:i2][:300]),
            "actual": repr(b[j1:j2][:300]),
        }
        for tag, i1, i2, j1, j2 in opcodes
        if tag != "equal"
    ]

    return {
        "opcode_counts":
            dict(counts),
        "non_equal_count":
            len(non_equal),
        "first_non_equal":
            non_equal[:20],
        "ratio":
            matcher.ratio(),
    }


def metadata_rows_from_html(value: str) -> list[tuple[str, str]]:
    rows = re.findall(
        r"<tr>\s*<th>(.*?)</th>\s*<td>(.*?)</td>\s*</tr>",
        value,
        flags=re.IGNORECASE | re.DOTALL,
    )

    result = []

    for key, rendered in rows:
        key_text = html.unescape(
            re.sub(r"<[^>]+>", "", key)
        ).strip()

        rendered_text = html.unescape(
            re.sub(
                r"<br\s*/?>",
                "\n",
                rendered,
                flags=re.IGNORECASE,
            )
        )

        rendered_text = re.sub(
            r"<[^>]+>",
            "",
            rendered_text,
        )

        result.append(
            (
                key_text,
                rendered_text,
            )
        )

    return result


def c3b_evidence_gate() -> dict[str, Any]:
    if not C3B_EVIDENCE.is_file():
        return {
            "green":
                False,
            "reason":
                "C3B evidence missing",
            "sha256":
                None,
        }

    payload = load_json(C3B_EVIDENCE)
    actual_sha = digest(C3B_EVIDENCE)

    created = payload.get("created_pages") or []
    created_map = {
        str(row.get("title", "")):
            str(row.get("id", ""))
        for row in created
        if isinstance(row, dict)
    }

    expected_created = {
        "EKB_RPC_PILOT_AIFMD_069A":
            PILOT_ID,
        EXPECTED_ARTICLES[0]["title"]:
            EXPECTED_ARTICLES[0]["page_id"],
        EXPECTED_ARTICLES[1]["title"]:
            EXPECTED_ARTICLES[1]["page_id"],
    }

    checks = payload.get("checks") or {}

    expected_failures = {
        "all_v2_readbacks_exact",
        "article_bodies_exact_production_html",
    }

    observed_failures = {
        key
        for key, value in checks.items()
        if value is False
    }

    gate = (
        payload.get("phase") == "P1-07C3B"
        and payload.get("status") == "POSTWRITE_RED"
        and payload.get("classification")
        == "BOUNDED_REAL_CONFLUENCE_WRITE_PILOT"
        and created_map == expected_created
        and observed_failures == expected_failures
        and payload.get("automatic_cleanup_attempted") is False
        and payload.get("production_code_modified") is False
        and payload.get("stage4_invoked") is False
    )

    return {
        "green":
            gate,
        "sha256":
            actual_sha,
        "created_pages":
            created_map,
        "observed_false_checks":
            sorted(observed_failures),
    }


def read_page(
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

    try:
        payload = response.json()
    except Exception:
        payload = {
            "_body_prefix":
                response.text[:500],
        }

    return response.status_code, payload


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


def analyze_body(
    expected: str,
    actual: str,
    metadata_id: str,
) -> dict[str, Any]:
    expected_rows = metadata_rows_from_html(expected)
    actual_rows = metadata_rows_from_html(actual)

    expected_visible = compact_visible_text(expected)
    actual_visible = compact_visible_text(actual)

    expected_text_after_table = (
        expected.split("</table>", 1)[1]
        if "</table>" in expected
        else ""
    )

    actual_text_after_table = (
        actual.split("</table>", 1)[1]
        if "</table>" in actual
        else ""
    )

    normalization_checks = {
        "exact":
            expected == actual,
        "newline_only":
            normalize_newlines(expected)
            == normalize_newlines(actual),
        "br_only":
            normalize_br(expected)
            == normalize_br(actual),
        "intertag_whitespace_only":
            normalize_intertag_ws(expected)
            == normalize_intertag_ws(actual),
        "common_normalization":
            normalize_common(expected)
            == normalize_common(actual),
        "visible_text_exact_after_whitespace_collapse":
            expected_visible
            == actual_visible,
        "metadata_rows_exact":
            expected_rows
            == actual_rows,
        "legal_text_visible_exact":
            compact_visible_text(expected_text_after_table)
            == compact_visible_text(actual_text_after_table),
    }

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
        "first_difference":
            first_difference(expected, actual),
        "sequence_matcher":
            opcode_summary(expected, actual),
        "normalization_checks":
            normalization_checks,
        "expected_metadata_row_count":
            len(expected_rows),
        "actual_metadata_row_count":
            len(actual_rows),
        "metadata_id_visible_actual":
            html.escape(metadata_id).replace("\n", "<br/>")
            in actual
            or metadata_id in visible_text(actual),
        "actual_starts_table":
            actual.lstrip().startswith("<table"),
        "actual_has_legal_text_after_table":
            bool(actual_text_after_table.strip()),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C3B1 — REAL CONFLUENCE STORAGE-BODY NORMALIZATION ANATOMY"
    )
    print("=" * 120)

    print()
    print("1. FROZEN LOCAL / C3B FORENSIC GATES")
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

    c3b = c3b_evidence_gate()

    print(
        "C3B evidence gate:",
        c3b,
    )

    if not (
        hashes_green
        and c3b["green"]
    ):
        print(
            "P1-07C3B1: ABORT — frozen/C3B forensic contract changed."
        )
        return 2

    print()
    print("2. RUNTIME TARGET / READ-ONLY FIREWALL")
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

    print("configuration exact:", config_green)

    if not config_green:
        print(
            "P1-07C3B1: CONFIG RED — no network request sent."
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

    print("POST/PUT/PATCH/DELETE blocked:", True)

    print()
    print("3. SEALED AIFMD MODEL RECONSTRUCTION")
    print("-" * 120)

    aifmd_path, aifmd_hash = find_aifmd_stage4()
    chunks = load_json(aifmd_path)
    articles = select_articles(chunks)

    print(
        "AIFMD Stage4:",
        aifmd_path.relative_to(ROOT),
    )
    print(
        "AIFMD SHA256:",
        aifmd_hash,
    )
    print(
        "Article models:",
        [
            {
                "title":
                    row["title"],
                "page_id":
                    row["page_id"],
                "chunk_count":
                    row["chunk_count"],
                "metadata_id":
                    row["metadata_ids"][0],
            }
            for row in articles
        ],
    )

    print()
    print("4. REAL GET-ONLY BODY DIFFERENTIAL")
    print("-" * 120)

    rows = []
    network_failures = []

    for row in articles:
        status, payload = read_page(
            client,
            row["page_id"],
        )

        actual = storage_value(payload)
        expected = row["expected_body"]

        page_identity_green = (
            status == 200
            and str(payload.get("id", ""))
            == row["page_id"]
            and str(payload.get("title", ""))
            == row["title"]
            and str(payload.get("spaceId", ""))
            == EXPECTED_SPACE_ID
            and str(payload.get("parentId", ""))
            == PILOT_ID
            and str(payload.get("status", "")).lower()
            == "current"
        )

        if not page_identity_green:
            network_failures.append(
                {
                    "page_id":
                        row["page_id"],
                    "status":
                        status,
                    "payload_identity": {
                        "id":
                            payload.get("id"),
                        "title":
                            payload.get("title"),
                        "spaceId":
                            payload.get("spaceId"),
                        "parentId":
                            payload.get("parentId"),
                        "status":
                            payload.get("status"),
                    },
                }
            )

        anatomy = analyze_body(
            expected,
            actual,
            row["metadata_ids"][0],
        )

        output_row = {
            "title":
                row["title"],
            "page_id":
                row["page_id"],
            "page_identity_green":
                page_identity_green,
            "anatomy":
                anatomy,
        }

        rows.append(output_row)

        print()
        print("PAGE:", row["page_id"], row["title"])
        print("identity GREEN:", page_identity_green)
        print(
            "length expected/actual/delta:",
            anatomy["expected_length"],
            anatomy["actual_length"],
            anatomy["length_delta"],
        )
        print(
            "SHA expected:",
            anatomy["expected_sha256"],
        )
        print(
            "SHA actual:  ",
            anatomy["actual_sha256"],
        )
        print(
            "first difference:",
            anatomy["first_difference"],
        )
        print(
            "sequence matcher:",
            anatomy["sequence_matcher"],
        )
        print(
            "normalization checks:",
            anatomy["normalization_checks"],
        )
        print(
            "metadata rows expected/actual:",
            anatomy["expected_metadata_row_count"],
            anatomy["actual_metadata_row_count"],
        )
        print(
            "metadata.id visible actual:",
            anatomy["metadata_id_visible_actual"],
        )

    print()
    print("5. CLASSIFICATION SIGNAL")
    print("-" * 120)

    exact_failures = [
        row
        for row in rows
        if not row["anatomy"]["normalization_checks"]["exact"]
    ]

    semantic_green = (
        not network_failures
        and len(exact_failures) == 2
        and all(
            row["anatomy"]["normalization_checks"][
                "visible_text_exact_after_whitespace_collapse"
            ]
            for row in rows
        )
        and all(
            row["anatomy"]["normalization_checks"][
                "metadata_rows_exact"
            ]
            for row in rows
        )
        and all(
            row["anatomy"]["normalization_checks"][
                "legal_text_visible_exact"
            ]
            for row in rows
        )
        and all(
            row["anatomy"]["metadata_id_visible_actual"]
            for row in rows
        )
        and all(
            row["anatomy"]["actual_starts_table"]
            for row in rows
        )
        and all(
            row["anatomy"]["actual_has_legal_text_after_table"]
            for row in rows
        )
    )

    common_normalization_green = (
        all(
            row["anatomy"]["normalization_checks"][
                "common_normalization"
            ]
            for row in rows
        )
    )

    if semantic_green:
        classification = (
            "HARNESS_RECONCILIATION_CANDIDATE_CONFLUENCE_STORAGE_CANONICALIZATION"
        )
    else:
        classification = (
            "UNRESOLVED_PRODUCT_OR_STORAGE_TRANSFORMATION"
        )

    print(
        "semantic preservation GREEN:",
        semantic_green,
    )
    print(
        "common narrow normalization explains byte delta:",
        common_normalization_green,
    )
    print(
        "classification:",
        classification,
    )

    payload = {
        "phase":
            "P1-07C3B1",
        "status":
            "GREEN_DIAGNOSTIC"
            if semantic_green
            else "RED_DIAGNOSTIC",
        "classification":
            classification,
        "frozen_hashes_green":
            hashes_green,
        "c3b_evidence_gate":
            c3b,
        "c3b_evidence_sha256":
            c3b["sha256"],
        "aifmd_stage4": {
            "relative_path":
                aifmd_path.relative_to(ROOT).as_posix(),
            "sha256":
                aifmd_hash,
        },
        "pages":
            rows,
        "network_failures":
            network_failures,
        "semantic_preservation_green":
            semantic_green,
        "common_narrow_normalization_green":
            common_normalization_green,
        "confluence_mutation_invoked":
            False,
        "network_mode":
            "GET_ONLY",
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
    print("Confluence mutation invoked:", False)
    print("Network mode:", "GET ONLY")
    print("Production code modified:", False)
    print("Stage4 invoked:", False)

    if semantic_green:
        print(
            "P1-07C3B1: GREEN DIAGNOSTIC — the historical C3B byte-exact "
            "body failures are compatible with Confluence storage-format "
            "canonicalization while page identity, metadata-table semantics, "
            "metadata.id provenance, and visible legal text remain exact. "
            "Preserve C3B RED and C3B1 evidence; a reconciled independent "
            "post-write GREEN seal is still required before scope expansion."
        )
        return 0

    print(
        "P1-07C3B1: RED DIAGNOSTIC — semantic preservation was not fully "
        "proved. Preserve all three existing pilot pages and do not mutate "
        "or rerun the write pilot."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
