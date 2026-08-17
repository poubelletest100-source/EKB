from __future__ import annotations

"""
P1-06X14 — APPLY REQUESTED/SELECTED ELI IDENTITY INTEGRITY PATCH

Minimal guarded production patch.

Changes ONLY modules/eli_scraper.py:
1) add deterministic helpers to compare requested legal identity with a
   selected persistent ELI URL;
2) inside find_eli(), immediately after _legal_resources(...), retain only
   resources whose base legal identity matches requested Type/Year/Number;
   if none remain, continue to the next ELI candidate type;
3) inside scrape_from_tuple(), re-check the selected ELI identity before
   scrape_eli_content() as a terminal safety guard.

Explicitly unchanged:
- P1-06G chronological dated-resource ranking;
- P1-06I future-date filtering;
- P1-06K mixed representation precedence;
- P1-06N in-force confirmation;
- P1-06P RDF acquisition;
- P1-06X10 HTTP-202 classification;
- P1-06X13 retry/resume/finalization logic;
- main.py, config.py, xml_parser.py, chunking.py.

No network access.
"""

import ast
from hashlib import sha256
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

TARGET = ROOT / "modules" / "eli_scraper.py"

FROZEN = {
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

EXPECTED_PRE_ELI = FROZEN["modules/eli_scraper.py"][1]

BACKUP = (
    ROOT
    / "modules"
    / "eli_scraper.py.p1_06x14_pre_patch.bak"
)

HELPERS = 'def _eli_base_legal_identity(\n    eli_url: str,\n) -> Optional[tuple[str, int, int]]:\n    """Return (ELI base kind, year, number) from a persistent ELI resource."""\n    match = re.search(\n        r"/eli/"\n        r"(?P<kind>"\n        r"reg(?:_del|_impl)?"\n        r"|dir(?:_del|_impl)?"\n        r"|dec(?:_del|_impl)?"\n        r")/"\n        r"(?P<year>\\d{4})/"\n        r"(?P<number>\\d+)"\n        r"(?:/|$)",\n        str(eli_url),\n        re.IGNORECASE,\n    )\n    if not match:\n        return None\n\n    kind = (\n        match.group("kind")\n        .lower()\n        .split("_", 1)[0]\n    )\n\n    return (\n        kind,\n        int(match.group("year")),\n        int(match.group("number")),\n    )\n\n\ndef _requested_eli_base_legal_identity(\n    doc_type: str,\n    year: int,\n    number: int,\n) -> tuple[str, int, int]:\n    """Return the legal identity implied by the requested tuple."""\n    candidates = _eli_candidates(\n        doc_type\n    )\n    if not candidates:\n        raise ValueError(\n            f"No ELI candidate for document type {doc_type!r}"\n        )\n\n    base_kind = (\n        str(candidates[0])\n        .lower()\n        .split("_", 1)[0]\n    )\n\n    return (\n        base_kind,\n        int(year),\n        int(number),\n    )\n\n\ndef _eli_resource_matches_request(\n    eli_url: str,\n    doc_type: str,\n    year: int,\n    number: int,\n) -> bool:\n    """True only when selected ELI and requested tuple identify the same act."""\n    actual = _eli_base_legal_identity(\n        eli_url\n    )\n    if actual is None:\n        return False\n\n    expected = (\n        _requested_eli_base_legal_identity(\n            doc_type,\n            year,\n            number,\n        )\n    )\n\n    return actual == expected'

FILTER_BLOCK = 'resources = [\n    eli_url\n    for eli_url in resources\n    if _eli_resource_matches_request(\n        eli_url,\n        doc_type,\n        year,\n        number,\n    )\n]\nif not resources:\n    continue'

TERMINAL_GUARD_BLOCK = 'if not _eli_resource_matches_request(\n    eli_url,\n    doc_type,\n    year,\n    number,\n):\n    print(\n        "[eli_scraper] ELI identity mismatch: "\n        f"requested={doc_type}/{year}/{number} "\n        f"selected={eli_url}"\n    )\n    return False'


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def newline_style(raw: bytes) -> str:
    return "\r\n" if b"\r\n" in raw else "\n"


def normalize(raw: bytes) -> str:
    return raw.decode("utf-8").replace("\r\n", "\n")


def function_nodes(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }


def source_indent(lines: list[str], lineno: int) -> str:
    line = lines[lineno - 1]
    return line[: len(line) - len(line.lstrip(" "))]


def indent_block(block: str, indent: str) -> list[str]:
    result = []
    for line in block.splitlines():
        result.append((indent + line if line else "") + "\n")
    return result


def is_legal_resources_assignment(node: ast.AST) -> bool:
    if not isinstance(node, ast.Assign):
        return False
    if len(node.targets) != 1:
        return False
    target = node.targets[0]
    if not (isinstance(target, ast.Name) and target.id == "resources"):
        return False
    call = node.value
    if not isinstance(call, ast.Call):
        return False
    func = call.func
    return isinstance(func, ast.Name) and func.id == "_legal_resources"


def is_not_eli_url_if(node: ast.AST) -> bool:
    if not isinstance(node, ast.If):
        return False

    test = node.test
    if not (
        isinstance(test, ast.UnaryOp)
        and isinstance(test.op, ast.Not)
        and isinstance(test.operand, ast.Name)
        and test.operand.id == "eli_url"
    ):
        return False

    return any(
        isinstance(child, ast.Return)
        and isinstance(child.value, ast.Constant)
        and child.value.value is False
        for child in node.body
    )


def validate_pre_patch(
    source: str,
) -> tuple[
    ast.Module,
    ast.FunctionDef,
    ast.FunctionDef,
    ast.Assign,
    ast.If,
]:
    tree = ast.parse(source, filename=str(TARGET))
    functions = function_nodes(tree)

    for name in (
        "_eli_candidates",
        "find_eli",
        "scrape_from_tuple",
    ):
        if name not in functions:
            raise RuntimeError(f"Required function missing: {name}")

    for forbidden in (
        "_eli_base_legal_identity",
        "_requested_eli_base_legal_identity",
        "_eli_resource_matches_request",
    ):
        if forbidden in functions:
            raise RuntimeError(
                f"Refusing patch: helper already exists: {forbidden}"
            )

    if "import re" not in source:
        raise RuntimeError(
            "Expected existing import re; refusing to alter import surface."
        )

    if "Optional" not in source:
        raise RuntimeError(
            "Expected Optional typing symbol already imported."
        )

    find_node = functions["find_eli"]
    scrape_node = functions["scrape_from_tuple"]

    legal_assignments = [
        node
        for node in ast.walk(find_node)
        if is_legal_resources_assignment(node)
    ]

    if len(legal_assignments) != 1:
        raise RuntimeError(
            "Expected exactly one resources = _legal_resources(...) "
            f"inside find_eli(), got {len(legal_assignments)}."
        )

    not_eli_ifs = [
        node
        for node in ast.walk(scrape_node)
        if is_not_eli_url_if(node)
    ]

    if len(not_eli_ifs) != 1:
        raise RuntimeError(
            "Expected exactly one if not eli_url: ... return False "
            f"inside scrape_from_tuple(), got {len(not_eli_ifs)}."
        )

    find_source = ast.get_source_segment(source, find_node) or ""
    scrape_source = ast.get_source_segment(source, scrape_node) or ""

    if "_eli_resource_matches_request" in find_source:
        raise RuntimeError("find_eli() already contains identity filtering.")

    if "_eli_resource_matches_request" in scrape_source:
        raise RuntimeError(
            "scrape_from_tuple() already contains terminal identity guard."
        )

    return (
        tree,
        find_node,
        scrape_node,
        legal_assignments[0],
        not_eli_ifs[0],
    )


def apply_insertions(
    source: str,
    insertions: list[tuple[int, list[str]]],
) -> str:
    lines = source.splitlines(keepends=True)

    for index, new_lines in sorted(
        insertions,
        key=lambda row: row[0],
        reverse=True,
    ):
        lines[index:index] = new_lines

    return "".join(lines)


def patch_source(source: str) -> str:
    (
        _tree,
        find_node,
        _scrape_node,
        legal_assignment,
        not_eli_if,
    ) = validate_pre_patch(source)

    original_lines = source.splitlines(keepends=True)

    find_indent = source_indent(
        original_lines,
        find_node.lineno,
    )
    legal_indent = source_indent(
        original_lines,
        legal_assignment.lineno,
    )
    guard_indent = source_indent(
        original_lines,
        not_eli_if.lineno,
    )

    helper_lines = (
        ["\n"]
        + indent_block(HELPERS, find_indent)
        + ["\n\n"]
    )

    filter_lines = (
        ["\n"]
        + indent_block(FILTER_BLOCK, legal_indent)
    )

    guard_lines = (
        ["\n"]
        + indent_block(TERMINAL_GUARD_BLOCK, guard_indent)
    )

    if legal_assignment.end_lineno is None:
        raise RuntimeError(
            "legal_resources assignment has no end_lineno."
        )
    if not_eli_if.end_lineno is None:
        raise RuntimeError(
            "if not eli_url block has no end_lineno."
        )

    patched = apply_insertions(
        source,
        [
            (find_node.lineno - 1, helper_lines),
            (legal_assignment.end_lineno, filter_lines),
            (not_eli_if.end_lineno, guard_lines),
        ],
    )

    if patched == source:
        raise RuntimeError("Guarded transform made no change.")

    return patched


def validate_post_patch(source: str) -> None:
    tree = ast.parse(source, filename=str(TARGET))
    compile(source, str(TARGET), "exec")

    functions = function_nodes(tree)

    for required in (
        "_eli_base_legal_identity",
        "_requested_eli_base_legal_identity",
        "_eli_resource_matches_request",
        "find_eli",
        "scrape_from_tuple",
        "run",
        "finalize_campaign",
    ):
        if required not in functions:
            raise RuntimeError(
                f"Post-patch required function missing: {required}"
            )

    find_source = (
        ast.get_source_segment(source, functions["find_eli"]) or ""
    )
    scrape_source = (
        ast.get_source_segment(source, functions["scrape_from_tuple"]) or ""
    )
    run_source = (
        ast.get_source_segment(source, functions["run"]) or ""
    )
    finalize_source = (
        ast.get_source_segment(source, functions["finalize_campaign"]) or ""
    )

    for fragment in (
        "resources = [",
        "_eli_resource_matches_request(",
        "if not resources:",
        "continue",
        "_select_dated_eli_resource",
        "is_in_force_eli",
    ):
        if fragment not in find_source:
            raise RuntimeError(
                "Post-patch find_eli() missing: " + repr(fragment)
            )

    for fragment in (
        "eli_url = find_eli(",
        "if not eli_url:",
        "_eli_resource_matches_request(",
        "scrape_eli_content(",
        "return False",
    ):
        if fragment not in scrape_source:
            raise RuntimeError(
                "Post-patch scrape_from_tuple() missing: " + repr(fragment)
            )

    for fragment in (
        "ELI_AUTO_RETRY_MAX_ATTEMPTS",
        ".eli_stage2_resume",
        "IN_PROGRESS",
        "SUCCESS",
        "FAILED",
    ):
        if fragment not in run_source:
            raise RuntimeError(
                "X13 run() regression/missing fragment: " + repr(fragment)
            )

    for fragment in (
        ".eli_stage2_resume",
        "state_path.unlink()",
        "state_dir.rmdir()",
        'state.get("scope") != scope',
        "return True",
    ):
        if fragment not in finalize_source:
            raise RuntimeError(
                "X13 finalize_campaign() regression/missing fragment: "
                + repr(fragment)
            )

    if find_source.count("_eli_resource_matches_request(") != 1:
        raise RuntimeError(
            "Expected exactly one identity match call inside find_eli()."
        )

    if scrape_source.count("_eli_resource_matches_request(") != 1:
        raise RuntimeError(
            "Expected exactly one terminal identity match call "
            "inside scrape_from_tuple()."
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X14 — APPLY REQUESTED/SELECTED ELI IDENTITY INTEGRITY PATCH"
    )
    print("=" * 120)

    print()
    print("1. FROZEN PRE-PATCH HASH GATES")
    print("-" * 120)

    for name, (path, expected) in FROZEN.items():
        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        passed = actual == expected

        print(f"{name}: {'PASS' if passed else 'FAIL'}")
        print("  expected:", expected)
        print("  actual:  ", actual)

        if not passed:
            raise RuntimeError(f"Frozen hash mismatch: {name}")

    raw = TARGET.read_bytes()
    newline = newline_style(raw)
    source = normalize(raw)

    print()
    print("2. PRE-PATCH STRUCTURAL GATES")
    print("-" * 120)

    validate_pre_patch(source)

    print("Current eli_scraper.py SHA256:", digest(TARGET))
    print("Identity helpers absent: PASS")
    print("find_eli legal_resources assignment unique: PASS")
    print("scrape_from_tuple terminal insertion point unique: PASS")

    patched_normalized = patch_source(source)
    validate_post_patch(patched_normalized)

    encoded = (
        patched_normalized
        .replace("\n", newline)
        .encode("utf-8")
    )
    expected_post_hash = sha256(encoded).hexdigest()

    print()
    print("3. GUARDED TRANSFORM PREVIEW")
    print("-" * 120)
    print(
        "find_eli: filter wrong legal_resource identities and continue: YES"
    )
    print(
        "scrape_from_tuple: terminal identity re-check before acquisition: YES"
    )
    print("chronological/in-force ranking rewritten: NO")
    print("X13 run()/finalize_campaign() rewritten: NO")
    print("Other production files modified: NO")
    print(
        "Expected post-patch eli_scraper.py SHA256:",
        expected_post_hash,
    )

    if BACKUP.exists():
        if digest(BACKUP) != EXPECTED_PRE_ELI:
            raise RuntimeError(
                "Existing X14 backup has unexpected SHA256; refusing patch."
            )
        print("Existing valid backup reused:", BACKUP)
    else:
        shutil.copy2(TARGET, BACKUP)
        if digest(BACKUP) != EXPECTED_PRE_ELI:
            raise RuntimeError("Backup verification failed.")
        print("Backup created:", BACKUP)

    tmp = TARGET.with_suffix(
        TARGET.suffix + ".p1_06x14_tmp"
    )
    tmp.write_bytes(encoded)

    try:
        tmp_source = normalize(tmp.read_bytes())
        validate_post_patch(tmp_source)

        if digest(tmp) != expected_post_hash:
            raise RuntimeError(
                "Temporary patched hash mismatch."
            )

        print()
        print("4. FINAL WRITE")
        print("-" * 120)
        tmp.replace(TARGET)

    finally:
        if tmp.exists():
            tmp.unlink()

    actual_post_hash = digest(TARGET)

    if actual_post_hash != expected_post_hash:
        raise RuntimeError(
            "Final production hash does not match previewed post-patch hash."
        )

    for name, (path, expected) in FROZEN.items():
        if name == "modules/eli_scraper.py":
            continue
        actual = digest(path)
        if actual != expected:
            raise RuntimeError(
                f"Non-target frozen file changed unexpectedly: {name}"
            )

    final_source = normalize(TARGET.read_bytes())
    validate_post_patch(final_source)

    print("modules/eli_scraper.py patch write: PASS")
    print("Post-patch AST/compile/structural validation: PASS")
    print("Backup SHA256:", digest(BACKUP))
    print("Post-patch SHA256:", actual_post_hash)
    print(
        "main.py unchanged:",
        digest(FROZEN["main.py"][0]) == FROZEN["main.py"][1],
    )
    print(
        "config.py unchanged:",
        digest(FROZEN["config.py"][0]) == FROZEN["config.py"][1],
    )
    print(
        "xml_parser.py unchanged:",
        digest(FROZEN["modules/xml_parser.py"][0])
        == FROZEN["modules/xml_parser.py"][1],
    )
    print(
        "chunking.py unchanged:",
        digest(FROZEN["modules/chunking.py"][0])
        == FROZEN["modules/chunking.py"][1],
    )

    print()
    print(
        "P1-06X14 PATCH APPLIED — "
        "run a distinct post-patch GREEN harness next."
    )
    print(
        "NEXT_EXPECTED_ELI_SCRAPER_SHA256="
        + actual_post_hash
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
