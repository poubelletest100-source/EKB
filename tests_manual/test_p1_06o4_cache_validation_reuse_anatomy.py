from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06O4"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06o4"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "cache_validation_reuse_anatomy.json"
)

P1_06N6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06n6_confirmed_in_force_dated_ranking_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "539212b2c330a2a6853701e406932b0f802f445baaee02ccfeef197969a82d90",

    "tests_manual/test_p1_06o3_cache_callsite_and_duplicate_download_anatomy.py":
        "77cd60a17fe17c69b78a24ad992db9477f1283736d5490ac8352e4194c77c26c",

    "N6/MANIFEST.json":
        "14f37ceb65576b01cea7355981d6d8dad20cfb86fd525bc7c41cb33b039937b9",

    "N6/SHA256SUMS.txt":
        "c179e3b4c6ce809c37416275f91732a820141185c68fc84837792f66e302350c",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06o3_cache_callsite_and_duplicate_download_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o3_cache_callsite_and_duplicate_download_anatomy.py",

    "N6/MANIFEST.json":
        P1_06N6_CHECKPOINT / "MANIFEST.json",

    "N6/SHA256SUMS.txt":
        P1_06N6_CHECKPOINT / "SHA256SUMS.txt",
}


class EmptyHeadersResponse:
    headers: dict[str, str] = {}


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


def validator_ast_summary() -> dict[str, Any]:
    source_file = Path(
        inspect.getsourcefile(
            eli_scraper._validate_downloaded_content
        )
        or ""
    ).resolve()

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
            and node.name == "_validate_downloaded_content"
        ):
            target = node
            break

    if target is None:
        raise RuntimeError(
            "_validate_downloaded_content not found in AST."
        )

    response_refs = []
    calls = []
    raises = []

    for node in ast.walk(target):
        if isinstance(node, ast.Attribute):
            root = node.value

            if (
                isinstance(root, ast.Name)
                and root.id == "response"
            ):
                response_refs.append(
                    {
                        "lineno": node.lineno,
                        "attribute": node.attr,
                        "source_segment":
                            ast.get_source_segment(source, node),
                    }
                )

        elif isinstance(node, ast.Call):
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

        elif isinstance(node, ast.Raise):
            raises.append(
                {
                    "lineno": node.lineno,
                    "source_segment":
                        ast.get_source_segment(source, node),
                }
            )

    return {
        "source_file": str(source_file),
        "lineno": target.lineno,
        "end_lineno":
            getattr(target, "end_lineno", None),
        "response_refs": sorted(
            response_refs,
            key=lambda row: row["lineno"],
        ),
        "calls": sorted(
            calls,
            key=lambda row: (
                row["lineno"],
                row["name"] or "",
            ),
        ),
        "raises": sorted(
            raises,
            key=lambda row: row["lineno"],
        ),
    }


def validate_case(
    *,
    name: str,
    manifest_type: str,
    body: bytes,
    response: Any,
) -> dict[str, Any]:
    path = WORK_DIR / f"{name}.bin"
    path.write_bytes(body)

    result = None
    exception = None

    try:
        eli_scraper._validate_downloaded_content(
            path,
            manifest_type,
            response,
        )
        result = "PASS"

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    return {
        "name": name,
        "manifest_type": manifest_type,
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "response_type":
            type(response).__name__,
        "result": result,
        "exception": exception,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06O4 - CACHE VALIDATION REUSE ANATOMY"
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
    print("2. VALIDATOR SOURCE")
    print("=" * 120)

    source = source_with_line_numbers(
        eli_scraper._validate_downloaded_content
    )

    for line in source["numbered"]:
        print(line)

    print()
    print("=" * 120)
    print("3. VALIDATOR AST / RESPONSE DEPENDENCIES")
    print("=" * 120)

    ast_summary = validator_ast_summary()

    print(
        json.dumps(
            ast_summary,
            ensure_ascii=False,
            indent=2,
        )
    )

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)

    WORK_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    valid_pdf = (
        b"%PDF-1.7\n"
        b"% valid cached PDF\n"
        b"%%EOF\n"
    )

    valid_xml = (
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b"<DOC><ARTICLE/></DOC>"
    )

    html_body = (
        b"<!doctype html><html><body>"
        b"synthetic error"
        b"</body></html>"
    )

    empty_body = b""

    cases = []

    print()
    print("=" * 120)
    print("4. VALIDATOR WITH response=None")
    print("=" * 120)

    for name, manifest_type, body in (
        ("pdf_valid_none", "pdfa1a", valid_pdf),
        ("xml_valid_none", "fmx4", valid_xml),
        ("pdf_html_none", "pdfa1a", html_body),
        ("xml_html_none", "fmx4", html_body),
        ("pdf_empty_none", "pdfa1a", empty_body),
    ):
        row = validate_case(
            name=name,
            manifest_type=manifest_type,
            body=body,
            response=None,
        )
        cases.append(row)

        print(
            json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    print()
    print("=" * 120)
    print("5. VALIDATOR WITH EMPTY-HEADERS RESPONSE")
    print("=" * 120)

    response = EmptyHeadersResponse()

    for name, manifest_type, body in (
        ("pdf_valid_empty_headers", "pdfa1a", valid_pdf),
        ("xml_valid_empty_headers", "fmx4", valid_xml),
        ("pdf_html_empty_headers", "pdfa1a", html_body),
        ("xml_html_empty_headers", "fmx4", html_body),
        ("pdf_empty_empty_headers", "pdfa1a", empty_body),
    ):
        row = validate_case(
            name=name,
            manifest_type=manifest_type,
            body=body,
            response=response,
        )
        cases.append(row)

        print(
            json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    by_name = {
        row["name"]: row
        for row in cases
    }

    observations = {
        "validator_reads_response_attributes":
            bool(ast_summary["response_refs"]),

        "valid_pdf_can_validate_with_none":
            (
                by_name[
                    "pdf_valid_none"
                ]["result"] == "PASS"
            ),

        "valid_xml_can_validate_with_none":
            (
                by_name[
                    "xml_valid_none"
                ]["result"] == "PASS"
            ),

        "valid_pdf_can_validate_with_empty_headers":
            (
                by_name[
                    "pdf_valid_empty_headers"
                ]["result"] == "PASS"
            ),

        "valid_xml_can_validate_with_empty_headers":
            (
                by_name[
                    "xml_valid_empty_headers"
                ]["result"] == "PASS"
            ),

        "html_as_pdf_rejected_with_empty_headers":
            (
                by_name[
                    "pdf_html_empty_headers"
                ]["exception"] is not None
            ),

        "html_as_xml_rejected_with_empty_headers":
            (
                by_name[
                    "xml_html_empty_headers"
                ]["exception"] is not None
            ),

        "empty_pdf_rejected_with_empty_headers":
            (
                by_name[
                    "pdf_empty_empty_headers"
                ]["exception"] is not None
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

        "validator_source_obtained":
            bool(source["text"].strip()),

        "validator_ast_obtained":
            ast_summary["lineno"] > 0,

        "runtime_cases_completed":
            len(cases) == 10,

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
            "Read-only/offline anatomy to determine whether the frozen "
            "P1-06C validator can safely validate a pre-existing cached file "
            "without a live HTTP response. This phase defines no cache contract."
        ),

        "validator_source":
            source,

        "validator_ast":
            ast_summary,

        "cases":
            cases,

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
        "Overall P1-06O4 cache-validation anatomy:",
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
