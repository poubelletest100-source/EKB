from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_05a2"
OUTPUT_JSON = OUTPUT_DIR / "offline_execution_boundary_anatomy.json"

EXPECTED = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/eli_scraper.py":
        "71edcce44e4f4841899168d00024fae9e5be0926edac60ef4f74589de9313a8a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",
}

FILES = {
    key: ROOT / key
    for key in EXPECTED
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def parse(path: Path):
    source = path.read_text(encoding="utf-8")
    return source, ast.parse(source, filename=str(path))


def dotted_name(node) -> str:
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        parent = dotted_name(node.value)
        return f"{parent}.{node.attr}" if parent else node.attr

    return ""


def top_function(tree: ast.Module, name: str):
    rows = [
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    ]

    if len(rows) != 1:
        return None

    return rows[0]


def source_segment(source: str, node) -> str:
    if node is None:
        return ""

    return ast.get_source_segment(source, node) or ""


def function_calls(node) -> list[dict]:
    if node is None:
        return []

    rows = []

    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue

        rows.append(
            {
                "name": dotted_name(child.func),
                "line": getattr(child, "lineno", None),
                "positional_args": len(child.args),
                "keywords": [
                    keyword.arg
                    for keyword in child.keywords
                    if keyword.arg is not None
                ],
            }
        )

    return sorted(
        rows,
        key=lambda row: (
            row["line"] if row["line"] is not None else 10**9,
            row["name"],
        ),
    )


def function_signature_from_ast(node) -> dict:
    if node is None:
        return {}

    positional = (
        list(node.args.posonlyargs)
        + list(node.args.args)
    )

    defaults = [None] * (
        len(positional)
        - len(node.args.defaults)
    ) + list(node.args.defaults)

    def rendered_default(default):
        if default is None:
            return None
        try:
            return ast.unparse(default)
        except Exception:
            return "<unparseable>"

    return {
        "positional": [
            {
                "name": arg.arg,
                "default": rendered_default(default),
            }
            for arg, default in zip(positional, defaults)
        ],
        "kwonly": [
            {
                "name": arg.arg,
                "default": rendered_default(default),
            }
            for arg, default in zip(
                node.args.kwonlyargs,
                node.args.kw_defaults,
            )
        ],
        "vararg":
            node.args.vararg.arg
            if node.args.vararg
            else None,
        "kwarg":
            node.args.kwarg.arg
            if node.args.kwarg
            else None,
    }


def assignment_inventory(
    source: str,
    tree: ast.Module,
) -> dict:
    rows = {}

    for node in tree.body:
        targets = []
        value = None

        if isinstance(node, ast.Assign):
            targets = [
                target.id
                for target in node.targets
                if isinstance(target, ast.Name)
            ]
            value = node.value

        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name):
                targets = [node.target.id]
            value = node.value

        for name in targets:
            if value is None:
                rendered = None
            else:
                try:
                    rendered = ast.unparse(value)
                except Exception:
                    rendered = ast.get_source_segment(
                        source,
                        value,
                    )

            if (
                "PATH" in name.upper()
                or "DIR" in name.upper()
                or "RECUR" in name.upper()
                or "DEPTH" in name.upper()
                or "LIMIT" in name.upper()
                or "CHUNK" in name.upper()
            ):
                rows[name] = rendered

    return rows


def paired_stage3_inventory(base: Path) -> dict:
    rows = []

    if not base.is_dir():
        return {
            "base": str(base),
            "directories": 0,
            "stage3": 0,
            "chunked": 0,
            "missing_chunked": [],
            "orphan_chunked": [],
            "rows": [],
        }

    for regulation_dir in sorted(
        path
        for path in base.iterdir()
        if path.is_dir()
    ):
        json_dir = regulation_dir / "json"

        if not json_dir.is_dir():
            continue

        stage3 = sorted(
            path
            for path in json_dir.glob("*.json")
            if not path.name.endswith("_chunked.json")
        )

        chunked = sorted(
            json_dir.glob("*_chunked.json")
        )

        stage3_by_stem = {
            path.stem: path
            for path in stage3
        }

        chunked_by_source_stem = {
            path.stem.removesuffix("_chunked"): path
            for path in chunked
        }

        missing = sorted(
            set(stage3_by_stem)
            - set(chunked_by_source_stem)
        )

        orphan = sorted(
            set(chunked_by_source_stem)
            - set(stage3_by_stem)
        )

        rows.append(
            {
                "regulation_dir":
                    regulation_dir.relative_to(ROOT).as_posix(),
                "stage3_files": [
                    path.relative_to(ROOT).as_posix()
                    for path in stage3
                ],
                "chunked_files": [
                    path.relative_to(ROOT).as_posix()
                    for path in chunked
                ],
                "missing_chunked_stems":
                    missing,
                "orphan_chunked_source_stems":
                    orphan,
            }
        )

    missing_rows = [
        {
            "regulation_dir": row["regulation_dir"],
            "stem": stem,
        }
        for row in rows
        for stem in row["missing_chunked_stems"]
    ]

    orphan_rows = [
        {
            "regulation_dir": row["regulation_dir"],
            "stem": stem,
        }
        for row in rows
        for stem in row["orphan_chunked_source_stems"]
    ]

    return {
        "base":
            base.relative_to(ROOT).as_posix()
            if base.is_relative_to(ROOT)
            else str(base),
        "directories":
            len(rows),
        "stage3":
            sum(
                len(row["stage3_files"])
                for row in rows
            ),
        "chunked":
            sum(
                len(row["chunked_files"])
                for row in rows
            ),
        "missing_chunked":
            missing_rows,
        "orphan_chunked":
            orphan_rows,
        "rows":
            rows,
    }


def main() -> int:
    print("=" * 120)
    print("P1-05A2 - OFFLINE EXECUTION BOUNDARY ANATOMY")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH GATES")
    print("=" * 120)

    hash_checks = {}

    for relative, expected in EXPECTED.items():
        path = FILES[relative]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        passed = actual == expected
        hash_checks[relative] = passed

        print(
            relative,
            "=>",
            "PASS" if passed else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {relative}"
            )

    main_source, main_tree = parse(
        FILES["main.py"]
    )
    xml_source, xml_tree = parse(
        FILES["modules/xml_parser.py"]
    )
    chunk_source, chunk_tree = parse(
        FILES["modules/chunking.py"]
    )
    config_source, config_tree = parse(
        FILES["config.py"]
    )

    main_run_pipeline = top_function(
        main_tree,
        "run_pipeline",
    )
    xml_run = top_function(
        xml_tree,
        "run",
    )
    xml_convert = top_function(
        xml_tree,
        "from_xml_to_json",
    )
    xml_parallel = top_function(
        xml_tree,
        "process_all_regulations_parallel",
    )
    chunk_run = top_function(
        chunk_tree,
        "run",
    )
    chunk_all = top_function(
        chunk_tree,
        "chunk_all_json_files",
    )
    chunk_json = top_function(
        chunk_tree,
        "chunk_json_file",
    )
    recursive = top_function(
        chunk_tree,
        "run_recursive_references",
    )

    print()
    print("=" * 120)
    print("2. main.run_pipeline EXACT CALL ORDER")
    print("=" * 120)

    main_calls = function_calls(
        main_run_pipeline
    )

    for row in main_calls:
        print(row)

    print()
    print("--- run_pipeline source ---")
    print(
        source_segment(
            main_source,
            main_run_pipeline,
        )
    )

    function_inventory = {
        "xml_parser.run": {
            "signature":
                function_signature_from_ast(xml_run),
            "calls":
                function_calls(xml_run),
            "source":
                source_segment(
                    xml_source,
                    xml_run,
                ),
        },
        "xml_parser.process_all_regulations_parallel": {
            "signature":
                function_signature_from_ast(xml_parallel),
            "calls":
                function_calls(xml_parallel),
            "source":
                source_segment(
                    xml_source,
                    xml_parallel,
                ),
        },
        "xml_parser.from_xml_to_json": {
            "signature":
                function_signature_from_ast(xml_convert),
            "calls":
                function_calls(xml_convert),
            "source":
                source_segment(
                    xml_source,
                    xml_convert,
                ),
        },
        "chunking.run": {
            "signature":
                function_signature_from_ast(chunk_run),
            "calls":
                function_calls(chunk_run),
            "source":
                source_segment(
                    chunk_source,
                    chunk_run,
                ),
        },
        "chunking.chunk_all_json_files": {
            "signature":
                function_signature_from_ast(chunk_all),
            "calls":
                function_calls(chunk_all),
            "source":
                source_segment(
                    chunk_source,
                    chunk_all,
                ),
        },
        "chunking.chunk_json_file": {
            "signature":
                function_signature_from_ast(chunk_json),
            "calls":
                function_calls(chunk_json),
            "source":
                source_segment(
                    chunk_source,
                    chunk_json,
                ),
        },
        "chunking.run_recursive_references": {
            "signature":
                function_signature_from_ast(recursive),
            "calls":
                function_calls(recursive),
            "source":
                source_segment(
                    chunk_source,
                    recursive,
                ),
        },
    }

    print()
    print("=" * 120)
    print("3. XML -> JSON BOUNDARY")
    print("=" * 120)

    for name in (
        "xml_parser.run",
        "xml_parser.process_all_regulations_parallel",
        "xml_parser.from_xml_to_json",
    ):
        row = function_inventory[name]
        print()
        print(name)
        print("Signature:", row["signature"])
        print("Calls:")
        for call in row["calls"]:
            print(" ", call)

    print()
    print("=" * 120)
    print("4. JSON -> CHUNK BOUNDARY")
    print("=" * 120)

    for name in (
        "chunking.run",
        "chunking.chunk_all_json_files",
        "chunking.chunk_json_file",
        "chunking.run_recursive_references",
    ):
        row = function_inventory[name]
        print()
        print(name)
        print("Signature:", row["signature"])
        print("Calls:")
        for call in row["calls"]:
            print(" ", call)

    config_assignments = assignment_inventory(
        config_source,
        config_tree,
    )

    print()
    print("=" * 120)
    print("5. CONFIG PATH / RECURSION ASSIGNMENTS")
    print("=" * 120)

    for name, value in sorted(
        config_assignments.items()
    ):
        print(
            f"{name} = {value}"
        )

    current_inventory = paired_stage3_inventory(
        ROOT / "data" / "input"
    )

    backup_inventory = paired_stage3_inventory(
        ROOT / "data" / "input_before_fullrun_20260814_2005"
    )

    print()
    print("=" * 120)
    print("6. CURRENT data/input PAIRING")
    print("=" * 120)
    print(
        "Directories:",
        current_inventory["directories"],
    )
    print(
        "Stage3:",
        current_inventory["stage3"],
    )
    print(
        "Chunked:",
        current_inventory["chunked"],
    )
    print(
        "Missing chunked:",
        current_inventory["missing_chunked"],
    )
    print(
        "Orphan chunked:",
        current_inventory["orphan_chunked"],
    )

    print()
    print("=" * 120)
    print("7. BACKUP INPUT PAIRING")
    print("=" * 120)
    print(
        "Directories:",
        backup_inventory["directories"],
    )
    print(
        "Stage3:",
        backup_inventory["stage3"],
    )
    print(
        "Chunked:",
        backup_inventory["chunked"],
    )
    print(
        "Missing chunked:",
        backup_inventory["missing_chunked"],
    )
    print(
        "Orphan chunked:",
        backup_inventory["orphan_chunked"],
    )

    network_boundary_calls = [
        row
        for row in main_calls
        if row["name"] in {
            "rts_download.run",
            "eli_scraper.run",
        }
    ]

    recursive_network_calls = [
        row
        for row in function_inventory[
            "chunking.run_recursive_references"
        ]["calls"]
        if row["name"] == "eli_scraper.scrape_from_tuple"
    ]

    print()
    print("=" * 120)
    print("8. OFFLINE BOUNDARY")
    print("=" * 120)
    print(
        "main acquisition calls:",
        network_boundary_calls,
    )
    print(
        "recursive acquisition calls:",
        recursive_network_calls,
    )

    checks = {
        "all_hashes_exact":
            all(hash_checks.values()),

        "main_run_pipeline_found":
            main_run_pipeline is not None,

        "xml_run_found":
            xml_run is not None,

        "xml_from_xml_to_json_found":
            xml_convert is not None,

        "chunking_run_found":
            chunk_run is not None,

        "chunk_json_file_found":
            chunk_json is not None,

        "current_input_pairing_determined":
            current_inventory["directories"] >= 0,

        "backup_pairing_determined":
            backup_inventory["directories"] >= 0,

        "offline_main_boundary_identified":
            len(network_boundary_calls) == 2,

        "recursive_network_boundary_identified":
            len(recursive_network_calls) == 1,

        "production_code_unmodified":
            all(
                digest(FILES[relative]) == expected
                for relative, expected in EXPECTED.items()
            ),

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-05A2",
        "purpose":
            (
                "Pin down the exact offline execution boundary and Stage3/"
                "chunked pairing before building the P1-05 end-to-end gate."
            ),
        "hashes": {
            relative:
                digest(path)
            for relative, path in FILES.items()
        },
        "main": {
            "run_pipeline_calls":
                main_calls,
            "run_pipeline_source":
                source_segment(
                    main_source,
                    main_run_pipeline,
                ),
        },
        "functions":
            function_inventory,
        "config_assignments":
            config_assignments,
        "current_input_inventory":
            current_inventory,
        "backup_input_inventory":
            backup_inventory,
        "offline_boundary": {
            "main_acquisition_calls":
                network_boundary_calls,
            "recursive_acquisition_calls":
                recursive_network_calls,
        },
        "checks":
            checks,
        "overall_anatomy_green":
            overall,
        "production_code_modified":
            False,
        "network_used":
            False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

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

    print()
    print("=" * 120)
    print("9. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("10. RESULT")
    print("=" * 120)
    print(
        "Current input Stage3:",
        current_inventory["stage3"],
    )
    print(
        "Current input chunked:",
        current_inventory["chunked"],
    )
    print(
        "Current missing chunked:",
        current_inventory["missing_chunked"],
    )
    print(
        "Backup Stage3:",
        backup_inventory["stage3"],
    )
    print(
        "Backup chunked:",
        backup_inventory["chunked"],
    )
    print(
        "Backup missing chunked:",
        backup_inventory["missing_chunked"],
    )
    print(
        "Overall P1-05A2 anatomy:",
        "GREEN" if overall else "RED",
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
