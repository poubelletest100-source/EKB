from __future__ import annotations

"""
P1-06X14 — APPLY IDENTITY INTEGRITY PATCH V2

Guarded patch after X14B localized the real selection boundary in
_find_eli_once().

Changes ONLY modules/eli_scraper.py:
- add legal-identity helpers;
- filter _legal_resources() results inside _find_eli_once() BEFORE date /
  in-force ranking;
- if a successful landing page exposes no matching legal identity, classify
  that candidate as INDETERMINATE and continue to the next ELI candidate;
- add a terminal identity guard in scrape_from_tuple() before acquisition.

Preserved exactly (normalized source):
- public find_eli()
- run()
- finalize_campaign()

No network access.
"""

import ast
from hashlib import sha256
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "eli_scraper.py"
BACKUP = ROOT / "modules" / "eli_scraper.py.p1_06x14_pre_patch.bak"

EXPECTED = {
    "main.py": (
        ROOT / "main.py",
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    ),
    "config.py": (
        ROOT / "config.py",
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    ),
    "modules/eli_scraper.py": (
        TARGET,
        "095ceecbcbdbe7c76a1cf4c3ea8051444a8873f94a89d1b449f70573f2b5b135",
    ),
    "modules/xml_parser.py": (
        ROOT / "modules" / "xml_parser.py",
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    ),
    "modules/chunking.py": (
        ROOT / "modules" / "chunking.py",
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    ),
}

PRE_ELI_HASH = EXPECTED["modules/eli_scraper.py"][1]

HELPERS = 'def _eli_base_legal_identity(\n    eli_url: str,\n) -> Optional[tuple[str, int, int]]:\n    """Extract base ELI legal identity as (kind, year, number)."""\n    match = re.search(\n        r"/eli/"\n        r"(?P<kind>"\n        r"reg(?:_del|_impl)?"\n        r"|dir(?:_del|_impl)?"\n        r"|dec(?:_del|_impl)?"\n        r")/"\n        r"(?P<year>\\d{4})/"\n        r"(?P<number>\\d+)"\n        r"(?:/|$)",\n        str(eli_url),\n        re.IGNORECASE,\n    )\n    if not match:\n        return None\n\n    return (\n        match.group("kind").lower().split("_", 1)[0],\n        int(match.group("year")),\n        int(match.group("number")),\n    )\n\n\ndef _requested_eli_base_legal_identity(\n    doc_type: str,\n    year: int,\n    number: int,\n) -> tuple[str, int, int]:\n    """Return the base ELI identity implied by the requested tuple."""\n    candidates = _eli_candidates(doc_type)\n    if not candidates:\n        raise ValueError(\n            f"No ELI candidate for document type {doc_type!r}"\n        )\n\n    return (\n        str(candidates[0]).lower().split("_", 1)[0],\n        int(year),\n        int(number),\n    )\n\n\ndef _eli_resource_matches_request(\n    eli_url: str,\n    doc_type: str,\n    year: int,\n    number: int,\n) -> bool:\n    """Return True iff the selected persistent ELI identifies the request."""\n    actual = _eli_base_legal_identity(eli_url)\n    if actual is None:\n        return False\n\n    expected = _requested_eli_base_legal_identity(\n        doc_type,\n        year,\n        number,\n    )\n    return actual == expected\n'

FILTER = 'resources = [\n    resource\n    for resource in resources\n    if _eli_resource_matches_request(\n        resource,\n        doc_type,\n        year,\n        number,\n    )\n]\n\nif not resources:\n    saw_indeterminate = True\n    last_error = ValueError(\n        "Successful ELI response contains no eli:LegalResource "\n        "matching requested legal identity "\n        f"{doc_type}/{year}/{number}: {url}"\n    )\n    continue\n'

TERMINAL_GUARD = 'if not _eli_resource_matches_request(\n    eli_url,\n    doc_type,\n    year,\n    number,\n):\n    print(\n        "[eli_scraper] ELI identity mismatch: "\n        f"requested={doc_type}/{year}/{number} "\n        f"selected={eli_url}"\n    )\n    return False\n'


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def normalized_bytes(path: Path) -> str:
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def newline_style(raw: bytes) -> str:
    return "\r\n" if b"\r\n" in raw else "\n"


def functions(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }


def function_text(source: str, name: str) -> str:
    tree = ast.parse(source)
    fn = functions(tree).get(name)
    if fn is None or fn.end_lineno is None:
        raise RuntimeError(f"Function not found or incomplete: {name}")
    lines = source.splitlines()
    return "\n".join(lines[fn.lineno - 1 : fn.end_lineno])


def indent_at(lines: list[str], lineno: int) -> str:
    line = lines[lineno - 1]
    return line[: len(line) - len(line.lstrip(" "))]


def indented(block: str, prefix: str) -> list[str]:
    return [
        (prefix + line if line else "") + "\n"
        for line in block.rstrip("\n").splitlines()
    ]


def is_legal_resources_assignment(node: ast.AST) -> bool:
    if not isinstance(node, ast.Assign) or len(node.targets) != 1:
        return False
    target = node.targets[0]
    if not (isinstance(target, ast.Name) and target.id == "resources"):
        return False
    value = node.value
    return (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Name)
        and value.func.id == "_legal_resources"
    )


def is_not_eli_url_if(node: ast.AST) -> bool:
    if not isinstance(node, ast.If):
        return False
    test = node.test
    return (
        isinstance(test, ast.UnaryOp)
        and isinstance(test.op, ast.Not)
        and isinstance(test.operand, ast.Name)
        and test.operand.id == "eli_url"
    )


def validate_pre(source: str):
    tree = ast.parse(source, filename=str(TARGET))
    fns = functions(tree)

    required = {
        "_find_eli_once",
        "find_eli",
        "scrape_from_tuple",
        "run",
        "finalize_campaign",
        "_eli_candidates",
    }
    missing = sorted(required - set(fns))
    if missing:
        raise RuntimeError(f"Required functions missing: {missing}")

    for helper in (
        "_eli_base_legal_identity",
        "_requested_eli_base_legal_identity",
        "_eli_resource_matches_request",
    ):
        if helper in fns:
            raise RuntimeError(f"Identity helper already present: {helper}")

    once = fns["_find_eli_once"]
    assignments = [
        node
        for node in ast.walk(once)
        if is_legal_resources_assignment(node)
    ]
    if len(assignments) != 1:
        raise RuntimeError(
            "Expected exactly one resources = _legal_resources(soup) "
            f"inside _find_eli_once(), got {len(assignments)}"
        )

    scrape = fns["scrape_from_tuple"]
    not_eli = [
        node
        for node in ast.walk(scrape)
        if is_not_eli_url_if(node)
    ]
    if len(not_eli) != 1:
        raise RuntimeError(
            "Expected exactly one 'if not eli_url' in scrape_from_tuple(), "
            f"got {len(not_eli)}"
        )

    if "import re" not in source:
        raise RuntimeError("Existing import re not found")
    if "Optional" not in source:
        raise RuntimeError("Existing Optional typing import not found")

    return tree, fns, assignments[0], not_eli[0]


def insertions_patch(source: str) -> str:
    _tree, fns, assignment, not_eli = validate_pre(source)
    lines = source.splitlines(keepends=True)

    once = fns["_find_eli_once"]

    if assignment.end_lineno is None or not_eli.end_lineno is None:
        raise RuntimeError("AST end_lineno missing")

    helper_indent = indent_at(lines, once.lineno)
    filter_indent = indent_at(lines, assignment.lineno)
    guard_indent = indent_at(lines, not_eli.lineno)

    insertions = [
        (
            once.lineno - 1,
            ["\n"]
            + indented(HELPERS, helper_indent)
            + ["\n\n"],
        ),
        (
            assignment.end_lineno,
            ["\n"] + indented(FILTER, filter_indent),
        ),
        (
            not_eli.end_lineno,
            ["\n"] + indented(TERMINAL_GUARD, guard_indent),
        ),
    ]

    for index, new_lines in sorted(
        insertions,
        key=lambda row: row[0],
        reverse=True,
    ):
        lines[index:index] = new_lines

    return "".join(lines)


def validate_post(before: str, after: str) -> None:
    ast.parse(after, filename=str(TARGET))
    compile(after, str(TARGET), "exec")

    tree = ast.parse(after)
    fns = functions(tree)

    for helper in (
        "_eli_base_legal_identity",
        "_requested_eli_base_legal_identity",
        "_eli_resource_matches_request",
    ):
        if helper not in fns:
            raise RuntimeError(f"Missing post-patch helper: {helper}")

    for name in (
        "find_eli",
        "run",
        "finalize_campaign",
    ):
        if function_text(before, name) != function_text(after, name):
            raise RuntimeError(
                f"Unexpected normalized source change in {name}()"
            )

    once = function_text(after, "_find_eli_once")
    scrape = function_text(after, "scrape_from_tuple")

    for fragment in (
        "resources = _legal_resources(soup)",
        "_eli_resource_matches_request(",
        "saw_indeterminate = True",
        "matching requested legal identity",
        "_resource_expression_date",
        "_select_dated_eli_resource",
        "is_in_force_eli",
        "_EliResolutionStatus.RESOLVED",
        "_EliResolutionStatus.INDETERMINATE",
    ):
        if fragment not in once:
            raise RuntimeError(
                f"_find_eli_once post-patch fragment missing: {fragment!r}"
            )

    if once.count("_eli_resource_matches_request(") != 1:
        raise RuntimeError(
            "Expected one identity filter call in _find_eli_once()"
        )

    for fragment in (
        "eli_url = find_eli(",
        "if not eli_url:",
        "_eli_resource_matches_request(",
        "scrape_eli_content(",
        "return False",
    ):
        if fragment not in scrape:
            raise RuntimeError(
                f"scrape_from_tuple post-patch fragment missing: {fragment!r}"
            )

    if scrape.count("_eli_resource_matches_request(") != 1:
        raise RuntimeError(
            "Expected one terminal identity guard in scrape_from_tuple()"
        )


def main() -> int:
    print("=" * 120)
    print("P1-06X14 — APPLY IDENTITY INTEGRITY PATCH V2")
    print("=" * 120)

    print()
    print("1. PRE-PATCH HASH GATES")
    print("-" * 120)

    for name, (path, expected_hash) in EXPECTED.items():
        if not path.is_file():
            raise FileNotFoundError(path)
        actual = digest(path)
        print(f"{name}: {'PASS' if actual == expected_hash else 'FAIL'}")
        print("  expected:", expected_hash)
        print("  actual:  ", actual)
        if actual != expected_hash:
            raise RuntimeError(f"Hash mismatch: {name}")

    raw = TARGET.read_bytes()
    source = raw.decode("utf-8").replace("\r\n", "\n")
    newline = newline_style(raw)

    print()
    print("2. EXACT STRUCTURAL GATES")
    print("-" * 120)

    validate_pre(source)

    print("_find_eli_once present: PASS")
    print("resources = _legal_resources(soup) inside _find_eli_once: PASS")
    print("scrape_from_tuple 'if not eli_url' insertion point: PASS")
    print("identity helpers absent: PASS")

    before_find = function_text(source, "find_eli")
    before_run = function_text(source, "run")
    before_finalize = function_text(source, "finalize_campaign")

    candidate = insertions_patch(source)
    validate_post(source, candidate)

    encoded = candidate.replace("\n", newline).encode("utf-8")
    expected_post = sha256(encoded).hexdigest()

    print()
    print("3. PATCH SCOPE PREVIEW")
    print("-" * 120)
    print("_find_eli_once identity filter before date/ranking: YES")
    print("wrong matching set empty => INDETERMINATE + continue: YES")
    print("scrape_from_tuple terminal guard: YES")
    print("public find_eli() changed: NO")
    print("run() X13 changed: NO")
    print("finalize_campaign() X13 changed: NO")
    print("main/config/xml_parser/chunking changed: NO")
    print("Expected post-patch eli_scraper.py SHA256:", expected_post)

    if BACKUP.exists():
        backup_hash = digest(BACKUP)
        if backup_hash != PRE_ELI_HASH:
            raise RuntimeError(
                "Existing X14 backup has unexpected hash: "
                f"{backup_hash}"
            )
        print("Existing valid backup reused:", BACKUP)
    else:
        shutil.copy2(TARGET, BACKUP)
        if digest(BACKUP) != PRE_ELI_HASH:
            raise RuntimeError("Backup verification failed")
        print("Backup created:", BACKUP)

    tmp = TARGET.with_suffix(TARGET.suffix + ".p1_06x14_v2_tmp")
    tmp.write_bytes(encoded)

    try:
        temp_source = tmp.read_bytes().decode("utf-8").replace("\r\n", "\n")
        validate_post(source, temp_source)

        if digest(tmp) != expected_post:
            raise RuntimeError("Temporary candidate hash mismatch")

        print()
        print("4. FINAL WRITE")
        print("-" * 120)
        tmp.replace(TARGET)
    finally:
        if tmp.exists():
            tmp.unlink()

    actual_post = digest(TARGET)
    if actual_post != expected_post:
        raise RuntimeError("Final target hash mismatch")

    final = normalized_bytes(TARGET)
    validate_post(source, final)

    print(
        "find_eli() normalized source unchanged:",
        function_text(final, "find_eli") == before_find,
    )
    print(
        "run() normalized source unchanged:",
        function_text(final, "run") == before_run,
    )
    print(
        "finalize_campaign() normalized source unchanged:",
        function_text(final, "finalize_campaign") == before_finalize,
    )

    for name, (path, expected_hash) in EXPECTED.items():
        if name == "modules/eli_scraper.py":
            continue
        if digest(path) != expected_hash:
            raise RuntimeError(
                f"Non-target production file changed: {name}"
            )

    print("Backup SHA256:", digest(BACKUP))
    print("Post-patch eli_scraper.py SHA256:", actual_post)
    print("main.py unchanged: True")
    print("config.py unchanged: True")
    print("xml_parser.py unchanged: True")
    print("chunking.py unchanged: True")
    print()
    print("P1-06X14 PATCH V2 APPLIED")
    print("NEXT_EXPECTED_ELI_SCRAPER_SHA256=" + actual_post)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
