from __future__ import annotations

from collections import Counter
from hashlib import sha256
import importlib.metadata
import importlib.util
import inspect
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import chunking


LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"
RUNTIME_CHUNKING = ROOT / "modules" / "chunking.py"
FINAL_SNAPSHOT = ROOT / "chunking_P1_01B_FINAL.py"
BEFORE_SNAPSHOT = ROOT / "chunking_before_p1_01b.py"

HELPER_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a3c"
OUTPUT_JSON = OUTPUT_DIR / "historical_3030_baseline_provenance_audit.json"

EXPECTED_HASHES = {
    "legal_addresses":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "xml_parser":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "runtime_chunking":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
}

TEXT_SUFFIXES = {
    ".py", ".txt", ".json", ".md",
    ".toml", ".yaml", ".yml", ".ini", ".cfg",
}

EXCLUDED_PARTS = {
    ".venv", "venv", "__pycache__", ".git", "node_modules",
}

MAX_TEXT_FILE_BYTES = 20 * 1024 * 1024
MAX_TRACE_HITS = 250
MAX_CHUNKED_FILES_TO_PARSE = 250


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_module_from_path(module_name: str, path: Path):
    spec = importlib.util.spec_from_file_location(
        module_name,
        path,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load module from {path}"
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def load_helper():
    return load_module_from_path(
        "p1_03j5b_helper_for_p1_04a3c",
        HELPER_TEST,
    )


def function_source_hash(module, name: str) -> dict:
    obj = getattr(module, name, None)

    if obj is None:
        return {
            "present": False,
        }

    source = inspect.getsource(obj)

    return {
        "present": True,
        "sha256": sha256(
            source.encode("utf-8")
        ).hexdigest(),
        "source": source,
    }


def package_version(distribution_name: str) -> str:
    try:
        return importlib.metadata.version(
            distribution_name
        )
    except importlib.metadata.PackageNotFoundError:
        return "<NOT INSTALLED>"


def search_numeric_traces() -> list[dict]:
    hits = []
    needles = (
        "3030",
        "3,030",
        "3012",
        "3,012",
        "3133",
        "3,133",
    )

    for path in sorted(ROOT.rglob("*")):
        if len(hits) >= MAX_TRACE_HITS:
            break

        if not path.is_file():
            continue

        relative = path.relative_to(ROOT)

        if any(
            part in EXCLUDED_PARTS
            for part in relative.parts
        ):
            continue

        if path.suffix.casefold() not in TEXT_SUFFIXES:
            continue

        try:
            if path.stat().st_size > MAX_TEXT_FILE_BYTES:
                continue
        except OSError:
            continue

        try:
            lines = path.read_text(
                encoding="utf-8",
                errors="replace",
            ).splitlines()
        except OSError:
            continue

        for index, line in enumerate(lines):
            matched_needles = [
                needle
                for needle in needles
                if needle in line
            ]

            if not matched_needles:
                continue

            start = max(0, index - 3)
            end = min(len(lines), index + 4)

            hits.append(
                {
                    "path":
                        str(relative).replace("\\", "/"),
                    "line":
                        index + 1,
                    "needles":
                        matched_needles,
                    "matched_line":
                        line,
                    "context": [
                        {
                            "line": context_index + 1,
                            "text": lines[context_index],
                        }
                        for context_index
                        in range(start, end)
                    ],
                }
            )

            if len(hits) >= MAX_TRACE_HITS:
                break

    return hits


def search_dependency_traces() -> list[dict]:
    hits = []
    needle = "langchain"

    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue

        relative = path.relative_to(ROOT)

        if any(
            part in EXCLUDED_PARTS
            for part in relative.parts
        ):
            continue

        if path.suffix.casefold() not in TEXT_SUFFIXES:
            continue

        try:
            if path.stat().st_size > MAX_TEXT_FILE_BYTES:
                continue

            lines = path.read_text(
                encoding="utf-8",
                errors="replace",
            ).splitlines()
        except OSError:
            continue

        for index, line in enumerate(lines):
            if needle not in line.casefold():
                continue

            hits.append(
                {
                    "path":
                        str(relative).replace("\\", "/"),
                    "line":
                        index + 1,
                    "text":
                        line,
                }
            )

            if len(hits) >= 100:
                return hits

    return hits


def candidate_chunked_roots() -> list[Path]:
    roots = []

    configured_data_path = Path(config.DATA_PATH)

    if not configured_data_path.is_absolute():
        configured_data_path = ROOT / configured_data_path

    configured_inputs = (
        configured_data_path
        / config.INPUTS_FOLDER
    )

    for path in (
        configured_inputs,
        ROOT,
    ):
        if path.exists():
            resolved = path.resolve()
            if resolved not in roots:
                roots.append(resolved)

    return roots


def chunked_json_inventory() -> list[dict]:
    seen = set()
    files = []

    for search_root in candidate_chunked_roots():
        for path in search_root.rglob("*_chunked.json"):
            try:
                resolved = path.resolve()
            except OSError:
                continue

            if resolved in seen:
                continue

            seen.add(resolved)
            files.append(path)

    rows = []

    for path in sorted(files)[:MAX_CHUNKED_FILES_TO_PARSE]:
        try:
            relative = str(
                path.resolve().relative_to(
                    ROOT.resolve()
                )
            ).replace("\\", "/")
        except ValueError:
            relative = str(path)

        try:
            data = json.loads(
                path.read_text(
                    encoding="utf-8"
                )
            )
        except Exception as exc:
            rows.append(
                {
                    "path": relative,
                    "parse_ok": False,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            continue

        if not isinstance(data, list):
            rows.append(
                {
                    "path": relative,
                    "parse_ok": True,
                    "json_type": type(data).__name__,
                    "chunk_count": None,
                }
            )
            continue

        article_numbers = Counter()
        celex_values = Counter()

        for chunk_row in data:
            if not isinstance(chunk_row, dict):
                continue

            metadata = (
                chunk_row.get(
                    "metadata",
                    {},
                )
                or {}
            )

            article = str(
                metadata.get(
                    "Article_number",
                    "",
                )
                or ""
            )

            if article:
                article_numbers[article] += 1

            for key in (
                "celex",
                "CELEX",
                "source_celex",
                "CELEX_ID",
            ):
                value = str(
                    metadata.get(
                        key,
                        "",
                    )
                    or ""
                ).strip()

                if value:
                    celex_values[value] += 1

        rows.append(
            {
                "path":
                    relative,
                "parse_ok":
                    True,
                "chunk_count":
                    len(data),
                "distinct_article_numbers":
                    len(article_numbers),
                "article_number_sample":
                    dict(
                        article_numbers.most_common(10)
                    ),
                "celex_values":
                    dict(
                        celex_values.most_common(10)
                    ),
                "sha256":
                    digest(path),
            }
        )

    return rows


def recompute_chunk_count(
    docs: list[dict],
    module,
) -> int:
    return sum(
        len(
            module.chunk_document(
                doc,
                chunk_dict=config.CHUNK_DICT,
            )
        )
        for doc
        in docs
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A3C - HISTORICAL 3030 CHUNK BASELINE PROVENANCE AUDIT"
    )
    print("=" * 120)

    actual_hashes = {
        "legal_addresses":
            digest(LEGAL_ADDRESSES),
        "xml_parser":
            digest(XML_PARSER),
        "runtime_chunking":
            digest(RUNTIME_CHUNKING),
    }

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
    print("=" * 120)

    for name, actual in actual_hashes.items():
        expected = EXPECTED_HASHES[name]
        ok = actual == expected

        print(
            name,
            "=>",
            "PASS" if ok else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not ok:
            raise RuntimeError(
                f"Frozen input mismatch: {name}"
            )

    helper = load_helper()

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    article_docs = [
        articles[article]
        for article
        in sorted(articles)
    ]

    versions = {
        "langchain-text-splitters":
            package_version(
                "langchain-text-splitters"
            ),
        "langchain-core":
            package_version(
                "langchain-core"
            ),
        "langchain":
            package_version(
                "langchain"
            ),
    }

    print()
    print("=" * 120)
    print("2. CURRENT DEPENDENCY / CONFIG STATE")
    print("=" * 120)
    print(
        "CHUNK_DICT:",
        dict(config.CHUNK_DICT),
    )

    for name, version in versions.items():
        print(
            f"{name}:",
            version,
        )

    runtime_function = function_source_hash(
        chunking,
        "chunk_document",
    )

    snapshot_module = None
    before_module = None

    if FINAL_SNAPSHOT.exists():
        snapshot_module = load_module_from_path(
            "p1_04a3c_final_snapshot",
            FINAL_SNAPSHOT,
        )

    if BEFORE_SNAPSHOT.exists():
        before_module = load_module_from_path(
            "p1_04a3c_before_snapshot",
            BEFORE_SNAPSHOT,
        )

    snapshot_function = (
        function_source_hash(
            snapshot_module,
            "chunk_document",
        )
        if snapshot_module is not None
        else {"present": False}
    )

    before_function = (
        function_source_hash(
            before_module,
            "chunk_document",
        )
        if before_module is not None
        else {"present": False}
    )

    comparison = {
        "runtime_sha256":
            runtime_function.get("sha256"),
        "final_snapshot_sha256":
            snapshot_function.get("sha256"),
        "before_snapshot_sha256":
            before_function.get("sha256"),
        "runtime_equals_final_snapshot":
            (
                runtime_function.get("sha256")
                == snapshot_function.get("sha256")
            ),
        "runtime_equals_before_snapshot":
            (
                runtime_function.get("sha256")
                == before_function.get("sha256")
            ),
    }

    print()
    print("=" * 120)
    print("3. chunk_document SOURCE COMPARISON")
    print("=" * 120)

    for key, value in comparison.items():
        print(
            f"{key}:",
            value,
        )

    runtime_count = recompute_chunk_count(
        article_docs,
        chunking,
    )

    final_snapshot_count = (
        recompute_chunk_count(
            article_docs,
            snapshot_module,
        )
        if snapshot_module is not None
        and hasattr(
            snapshot_module,
            "chunk_document",
        )
        else None
    )

    before_snapshot_count = (
        recompute_chunk_count(
            article_docs,
            before_module,
        )
        if before_module is not None
        and hasattr(
            before_module,
            "chunk_document",
        )
        else None
    )

    print()
    print("=" * 120)
    print("4. SAME-CORPUS RECOMPUTATION")
    print("=" * 120)
    print(
        "Active Articles:",
        len(article_docs),
    )
    print(
        "Runtime chunks:",
        runtime_count,
    )
    print(
        "Final snapshot chunks:",
        final_snapshot_count,
    )
    print(
        "Before-P1-01B snapshot chunks:",
        before_snapshot_count,
    )

    numeric_traces = search_numeric_traces()
    traces_3030 = [
        row
        for row in numeric_traces
        if any(
            needle in {
                "3030",
                "3,030",
            }
            for needle
            in row[
                "needles"
            ]
        )
    ]

    print()
    print("=" * 120)
    print("5. REPOSITORY NUMERIC TRACES")
    print("=" * 120)
    print(
        "All tracked numeric trace hits:",
        len(numeric_traces),
    )
    print(
        "3030-specific trace hits:",
        len(traces_3030),
    )

    for row in numeric_traces[:40]:
        print()
        print(
            f"{row['path']}:{row['line']} needles={row['needles']}"
        )

        for context_row in row["context"]:
            marker = (
                ">>"
                if context_row["line"] == row["line"]
                else "  "
            )
            print(
                f"{marker} L{context_row['line']}: "
                f"{context_row['text']}"
            )

    dependency_traces = search_dependency_traces()

    print()
    print("=" * 120)
    print("6. REPOSITORY DEPENDENCY TRACES")
    print("=" * 120)
    print(
        "langchain-related trace hits:",
        len(dependency_traces),
    )

    for row in dependency_traces[:40]:
        print(
            f"{row['path']}:{row['line']}: {row['text']}"
        )

    chunked_inventory = chunked_json_inventory()

    print()
    print("=" * 120)
    print("7. EXISTING *_chunked.json INVENTORY")
    print("=" * 120)
    print(
        "Chunked JSON files inspected:",
        len(chunked_inventory),
    )

    for row in chunked_inventory[:50]:
        print(row)

    count_distribution = Counter(
        row["chunk_count"]
        for row in chunked_inventory
        if row.get("parse_ok")
        and isinstance(
            row.get("chunk_count"),
            int,
        )
    )

    files_with_3030_chunks = [
        row
        for row in chunked_inventory
        if row.get("chunk_count") == 3030
    ]

    files_with_3012_chunks = [
        row
        for row in chunked_inventory
        if row.get("chunk_count") == 3012
    ]

    checks = {
        "hashes_exact":
            actual_hashes == EXPECTED_HASHES,

        "stage3_documents_738":
            len(documents) == 738,

        "active_articles_737":
            len(article_docs) == 737,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "current_config_1000_200":
            (
                int(
                    config.CHUNK_DICT["chunk_size"]
                )
                == 1000
                and int(
                    config.CHUNK_DICT["chunk_overlap"]
                )
                == 200
            ),

        "runtime_recomputes_3012":
            runtime_count == 3012,

        "final_snapshot_same_corpus_matches_runtime":
            final_snapshot_count == runtime_count,

        "before_snapshot_same_corpus_matches_runtime":
            before_snapshot_count == runtime_count,

        "production_code_unmodified":
            (
                digest(RUNTIME_CHUNKING)
                == EXPECTED_HASHES[
                    "runtime_chunking"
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
            "P1-04A3C",
        "purpose":
            (
                "Audit the provenance of the historical 3030-chunk baseline "
                "against the current 3012-chunk result before any legal-address "
                "projection. This is inventory/reconciliation only; absence of a "
                "3030 trace does not by itself imply a product defect."
            ),
        "hashes":
            actual_hashes,
        "current_config":
            dict(config.CHUNK_DICT),
        "dependency_versions":
            versions,
        "chunk_document_comparison":
            comparison,
        "same_corpus_counts": {
            "active_articles":
                len(article_docs),
            "runtime":
                runtime_count,
            "final_snapshot":
                final_snapshot_count,
            "before_snapshot":
                before_snapshot_count,
        },
        "numeric_traces":
            numeric_traces,
        "historical_3030_traces":
            traces_3030,
        "dependency_traces":
            dependency_traces,
        "chunked_json_inventory":
            chunked_inventory,
        "chunked_json_count_distribution": {
            str(key): value
            for key, value
            in sorted(
                count_distribution.items()
            )
        },
        "files_with_3030_chunks":
            files_with_3030_chunks,
        "files_with_3012_chunks":
            files_with_3012_chunks,
        "checks":
            checks,
        "overall_audit_green":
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
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("8. SUMMARY")
    print("=" * 120)
    print(
        "Installed dependency versions:",
        versions,
    )
    print(
        "Same-corpus chunk counts:",
        payload["same_corpus_counts"],
    )
    print(
        "3030 trace paths:",
        sorted(
            {
                row["path"]
                for row in traces_3030
            }
        ),
    )
    print(
        "Chunked JSON count distribution:",
        dict(
            sorted(
                count_distribution.items()
            )
        ),
    )
    print(
        "Files with exactly 3030 chunks:",
        [
            row["path"]
            for row
            in files_with_3030_chunks
        ],
    )
    print(
        "Files with exactly 3012 chunks:",
        [
            row["path"]
            for row
            in files_with_3012_chunks
        ],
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
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall historical-3030 provenance audit:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
    )
    print(
        "3030 trace found:",
        bool(
            traces_3030
        ),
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
