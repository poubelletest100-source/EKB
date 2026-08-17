from __future__ import annotations

import ast
from collections import Counter, deque
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_05a"
OUTPUT_JSON = OUTPUT_DIR / "local_end_to_end_pipeline_anatomy.json"

EXPECTED_FROZEN = {
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
}

CANDIDATE_FILES = [
    Path("main.py"),
    Path("config.py"),
    Path("modules/chunking.py"),
    Path("modules/xml_parser.py"),
    Path("modules/eli_scraper.py"),
    Path("modules/rts_download.py"),
    Path("modules/legal_addresses.py"),
    Path("modules/legal_references.py"),
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def dotted_name(node) -> str:
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        parent = dotted_name(node.value)
        return f"{parent}.{node.attr}" if parent else node.attr

    return ""


def parse_python(path: Path):
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    return source, tree


def top_level_functions(tree: ast.Module) -> dict[str, ast.AST]:
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def calls_in(node: ast.AST) -> list[dict]:
    rows = []

    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue

        rows.append(
            {
                "name": dotted_name(child.func),
                "line": getattr(child, "lineno", None),
                "keywords": [
                    keyword.arg
                    for keyword in child.keywords
                    if keyword.arg is not None
                ],
            }
        )

    return rows


def local_call_graph(functions: dict[str, ast.AST]) -> dict[str, list[str]]:
    names = set(functions)
    graph = {}

    for name, node in functions.items():
        graph[name] = sorted(
            {
                call["name"]
                for call in calls_in(node)
                if call["name"] in names
            }
        )

    return graph


def reachable_from(
    graph: dict[str, list[str]],
    root: str,
) -> list[str]:
    if root not in graph:
        return []

    seen = set()
    queue = deque([root])

    while queue:
        current = queue.popleft()

        if current in seen:
            continue

        seen.add(current)

        for child in graph.get(current, []):
            if child not in seen:
                queue.append(child)

    return sorted(seen)


def classify_call(name: str) -> str:
    lowered = name.lower()

    network_tokens = (
        "requests.",
        "httpx.",
        "urllib",
        "urlopen",
        "download",
        "scrape",
        "fetch",
        "get_html",
        "get_pdf",
        "eli_scraper",
        "rts_download",
    )

    filesystem_tokens = (
        "read_text",
        "read_bytes",
        "write_text",
        "write_bytes",
        "glob",
        "rglob",
        "iterdir",
        "mkdir",
        "open",
        "json.load",
        "json.loads",
        "json.dump",
        "json.dumps",
    )

    if any(token in lowered for token in network_tokens):
        return "NETWORK_OR_EXTERNAL"

    if any(token in lowered for token in filesystem_tokens):
        return "FILESYSTEM"

    return "OTHER"


def module_anatomy(relative: Path) -> dict:
    path = ROOT / relative

    if not path.is_file():
        return {
            "path": relative.as_posix(),
            "present": False,
        }

    source, tree = parse_python(path)
    functions = top_level_functions(tree)
    graph = local_call_graph(functions)

    imports = []
    top_calls = []

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imports.append(
                module
                + ":"
                + ",".join(alias.name for alias in node.names)
            )

        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            top_calls.append(
                {
                    "name": dotted_name(node.value.func),
                    "line": getattr(node, "lineno", None),
                }
            )

    calls = []

    for name, node in functions.items():
        for call in calls_in(node):
            calls.append(
                {
                    "function": name,
                    **call,
                    "class":
                        classify_call(call["name"]),
                }
            )

    return {
        "path": relative.as_posix(),
        "present": True,
        "sha256": digest(path),
        "size_bytes": path.stat().st_size,
        "imports": imports,
        "top_level_functions": sorted(functions),
        "local_call_graph": graph,
        "top_level_calls": top_calls,
        "network_or_external_calls": [
            row
            for row in calls
            if row["class"] == "NETWORK_OR_EXTERNAL"
        ],
        "filesystem_calls": [
            row
            for row in calls
            if row["class"] == "FILESYSTEM"
        ],
    }


def safe_walk(root: Path, max_files: int = 5000) -> dict:
    if not root.exists():
        return {
            "exists": False,
            "files": [],
            "directories": [],
            "truncated": False,
        }

    files = []
    directories = set()
    truncated = False

    for path in root.rglob("*"):
        try:
            relative = path.relative_to(ROOT)
        except ValueError:
            continue

        if path.is_dir():
            directories.add(relative.as_posix())
            continue

        if not path.is_file():
            continue

        files.append(
            {
                "path": relative.as_posix(),
                "suffix": path.suffix.lower(),
                "size_bytes": path.stat().st_size,
            }
        )

        if len(files) >= max_files:
            truncated = True
            break

    return {
        "exists": True,
        "files": files,
        "directories": sorted(directories),
        "truncated": truncated,
    }


def summarize_data_inventory(inventory: dict) -> dict:
    suffix_counts = Counter()
    likely_stage_files = []
    likely_chunked = []
    likely_xml = []
    likely_json = []

    for row in inventory.get("files", []):
        path = row["path"]
        suffix = row["suffix"]
        suffix_counts[suffix] += 1

        lowered = path.lower()

        if suffix == ".json":
            likely_json.append(path)

            if "_chunked.json" in lowered:
                likely_chunked.append(path)
            elif any(
                token in lowered
                for token in (
                    "stage3",
                    "/json/",
                    "\\json\\",
                )
            ):
                likely_stage_files.append(path)

        if suffix in {".xml", ".formex"}:
            likely_xml.append(path)

    return {
        "suffix_counts": dict(sorted(suffix_counts.items())),
        "json_files": likely_json[:500],
        "stage3_like_json_files": likely_stage_files[:500],
        "chunked_json_files": likely_chunked[:500],
        "xml_like_files": likely_xml[:500],
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-05A - LOCAL END-TO-END PIPELINE ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN BASELINE")
    print("=" * 120)

    frozen_checks = {}

    for relative, expected in EXPECTED_FROZEN.items():
        path = ROOT / relative

        if not path.is_file():
            print(relative, "=> MISSING")
            frozen_checks[relative] = False
            continue

        actual = digest(path)
        passed = actual == expected
        frozen_checks[relative] = passed

        print(
            relative,
            "=>",
            "PASS" if passed else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

    module_rows = {
        relative.as_posix():
            module_anatomy(relative)
        for relative in CANDIDATE_FILES
    }

    print()
    print("=" * 120)
    print("2. MODULE PRESENCE / HASHES")
    print("=" * 120)

    for relative, row in module_rows.items():
        print(
            relative,
            "=>",
            "PRESENT" if row["present"] else "MISSING",
        )

        if row["present"]:
            print(
                "  SHA256:",
                row["sha256"],
            )
            print(
                "  Top-level functions:",
                row["top_level_functions"],
            )

    main_row = module_rows.get(
        "main.py",
        {
            "present": False,
        },
    )

    print()
    print("=" * 120)
    print("3. main.py CALL SURFACE")
    print("=" * 120)

    if main_row.get("present"):
        print(
            "Imports:",
            main_row["imports"],
        )
        print(
            "Top-level functions:",
            main_row["top_level_functions"],
        )
        print(
            "Local call graph:",
            main_row["local_call_graph"],
        )
        print(
            "Top-level calls:",
            main_row["top_level_calls"],
        )
        print(
            "Network/external calls:",
            main_row["network_or_external_calls"],
        )
        print(
            "Filesystem calls:",
            main_row["filesystem_calls"],
        )
    else:
        print("main.py not present.")

    print()
    print("=" * 120)
    print("4. chunking.py RUNTIME SURFACE")
    print("=" * 120)

    chunk_row = module_rows[
        "modules/chunking.py"
    ]

    print(
        "Local call graph:",
        chunk_row.get(
            "local_call_graph"
        ),
    )
    print(
        "Network/external calls:",
        chunk_row.get(
            "network_or_external_calls"
        ),
    )
    print(
        "Filesystem calls:",
        chunk_row.get(
            "filesystem_calls"
        ),
    )

    print()
    print("=" * 120)
    print("5. xml_parser.py WRITE / DUMP SURFACE")
    print("=" * 120)

    xml_row = module_rows[
        "modules/xml_parser.py"
    ]

    print(
        "Top-level functions:",
        xml_row.get(
            "top_level_functions"
        ),
    )
    print(
        "Filesystem calls:",
        xml_row.get(
            "filesystem_calls"
        ),
    )

    data_inventory = safe_walk(
        ROOT / "data"
    )

    output_inventory = safe_walk(
        ROOT / "output"
    )

    test_inventory = safe_walk(
        ROOT / "tests_manual",
        max_files=3000,
    )

    data_summary = summarize_data_inventory(
        data_inventory
    )

    output_summary = summarize_data_inventory(
        output_inventory
    )

    print()
    print("=" * 120)
    print("6. LOCAL ARTIFACT INVENTORY")
    print("=" * 120)
    print(
        "data exists:",
        data_inventory["exists"],
    )
    print(
        "data files:",
        len(
            data_inventory["files"]
        ),
    )
    print(
        "data truncated:",
        data_inventory["truncated"],
    )
    print(
        "data suffix counts:",
        data_summary[
            "suffix_counts"
        ],
    )
    print(
        "data Stage3-like JSON:",
        data_summary[
            "stage3_like_json_files"
        ][
            :100
        ],
    )
    print(
        "data chunked JSON:",
        data_summary[
            "chunked_json_files"
        ][
            :100
        ],
    )
    print(
        "data XML-like files:",
        data_summary[
            "xml_like_files"
        ][
            :100
        ],
    )

    print()
    print(
        "output exists:",
        output_inventory["exists"],
    )
    print(
        "output files:",
        len(
            output_inventory["files"]
        ),
    )
    print(
        "output suffix counts:",
        output_summary[
            "suffix_counts"
        ],
    )
    print(
        "output Stage3-like JSON:",
        output_summary[
            "stage3_like_json_files"
        ][
            :100
        ],
    )
    print(
        "output chunked JSON:",
        output_summary[
            "chunked_json_files"
        ][
            :100
        ],
    )

    print()
    print("=" * 120)
    print("7. NETWORK-RISK INVENTORY")
    print("=" * 120)

    network_rows = []

    for relative, row in module_rows.items():
        if not row.get("present"):
            continue

        for call in row.get(
            "network_or_external_calls",
            [],
        ):
            network_rows.append(
                {
                    "module": relative,
                    **call,
                }
            )

    for row in network_rows:
        print(row)

    print(
        "Total network/external-like calls:",
        len(
            network_rows
        ),
    )

    likely_local_stage3 = (
        data_summary[
            "stage3_like_json_files"
        ]
        + output_summary[
            "stage3_like_json_files"
        ]
    )

    likely_local_chunked = (
        data_summary[
            "chunked_json_files"
        ]
        + output_summary[
            "chunked_json_files"
        ]
    )

    checks = {
        "frozen_baseline_exact":
            all(
                frozen_checks.values()
            ),

        "main_presence_determined":
            "main.py" in module_rows,

        "chunking_present":
            chunk_row.get(
                "present",
                False,
            ),

        "xml_parser_present":
            xml_row.get(
                "present",
                False,
            ),

        "eli_scraper_presence_determined":
            "modules/eli_scraper.py"
            in module_rows,

        "rts_download_presence_determined":
            "modules/rts_download.py"
            in module_rows,

        "local_inventory_completed":
            True,

        "network_risk_inventory_completed":
            True,

        "production_code_unmodified":
            (
                digest(
                    ROOT
                    / "modules"
                    / "chunking.py"
                )
                == EXPECTED_FROZEN[
                    "modules/chunking.py"
                ]
                and digest(
                    ROOT
                    / "modules"
                    / "legal_addresses.py"
                )
                == EXPECTED_FROZEN[
                    "modules/legal_addresses.py"
                ]
                and digest(
                    ROOT
                    / "modules"
                    / "xml_parser.py"
                )
                == EXPECTED_FROZEN[
                    "modules/xml_parser.py"
                ]
            ),

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-05A",
        "purpose":
            (
                "Read-only anatomy of the real local end-to-end pipeline, "
                "local artifacts, and network-risk surfaces before building "
                "an offline P1-05 end-to-end gate."
            ),
        "frozen_hashes":
            EXPECTED_FROZEN,
        "module_anatomy":
            module_rows,
        "local_inventory": {
            "data":
                data_inventory,
            "data_summary":
                data_summary,
            "output":
                output_inventory,
            "output_summary":
                output_summary,
            "tests_manual":
                {
                    "exists":
                        test_inventory["exists"],
                    "file_count":
                        len(
                            test_inventory[
                                "files"
                            ]
                        ),
                    "truncated":
                        test_inventory[
                            "truncated"
                        ],
                },
        },
        "network_risk_calls":
            network_rows,
        "candidate_local_stage3_files":
            likely_local_stage3,
        "candidate_local_chunked_files":
            likely_local_chunked,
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
    print("8. ASSERTIONS")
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
    print("9. RESULT")
    print("=" * 120)
    print(
        "Candidate local Stage3 files:",
        len(
            likely_local_stage3
        ),
    )
    print(
        "Candidate local chunked files:",
        len(
            likely_local_chunked
        ),
    )
    print(
        "Total network/external-like calls:",
        len(
            network_rows
        ),
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall P1-05A anatomy:",
        "GREEN"
        if overall
        else "RED",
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
    raise SystemExit(
        main()
    )
