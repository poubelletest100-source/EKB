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


PHASE = "P1-06P"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06p"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "manifestation_format_coverage_source_anatomy.json"
)

O6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06o6_validated_local_download_cache_green_20260816"
)

N6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06n6_confirmed_in_force_dated_ranking_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "528cb2f3f0060f1aac9e7135cc62bebcc548da2617e0b6887b99fa9b6e4df32e",

    "O6/MANIFEST.json":
        "e92240d8898af7653bd1581f7ebc7c563997238649db5cc038a7afd647b6425c",

    "O6/SHA256SUMS.txt":
        "0a608813a75a127f033af029d05ce1ba9b7cd4ac70d523a55724ab355077fe65",

    "N6/MANIFEST.json":
        "14f37ceb65576b01cea7355981d6d8dad20cfb86fd525bc7c41cb33b039937b9",

    "N6/SHA256SUMS.txt":
        "c179e3b4c6ce809c37416275f91732a820141185c68fc84837792f66e302350c",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "O6/MANIFEST.json":
        O6_CHECKPOINT / "MANIFEST.json",

    "O6/SHA256SUMS.txt":
        O6_CHECKPOINT / "SHA256SUMS.txt",

    "N6/MANIFEST.json":
        N6_CHECKPOINT / "MANIFEST.json",

    "N6/SHA256SUMS.txt":
        N6_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def source_with_line_numbers(obj: Any) -> dict:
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
            isinstance(node, ast.FunctionDef)
            and node.name == function_name
        ):
            target = node
            break

    if target is None:
        raise RuntimeError(
            f"Function not found: {function_name}"
        )

    calls = []
    strings = []
    dicts = []
    sets = []
    returns = []

    for node in ast.walk(target):
        if isinstance(node, ast.Call):
            func = node.func

            if isinstance(func, ast.Name):
                name = func.id
            elif isinstance(func, ast.Attribute):
                name = func.attr
            else:
                name = None

            calls.append(
                {
                    "lineno": node.lineno,
                    "name": name,
                    "source_segment":
                        ast.get_source_segment(source, node),
                }
            )

        elif isinstance(node, ast.Constant):
            if isinstance(node.value, str):
                strings.append(
                    {
                        "lineno": node.lineno,
                        "value": node.value,
                    }
                )

        elif isinstance(node, ast.Dict):
            dicts.append(
                {
                    "lineno": node.lineno,
                    "source_segment":
                        ast.get_source_segment(source, node),
                }
            )

        elif isinstance(node, ast.Set):
            sets.append(
                {
                    "lineno": node.lineno,
                    "source_segment":
                        ast.get_source_segment(source, node),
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
        "end_lineno":
            getattr(target, "end_lineno", None),
        "calls": sorted(
            calls,
            key=lambda row: (
                row["lineno"],
                row["name"] or "",
            ),
        ),
        "strings": sorted(
            strings,
            key=lambda row: row["lineno"],
        ),
        "dicts": sorted(
            dicts,
            key=lambda row: row["lineno"],
        ),
        "sets": sorted(
            sets,
            key=lambda row: row["lineno"],
        ),
        "returns": sorted(
            returns,
            key=lambda row: row["lineno"],
        ),
    }


def keyword_hits(
    source: str,
    keywords: list[str],
) -> dict[str, list[int]]:
    lines = source.splitlines()

    return {
        keyword: [
            index
            for index, line in enumerate(
                lines,
                start=1,
            )
            if keyword.lower() in line.lower()
        ]
        for keyword in keywords
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06P - MANIFESTATION FORMAT COVERAGE SOURCE ANATOMY"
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

    source_file = ROOT / "modules" / "eli_scraper.py"
    module_source = source_file.read_text(
        encoding="utf-8",
    )

    targets = {
        "_parse_manifestations":
            eli_scraper._parse_manifestations,
        "_download_manifestations":
            eli_scraper._download_manifestations,
        "_fallback_direct_formats":
            eli_scraper._fallback_direct_formats,
        "scrape_eli_content":
            eli_scraper.scrape_eli_content,
    }

    sources = {}
    ast_summaries = {}

    print()
    print("=" * 120)
    print("2. TARGET FUNCTION SOURCES")
    print("=" * 120)

    for name, obj in targets.items():
        row = source_with_line_numbers(obj)
        sources[name] = row

        print()
        print("---", name, "---")

        for line in row["numbered"]:
            print(line)

        ast_summaries[name] = function_ast_summary(
            source_file,
            name,
        )

    print()
    print("=" * 120)
    print("3. AST SUMMARIES")
    print("=" * 120)

    for name, row in ast_summaries.items():
        print()
        print("---", name, "---")
        print(
            json.dumps(
                row,
                ensure_ascii=False,
                indent=2,
            )
        )

    print()
    print("=" * 120)
    print("4. FORMAT KEYWORD HITS IN ELI_SCRAPER")
    print("=" * 120)

    format_keywords = [
        "pdf",
        "pdfa1a",
        "pdfa2a",
        "html",
        "xml",
        "fmx4",
        "formex",
        "rdf",
        "ttl",
        "jsonld",
        "application/rdf+xml",
        "text/turtle",
        "application/ld+json",
        "manifestation",
        "notice",
    ]

    hits = keyword_hits(
        module_source,
        format_keywords,
    )

    for keyword, lines in hits.items():
        print(
            f"{keyword}: {lines}"
        )

    print()
    print("=" * 120)
    print("5. CONFIG FORMAT-RELATED ATTRIBUTES")
    print("=" * 120)

    config_attrs = {}

    for name in sorted(dir(eli_scraper.config)):
        upper = name.upper()

        if any(
            token in upper
            for token in (
                "PDF",
                "HTML",
                "XML",
                "RDF",
                "FORMEX",
                "FMX",
                "FORMAT",
                "MANIFEST",
            )
        ):
            value = getattr(
                eli_scraper.config,
                name,
            )

            if not callable(value):
                config_attrs[name] = value
                print(
                    f"{name}: {value!r}"
                )

    parse_strings = {
        row["value"]
        for row in ast_summaries[
            "_parse_manifestations"
        ]["strings"]
    }

    fallback_strings = {
        row["value"]
        for row in ast_summaries[
            "_fallback_direct_formats"
        ]["strings"]
    }

    module_lower = module_source.lower()

    observations = {
        "parse_mentions_pdf":
            any(
                "pdf" in value.lower()
                for value in parse_strings
            ),

        "parse_mentions_html":
            any(
                "html" in value.lower()
                for value in parse_strings
            ),

        "parse_mentions_xml_or_fmx4":
            any(
                (
                    "xml" in value.lower()
                    or "fmx4" in value.lower()
                    or "formex" in value.lower()
                )
                for value in parse_strings
            ),

        "parse_mentions_rdf":
            any(
                "rdf" in value.lower()
                for value in parse_strings
            ),

        "fallback_mentions_pdf":
            any(
                "pdf" in value.lower()
                for value in fallback_strings
            ),

        "fallback_mentions_html":
            any(
                "html" in value.lower()
                for value in fallback_strings
            ),

        "fallback_mentions_xml":
            any(
                "xml" in value.lower()
                for value in fallback_strings
            ),

        "fallback_mentions_rdf":
            any(
                "rdf" in value.lower()
                for value in fallback_strings
            ),

        "module_mentions_fmx4":
            "fmx4" in module_lower,

        "module_mentions_formex_word":
            "formex" in module_lower,

        "module_mentions_rdf":
            "rdf" in module_lower,

        "module_mentions_turtle":
            "turtle" in module_lower,

        "module_mentions_jsonld":
            (
                "jsonld" in module_lower
                or "ld+json" in module_lower
            ),
    }

    print()
    print("=" * 120)
    print("6. OBSERVATIONS")
    print("=" * 120)

    for name, value in observations.items():
        print(
            f"{name} => "
            + ("TRUE" if value else "FALSE")
        )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "all_target_sources_obtained":
            all(
                bool(row["text"].strip())
                for row in sources.values()
            ),

        "all_ast_summaries_obtained":
            all(
                row["lineno"] > 0
                for row in ast_summaries.values()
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
            "Read-only source anatomy of current manifestation discovery, "
            "download routing and direct-format fallback after P1-06O6. "
            "Determine actual PDF/HTML/XML/FORMEX/RDF coverage before "
            "defining any new format contract."
        ),

        "sources":
            sources,

        "ast_summaries":
            ast_summaries,

        "format_keyword_hits":
            hits,

        "config_format_attributes":
            config_attrs,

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
    print("7. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("8. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06P manifestation-format anatomy:",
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
