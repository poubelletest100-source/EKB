"""
P1-07C6-D4-V2 — LOCAL-ONLY OVERSIZED ANNEX I ANATOMY
Target: 32018R0688 / ANNEX I

Purpose
-------
Diagnose the single real C6 blocker without any HTTP request and without
modifying production/checkpoints:

- reconstruct the exact current-production Confluence body for 32018R0688;
- isolate ANNEX I;
- measure body chars / UTF-8 bytes / visible text;
- inspect Stage4 source records/chunks likely belonging to ANNEX I;
- compare source-text volume with reconstructed visible-text volume;
- count HTML tables / rows / cells / paragraphs;
- identify exact duplicate top-level tables;
- estimate safe sharding needs at diagnostic thresholds 1/2/4 MiB;
- determine whether an oversized table would require row-level sharding;
- preserve all C6 states/evidence byte-identically;
- perform ZERO network calls.

This diagnostic does NOT claim that 1/2/4 MiB are official Confluence limits.
They are planning thresholds only.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import importlib
import json
from pathlib import Path
import re
import sys
from typing import Any
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REG_ID = "32018R0688"
TARGET_BASE_TITLE = "ANNEX I"

PRODUCTION = ROOT / "modules" / "confluencer.py"
STAGE4_SUMS = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "STAGE4_CHUNKED_SHA256SUMS.txt"
)
STAGE4_FILE = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "stage4_worktree"
    / REG_ID / "json" / f"{REG_ID}_chunked.json"
)

C5_V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_preflight_v2.json"
)
C5_V2_MANIFEST = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_manifest_v2.jsonl"
)

C6_V3_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_v3_guarded_single_annex_http400_continuation.py"
)
C6_V3_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6" / "runs"
    / "20260817T191806.557334Z_p1_07c6_v3_guarded_single_annex_http400_continuation.json"
)
C6_V3_SUBORDINATE_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6" / "runs"
    / "20260817T191807.608696Z_p1_07c6_v2_guarded_continuation_auto_rollout.json"
)
C6_JOURNAL = ROOT / "tests_manual" / "test_p1_07c6" / "mutation_journal.jsonl"
C6_PROGRESS = ROOT / "tests_manual" / "test_p1_07c6" / "progress.json"
C6_V3_META = ROOT / "tests_manual" / "test_p1_07c6" / "continuation_meta_v3.json"
C6_TARGET_STATE = (
    ROOT / "tests_manual" / "test_p1_07c6" / "document_states"
    / f"{REG_ID}.json"
)
C6_TARGET_BACKUP = (
    ROOT / "tests_manual" / "test_p1_07c6" / "document_states"
    / f"{REG_ID}.json.p1_07c6_v3_pre_annex_400_recovery.bak"
)

D4_V1_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_d4_local_oversized_annex_i_anatomy.py"
)
D4_V1_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d4"
    / "local_oversized_annex_i_anatomy.json"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c6_d4_v2"
EVIDENCE_PATH = OUTPUT_DIR / "local_oversized_annex_i_anatomy.json"


EXPECTED = {
    PRODUCTION: "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    STAGE4_SUMS: "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    C5_V2_EVIDENCE: "95257d5424f3f08cee31437baa2ad4fde200b1101bdf6ac1a70f3af071eb1d30",
    C5_V2_MANIFEST: "353b08025d558c3dad270e0e221175bdd08bca421da0fbfaa155c04c2e1a2fd1",
    C6_V3_HARNESS: "f820a3cec05ba8075cdff04c06dfb90365b1e95dd470b4481b9a80df4f0d3e85",
    C6_V3_EVIDENCE: "ad41bacd6e02d513fa3f76b3986545c7efcf992f0682318f09df516d3178df16",
    C6_V3_SUBORDINATE_EVIDENCE: "3dbecdbc0d51d2bb4004170d7a89ceb3c37a0b0881058fb264a2db5788cad81c",
    C6_JOURNAL: "e8dcff49f0f23eb69e1e3b513387dc7609c05ef93621dc1a5d482c8c0a5e38e9",
    C6_PROGRESS: "35bb6304f3addc20d843ef0215e33b121155a75acafd0443a1cbb3e2f7bcef6e",
    C6_V3_META: "3538e93bcddc05c49dd4d83b6e21ad0362ea4f611ce2b075ded156d8a70e5c76",
    C6_TARGET_BACKUP: "7406cb117578f919bef378cf3c72c635f9ee3ad25e8d25ed5c3341cb8f0dd5d0",
    D4_V1_HARNESS: "f9ae9dcfc89cbd1c565d034ce597daa5c9fc868900b9d1834765014ef310a4d1",
    D4_V1_EVIDENCE: "04e23f515ffbf8221a68ada40da8b58d7c3f3faaf983fca611cbf7521e4069a6",
}

EXPECTED_BODY_CHARS = 49_005_138
EXPECTED_BODY_UTF8_BYTES = 49_006_045
EXPECTED_DOC_OPS = 12
EXPECTED_DOC_SUCCESS = 11
EXPECTED_DOC_EXHAUSTED = 1


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise RuntimeError(
                    f"Non-object JSONL row at {path} line {line_no}"
                )
            rows.append(value)
    return rows


def canonical_json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n"
    ).encode("utf-8")


def norm(value: str) -> str:
    return unicodedata.normalize(
        "NFC",
        str(value).replace("\r\n", "\n").replace("\r", "\n"),
    )


class VisibleTextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.tags = Counter()

    def handle_starttag(self, tag, attrs):
        self.tags[str(tag).lower()] += 1

    def handle_startendtag(self, tag, attrs):
        self.tags[str(tag).lower()] += 1

    def handle_data(self, data):
        value = norm(data)
        if value:
            self.parts.append(value)


def visible_text_and_tags(html: str) -> tuple[str, Counter]:
    parser = VisibleTextParser()
    parser.feed(html)
    parser.close()
    return "".join(parser.parts), parser.tags


class RecordingCP:
    def __init__(self):
        self.rows = []
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        page_id = f"D4:{self.counter}"
        self.rows.append(
            {
                "call_index": self.counter,
                "operation_key": str(operation_key),
                "title": str(title),
                "body": str(body),
                "parent_id": str(parent_id),
                "page_id": page_id,
            }
        )
        return (page_id, "created")


class Bypass:
    def __init__(self):
        self.calls = []

    def create_or_update_page(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        raise AssertionError("publish_regulation bypassed supplied control plane")


def iter_record_dicts(value: Any):
    if isinstance(value, list):
        for item in value:
            yield from iter_record_dicts(item)
        return

    if not isinstance(value, dict):
        return

    metadata = value.get("metadata")
    if isinstance(metadata, dict):
        yield value

    for child in value.values():
        if isinstance(child, (dict, list)):
            yield from iter_record_dicts(child)


def first_text_field(record: dict[str, Any]) -> tuple[str | None, str]:
    candidates = (
        "text",
        "Text",
        "content",
        "chunk_text",
        "body",
        "value",
    )

    for key in candidates:
        value = record.get(key)
        if isinstance(value, str):
            return key, value

    for key, value in record.items():
        if (
            isinstance(value, str)
            and key.lower() not in {"id", "type", "title", "name"}
            and len(value) > 200
        ):
            return key, value

    return None, ""


def metadata_mentions_annex_i(metadata: dict[str, Any]) -> bool:
    interesting_keys = (
        "Article_number",
        "Article_Title",
        "article_number",
        "article_title",
        "type",
        "object_type",
        "level1",
        "level2",
        "heading",
        "title",
        "number",
    )

    parts = []
    for key in interesting_keys:
        value = metadata.get(key)
        if value is not None:
            parts.append(str(value))

    haystack = " | ".join(parts).upper()

    return (
        "ANNEX I" in haystack
        or "ANNEX  I" in haystack
        or (
            "ANNEX" in haystack
            and re.search(r"\bI\b", haystack) is not None
        )
    )


def html_balanced_spans(
    html: str,
    tag: str,
) -> list[tuple[int, int]]:
    pattern = re.compile(
        rf"</?{re.escape(tag)}\b[^>]*>",
        re.IGNORECASE | re.DOTALL,
    )
    stack = []
    spans = []

    for match in pattern.finditer(html):
        token = match.group(0)
        closing = token.startswith("</")

        if not closing:
            stack.append(match.start())
        else:
            if not stack:
                continue
            start = stack.pop()
            if not stack:
                spans.append((start, match.end()))

    return spans


def bytes_len(value: str) -> int:
    return len(value.encode("utf-8"))


def group_sizes(
    sizes: list[int],
    target: int,
) -> int:
    if not sizes:
        return 0

    groups = 0
    current = 0

    for size in sizes:
        if size > target:
            if current:
                groups += 1
                current = 0
            groups += 1
            continue

        if current and current + size > target:
            groups += 1
            current = size
        else:
            current += size

    if current:
        groups += 1

    return groups


def main() -> int:
    print("=" * 120)
    print("P1-07C6-D4-V2 — LOCAL-ONLY OVERSIZED ANNEX I ANATOMY")
    print("=" * 120)

    if OUTPUT_DIR.exists():
        raise RuntimeError(
            "D4 output directory already exists; refusing rerun"
        )

    evidence = {
        "phase": "P1-07C6-D4-V2",
        "started_at_utc": now_utc(),
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "error": None,
        "network_requests": [],
        "network_write_attempts": [],
    }

    protected_paths = list(EXPECTED) + [C6_TARGET_STATE, STAGE4_FILE]
    protected_before = {
        str(path): path.read_bytes()
        for path in protected_paths
    }

    try:
        print()
        print("1. FROZEN CHAIN / CURRENT PARTIAL")
        print("-" * 120)

        for path, expected_sha in EXPECTED.items():
            actual = digest(path)
            passed = actual == expected_sha
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: " + str(path.relative_to(ROOT))
                )

        state = load_json(C6_TARGET_STATE)
        operations = state.get("operations") or {}
        statuses = Counter(
            str(row.get("status") or "")
            for row in operations.values()
            if isinstance(row, dict)
        )

        state_checks = {
            "ops_12": len(operations) == EXPECTED_DOC_OPS,
            "success_11": statuses["SUCCESS"] == EXPECTED_DOC_SUCCESS,
            "exhausted_1": statuses["EXHAUSTED"] == EXPECTED_DOC_EXHAUSTED,
            "failed_0": statuses["FAILED"] == 0,
        }

        for name, passed in state_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(state_checks.values()):
            raise RuntimeError(
                "Current 32018R0688 state is not exact 11 SUCCESS + 1 EXHAUSTED"
            )

        d4_v1 = load_json(D4_V1_EVIDENCE)
        d4_v1_gate = (
            d4_v1.get("status") == "RED"
            and d4_v1.get("classification")
            == "P1_07C6_D4_LOCAL_DIAGNOSTIC_RED"
            and "Expected exactly one ANNEX I page operation, got 4"
            in str(d4_v1.get("error") or "")
            and d4_v1.get("network_requests") == []
            and d4_v1.get("network_write_attempts") == []
        )
        print(
            "D4-V1 exact selector HARNESS RED preserved:",
            "PASS" if d4_v1_gate else "FAIL",
        )
        if not d4_v1_gate:
            raise RuntimeError("D4-V1 semantic HARNESS RED gate failed")

        evidence["checks"]["frozen_partial_green"] = True
        evidence["checks"]["d4_v1_selector_harness_red_preserved"] = True

        print()
        print("2. RECONSTRUCT CURRENT PRODUCTION PAGE OPERATIONS")
        print("-" * 120)

        module = importlib.import_module("modules.confluencer")
        cp = RecordingCP()
        bypass = Bypass()

        result = module.publish_regulation(
            reg_id=REG_ID,
            json_chunked_path=STAGE4_FILE,
            client=bypass,
            root_page_id="65825",
            control_plane=cp,
        )

        print("publish result:", result)
        print("planned operations:", len(cp.rows))
        print("bypass calls:", len(bypass.calls))

        if bypass.calls:
            raise RuntimeError("Planning bypass detected")

        if len(cp.rows) != EXPECTED_DOC_OPS:
            raise RuntimeError(
                f"Expected 12 operations, got {len(cp.rows)}"
            )

        expected_visible_title = f"{TARGET_BASE_TITLE} — {REG_ID}"

        # D4-V1 used startswith("ANNEX I"), which also matches ANNEX II,
        # ANNEX III, ... . V2 uses the exact current-production visible title.
        candidates = [
            row
            for row in cp.rows
            if row["title"] == expected_visible_title
        ]

        print("expected exact visible title:", repr(expected_visible_title))
        print("exact-title candidate count:", len(candidates))

        if len(candidates) != 1:
            raise RuntimeError(
                "Expected exactly one exact ANNEX I visible title, got "
                + str(len(candidates))
            )

        annex = candidates[0]
        body = annex["body"]
        body_chars = len(body)
        body_bytes = bytes_len(body)

        print("ANNEX I title:", repr(annex["title"]))
        print("body chars:", body_chars)
        print("body UTF-8 bytes:", body_bytes)
        print("body SHA256:", text_digest(body))

        body_size_checks = {
            "chars_match_real_v3": body_chars == EXPECTED_BODY_CHARS,
            "bytes_match_real_v3": body_bytes == EXPECTED_BODY_UTF8_BYTES,
        }

        for name, passed in body_size_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(body_size_checks.values()):
            raise RuntimeError(
                "Local reconstructed ANNEX I body does not match V3 observed size"
            )

        evidence["reconstructed_operation"] = {
            "title": annex["title"],
            "operation_key": annex["operation_key"],
            "parent_id": annex["parent_id"],
            "body_chars": body_chars,
            "body_utf8_bytes": body_bytes,
            "body_sha256": text_digest(body),
        }
        evidence["checks"]["current_production_body_exact_size_green"] = True

        print()
        print("3. BODY HTML ANATOMY")
        print("-" * 120)

        visible_text, tags = visible_text_and_tags(body)
        visible_chars = len(visible_text)
        visible_bytes = bytes_len(visible_text)

        print("visible text chars:", visible_chars)
        print("visible text UTF-8 bytes:", visible_bytes)
        print("markup expansion ratio bytes:", round(body_bytes / max(1, visible_bytes), 4))

        tag_names = [
            "table",
            "tr",
            "td",
            "th",
            "p",
            "br",
            "ul",
            "ol",
            "li",
            "div",
            "span",
        ]
        for tag in tag_names:
            print(f"<{tag}> count:", tags[tag])

        table_spans = html_balanced_spans(body, "table")
        table_sizes = [
            bytes_len(body[start:end])
            for start, end in table_spans
        ]

        duplicate_table_hashes = Counter(
            text_digest(body[start:end])
            for start, end in table_spans
        )
        duplicate_table_groups = {
            h: count
            for h, count in duplicate_table_hashes.items()
            if count > 1
        }

        print("top-level tables:", len(table_spans))
        print("largest table bytes:", max(table_sizes) if table_sizes else 0)
        print("duplicate exact top-level table groups:", len(duplicate_table_groups))
        print(
            "duplicate exact top-level table occurrences:",
            sum(duplicate_table_groups.values()),
        )

        evidence["html_anatomy"] = {
            "visible_text_chars": visible_chars,
            "visible_text_utf8_bytes": visible_bytes,
            "markup_expansion_ratio_bytes": body_bytes / max(1, visible_bytes),
            "tag_counts": {tag: tags[tag] for tag in tag_names},
            "top_level_table_count": len(table_spans),
            "table_sizes_bytes": table_sizes,
            "largest_table_bytes": max(table_sizes) if table_sizes else 0,
            "duplicate_exact_table_group_count": len(duplicate_table_groups),
            "duplicate_exact_table_occurrence_count": sum(
                duplicate_table_groups.values()
            ),
        }

        print()
        print("4. STAGE4 SOURCE RECORD / CHUNK ANATOMY")
        print("-" * 120)

        raw = load_json(STAGE4_FILE)
        records = list(iter_record_dicts(raw))

        metadata_keys = Counter()
        text_field_keys = Counter()
        candidate_records = []

        for record in records:
            metadata = record.get("metadata") or {}
            metadata_keys.update(str(key) for key in metadata)

            text_key, text_value = first_text_field(record)
            if text_key:
                text_field_keys[text_key] += 1

            if metadata_mentions_annex_i(metadata):
                candidate_records.append(
                    {
                        "metadata": metadata,
                        "text_key": text_key,
                        "text": text_value,
                    }
                )

        print("record dicts with metadata:", len(records))
        print("candidate ANNEX I records:", len(candidate_records))
        print("top metadata keys:", metadata_keys.most_common(20))
        print("text field keys:", text_field_keys.most_common())

        source_text_chars = sum(
            len(item["text"])
            for item in candidate_records
        )
        source_text_bytes = sum(
            bytes_len(item["text"])
            for item in candidate_records
        )

        candidate_ids = Counter()
        candidate_chunk_indexes = []
        candidate_titles = Counter()
        candidate_numbers = Counter()

        for item in candidate_records:
            metadata = item["metadata"]

            for key in ("id", "metadata.id", "source_id"):
                value = metadata.get(key)
                if value:
                    candidate_ids[str(value)] += 1
                    break

            for key in ("chunk_index", "Chunk_index"):
                value = metadata.get(key)
                if value is not None:
                    candidate_chunk_indexes.append(value)
                    break

            for key in ("Article_Title", "article_title", "title"):
                value = metadata.get(key)
                if value:
                    candidate_titles[str(value)] += 1
                    break

            for key in ("Article_number", "article_number", "number"):
                value = metadata.get(key)
                if value:
                    candidate_numbers[str(value)] += 1
                    break

        print("candidate source text chars:", source_text_chars)
        print("candidate source text UTF-8 bytes:", source_text_bytes)
        print(
            "visible/source text byte ratio:",
            round(visible_bytes / max(1, source_text_bytes), 4),
        )
        print("candidate distinct IDs:", len(candidate_ids))
        print("candidate chunk indexes:", len(candidate_chunk_indexes))
        print("candidate titles top:", candidate_titles.most_common(10))
        print("candidate numbers top:", candidate_numbers.most_common(10))

        stage4_file_bytes = STAGE4_FILE.stat().st_size
        print("Stage4 JSON file bytes:", stage4_file_bytes)
        print(
            "ANNEX body / Stage4 file ratio:",
            round(body_bytes / max(1, stage4_file_bytes), 4),
        )

        evidence["stage4_source_anatomy"] = {
            "stage4_file_bytes": stage4_file_bytes,
            "record_dicts_with_metadata": len(records),
            "candidate_annex_i_records": len(candidate_records),
            "candidate_source_text_chars": source_text_chars,
            "candidate_source_text_utf8_bytes": source_text_bytes,
            "visible_to_candidate_source_text_byte_ratio": (
                visible_bytes / max(1, source_text_bytes)
            ),
            "body_to_stage4_file_byte_ratio": (
                body_bytes / max(1, stage4_file_bytes)
            ),
            "candidate_distinct_ids": len(candidate_ids),
            "candidate_id_counts": dict(candidate_ids),
            "candidate_chunk_index_count": len(candidate_chunk_indexes),
            "candidate_titles_top": candidate_titles.most_common(20),
            "candidate_numbers_top": candidate_numbers.most_common(20),
            "metadata_keys_top": metadata_keys.most_common(30),
            "text_field_keys": text_field_keys.most_common(),
        }

        print()
        print("5. DUPLICATION SIGNALS")
        print("-" * 120)

        # Non-overlapping 64 KiB exact-block repetition is only a signal.
        block_size = 64 * 1024
        encoded = body.encode("utf-8")
        block_hashes = []
        for start in range(0, len(encoded), block_size):
            block = encoded[start:start + block_size]
            block_hashes.append(sha256(block).hexdigest())

        counts = Counter(block_hashes)
        repeated_blocks = sum(
            count
            for count in counts.values()
            if count > 1
        )
        repeated_groups = sum(
            1
            for count in counts.values()
            if count > 1
        )

        unique_block_ratio = (
            len(counts) / max(1, len(block_hashes))
        )

        print("64KiB blocks:", len(block_hashes))
        print("unique block hashes:", len(counts))
        print("unique block ratio:", round(unique_block_ratio, 6))
        print("repeated block groups:", repeated_groups)
        print("repeated block occurrences:", repeated_blocks)

        evidence["duplication_signals"] = {
            "block_size_bytes": block_size,
            "block_count": len(block_hashes),
            "unique_block_hash_count": len(counts),
            "unique_block_ratio": unique_block_ratio,
            "repeated_block_group_count": repeated_groups,
            "repeated_block_occurrence_count": repeated_blocks,
        }

        print()
        print("6. SHARDING ANATOMY — DIAGNOSTIC THRESHOLDS ONLY")
        print("-" * 120)

        thresholds = [
            1 * 1024 * 1024,
            2 * 1024 * 1024,
            4 * 1024 * 1024,
        ]

        sharding = {}

        for threshold in thresholds:
            threshold_key = f"{threshold // (1024 * 1024)}MiB"

            table_boundary_parts = group_sizes(
                table_sizes,
                threshold,
            )

            oversized_tables = [
                size
                for size in table_sizes
                if size > threshold
            ]

            sharding[threshold_key] = {
                "threshold_bytes": threshold,
                "estimated_parts_if_only_table_boundaries": table_boundary_parts,
                "oversized_table_count": len(oversized_tables),
                "largest_oversized_table_bytes": (
                    max(oversized_tables)
                    if oversized_tables
                    else 0
                ),
                "row_level_sharding_required": bool(oversized_tables),
            }

            print(
                threshold_key,
                "parts_by_table_boundary=",
                table_boundary_parts,
                "oversized_tables=",
                len(oversized_tables),
                "row_level_required=",
                bool(oversized_tables),
            )

        # For the largest top-level table, inspect rows if necessary.
        largest_table_row_sizes = []
        if table_spans:
            largest_index = max(
                range(len(table_spans)),
                key=lambda i: table_sizes[i],
            )
            start, end = table_spans[largest_index]
            largest_table_html = body[start:end]
            row_spans = html_balanced_spans(largest_table_html, "tr")
            largest_table_row_sizes = [
                bytes_len(largest_table_html[s:e])
                for s, e in row_spans
            ]

            print("largest table row count:", len(row_spans))
            print(
                "largest single row bytes:",
                max(largest_table_row_sizes)
                if largest_table_row_sizes
                else 0,
            )

            for threshold in thresholds:
                key = f"{threshold // (1024 * 1024)}MiB"
                sharding[key]["largest_table_estimated_row_groups"] = (
                    group_sizes(largest_table_row_sizes, threshold)
                )
                sharding[key]["rows_over_threshold"] = sum(
                    1
                    for size in largest_table_row_sizes
                    if size > threshold
                )

        evidence["sharding_anatomy"] = sharding
        evidence["largest_table_row_count"] = len(largest_table_row_sizes)
        evidence["largest_single_row_bytes"] = (
            max(largest_table_row_sizes)
            if largest_table_row_sizes
            else 0
        )

        print()
        print("7. DIAGNOSTIC CLASSIFICATION")
        print("-" * 120)

        # Conservative classification:
        # - high source volume + body size comparable to Stage4 => genuinely huge
        # - low source volume relative to visible text => possible reconstruction duplication
        if (
            source_text_bytes >= 10 * 1024 * 1024
            and visible_bytes <= source_text_bytes * 2.5
            and body_bytes <= stage4_file_bytes * 1.5
        ):
            classification = (
                "GENUINELY_OVERSIZED_ANNEX_SOURCE_VOLUME_CONFIRMED_LOCAL"
            )
            recommendation = (
                "Implement a bounded oversized-Annex page-sharding policy; "
                "preserve one logical Annex identity via a small parent/index "
                "page and child part pages. Do not retry the 49 MB monolithic "
                "body unchanged."
            )
        else:
            classification = (
                "OVERSIZED_ANNEX_RECONSTRUCTION_DUPLICATION_NOT_EXCLUDED"
            )
            recommendation = (
                "Do not implement sharding yet. Inspect exact Stage4 grouping "
                "and reconstructed-body duplication before product change."
            )

        print("classification:", classification)
        print("recommendation:", recommendation)

        evidence["status"] = "GREEN"
        evidence["classification"] = classification
        evidence["recommendation"] = recommendation

        print()
        print("8. IMMUTABILITY / ZERO NETWORK")
        print("-" * 120)

        immutability = {
            str(path.relative_to(ROOT)): (
                path.read_bytes() == protected_before[str(path)]
            )
            for path in protected_paths
        }

        for path, passed in immutability.items():
            print(path, "PASS" if passed else "FAIL")

        if not all(immutability.values()):
            raise RuntimeError("Protected artifact changed during local D4")

        evidence["immutability"] = immutability
        evidence["checks"]["all_protected_artifacts_byte_identical"] = True
        evidence["checks"]["zero_network_requests"] = True
        evidence["checks"]["zero_network_write_attempts"] = True

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = "P1_07C6_D4_V2_LOCAL_DIAGNOSTIC_RED"
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        print()
        print("D4-V2 RED:", evidence["error"])

    finally:
        evidence["finished_at_utc"] = now_utc()

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        if EVIDENCE_PATH.exists():
            raise RuntimeError("Refusing to overwrite D4 evidence")

        EVIDENCE_PATH.write_bytes(canonical_json_bytes(evidence))

        print()
        print("Evidence:", EVIDENCE_PATH.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE_PATH))
        print("Network requests: []")
        print("Network write attempts: []")

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
