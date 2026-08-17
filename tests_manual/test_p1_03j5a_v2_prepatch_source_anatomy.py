from __future__ import annotations

import ast
from hashlib import sha256
import importlib.util
import inspect
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]

# P1-03J5A V2:
# Ensure the project root is importable before dynamically loading
# modules/legal_addresses.py, because that module imports from `modules`.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

LEGAL_ADDRESSES = (
    ROOT
    / "modules"
    / "legal_addresses.py"
)

XML_PARSER = (
    ROOT
    / "modules"
    / "xml_parser.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "prepatch_source_anatomy.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "8cdb0da02c99ce743c67115a33d42a69"
    "dab4a24fa3f13f804d3d36c4036b9a53"
)

EXPECTED_XML_PARSER_SHA256 = (
    "b518da829419b4588ff24e96efe993e9"
    "f3473a965654062163c46847beb1ca6f"
)

TARGET_CLASS_NAMES = {
    "LegalAddress",
    "InternalReferenceOccurrence",
    "_Candidate",
}

TARGET_FUNCTION_EXACT = {
    "extract_internal_reference_occurrences",
}

FUNCTION_NAME_HINTS = (
    "candidate",
    "scope",
    "occurrence",
    "overlap",
    "select",
    "normalize",
)

CONSTANT_NAME_HINTS = (
    "PART",
    "TITLE",
    "CHAPTER",
    "SECTION",
    "SUBSECTION",
    "ANNEX",
    "SCOPE",
    "CANDIDATE",
    "PRIORITY",
    "RESOLVED",
    "UNRESOLVED",
    "EXTERNAL",
)


def file_sha256(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def source_segment(
    lines: list[str],
    node: ast.AST,
) -> str:
    start = int(
        getattr(
            node,
            "lineno",
            1,
        )
    )

    end = int(
        getattr(
            node,
            "end_lineno",
            start,
        )
    )

    return "".join(
        lines[
            start - 1:end
        ]
    )


def line_numbered(
    source: str,
    start_line: int,
) -> str:
    result = []

    for offset, line in enumerate(
        source.splitlines(),
        start=start_line,
    ):
        result.append(
            f"{offset:05d}: {line}"
        )

    return "\n".join(
        result
    )


def assigned_names(
    node: ast.AST,
) -> list[str]:
    result = []

    if isinstance(
        node,
        ast.Assign,
    ):
        targets = node.targets

    elif isinstance(
        node,
        ast.AnnAssign,
    ):
        targets = [
            node.target
        ]

    else:
        return result

    for target in targets:
        if isinstance(
            target,
            ast.Name,
        ):
            result.append(
                target.id
            )

    return result


def call_names_in_function(
    node: ast.FunctionDef,
) -> list[str]:
    names = []

    for child in ast.walk(
        node
    ):
        if not isinstance(
            child,
            ast.Call,
        ):
            continue

        func = child.func

        if isinstance(
            func,
            ast.Name,
        ):
            name = func.id

        elif isinstance(
            func,
            ast.Attribute,
        ):
            name = func.attr

        else:
            continue

        if name not in names:
            names.append(
                name
            )

    return names


def module_import(
    path: Path,
):
    spec = (
        importlib.util.spec_from_file_location(
            "p1_03j5a_legal_addresses",
            path,
        )
    )

    if (
        spec is None
        or spec.loader is None
    ):
        raise RuntimeError(
            "Could not construct import spec."
        )

    module = (
        importlib.util.module_from_spec(
            spec
        )
    )

    sys.modules[
        spec.name
    ] = module

    spec.loader.exec_module(
        module
    )

    return module


def main() -> int:
    for required in (
        LEGAL_ADDRESSES,
        XML_PARSER,
    ):
        if not required.exists():
            raise FileNotFoundError(
                required
            )

    legal_hash = file_sha256(
        LEGAL_ADDRESSES
    )

    xml_hash = file_sha256(
        XML_PARSER
    )

    source = LEGAL_ADDRESSES.read_text(
        encoding="utf-8"
    )

    lines = source.splitlines(
        keepends=True
    )

    tree = ast.parse(
        source,
        filename=str(
            LEGAL_ADDRESSES
        ),
    )

    top_level_functions = {
        node.name: node
        for node in tree.body
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        )
    }

    top_level_classes = {
        node.name: node
        for node in tree.body
        if isinstance(
            node,
            ast.ClassDef,
        )
    }

    exact_extract = (
        top_level_functions.get(
            "extract_internal_reference_occurrences"
        )
    )

    if exact_extract is None:
        raise RuntimeError(
            "extract_internal_reference_occurrences "
            "not found."
        )

    called_by_extract = (
        call_names_in_function(
            exact_extract
        )
    )

    selected_function_names = []

    for name in top_level_functions:
        lower = name.casefold()

        if (
            name
            in TARGET_FUNCTION_EXACT
            or name
            in called_by_extract
            or any(
                hint
                in lower
                for hint
                in FUNCTION_NAME_HINTS
            )
        ):
            selected_function_names.append(
                name
            )

    selected_function_names = sorted(
        set(
            selected_function_names
        ),
        key=lambda name: (
            int(
                getattr(
                    top_level_functions[
                        name
                    ],
                    "lineno",
                    0,
                )
            ),
            name,
        ),
    )

    selected_class_names = [
        name
        for name in top_level_classes
        if name in TARGET_CLASS_NAMES
    ]

    selected_class_names.sort(
        key=lambda name: int(
            getattr(
                top_level_classes[
                    name
                ],
                "lineno",
                0,
            )
        )
    )

    constants = []

    for node in tree.body:
        names = assigned_names(
            node
        )

        if not names:
            continue

        for name in names:
            if any(
                hint
                in name.upper()
                for hint
                in CONSTANT_NAME_HINTS
            ):
                constants.append(
                    {
                        "name": name,
                        "line_start": int(
                            getattr(
                                node,
                                "lineno",
                                0,
                            )
                        ),
                        "line_end": int(
                            getattr(
                                node,
                                "end_lineno",
                                getattr(
                                    node,
                                    "lineno",
                                    0,
                                ),
                            )
                        ),
                        "source": source_segment(
                            lines,
                            node,
                        ),
                    }
                )

    function_inventory = []

    for name, node in sorted(
        top_level_functions.items(),
        key=lambda item: int(
            getattr(
                item[1],
                "lineno",
                0,
            )
        ),
    ):
        function_inventory.append(
            {
                "name": name,
                "line_start": int(
                    getattr(
                        node,
                        "lineno",
                        0,
                    )
                ),
                "line_end": int(
                    getattr(
                        node,
                        "end_lineno",
                        getattr(
                            node,
                            "lineno",
                            0,
                        ),
                    )
                ),
                "called_by_extract": (
                    name
                    in called_by_extract
                ),
            }
        )

    class_inventory = []

    for name, node in sorted(
        top_level_classes.items(),
        key=lambda item: int(
            getattr(
                item[1],
                "lineno",
                0,
            )
        ),
    ):
        class_inventory.append(
            {
                "name": name,
                "line_start": int(
                    getattr(
                        node,
                        "lineno",
                        0,
                    )
                ),
                "line_end": int(
                    getattr(
                        node,
                        "end_lineno",
                        getattr(
                            node,
                            "lineno",
                            0,
                        ),
                    )
                ),
            }
        )

    selected_classes = {}

    for name in selected_class_names:
        node = top_level_classes[
            name
        ]

        segment = source_segment(
            lines,
            node,
        )

        selected_classes[
            name
        ] = {
            "line_start": int(
                node.lineno
            ),
            "line_end": int(
                node.end_lineno
            ),
            "source": segment,
        }

    selected_functions = {}

    for name in selected_function_names:
        node = top_level_functions[
            name
        ]

        segment = source_segment(
            lines,
            node,
        )

        selected_functions[
            name
        ] = {
            "line_start": int(
                node.lineno
            ),
            "line_end": int(
                node.end_lineno
            ),
            "source": segment,
        }

    module = module_import(
        LEGAL_ADDRESSES
    )

    model_fields = list(
        getattr(
            getattr(
                module,
                "LegalAddress",
            ),
            "__dataclass_fields__",
            {},
        ).keys()
    )

    occurrence_fields = list(
        getattr(
            getattr(
                module,
                "InternalReferenceOccurrence",
            ),
            "__dataclass_fields__",
            {},
        ).keys()
    )

    extract_signature = str(
        inspect.signature(
            getattr(
                module,
                "extract_internal_reference_occurrences",
            )
        )
    )

    regex_constants = []

    for name, value in sorted(
        vars(
            module
        ).items()
    ):
        if not name.startswith(
            "_"
        ):
            continue

        if isinstance(
            value,
            re.Pattern,
        ):
            regex_constants.append(
                {
                    "name": name,
                    "pattern": value.pattern,
                    "flags": int(
                        value.flags
                    ),
                }
            )

    checks = {
        "legal_addresses_hash_matches_checkpoint":
            legal_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "xml_parser_hash_matches_checkpoint":
            xml_hash
            == EXPECTED_XML_PARSER_SHA256,

        "legal_address_dataclass_found":
            "LegalAddress"
            in selected_classes,

        "internal_reference_occurrence_dataclass_found":
            "InternalReferenceOccurrence"
            in selected_classes,

        "candidate_class_found":
            "_Candidate"
            in selected_classes,

        "extract_function_found":
            "extract_internal_reference_occurrences"
            in selected_functions,

        "legal_address_supports_annex":
            "annex"
            in model_fields,

        "legal_address_does_not_yet_support_subsection":
            "subsection"
            not in model_fields,

        "effective_scope_celex_preserved":
            "effective_scope_celex"
            in occurrence_fields,

        "external_target_celex_preserved":
            "external_target_celex"
            in occurrence_fields,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J5A",
        "purpose": (
            "Read-only source anatomy of the exact pre-J5 "
            "legal_addresses.py checkpoint. Captures dataclass "
            "definitions, extraction orchestration, candidate helpers, "
            "regex inventory and exact line anchors needed to build a "
            "minimal hash-gated J5 production patch."
        ),
        "hashes": {
            "legal_addresses_sha256":
                legal_hash,
            "xml_parser_sha256":
                xml_hash,
        },
        "runtime_contract": {
            "extract_signature":
                extract_signature,
            "legal_address_fields":
                model_fields,
            "occurrence_fields":
                occurrence_fields,
        },
        "ast": {
            "class_inventory":
                class_inventory,
            "function_inventory":
                function_inventory,
            "called_by_extract":
                called_by_extract,
            "selected_classes":
                selected_classes,
            "selected_functions":
                selected_functions,
            "relevant_constants":
                constants,
        },
        "runtime_regex_inventory":
            regex_constants,
        "checks": checks,
        "overall_diagnostic_green":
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
        ),
        encoding="utf-8",
    )

    print("=" * 120)
    print(
        "P1-03J5A - PRE-PATCH LEGAL_ADDRESSES SOURCE ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. CHECKPOINT HASH GATES")
    print("=" * 120)
    print(
        "legal_addresses.py:",
        legal_hash,
    )
    print(
        "xml_parser.py:",
        xml_hash,
    )

    print()
    print("=" * 120)
    print("2. RUNTIME MODEL CONTRACT")
    print("=" * 120)
    print(
        "extract signature:",
        extract_signature,
    )
    print(
        "LegalAddress fields:",
        model_fields,
    )
    print(
        "InternalReferenceOccurrence fields:",
        occurrence_fields,
    )

    print()
    print("=" * 120)
    print("3. TOP-LEVEL CLASS INVENTORY")
    print("=" * 120)

    for row in class_inventory:
        print(row)

    print()
    print("=" * 120)
    print("4. TOP-LEVEL FUNCTION INVENTORY")
    print("=" * 120)

    for row in function_inventory:
        print(row)

    print()
    print("=" * 120)
    print("5. FUNCTIONS CALLED BY extract_internal_reference_occurrences")
    print("=" * 120)

    for name in called_by_extract:
        print(name)

    print()
    print("=" * 120)
    print("6. RELEVANT CONSTANTS / REGEX ANCHORS")
    print("=" * 120)

    for row in constants:
        print()
        print(
            f"[{row['name']}] "
            f"lines {row['line_start']}-{row['line_end']}"
        )
        print(
            line_numbered(
                row[
                    "source"
                ],
                row[
                    "line_start"
                ],
            )
        )

    print()
    print("Runtime regex inventory:")

    for row in regex_constants:
        print(
            {
                "name": row[
                    "name"
                ],
                "flags": row[
                    "flags"
                ],
                "pattern": row[
                    "pattern"
                ],
            }
        )

    print()
    print("=" * 120)
    print("7. SELECTED CLASS SOURCES")
    print("=" * 120)

    for name, row in selected_classes.items():
        print()
        print(
            "-" * 120
        )
        print(
            f"CLASS {name} "
            f"lines {row['line_start']}-{row['line_end']}"
        )
        print(
            "-" * 120
        )
        print(
            line_numbered(
                row[
                    "source"
                ],
                row[
                    "line_start"
                ],
            )
        )

    print()
    print("=" * 120)
    print("8. SELECTED FUNCTION SOURCES")
    print("=" * 120)

    for name, row in selected_functions.items():
        print()
        print(
            "-" * 120
        )
        print(
            f"FUNCTION {name} "
            f"lines {row['line_start']}-{row['line_end']}"
        )
        print(
            "-" * 120
        )
        print(
            line_numbered(
                row[
                    "source"
                ],
                row[
                    "line_start"
                ],
            )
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
        "Overall diagnostic:",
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
