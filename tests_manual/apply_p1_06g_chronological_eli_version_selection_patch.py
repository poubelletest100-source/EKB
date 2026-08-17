from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "eli_scraper.py"

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06f_chronological_selection_clean_red_pre_patch_20260816"
)
CHECKPOINT_TARGET = PREPATCH_CHECKPOINT / "modules" / "eli_scraper.py"
CHECKPOINT_MANIFEST = PREPATCH_CHECKPOINT / "MANIFEST.json"
CHECKPOINT_SUMS = PREPATCH_CHECKPOINT / "SHA256SUMS.txt"

EXPECTED_PRE_HASH = (
    "c2cb50e4554e243b8c31c2297a64161b09c8a5aee5b224cf880c4f9128f6498a"
)
EXPECTED_CHECKPOINT_MANIFEST_HASH = (
    "e944c159f8d9f0043df6980ee1fc68f58f8a89a64e136910b069bc5a99068c4d"
)
EXPECTED_CHECKPOINT_SUMS_HASH = (
    "256d9060a7376ed66d002da548e426dbda6cf609f80c95d4820498e90c583615"
)

FROZEN_HASHES = {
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
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",
}

PATCH_HELPERS = r'''
def _resource_expression_date(resource_url: str) -> Optional[date]:
    matches = re.findall(
        r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)",
        str(resource_url),
    )

    for value in reversed(matches):
        try:
            return date.fromisoformat(value)
        except ValueError:
            continue

    return None


def _select_dated_eli_resource(
    resources: list[str],
    reference_date: str,
    proxies: Optional[dict],
    session: requests.Session,
) -> tuple[Optional[str], bool]:
    # Returns (selection, handled).
    try:
        reference = date.fromisoformat(str(reference_date))
    except ValueError:
        return None, False

    dated: list[tuple[date, str]] = []

    for resource in resources:
        expression_date = _resource_expression_date(resource)
        if expression_date is None:
            return None, False
        dated.append((expression_date, resource))

    eligible = [
        row
        for row in dated
        if row[0] <= reference
    ]

    if not eligible:
        return None, True

    eligible.sort(
        key=lambda row: (row[0], row[1]),
        reverse=True,
    )

    for _, eli_url in eligible:
        try:
            if is_in_force_eli(
                eli_url,
                proxies=proxies,
                session=session,
            ):
                return eli_url, True
        except requests.RequestException:
            continue

    return eligible[0][1], True
'''

PATCH_FIND_ELI = r'''
def find_eli(
    doc_type: str,
    year: int,
    number: int,
    proxies: Optional[dict] = None,
    max_recursion: int = config.ELI_MAX_RECURSION,
    recursion_depth: int = 0,
    timeout=None,
    core_url: str = config.ELI_BASE_URL,
    reference_date: Optional[str] = None,
    session: Optional[requests.Session] = None,
) -> Optional[str]:
    # Recherche la version ELI valable à la date de référence.
    reference_date = (
        reference_date
        or config.REFERENCE_DATE
        or _today()
    )

    own_session = session is None
    session = session or build_session(proxies)

    try:
        for eli_type in _eli_candidates(doc_type):
            url = (
                f"{core_url}/{eli_type}/"
                f"{int(year)}/{int(number)}/"
                f"{reference_date}"
            )

            try:
                response = session.get(
                    url,
                    timeout=timeout or config.REQUEST_TIMEOUT,
                    headers={
                        "Accept":
                            "text/html,"
                            "application/xhtml+xml,"
                            "*/*;q=0.8"
                    },
                )

                if response.status_code == 404:
                    continue

                response.raise_for_status()

            except requests.RequestException:
                continue

            soup = BeautifulSoup(
                response.text,
                "lxml",
            )

            resources = _legal_resources(soup)

            if not resources:
                continue

            if len(resources) == 1:
                resource = resources[0]
                expression_date = _resource_expression_date(resource)

                if expression_date is not None:
                    try:
                        reference = date.fromisoformat(str(reference_date))
                    except ValueError:
                        reference = None

                    if (
                        reference is not None
                        and expression_date > reference
                    ):
                        continue

                return resource

            selection, handled = _select_dated_eli_resource(
                resources,
                str(reference_date),
                proxies,
                session,
            )

            if handled:
                if selection is not None:
                    return selection
                continue

            for eli_url in reversed(resources):
                try:
                    if is_in_force_eli(
                        eli_url,
                        proxies=proxies,
                        session=session,
                    ):
                        return eli_url
                except requests.RequestException:
                    continue

            return resources[-1]

        return None

    finally:
        if own_session:
            session.close()
'''


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def function_nodes(tree: ast.Module) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def replace_line_range(
    lines: list[str],
    start_line: int,
    end_line: int,
    replacement: str,
    newline: str,
) -> list[str]:
    replacement_lines = [
        row + newline
        for row in replacement.strip("\n").split("\n")
    ]
    return lines[: start_line - 1] + replacement_lines + lines[end_line:]


def verify_frozen_files() -> None:
    failures = []

    for relative, expected in FROZEN_HASHES.items():
        path = ROOT / Path(relative)

        if not path.is_file():
            failures.append(f"MISSING {relative}")
            continue

        actual = digest(path)

        if actual != expected:
            failures.append(f"HASH {relative}: {actual}")

    if failures:
        raise RuntimeError(
            "Frozen-file gate failed:\n"
            + "\n".join(failures)
        )


def has_import(tree: ast.Module, module_name: str) -> bool:
    for node in tree.body:
        if isinstance(node, ast.Import):
            if any(alias.name == module_name for alias in node.names):
                return True
    return False


def insert_import_re_if_needed(source: str, newline: str) -> str:
    tree = ast.parse(source, filename=str(TARGET))

    if has_import(tree, "re"):
        return source

    lines = source.splitlines(keepends=True)
    insert_after = 0

    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            insert_after = max(insert_after, node.end_lineno)

    lines.insert(insert_after, "import re" + newline)
    return "".join(lines)


def main() -> int:
    print("=" * 120)
    print("P1-06G - APPLY MINIMAL CHRONOLOGICAL ELI VERSION-SELECTION PATCH")
    print("=" * 120)

    verify_frozen_files()

    for path in (
        TARGET,
        CHECKPOINT_TARGET,
        CHECKPOINT_MANIFEST,
        CHECKPOINT_SUMS,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    pre_hash = digest(TARGET)
    checkpoint_target_hash = digest(CHECKPOINT_TARGET)
    checkpoint_manifest_hash = digest(CHECKPOINT_MANIFEST)
    checkpoint_sums_hash = digest(CHECKPOINT_SUMS)

    print("Current eli_scraper.py SHA256:", pre_hash)
    print("Checkpoint eli_scraper.py SHA256:", checkpoint_target_hash)
    print("Checkpoint MANIFEST SHA256:", checkpoint_manifest_hash)
    print("Checkpoint SHA256SUMS SHA256:", checkpoint_sums_hash)

    if pre_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: current eli_scraper.py does not match "
            "the P1-06F clean-RED baseline.\n"
            f"Expected: {EXPECTED_PRE_HASH}\n"
            f"Actual:   {pre_hash}"
        )

    if checkpoint_target_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: checkpoint eli_scraper.py mismatch."
        )

    if checkpoint_manifest_hash != EXPECTED_CHECKPOINT_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: P1-06F checkpoint MANIFEST mismatch."
        )

    if checkpoint_sums_hash != EXPECTED_CHECKPOINT_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: P1-06F checkpoint SHA256SUMS mismatch."
        )

    raw = TARGET.read_bytes()
    newline = "\r\n" if b"\r\n" in raw else "\n"
    source = raw.decode("utf-8")

    tree = ast.parse(source, filename=str(TARGET))
    functions = function_nodes(tree)

    if "find_eli" not in functions:
        raise RuntimeError("find_eli() not found.")

    for forbidden in (
        "_resource_expression_date",
        "_select_dated_eli_resource",
    ):
        if forbidden in functions:
            raise RuntimeError(
                f"Refusing patch: {forbidden} already exists."
            )

    find_node = functions["find_eli"]
    lines = source.splitlines(keepends=True)

    combined_patch = (
        PATCH_HELPERS.strip("\n")
        + "\n\n\n"
        + PATCH_FIND_ELI.strip("\n")
    )

    lines = replace_line_range(
        lines,
        find_node.lineno,
        find_node.end_lineno,
        combined_patch,
        newline,
    )

    patched_source = "".join(lines)
    patched_source = insert_import_re_if_needed(
        patched_source,
        newline,
    )

    compile(patched_source, str(TARGET), "exec")

    patched_tree = ast.parse(
        patched_source,
        filename=str(TARGET),
    )
    patched_functions = function_nodes(patched_tree)

    for required_name in (
        "_resource_expression_date",
        "_select_dated_eli_resource",
        "find_eli",
    ):
        if required_name not in patched_functions:
            raise RuntimeError(
                f"Patched function missing: {required_name}"
            )

    tmp_path = TARGET.with_suffix(TARGET.suffix + ".p1_06g_tmp")

    tmp_path.write_text(
        patched_source,
        encoding="utf-8",
        newline="",
    )

    compile(
        tmp_path.read_text(encoding="utf-8"),
        str(tmp_path),
        "exec",
    )

    tmp_path.replace(TARGET)

    post_hash = digest(TARGET)

    if post_hash == pre_hash:
        raise RuntimeError(
            "Patch produced no eli_scraper.py hash change."
        )

    verify_frozen_files()

    if digest(CHECKPOINT_TARGET) != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Pre-patch checkpoint copy changed unexpectedly."
        )

    print()
    print("Patch applied successfully.")
    print("eli_scraper.py BEFORE:", pre_hash)
    print("eli_scraper.py AFTER: ", post_hash)
    print("Pre-patch checkpoint preserved:", True)
    print("Other frozen production files unchanged:", True)
    print("P1-06C content-validation code preserved by scope:", True)
    print("is_in_force_eli modified:", False)
    print("Network used:", False)
    print()
    print("NEXT_EXPECTED_ELI_SCRAPER_SHA256=" + post_hash)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
