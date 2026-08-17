from __future__ import annotations

"""
P1-07A — STAGE-3 NON-DESTRUCTIVE PREFLIGHT / EFFECTIVE INPUT INVENTORY

Purpose
-------
Measure exactly what current production Stage 3 would see BEFORE launching
a fresh full XML -> JSON/TXT campaign.

This harness:
- freezes the final P1-06X13 production hashes already known;
- discovers/fingerprints xml_parser.py and chunking.py;
- intercepts xml_parser.run() to capture the exact Stage-3 data_path;
- dry-runs process_all_regulations_parallel() with from_xml_to_json replaced
  by a recorder, so no XML is parsed and no JSON/TXT is written;
- inventories every directory Stage 3 would dispatch;
- reports pre-existing JSON/TXT/chunked artifacts and XML availability;
- snapshots the input tree before/after to prove this audit is non-destructive;
- writes evidence only under tests_manual/.

No EUR-Lex network access. No production source modification.
"""

import ast
import csv
from datetime import datetime, timezone
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import chunking, eli_scraper, xml_parser


KNOWN_FINAL_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "095ceecbcbdbe7c76a1cf4c3ea8051444a8873f94a89d1b449f70573f2b5b135",
}

DISCOVERY_FILES = {
    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",
    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",
}

EVIDENCE_JSON = (
    ROOT
    / "tests_manual"
    / "p1_07a_stage3_preflight_inventory.json"
)
EVIDENCE_CSV = (
    ROOT
    / "tests_manual"
    / "p1_07a_stage3_preflight_inventory.csv"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def path_text(value: Any) -> str:
    try:
        return str(Path(value).resolve())
    except Exception:
        return str(value)


def rel_or_abs(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(path.resolve())


def tree_snapshot(root: Path) -> list[tuple[str, str, int, int]]:
    if not root.exists():
        return []

    rows: list[tuple[str, str, int, int]] = []

    for path in sorted(
        root.rglob("*"),
        key=lambda item: str(item).lower(),
    ):
        try:
            stat = path.stat()
        except FileNotFoundError:
            continue

        rows.append(
            (
                str(path.relative_to(root)),
                "DIR" if path.is_dir() else "FILE",
                0 if path.is_dir() else int(stat.st_size),
                int(stat.st_mtime_ns),
            )
        )

    return rows


def count_suffix(root: Path, suffix: str) -> int:
    if not root.is_dir():
        return 0
    suffix = suffix.lower()
    return sum(
        1
        for path in root.rglob("*")
        if path.is_file()
        and path.suffix.lower() == suffix
    )


def direct_file_count(root: Path) -> int:
    if not root.is_dir():
        return 0
    return sum(
        1
        for path in root.iterdir()
        if path.is_file()
    )


def subdir_file_count(
    root: Path,
    subdir: str,
    suffix: str | None = None,
) -> int:
    directory = root / subdir
    if not directory.is_dir():
        return 0

    files = [
        path
        for path in directory.rglob("*")
        if path.is_file()
    ]

    if suffix is not None:
        suffix = suffix.lower()
        files = [
            path
            for path in files
            if path.suffix.lower() == suffix
        ]

    return len(files)


def newest_mtime_iso(root: Path) -> str | None:
    if not root.is_dir():
        return None

    values: list[int] = []

    for path in root.rglob("*"):
        if path.is_file():
            try:
                values.append(
                    path.stat().st_mtime_ns
                )
            except FileNotFoundError:
                pass

    if not values:
        return None

    timestamp = max(values) / 1_000_000_000
    return datetime.fromtimestamp(
        timestamp,
        tz=timezone.utc,
    ).isoformat()


def capture_xml_run_data_path() -> dict[str, Any]:
    original = xml_parser.process_all_regulations_parallel
    captured: dict[str, Any] = {
        "calls": [],
        "return": None,
    }

    def fake_process(*args, **kwargs):
        captured["calls"].append(
            {
                "args": [
                    path_text(value)
                    for value in args
                ],
                "kwargs": {
                    key: path_text(value)
                    if "path" in key.lower()
                    else repr(value)
                    for key, value in kwargs.items()
                },
            }
        )
        return {}

    xml_parser.process_all_regulations_parallel = fake_process

    try:
        captured["return"] = xml_parser.run()
    finally:
        xml_parser.process_all_regulations_parallel = original

    return captured


def dry_run_dispatch(
    data_path: Path,
) -> dict[str, Any]:
    original = xml_parser.from_xml_to_json
    calls: list[dict[str, Any]] = []

    def fake_from_xml_to_json(*args, **kwargs):
        calls.append(
            {
                "args": [
                    path_text(value)
                    for value in args
                ],
                "kwargs": {
                    key: path_text(value)
                    if "path" in key.lower()
                    else repr(value)
                    for key, value in kwargs.items()
                },
            }
        )

        # The real process_all_regulations_parallel() expects a value per
        # dispatched regulation. A harmless empty list is sufficient for
        # inventory purposes.
        return []

    xml_parser.from_xml_to_json = fake_from_xml_to_json

    try:
        summary = xml_parser.process_all_regulations_parallel(
            data_path=data_path,
            regulation_ids=None,
            n_jobs=1,
            verbose=0,
        )
    finally:
        xml_parser.from_xml_to_json = original

    return {
        "calls": calls,
        "summary_type": type(summary).__name__,
        "summary_repr": repr(summary),
    }


def first_directory_argument(
    call: dict[str, Any],
) -> Path | None:
    args = call.get("args", [])
    if not args:
        return None

    candidate = Path(args[0])

    if candidate.is_dir():
        return candidate

    # Some implementations pass data root then regulation id separately.
    # Try every positional argument that resolves to an existing directory.
    for value in args:
        candidate = Path(value)
        if candidate.is_dir():
            return candidate

    return None


def inspect_function(name: str, obj: Any) -> dict[str, Any]:
    try:
        source = inspect.getsource(obj)
    except (OSError, TypeError):
        source = ""

    calls: list[str] = []

    if source:
        try:
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func = node.func
                    if isinstance(func, ast.Name):
                        calls.append(func.id)
                    elif isinstance(func, ast.Attribute):
                        calls.append(func.attr)
        except SyntaxError:
            pass

    return {
        "name": name,
        "signature": str(inspect.signature(obj)),
        "source_sha256": sha256(
            source.encode("utf-8")
        ).hexdigest()
        if source
        else None,
        "contains_iterdir": ".iterdir(" in source,
        "contains_from_xml_to_json":
            "from_xml_to_json" in source,
        "calls": sorted(set(calls)),
    }


def stage2_scope_from_runtime_excel() -> dict[str, Any]:
    result: dict[str, Any] = {
        "available": False,
        "source": None,
        "rows": None,
        "unique_main": None,
        "unique_related": None,
        "unique_total": None,
        "error": None,
    }

    excel_path = getattr(
        config,
        "RTS_LINKS_FILE",
        None,
    )

    if excel_path is None:
        result["error"] = "config.RTS_LINKS_FILE is not defined"
        return result

    excel_path = Path(excel_path)
    result["source"] = rel_or_abs(
        excel_path
    )

    if not excel_path.is_file():
        result["error"] = "runtime RTS links file does not exist"
        return result

    try:
        import pandas as pd

        df_links = pd.read_excel(
            excel_path,
            engine="openpyxl",
        )

        required = {
            "Type",
            "Year",
            "Number",
        }

        if not required.issubset(
            df_links.columns
        ):
            result["error"] = (
                "RTS links file lacks Type/Year/Number columns"
            )
            return result

        main_df = (
            df_links[
                ["Type", "Year", "Number"]
            ]
            .drop_duplicates()
        )

        related_df = eli_scraper._related_documents(
            df_links
        )

        all_docs = (
            pd.concat(
                [main_df, related_df],
                ignore_index=True,
            )
            .dropna()
            .drop_duplicates()
        )

        result.update(
            {
                "available": True,
                "rows": int(len(df_links)),
                "unique_main": int(
                    len(main_df.dropna())
                ),
                "unique_related": int(
                    len(
                        related_df
                        .dropna()
                        .drop_duplicates()
                    )
                ),
                "unique_total": int(
                    len(all_docs)
                ),
            }
        )

    except Exception as exc:
        result["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

    return result


def write_evidence(
    report: dict[str, Any],
    inventory: list[dict[str, Any]],
) -> None:
    EVIDENCE_JSON.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    EVIDENCE_JSON.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    fields = [
        "dispatch_index",
        "directory",
        "directory_name",
        "hidden_directory",
        "xml_files_recursive",
        "xml_subdir_files",
        "json_files_recursive",
        "json_subdir_files",
        "txt_files_recursive",
        "txt_subdir_files",
        "chunked_json_files",
        "all_files_recursive",
        "newest_file_mtime_utc",
    ]

    with EVIDENCE_CSV.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fields,
        )
        writer.writeheader()

        for row in inventory:
            writer.writerow(
                {
                    field: row.get(field)
                    for field in fields
                }
            )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07A — STAGE-3 NON-DESTRUCTIVE PREFLIGHT / EFFECTIVE INPUT INVENTORY"
    )
    print("=" * 120)

    print()
    print("1. FROZEN P1-06X13 HASH GATES")
    print("-" * 120)

    hash_gates_ok = True
    production_hashes: dict[str, str] = {}

    for relative, expected in KNOWN_FINAL_HASHES.items():
        path = ROOT / relative
        actual = digest(path)
        production_hashes[relative] = actual
        passed = actual == expected
        hash_gates_ok = (
            hash_gates_ok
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

    if not hash_gates_ok:
        print()
        print(
            "P1-07A: ABORT — P1-06X13 production hashes changed."
        )
        return 2

    print()
    print("2. STAGE-3 / STAGE-4 HASH DISCOVERY")
    print("-" * 120)

    discovered_hashes: dict[str, str] = {}

    for relative, path in DISCOVERY_FILES.items():
        actual = digest(path)
        discovered_hashes[relative] = actual
        production_hashes[relative] = actual

        print(
            f"{relative}: {actual}"
        )

    print()
    print("3. STAGE-3 CODE BOUNDARY")
    print("-" * 120)

    functions = [
        inspect_function(
            "xml_parser.run",
            xml_parser.run,
        ),
        inspect_function(
            "xml_parser.process_all_regulations_parallel",
            xml_parser.process_all_regulations_parallel,
        ),
        inspect_function(
            "xml_parser.from_xml_to_json",
            xml_parser.from_xml_to_json,
        ),
    ]

    for item in functions:
        print(
            f"{item['name']}"
        )
        print(
            "  signature:",
            item["signature"],
        )
        print(
            "  source_sha256:",
            item["source_sha256"],
        )
        print(
            "  contains_iterdir:",
            item["contains_iterdir"],
        )
        print(
            "  contains_from_xml_to_json:",
            item["contains_from_xml_to_json"],
        )

    before_capture_snapshot = None

    # Capture actual run() boundary without invoking Stage-3 parser work.
    configured_input_root = (
        Path(config.DATA_PATH)
        / config.INPUTS_FOLDER
    )

    before_capture_snapshot = tree_snapshot(
        configured_input_root
    )

    run_capture = capture_xml_run_data_path()

    calls = run_capture["calls"]

    if len(calls) != 1:
        print()
        print(
            "P1-07A: ABORT — expected exactly one "
            "process_all_regulations_parallel() call from xml_parser.run(), "
            f"got {len(calls)}."
        )
        return 2

    captured_args = calls[0]["args"]

    if not captured_args:
        print()
        print(
            "P1-07A: ABORT — xml_parser.run() did not pass a data_path "
            "positionally to process_all_regulations_parallel()."
        )
        return 2

    stage3_root = Path(
        captured_args[0]
    )

    print()
    print("4. EFFECTIVE STAGE-3 ROOT")
    print("-" * 120)
    print(
        "config.DATA_PATH:",
        path_text(config.DATA_PATH),
    )
    print(
        "config.INPUTS_FOLDER:",
        config.INPUTS_FOLDER,
    )
    print(
        "configured input root:",
        path_text(configured_input_root),
    )
    print(
        "xml_parser.run() captured root:",
        path_text(stage3_root),
    )
    print(
        "root exists:",
        stage3_root.is_dir(),
    )

    if not stage3_root.is_dir():
        print()
        print(
            "P1-07A: ABORT — effective Stage-3 root does not exist."
        )
        return 2

    print()
    print("5. DRY-RUN OF REAL STAGE-3 DISPATCHER")
    print("-" * 120)

    dispatch = dry_run_dispatch(
        stage3_root
    )

    dispatch_calls = dispatch[
        "calls"
    ]

    print(
        "from_xml_to_json dispatch calls:",
        len(dispatch_calls),
    )
    print(
        "process summary type:",
        dispatch["summary_type"],
    )

    inventory: list[dict[str, Any]] = []
    unresolved_dispatches: list[dict[str, Any]] = []

    for index, call in enumerate(
        dispatch_calls,
        start=1,
    ):
        directory = first_directory_argument(
            call
        )

        if directory is None:
            unresolved_dispatches.append(
                {
                    "dispatch_index": index,
                    "call": call,
                }
            )
            continue

        all_files = [
            path
            for path in directory.rglob("*")
            if path.is_file()
        ]

        row = {
            "dispatch_index": index,
            "directory":
                rel_or_abs(directory),
            "directory_name":
                directory.name,
            "hidden_directory":
                directory.name.startswith("."),
            "xml_files_recursive":
                count_suffix(directory, ".xml"),
            "xml_subdir_files":
                subdir_file_count(
                    directory,
                    "xml",
                    ".xml",
                ),
            "json_files_recursive":
                count_suffix(directory, ".json"),
            "json_subdir_files":
                subdir_file_count(
                    directory,
                    "json",
                    ".json",
                ),
            "txt_files_recursive":
                count_suffix(directory, ".txt"),
            "txt_subdir_files":
                subdir_file_count(
                    directory,
                    "txt",
                    ".txt",
                ),
            "chunked_json_files":
                subdir_file_count(
                    directory,
                    "chunked",
                    ".json",
                ),
            "all_files_recursive":
                len(all_files),
            "newest_file_mtime_utc":
                newest_mtime_iso(directory),
        }

        inventory.append(row)

    directory_names = [
        row["directory_name"]
        for row in inventory
    ]

    duplicate_dispatch_names = sorted(
        {
            name
            for name in directory_names
            if directory_names.count(name) > 1
        }
    )

    hidden_dispatch = [
        row
        for row in inventory
        if row[
            "hidden_directory"
        ]
    ]

    no_xml = [
        row
        for row in inventory
        if row[
            "xml_files_recursive"
        ]
        == 0
    ]

    with_existing_json = [
        row
        for row in inventory
        if row[
            "json_subdir_files"
        ]
        > 0
    ]

    with_existing_txt = [
        row
        for row in inventory
        if row[
            "txt_subdir_files"
        ]
        > 0
    ]

    with_existing_chunked = [
        row
        for row in inventory
        if row[
            "chunked_json_files"
        ]
        > 0
    ]

    print(
        "resolved regulation directories:",
        len(inventory),
    )
    print(
        "unresolved dispatch calls:",
        len(unresolved_dispatches),
    )
    print(
        "duplicate dispatched directory names:",
        len(duplicate_dispatch_names),
    )
    print(
        "hidden directories dispatched:",
        len(hidden_dispatch),
    )
    print(
        "directories with zero XML:",
        len(no_xml),
    )
    print(
        "directories already containing json/*.json:",
        len(with_existing_json),
    )
    print(
        "directories already containing txt/*.txt:",
        len(with_existing_txt),
    )
    print(
        "directories already containing chunked/*.json:",
        len(with_existing_chunked),
    )
    print(
        "total XML files recursively:",
        sum(
            row["xml_files_recursive"]
            for row in inventory
        ),
    )
    print(
        "total existing Stage-3 JSON files:",
        sum(
            row["json_subdir_files"]
            for row in inventory
        ),
    )
    print(
        "total existing Stage-3 TXT files:",
        sum(
            row["txt_subdir_files"]
            for row in inventory
        ),
    )
    print(
        "total existing chunked JSON files:",
        sum(
            row["chunked_json_files"]
            for row in inventory
        ),
    )

    print()
    print("6. RUNTIME STAGE-2 SCOPE RECONSTRUCTION")
    print("-" * 120)

    stage2_scope = stage2_scope_from_runtime_excel()

    for key, value in stage2_scope.items():
        print(
            f"{key}: {value}"
        )

    print()
    print("7. SIBLING INPUT/BACKUP DIRECTORIES")
    print("-" * 120)

    data_root = Path(
        config.DATA_PATH
    )

    sibling_input_dirs = []

    if data_root.is_dir():
        sibling_input_dirs = [
            path
            for path in sorted(
                data_root.iterdir(),
                key=lambda item: item.name.lower(),
            )
            if path.is_dir()
            and path.name.lower().startswith(
                str(
                    config.INPUTS_FOLDER
                ).lower()
            )
        ]

    for path in sibling_input_dirs:
        marker = (
            "EFFECTIVE"
            if path.resolve()
            == stage3_root.resolve()
            else "NOT_SCANNED_BY_CURRENT_ROOT"
        )
        print(
            f"{marker}: {rel_or_abs(path)}"
        )

    print()
    print("8. NON-DESTRUCTIVE FILESYSTEM ASSERTION")
    print("-" * 120)

    after_snapshot = tree_snapshot(
        configured_input_root
    )

    filesystem_unchanged = (
        before_capture_snapshot
        == after_snapshot
    )

    print(
        "input tree unchanged by P1-07A:",
        filesystem_unchanged,
    )

    print()
    print("9. EVIDENCE")
    print("-" * 120)

    report = {
        "test": "P1-07A",
        "status": "PREFLIGHT_COMPLETE",
        "production_hashes":
            production_hashes,
        "discovered_hashes":
            discovered_hashes,
        "stage3_functions":
            functions,
        "stage3_run_capture":
            run_capture,
        "stage3_root":
            rel_or_abs(stage3_root),
        "dispatch_count":
            len(dispatch_calls),
        "resolved_directory_count":
            len(inventory),
        "unresolved_dispatches":
            unresolved_dispatches,
        "duplicate_dispatch_names":
            duplicate_dispatch_names,
        "hidden_dispatch":
            [
                row["directory"]
                for row in hidden_dispatch
            ],
        "zero_xml_directories":
            [
                row["directory"]
                for row in no_xml
            ],
        "directories_with_existing_json":
            len(with_existing_json),
        "directories_with_existing_txt":
            len(with_existing_txt),
        "directories_with_existing_chunked":
            len(with_existing_chunked),
        "total_xml_files_recursive":
            sum(
                row["xml_files_recursive"]
                for row in inventory
            ),
        "total_existing_stage3_json_files":
            sum(
                row["json_subdir_files"]
                for row in inventory
            ),
        "total_existing_stage3_txt_files":
            sum(
                row["txt_subdir_files"]
                for row in inventory
            ),
        "total_existing_chunked_json_files":
            sum(
                row["chunked_json_files"]
                for row in inventory
            ),
        "stage2_scope":
            stage2_scope,
        "sibling_input_directories":
            [
                {
                    "path": rel_or_abs(path),
                    "effective":
                        path.resolve()
                        == stage3_root.resolve(),
                }
                for path in sibling_input_dirs
            ],
        "filesystem_unchanged":
            filesystem_unchanged,
        "inventory":
            inventory,
    }

    write_evidence(
        report,
        inventory,
    )

    print(
        "JSON:",
        rel_or_abs(EVIDENCE_JSON),
    )
    print(
        "CSV: ",
        rel_or_abs(EVIDENCE_CSV),
    )

    print()
    print("10. RESULT")
    print("-" * 120)

    structural_ok = all(
        (
            hash_gates_ok,
            len(calls) == 1,
            stage3_root.is_dir(),
            len(unresolved_dispatches) == 0,
            filesystem_unchanged,
        )
    )

    print(
        "P1-06X13 hashes preserved:",
        hash_gates_ok,
    )
    print(
        "Stage-3 runtime root resolved:",
        len(calls) == 1
        and stage3_root.is_dir(),
    )
    print(
        "Real dispatcher worklist fully inventoried:",
        len(unresolved_dispatches) == 0,
    )
    print(
        "Audit was non-destructive:",
        filesystem_unchanged,
    )
    print(
        "Stage-3 xml_parser.py SHA256:",
        discovered_hashes[
            "modules/xml_parser.py"
        ],
    )
    print(
        "Stage-4 chunking.py SHA256:",
        discovered_hashes[
            "modules/chunking.py"
        ],
    )

    if structural_ok:
        print(
            "P1-07A: PREFLIGHT COMPLETE — "
            "no production execution or patch performed."
        )
        return 0

    print(
        "P1-07A: HARNESS/BOUNDARY FAILURE — "
        "do not launch Stage 3 yet."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
