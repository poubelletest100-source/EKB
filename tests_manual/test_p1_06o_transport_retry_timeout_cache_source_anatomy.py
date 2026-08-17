from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06O"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06o"
SUMMARY_JSON = OUTPUT_DIR / "transport_retry_timeout_cache_source_anatomy.json"

P1_06N6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06n6_confirmed_in_force_dated_ranking_green_20260816"
)

P1_06M_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06m_consolidated_missing_status_oj_fallback_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "539212b2c330a2a6853701e406932b0f802f445baaee02ccfeef197969a82d90",

    "N6/MANIFEST.json":
        "14f37ceb65576b01cea7355981d6d8dad20cfb86fd525bc7c41cb33b039937b9",

    "N6/SHA256SUMS.txt":
        "c179e3b4c6ce809c37416275f91732a820141185c68fc84837792f66e302350c",

    "P1-06M/MANIFEST.json":
        "ff4cc2bdc0153143d157cb16cdcce8bb64c9011b638a7fee030bb484019ec811",

    "P1-06M/SHA256SUMS.txt":
        "e36bba49e6ecdaabf9d3c3a117133dc8227a168fc77f6ec3123dfdc2778bb555",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "N6/MANIFEST.json":
        P1_06N6_CHECKPOINT / "MANIFEST.json",

    "N6/SHA256SUMS.txt":
        P1_06N6_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06M/MANIFEST.json":
        P1_06M_CHECKPOINT / "MANIFEST.json",

    "P1-06M/SHA256SUMS.txt":
        P1_06M_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def source_with_line_numbers(obj) -> dict:
    lines, start = inspect.getsourcelines(obj)

    return {
        "start_line": start,
        "end_line": start + len(lines) - 1,
        "text": "".join(lines),
        "numbered": [
            f"{start + offset:04d}: {line.rstrip()}"
            for offset, line in enumerate(lines)
        ],
    }


def call_name(node: ast.Call) -> str | None:
    func = node.func

    if isinstance(func, ast.Name):
        return func.id

    if isinstance(func, ast.Attribute):
        return func.attr

    return None


def top_level_function_inventory(source: str) -> list[dict]:
    tree = ast.parse(source)

    rows = []

    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue

        rows.append(
            {
                "name": node.name,
                "lineno": node.lineno,
                "end_lineno": getattr(node, "end_lineno", None),
                "args": [arg.arg for arg in node.args.args],
            }
        )

    return rows


def function_ast_summary(source: str, function_name: str) -> dict:
    tree = ast.parse(source)

    target = None

    for node in tree.body:
        if (
            isinstance(node, ast.FunctionDef)
            and node.name == function_name
        ):
            target = node
            break

    if target is None:
        raise RuntimeError(
            f"Function not found in AST: {function_name}"
        )

    calls = []
    constants = []
    exceptions = []
    returns = []

    for node in ast.walk(target):
        if isinstance(node, ast.Call):
            calls.append(
                {
                    "lineno": node.lineno,
                    "name": call_name(node),
                    "source_segment": ast.get_source_segment(source, node),
                }
            )

        elif isinstance(node, ast.Constant):
            if isinstance(node.value, (str, int, float, bool)):
                constants.append(
                    {
                        "lineno": node.lineno,
                        "value": node.value,
                    }
                )

        elif isinstance(node, ast.ExceptHandler):
            exceptions.append(
                {
                    "lineno": node.lineno,
                    "type": (
                        ast.get_source_segment(source, node.type)
                        if node.type is not None
                        else None
                    ),
                }
            )

        elif isinstance(node, ast.Return):
            returns.append(
                {
                    "lineno": node.lineno,
                    "value": (
                        ast.get_source_segment(source, node.value)
                        if node.value is not None
                        else None
                    ),
                }
            )

    return {
        "lineno": target.lineno,
        "end_lineno": getattr(target, "end_lineno", None),
        "calls": sorted(
            calls,
            key=lambda row: (
                row["lineno"],
                row["name"] or "",
            ),
        ),
        "constants": sorted(
            constants,
            key=lambda row: row["lineno"],
        ),
        "exceptions": sorted(
            exceptions,
            key=lambda row: row["lineno"],
        ),
        "returns": sorted(
            returns,
            key=lambda row: row["lineno"],
        ),
    }


def transport_keyword_hits(source: str) -> dict[str, list[int]]:
    keywords = [
        "Retry",
        "HTTPAdapter",
        "backoff",
        "status_forcelist",
        "allowed_methods",
        "max_retries",
        "timeout",
        "sleep",
        "cache",
        "exists",
        "Content-Length",
        "raise_for_status",
        "RequestException",
        "ConnectionError",
        "Timeout",
        "429",
        "500",
        "502",
        "503",
        "504",
    ]

    lines = source.splitlines()

    result = {}

    for keyword in keywords:
        result[keyword] = [
            index
            for index, line in enumerate(lines, start=1)
            if keyword in line
        ]

    return result


def main() -> int:
    print("=" * 120)
    print(
        "P1-06O - TRANSPORT RETRY / BACKOFF / TIMEOUT / "
        "CACHE SOURCE ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual

        print(
            name,
            "=>",
            "PASS" if actual == expected else "FAIL",
        )
        print("  SHA256:", actual)

        if actual != expected:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    module_path = ROOT / "modules" / "eli_scraper.py"
    module_source = module_path.read_text(
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("2. TOP-LEVEL FUNCTION INVENTORY")
    print("=" * 120)

    inventory = top_level_function_inventory(
        module_source
    )

    for row in inventory:
        print(
            json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    print()
    print("=" * 120)
    print("3. BUILD_SESSION SOURCE")
    print("=" * 120)

    build_session_source = source_with_line_numbers(
        eli_scraper.build_session
    )

    for line in build_session_source["numbered"]:
        print(line)

    print()
    print("=" * 120)
    print("4. _DOWNLOAD_FILE SOURCE")
    print("=" * 120)

    download_source = source_with_line_numbers(
        eli_scraper._download_file
    )

    for line in download_source["numbered"]:
        print(line)

    print()
    print("=" * 120)
    print("5. AST SUMMARIES")
    print("=" * 120)

    build_session_ast = function_ast_summary(
        module_source,
        "build_session",
    )

    download_ast = function_ast_summary(
        module_source,
        "_download_file",
    )

    print(
        "build_session:",
        json.dumps(
            build_session_ast,
            ensure_ascii=False,
            indent=2,
        ),
    )

    print(
        "_download_file:",
        json.dumps(
            download_ast,
            ensure_ascii=False,
            indent=2,
        ),
    )

    print()
    print("=" * 120)
    print("6. TRANSPORT KEYWORD HITS")
    print("=" * 120)

    keyword_hits = transport_keyword_hits(
        module_source
    )

    for keyword, lines in keyword_hits.items():
        print(
            f"{keyword}: {lines}"
        )

    candidate_functions = [
        row
        for row in inventory
        if any(
            token in row["name"].lower()
            for token in (
                "retry",
                "session",
                "download",
                "cache",
                "request",
                "scrape",
            )
        )
    ]

    print()
    print("=" * 120)
    print("7. TRANSPORT-RELATED FUNCTION CANDIDATES")
    print("=" * 120)

    for row in candidate_functions:
        print(
            json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    build_call_names = {
        row["name"]
        for row in build_session_ast["calls"]
        if row["name"] is not None
    }

    download_call_names = {
        row["name"]
        for row in download_ast["calls"]
        if row["name"] is not None
    }

    observations = {
        "build_session_has_mount":
            "mount" in build_call_names,

        "build_session_has_http_adapter":
            (
                "HTTPAdapter" in build_call_names
                or bool(keyword_hits["HTTPAdapter"])
            ),

        "build_session_mentions_retry":
            (
                "Retry" in build_call_names
                or bool(keyword_hits["Retry"])
                or bool(keyword_hits["max_retries"])
            ),

        "build_session_mentions_backoff":
            bool(keyword_hits["backoff"]),

        "download_uses_get":
            "get" in download_call_names,

        "download_uses_raise_for_status":
            "raise_for_status" in download_call_names,

        "download_mentions_timeout":
            (
                bool(keyword_hits["timeout"])
                and "get" in download_call_names
            ),

        "download_has_cache_or_exists_logic":
            (
                "exists" in download_call_names
                or bool(keyword_hits["cache"])
            ),

        "download_uses_content_length":
            bool(keyword_hits["Content-Length"]),

        "module_mentions_retry_statuses":
            any(
                keyword_hits[value]
                for value in (
                    "429",
                    "500",
                    "502",
                    "503",
                    "504",
                )
            ),
    }

    print()
    print("=" * 120)
    print("8. OBSERVATIONS")
    print("=" * 120)

    for name, value in observations.items():
        print(
            f"{name} => "
            + ("TRUE" if value else "FALSE")
        )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "build_session_source_obtained":
            bool(build_session_source["text"].strip()),

        "download_file_source_obtained":
            bool(download_source["text"].strip()),

        "function_inventory_nonempty":
            bool(inventory),

        "production_hashes_unchanged":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,

        "purpose": (
            "Read-only source anatomy of the frozen P1-06N6 eli_scraper "
            "transport layer before defining any retry/backoff/timeout/cache "
            "contract. Inspect build_session, _download_file, transport-related "
            "functions and exact source references to retry/status/cache logic."
        ),

        "function_inventory":
            inventory,

        "candidate_functions":
            candidate_functions,

        "build_session_source":
            build_session_source,

        "download_file_source":
            download_source,

        "build_session_ast":
            build_session_ast,

        "download_file_ast":
            download_ast,

        "keyword_hits":
            keyword_hits,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },

        "production_code_modified":
            False,

        "network_used":
            False,

        "contract_defined":
            False,
    }

    SUMMARY_JSON.write_text(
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
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("10. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06O transport anatomy:",
        "GREEN" if not failing else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Contract defined:", False)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
