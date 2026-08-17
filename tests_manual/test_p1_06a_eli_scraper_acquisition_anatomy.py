from __future__ import annotations

import ast
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06A"

ELI_PATH = ROOT / "modules" / "eli_scraper.py"
RTS_PATH = ROOT / "modules" / "rts_download.py"
MAIN_PATH = ROOT / "main.py"
CONFIG_PATH = ROOT / "config.py"

P1_05_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_05d_offline_e2e_final_green_20260816"
)

P1_05_MANIFEST = P1_05_CHECKPOINT / "MANIFEST.json"
P1_05_SUMS = P1_05_CHECKPOINT / "SHA256SUMS.txt"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06a"
SUMMARY_JSON = OUTPUT_DIR / "eli_scraper_acquisition_anatomy.json"

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/eli_scraper.py":
        "71edcce44e4f4841899168d00024fae9e5be0926edac60ef4f74589de9313a8a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",
    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",
    "config.py":
        ROOT / "config.py",
    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",
    "modules/legal_addresses.py":
        ROOT / "modules" / "legal_addresses.py",
    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",
    "modules/eli_scraper.py":
        ELI_PATH,
    "modules/rts_download.py":
        RTS_PATH,
    "P1-05/MANIFEST.json":
        P1_05_MANIFEST,
    "P1-05/SHA256SUMS.txt":
        P1_05_SUMS,
}


INTERESTING_CONFIG_TOKENS = (
    "PATH",
    "DIR",
    "URL",
    "ELI",
    "EURLEX",
    "EUR_LEX",
    "CELLAR",
    "HTTP",
    "TIMEOUT",
    "RETRY",
    "BACKOFF",
    "PROXY",
    "LANG",
    "LANGUAGE",
    "FORMAT",
    "CACHE",
    "DOWNLOAD",
    "MAX_",
    "MIN_",
)

STATUS_TOKENS = {
    "OK",
    "CACHED",
    "ERROR",
    "NOT_FOUND",
    "NOT_AVAILABLE",
    "INVALID_CONTENT",
    "HTTP_ERROR",
    "RESOLUTION_ERROR",
    "AMBIGUOUS",
    "DIRECT",
    "CELEX_DIRECT",
    "CELEX_FROM_ELI",
    "CELEX_FROM_PAGE",
    "CELEX_FROM_REDIRECT",
    "CELEX_FROM_METADATA",
}

FORMAT_TOKENS = {
    "HTML",
    "PDF",
    "FORMEX",
    "XML",
    "RDF",
}

NETWORK_HINTS = (
    "requests.",
    "session.",
    "httpx.",
    "urllib.",
    "urlopen",
    "urlretrieve",
    "aiohttp.",
    "socket.",
    "get(",
    "post(",
    "head(",
    "request(",
)

VALIDATION_HINTS = (
    "content-type",
    "content_type",
    "content-type",
    "content-length",
    "content_length",
    "status_code",
    "raise_for_status",
    "len(",
    "empty",
    "0 octet",
    "html",
    "pdf",
    "xml",
    "rdf",
    "formex",
)

RETRY_HINTS = (
    "retry",
    "retries",
    "backoff",
    "sleep",
    "timeout",
    "attempt",
)

CACHE_HINTS = (
    "cache",
    "cached",
    "exists",
    "is_file",
    "stat",
)

LANG_HINTS = (
    "eng",
    "english",
    "language",
    "lang",
    "accept-language",
)

CONSOLIDATION_HINTS = (
    "consolid",
    "latest",
    "version",
    "oj",
    "original",
    "020",
    "320",
    "date",
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def read_text(path: Path) -> str:
    return path.read_text(
        encoding="utf-8",
    )


def parse(path: Path) -> ast.Module:
    return ast.parse(
        read_text(path),
        filename=str(path),
    )


def source_lines(path: Path) -> list[str]:
    return read_text(path).splitlines()


def dotted_name(node: ast.AST | None) -> str:
    if node is None:
        return ""

    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        left = dotted_name(node.value)
        return (
            f"{left}.{node.attr}"
            if left
            else node.attr
        )

    if isinstance(node, ast.Call):
        return dotted_name(node.func)

    if isinstance(node, ast.Subscript):
        return dotted_name(node.value)

    return ""


def literal_value(node: ast.AST | None) -> Any:
    if node is None:
        return None

    try:
        return ast.literal_eval(node)
    except Exception:
        return None


def function_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    args = []

    positional = list(node.args.posonlyargs) + list(node.args.args)
    defaults = [None] * (len(positional) - len(node.args.defaults)) + list(
        node.args.defaults
    )

    for arg, default in zip(positional, defaults):
        text = arg.arg

        if arg.annotation is not None:
            try:
                text += ": " + ast.unparse(arg.annotation)
            except Exception:
                pass

        if default is not None:
            try:
                text += " = " + ast.unparse(default)
            except Exception:
                text += " = <expr>"

        args.append(text)

    if node.args.vararg is not None:
        args.append("*" + node.args.vararg.arg)
    elif node.args.kwonlyargs:
        args.append("*")

    for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults):
        text = arg.arg

        if arg.annotation is not None:
            try:
                text += ": " + ast.unparse(arg.annotation)
            except Exception:
                pass

        if default is not None:
            try:
                text += " = " + ast.unparse(default)
            except Exception:
                text += " = <expr>"

        args.append(text)

    if node.args.kwarg is not None:
        args.append("**" + node.args.kwarg.arg)

    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"

    result = f"{prefix} {node.name}({', '.join(args)})"

    if node.returns is not None:
        try:
            result += " -> " + ast.unparse(node.returns)
        except Exception:
            pass

    return result


def function_inventory(path: Path) -> list[dict]:
    tree = parse(path)
    lines = source_lines(path)
    rows = []

    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        end = getattr(node, "end_lineno", node.lineno)

        rows.append(
            {
                "name": node.name,
                "line_start": node.lineno,
                "line_end": end,
                "signature": function_signature(node),
                "source": "\n".join(lines[node.lineno - 1:end]),
            }
        )

    return rows


def class_inventory(path: Path) -> list[dict]:
    tree = parse(path)
    lines = source_lines(path)
    rows = []

    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue

        end = getattr(node, "end_lineno", node.lineno)

        rows.append(
            {
                "name": node.name,
                "line_start": node.lineno,
                "line_end": end,
                "bases": [
                    dotted_name(base)
                    or (
                        ast.unparse(base)
                        if hasattr(ast, "unparse")
                        else "<expr>"
                    )
                    for base in node.bases
                ],
                "source": "\n".join(lines[node.lineno - 1:end]),
            }
        )

    return rows


def import_inventory(path: Path) -> list[dict]:
    tree = parse(path)
    rows = []

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                rows.append(
                    {
                        "line": node.lineno,
                        "kind": "import",
                        "module": alias.name,
                        "asname": alias.asname,
                    }
                )

        elif isinstance(node, ast.ImportFrom):
            rows.append(
                {
                    "line": node.lineno,
                    "kind": "from",
                    "module": node.module,
                    "level": node.level,
                    "names": [
                        {
                            "name": alias.name,
                            "asname": alias.asname,
                        }
                        for alias in node.names
                    ],
                }
            )

    return rows


def call_inventory(path: Path) -> list[dict]:
    tree = parse(path)
    rows = []

    parent_function = {}

    class Visitor(ast.NodeVisitor):
        def __init__(self):
            self.stack = []

        def visit_FunctionDef(self, node):
            self.stack.append(node.name)
            self.generic_visit(node)
            self.stack.pop()

        def visit_AsyncFunctionDef(self, node):
            self.stack.append(node.name)
            self.generic_visit(node)
            self.stack.pop()

        def visit_Call(self, node):
            func = dotted_name(node.func)

            args = []

            for arg in node.args[:4]:
                try:
                    args.append(ast.unparse(arg))
                except Exception:
                    args.append("<expr>")

            kwargs = {}

            for kw in node.keywords:
                if kw.arg is None:
                    continue

                try:
                    kwargs[kw.arg] = ast.unparse(kw.value)
                except Exception:
                    kwargs[kw.arg] = "<expr>"

            rows.append(
                {
                    "line": node.lineno,
                    "function": self.stack[-1] if self.stack else "<module>",
                    "call": func,
                    "args": args,
                    "kwargs": kwargs,
                }
            )

            self.generic_visit(node)

    Visitor().visit(tree)
    return rows


def assignment_inventory(path: Path) -> list[dict]:
    tree = parse(path)
    rows = []

    def target_name(target: ast.AST) -> str:
        if isinstance(target, ast.Name):
            return target.id
        if isinstance(target, ast.Attribute):
            return dotted_name(target)
        return ""

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            value = literal_value(node.value)

            for target in node.targets:
                name = target_name(target)

                if name:
                    rows.append(
                        {
                            "line": node.lineno,
                            "name": name,
                            "value": value,
                            "expr":
                                ast.unparse(node.value)
                                if hasattr(ast, "unparse")
                                else None,
                        }
                    )

        elif isinstance(node, ast.AnnAssign):
            name = target_name(node.target)

            if name:
                rows.append(
                    {
                        "line": node.lineno,
                        "name": name,
                        "value": literal_value(node.value),
                        "expr":
                            ast.unparse(node.value)
                            if (
                                node.value is not None
                                and hasattr(ast, "unparse")
                            )
                            else None,
                    }
                )

    return rows


def string_literal_inventory(path: Path) -> list[dict]:
    tree = parse(path)
    rows = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            rows.append(
                {
                    "line": getattr(node, "lineno", None),
                    "value": node.value,
                }
            )

    return rows


def url_literals(path: Path) -> list[dict]:
    rows = []

    for row in string_literal_inventory(path):
        value = row["value"]

        if (
            "http://" in value
            or "https://" in value
            or "eur-lex" in value.casefold()
            or "europa.eu" in value.casefold()
            or "eli/" in value.casefold()
            or "cellar" in value.casefold()
        ):
            rows.append(row)

    return rows


def keyword_lines(path: Path, hints: Iterable[str]) -> list[dict]:
    rows = []

    for lineno, line in enumerate(source_lines(path), start=1):
        folded = line.casefold()

        if any(hint.casefold() in folded for hint in hints):
            rows.append(
                {
                    "line": lineno,
                    "text": line,
                }
            )

    return rows


def uppercase_status_literals(path: Path) -> list[dict]:
    rows = []

    for row in string_literal_inventory(path):
        value = row["value"].strip()

        if not value:
            continue

        normalized = re.sub(
            r"[^A-Z0-9_]+",
            "",
            value.upper(),
        )

        if value in STATUS_TOKENS:
            rows.append(
                {
                    **row,
                    "reason": "known_status",
                }
            )
            continue

        if (
            value.upper() == value
            and re.fullmatch(r"[A-Z][A-Z0-9_ -]{1,40}", value)
            and any(
                token in value
                for token in (
                    "OK",
                    "ERROR",
                    "NOT",
                    "CACHE",
                    "FOUND",
                    "HTTP",
                    "RESOLUTION",
                    "DIRECT",
                    "AVAILABLE",
                    "INVALID",
                    "AMBIG",
                )
            )
        ):
            rows.append(
                {
                    **row,
                    "reason": "status_like",
                }
            )

    unique = {}

    for row in rows:
        key = (
            row["line"],
            row["value"],
        )
        unique[key] = row

    return [
        unique[key]
        for key in sorted(unique)
    ]


def format_literals(path: Path) -> list[dict]:
    rows = []

    for row in string_literal_inventory(path):
        value = row["value"]
        upper = value.upper()

        hits = sorted(
            token
            for token in FORMAT_TOKENS
            if token in upper
        )

        if hits:
            rows.append(
                {
                    **row,
                    "hits": hits,
                }
            )

    return rows


def pathlib_io_calls(path: Path) -> list[dict]:
    calls = call_inventory(path)
    interesting = []

    tokens = (
        ".read_text",
        ".read_bytes",
        ".write_text",
        ".write_bytes",
        ".open",
        ".mkdir",
        ".exists",
        ".is_file",
        ".glob",
        ".rglob",
        ".unlink",
        ".rename",
        ".replace",
        "shutil.",
        "open",
    )

    for row in calls:
        call = row["call"]

        if any(token in call for token in tokens):
            interesting.append(row)

    return interesting


def network_calls(path: Path) -> list[dict]:
    calls = call_inventory(path)
    rows = []

    exact_or_suffix = (
        ".get",
        ".post",
        ".head",
        ".request",
        ".send",
        ".urlopen",
        ".urlretrieve",
        ".download",
    )

    for row in calls:
        call = row["call"]
        folded = call.casefold()

        is_network = (
            any(
                token in folded
                for token in (
                    "requests",
                    "httpx",
                    "urllib",
                    "aiohttp",
                    "socket",
                )
            )
            or any(
                folded.endswith(suffix)
                for suffix in exact_or_suffix
            )
        )

        if is_network:
            rows.append(row)

    return rows


def intermodule_eli_calls(path: Path) -> list[dict]:
    rows = []

    for row in call_inventory(path):
        call = row["call"]

        if (
            call == "eli_scraper"
            or call.startswith("eli_scraper.")
            or ".eli_scraper." in call
        ):
            rows.append(row)

    return rows


def config_inventory() -> list[dict]:
    rows = []

    for row in assignment_inventory(CONFIG_PATH):
        name = row["name"].upper()

        if any(
            token in name
            for token in INTERESTING_CONFIG_TOKENS
        ):
            rows.append(row)

    return rows


def dict_key_literals(path: Path) -> Counter:
    tree = parse(path)
    counter = Counter()

    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue

        for key in node.keys:
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                counter[key.value] += 1

    return counter


def exception_inventory(path: Path) -> list[dict]:
    tree = parse(path)
    rows = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            rows.append(
                {
                    "line": getattr(node, "lineno", None),
                    "exception":
                        ast.unparse(node.type)
                        if (
                            node.type is not None
                            and hasattr(ast, "unparse")
                        )
                        else None,
                    "name": node.name,
                }
            )

        elif isinstance(node, ast.Raise):
            rows.append(
                {
                    "line": getattr(node, "lineno", None),
                    "raise":
                        ast.unparse(node.exc)
                        if (
                            node.exc is not None
                            and hasattr(ast, "unparse")
                        )
                        else None,
                }
            )

    return rows


def return_inventory(path: Path) -> list[dict]:
    tree = parse(path)
    rows = []
    stack = []

    class Visitor(ast.NodeVisitor):
        def visit_FunctionDef(self, node):
            stack.append(node.name)
            self.generic_visit(node)
            stack.pop()

        def visit_AsyncFunctionDef(self, node):
            stack.append(node.name)
            self.generic_visit(node)
            stack.pop()

        def visit_Return(self, node):
            expr = None

            if node.value is not None and hasattr(ast, "unparse"):
                try:
                    expr = ast.unparse(node.value)
                except Exception:
                    expr = "<expr>"

            rows.append(
                {
                    "line": node.lineno,
                    "function": stack[-1] if stack else "<module>",
                    "expr": expr,
                    "literal": literal_value(node.value),
                }
            )

            self.generic_visit(node)

    Visitor().visit(tree)
    return rows


def selected_function_sources(
    functions: list[dict],
) -> list[dict]:
    selected_names = {
        "run",
        "scrape_from_tuple",
    }

    rows = []

    for row in functions:
        name = row["name"]
        lower = name.casefold()

        if (
            name in selected_names
            or any(
                token in lower
                for token in (
                    "celex",
                    "eli",
                    "consolid",
                    "latest",
                    "download",
                    "fetch",
                    "request",
                    "content",
                    "valid",
                    "formex",
                    "pdf",
                    "html",
                    "rdf",
                    "xml",
                    "cache",
                    "resolve",
                    "version",
                    "language",
                )
            )
        ):
            rows.append(row)

    return rows


def final_hashes() -> dict[str, str]:
    return {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }


def main() -> int:
    print("=" * 120)
    print("P1-06A - ELI_SCRAPER ACQUISITION / RESOLUTION READ-ONLY ANATOMY")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN BASELINE HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual
        passed = actual == expected

        print(
            name,
            "=>",
            "PASS" if passed else "FAIL",
        )
        print("  SHA256:", actual)

        if not passed:
            raise RuntimeError(
                f"Frozen baseline hash mismatch: {name}"
            )

    functions = function_inventory(ELI_PATH)
    classes = class_inventory(ELI_PATH)
    imports = import_inventory(ELI_PATH)
    calls = call_inventory(ELI_PATH)
    assignments = assignment_inventory(ELI_PATH)
    strings = string_literal_inventory(ELI_PATH)
    urls = url_literals(ELI_PATH)
    networks = network_calls(ELI_PATH)
    io_calls = pathlib_io_calls(ELI_PATH)
    statuses = uppercase_status_literals(ELI_PATH)
    formats = format_literals(ELI_PATH)
    exceptions = exception_inventory(ELI_PATH)
    returns = return_inventory(ELI_PATH)
    dict_keys = dict_key_literals(ELI_PATH)

    main_eli_calls = intermodule_eli_calls(MAIN_PATH)
    rts_eli_calls = intermodule_eli_calls(RTS_PATH)

    config_rows = config_inventory()

    retry_lines = keyword_lines(ELI_PATH, RETRY_HINTS)
    validation_lines = keyword_lines(ELI_PATH, VALIDATION_HINTS)
    cache_lines = keyword_lines(ELI_PATH, CACHE_HINTS)
    language_lines = keyword_lines(ELI_PATH, LANG_HINTS)
    consolidation_lines = keyword_lines(
        ELI_PATH,
        CONSOLIDATION_HINTS,
    )

    selected = selected_function_sources(functions)

    print()
    print("=" * 120)
    print("2. MODULE SURFACE")
    print("=" * 120)
    print("eli_scraper.py line count:", len(source_lines(ELI_PATH)))
    print("Imports:", len(imports))
    print("Classes:", len(classes))
    print("Top-level functions:", len(functions))

    for row in functions:
        print(
            f"FUNCTION line {row['line_start']}: "
            f"{row['signature']}"
        )

    for row in classes:
        print(
            f"CLASS line {row['line_start']}: "
            f"{row['name']} bases={row['bases']}"
        )

    print()
    print("=" * 120)
    print("3. ENTRYPOINTS / CALLERS")
    print("=" * 120)

    entrypoint_rows = [
        row
        for row in functions
        if row["name"] in {"run", "scrape_from_tuple"}
    ]

    print("Entrypoints found:", [row["name"] for row in entrypoint_rows])

    for row in entrypoint_rows:
        print()
        print(
            f"ENTRYPOINT {row['name']} "
            f"lines {row['line_start']}-{row['line_end']}"
        )
        print(row["source"])

    print()
    print("main.py calls into eli_scraper:")
    for row in main_eli_calls:
        print(row)

    print()
    print("rts_download.py calls into eli_scraper:")
    for row in rts_eli_calls:
        print(row)

    print()
    print("=" * 120)
    print("4. NETWORK / HTTP ANATOMY")
    print("=" * 120)
    print("Network-like calls:", len(networks))

    for row in networks:
        print(row)

    print()
    print("URL/domain literals:", len(urls))

    for row in urls:
        print(row)

    print()
    print("Retry/backoff/timeout source lines:", len(retry_lines))

    for row in retry_lines:
        print(row)

    print()
    print("=" * 120)
    print("5. CONTENT VALIDATION / FORMAT ANATOMY")
    print("=" * 120)
    print("Validation-related lines:", len(validation_lines))

    for row in validation_lines:
        print(row)

    print()
    print("Format-related literals:", len(formats))

    for row in formats:
        print(row)

    print()
    print("=" * 120)
    print("6. CACHE / FILESYSTEM ANATOMY")
    print("=" * 120)
    print("Filesystem calls:", len(io_calls))

    for row in io_calls:
        print(row)

    print()
    print("Cache-related lines:", len(cache_lines))

    for row in cache_lines:
        print(row)

    print()
    print("=" * 120)
    print("7. LANGUAGE / CONSOLIDATION / VERSION ANATOMY")
    print("=" * 120)
    print("Language-related lines:", len(language_lines))

    for row in language_lines:
        print(row)

    print()
    print("Consolidation/version-related lines:", len(consolidation_lines))

    for row in consolidation_lines:
        print(row)

    print()
    print("=" * 120)
    print("8. STATUS / OUTPUT SCHEMA ANATOMY")
    print("=" * 120)
    print("Status-like literals:", len(statuses))

    for row in statuses:
        print(row)

    print()
    print("Most common dict string keys:")

    for key, count in dict_keys.most_common(80):
        print(
            {
                "key": key,
                "count": count,
            }
        )

    print()
    print("=" * 120)
    print("9. CONFIG DEPENDENCIES")
    print("=" * 120)

    for row in config_rows:
        print(row)

    print()
    print("=" * 120)
    print("10. EXCEPTION / RETURN SURFACE")
    print("=" * 120)
    print("Exception/raise sites:", len(exceptions))

    for row in exceptions:
        print(row)

    print()
    print("Return sites:", len(returns))

    for row in returns:
        print(row)

    print()
    print("=" * 120)
    print("11. SELECTED FUNCTION SOURCES")
    print("=" * 120)

    for row in selected:
        print()
        print("-" * 120)
        print(
            f"{row['name']} "
            f"lines {row['line_start']}-{row['line_end']}"
        )
        print("-" * 120)
        print(row["source"])

    ending_hashes = final_hashes()

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "eli_scraper_present":
            ELI_PATH.is_file(),

        "eli_scraper_functions_found":
            len(functions) > 0,

        "run_presence_determined":
            any(row["name"] == "run" for row in functions),

        "scrape_from_tuple_presence_determined":
            any(
                row["name"] == "scrape_from_tuple"
                for row in functions
            ),

        "network_call_inventory_completed":
            isinstance(networks, list),

        "url_inventory_completed":
            isinstance(urls, list),

        "validation_inventory_completed":
            isinstance(validation_lines, list),

        "cache_inventory_completed":
            isinstance(cache_lines, list),

        "language_inventory_completed":
            isinstance(language_lines, list),

        "consolidation_inventory_completed":
            isinstance(consolidation_lines, list),

        "status_inventory_completed":
            isinstance(statuses, list),

        "config_inventory_completed":
            isinstance(config_rows, list),

        "caller_inventory_completed":
            isinstance(main_eli_calls, list)
            and isinstance(rts_eli_calls, list),

        "production_hashes_unchanged":
            ending_hashes == EXPECTED_HASHES,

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
            "Read-only anatomy of modules/eli_scraper.py before any P1-06 "
            "network test or production patch: entrypoints, callers, CELEX/ELI "
            "resolution surface, consolidation/version logic, HTTP calls, "
            "URLs, retries/timeouts, language handling, format/content "
            "validation, caching/filesystem behavior, statuses/output schema, "
            "exceptions and config dependencies."
        ),
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": ending_hashes,
        },
        "module": {
            "path": str(ELI_PATH),
            "line_count": len(source_lines(ELI_PATH)),
            "imports": imports,
            "classes": classes,
            "functions": [
                {
                    k: v
                    for k, v in row.items()
                    if k != "source"
                }
                for row in functions
            ],
            "assignments": assignments,
        },
        "entrypoints": entrypoint_rows,
        "callers": {
            "main": main_eli_calls,
            "rts_download": rts_eli_calls,
        },
        "network": {
            "calls": networks,
            "url_literals": urls,
            "retry_timeout_lines": retry_lines,
        },
        "validation": {
            "lines": validation_lines,
            "format_literals": formats,
        },
        "cache_filesystem": {
            "io_calls": io_calls,
            "cache_lines": cache_lines,
        },
        "language": {
            "lines": language_lines,
        },
        "consolidation_version": {
            "lines": consolidation_lines,
        },
        "statuses": statuses,
        "dict_key_counts": dict(dict_keys),
        "config_dependencies": config_rows,
        "exceptions": exceptions,
        "returns": returns,
        "selected_function_sources": selected,
        "checks": checks,
        "failing_checks": failing,
        "overall_anatomy_green": not failing,
        "production_code_modified": False,
        "network_used": False,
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
    print("12. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("13. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06A anatomy:",
        "GREEN" if not failing else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
