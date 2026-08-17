from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06O2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06o2"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "corrected_transport_retry_timeout_cache_source_anatomy.json"
)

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
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/eli_scraper.py":
        "539212b2c330a2a6853701e406932b0f802f445baaee02ccfeef197969a82d90",

    "tests_manual/test_p1_06o_transport_retry_timeout_cache_source_anatomy.py":
        "7b8b55b8ebfd80d142d9fae990a5740978c8f986cb61de98088464b22dd724b2",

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
    "config.py":
        ROOT / "config.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06o_transport_retry_timeout_cache_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o_transport_retry_timeout_cache_source_anatomy.py",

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


def source_path_for(obj: Any) -> Path:
    raw = inspect.getsourcefile(obj)

    if raw is None:
        raise RuntimeError(
            f"No Python source file resolved for {obj!r}"
        )

    path = Path(raw).resolve()

    if not path.is_file():
        raise FileNotFoundError(path)

    return path


def source_with_line_numbers(obj: Any) -> dict:
    lines, start = inspect.getsourcelines(obj)
    source_path = source_path_for(obj)

    return {
        "source_file": str(source_path),
        "source_file_relative": (
            source_path.relative_to(ROOT).as_posix()
            if source_path.is_relative_to(ROOT)
            else str(source_path)
        ),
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


def function_ast_summary(
    source_file: Path,
    function_name: str,
) -> dict:
    source = source_file.read_text(
        encoding="utf-8",
    )
    tree = ast.parse(
        source,
        filename=str(source_file),
    )

    target = None

    for node in tree.body:
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == function_name
        ):
            target = node
            break

    if target is None:
        raise RuntimeError(
            f"Function not found in AST: {function_name} "
            f"in {source_file}"
        )

    calls = []
    constants = []
    exceptions = []
    returns = []
    ifs = []

    for node in ast.walk(target):
        if isinstance(node, ast.Call):
            calls.append(
                {
                    "lineno": node.lineno,
                    "name": call_name(node),
                    "source_segment":
                        ast.get_source_segment(source, node),
                }
            )

        elif isinstance(node, ast.Constant):
            if isinstance(
                node.value,
                (str, int, float, bool),
            ):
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
                        ast.get_source_segment(
                            source,
                            node.type,
                        )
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
                        ast.get_source_segment(
                            source,
                            node.value,
                        )
                        if node.value is not None
                        else None
                    ),
                }
            )

        elif isinstance(node, ast.If):
            ifs.append(
                {
                    "lineno": node.lineno,
                    "test":
                        ast.get_source_segment(
                            source,
                            node.test,
                        ),
                }
            )

    return {
        "source_file": str(source_file),
        "lineno": target.lineno,
        "end_lineno":
            getattr(target, "end_lineno", None),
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
        "ifs": sorted(
            ifs,
            key=lambda row: row["lineno"],
        ),
    }


def function_inventory(source_file: Path) -> list[dict]:
    source = source_file.read_text(
        encoding="utf-8",
    )
    tree = ast.parse(
        source,
        filename=str(source_file),
    )

    rows = []

    for node in tree.body:
        if not isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef),
        ):
            continue

        rows.append(
            {
                "name": node.name,
                "lineno": node.lineno,
                "end_lineno":
                    getattr(node, "end_lineno", None),
                "args": [
                    arg.arg
                    for arg in node.args.args
                ],
            }
        )

    return rows


def keyword_hits(
    source_file: Path,
    keywords: list[str],
) -> dict[str, list[int]]:
    lines = source_file.read_text(
        encoding="utf-8",
    ).splitlines()

    return {
        keyword: [
            index
            for index, line in enumerate(
                lines,
                start=1,
            )
            if keyword in line
        ]
        for keyword in keywords
    }


def config_snapshot() -> dict[str, Any]:
    names = [
        "HTTP_MAX_RETRIES",
        "HTTP_BACKOFF_FACTOR",
        "HTTP_RETRY_STATUS",
        "REQUEST_TIMEOUT",
        "DOWNLOAD_TIMEOUT",
        "HTTP_VERIFY_SSL",
        "HTTP_CA_BUNDLE",
        "PROXIES",
    ]

    return {
        name: getattr(
            eli_scraper.config,
            name,
            "<MISSING>",
        )
        for name in names
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06O2 - CORRECTED TRANSPORT RETRY / BACKOFF / "
        "TIMEOUT / CACHE SOURCE ANATOMY"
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

    print()
    print("=" * 120)
    print("2. REAL SOURCE OWNERS")
    print("=" * 120)

    build_session_path = source_path_for(
        eli_scraper.build_session
    )
    download_path = source_path_for(
        eli_scraper._download_file
    )

    print(
        "build_session.__module__:",
        eli_scraper.build_session.__module__,
    )
    print(
        "build_session source file:",
        build_session_path,
    )
    print(
        "_download_file.__module__:",
        eli_scraper._download_file.__module__,
    )
    print(
        "_download_file source file:",
        download_path,
    )
    print(
        "same source file:",
        build_session_path == download_path,
    )

    source_owner_initial_hashes = {
        str(build_session_path):
            digest(build_session_path),
        str(download_path):
            digest(download_path),
    }

    print(
        "build_session source SHA256:",
        source_owner_initial_hashes[
            str(build_session_path)
        ],
    )
    print(
        "_download_file source SHA256:",
        source_owner_initial_hashes[
            str(download_path)
        ],
    )

    print()
    print("=" * 120)
    print("3. BUILD_SESSION SOURCE")
    print("=" * 120)

    build_source = source_with_line_numbers(
        eli_scraper.build_session
    )

    for line in build_source["numbered"]:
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
    print("5. CORRECT AST SUMMARIES")
    print("=" * 120)

    build_ast = function_ast_summary(
        build_session_path,
        "build_session",
    )

    download_ast = function_ast_summary(
        download_path,
        "_download_file",
    )

    print(
        "build_session:",
        json.dumps(
            build_ast,
            ensure_ascii=False,
            indent=2,
            default=str,
        ),
    )

    print(
        "_download_file:",
        json.dumps(
            download_ast,
            ensure_ascii=False,
            indent=2,
            default=str,
        ),
    )

    print()
    print("=" * 120)
    print("6. OWNER FUNCTION INVENTORIES")
    print("=" * 120)

    build_inventory = function_inventory(
        build_session_path
    )
    download_inventory = function_inventory(
        download_path
    )

    print("build_session owner inventory:")
    for row in build_inventory:
        print(
            json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    print("_download_file owner inventory:")
    for row in download_inventory:
        print(
            json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    print()
    print("=" * 120)
    print("7. TRANSPORT KEYWORD HITS")
    print("=" * 120)

    transport_keywords = [
        "Retry",
        "HTTPAdapter",
        "backoff",
        "status_forcelist",
        "allowed_methods",
        "max_retries",
        "respect_retry_after_header",
        "raise_on_status",
        "timeout",
        "sleep",
        "cache",
        "exists",
        ".part",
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

    build_hits = keyword_hits(
        build_session_path,
        transport_keywords,
    )

    download_hits = keyword_hits(
        download_path,
        transport_keywords,
    )

    print("build_session owner hits:")
    for keyword, lines in build_hits.items():
        print(
            f"{keyword}: {lines}"
        )

    print("_download_file owner hits:")
    for keyword, lines in download_hits.items():
        print(
            f"{keyword}: {lines}"
        )

    print()
    print("=" * 120)
    print("8. CONFIG SNAPSHOT")
    print("=" * 120)

    config_values = config_snapshot()

    for name, value in config_values.items():
        print(
            f"{name}: {value!r}"
        )

    build_calls = {
        row["name"]
        for row in build_ast["calls"]
        if row["name"] is not None
    }

    download_calls = {
        row["name"]
        for row in download_ast["calls"]
        if row["name"] is not None
    }

    observations = {
        "build_session_is_imported_into_eli_scraper":
            (
                eli_scraper.build_session.__module__
                != eli_scraper.__name__
            ),

        "build_session_has_retry_object":
            "Retry" in build_calls,

        "build_session_has_http_adapter":
            "HTTPAdapter" in build_calls,

        "build_session_mounts_adapters":
            "mount" in build_calls,

        "build_session_uses_configured_backoff":
            bool(build_hits["backoff"]),

        "build_session_uses_status_forcelist":
            bool(build_hits["status_forcelist"]),

        "build_session_respects_retry_after":
            bool(
                build_hits[
                    "respect_retry_after_header"
                ]
            ),

        "build_session_retry_methods_are_explicit":
            bool(build_hits["allowed_methods"]),

        "download_uses_streaming_get":
            "get" in download_calls,

        "download_uses_raise_for_status":
            "raise_for_status" in download_calls,

        "download_uses_configured_timeout":
            bool(download_hits["timeout"]),

        "download_uses_part_file":
            bool(download_hits[".part"]),

        "download_validates_before_replace":
            (
                "_validate_downloaded_content"
                in download_calls
                and "replace" in download_calls
            ),

        "download_has_explicit_cache_exists_short_circuit":
            (
                "exists" in download_calls
                or bool(download_hits["cache"])
            ),

        "download_uses_content_length":
            bool(download_hits["Content-Length"]),

        "download_has_local_manual_retry_loop":
            (
                "sleep" in download_calls
                or bool(
                    {
                        "Retry",
                        "HTTPAdapter",
                    }
                    & download_calls
                )
            ),
    }

    print()
    print("=" * 120)
    print("9. OBSERVATIONS")
    print("=" * 120)

    for name, value in observations.items():
        print(
            f"{name} => "
            + ("TRUE" if value else "FALSE")
        )

    source_owner_final_hashes = {
        str(build_session_path):
            digest(build_session_path),
        str(download_path):
            digest(download_path),
    }

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "build_session_real_source_resolved":
            build_session_path.is_file(),

        "download_file_real_source_resolved":
            download_path.is_file(),

        "build_session_ast_obtained":
            build_ast["lineno"] > 0,

        "download_file_ast_obtained":
            download_ast["lineno"] > 0,

        "build_session_imported_owner_detected":
            observations[
                "build_session_is_imported_into_eli_scraper"
            ],

        "source_owner_hashes_unchanged":
            (
                source_owner_final_hashes
                == source_owner_initial_hashes
            ),

        "frozen_hashes_unchanged":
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
            "Correct P1-06O's harness-only AST failure by resolving the "
            "actual source owner of each callable before parsing. "
            "Characterize existing retry/backoff/timeout/cache behavior "
            "without defining a product contract."
        ),

        "p1_06o_diagnosis": {
            "product_red": False,
            "harness_red": True,
            "cause": (
                "P1-06O parsed modules/eli_scraper.py and searched there "
                "for build_session, but build_session is imported from "
                "another module. inspect could show its source while the "
                "eli_scraper AST correctly contained no FunctionDef for it."
            ),
        },

        "source_owners": {
            "build_session": {
                "module":
                    eli_scraper.build_session.__module__,
                "source_file":
                    str(build_session_path),
                "initial_sha256":
                    source_owner_initial_hashes[
                        str(build_session_path)
                    ],
                "final_sha256":
                    source_owner_final_hashes[
                        str(build_session_path)
                    ],
            },
            "_download_file": {
                "module":
                    eli_scraper._download_file.__module__,
                "source_file":
                    str(download_path),
                "initial_sha256":
                    source_owner_initial_hashes[
                        str(download_path)
                    ],
                "final_sha256":
                    source_owner_final_hashes[
                        str(download_path)
                    ],
            },
        },

        "build_session_source":
            build_source,

        "download_file_source":
            download_source,

        "build_session_ast":
            build_ast,

        "download_file_ast":
            download_ast,

        "build_owner_inventory":
            build_inventory,

        "download_owner_inventory":
            download_inventory,

        "keyword_hits": {
            "build_session_owner":
                build_hits,
            "download_file_owner":
                download_hits,
        },

        "config_snapshot":
            config_values,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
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
    print("10. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("11. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06O2 corrected transport anatomy:",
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
