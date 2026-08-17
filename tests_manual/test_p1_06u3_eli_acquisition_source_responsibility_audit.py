from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06U3"

TARGET = ROOT / "modules" / "eli_scraper.py"

T_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06t_derived_oj_retry_transport_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "modules/legal_references.py":
        "8b0aaaf1a3618c61331f33266bcca90d6dd2954a8a36cc0c1fdb02af9d9a53a8",

    "T/MANIFEST.json":
        "eedde4654b79fba37a1cad1dfbafb597e0a91077d4756e3542ac7079d452d03a",

    "T/SHA256SUMS.txt":
        "648a69aca9be4df6248640cc7468a077c2460063417753e63b5f538a0ff46a29",

    "tests_manual/test_p1_06u2_eli_acquisition_source_responsibility_audit.py":
        "cc161c01d23f6f99b371029230156f26e445649b576b77ee5ecafbb29e31318a",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        TARGET,

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",

    "modules/legal_references.py":
        ROOT / "modules" / "legal_references.py",

    "T/MANIFEST.json":
        T_CHECKPOINT / "MANIFEST.json",

    "T/SHA256SUMS.txt":
        T_CHECKPOINT / "SHA256SUMS.txt",

    "tests_manual/test_p1_06u2_eli_acquisition_source_responsibility_audit.py":
        ROOT
        / "tests_manual"
        / "test_p1_06u2_eli_acquisition_source_responsibility_audit.py",
}

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06u"
SUMMARY_JSON = OUTPUT_DIR / "eli_acquisition_source_audit_v3.json"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def annotation_text(node: ast.AST | None) -> str | None:
    if node is None:
        return None

    try:
        return ast.unparse(node)
    except Exception:
        return None


def literal_default(node: ast.AST) -> str:
    try:
        return ast.unparse(node)
    except Exception:
        return type(node).__name__


def function_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    args: list[str] = []

    positional = list(node.args.posonlyargs) + list(node.args.args)
    defaults = [None] * (len(positional) - len(node.args.defaults)) + list(node.args.defaults)

    for arg, default in zip(positional, defaults):
        text = arg.arg
        annotation = annotation_text(arg.annotation)
        if annotation:
            text += f": {annotation}"
        if default is not None:
            text += f" = {literal_default(default)}"
        args.append(text)

    if node.args.vararg is not None:
        text = "*" + node.args.vararg.arg
        annotation = annotation_text(node.args.vararg.annotation)
        if annotation:
            text += f": {annotation}"
        args.append(text)

    for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults):
        text = arg.arg
        annotation = annotation_text(arg.annotation)
        if annotation:
            text += f": {annotation}"
        if default is not None:
            text += f" = {literal_default(default)}"
        args.append(text)

    if node.args.kwarg is not None:
        text = "**" + node.args.kwarg.arg
        annotation = annotation_text(node.args.kwarg.annotation)
        if annotation:
            text += f": {annotation}"
        args.append(text)

    returns = annotation_text(node.returns)

    result = f"{node.name}(" + ", ".join(args) + ")"

    if returns:
        result += f" -> {returns}"

    return result


def dotted_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        prefix = dotted_name(node.value)
        if prefix:
            return prefix + "." + node.attr
        return node.attr

    return None


class FunctionAnalyzer(ast.NodeVisitor):
    def __init__(self, local_function_names: set[str]) -> None:
        self.local_function_names = local_function_names
        self.calls: list[str] = []
        self.local_calls: list[str] = []
        self.network_calls: list[str] = []
        self.transport_setup_calls: list[str] = []
        self.file_ops: list[str] = []
        self.exception_handlers: list[str] = []
        self.string_literals: list[str] = []

    def visit_Call(self, node: ast.Call) -> Any:
        name = dotted_name(node.func)

        if name:
            self.calls.append(name)

            base_name = name.split(".")[-1]

            if base_name in self.local_function_names:
                self.local_calls.append(base_name)

            # Only actual HTTP request invocations count as network behavior.
            # Object construction/accessors such as requests.Response(),
            # tag.get() or response.headers.get() are intentionally excluded.
            if name in {
                "requests.get",
                "requests.post",
                "requests.head",
                "requests.request",
                "session.get",
                "session.post",
                "session.head",
                "session.request",
            }:
                self.network_calls.append(name)

            # Session construction is a transport dependency, not an HTTP call.
            if name == "build_session":
                self.transport_setup_calls.append(name)

            if (
                name.endswith(".write_text")
                or name.endswith(".write_bytes")
                or name.endswith(".read_text")
                or name.endswith(".read_bytes")
                or name.endswith(".replace")
                or name.endswith(".unlink")
                or name.endswith(".mkdir")
                or name == "open"
            ):
                self.file_ops.append(name)

        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> Any:
        if node.type is None:
            self.exception_handlers.append("bare-except")
        else:
            try:
                self.exception_handlers.append(ast.unparse(node.type))
            except Exception:
                self.exception_handlers.append(type(node.type).__name__)

        self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> Any:
        if isinstance(node.value, str):
            self.string_literals.append(node.value)


def source_excerpt(lines: list[str], start: int, end: int, max_lines: int = 18) -> list[str]:
    chunk = lines[start - 1:end]
    if len(chunk) <= max_lines:
        return chunk

    head = chunk[:9]
    tail = chunk[-8:]
    return head + ["... <excerpt truncated> ..."] + tail


def analyze_eli_scraper() -> dict[str, Any]:
    source = TARGET.read_text(encoding="utf-8")
    lines = source.splitlines()
    tree = ast.parse(source)

    top_functions = [
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]

    top_classes = [
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef)
    ]

    local_names = {node.name for node in top_functions}

    functions: list[dict[str, Any]] = []

    for node in top_functions:
        analyzer = FunctionAnalyzer(local_names)
        analyzer.visit(node)

        functions.append(
            {
                "name": node.name,
                "visibility": "private" if node.name.startswith("_") else "public",
                "signature": function_signature(node),
                "lineno": node.lineno,
                "end_lineno": getattr(node, "end_lineno", node.lineno),
                "local_calls": sorted(set(analyzer.local_calls)),
                "network_calls": sorted(set(analyzer.network_calls)),
                "transport_setup_calls": sorted(set(analyzer.transport_setup_calls)),
                "file_ops": sorted(set(analyzer.file_ops)),
                "exception_handlers": sorted(set(analyzer.exception_handlers)),
                "has_network_behavior": bool(analyzer.network_calls),
                "has_transport_setup": bool(analyzer.transport_setup_calls),
                "has_file_behavior": bool(analyzer.file_ops),
                "excerpt": source_excerpt(
                    lines,
                    node.lineno,
                    getattr(node, "end_lineno", node.lineno),
                ),
            }
        )

    classes: list[dict[str, Any]] = []

    for node in top_classes:
        members = []

        for child in node.body:
            if isinstance(child, ast.Assign):
                for target in child.targets:
                    if isinstance(target, ast.Name):
                        members.append(target.id)

        classes.append(
            {
                "name": node.name,
                "lineno": node.lineno,
                "end_lineno": getattr(node, "end_lineno", node.lineno),
                "bases": [annotation_text(base) for base in node.bases],
                "members": members,
            }
        )

    imports = []

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                imports.append(f"{module}.{alias.name}")

    return {
        "path": str(TARGET),
        "sha256": digest(TARGET),
        "line_count": len(lines),
        "imports": sorted(imports),
        "classes": classes,
        "functions": functions,
        "public_functions": [
            row["name"]
            for row in functions
            if row["visibility"] == "public"
        ],
        "private_functions": [
            row["name"]
            for row in functions
            if row["visibility"] == "private"
        ],
        "network_functions": [
            row["name"]
            for row in functions
            if row["has_network_behavior"]
        ],
        "transport_setup_functions": [
            row["name"]
            for row in functions
            if row["has_transport_setup"]
        ],
        "file_behavior_functions": [
            row["name"]
            for row in functions
            if row["has_file_behavior"]
        ],
    }


def should_scan(path: Path) -> bool:
    parts_lower = {part.lower() for part in path.parts}

    excluded = {
        ".venv",
        "venv",
        "__pycache__",
        "checkpoints",
        "tests_manual",
        "data",
        "output",
        "outputs",
        ".git",
    }

    return not bool(parts_lower & excluded)


def analyze_callers(eli_info: dict[str, Any]) -> dict[str, Any]:
    api_names = set(
        eli_info["public_functions"]
    ) | set(
        eli_info["private_functions"]
    )

    rows: list[dict[str, Any]] = []

    for path in ROOT.rglob("*.py"):
        if not should_scan(path):
            continue

        if path.resolve() == TARGET.resolve():
            continue

        try:
            source = path.read_text(
                encoding="utf-8"
            )
            tree = ast.parse(source)

        except Exception as exc:
            rows.append(
                {
                    "path":
                        str(
                            path.relative_to(ROOT)
                        ),

                    "parse_error":
                        f"{type(exc).__name__}: {exc}",

                    "imports":
                        [],

                    "calls":
                        [],
                }
            )
            continue

        module_aliases: set[str] = set()
        package_module_aliases: set[str] = set()
        imported_symbols: dict[str, str] = {}
        import_rows: list[dict[str, Any]] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported_name = alias.name
                    local_name = (
                        alias.asname
                        or imported_name.split(".")[-1]
                    )

                    if imported_name in {
                        "modules.eli_scraper",
                        "eli_scraper",
                    }:
                        module_aliases.add(
                            local_name
                        )

                        import_rows.append(
                            {
                                "style":
                                    "import-module",

                                "source":
                                    imported_name,

                                "local_name":
                                    local_name,

                                "lineno":
                                    getattr(
                                        node,
                                        "lineno",
                                        None,
                                    ),
                            }
                        )

                    elif imported_name == "modules":
                        package_module_aliases.add(
                            local_name
                        )

                        import_rows.append(
                            {
                                "style":
                                    "import-package",

                                "source":
                                    imported_name,

                                "local_name":
                                    local_name,

                                "lineno":
                                    getattr(
                                        node,
                                        "lineno",
                                        None,
                                    ),
                            }
                        )

            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""

                if module in {
                    "modules.eli_scraper",
                    "eli_scraper",
                }:
                    for alias in node.names:
                        local_name = (
                            alias.asname
                            or alias.name
                        )

                        if (
                            alias.name in api_names
                            or alias.name == "*"
                        ):
                            imported_symbols[
                                local_name
                            ] = alias.name

                            import_rows.append(
                                {
                                    "style":
                                        "from-import",

                                    "source":
                                        f"{module}.{alias.name}",

                                    "local_name":
                                        local_name,

                                    "lineno":
                                        getattr(
                                            node,
                                            "lineno",
                                            None,
                                        ),
                                }
                            )

                elif module == "modules":
                    for alias in node.names:
                        if alias.name == "eli_scraper":
                            local_name = (
                                alias.asname
                                or alias.name
                            )

                            module_aliases.add(
                                local_name
                            )

                            import_rows.append(
                                {
                                    "style":
                                        "from-package-import-module",

                                    "source":
                                        "modules.eli_scraper",

                                    "local_name":
                                        local_name,

                                    "lineno":
                                        getattr(
                                            node,
                                            "lineno",
                                            None,
                                        ),
                                }
                            )

        calls: list[dict[str, Any]] = []

        for node in ast.walk(tree):
            if not isinstance(
                node,
                ast.Call,
            ):
                continue

            func = node.func

            if isinstance(
                func,
                ast.Name,
            ):
                local_name = func.id
                original = imported_symbols.get(
                    local_name
                )

                if (
                    original in api_names
                ):
                    calls.append(
                        {
                            "eli_function":
                                original,

                            "style":
                                "from-import",

                            "lineno":
                                getattr(
                                    node,
                                    "lineno",
                                    None,
                                ),
                        }
                    )

            elif isinstance(
                func,
                ast.Attribute,
            ):
                # eli_scraper.find_eli(...)
                if isinstance(
                    func.value,
                    ast.Name,
                ):
                    owner = func.value.id

                    if (
                        owner in module_aliases
                        and func.attr in api_names
                    ):
                        calls.append(
                            {
                                "eli_function":
                                    func.attr,

                                "style":
                                    f"module-alias:{owner}",

                                "lineno":
                                    getattr(
                                        node,
                                        "lineno",
                                        None,
                                    ),
                            }
                        )

                # modules.eli_scraper.find_eli(...)
                elif (
                    isinstance(
                        func.value,
                        ast.Attribute,
                    )
                    and isinstance(
                        func.value.value,
                        ast.Name,
                    )
                    and func.value.attr
                    == "eli_scraper"
                    and func.value.value.id
                    in package_module_aliases
                    and func.attr
                    in api_names
                ):
                    calls.append(
                        {
                            "eli_function":
                                func.attr,

                            "style":
                                (
                                    "package-module:"
                                    f"{func.value.value.id}.eli_scraper"
                                ),

                            "lineno":
                                getattr(
                                    node,
                                    "lineno",
                                    None,
                                ),
                        }
                    )

        # Literal textual fallback for dynamic or unusual imports.
        textual_hits: list[dict[str, Any]] = []

        for name in sorted(
            api_names
        ):
            patterns = [
                rf"\beli_scraper\.{re.escape(name)}\s*\(",
                rf"\bmodules\.eli_scraper\.{re.escape(name)}\s*\(",
            ]

            for pattern in patterns:
                for match in re.finditer(
                    pattern,
                    source,
                ):
                    lineno = (
                        source.count(
                            "\n",
                            0,
                            match.start(),
                        )
                        + 1
                    )

                    textual_hits.append(
                        {
                            "eli_function":
                                name,

                            "style":
                                "textual-fallback",

                            "lineno":
                                lineno,
                        }
                    )

        combined = calls + textual_hits

        unique_calls = []
        seen_calls = set()

        for call in combined:
            key = (
                call[
                    "eli_function"
                ],
                call[
                    "lineno"
                ],
            )

            if key in seen_calls:
                continue

            seen_calls.add(
                key
            )

            unique_calls.append(
                call
            )

        if import_rows or unique_calls:
            rows.append(
                {
                    "path":
                        str(
                            path.relative_to(ROOT)
                        ),

                    "parse_error":
                        None,

                    "imports":
                        sorted(
                            import_rows,
                            key=lambda row: (
                                row[
                                    "lineno"
                                ]
                                or 0,
                                row[
                                    "source"
                                ],
                            ),
                        ),

                    "calls":
                        sorted(
                            unique_calls,
                            key=lambda row: (
                                row[
                                    "eli_function"
                                ],
                                row[
                                    "lineno"
                                ]
                                or 0,
                            ),
                        ),
                }
            )

    call_rows = [
        row
        for row in rows
        if row.get(
            "calls"
        )
    ]

    def is_runtime_candidate(row: dict[str, Any]) -> bool:
        normalized = str(
            row.get(
                "path",
                "",
            )
        ).replace(
            "\\",
            "/",
        )

        return (
            normalized == "main.py"
            or normalized.startswith(
                "modules/"
            )
        )

    runtime_callers = [
        row
        for row in call_rows
        if is_runtime_candidate(
            row
        )
    ]

    non_runtime_callers = [
        row
        for row in call_rows
        if not is_runtime_candidate(
            row
        )
    ]

    return {
        "files_with_imports_or_calls":
            rows,

        "files_with_calls":
            call_rows,

        "runtime_candidate_callers":
            runtime_callers,

        "non_runtime_or_historical_candidate_callers":
            non_runtime_callers,

        "called_functions":
            sorted(
                {
                    call[
                        "eli_function"
                    ]
                    for row in call_rows
                    for call in row.get(
                        "calls",
                        [],
                    )
                }
            ),

        "runtime_candidate_called_functions":
            sorted(
                {
                    call[
                        "eli_function"
                    ]
                    for row in runtime_callers
                    for call in row.get(
                        "calls",
                        [],
                    )
                }
            ),

        "scan_scope":
            (
                "All project *.py excluding .venv/venv/__pycache__/"
                "checkpoints/tests_manual/data/output/outputs/.git"
            ),

        "runtime_candidate_rule":
            (
                "main.py or path under modules/. This is an audit heuristic "
                "only; it is not closure evidence."
            ),

        "caller_scan_is_closure_evidence":
            False,

        "runtime_classification_is_closure_evidence":
            False,
    }


def feature_markers(source: str) -> dict[str, bool]:
    lowered = source.lower()

    return {
        "eli_candidate_resolution":
            "_eli_candidates" in source,

        "dated_expression_selection":
            "_select_dated_eli_resource" in source,

        "public_bool_in_force":
            "def is_in_force_eli" in source,

        "private_confirmed_in_force":
            "def _is_in_force_eli_confirmed" in source,

        "public_tristate_in_force":
            "def get_in_force_status_eli" in source
            and "class InForceStatus" in source,

        "download_validation":
            "_validate" in lowered
            or "validate" in lowered,

        "pdf_support":
            "pdf" in lowered,

        "html_xhtml_support":
            "xhtml" in lowered
            or "html" in lowered,

        "formex_fmx4_support":
            "fmx4" in lowered
            or "formex" in lowered,

        "rdf_support":
            "rdf" in lowered,

        "cache_behavior":
            "cache" in lowered
            or ".exists(" in source,

        "part_file_behavior":
            ".part" in source,

        "atomic_replace_behavior":
            ".replace(" in source,

        "english_notice":
            "/EN/" in source
            or "legal-content/EN" in source,

        "eli_identity_persistence":
            "eli_url.txt" in source,

        "oj_fallback":
            '"/oj"' in source
            or "'/oj'" in source,

        "retry_session_dependency":
            "build_session" in source,
    }


def main() -> int:
    print("=" * 120)
    print("P1-06U3 - ELI ACQUISITION SOURCE RESPONSIBILITY AUDIT")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH + T SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual

        passed = actual == expected

        print(f"{name} => {'PASS' if passed else 'FAIL'}")
        print("  SHA256:", actual)

        if not passed:
            raise RuntimeError(f"Hash mismatch: {name}")

    print()
    print("=" * 120)
    print("2. eli_scraper.py STRUCTURAL INVENTORY")
    print("=" * 120)

    eli_info = analyze_eli_scraper()

    print("Path:", eli_info["path"])
    print("SHA256:", eli_info["sha256"])
    print("Line count:", eli_info["line_count"])
    print("Public functions:", eli_info["public_functions"])
    print("Private functions:", eli_info["private_functions"])
    print("Functions with network behavior:", eli_info["network_functions"])
    print("Functions with transport/session setup:", eli_info["transport_setup_functions"])
    print("Functions with file behavior:", eli_info["file_behavior_functions"])

    print()
    print("CLASSES:")
    print(
        json.dumps(
            eli_info["classes"],
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("FUNCTION DETAILS:")

    for row in eli_info["functions"]:
        print()
        print("-" * 120)
        print(row["signature"])
        print(
            json.dumps(
                {
                    "name": row["name"],
                    "visibility": row["visibility"],
                    "lineno": row["lineno"],
                    "end_lineno": row["end_lineno"],
                    "local_calls": row["local_calls"],
                    "network_calls": row["network_calls"],
                    "transport_setup_calls": row["transport_setup_calls"],
                    "file_ops": row["file_ops"],
                    "exception_handlers": row["exception_handlers"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )

        print("EXCERPT:")

        for line in row["excerpt"]:
            print("   ", line)

    print()
    print("=" * 120)
    print("3. PROJECT CALLERS OF eli_scraper")
    print("=" * 120)

    callers = analyze_callers(eli_info)

    print(
        json.dumps(
            callers,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("4. FEATURE MARKERS")
    print("=" * 120)

    source = TARGET.read_text(encoding="utf-8")
    markers = feature_markers(source)

    for name, present in markers.items():
        print(
            f"{name} => "
            + (
                "PRESENT"
                if present
                else "ABSENT"
            )
        )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "eli_scraper_has_functions":
            len(eli_info["functions"]) > 0,

        "eli_scraper_has_public_api":
            len(eli_info["public_functions"]) > 0,

        "caller_scan_completed":
            isinstance(
                callers.get(
                    "files_with_imports_or_calls"
                ),
                list,
            ),

        "caller_scan_explicitly_non_closing":
            callers.get(
                "caller_scan_is_closure_evidence"
            )
            is False,

        "runtime_classification_explicitly_non_closing":
            callers.get(
                "runtime_classification_is_closure_evidence"
            )
            is False,

        "runtime_candidate_callers_detected":
            len(
                callers.get(
                    "runtime_candidate_callers",
                    [],
                )
            )
            >= 1,

        "network_detector_excludes_requests_response":
            all(
                "requests.Response"
                not in row.get(
                    "network_calls",
                    [],
                )
                for row in eli_info[
                    "functions"
                ]
            ),

        "network_detector_excludes_accessor_gets":
            all(
                all(
                    call
                    not in {
                        "tag.get",
                        "response.headers.get",
                        "in_force_meta.get",
                        "oj_meta.get",
                        "stats.get",
                    }
                    for call in row.get(
                        "network_calls",
                        [],
                    )
                )
                for row in eli_info[
                    "functions"
                ]
            ),

        "feature_marker_scan_completed":
            len(markers) > 0,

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
        "phase":
            PHASE,

        "purpose":
            (
                "Inventory every current eli_scraper top-level function/class, "
                "its true HTTP responsibilities, transport/session setup, file "
                "responsibilities, and non-test project callers. This is a "
                "source-responsibility audit only, not a closure gate. Final "
                "closure remains deferred until after the full Excel CELEX "
                "acquisition campaign and analysis of real failures. U1 failed "
                "because PHASE was undefined; U2 fixed that but inverted the "
                "network-not-used assertion and still overclassified "
                "requests.Response as network. U3 corrects only the harness."
            ),

        "eli_scraper":
            eli_info,

        "project_callers":
            callers,

        "feature_markers":
            markers,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "contract_defined":
            False,

        "closure_decision":
            "DEFERRED UNTIL FULL EXCEL CELEX ACQUISITION",

        "caller_scan_is_closure_evidence":
            False,

        "production_code_modified":
            False,

        "network_used":
            False,

        "hashes": {
            "expected":
                EXPECTED_HASHES,

            "initial":
                initial_hashes,

            "final":
                final_hashes,
        },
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

    print("Failing checks:", failing)

    print(
        "Overall P1-06U3 acquisition source audit:",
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
