"""
P1-07C6-D6 — CLEAN PRODUCT RED FOR GENERIC OVERSIZED-ANNEX SHARDING

Purpose
-------
Freeze the product gap proven by D4-V2/D5 and define the exact target contract
for a generic, deterministic, restart-safe oversized Annex sharding policy.

LOCAL ONLY:
- zero HTTP;
- zero Confluence writes;
- zero production writes;
- zero C6 checkpoint writes.

Frozen facts
------------
Current sealed full-corpus plan:
    256 documents
    5910 operations

D5 proves exactly 8 current page bodies > 4 MiB, all oversized Annex I pages:
    32018R0688  49,006,045 bytes
    32019R0439  ~41 MiB
    32024R0348  ~22.8 MiB
    32022R0951  ~22.1 MiB
    32021R2017  ~22.1 MiB
    32023R0313  ~22.1 MiB
    32021R1971  ~21.5 MiB
    32017R1486  ~8.2 MiB

Target product contract
-----------------------
1. Application-side threshold = 4 MiB UTF-8 per generated child body.
   This is an EKB engineering threshold, NOT an asserted Atlassian limit.

2. Normal page behavior remains byte-identical for every current page whose
   body is <= 4 MiB.

3. Only a logical page whose content_type is Annex and whose current generated
   body is > 4 MiB is sharded.

4. The existing logical Annex page remains the legal-identity parent:
       <Annex title> — <reg_id>
   It becomes a small metadata/index page and does NOT carry the 8-49 MiB body.

5. Ordered child pages are created below that parent:
       <Annex title> — Part 001 — <reg_id>
       <Annex title> — Part 002 — <reg_id>
       ...
   Child page titles are deterministic and <= 255 chars.

6. Sharding boundaries occur only between current generated chunk paragraphs.
   No chunk/paragraph is split.

7. Each child body is <= 4 MiB UTF-8.

8. Concatenating child paragraph bodies in part order exactly reproduces the
   original monolithic legal-text paragraph stream byte-for-byte.

9. Shard part count and titles are deterministic across reruns.

10. The current production is expected to FAIL this target contract cleanly:
    it still emits each oversized Annex as one monolithic page and emits zero
    derived Part children.

The output evidence contains the exact target part counts/titles/body hashes
needed for the guarded product patch and C6 continuation manifest extension.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import importlib
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
STAGE4_ROOT = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "stage4_worktree"
)
STAGE4_SUMS = (
    ROOT / "tests_manual" / "test_p1_07c1c" / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

C5_V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_preflight_v2.json"
)
C5_V2_MANIFEST = (
    ROOT / "tests_manual" / "test_p1_07c5_v2" / "full_rollout_manifest_v2.jsonl"
)

C6_PROGRESS = ROOT / "tests_manual" / "test_p1_07c6" / "progress.json"
C6_JOURNAL = ROOT / "tests_manual" / "test_p1_07c6" / "mutation_journal.jsonl"

D4_V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d4_v2"
    / "local_oversized_annex_i_anatomy.json"
)
D5_HARNESS = (
    ROOT / "tests_manual"
    / "test_p1_07c6_d5_full_corpus_confluence_body_size_audit.py"
)
D5_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d5"
    / "full_corpus_confluence_body_size_audit.json"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c6_d6"
EVIDENCE_PATH = OUTPUT_DIR / "clean_product_red_oversized_annex_sharding.json"
TARGET_MANIFEST_PATH = OUTPUT_DIR / "target_oversized_annex_shards.jsonl"

EXPECTED = {
    PRODUCTION:
        "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    STAGE4_SUMS:
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    C5_V2_EVIDENCE:
        "95257d5424f3f08cee31437baa2ad4fde200b1101bdf6ac1a70f3af071eb1d30",
    C5_V2_MANIFEST:
        "353b08025d558c3dad270e0e221175bdd08bca421da0fbfaa155c04c2e1a2fd1",
    C6_PROGRESS:
        "35bb6304f3addc20d843ef0215e33b121155a75acafd0443a1cbb3e2f7bcef6e",
    C6_JOURNAL:
        "e8dcff49f0f23eb69e1e3b513387dc7609c05ef93621dc1a5d482c8c0a5e38e9",
    D4_V2_EVIDENCE:
        "e1182c0fc96de6da9ab563e13332d78bb0daf0edbc1c9e8d699d2b8d3688873e",
    D5_HARNESS:
        "cfa4b74b4af19e32db7242fc6be51cc5697c25bda0b939b691ff60e380d451a8",
    D5_EVIDENCE:
        "7ee47902bf6462251eee9973b167e4e10215491182e91c55f6eb1ac7e6710990",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_CURRENT_OPERATIONS = 5910
EXPECTED_OVERSIZED = 8
THRESHOLD_BYTES = 4 * 1024 * 1024

EXPECTED_OVERSIZED_IDENTITIES = {
    ("32018R0688", "ANNEX I — 32018R0688"),
    ("32019R0439", "ANNEX I — 32019R0439"),
    (
        "32024R0348",
        "ANNEX I Definition of Supervisory Benchmarking portfolios for IRB and IFRS9 benchmarking — 32024R0348",
    ),
    ("32022R0951", "ANNEX I — 32022R0951"),
    ("32021R2017", "ANNEX I — 32021R2017"),
    (
        "32023R0313",
        "ANNEX I Definition of Supervisory Benchmarking portfolios — 32023R0313",
    ),
    ("32021R1971", "ANNEX I — 32021R1971"),
    ("32017R1486", "ANNEX I — 32017R1486"),
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def body_bytes(value: str) -> int:
    return len(value.encode("utf-8"))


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


def write_jsonl_once(path: Path, rows: list[dict[str, Any]]) -> None:
    if path.exists():
        raise RuntimeError("Refusing to overwrite: " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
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


class RecordingCP:
    def __init__(self, reg_id: str, sink: list[dict[str, Any]]):
        self.reg_id = reg_id
        self.sink = sink
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        page_id = f"D6:{self.reg_id}:{self.counter}"
        self.sink.append(
            {
                "reg_id": self.reg_id,
                "call_index": self.counter,
                "operation_key": str(operation_key),
                "title": str(title),
                "body": str(body),
                "body_utf8_bytes": body_bytes(str(body)),
                "parent_id": str(parent_id),
                "page_id": page_id,
            }
        )
        return (page_id, "created")


class Bypass:
    def create_or_update_page(self, *args, **kwargs):
        raise AssertionError("publish_regulation bypassed D6 RecordingCP")


def top_level_paragraph_spans(body: str) -> list[tuple[int, int]]:
    """
    _build_article_body currently emits:
        metadata table
        <p>chunk 1</p>
        <p>chunk 2</p>
        ...

    Legal chunk text is HTML-escaped before wrapping, so nested literal <p>
    from the source is escaped and cannot create a real nested paragraph tag.

    Return spans of every generated top-level <p>...</p> fragment.
    """
    pattern = re.compile(r"<p>.*?</p>", re.DOTALL | re.IGNORECASE)
    return [(m.start(), m.end()) for m in pattern.finditer(body)]


def extract_metadata_prefix_and_paragraphs(body: str) -> tuple[str, list[str]]:
    spans = top_level_paragraph_spans(body)
    if not spans:
        raise RuntimeError("Oversized Annex body contains no generated <p> chunks")

    prefix = body[:spans[0][0]]
    paragraphs = [body[start:end] for start, end in spans]

    # Current builder separates parts with '\n'. We deliberately model the
    # legal paragraph stream without the metadata prefix.
    reconstructed = prefix + "\n".join(paragraphs)

    # Body may have a trailing newline difference only if builder changes.
    if reconstructed != body:
        raise RuntimeError(
            "Current oversized body is not exact metadata-prefix + newline-joined paragraphs"
        )

    return prefix, paragraphs


def split_paragraphs(
    paragraphs: list[str],
    threshold_bytes: int,
) -> list[list[str]]:
    """
    Greedy deterministic split preserving paragraph order.
    Each child body is '\n'.join(group).
    No paragraph is split.
    """
    groups: list[list[str]] = []
    current: list[str] = []

    for paragraph in paragraphs:
        if body_bytes(paragraph) > threshold_bytes:
            raise RuntimeError(
                "Single generated paragraph exceeds sharding threshold; "
                "chunk-level sharding contract would be insufficient"
            )

        candidate = paragraph if not current else "\n".join(current + [paragraph])

        if current and body_bytes(candidate) > threshold_bytes:
            groups.append(current)
            current = [paragraph]
        else:
            current.append(paragraph)

    if current:
        groups.append(current)

    if not groups:
        raise RuntimeError("Sharding produced zero groups")

    return groups


def base_title_without_reg_suffix(visible_title: str, reg_id: str) -> str:
    suffix = " — " + reg_id
    if not visible_title.endswith(suffix):
        raise RuntimeError(
            f"Visible title does not end in expected reg suffix: {visible_title!r}"
        )
    return visible_title[:-len(suffix)]


def shard_visible_title(
    *,
    parent_visible_title: str,
    reg_id: str,
    part_index: int,
) -> str:
    base = base_title_without_reg_suffix(parent_visible_title, reg_id)
    suffix = f" — Part {part_index:03d} — {reg_id}"
    title = base + suffix

    if len(title) <= 255:
        return title

    room = 255 - len(suffix) - 1
    if room < 1:
        raise RuntimeError("Shard suffix itself leaves no title room")

    return base[:room].rstrip() + "…" + suffix


def target_parent_body(
    *,
    metadata_prefix: str,
    part_titles: list[str],
) -> str:
    """
    Keep the exact existing metadata table/prefix, then add a small,
    deterministic index. We deliberately do not invent Confluence links here;
    child titles are enough for deterministic identity and can later be
    independently resolved by C7.
    """
    lines = [
        metadata_prefix.rstrip("\n"),
        "<p><strong>Oversized Annex publication</strong></p>",
        (
            "<p>The legal text of this Annex is preserved in "
            f"{len(part_titles)} ordered child pages.</p>"
        ),
        "<ol>",
    ]

    for title in part_titles:
        lines.append(f"<li>{title}</li>")

    lines.append("</ol>")
    return "\n".join(lines)


def main() -> int:
    print("=" * 120)
    print("P1-07C6-D6 — CLEAN PRODUCT RED FOR GENERIC OVERSIZED-ANNEX SHARDING")
    print("=" * 120)

    if OUTPUT_DIR.exists():
        raise RuntimeError("D6 output directory already exists; refusing rerun")

    protected_before = {
        str(path): path.read_bytes()
        for path in EXPECTED
    }

    evidence = {
        "phase": "P1-07C6-D6",
        "status": "RUNNING",
        "classification": None,
        "started_at_utc": now_utc(),
        "network_requests": [],
        "network_write_attempts": [],
        "production_code_modified": False,
        "checkpoint_modified": False,
        "error": None,
    }

    try:
        print()
        print("1. FROZEN CHAIN / D5 GATE")
        print("-" * 120)

        for path, expected_sha in EXPECTED.items():
            actual = digest(path)
            passed = actual == expected_sha
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")
            if not passed:
                raise RuntimeError(
                    "Frozen hash mismatch: "
                    + str(path.relative_to(ROOT))
                    + " actual="
                    + actual
                )

        d5 = load_json(D5_EVIDENCE)
        d5_gate = (
            d5.get("status") == "GREEN"
            and d5.get("classification")
            == "MULTIPLE_OVERSIZED_PAGES_REQUIRE_GENERIC_POLICY_AUDIT"
            and d5.get("document_count") == EXPECTED_DOCUMENTS
            and d5.get("operation_count") == EXPECTED_CURRENT_OPERATIONS
            and (d5.get("threshold_counts") or {}).get("4MiB")
            == EXPECTED_OVERSIZED
        )
        print("D5 semantic gate:", "PASS" if d5_gate else "FAIL")
        if not d5_gate:
            raise RuntimeError("D5 semantic gate failed")

        print()
        print("2. RECONSTRUCT CURRENT FULL-CORPUS PRODUCT")
        print("-" * 120)

        module = importlib.import_module("modules.confluencer")
        stage4_files = sorted(STAGE4_ROOT.glob("*/json/*_chunked.json"))

        if len(stage4_files) != EXPECTED_DOCUMENTS:
            raise RuntimeError(
                f"Expected {EXPECTED_DOCUMENTS} Stage4 docs, got {len(stage4_files)}"
            )

        current_rows: list[dict[str, Any]] = []

        for index, path in enumerate(stage4_files, start=1):
            reg_id = path.parents[1].name
            cp = RecordingCP(reg_id, current_rows)

            module.publish_regulation(
                reg_id=reg_id,
                json_chunked_path=path,
                client=Bypass(),
                root_page_id="65825",
                control_plane=cp,
            )

            if index % 50 == 0 or index == len(stage4_files):
                print(
                    f"planned {index}/{len(stage4_files)}; "
                    f"operations={len(current_rows)}"
                )

        if len(current_rows) != EXPECTED_CURRENT_OPERATIONS:
            raise RuntimeError(
                "Current operation count changed: " + str(len(current_rows))
            )

        oversized = [
            row
            for row in current_rows
            if row["body_utf8_bytes"] > THRESHOLD_BYTES
        ]

        oversized_identities = {
            (row["reg_id"], row["title"])
            for row in oversized
        }

        print("current operations:", len(current_rows))
        print("current >4MiB:", len(oversized))
        print(
            "exact eight identities:",
            "PASS"
            if oversized_identities == EXPECTED_OVERSIZED_IDENTITIES
            else "FAIL",
        )

        if len(oversized) != EXPECTED_OVERSIZED:
            raise RuntimeError(
                f"Expected exactly 8 >4MiB rows, got {len(oversized)}"
            )

        if oversized_identities != EXPECTED_OVERSIZED_IDENTITIES:
            raise RuntimeError(
                "Oversized identity set differs from D5 frozen set"
            )

        print()
        print("3. INDEPENDENT TARGET SHARD PLAN")
        print("-" * 120)

        target_rows = []
        total_parts = 0

        for row in sorted(
            oversized,
            key=lambda item: (item["reg_id"], item["title"]),
        ):
            prefix, paragraphs = extract_metadata_prefix_and_paragraphs(
                row["body"]
            )
            groups = split_paragraphs(
                paragraphs,
                THRESHOLD_BYTES,
            )

            part_titles = [
                shard_visible_title(
                    parent_visible_title=row["title"],
                    reg_id=row["reg_id"],
                    part_index=index,
                )
                for index in range(1, len(groups) + 1)
            ]

            if len(part_titles) != len(set(part_titles)):
                raise RuntimeError("Duplicate shard title within one Annex")

            child_rows = []

            for index, (group, title) in enumerate(
                zip(groups, part_titles),
                start=1,
            ):
                child_body = "\n".join(group)
                size = body_bytes(child_body)

                if size > THRESHOLD_BYTES:
                    raise RuntimeError(
                        f"Shard part {index} exceeds 4 MiB: {size}"
                    )

                child_rows.append(
                    {
                        "schema_version": 1,
                        "reg_id": row["reg_id"],
                        "parent_visible_title": row["title"],
                        "part_index": index,
                        "part_count": len(groups),
                        "visible_title": title,
                        "title_length": len(title),
                        "body_utf8_bytes": size,
                        "body_sha256": text_digest(child_body),
                        "paragraph_count": len(group),
                    }
                )

            reconstructed_paragraph_stream = "\n".join(
                "\n".join(group)
                for group in groups
            )
            original_paragraph_stream = "\n".join(paragraphs)

            if reconstructed_paragraph_stream != original_paragraph_stream:
                raise RuntimeError(
                    "Target shard children do not reconstruct exact legal paragraph stream"
                )

            parent_body = target_parent_body(
                metadata_prefix=prefix,
                part_titles=part_titles,
            )

            if body_bytes(parent_body) > THRESHOLD_BYTES:
                raise RuntimeError("Target parent/index body unexpectedly >4 MiB")

            total_parts += len(groups)

            target_row = {
                "reg_id": row["reg_id"],
                "parent_visible_title": row["title"],
                "current_body_utf8_bytes": row["body_utf8_bytes"],
                "current_body_sha256": text_digest(row["body"]),
                "metadata_prefix_utf8_bytes": body_bytes(prefix),
                "paragraph_count": len(paragraphs),
                "part_count": len(groups),
                "target_parent_body_utf8_bytes": body_bytes(parent_body),
                "target_parent_body_sha256": text_digest(parent_body),
                "max_child_body_utf8_bytes": max(
                    item["body_utf8_bytes"]
                    for item in child_rows
                ),
                "min_child_body_utf8_bytes": min(
                    item["body_utf8_bytes"]
                    for item in child_rows
                ),
                "paragraph_stream_sha256": text_digest(
                    original_paragraph_stream
                ),
                "children": child_rows,
            }
            target_rows.append(target_row)

            print(
                row["reg_id"],
                repr(row["title"]),
                f"{row['body_utf8_bytes'] / (1024*1024):.3f} MiB",
                "=> parts",
                len(groups),
                "max_part",
                f"{target_row['max_child_body_utf8_bytes'] / (1024*1024):.3f} MiB",
            )

        all_child_titles = [
            child["visible_title"]
            for row in target_rows
            for child in row["children"]
        ]

        if len(all_child_titles) != len(set(all_child_titles)):
            raise RuntimeError("Global shard child-title collision detected")

        if any(len(title) > 255 for title in all_child_titles):
            raise RuntimeError("A shard child title exceeds 255 chars")

        target_total_operations = (
            EXPECTED_CURRENT_OPERATIONS
            + total_parts
        )

        print("total shard parent pages:", len(target_rows))
        print("total derived child pages:", total_parts)
        print("target full operation count:", target_total_operations)

        print()
        print("4. CURRENT PRODUCT VS TARGET CONTRACT — CLEAN RED")
        print("-" * 120)

        current_part_children = [
            row
            for row in current_rows
            if " — Part " in row["title"]
        ]

        checks = {
            "support_frozen_current_5910":
                len(current_rows) == EXPECTED_CURRENT_OPERATIONS,
            "support_exact_8_oversized":
                len(oversized) == EXPECTED_OVERSIZED,
            "target_plan_exact_8_parent_identities":
                len(target_rows) == EXPECTED_OVERSIZED,
            "target_all_children_lte_4mib":
                all(
                    child["body_utf8_bytes"] <= THRESHOLD_BYTES
                    for target in target_rows
                    for child in target["children"]
                ),
            "target_no_paragraph_split":
                all(
                    child["paragraph_count"] >= 1
                    for target in target_rows
                    for child in target["children"]
                ),
            "target_titles_unique":
                len(all_child_titles) == len(set(all_child_titles)),
            "target_titles_lte_255":
                all(len(title) <= 255 for title in all_child_titles),
            "current_product_emits_zero_shard_children":
                len(current_part_children) == 0,
            "current_product_still_emits_8_monoliths":
                len(oversized) == 8,
            "current_product_meets_sharding_contract":
                False,
        }

        for name, value in checks.items():
            print(name + ":", "PASS" if value else "FAIL")

        # Clean PRODUCT RED requires all support/target-oracle checks true,
        # while the current product contract itself is false.
        support_keys = [
            key
            for key in checks
            if key != "current_product_meets_sharding_contract"
        ]

        clean_red = (
            all(checks[key] for key in support_keys)
            and checks["current_product_meets_sharding_contract"] is False
            and len(current_part_children) == 0
        )

        if not clean_red:
            raise RuntimeError("Could not establish clean oversized-Annex PRODUCT RED")

        write_jsonl_once(
            TARGET_MANIFEST_PATH,
            [
                {
                    key: value
                    for key, value in target.items()
                    if key != "children"
                }
                | {
                    "children": target["children"],
                }
                for target in target_rows
            ],
        )

        evidence.update(
            {
                "status": "RED",
                "classification":
                    "CLEAN_PRODUCT_OVERSIZED_ANNEX_SHARDING_RED",
                "checks": checks,
                "threshold_bytes": THRESHOLD_BYTES,
                "threshold_mib": 4,
                "current_operation_count": len(current_rows),
                "current_oversized_count": len(oversized),
                "target_sharded_parent_count": len(target_rows),
                "target_derived_child_count": total_parts,
                "target_full_operation_count": target_total_operations,
                "target_rows": target_rows,
                "target_manifest_path":
                    TARGET_MANIFEST_PATH.relative_to(ROOT).as_posix(),
            }
        )

        print()
        print("classification: CLEAN_PRODUCT_OVERSIZED_ANNEX_SHARDING_RED")
        print("This RED is the intended result. Preserve it immutable.")
        print("Production patch is now authorized; behavioral GREEN must be distinct.")

        print()
        print("5. IMMUTABILITY / ZERO NETWORK")
        print("-" * 120)

        immutability = {}
        for path in EXPECTED:
            passed = path.read_bytes() == protected_before[str(path)]
            immutability[str(path.relative_to(ROOT))] = passed
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")

        if not all(immutability.values()):
            raise RuntimeError("Protected artifact changed during D6")

        evidence["immutability"] = immutability

    except Exception as exc:
        if evidence.get("classification") != "CLEAN_PRODUCT_OVERSIZED_ANNEX_SHARDING_RED":
            evidence["status"] = "HARNESS_RED"
            evidence["classification"] = "P1_07C6_D6_HARNESS_RED"
            evidence["error"] = f"{type(exc).__name__}: {exc}"
            print()
            print("D6 HARNESS RED:", evidence["error"])

    finally:
        evidence["finished_at_utc"] = now_utc()
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        if EVIDENCE_PATH.exists():
            raise RuntimeError("Refusing to overwrite D6 evidence")

        EVIDENCE_PATH.write_bytes(canonical_json_bytes(evidence))

        print()
        print("Evidence:", EVIDENCE_PATH.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE_PATH))
        if TARGET_MANIFEST_PATH.exists():
            print(
                "Target shard manifest:",
                TARGET_MANIFEST_PATH.relative_to(ROOT),
            )
            print(
                "Target shard manifest SHA256:",
                digest(TARGET_MANIFEST_PATH),
            )
        print("Network requests: []")
        print("Network write attempts: []")

    # Intentional PRODUCT RED returns 1, harness red returns 2.
    if evidence["classification"] == "CLEAN_PRODUCT_OVERSIZED_ANNEX_SHARDING_RED":
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
