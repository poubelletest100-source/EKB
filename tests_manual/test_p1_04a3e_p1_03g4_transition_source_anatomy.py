from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]

CURRENT_XML = ROOT / "modules" / "xml_parser.py"
CURRENT_CHUNKING = ROOT / "modules" / "chunking.py"

P1_03D_XML = (
    ROOT
    / "checkpoints"
    / "p1_03d_green_20260815"
    / "modules"
    / "xml_parser.py"
)

P1_03G_XML = (
    ROOT
    / "checkpoints"
    / "p1_03g_green_20260815"
    / "modules"
    / "xml_parser.py"
)

G4A_TEST = (
    ROOT
    / "checkpoints"
    / "p1_03g_green_20260815"
    / "tests_manual"
    / "test_p1_03g4a_production_transition_exact.py"
)

G4_PATCH = (
    ROOT
    / "tests_manual"
    / "apply_p1_03g4_structural_boundaries.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a3e"
OUTPUT_JSON = OUTPUT_DIR / "p1_03g4_transition_source_anatomy.json"

EXPECTED_CURRENT_HASHES = {
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
}

EXPECTED_D_HASH = (
    "93d8c18784d072e7de0f492f2f3889b155eab152444407f3a2a77c4b28796238"
)

EXPECTED_G_HASH = (
    "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f"
)

INTERESTING_NAMES = (
    "chunk",
    "document",
    "article",
    "render",
    "proposed",
    "current",
    "stage3",
    "parse",
    "load",
)

INTERESTING_TEXT = (
    "3012",
    "3030",
    "3133",
    "chunk",
    "structural",
    "GenericTag",
    "proposed",
    "current",
    "json",
    "xml",
)

BACKUP_PATTERNS = (
    "xml_parser.py.bak_p1_03g4",
    "*xml_parser*bak*p1_03g4*",
    "*p1_03g4*xml_parser*",
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def read_source(path: Path) -> str:
    return path.read_text(
        encoding="utf-8",
        errors="replace",
    )


def function_inventory(path: Path) -> list[dict]:
    source = read_source(
        path
    )

    tree = ast.parse(
        source,
        filename=str(
            path
        ),
    )

    rows = []

    for node in tree.body:
        if not isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            continue

        name_folded = node.name.casefold()

        if not any(
            token in name_folded
            for token
            in INTERESTING_NAMES
        ):
            continue

        segment = (
            ast.get_source_segment(
                source,
                node,
            )
            or ""
        )

        text_folded = segment.casefold()

        score = sum(
            text_folded.count(
                token.casefold()
            )
            for token
            in INTERESTING_TEXT
        )

        rows.append(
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
                "args": [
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
                "interesting_score":
                    score,
                "source":
                    segment,
            }
        )

    rows.sort(
        key=lambda row: (
            -row[
                "interesting_score"
            ],
            row[
                "line"
            ],
        )
    )

    return rows


def assignment_inventory(path: Path) -> list[dict]:
    source = read_source(
        path
    )

    tree = ast.parse(
        source,
        filename=str(
            path
        ),
    )

    rows = []

    for node in ast.walk(
        tree
    ):
        if not isinstance(
            node,
            (
                ast.Assign,
                ast.AnnAssign,
            ),
        ):
            continue

        names = []

        if isinstance(
            node,
            ast.Assign,
        ):
            targets = node.targets
        else:
            targets = [
                node.target
            ]

        for target in targets:
            if isinstance(
                target,
                ast.Name,
            ):
                names.append(
                    target.id
                )

        if not names:
            continue

        if not any(
            any(
                token in name.casefold()
                for token
                in (
                    "chunk",
                    "doc",
                    "article",
                    "current",
                    "proposed",
                    "stage3",
                )
            )
            for name
            in names
        ):
            continue

        segment = (
            ast.get_source_segment(
                source,
                node,
            )
            or ""
        )

        rows.append(
            {
                "names":
                    names,
                "line":
                    node.lineno,
                "source":
                    segment,
            }
        )

    rows.sort(
        key=lambda row: row[
            "line"
        ]
    )

    return rows


def line_windows(
    path: Path,
    patterns: tuple[str, ...],
    *,
    context: int = 5,
    max_rows: int = 120,
) -> list[dict]:
    lines = read_source(
        path
    ).splitlines()

    rows = []

    for index, line in enumerate(
        lines
    ):
        matched = [
            pattern
            for pattern
            in patterns
            if pattern.casefold()
            in line.casefold()
        ]

        if not matched:
            continue

        start = max(
            0,
            index - context,
        )

        end = min(
            len(
                lines
            ),
            index + context + 1,
        )

        rows.append(
            {
                "line":
                    index + 1,
                "patterns":
                    matched,
                "context": [
                    {
                        "line":
                            i + 1,
                        "text":
                            lines[
                                i
                            ],
                    }
                    for i
                    in range(
                        start,
                        end,
                    )
                ],
            }
        )

        if len(
            rows
        ) >= max_rows:
            break

    return rows


def backup_candidates() -> list[dict]:
    found = {}

    search_roots = [
        ROOT,
        ROOT
        / "checkpoints"
        / "p1_03g_green_20260815",
    ]

    for search_root in search_roots:
        if not search_root.exists():
            continue

        for pattern in BACKUP_PATTERNS:
            for path in search_root.rglob(
                pattern
            ):
                if not path.is_file():
                    continue

                try:
                    relative = str(
                        path.relative_to(
                            ROOT
                        )
                    ).replace(
                        "\\",
                        "/",
                    )
                except ValueError:
                    relative = str(
                        path
                    )

                found[
                    relative
                ] = {
                    "path":
                        relative,
                    "sha256":
                        digest(
                            path
                        ),
                    "size_bytes":
                        path.stat().st_size,
                    "matches_p1_03d_xml":
                        digest(
                            path
                        )
                        == EXPECTED_D_HASH,
                    "matches_p1_03g_xml":
                        digest(
                            path
                        )
                        == EXPECTED_G_HASH,
                }

    return [
        found[
            key
        ]
        for key
        in sorted(
            found
        )
    ]


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A3E - P1-03G4 TRANSITION SOURCE ANATOMY"
    )
    print("=" * 120)

    required = (
        CURRENT_XML,
        CURRENT_CHUNKING,
        P1_03D_XML,
        P1_03G_XML,
        G4A_TEST,
        G4_PATCH,
    )

    for path in required:
        if not path.exists():
            raise FileNotFoundError(
                path
            )

    print()
    print("=" * 120)
    print("1. FROZEN HASHES")
    print("=" * 120)

    current_hashes = {
        "modules/xml_parser.py":
            digest(
                CURRENT_XML
            ),
        "modules/chunking.py":
            digest(
                CURRENT_CHUNKING
            ),
    }

    historical_hashes = {
        "p1_03d_xml_parser":
            digest(
                P1_03D_XML
            ),
        "p1_03g_xml_parser":
            digest(
                P1_03G_XML
            ),
        "g4a_test":
            digest(
                G4A_TEST
            ),
        "g4_patch":
            digest(
                G4_PATCH
            ),
    }

    for relative, expected in EXPECTED_CURRENT_HASHES.items():
        actual = current_hashes[
            relative
        ]

        print(
            relative,
            "=>",
            "PASS"
            if actual == expected
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if actual != expected:
            raise RuntimeError(
                f"Current frozen hash mismatch: {relative}"
            )

    print(
        "P1-03d xml_parser SHA256:",
        historical_hashes[
            "p1_03d_xml_parser"
        ],
    )
    print(
        "P1-03g xml_parser SHA256:",
        historical_hashes[
            "p1_03g_xml_parser"
        ],
    )
    print(
        "G4A test SHA256:",
        historical_hashes[
            "g4a_test"
        ],
    )
    print(
        "G4 patch SHA256:",
        historical_hashes[
            "g4_patch"
        ],
    )

    backups = backup_candidates()

    print()
    print("=" * 120)
    print("2. G4 BACKUP CANDIDATES")
    print("=" * 120)
    print(
        "Backup candidate count:",
        len(
            backups
        ),
    )

    for row in backups:
        print(
            row
        )

    functions = function_inventory(
        G4A_TEST
    )

    assignments = assignment_inventory(
        G4A_TEST
    )

    print()
    print("=" * 120)
    print("3. G4A RELEVANT FUNCTION INVENTORY")
    print("=" * 120)

    for row in functions:
        print()
        print(
            {
                "name":
                    row[
                        "name"
                    ],
                "line":
                    row[
                        "line"
                    ],
                "end_line":
                    row[
                        "end_line"
                    ],
                "args":
                    row[
                        "args"
                    ],
                "interesting_score":
                    row[
                        "interesting_score"
                    ],
            }
        )

    print()
    print("=" * 120)
    print("4. G4A CHUNK / DOCUMENT ASSIGNMENTS")
    print("=" * 120)

    for row in assignments:
        print(
            f"L{row['line']} {row['names']}: "
            f"{row['source']}"
        )

    windows = line_windows(
        G4A_TEST,
        (
            "3012",
            "3030",
            "chunk_document",
            "chunk",
            "proposed_documents",
            "current_documents",
            "parse_stage3",
            "xml_parser",
            "structural",
        ),
        context=6,
        max_rows=100,
    )

    print()
    print("=" * 120)
    print("5. G4A KEY SOURCE WINDOWS")
    print("=" * 120)

    for row in windows:
        print()
        print(
            f"match L{row['line']} patterns={row['patterns']}"
        )

        for context_row in row[
            "context"
        ]:
            marker = (
                ">>"
                if context_row[
                    "line"
                ]
                == row[
                    "line"
                ]
                else "  "
            )

            print(
                f"{marker} L{context_row['line']}: "
                f"{context_row['text']}"
            )

    patch_windows = line_windows(
        G4_PATCH,
        (
            "BACKUP",
            "STRUCTURAL_SUFFIXES",
            "structural_boundaries",
            "Article opt-in",
            "GenericTag production suffix",
            "scope renderer structural suffix",
        ),
        context=4,
        max_rows=80,
    )

    print()
    print("=" * 120)
    print("6. G4 PATCH SOURCE WINDOWS")
    print("=" * 120)

    for row in patch_windows:
        print()
        print(
            f"match L{row['line']} patterns={row['patterns']}"
        )

        for context_row in row[
            "context"
        ]:
            marker = (
                ">>"
                if context_row[
                    "line"
                ]
                == row[
                    "line"
                ]
                else "  "
            )

            print(
                f"{marker} L{context_row['line']}: "
                f"{context_row['text']}"
            )

    backup_matches_d = [
        row
        for row
        in backups
        if row[
            "matches_p1_03d_xml"
        ]
    ]

    checks = {
        "current_hashes_exact":
            current_hashes
            == EXPECTED_CURRENT_HASHES,

        "p1_03d_xml_hash_exact":
            historical_hashes[
                "p1_03d_xml_parser"
            ]
            == EXPECTED_D_HASH,

        "p1_03g_xml_hash_exact":
            historical_hashes[
                "p1_03g_xml_parser"
            ]
            == EXPECTED_G_HASH,

        "p1_03d_and_p1_03g_xml_differ":
            historical_hashes[
                "p1_03d_xml_parser"
            ]
            != historical_hashes[
                "p1_03g_xml_parser"
            ],

        "g4a_source_inventory_nonempty":
            bool(
                functions
            )
            and bool(
                windows
            ),

        "g4_patch_source_inventory_nonempty":
            bool(
                patch_windows
            ),

        "production_code_unmodified":
            (
                digest(
                    CURRENT_XML
                )
                == EXPECTED_CURRENT_HASHES[
                    "modules/xml_parser.py"
                ]
                and digest(
                    CURRENT_CHUNKING
                )
                == EXPECTED_CURRENT_HASHES[
                    "modules/chunking.py"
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
            "P1-04A3E",
        "purpose":
            (
                "Read-only source anatomy of the P1-03G4 structural-boundary "
                "transition. Identifies the exact predecessor backup if present "
                "and exposes how the frozen G4A transition test builds current/"
                "proposed documents and chunks before any causal claim about the "
                "historical 3030 -> 3012 delta."
            ),
        "current_hashes":
            current_hashes,
        "historical_hashes":
            historical_hashes,
        "backup_candidates":
            backups,
        "backup_candidates_matching_p1_03d":
            backup_matches_d,
        "g4a_functions":
            functions,
        "g4a_assignments":
            assignments,
        "g4a_key_windows":
            windows,
        "g4_patch_windows":
            patch_windows,
        "checks":
            checks,
        "overall_source_anatomy_green":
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
    print("7. SUMMARY")
    print("=" * 120)
    print(
        "P1-03d xml SHA:",
        historical_hashes[
            "p1_03d_xml_parser"
        ],
    )
    print(
        "P1-03g xml SHA:",
        historical_hashes[
            "p1_03g_xml_parser"
        ],
    )
    print(
        "Backup candidates matching P1-03d:",
        [
            row[
                "path"
            ]
            for row
            in backup_matches_d
        ],
    )
    print(
        "Relevant G4A functions:",
        [
            row[
                "name"
            ]
            for row
            in functions
        ],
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
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall P1-03G4 source anatomy:",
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

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
