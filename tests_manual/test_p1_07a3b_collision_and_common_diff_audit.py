from __future__ import annotations

"""
P1-07A3B — X12 RESOLVED-IDENTITY COLLISIONS + COMMON-FOLDER DIFF AUDIT

Purpose
-------
Before promoting the validated X12 acquisition corpus into runtime data/input,
explain two facts found by P1-07A3:

1) 259 requested CELEX -> only 254 unique returned_path folders (5 collisions).
2) All 53 folder names common to X12 and runtime have different file trees.

This audit is strictly read-only for both corpora. It:
- freezes current production hashes;
- reconstructs latest X12 result per requested CELEX;
- prints every many-requested-CELEX -> one-resolved-folder collision;
- compares requested CELEX, resolved folder/base CELEX, ELI URL, artifact counts;
- computes logical per-request artifact totals vs unique physical X12 totals;
- quantifies duplicate inflation caused by shared returned_path folders;
- compares all 53 common folders by path/hash and classifies differences;
- inspects the known runtime zero-XML folder;
- performs no copy/delete/parse/download/production write.

Evidence is written only under tests_manual/.
"""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config


EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "095ceecbcbdbe7c76a1cf4c3ea8051444a8873f94a89d1b449f70573f2b5b135",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
}

X12_ROOT = ROOT / "tests_manual" / "test_p1_06x12"
X12_DOC_ROOT = X12_ROOT / "acquired_documents"
X12_JSONL = X12_ROOT / "full_acquisition_results.jsonl"

RUNTIME_ROOT = Path(config.DATA_PATH) / config.INPUTS_FOLDER

EVIDENCE = (
    ROOT
    / "tests_manual"
    / "p1_07a3b_collision_and_common_diff_audit.json"
)

FOLDER_ID_RE = re.compile(
    r"^(?P<sector>[03])"
    r"(?P<year>\d{4})"
    r"(?P<kind>[RLD])"
    r"(?P<number>\d{4})"
    r"(?:-(?P<date>\d{8}))?"
    r"$",
    re.IGNORECASE,
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(path.resolve())


def folder_base_celex(name: str) -> str | None:
    match = FOLDER_ID_RE.match(name)
    if not match:
        return None
    return (
        "3"
        + match.group("year")
        + match.group("kind").upper()
        + match.group("number")
    )


def load_latest(path: Path) -> tuple[dict[str, dict[str, Any]], int]:
    latest: dict[str, dict[str, Any]] = {}
    rows = 0

    for raw in path.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw:
            continue

        rows += 1
        row = json.loads(raw)
        celex = str(row.get("celex", "")).strip().upper()
        if celex:
            latest[celex] = row

    return latest, rows


def returned_folder(row: dict[str, Any]) -> str | None:
    value = row.get("returned_path")
    if not value:
        return None
    return Path(str(value)).name


def all_files(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(
        [p for p in root.rglob("*") if p.is_file()],
        key=lambda p: p.relative_to(root).as_posix().lower(),
    )


def manifest(root: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for path in all_files(root):
        key = path.relative_to(root).as_posix()
        stat = path.stat()
        result[key] = {
            "size": int(stat.st_size),
            "sha256": digest(path),
        }
    return result


def physical_counts(root: Path) -> dict[str, int]:
    counts = Counter(
        {
            "pdf": 0,
            "html": 0,
            "xml": 0,
            "rdf": 0,
            "zip": 0,
            "other": 0,
        }
    )

    for path in all_files(root):
        suffix = path.suffix.lower()

        if suffix == ".pdf":
            counts["pdf"] += 1
        elif suffix in {".html", ".htm", ".xhtml"}:
            counts["html"] += 1
        elif suffix == ".xml":
            counts["xml"] += 1
        elif suffix == ".rdf":
            counts["rdf"] += 1
        elif suffix == ".zip":
            counts["zip"] += 1
        else:
            counts["other"] += 1

    return dict(counts)


def logical_counts(latest: dict[str, dict[str, Any]]) -> dict[str, int]:
    totals = Counter()
    for row in latest.values():
        counts = row.get("artifact_counts") or {}
        for key, value in counts.items():
            try:
                totals[str(key)] += int(value)
            except (TypeError, ValueError):
                pass
    return dict(sorted(totals.items()))


def directory_names(root: Path) -> set[str]:
    if not root.is_dir():
        return set()
    return {
        p.name
        for p in root.iterdir()
        if p.is_dir() and not p.name.startswith(".")
    }


def file_tree_signature(root: Path) -> list[tuple[str, int, int]]:
    rows = []
    for path in all_files(root):
        stat = path.stat()
        rows.append(
            (
                path.relative_to(root).as_posix(),
                int(stat.st_size),
                int(stat.st_mtime_ns),
            )
        )
    return rows


def compare_folder(left: Path, right: Path) -> dict[str, Any]:
    a = manifest(left)
    b = manifest(right)

    a_names = set(a)
    b_names = set(b)
    shared = a_names & b_names

    only_x12 = sorted(a_names - b_names)
    only_runtime = sorted(b_names - a_names)

    hash_mismatch = sorted(
        name
        for name in shared
        if a[name]["sha256"] != b[name]["sha256"]
    )

    shared_same = sorted(
        name
        for name in shared
        if a[name]["sha256"] == b[name]["sha256"]
    )

    if not only_runtime and not hash_mismatch and only_x12:
        classification = "RUNTIME_STRICT_SUBSET_OF_X12"
    elif not only_x12 and not hash_mismatch and only_runtime:
        classification = "X12_STRICT_SUBSET_OF_RUNTIME"
    elif not only_x12 and not only_runtime and hash_mismatch:
        classification = "SAME_PATHS_CONTENT_CHANGED"
    elif not only_x12 and not only_runtime and not hash_mismatch:
        classification = "IDENTICAL"
    else:
        classification = "MIXED_DIFFERENCE"

    return {
        "classification": classification,
        "x12_file_count": len(a),
        "runtime_file_count": len(b),
        "shared_path_count": len(shared),
        "shared_same_hash_count": len(shared_same),
        "shared_hash_mismatch_count": len(hash_mismatch),
        "only_x12_count": len(only_x12),
        "only_runtime_count": len(only_runtime),
        "only_x12_sample": only_x12[:20],
        "only_runtime_sample": only_runtime[:20],
        "hash_mismatch_sample": hash_mismatch[:20],
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07A3B — X12 RESOLVED-IDENTITY COLLISIONS + COMMON-FOLDER DIFF AUDIT"
    )
    print("=" * 120)

    print()
    print("1. HASH GATES")
    print("-" * 120)

    hashes_ok = True
    for relative, expected in EXPECTED_HASHES.items():
        actual = digest(ROOT / relative)
        passed = actual == expected
        hashes_ok = hashes_ok and passed

        print(f"{relative}: {'PASS' if passed else 'FAIL'}")
        print("  expected:", expected)
        print("  actual:  ", actual)

    if not hashes_ok:
        print("P1-07A3B: ABORT — production baseline changed.")
        return 2

    required = [X12_DOC_ROOT, X12_JSONL, RUNTIME_ROOT]
    if not all(path.exists() for path in required):
        print("P1-07A3B: ABORT — required roots/evidence missing.")
        for path in required:
            print(path, path.exists())
        return 2

    before_x12 = file_tree_signature(X12_DOC_ROOT)
    before_runtime = file_tree_signature(RUNTIME_ROOT)

    latest, jsonl_rows = load_latest(X12_JSONL)

    by_folder: dict[str, list[str]] = defaultdict(list)
    for celex, row in latest.items():
        folder = returned_folder(row)
        if folder:
            by_folder[folder].append(celex)

    collisions = {
        folder: sorted(celexes)
        for folder, celexes in by_folder.items()
        if len(celexes) > 1
    }

    print()
    print("2. X12 REQUESTED -> RESOLVED FOLDER CARDINALITY")
    print("-" * 120)
    print("JSONL records:", jsonl_rows)
    print("Latest requested CELEX:", len(latest))
    print("Unique resolved folders:", len(by_folder))
    print("Collision folders:", len(collisions))
    print(
        "Requested CELEX participating in collisions:",
        sum(len(v) for v in collisions.values()),
    )
    print(
        "Cardinality reduction:",
        len(latest) - len(by_folder),
    )

    collision_details = []

    print()
    print("3. EXACT COLLISIONS")
    print("-" * 120)

    for index, (folder, celexes) in enumerate(
        sorted(collisions.items()),
        start=1,
    ):
        folder_path = X12_DOC_ROOT / folder
        base = folder_base_celex(folder)
        physical = physical_counts(folder_path)

        detail = {
            "folder": folder,
            "folder_base_celex": base,
            "requested_celexes": celexes,
            "physical_counts": physical,
            "requests": [],
        }

        print()
        print(f"[{index}/{len(collisions)}] RESOLVED FOLDER: {folder}")
        print("  folder_base_celex:", base)
        print("  requested_celexes:", celexes)
        print("  physical_counts:", physical)

        for celex in celexes:
            row = latest[celex]
            request = {
                "celex": celex,
                "role": row.get("role"),
                "status": row.get("status"),
                "resolution_status": row.get("resolution_status"),
                "eli_url": row.get("eli_url"),
                "returned_path": row.get("returned_path"),
                "artifact_counts": row.get("artifact_counts"),
                "artifact_valid_counts": row.get("artifact_valid_counts"),
            }
            detail["requests"].append(request)

            print("   REQUEST:", celex)
            print("     role:", request["role"])
            print("     status:", request["status"])
            print("     resolution_status:", request["resolution_status"])
            print("     eli_url:", request["eli_url"])
            print("     artifact_counts:", request["artifact_counts"])
            print(
                "     requested_equals_folder_base:",
                celex == base,
            )

        collision_details.append(detail)

    logical = logical_counts(latest)
    physical = physical_counts(X12_DOC_ROOT)

    all_keys = sorted(set(logical) | set(physical))
    inflation = {
        key: int(logical.get(key, 0)) - int(physical.get(key, 0))
        for key in all_keys
    }

    print()
    print("4. LOGICAL PER-REQUEST TOTALS VS UNIQUE PHYSICAL CORPUS")
    print("-" * 120)
    print("Logical totals (latest 259 records):", logical)
    print("Physical totals (254 folders):     ", physical)
    print("Logical minus physical:             ", inflation)

    x12_names = directory_names(X12_DOC_ROOT)
    runtime_names = directory_names(RUNTIME_ROOT)
    common = sorted(x12_names & runtime_names)

    print()
    print("5. COMMON-FOLDER DIFFERENCE CLASSIFICATION")
    print("-" * 120)
    print("Common exact folder names:", len(common))

    comparisons: dict[str, dict[str, Any]] = {}
    classes = Counter()

    for name in common:
        result = compare_folder(
            X12_DOC_ROOT / name,
            RUNTIME_ROOT / name,
        )
        comparisons[name] = result
        classes[result["classification"]] += 1

    print("Classification counts:", dict(sorted(classes.items())))

    aggregate = Counter()
    for result in comparisons.values():
        aggregate["only_x12_files"] += result["only_x12_count"]
        aggregate["only_runtime_files"] += result["only_runtime_count"]
        aggregate["hash_mismatches"] += result["shared_hash_mismatch_count"]
        aggregate["shared_same_hash"] += result["shared_same_hash_count"]

    print("Aggregate common-folder diff:")
    print("  only_x12_files:", aggregate["only_x12_files"])
    print("  only_runtime_files:", aggregate["only_runtime_files"])
    print("  shared_hash_mismatches:", aggregate["hash_mismatches"])
    print("  shared_same_hash:", aggregate["shared_same_hash"])

    print()
    print("First 15 non-identical common-folder details:")

    shown = 0
    for name in common:
        result = comparisons[name]
        if result["classification"] == "IDENTICAL":
            continue

        print(" ", name, "=>", result["classification"])
        print(
            "    files x12/runtime:",
            result["x12_file_count"],
            "/",
            result["runtime_file_count"],
        )
        print(
            "    only_x12 / only_runtime / hash_mismatch:",
            result["only_x12_count"],
            "/",
            result["only_runtime_count"],
            "/",
            result["shared_hash_mismatch_count"],
        )
        if result["only_x12_sample"]:
            print("    only_x12 sample:", result["only_x12_sample"][:5])
        if result["only_runtime_sample"]:
            print("    only_runtime sample:", result["only_runtime_sample"][:5])
        if result["hash_mismatch_sample"]:
            print("    hash mismatch sample:", result["hash_mismatch_sample"][:5])

        shown += 1
        if shown >= 15:
            break

    zero_xml_runtime = []
    for name in sorted(runtime_names):
        xml_root = RUNTIME_ROOT / name / "xml"
        xml_count = sum(
            1
            for p in xml_root.rglob("*.xml")
            if p.is_file()
        ) if xml_root.is_dir() else 0

        if xml_count == 0:
            x12_path = X12_DOC_ROOT / name
            x12_xml_root = x12_path / "xml"
            x12_xml_count = sum(
                1
                for p in x12_xml_root.rglob("*.xml")
                if p.is_file()
            ) if x12_xml_root.is_dir() else 0

            zero_xml_runtime.append(
                {
                    "folder": name,
                    "runtime_xml": xml_count,
                    "x12_folder_exists": x12_path.is_dir(),
                    "x12_xml": x12_xml_count,
                    "diff": comparisons.get(name),
                }
            )

    print()
    print("6. RUNTIME ZERO-XML FOLDERS")
    print("-" * 120)
    print("count:", len(zero_xml_runtime))
    for row in zero_xml_runtime:
        print(
            row["folder"],
            "| runtime_xml=",
            row["runtime_xml"],
            "| x12_exists=",
            row["x12_folder_exists"],
            "| x12_xml=",
            row["x12_xml"],
        )

    # Collision-specific semantic safety indicators.
    collision_all_same_artifact_counts = True
    collision_any_folder_base_not_requested = False
    collision_any_distinct_eli_urls = False

    for detail in collision_details:
        requests = detail["requests"]

        artifacts = {
            json.dumps(
                req.get("artifact_counts"),
                sort_keys=True,
                default=str,
            )
            for req in requests
        }
        if len(artifacts) > 1:
            collision_all_same_artifact_counts = False

        base = detail["folder_base_celex"]
        if base not in detail["requested_celexes"]:
            collision_any_folder_base_not_requested = True

        urls = {
            str(req.get("eli_url"))
            for req in requests
        }
        if len(urls) > 1:
            collision_any_distinct_eli_urls = True

    after_x12 = file_tree_signature(X12_DOC_ROOT)
    after_runtime = file_tree_signature(RUNTIME_ROOT)

    x12_unchanged = before_x12 == after_x12
    runtime_unchanged = before_runtime == after_runtime

    print()
    print("7. SAFETY / INTERPRETATION FLAGS")
    print("-" * 120)
    print(
        "All requests in each collision report same artifact counts:",
        collision_all_same_artifact_counts,
    )
    print(
        "Any collision folder base CELEX absent from its requested CELEX set:",
        collision_any_folder_base_not_requested,
    )
    print(
        "Any collision has distinct ELI URLs across requests:",
        collision_any_distinct_eli_urls,
    )
    print("X12 corpus unchanged:", x12_unchanged)
    print("Runtime corpus unchanged:", runtime_unchanged)

    report = {
        "test": "P1-07A3B",
        "hashes_ok": hashes_ok,
        "x12": {
            "jsonl_rows": jsonl_rows,
            "latest_requested_celex": len(latest),
            "unique_resolved_folders": len(by_folder),
            "collision_folder_count": len(collisions),
            "collision_details": collision_details,
            "logical_artifact_totals": logical,
            "physical_artifact_totals": physical,
            "logical_minus_physical": inflation,
        },
        "common_folder_diff": {
            "common_count": len(common),
            "classification_counts": dict(sorted(classes.items())),
            "aggregate": dict(aggregate),
            "comparisons": comparisons,
        },
        "runtime_zero_xml": zero_xml_runtime,
        "flags": {
            "collision_all_same_artifact_counts":
                collision_all_same_artifact_counts,
            "collision_any_folder_base_not_requested":
                collision_any_folder_base_not_requested,
            "collision_any_distinct_eli_urls":
                collision_any_distinct_eli_urls,
            "x12_unchanged":
                x12_unchanged,
            "runtime_unchanged":
                runtime_unchanged,
        },
    }

    EVIDENCE.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("8. RESULT")
    print("-" * 120)
    print("Evidence:", rel(EVIDENCE))
    print("Read-only X12:", x12_unchanged)
    print("Read-only runtime:", runtime_unchanged)

    if not (x12_unchanged and runtime_unchanged):
        print(
            "P1-07A3B: HARNESS SAFETY FAILURE — "
            "do not promote Stage-3 corpus."
        )
        return 1

    if len(collisions) != 5:
        print(
            "P1-07A3B: RECONCILIATION MISMATCH — "
            f"expected 5 collision folders from A3, got {len(collisions)}."
        )
        return 1

    print(
        "P1-07A3B: DIAGNOSTIC COMPLETE — "
        "collision semantics and common-folder differences are now explicit. "
        "No corpus promotion performed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
