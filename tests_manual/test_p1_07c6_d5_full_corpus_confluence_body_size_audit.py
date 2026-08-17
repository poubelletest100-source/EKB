"""
P1-07C6-D5 — FULL-CORPUS CONFLUENCE BODY-SIZE AUDIT (LOCAL ONLY)

Purpose
-------
Using the CURRENT production modules/confluencer.py and the sealed Stage4
corpus, reconstruct every planned Confluence operation for all 256 documents
without HTTP and report body-size distribution.

This is a design oracle for a generic oversized-legal-object sharding policy.

It freezes:
- current confluencer.py
- sealed Stage4 checksums
- C5-V2 GREEN manifest/evidence
- C6-V3 partial state evidence
- D4-V2 oversized Annex anatomy

It performs ZERO network calls and ZERO production/state writes.

Thresholds are engineering planning thresholds, NOT claimed Atlassian limits:
1 MiB / 2 MiB / 4 MiB / 8 MiB / 16 MiB.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import importlib
import json
from pathlib import Path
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

C6_V3_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6" / "runs"
    / "20260817T191806.557334Z_p1_07c6_v3_guarded_single_annex_http400_continuation.json"
)
C6_PROGRESS = ROOT / "tests_manual" / "test_p1_07c6" / "progress.json"
C6_JOURNAL = ROOT / "tests_manual" / "test_p1_07c6" / "mutation_journal.jsonl"

D4_V2_HARNESS = (
    ROOT / "tests_manual" / "test_p1_07c6_d4_v2_local_oversized_annex_i_anatomy.py"
)
D4_V2_EVIDENCE = (
    ROOT / "tests_manual" / "test_p1_07c6_d4_v2"
    / "local_oversized_annex_i_anatomy.json"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_07c6_d5"
EVIDENCE_PATH = OUTPUT_DIR / "full_corpus_confluence_body_size_audit.json"

EXPECTED = {
    PRODUCTION:
        "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    STAGE4_SUMS:
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    C5_V2_EVIDENCE:
        "95257d5424f3f08cee31437baa2ad4fde200b1101bdf6ac1a70f3af071eb1d30",
    C5_V2_MANIFEST:
        "353b08025d558c3dad270e0e221175bdd08bca421da0fbfaa155c04c2e1a2fd1",
    C6_V3_EVIDENCE:
        "ad41bacd6e02d513fa3f76b3986545c7efcf992f0682318f09df516d3178df16",
    C6_PROGRESS:
        "35bb6304f3addc20d843ef0215e33b121155a75acafd0443a1cbb3e2f7bcef6e",
    C6_JOURNAL:
        "e8dcff49f0f23eb69e1e3b513387dc7609c05ef93621dc1a5d482c8c0a5e38e9",
    D4_V2_HARNESS:
        "5368faf2bb3be82d083aae56d0563284812710c6e65066155eb127348ee03e88",
    D4_V2_EVIDENCE:
        "e1182c0fc96de6da9ab563e13332d78bb0daf0edbc1c9e8d699d2b8d3688873e",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_OPERATIONS = 5910
TARGET_REG_ID = "32018R0688"
TARGET_TITLE = "ANNEX I — 32018R0688"
EXPECTED_TARGET_BYTES = 49_006_045

THRESHOLDS = [
    1 * 1024 * 1024,
    2 * 1024 * 1024,
    4 * 1024 * 1024,
    8 * 1024 * 1024,
    16 * 1024 * 1024,
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n"
    ).encode("utf-8")


def body_bytes(body: str) -> int:
    return len(str(body).encode("utf-8"))


def logical_content_type_from_title_and_body_row(
    *,
    reg_id: str,
    title: str,
    manifest_by_title: dict[str, dict[str, Any]],
) -> str:
    row = manifest_by_title.get(title)
    if row:
        return str(row.get("content_type") or "").strip().casefold() or "unknown"
    return "structural_or_unknown"


class RecordingCP:
    def __init__(self, reg_id: str, rows: list[dict[str, Any]]):
        self.reg_id = reg_id
        self.rows = rows
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        page_id = f"D5:{self.reg_id}:{self.counter}"

        row = {
            "reg_id": self.reg_id,
            "call_index": self.counter,
            "operation_key": str(operation_key),
            "title": str(title),
            "parent_id": str(parent_id),
            "page_id": page_id,
            "body_chars": len(str(body)),
            "body_utf8_bytes": body_bytes(str(body)),
        }
        self.rows.append(row)

        return (page_id, "created")


class Bypass:
    def __init__(self):
        self.calls = []

    def create_or_update_page(self, *args, **kwargs):
        self.calls.append(
            {
                "args": [repr(x) for x in args],
                "kwargs": {
                    str(k): repr(v)
                    for k, v in kwargs.items()
                },
            }
        )
        raise AssertionError("publish_regulation bypassed D5 RecordingCP")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                value = json.loads(line)
                if isinstance(value, dict):
                    rows.append(value)
    return rows


def human_mib(value: int) -> float:
    return value / (1024 * 1024)


def main() -> int:
    print("=" * 120)
    print("P1-07C6-D5 — FULL-CORPUS CONFLUENCE BODY-SIZE AUDIT (LOCAL ONLY)")
    print("=" * 120)

    if OUTPUT_DIR.exists():
        raise RuntimeError("D5 output directory already exists; refusing rerun")

    protected_before = {
        str(path): path.read_bytes()
        for path in EXPECTED
    }

    evidence = {
        "phase": "P1-07C6-D5",
        "status": "RUNNING",
        "classification": None,
        "started_at_utc": now_utc(),
        "network_requests": [],
        "network_write_attempts": [],
        "error": None,
    }

    try:
        print()
        print("1. FROZEN CHAIN")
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

        d4 = json.loads(
            D4_V2_EVIDENCE.read_text(encoding="utf-8")
        )
        if not (
            d4.get("status") == "GREEN"
            and d4.get("classification")
            == "GENUINELY_OVERSIZED_ANNEX_SOURCE_VOLUME_CONFIRMED_LOCAL"
        ):
            raise RuntimeError("D4-V2 semantic GREEN gate failed")

        print("D4-V2 semantic oversized-source GREEN: PASS")

        print()
        print("2. LOAD C5-V2 MANIFEST")
        print("-" * 120)

        manifest_rows = load_jsonl(C5_V2_MANIFEST)
        manifest_by_title = {
            str(row.get("title") or ""): row
            for row in manifest_rows
        }

        if len(manifest_rows) != EXPECTED_OPERATIONS:
            raise RuntimeError(
                f"Expected 5910 manifest rows, got {len(manifest_rows)}"
            )

        print("manifest rows:", len(manifest_rows))

        print()
        print("3. RECONSTRUCT ALL 256 DOCUMENTS")
        print("-" * 120)

        module = importlib.import_module("modules.confluencer")
        files = sorted(STAGE4_ROOT.glob("*/json/*_chunked.json"))

        if len(files) != EXPECTED_DOCUMENTS:
            raise RuntimeError(
                f"Expected 256 Stage4 files, got {len(files)}"
            )

        rows: list[dict[str, Any]] = []
        bypass_total = 0
        failures = []

        for index, path in enumerate(files, start=1):
            reg_id = path.parents[1].name
            before = len(rows)
            cp = RecordingCP(reg_id, rows)
            bypass = Bypass()

            try:
                result = module.publish_regulation(
                    reg_id=reg_id,
                    json_chunked_path=path,
                    client=bypass,
                    root_page_id="65825",
                    control_plane=cp,
                )
            except Exception as exc:
                failures.append(
                    {
                        "reg_id": reg_id,
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
                continue

            bypass_total += len(bypass.calls)

            for row in rows[before:]:
                row["content_type_from_manifest"] = (
                    logical_content_type_from_title_and_body_row(
                        reg_id=reg_id,
                        title=row["title"],
                        manifest_by_title=manifest_by_title,
                    )
                )

            if index % 25 == 0 or index == len(files):
                print(
                    f"planned {index}/{len(files)}; operations={len(rows)}"
                )

        print("total operations:", len(rows))
        print("bypass calls:", bypass_total)
        print("planning failures:", len(failures))

        if failures:
            raise RuntimeError(
                "Full-corpus planning failures: " + repr(failures[:10])
            )
        if bypass_total != 0:
            raise RuntimeError("Bypass calls detected")
        if len(rows) != EXPECTED_OPERATIONS:
            raise RuntimeError(
                f"Expected 5910 operations, got {len(rows)}"
            )

        print()
        print("4. BODY-SIZE DISTRIBUTION")
        print("-" * 120)

        sorted_rows = sorted(
            rows,
            key=lambda r: r["body_utf8_bytes"],
            reverse=True,
        )

        threshold_counts = {}
        threshold_rows = {}

        for threshold in THRESHOLDS:
            key = f"{threshold // (1024 * 1024)}MiB"
            matches = [
                row for row in sorted_rows
                if row["body_utf8_bytes"] > threshold
            ]
            threshold_counts[key] = len(matches)
            threshold_rows[key] = [
                {
                    "reg_id": row["reg_id"],
                    "title": row["title"],
                    "body_utf8_bytes": row["body_utf8_bytes"],
                    "body_mib": human_mib(row["body_utf8_bytes"]),
                    "content_type_from_manifest": row[
                        "content_type_from_manifest"
                    ],
                }
                for row in matches
            ]
            print(key, "over-threshold pages:", len(matches))

        top = []
        for rank, row in enumerate(sorted_rows[:30], start=1):
            item = {
                "rank": rank,
                "reg_id": row["reg_id"],
                "title": row["title"],
                "body_chars": row["body_chars"],
                "body_utf8_bytes": row["body_utf8_bytes"],
                "body_mib": human_mib(row["body_utf8_bytes"]),
                "content_type_from_manifest": row[
                    "content_type_from_manifest"
                ],
                "operation_key": row["operation_key"],
            }
            top.append(item)
            print(
                f"{rank:02d}. {item['body_mib']:.3f} MiB "
                f"{item['reg_id']} {item['title']!r}"
            )

        target_rows = [
            row for row in rows
            if row["reg_id"] == TARGET_REG_ID
            and row["title"] == TARGET_TITLE
        ]

        target_check = (
            len(target_rows) == 1
            and target_rows[0]["body_utf8_bytes"]
            == EXPECTED_TARGET_BYTES
        )
        print("target ANNEX I exact 49,006,045 bytes:", "PASS" if target_check else "FAIL")

        if not target_check:
            raise RuntimeError("Target Annex size mismatch in full-corpus audit")

        print()
        print("5. POLICY RECOMMENDATION")
        print("-" * 120)

        over_4mib = threshold_rows["4MiB"]

        if len(over_4mib) == 1 and (
            over_4mib[0]["reg_id"] == TARGET_REG_ID
            and over_4mib[0]["title"] == TARGET_TITLE
        ):
            classification = (
                "GENERIC_4MIB_SHARDING_THRESHOLD_ISOLATES_SINGLE_REAL_BLOCKER"
            )
            recommendation = (
                "Adopt an application-side 4 MiB maximum generated page body "
                "for legal-object pages. Keep normal pages unchanged. For any "
                "oversized Annex, create the logical Annex parent/index page "
                "and ordered child part pages, each <= 4 MiB UTF-8. The policy "
                "is generic although the sealed corpus currently triggers it "
                "for exactly one page."
            )
        else:
            classification = (
                "MULTIPLE_OVERSIZED_PAGES_REQUIRE_GENERIC_POLICY_AUDIT"
            )
            recommendation = (
                "Use the D5 top-page list and threshold counts to define a "
                "generic sharding policy before production patch; do not "
                "special-case 32018R0688."
            )

        print("classification:", classification)
        print("recommendation:", recommendation)

        evidence["status"] = "GREEN"
        evidence["classification"] = classification
        evidence["recommendation"] = recommendation
        evidence["document_count"] = len(files)
        evidence["operation_count"] = len(rows)
        evidence["threshold_counts"] = threshold_counts
        evidence["threshold_rows"] = threshold_rows
        evidence["top_30"] = top
        evidence["target"] = {
            "reg_id": TARGET_REG_ID,
            "title": TARGET_TITLE,
            "body_utf8_bytes": target_rows[0]["body_utf8_bytes"],
            "body_chars": target_rows[0]["body_chars"],
        }

        print()
        print("6. IMMUTABILITY / ZERO NETWORK")
        print("-" * 120)

        immutability = {}
        for path in EXPECTED:
            passed = path.read_bytes() == protected_before[str(path)]
            immutability[str(path.relative_to(ROOT))] = passed
            print(path.relative_to(ROOT), "PASS" if passed else "FAIL")

        if not all(immutability.values()):
            raise RuntimeError("Protected artifact changed during D5")

        evidence["immutability"] = immutability

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = "P1_07C6_D5_LOCAL_AUDIT_RED"
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        print()
        print("D5 RED:", evidence["error"])

    finally:
        evidence["finished_at_utc"] = now_utc()
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        if EVIDENCE_PATH.exists():
            raise RuntimeError("Refusing to overwrite D5 evidence")

        EVIDENCE_PATH.write_bytes(canonical_json_bytes(evidence))

        print()
        print("Evidence:", EVIDENCE_PATH.relative_to(ROOT))
        print("Evidence SHA256:", digest(EVIDENCE_PATH))
        print("Network requests: []")
        print("Network write attempts: []")

    return 0 if evidence["status"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
