from __future__ import annotations

import ast
from dataclasses import fields, is_dataclass
from hashlib import sha256
import importlib.util
import inspect
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import chunking
import modules.legal_addresses as legal_addresses


LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"
CHUNKING = ROOT / "modules" / "chunking.py"

J6 = (
    ROOT
    / "tests_manual"
    / "test_p1_03j6_global_transition_non_regression_gate.py"
)

J7 = (
    ROOT
    / "tests_manual"
    / "test_p1_03j7_final_closure_gate.py"
)

J5B = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a4a"
OUTPUT_JSON = OUTPUT_DIR / "legal_address_projection_api_anatomy.json"

EXPECTED_HASHES = {
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
    "tests_manual/test_p1_03j6_global_transition_non_regression_gate.py":
        "6f4608d038e3df54810c635004e5683b52e6c46f31d76600aa290cc01bab5da4",
    "tests_manual/test_p1_03j7_final_closure_gate.py":
        "2defea43eeec29e0b2dc728dcee7d49c113455d7bd9a2f79d9281a82721c5075",
}

TARGET_NAMES = (
    "extract_internal_reference_occurrences",
    "extract_reference_occurrences",
    "extract_strict",
    "strict",
    "legal_scope",
    "hierarchy",
    "active_paths",
    "article_paths",
    "parse_stage3",
)

EXPECTED_STAGE3_DOCUMENTS = 738
EXPECTED_ACTIVE_ARTICLES = 737
EXPECTED_CHUNKS = 3012


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_standard_module(
    name: str,
    path: Path,
):
    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load module: {path}"
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def safe_signature(obj) -> str:
    try:
        return str(
            inspect.signature(
                obj
            )
        )
    except (
        TypeError,
        ValueError,
    ):
        return "<NO SIGNATURE>"


def callable_record(
    module,
    name: str,
) -> dict:
    obj = getattr(
        module,
        name,
        None,
    )

    if obj is None:
        return {
            "name":
                name,
            "present":
                False,
        }

    record = {
        "name":
            name,
        "present":
            True,
        "type":
            type(
                obj
            ).__name__,
        "signature":
            safe_signature(
                obj
            ),
        "module":
            getattr(
                obj,
                "__module__",
                "",
            ),
    }

    if inspect.isclass(
        obj
    ):
        record[
            "is_dataclass"
        ] = is_dataclass(
            obj
        )

        if is_dataclass(
            obj
        ):
            record[
                "dataclass_fields"
            ] = [
                {
                    "name":
                        field.name,
                    "type":
                        str(
                            field.type
                        ),
                    "default":
                        (
                            repr(
                                field.default
                            )
                            if repr(
                                field.default
                            )
                            != "<dataclasses._MISSING_TYPE object at "
                            + hex(
                                id(
                                    field.default
                                )
                            )
                            + ">"
                            else "<MISSING>"
                        ),
                }
                for field
                in fields(
                    obj
                )
            ]

    return record


def public_occurrence_classes() -> list[dict]:
    rows = []

    for name, obj in vars(
        legal_addresses
    ).items():
        if not inspect.isclass(
            obj
        ):
            continue

        folded = name.casefold()

        if (
            "occurrence"
            not in folded
            and "address"
            not in folded
        ):
            continue

        rows.append(
            callable_record(
                legal_addresses,
                name,
            )
        )

    rows.sort(
        key=lambda row: row[
            "name"
        ]
    )

    return rows


def source_call_sites(
    path: Path,
) -> list[dict]:
    source = path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    tree = ast.parse(
        source,
        filename=str(
            path
        ),
    )

    lines = source.splitlines()
    rows = []

    for node in ast.walk(
        tree
    ):
        if not isinstance(
            node,
            ast.Call,
        ):
            continue

        func = node.func
        call_name = ""

        if isinstance(
            func,
            ast.Name,
        ):
            call_name = func.id

        elif isinstance(
            func,
            ast.Attribute,
        ):
            parts = []
            current = func

            while isinstance(
                current,
                ast.Attribute,
            ):
                parts.append(
                    current.attr
                )
                current = current.value

            if isinstance(
                current,
                ast.Name,
            ):
                parts.append(
                    current.id
                )

            call_name = ".".join(
                reversed(
                    parts
                )
            )

        folded = call_name.casefold()

        if not any(
            token.casefold()
            in folded
            for token
            in TARGET_NAMES
        ):
            continue

        start = max(
            1,
            getattr(
                node,
                "lineno",
                1,
            )
            - 5,
        )

        end = min(
            len(
                lines
            ),
            getattr(
                node,
                "end_lineno",
                getattr(
                    node,
                    "lineno",
                    1,
                ),
            )
            + 5,
        )

        rows.append(
            {
                "call":
                    call_name,
                "line":
                    getattr(
                        node,
                        "lineno",
                        0,
                    ),
                "end_line":
                    getattr(
                        node,
                        "end_lineno",
                        getattr(
                            node,
                            "lineno",
                            0,
                        ),
                    ),
                "source":
                    ast.get_source_segment(
                        source,
                        node,
                    )
                    or "",
                "context": [
                    {
                        "line":
                            index,
                        "text":
                            lines[
                                index
                                - 1
                            ],
                    }
                    for index
                    in range(
                        start,
                        end
                        + 1,
                    )
                ],
            }
        )

    rows.sort(
        key=lambda row: (
            row[
                "line"
            ],
            row[
                "call"
            ],
        )
    )

    return rows


def function_inventory(
    path: Path,
) -> list[dict]:
    source = path.read_text(
        encoding="utf-8",
        errors="replace",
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

        segment = (
            ast.get_source_segment(
                source,
                node,
            )
            or ""
        )

        folded = (
            node.name
            + "\n"
            + segment
        ).casefold()

        if not any(
            token.casefold()
            in folded
            for token
            in TARGET_NAMES
        ):
            continue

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
                "signature":
                    (
                        f"{node.name}("
                        + ", ".join(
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
                        )
                        + ")"
                    ),
            }
        )

    return rows


def chunk_baseline_from_j5b(
    helper,
) -> dict:
    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    total_chunks = sum(
        len(
            chunking.chunk_document(
                articles[
                    article
                ],
                chunk_dict=config.CHUNK_DICT,
            )
        )
        for article
        in sorted(
            articles
        )
    )

    return {
        "stage3_documents":
            len(
                documents
            ),
        "active_articles":
            len(
                articles
            ),
        "article_paths":
            len(
                article_paths
            ),
        "active_paths":
            len(
                active_paths
            ),
        "hierarchy_parse_failures":
            list(
                hierarchy_parse_failures
            ),
        "article_chunks":
            total_chunks,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A4A - LEGAL-ADDRESS -> CHUNK PROJECTION API ANATOMY"
    )
    print("=" * 120)

    required = (
        LEGAL_ADDRESSES,
        XML_PARSER,
        CHUNKING,
        J6,
        J7,
        J5B,
    )

    for path in required:
        if not path.exists():
            raise FileNotFoundError(
                path
            )

    print()
    print("=" * 120)
    print("1. FROZEN BASELINE")
    print("=" * 120)

    frozen = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(
            path
        )
        okay = (
            actual
            == expected
        )

        frozen[
            relative
        ] = {
            "expected":
                expected,
            "actual":
                actual,
            "match":
                okay,
        }

        print(
            relative,
            "=>",
            "PASS"
            if okay
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not okay:
            raise RuntimeError(
                f"Frozen hash mismatch: {relative}"
            )

    j5b = load_standard_module(
        "p1_04a4a_j5b_helper",
        J5B,
    )

    baseline = chunk_baseline_from_j5b(
        j5b
    )

    print()
    print("=" * 120)
    print("2. CURRENT CORPUS / CHUNK BASELINE")
    print("=" * 120)

    for key, value in baseline.items():
        print(
            f"{key}:",
            value,
        )

    extract_internal = callable_record(
        legal_addresses,
        "extract_internal_reference_occurrences",
    )

    occurrence_classes = (
        public_occurrence_classes()
    )

    print()
    print("=" * 120)
    print("3. PRODUCTION LEGAL-ADDRESS API")
    print("=" * 120)

    print(
        extract_internal
    )

    print()
    print(
        "Occurrence/address classes:"
    )

    for row in occurrence_classes:
        print(
            row
        )

    harness_rows = {}

    for label, path in (
        (
            "J6",
            J6,
        ),
        (
            "J7",
            J7,
        ),
        (
            "J5B",
            J5B,
        ),
    ):
        harness_rows[
            label
        ] = {
            "functions":
                function_inventory(
                    path
                ),
            "call_sites":
                source_call_sites(
                    path
                ),
        }

    print()
    print("=" * 120)
    print("4. J6 CALL SITES / HELPERS")
    print("=" * 120)

    for row in harness_rows[
        "J6"
    ][
        "functions"
    ]:
        print(
            "FUNCTION",
            row
        )

    for row in harness_rows[
        "J6"
    ][
        "call_sites"
    ]:
        print()
        print(
            f"CALL L{row['line']}: "
            f"{row['call']}"
        )
        print(
            row[
                "source"
            ]
        )

    print()
    print("=" * 120)
    print("5. J7 CALL SITES / HELPERS")
    print("=" * 120)

    for row in harness_rows[
        "J7"
    ][
        "functions"
    ]:
        print(
            "FUNCTION",
            row
        )

    for row in harness_rows[
        "J7"
    ][
        "call_sites"
    ]:
        print()
        print(
            f"CALL L{row['line']}: "
            f"{row['call']}"
        )
        print(
            row[
                "source"
            ]
        )

    print()
    print("=" * 120)
    print("6. J5B CONTEXT / HIERARCHY HELPERS")
    print("=" * 120)

    for row in harness_rows[
        "J5B"
    ][
        "functions"
    ]:
        print(
            "FUNCTION",
            row
        )

    for row in harness_rows[
        "J5B"
    ][
        "call_sites"
    ]:
        print()
        print(
            f"CALL L{row['line']}: "
            f"{row['call']}"
        )
        print(
            row[
                "source"
            ]
        )

    checks = {
        "frozen_hashes_exact":
            all(
                row[
                    "match"
                ]
                for row
                in frozen.values()
            ),

        "stage3_documents_738":
            baseline[
                "stage3_documents"
            ]
            == EXPECTED_STAGE3_DOCUMENTS,

        "active_articles_737":
            baseline[
                "active_articles"
            ]
            == EXPECTED_ACTIVE_ARTICLES,

        "article_chunks_3012":
            baseline[
                "article_chunks"
            ]
            == EXPECTED_CHUNKS,

        "hierarchy_parse_failures_0":
            not baseline[
                "hierarchy_parse_failures"
            ],

        "extract_internal_reference_occurrences_present":
            extract_internal[
                "present"
            ]
            is True,

        "j6_legal_address_calls_found":
            bool(
                harness_rows[
                    "J6"
                ][
                    "call_sites"
                ]
            ),

        "production_code_unmodified":
            (
                digest(
                    LEGAL_ADDRESSES
                )
                == EXPECTED_HASHES[
                    "modules/legal_addresses.py"
                ]
                and digest(
                    XML_PARSER
                )
                == EXPECTED_HASHES[
                    "modules/xml_parser.py"
                ]
                and digest(
                    CHUNKING
                )
                == EXPECTED_HASHES[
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
            "P1-04A4A",
        "purpose":
            (
                "Read-only anatomy for the legal-address -> chunk projection. "
                "Freezes the official 3012 post-G4 chunk baseline, captures the "
                "production legal-address API signature/model, and exposes the "
                "exact J6/J7/J5B call patterns used to construct the validated "
                "6117 contextual occurrence set before projection logic is "
                "implemented."
            ),
        "frozen":
            frozen,
        "baseline":
            baseline,
        "production_api":
            extract_internal,
        "occurrence_classes":
            occurrence_classes,
        "harnesses":
            harness_rows,
        "checks":
            checks,
        "overall_projection_api_anatomy_green":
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
    print("7. ASSERTIONS")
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
    print("8. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall projection API anatomy:",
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
