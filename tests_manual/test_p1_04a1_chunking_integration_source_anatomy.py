from __future__ import annotations

import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]

LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a1"
OUTPUT_JSON = OUTPUT_DIR / "chunking_integration_source_anatomy.json"

EXPECTED_HASHES = {
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
}

EXCLUDED_DIR_NAMES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "checkpoints",
    "tests_manual",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    "dist",
    "build",
}

CHUNK_TERMS = (
    "chunk",
    "chunking",
    "chunk_id",
    "chunk_index",
    "chunks",
)

LEGAL_TERMS = (
    "legal_address",
    "legal_addresses",
    "internal_reference",
    "reference_occurrence",
)

METADATA_TERMS = (
    "metadata",
    "celex",
    "article",
    "article_number",
    "source_article",
    "char_start",
    "char_end",
    "start",
    "end",
    "offset",
)

OUTPUT_TERMS = (
    "json",
    "jsonl",
    "write_text",
    "dump",
    "dumps",
    "export",
    "output",
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def is_excluded(path: Path) -> bool:
    return any(part in EXCLUDED_DIR_NAMES for part in path.parts)


def production_python_files() -> list[Path]:
    files = []

    for path in ROOT.rglob("*.py"):
        relative = path.relative_to(ROOT)

        if is_excluded(relative):
            continue

        # Ignore direct backup files even if they are Python-like.
        if ".bak_" in path.name:
            continue

        files.append(path)

    return sorted(files)


def source_lines(path: Path) -> list[str]:
    return path.read_text(
        encoding="utf-8",
        errors="replace",
    ).splitlines()


def term_hits(lines: list[str], terms: tuple[str, ...]) -> list[dict]:
    hits = []

    for lineno, line in enumerate(lines, start=1):
        folded = line.casefold()

        matched = [
            term
            for term in terms
            if term.casefold() in folded
        ]

        if matched:
            hits.append(
                {
                    "line":
                        lineno,
                    "text":
                        line.rstrip(),
                    "terms":
                        matched,
                }
            )

    return hits


def ast_inventory(path: Path) -> dict:
    source = path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    try:
        tree = ast.parse(
            source,
            filename=str(path),
        )
    except SyntaxError as exc:
        return {
            "parse_ok":
                False,
            "error":
                f"{exc.__class__.__name__}: {exc}",
            "functions":
                [],
            "classes":
                [],
            "assignments":
                [],
        }

    functions = []
    classes = []
    assignments = []

    for node in ast.walk(tree):
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            functions.append(
                {
                    "name":
                        node.name,
                    "line":
                        node.lineno,
                    "end_line":
                        getattr(
                            node,
                            "end_lineno",
                            node.lineno,
                        ),
                    "args":
                        [
                            arg.arg
                            for arg
                            in (
                                list(
                                    node.args.posonlyargs
                                )
                                + list(
                                    node.args.args
                                )
                                + list(
                                    node.args.kwonlyargs
                                )
                            )
                        ],
                }
            )

        elif isinstance(node, ast.ClassDef):
            classes.append(
                {
                    "name":
                        node.name,
                    "line":
                        node.lineno,
                    "end_line":
                        getattr(
                            node,
                            "end_lineno",
                            node.lineno,
                        ),
                }
            )

        elif isinstance(node, ast.Assign):
            names = []

            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.append(
                        target.id
                    )

            for name in names:
                folded = name.casefold()

                if (
                    "chunk"
                    in folded
                    or "metadata"
                    in folded
                    or "celex"
                    in folded
                ):
                    assignments.append(
                        {
                            "name":
                                name,
                            "line":
                                node.lineno,
                        }
                    )

    return {
        "parse_ok":
            True,
        "functions":
            sorted(
                functions,
                key=lambda item: (
                    item[
                        "line"
                    ],
                    item[
                        "name"
                    ],
                ),
            ),
        "classes":
            sorted(
                classes,
                key=lambda item: (
                    item[
                        "line"
                    ],
                    item[
                        "name"
                    ],
                ),
            ),
        "assignments":
            sorted(
                assignments,
                key=lambda item: (
                    item[
                        "line"
                    ],
                    item[
                        "name"
                    ],
                ),
            ),
    }


def chunk_relevant_definitions(
    ast_data: dict,
) -> dict:
    functions = [
        item
        for item
        in ast_data.get(
            "functions",
            [],
        )
        if any(
            term in item[
                "name"
            ].casefold()
            for term
            in (
                "chunk",
                "split",
                "segment",
                "window",
                "metadata",
            )
        )
    ]

    classes = [
        item
        for item
        in ast_data.get(
            "classes",
            [],
        )
        if any(
            term in item[
                "name"
            ].casefold()
            for term
            in (
                "chunk",
                "split",
                "segment",
                "metadata",
            )
        )
    ]

    return {
        "functions":
            functions,
        "classes":
            classes,
    }


def score_file(
    chunk_hits: list[dict],
    legal_hits: list[dict],
    metadata_hits: list[dict],
    output_hits: list[dict],
    definitions: dict,
) -> int:
    score = 0

    score += min(
        len(
            chunk_hits
        ),
        25,
    ) * 5

    score += min(
        len(
            legal_hits
        ),
        10,
    ) * 7

    score += min(
        len(
            metadata_hits
        ),
        20,
    ) * 2

    score += min(
        len(
            output_hits
        ),
        10,
    )

    score += len(
        definitions[
            "functions"
        ]
    ) * 12

    score += len(
        definitions[
            "classes"
        ]
    ) * 12

    return score


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A1 - CHUNKING INTEGRATION SOURCE ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN P1-03 BASELINE")
    print("=" * 120)

    frozen_ok = True
    frozen = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative

        if not path.exists():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        ok = actual == expected
        frozen_ok = frozen_ok and ok

        frozen[
            relative
        ] = {
            "expected_sha256":
                expected,
            "actual_sha256":
                actual,
            "match":
                ok,
        }

        print(
            relative,
            "=>",
            "PASS"
            if ok
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

    if not frozen_ok:
        raise RuntimeError(
            "P1-03 frozen baseline changed. Refusing chunking source anatomy."
        )

    files = production_python_files()

    print()
    print("=" * 120)
    print("2. PRODUCTION PYTHON INVENTORY")
    print("=" * 120)
    print(
        "Production .py files scanned:",
        len(
            files
        ),
    )

    rows = []

    for path in files:
        relative = str(
            path.relative_to(
                ROOT
            )
        ).replace(
            "\\",
            "/",
        )

        lines = source_lines(
            path
        )

        chunk_hits = term_hits(
            lines,
            CHUNK_TERMS,
        )

        legal_hits = term_hits(
            lines,
            LEGAL_TERMS,
        )

        metadata_hits = term_hits(
            lines,
            METADATA_TERMS,
        )

        output_hits = term_hits(
            lines,
            OUTPUT_TERMS,
        )

        ast_data = ast_inventory(
            path
        )

        definitions = (
            chunk_relevant_definitions(
                ast_data
            )
        )

        score = score_file(
            chunk_hits,
            legal_hits,
            metadata_hits,
            output_hits,
            definitions,
        )

        if (
            score == 0
            and not chunk_hits
        ):
            continue

        rows.append(
            {
                "path":
                    relative,
                "sha256":
                    digest(
                        path
                    ),
                "score":
                    score,
                "line_count":
                    len(
                        lines
                    ),
                "chunk_hits":
                    chunk_hits,
                "legal_address_hits":
                    legal_hits,
                "metadata_hits":
                    metadata_hits,
                "output_hits":
                    output_hits,
                "ast":
                    ast_data,
                "chunk_relevant_definitions":
                    definitions,
            }
        )

    rows.sort(
        key=lambda item: (
            -item[
                "score"
            ],
            item[
                "path"
            ],
        )
    )

    print(
        "Chunk-relevant production files:",
        len(
            rows
        ),
    )

    print()
    print("=" * 120)
    print("3. RANKED CHUNKING CANDIDATES")
    print("=" * 120)

    for row in rows[
        :20
    ]:
        print()
        print(
            {
                "path":
                    row[
                        "path"
                    ],
                "score":
                    row[
                        "score"
                    ],
                "chunk_hits":
                    len(
                        row[
                            "chunk_hits"
                        ]
                    ),
                "legal_address_hits":
                    len(
                        row[
                            "legal_address_hits"
                        ]
                    ),
                "metadata_hits":
                    len(
                        row[
                            "metadata_hits"
                        ]
                    ),
                "output_hits":
                    len(
                        row[
                            "output_hits"
                        ]
                    ),
                "functions":
                    [
                        item[
                            "name"
                        ]
                        for item
                        in row[
                            "chunk_relevant_definitions"
                        ][
                            "functions"
                        ]
                    ],
                "classes":
                    [
                        item[
                            "name"
                        ]
                        for item
                        in row[
                            "chunk_relevant_definitions"
                        ][
                            "classes"
                        ]
                    ],
            }
        )

        for hit in row[
            "chunk_hits"
        ][
            :12
        ]:
            print(
                f"  CHUNK L{hit['line']}: "
                f"{hit['text']}"
            )

        for hit in row[
            "legal_address_hits"
        ][
            :8
        ]:
            print(
                f"  LEGAL L{hit['line']}: "
                f"{hit['text']}"
            )

    files_with_chunking = [
        row
        for row
        in rows
        if row[
            "chunk_hits"
        ]
    ]

    files_with_existing_legal_integration = [
        row
        for row
        in rows
        if (
            row[
                "chunk_hits"
            ]
            and row[
                "legal_address_hits"
            ]
        )
    ]

    top_score = (
        rows[
            0
        ][
            "score"
        ]
        if rows
        else 0
    )

    checks = {
        "p1_03_legal_addresses_hash_exact":
            frozen[
                "modules/legal_addresses.py"
            ][
                "match"
            ],

        "p1_03_xml_parser_hash_exact":
            frozen[
                "modules/xml_parser.py"
            ][
                "match"
            ],

        "production_python_files_found":
            bool(
                files
            ),

        "chunking_source_candidates_found":
            bool(
                files_with_chunking
            ),

        "top_candidate_has_positive_score":
            top_score
            > 0,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-04A1",
        "purpose":
            (
                "Read-only discovery of the production chunking implementation "
                "after P1-03 final GREEN. Finds chunk builders, metadata code, "
                "output code, and any pre-existing legal-address integration "
                "without assuming module names."
            ),
        "frozen_p1_03":
            frozen,
        "production_python_file_count":
            len(
                files
            ),
        "chunk_relevant_file_count":
            len(
                rows
            ),
        "files_with_chunk_hits":
            [
                row[
                    "path"
                ]
                for row
                in files_with_chunking
            ],
        "files_with_existing_chunk_legal_address_hits":
            [
                row[
                    "path"
                ]
                for row
                in files_with_existing_legal_integration
            ],
        "ranked_candidates":
            rows,
        "checks":
            checks,
        "overall_inventory_green":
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
    print("4. SUMMARY")
    print("=" * 120)
    print(
        "Files with chunking hits:",
        [
            row[
                "path"
            ]
            for row
            in files_with_chunking
        ],
    )
    print(
        "Files with chunking + existing legal-address hits:",
        [
            row[
                "path"
            ]
            for row
            in files_with_existing_legal_integration
        ],
    )
    print(
        "Top candidate:",
        (
            rows[
                0
            ][
                "path"
            ]
            if rows
            else None
        ),
    )

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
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
    print("6. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall source anatomy:",
        (
            "GREEN"
            if overall
            else "RED"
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

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
