from __future__ import annotations

"""
P1-06X16B — GUARDED PATCH — EXCLUDE RELATED DECISIONS FROM ACQUISITION SCOPE

Allowed production change:
- modules/eli_scraper.py::_related_documents ONLY

Business contract:
- MAIN scope unchanged;
- RELATED keeps Regulation / Directive only;
- RELATED Decision excluded before run() builds all_docs.

Safety:
- frozen pre-patch hashes;
- exact immutable RED hash;
- exact pre-patch function source gate;
- backup before write;
- AST isolation proves only _related_documents changed;
- find_eli(), _find_eli_once(), scrape_from_tuple(), run(),
  finalize_campaign() unchanged;
- no network;
- no acquisition;
- no runtime corpus writes.
"""

import ast
from hashlib import sha256
from pathlib import Path
import shutil
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TARGET = ROOT / "modules" / "eli_scraper.py"
BACKUP = ROOT / "modules" / "eli_scraper.py.p1_06x16_pre_patch.bak"

EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "2cfc63b91095567579e623d4ab9a7c75528804774fab926d40990da4cc237a36",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",
    "tests_manual/test_p1_06x16a_exclude_related_decisions_scope_red.py":
        "518eda6c98d55cb21411edd0e7a0f785bd75845b681131fd885b901ddb56ad35",
}

OLD_FUNCTION = """def _related_documents(df_links: pd.DataFrame) -> pd.DataFrame:
    required = {
        "Related_to_Type",
        "Related_to_Year",
        "Related_to_Number",
    }
    if not required.issubset(df_links.columns):
        return pd.DataFrame(columns=["Type", "Year", "Number"])

    related = df_links[
        ["Related_to_Type", "Related_to_Year", "Related_to_Number"]
    ].dropna()

    if related.empty:
        return pd.DataFrame(columns=["Type", "Year", "Number"])

    related = related.rename(
        columns={
            "Related_to_Type": "Type",
            "Related_to_Year": "Year",
            "Related_to_Number": "Number",
        }
    )
    return related
"""

NEW_FUNCTION = """def _related_documents(df_links: pd.DataFrame) -> pd.DataFrame:
    required = {
        "Related_to_Type",
        "Related_to_Year",
        "Related_to_Number",
    }
    if not required.issubset(df_links.columns):
        return pd.DataFrame(columns=["Type", "Year", "Number"])

    related = df_links[
        ["Related_to_Type", "Related_to_Year", "Related_to_Number"]
    ].dropna()

    if related.empty:
        return pd.DataFrame(columns=["Type", "Year", "Number"])

    related = related.rename(
        columns={
            "Related_to_Type": "Type",
            "Related_to_Year": "Year",
            "Related_to_Number": "Number",
        }
    )

    allowed_related_types = {
        "regulation",
        "directive",
    }
    related = related[
        related["Type"]
        .astype(str)
        .str.strip()
        .str.casefold()
        .isin(allowed_related_types)
    ]

    return related
"""


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def source_function(source: str, name: str) -> str:
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)

    for node in tree.body:
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == name
        ):
            return "".join(
                lines[node.lineno - 1:node.end_lineno]
            )

    raise RuntimeError(f"Function not found: {name}")


def top_level_named_ast(source: str) -> dict[str, str]:
    tree = ast.parse(source)
    result: dict[str, str] = {}

    for node in tree.body:
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
        ):
            key = f"{type(node).__name__}:{node.name}"
            result[key] = ast.dump(
                node,
                include_attributes=False,
            )

    return result


def anonymous_top_level_ast(source: str) -> list[str]:
    tree = ast.parse(source)

    return [
        ast.dump(node, include_attributes=False)
        for node in tree.body
        if not isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
        )
    ]


def assert_hashes() -> None:
    print("1. FROZEN PRE-PATCH HASH GATES")
    print("-" * 120)

    failures = []

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(path) if path.is_file() else None
        passed = actual == expected

        print(f"{relative}: {'PASS' if passed else 'FAIL'}")
        print("  expected:", expected)
        print("  actual:  ", actual)

        if not passed:
            failures.append(relative)

    if failures:
        raise RuntimeError(
            "Frozen hash gate failed: " + ", ".join(failures)
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X16B — GUARDED PATCH — "
        "EXCLUDE RELATED DECISIONS FROM ACQUISITION SCOPE"
    )
    print("=" * 120)

    assert_hashes()

    print()
    print("2. STRUCTURAL PRE-PATCH GATES")
    print("-" * 120)

    before = TARGET.read_text(encoding="utf-8")
    actual_old = source_function(before, "_related_documents")
    old_exact = actual_old == OLD_FUNCTION

    print("_related_documents exact source gate:", old_exact)

    if not old_exact:
        print()
        print("ACTUAL _related_documents:")
        print(actual_old)
        raise RuntimeError(
            "Exact pre-patch function source differs; refusing write."
        )

    protected_functions = [
        "find_eli",
        "_find_eli_once",
        "scrape_from_tuple",
        "run",
        "finalize_campaign",
    ]

    before_protected: dict[str, str] = {}

    for name in protected_functions:
        try:
            before_protected[name] = source_function(before, name)
            print(f"{name}: present")
        except RuntimeError:
            if name == "finalize_campaign":
                print(f"{name}: absent")
            else:
                raise

    print()
    print("3. PATCH PREVIEW")
    print("-" * 120)
    print(
        "Allowed production target:",
        "modules/eli_scraper.py::_related_documents",
    )
    print("MAIN filtering added:", False)
    print("RELATED Regulation kept:", True)
    print("RELATED Directive kept:", True)
    print("RELATED Decision kept:", False)
    print("find_eli changed:", False)
    print("scrape_from_tuple changed:", False)
    print("run changed:", False)

    if before.count(OLD_FUNCTION) != 1:
        raise RuntimeError(
            "Expected exactly one OLD_FUNCTION occurrence."
        )

    after = before.replace(
        OLD_FUNCTION,
        NEW_FUNCTION,
        1,
    )

    ast.parse(after)

    before_named = top_level_named_ast(before)
    after_named = top_level_named_ast(after)
    before_anon = anonymous_top_level_ast(before)
    after_anon = anonymous_top_level_ast(after)

    expected_key = "FunctionDef:_related_documents"

    changed_named = sorted(
        key
        for key in (set(before_named) | set(after_named))
        if before_named.get(key) != after_named.get(key)
    )

    only_expected_function_changed = (
        changed_named == [expected_key]
    )
    anonymous_unchanged = (
        before_anon == after_anon
    )

    print(
        "Only _related_documents AST changes:",
        only_expected_function_changed,
    )
    print(
        "Anonymous top-level AST unchanged:",
        anonymous_unchanged,
    )
    print("Changed named nodes:", changed_named)

    if not (
        only_expected_function_changed
        and anonymous_unchanged
    ):
        raise RuntimeError(
            "Patch isolation preview failed; refusing write."
        )

    for name, old_source in before_protected.items():
        new_source = source_function(after, name)
        if new_source != old_source:
            raise RuntimeError(
                f"Protected function would change: {name}"
            )

    print(
        "Protected function source preservation preview: PASS"
    )

    print()
    print("4. BACKUP + WRITE")
    print("-" * 120)

    if BACKUP.exists():
        backup_hash = digest(BACKUP)

        if backup_hash != EXPECTED_HASHES["modules/eli_scraper.py"]:
            raise RuntimeError(
                "Existing X16 backup has unexpected hash; refusing overwrite."
            )

        print(
            "Backup already exists with correct hash:",
            BACKUP.relative_to(ROOT),
        )

    else:
        shutil.copy2(TARGET, BACKUP)
        print(
            "Backup created:",
            BACKUP.relative_to(ROOT),
        )

    backup_hash = digest(BACKUP)
    print("Backup SHA256:", backup_hash)

    if backup_hash != EXPECTED_HASHES["modules/eli_scraper.py"]:
        raise RuntimeError(
            "Backup hash mismatch; refusing production write."
        )

    tmp = TARGET.with_suffix(
        TARGET.suffix + ".p1_06x16.tmp"
    )

    tmp.write_text(
        after,
        encoding="utf-8",
        newline="",
    )

    staged = tmp.read_text(encoding="utf-8")

    if staged != after:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(
            "Staged file differs from intended content."
        )

    ast.parse(staged)
    tmp.replace(TARGET)

    print("Production write: DONE")

    print()
    print("5. POST-WRITE ISOLATION VALIDATION")
    print("-" * 120)

    current = TARGET.read_text(encoding="utf-8")

    if current != after:
        raise RuntimeError(
            "Post-write file differs from intended content."
        )

    current_related = source_function(
        current,
        "_related_documents",
    )

    print(
        "_related_documents exact patched source:",
        current_related == NEW_FUNCTION,
    )

    if current_related != NEW_FUNCTION:
        raise RuntimeError(
            "Patched function source mismatch."
        )

    current_named = top_level_named_ast(current)
    current_anon = anonymous_top_level_ast(current)

    changed_named_post = sorted(
        key
        for key in (set(before_named) | set(current_named))
        if before_named.get(key) != current_named.get(key)
    )

    only_expected_post = (
        changed_named_post == [expected_key]
    )

    print(
        "Only _related_documents changed vs backup:",
        only_expected_post,
    )
    print(
        "Anonymous top-level unchanged vs backup:",
        current_anon == before_anon,
    )

    if not (
        only_expected_post
        and current_anon == before_anon
    ):
        raise RuntimeError(
            "Post-write isolation validation failed."
        )

    for name, old_source in before_protected.items():
        unchanged = (
            source_function(current, name)
            == old_source
        )
        print(f"{name} source unchanged:", unchanged)

        if not unchanged:
            raise RuntimeError(
                f"Protected function changed: {name}"
            )

    for relative in (
        "main.py",
        "config.py",
        "modules/xml_parser.py",
        "modules/chunking.py",
        "data/RTS_links.xlsx",
        "tests_manual/test_p1_06x16a_exclude_related_decisions_scope_red.py",
    ):
        expected = EXPECTED_HASHES[relative]
        actual = digest(ROOT / relative)
        passed = actual == expected

        print(f"{relative} unchanged:", passed)

        if not passed:
            raise RuntimeError(
                f"Unexpected collateral change: {relative}"
            )

    new_hash = digest(TARGET)

    print()
    print("6. RESULT")
    print("-" * 120)
    print(
        "Pre-patch eli_scraper SHA256:",
        EXPECTED_HASHES["modules/eli_scraper.py"],
    )
    print(
        "Backup eli_scraper SHA256:",
        backup_hash,
    )
    print(
        "NEW eli_scraper SHA256:",
        new_hash,
    )
    print(
        "Production files changed:",
        ["modules/eli_scraper.py"],
    )
    print("External network used:", False)
    print("Acquisition invoked:", False)
    print(
        "P1-06X16B: PATCH APPLICATION GREEN — "
        "only _related_documents changed; post-patch behavioral GREEN "
        "must be proven by a distinct harness."
    )
    print(
        f"NEXT_EXPECTED_ELI_SCRAPER_SHA256={new_hash}"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
