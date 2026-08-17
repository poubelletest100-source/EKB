from __future__ import annotations

"""
P1-07A3 — X12 ACQUISITION CORPUS -> RUNTIME STAGE-3 ROOT RECONCILIATION

Purpose
-------
Reconcile the validated P1-06X12 acquisition corpus with the runtime root
actually scanned by Stage 3.

Facts already established:
- X12 wrote to tests_manual/test_p1_06x12/acquired_documents.
- Stage 3 reads data/input.
- data/input currently exposes only 53 direct document directories.

This audit:
- verifies final production hashes;
- reads X12 JSONL and keeps the latest record per requested CELEX;
- verifies the 259/259 latest-success corpus and artifact totals;
- inventories the X12 acquired_documents direct directories;
- inventories runtime data/input;
- compares folder identities and base CELEX coverage;
- identifies any runtime folder with zero XML;
- compares file hashes for folders common to both roots;
- performs NO copy, delete, parse, download, or production write.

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

X12_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x12"
)

X12_DOCUMENT_ROOT = (
    X12_ROOT
    / "acquired_documents"
)

X12_RESULTS_JSONL = (
    X12_ROOT
    / "full_acquisition_results.jsonl"
)

X12_SUMMARY_JSON = (
    X12_ROOT
    / "full_acquisition_summary.json"
)

RUNTIME_ROOT = (
    Path(config.DATA_PATH)
    / config.INPUTS_FOLDER
)

EVIDENCE = (
    ROOT
    / "tests_manual"
    / "p1_07a3_x12_to_runtime_reconciliation.json"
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
        return str(
            path.resolve().relative_to(
                ROOT.resolve()
            )
        )
    except ValueError:
        return str(
            path.resolve()
        )


def base_celex_from_folder(
    name: str,
) -> str | None:
    match = FOLDER_ID_RE.match(
        name
    )

    if not match:
        return None

    return (
        "3"
        + match.group("year")
        + match.group("kind").upper()
        + match.group("number")
    )


def load_latest_jsonl(
    path: Path,
) -> tuple[
    dict[str, dict[str, Any]],
    int,
]:
    latest: dict[
        str,
        dict[str, Any],
    ] = {}

    total_rows = 0

    for raw in path.read_text(
        encoding="utf-8",
    ).splitlines():
        raw = raw.strip()

        if not raw:
            continue

        total_rows += 1
        row = json.loads(
            raw
        )

        celex = str(
            row.get(
                "celex",
                "",
            )
        ).strip().upper()

        if celex:
            latest[celex] = row

    return latest, total_rows


def direct_dirs(
    root: Path,
) -> list[Path]:
    if not root.is_dir():
        return []

    return sorted(
        [
            path
            for path in root.iterdir()
            if path.is_dir()
            and not path.name.startswith(".")
        ],
        key=lambda path: path.name.lower(),
    )


def files_recursive(
    root: Path,
) -> list[Path]:
    if not root.is_dir():
        return []

    return sorted(
        [
            path
            for path in root.rglob("*")
            if path.is_file()
        ],
        key=lambda path: str(
            path.relative_to(root)
        ).lower(),
    )


def suffix_count(
    root: Path,
    suffix: str,
) -> int:
    suffix = suffix.lower()

    return sum(
        1
        for path in files_recursive(
            root
        )
        if path.suffix.lower()
        == suffix
    )


def subdir_suffix_count(
    root: Path,
    subdir: str,
    suffix: str,
) -> int:
    target = (
        root
        / subdir
    )

    return suffix_count(
        target,
        suffix,
    )


def tree_manifest(
    root: Path,
) -> dict[
    str,
    dict[str, Any],
]:
    result: dict[
        str,
        dict[str, Any],
    ] = {}

    for path in files_recursive(
        root
    ):
        relative = path.relative_to(
            root
        ).as_posix()

        stat = path.stat()

        result[relative] = {
            "size":
                int(stat.st_size),
            "sha256":
                digest(path),
        }

    return result


def folder_inventory(
    root: Path,
) -> list[dict[str, Any]]:
    rows = []

    for folder in direct_dirs(
        root
    ):
        files = files_recursive(
            folder
        )

        rows.append(
            {
                "name":
                    folder.name,
                "path":
                    rel(folder),
                "base_celex":
                    base_celex_from_folder(
                        folder.name
                    ),
                "files":
                    len(files),
                "pdf":
                    subdir_suffix_count(
                        folder,
                        "pdf",
                        ".pdf",
                    ),
                "html":
                    subdir_suffix_count(
                        folder,
                        "html",
                        ".html",
                    ),
                "xml":
                    subdir_suffix_count(
                        folder,
                        "xml",
                        ".xml",
                    ),
                "rdf":
                    subdir_suffix_count(
                        folder,
                        "rdf",
                        ".rdf",
                    ),
                "json":
                    subdir_suffix_count(
                        folder,
                        "json",
                        ".json",
                    ),
                "txt":
                    subdir_suffix_count(
                        folder,
                        "txt",
                        ".txt",
                    ),
                "chunked":
                    subdir_suffix_count(
                        folder,
                        "chunked",
                        ".json",
                    ),
            }
        )

    return rows


def result_artifact_totals(
    latest: dict[
        str,
        dict[str, Any],
    ],
) -> dict[str, int]:
    totals = Counter()

    for row in latest.values():
        counts = (
            row.get(
                "artifact_counts",
            )
            or {}
        )

        for key, value in counts.items():
            try:
                totals[
                    str(key)
                ] += int(
                    value
                )
            except (
                TypeError,
                ValueError,
            ):
                pass

    return dict(
        sorted(
            totals.items()
        )
    )


def result_valid_totals(
    latest: dict[
        str,
        dict[str, Any],
    ],
) -> dict[str, int]:
    totals = Counter()

    for row in latest.values():
        counts = (
            row.get(
                "artifact_valid_counts",
            )
            or {}
        )

        for key, value in counts.items():
            try:
                totals[
                    str(key)
                ] += int(
                    value
                )
            except (
                TypeError,
                ValueError,
            ):
                pass

    return dict(
        sorted(
            totals.items()
        )
    )


def expected_resolved_folder(
    row: dict[str, Any],
) -> str | None:
    value = row.get(
        "returned_path"
    )

    if not value:
        return None

    return Path(
        str(value)
    ).name


def compare_common_folders(
    x12_root: Path,
    runtime_root: Path,
    names: list[str],
) -> dict[str, Any]:
    identical = []
    different = []
    details = {}

    for name in names:
        left = tree_manifest(
            x12_root / name
        )
        right = tree_manifest(
            runtime_root / name
        )

        if left == right:
            identical.append(
                name
            )
            continue

        left_names = set(
            left
        )
        right_names = set(
            right
        )

        only_x12 = sorted(
            left_names
            - right_names
        )
        only_runtime = sorted(
            right_names
            - left_names
        )

        shared = (
            left_names
            & right_names
        )

        hash_mismatches = sorted(
            name_
            for name_ in shared
            if left[name_][
                "sha256"
            ]
            != right[name_][
                "sha256"
            ]
        )

        different.append(
            name
        )

        details[name] = {
            "x12_file_count":
                len(left),
            "runtime_file_count":
                len(right),
            "only_x12_count":
                len(
                    only_x12
                ),
            "only_runtime_count":
                len(
                    only_runtime
                ),
            "shared_hash_mismatch_count":
                len(
                    hash_mismatches
                ),
            "only_x12_sample":
                only_x12[:20],
            "only_runtime_sample":
                only_runtime[:20],
            "hash_mismatch_sample":
                hash_mismatches[:20],
        }

    return {
        "identical":
            identical,
        "different":
            different,
        "different_details":
            details,
    }


def tree_signature(
    root: Path,
) -> list[
    tuple[str, int, int]
]:
    if not root.is_dir():
        return []

    rows = []

    for path in files_recursive(
        root
    ):
        stat = path.stat()

        rows.append(
            (
                str(
                    path.relative_to(
                        root
                    )
                ),
                int(
                    stat.st_size
                ),
                int(
                    stat.st_mtime_ns
                ),
            )
        )

    return rows


def main() -> int:
    print("=" * 120)
    print(
        "P1-07A3 — X12 ACQUISITION CORPUS -> RUNTIME STAGE-3 ROOT RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("1. HASH GATES")
    print("-" * 120)

    hashes_ok = True

    for relative, expected in EXPECTED_HASHES.items():
        actual = digest(
            ROOT / relative
        )

        passed = (
            actual == expected
        )

        hashes_ok = (
            hashes_ok
            and passed
        )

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

    if not hashes_ok:
        print(
            "P1-07A3: ABORT — production hashes changed."
        )
        return 2

    print()
    print("2. ROOT EXISTENCE")
    print("-" * 120)

    roots_ok = True

    for label, path in (
        (
            "X12 campaign root",
            X12_ROOT,
        ),
        (
            "X12 acquired_documents",
            X12_DOCUMENT_ROOT,
        ),
        (
            "X12 JSONL",
            X12_RESULTS_JSONL,
        ),
        (
            "X12 summary",
            X12_SUMMARY_JSON,
        ),
        (
            "Runtime Stage-3 root",
            RUNTIME_ROOT,
        ),
    ):
        exists = path.exists()

        roots_ok = (
            roots_ok
            and exists
        )

        print(
            f"{label}: "
            f"{'PASS' if exists else 'MISSING'}"
        )
        print(
            " ",
            rel(path),
        )

    if not roots_ok:
        print(
            "P1-07A3: ABORT — required X12/runtime evidence is missing."
        )
        return 2

    before_x12 = tree_signature(
        X12_DOCUMENT_ROOT
    )
    before_runtime = tree_signature(
        RUNTIME_ROOT
    )

    latest, jsonl_rows = load_latest_jsonl(
        X12_RESULTS_JSONL
    )

    statuses = Counter(
        str(
            row.get(
                "status",
                "",
            )
        )
        for row in latest.values()
    )

    latest_successes = {
        celex: row
        for celex, row in latest.items()
        if row.get(
            "status"
        )
        == "SUCCESS"
    }

    resolved_folders_by_celex = {
        celex:
            expected_resolved_folder(
                row
            )
        for celex, row
        in latest.items()
    }

    missing_returned_paths = sorted(
        celex
        for celex, folder
        in resolved_folders_by_celex.items()
        if not folder
    )

    unique_resolved_folders = sorted(
        {
            folder
            for folder
            in resolved_folders_by_celex.values()
            if folder
        }
    )

    collisions = defaultdict(
        list
    )

    for celex, folder in (
        resolved_folders_by_celex.items()
    ):
        if folder:
            collisions[
                folder
            ].append(
                celex
            )

    collisions = {
        folder:
            sorted(
                celexes
            )
        for folder, celexes
        in collisions.items()
        if len(
            celexes
        )
        > 1
    }

    artifact_totals = (
        result_artifact_totals(
            latest
        )
    )

    valid_totals = (
        result_valid_totals(
            latest
        )
    )

    summary = json.loads(
        X12_SUMMARY_JSON.read_text(
            encoding="utf-8"
        )
    )

    print()
    print("3. X12 LATEST-RESULT CONTRACT")
    print("-" * 120)
    print(
        "JSONL records:",
        jsonl_rows,
    )
    print(
        "Latest unique requested CELEX:",
        len(latest),
    )
    print(
        "Latest statuses:",
        dict(
            sorted(
                statuses.items()
            )
        ),
    )
    print(
        "Latest SUCCESS:",
        len(
            latest_successes
        ),
    )
    print(
        "Unique resolved folders from latest returned_path:",
        len(
            unique_resolved_folders
        ),
    )
    print(
        "Missing returned_path:",
        len(
            missing_returned_paths
        ),
    )
    print(
        "Resolved-folder collisions:",
        len(
            collisions
        ),
    )
    print(
        "Artifact totals from latest records:",
        artifact_totals,
    )
    print(
        "Valid artifact totals from latest records:",
        valid_totals,
    )

    print()
    print("Summary scope:")
    print(
        " effective_unique_documents:",
        summary.get(
            "scope",
            {},
        ).get(
            "effective_unique_documents"
        ),
    )
    print(
        " observed_unique_documents:",
        summary.get(
            "scope",
            {},
        ).get(
            "observed_unique_documents"
        ),
    )
    print(
        " scope_complete:",
        summary.get(
            "scope",
            {},
        ).get(
            "scope_complete"
        ),
    )
    print(
        " all_259_success:",
        summary.get(
            "all_259_success"
        ),
    )

    x12_inventory = (
        folder_inventory(
            X12_DOCUMENT_ROOT
        )
    )
    runtime_inventory = (
        folder_inventory(
            RUNTIME_ROOT
        )
    )

    x12_names = {
        row["name"]
        for row in x12_inventory
    }
    runtime_names = {
        row["name"]
        for row in runtime_inventory
    }

    x12_base = {
        row["base_celex"]
        for row in x12_inventory
        if row[
            "base_celex"
        ]
    }
    runtime_base = {
        row["base_celex"]
        for row in runtime_inventory
        if row[
            "base_celex"
        ]
    }

    print()
    print("4. X12 ACQUIRED_DOCUMENTS INVENTORY")
    print("-" * 120)
    print(
        "Direct document folders:",
        len(
            x12_inventory
        ),
    )
    print(
        "Unique base CELEX:",
        len(
            x12_base
        ),
    )
    print(
        "Folders with zero XML:",
        len(
            [
                row
                for row in x12_inventory
                if row[
                    "xml"
                ]
                == 0
            ]
        ),
    )
    print(
        "Folders with >=1 PDF:",
        sum(
            1
            for row in x12_inventory
            if row[
                "pdf"
            ]
            >= 1
        ),
    )
    print(
        "Folders with >=1 HTML:",
        sum(
            1
            for row in x12_inventory
            if row[
                "html"
            ]
            >= 1
        ),
    )
    print(
        "Folders with >=1 RDF:",
        sum(
            1
            for row in x12_inventory
            if row[
                "rdf"
            ]
            >= 1
        ),
    )
    print(
        "Total XML:",
        sum(
            row[
                "xml"
            ]
            for row in x12_inventory
        ),
    )
    print(
        "Total files:",
        sum(
            row[
                "files"
            ]
            for row in x12_inventory
        ),
    )

    expected_folder_set = set(
        unique_resolved_folders
    )

    x12_missing_expected_folders = sorted(
        expected_folder_set
        - x12_names
    )
    x12_unreferenced_folders = sorted(
        x12_names
        - expected_folder_set
    )

    print(
        "Latest returned_path folders absent from X12 root:",
        len(
            x12_missing_expected_folders
        ),
    )
    print(
        "X12 direct folders not referenced by latest returned_path:",
        len(
            x12_unreferenced_folders
        ),
    )

    print()
    print("5. RUNTIME data/input INVENTORY")
    print("-" * 120)

    zero_xml_runtime = [
        row
        for row in runtime_inventory
        if row[
            "xml"
        ]
        == 0
    ]

    print(
        "Direct document folders:",
        len(
            runtime_inventory
        ),
    )
    print(
        "Unique base CELEX:",
        len(
            runtime_base
        ),
    )
    print(
        "Folders with zero XML:",
        len(
            zero_xml_runtime
        ),
    )

    for row in zero_xml_runtime:
        print(
            " ZERO_XML:",
            row[
                "name"
            ],
            "| files=",
            row[
                "files"
            ],
        )

    print()
    print("6. X12 vs RUNTIME FOLDER SETS")
    print("-" * 120)

    common_names = sorted(
        x12_names
        & runtime_names
    )
    x12_only = sorted(
        x12_names
        - runtime_names
    )
    runtime_only = sorted(
        runtime_names
        - x12_names
    )

    print(
        "Common exact folder names:",
        len(
            common_names
        ),
    )
    print(
        "X12 folders missing from runtime:",
        len(
            x12_only
        ),
    )
    print(
        "Runtime folders absent from X12:",
        len(
            runtime_only
        ),
    )

    print(
        "X12-only sample:",
        x12_only[:30],
    )
    print(
        "Runtime-only sample:",
        runtime_only[:30],
    )

    print()
    print("7. BASE-CELEX COVERAGE")
    print("-" * 120)

    x12_base_missing_runtime = sorted(
        x12_base
        - runtime_base
    )
    runtime_base_not_x12 = sorted(
        runtime_base
        - x12_base
    )

    print(
        "X12 base CELEX absent from runtime:",
        len(
            x12_base_missing_runtime
        ),
    )
    print(
        "Runtime base CELEX absent from X12:",
        len(
            runtime_base_not_x12
        ),
    )
    print(
        "Missing-from-runtime CELEX sample:",
        x12_base_missing_runtime[:30],
    )
    print(
        "Runtime-only CELEX sample:",
        runtime_base_not_x12[:30],
    )

    print()
    print("8. COMMON-FOLDER FILE-HASH COMPARISON")
    print("-" * 120)

    common_comparison = (
        compare_common_folders(
            X12_DOCUMENT_ROOT,
            RUNTIME_ROOT,
            common_names,
        )
    )

    print(
        "Common folders identical:",
        len(
            common_comparison[
                "identical"
            ]
        ),
    )
    print(
        "Common folders different:",
        len(
            common_comparison[
                "different"
            ]
        ),
    )
    print(
        "Different common folders sample:",
        common_comparison[
            "different"
        ][:20],
    )

    print()
    print("9. NON-DESTRUCTIVE ASSERTION")
    print("-" * 120)

    after_x12 = tree_signature(
        X12_DOCUMENT_ROOT
    )
    after_runtime = tree_signature(
        RUNTIME_ROOT
    )

    x12_unchanged = (
        before_x12
        == after_x12
    )
    runtime_unchanged = (
        before_runtime
        == after_runtime
    )

    print(
        "X12 corpus unchanged:",
        x12_unchanged,
    )
    print(
        "Runtime corpus unchanged:",
        runtime_unchanged,
    )

    x12_contract_green = all(
        (
            len(latest)
            == 259,
            len(
                latest_successes
            )
            == 259,
            statuses
            == Counter(
                {
                    "SUCCESS":
                        259,
                }
            ),
            len(
                missing_returned_paths
            )
            == 0,
            summary.get(
                "all_259_success"
            )
            is True,
            summary.get(
                "scope",
                {},
            ).get(
                "scope_complete"
            )
            is True,
            len(
                x12_missing_expected_folders
            )
            == 0,
        )
    )

    runtime_is_full_x12 = (
        x12_names
        == runtime_names
        and len(
            common_comparison[
                "different"
            ]
        )
        == 0
    )

    report = {
        "test":
            "P1-07A3",
        "hashes_ok":
            hashes_ok,
        "x12": {
            "jsonl_rows":
                jsonl_rows,
            "latest_unique":
                len(
                    latest
                ),
            "statuses":
                dict(
                    sorted(
                        statuses.items()
                    )
                ),
            "success":
                len(
                    latest_successes
                ),
            "unique_resolved_folders":
                len(
                    unique_resolved_folders
                ),
            "missing_returned_paths":
                missing_returned_paths,
            "resolved_folder_collisions":
                collisions,
            "artifact_totals":
                artifact_totals,
            "valid_artifact_totals":
                valid_totals,
            "summary_scope":
                summary.get(
                    "scope"
                ),
            "all_259_success":
                summary.get(
                    "all_259_success"
                ),
            "inventory":
                x12_inventory,
            "contract_green":
                x12_contract_green,
        },
        "runtime": {
            "inventory":
                runtime_inventory,
            "zero_xml":
                zero_xml_runtime,
        },
        "comparison": {
            "common_names":
                common_names,
            "x12_only":
                x12_only,
            "runtime_only":
                runtime_only,
            "x12_base_missing_runtime":
                x12_base_missing_runtime,
            "runtime_base_not_x12":
                runtime_base_not_x12,
            "common_file_hashes":
                common_comparison,
            "runtime_is_full_x12":
                runtime_is_full_x12,
        },
        "non_destructive": {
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
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("10. RESULT")
    print("-" * 120)

    print(
        "X12 validated corpus internally coherent:",
        x12_contract_green,
    )
    print(
        "Runtime data/input already equals full X12 corpus:",
        runtime_is_full_x12,
    )
    print(
        "X12 unchanged:",
        x12_unchanged,
    )
    print(
        "Runtime unchanged:",
        runtime_unchanged,
    )
    print(
        "Evidence:",
        rel(
            EVIDENCE
        ),
    )

    if not (
        x12_contract_green
        and x12_unchanged
        and runtime_unchanged
    ):
        print(
            "P1-07A3: EVIDENCE/CONTRACT FAILURE — "
            "do not promote or launch Stage 3."
        )
        return 1

    if runtime_is_full_x12:
        print(
            "P1-07A3: GREEN — runtime already matches X12; "
            "promotion is unnecessary."
        )
        return 0

    print(
        "P1-07A3: EXPECTED INTEGRATION GAP — "
        "X12 corpus is valid but runtime data/input is not the full X12 corpus. "
        "No files were changed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
