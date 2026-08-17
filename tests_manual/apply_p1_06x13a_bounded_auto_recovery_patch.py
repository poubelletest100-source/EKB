from __future__ import annotations

# P1-06X13A — guarded production patch.
#
# Patch scope:
# - modify ONLY modules/eli_scraper.py::run();
# - 3 total attempts by default;
# - retry only documents whose previous attempt returned False;
# - never replay a document after it returned True;
# - stop strictly after the retry budget;
# - preserve final result order;
# - leave main.py unchanged.
#
# Optional config override:
#     ELI_AUTO_RETRY_MAX_ATTEMPTS = <positive integer>

import ast
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ELI_PATH = ROOT / "modules" / "eli_scraper.py"
MAIN_PATH = ROOT / "main.py"

EXPECTED_PRE_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "modules/eli_scraper.py":
        "12b8942c82e98beff029f2e2789120300fea8a9ed3990bcd9bf8dc33b8dd67a0",
}

NEW_RUN = '''def run(
    df_links: pd.DataFrame,
    proxies: Optional[dict] = None,
    limit: Optional[int] = None,
) -> List[bool]:
    # Bounded automatic Stage-2 recovery.
    # Default: 3 TOTAL attempts per document.
    # Only False results are retried; successful documents are never replayed.
    config.ensure_directories()
    output_path = config.DATA_PATH / config.INPUTS_FOLDER

    main = df_links[["Type", "Year", "Number"]].drop_duplicates()
    related = _related_documents(df_links)

    all_docs = (
        pd.concat([main, related], ignore_index=True)
        .dropna()
        .drop_duplicates()
    )

    if limit is not None:
        all_docs = all_docs.iloc[:limit].copy()

    total = len(all_docs)
    print(f"[eli_scraper] {total} document(s) unique(s) à traiter.")

    if total == 0:
        return []

    configured_attempts = getattr(
        config,
        "ELI_AUTO_RETRY_MAX_ATTEMPTS",
        3,
    )
    try:
        max_attempts = int(configured_attempts)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "ELI_AUTO_RETRY_MAX_ATTEMPTS must be a positive integer, "
            f"got {configured_attempts!r}"
        ) from exc

    if max_attempts < 1:
        raise ValueError(
            "ELI_AUTO_RETRY_MAX_ATTEMPTS must be >= 1, "
            f"got {max_attempts}"
        )

    final_results = [False] * total
    pending_positions = list(range(total))

    for attempt in range(1, max_attempts + 1):
        if not pending_positions:
            break

        pending_docs = all_docs.iloc[pending_positions].copy()

        if attempt > 1:
            print(
                "[eli_scraper] "
                f"Reprise automatique {attempt}/{max_attempts}: "
                f"{len(pending_positions)} document(s) en échec à retenter."
            )

        attempt_results = scrape_documents_parallel(
            pending_docs,
            proxies=proxies,
            output_path=output_path,
            limit=None,
        )

        if len(attempt_results) != len(pending_positions):
            raise RuntimeError(
                "Stage-2 acquisition returned an unexpected result count: "
                f"expected {len(pending_positions)}, "
                f"got {len(attempt_results)}"
            )

        next_pending = []

        for position, result in zip(
            pending_positions,
            attempt_results,
        ):
            success = bool(result)
            final_results[position] = success

            if not success:
                next_pending.append(position)

        pending_positions = next_pending

    if pending_positions:
        print(
            "[eli_scraper] "
            f"Budget de reprise épuisé après {max_attempts} tentative(s): "
            f"{len(pending_positions)} document(s) restent en échec. "
            "La pipeline continue avec les acquisitions disponibles."
        )

    return final_results
'''


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def newline_style(raw: bytes) -> str:
    return "\r\n" if b"\r\n" in raw else "\n"


def normalized_source(raw: bytes) -> str:
    return raw.decode("utf-8").replace("\r\n", "\n")


def function_span(source: str, name: str) -> tuple[int, int]:
    tree = ast.parse(source)
    matches = [
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one top-level {name}(), got {len(matches)}"
        )

    node = matches[0]
    if node.end_lineno is None:
        raise RuntimeError(f"AST has no end_lineno for {name}()")

    return node.lineno, node.end_lineno


def validate_pre_patch_run(source: str) -> None:
    start, end = function_span(source, "run")
    current = "\n".join(source.splitlines()[start - 1:end])

    required = [
        "df_links: pd.DataFrame",
        "proxies: Optional[dict] = None",
        "limit: Optional[int] = None",
        "config.ensure_directories()",
        "_related_documents(df_links)",
        "return scrape_documents_parallel(",
    ]

    for fragment in required:
        if fragment not in current:
            raise RuntimeError(
                f"Pre-patch run() missing expected fragment: {fragment!r}"
            )

    for fragment in (
        "ELI_AUTO_RETRY_MAX_ATTEMPTS",
        "pending_positions",
        "Reprise automatique",
    ):
        if fragment in current:
            raise RuntimeError(
                f"Bounded-retry patch appears already present: {fragment!r}"
            )


def validate_post_patch(source: str) -> None:
    tree = ast.parse(source)
    compile(source, str(ELI_PATH), "exec")

    start, end = function_span(source, "run")
    current = "\n".join(source.splitlines()[start - 1:end])

    required = [
        "ELI_AUTO_RETRY_MAX_ATTEMPTS",
        "max_attempts = int(configured_attempts)",
        "pending_positions = list(range(total))",
        "for attempt in range(1, max_attempts + 1):",
        "pending_docs = all_docs.iloc[pending_positions].copy()",
        "attempt_results = scrape_documents_parallel(",
        "next_pending.append(position)",
        "Budget de reprise épuisé",
        "return final_results",
    ]

    for fragment in required:
        if fragment not in current:
            raise RuntimeError(
                f"Post-patch run() missing required fragment: {fragment!r}"
            )

    run_nodes = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "run"
    ]
    if len(run_nodes) != 1:
        raise RuntimeError(
            f"Expected exactly one run() after patch, got {len(run_nodes)}"
        )


def replace_run(source: str) -> str:
    start, end = function_span(source, "run")
    lines = source.splitlines(keepends=True)

    replacement = NEW_RUN
    if not replacement.endswith("\n"):
        replacement += "\n"

    return "".join(
        lines[:start - 1]
        + replacement.splitlines(keepends=True)
        + lines[end:]
    )


def main() -> int:
    print("=" * 120)
    print("P1-06X13A — APPLY BOUNDED AUTOMATIC STAGE-2 RECOVERY PATCH")
    print("=" * 120)

    actual_main = digest(MAIN_PATH)
    actual_eli = digest(ELI_PATH)

    print()
    print("1. PRE-PATCH HASH GATES")
    print("main.py:", actual_main)
    print("modules/eli_scraper.py:", actual_eli)

    if actual_main != EXPECTED_PRE_HASHES["main.py"]:
        raise RuntimeError("main.py baseline hash mismatch; refusing patch.")

    if actual_eli != EXPECTED_PRE_HASHES["modules/eli_scraper.py"]:
        raise RuntimeError(
            "modules/eli_scraper.py baseline hash mismatch; refusing patch."
        )

    print("Hash gates: PASS")

    raw = ELI_PATH.read_bytes()
    newline = newline_style(raw)
    source = normalized_source(raw)

    validate_pre_patch_run(source)
    transformed = replace_run(source)

    if transformed == source:
        raise RuntimeError("Guarded transform made no change.")

    validate_post_patch(transformed)

    encoded = transformed.replace("\n", newline).encode("utf-8")
    expected_post_hash = sha256(encoded).hexdigest()

    print()
    print("2. GUARDED TRANSFORM")
    print("Target: modules/eli_scraper.py::run() ONLY")
    print("Default maximum attempts: 3 TOTAL")
    print("Optional config override: ELI_AUTO_RETRY_MAX_ATTEMPTS")
    print("AST/compile/structural checks: PASS")
    print("Expected post-patch SHA256:", expected_post_hash)

    backup = ELI_PATH.with_suffix(
        ELI_PATH.suffix + ".p1_06x13a_pre_patch.bak"
    )

    if backup.exists():
        raise RuntimeError(
            f"Backup already exists; refusing to overwrite: {backup}"
        )

    backup.write_bytes(raw)
    ELI_PATH.write_bytes(encoded)

    actual_post_hash = digest(ELI_PATH)

    if actual_post_hash != expected_post_hash:
        raise RuntimeError(
            "Post-write SHA256 mismatch: "
            f"expected {expected_post_hash}, got {actual_post_hash}"
        )

    if digest(MAIN_PATH) != EXPECTED_PRE_HASHES["main.py"]:
        raise RuntimeError("main.py changed unexpectedly during patch.")

    print()
    print("3. RESULT")
    print("Backup:", backup)
    print("modules/eli_scraper.py BEFORE:", actual_eli)
    print("modules/eli_scraper.py AFTER: ", actual_post_hash)
    print("main.py unchanged: PASS")
    print("P1-06X13A PATCH: APPLIED")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
