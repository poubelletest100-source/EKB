from __future__ import annotations

# P1-06X13B — guarded persistent cross-process auto-resume patch.
#
# Scope:
# - modify ONLY modules/eli_scraper.py::run();
# - persist per-document SUCCESS / failure state;
# - persist per-document attempt counters BEFORE each acquisition batch;
# - auto-resume on a later normal process launch;
# - never exceed ELI_AUTO_RETRY_MAX_ATTEMPTS (default 3) across restarts;
# - isolate state by an exact deterministic worklist fingerprint;
# - delete state after complete SUCCESS;
# - retain exhausted-failure state until later pipeline finalization (X13C).
#
# main.py and config.py are not modified by this patch.

import ast
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ELI_PATH = ROOT / "modules" / "eli_scraper.py"
MAIN_PATH = ROOT / "main.py"
CONFIG_PATH = ROOT / "config.py"

EXPECTED_PRE_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "f29ab0d6d283801336bb32573d70b336964e3d383fbf434f65e924bb017f37f7",
}

NEW_RUN = r'''def run(
    df_links: pd.DataFrame,
    proxies: Optional[dict] = None,
    limit: Optional[int] = None,
) -> List[bool]:
    # Bounded automatic Stage-2 recovery with persistent cross-process state.
    import hashlib as _hashlib
    import json as _json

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

    scope = [
        {
            "type": str(row["Type"]),
            "year": int(row["Year"]),
            "number": int(row["Number"]),
        }
        for _, row in all_docs.iterrows()
    ]

    scope_bytes = _json.dumps(
        scope,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    scope_fingerprint = _hashlib.sha256(
        scope_bytes
    ).hexdigest()

    state_dir = Path(output_path) / ".eli_stage2_resume"
    state_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    state_path = state_dir / f"{scope_fingerprint}.json"

    def _persist_state(payload) -> None:
        tmp_path = state_path.with_suffix(
            state_path.suffix + ".tmp"
        )
        tmp_path.write_text(
            _json.dumps(
                payload,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
        tmp_path.replace(state_path)

    if state_path.is_file():
        try:
            state = _json.loads(
                state_path.read_text(
                    encoding="utf-8",
                )
            )
        except (
            OSError,
            ValueError,
            TypeError,
        ) as exc:
            raise RuntimeError(
                "Stage-2 persistent resume state is unreadable: "
                f"{state_path}"
            ) from exc

        if (
            state.get("version") != 1
            or state.get("scope_fingerprint") != scope_fingerprint
            or state.get("scope") != scope
        ):
            raise RuntimeError(
                "Stage-2 persistent resume state does not match "
                "the current acquisition scope: "
                f"{state_path}"
            )

        documents = state.get("documents")

        if (
            not isinstance(documents, list)
            or len(documents) != total
        ):
            raise RuntimeError(
                "Stage-2 persistent resume state has an invalid "
                "document cardinality."
            )

        print(
            "[eli_scraper] "
            "État de reprise persistant détecté: "
            f"{state_path}"
        )
    else:
        state = {
            "version": 1,
            "scope_fingerprint": scope_fingerprint,
            "scope": scope,
            "documents": [
                {
                    "attempts": 0,
                    "status": "PENDING",
                }
                for _ in scope
            ],
        }
        _persist_state(state)

    documents = state["documents"]

    for index, document in enumerate(documents):
        attempts = document.get("attempts")
        status = document.get("status")

        if (
            not isinstance(attempts, int)
            or attempts < 0
        ):
            raise RuntimeError(
                "Stage-2 persistent resume state has an invalid "
                f"attempt counter at position {index}: {attempts!r}"
            )

        if status not in {
            "PENDING",
            "IN_PROGRESS",
            "FAILED",
            "SUCCESS",
        }:
            raise RuntimeError(
                "Stage-2 persistent resume state has an invalid "
                f"status at position {index}: {status!r}"
            )

    def _final_results() -> List[bool]:
        return [
            document.get("status") == "SUCCESS"
            for document in documents
        ]

    def _pending_positions() -> list[int]:
        return [
            index
            for index, document in enumerate(documents)
            if (
                document.get("status") != "SUCCESS"
                and int(document.get("attempts", 0)) < max_attempts
            )
        ]

    pending_positions = _pending_positions()

    while pending_positions:
        pending_docs = all_docs.iloc[
            pending_positions
        ].copy()

        attempt_numbers = [
            int(documents[position]["attempts"]) + 1
            for position in pending_positions
        ]

        if any(
            attempt_number > 1
            for attempt_number in attempt_numbers
        ):
            print(
                "[eli_scraper] "
                "Reprise automatique persistante: "
                f"{len(pending_positions)} document(s) à retenter; "
                f"tentative(s) {min(attempt_numbers)}"
                f"..{max(attempt_numbers)}/{max_attempts}."
            )

        # Persist consumption BEFORE the call: a hard crash cannot reset it.
        for position in pending_positions:
            document = documents[position]
            document["attempts"] = int(
                document["attempts"]
            ) + 1
            document["status"] = "IN_PROGRESS"

        _persist_state(state)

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

        for position, result in zip(
            pending_positions,
            attempt_results,
        ):
            documents[position]["status"] = (
                "SUCCESS"
                if bool(result)
                else "FAILED"
            )

        _persist_state(state)
        pending_positions = _pending_positions()

    final_results = _final_results()

    if all(final_results):
        try:
            state_path.unlink()
        except FileNotFoundError:
            pass

        try:
            state_dir.rmdir()
        except OSError:
            pass

        return final_results

    exhausted_positions = [
        index
        for index, document in enumerate(documents)
        if (
            document.get("status") != "SUCCESS"
            and int(document.get("attempts", 0)) >= max_attempts
        )
    ]

    if exhausted_positions:
        print(
            "[eli_scraper] "
            f"Budget de reprise persistant épuisé après "
            f"{max_attempts} tentative(s): "
            f"{len(exhausted_positions)} document(s) restent en échec. "
            "La pipeline continue avec les acquisitions disponibles."
        )

    # Keep terminal failure state on disk. X13C will define the explicit
    # pipeline-finalization/reset boundary for a later NEW campaign.
    _persist_state(state)

    return final_results
'''


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def newline_style(raw: bytes) -> str:
    return "\r\n" if b"\r\n" in raw else "\n"


def normalized_source(raw: bytes) -> str:
    return raw.decode("utf-8").replace("\r\n", "\n")


def function_span(
    source: str,
    name: str,
) -> tuple[int, int]:
    tree = ast.parse(source)

    matches = [
        node
        for node in tree.body
        if (
            isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            )
            and node.name == name
        )
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one top-level {name}(), "
            f"got {len(matches)}"
        )

    node = matches[0]

    if node.end_lineno is None:
        raise RuntimeError(
            f"AST has no end_lineno for {name}()"
        )

    return (
        node.lineno,
        node.end_lineno,
    )


def current_function_source(
    source: str,
    name: str,
) -> str:
    start, end = function_span(
        source,
        name,
    )
    return "\n".join(
        source.splitlines()[
            start - 1:end
        ]
    )


def validate_pre_patch_run(
    source: str,
) -> None:
    current = current_function_source(
        source,
        "run",
    )

    required = [
        "ELI_AUTO_RETRY_MAX_ATTEMPTS",
        "pending_positions = list(range(total))",
        "for attempt in range(1, max_attempts + 1):",
        "Budget de reprise épuisé",
        "return final_results",
    ]

    for fragment in required:
        if fragment not in current:
            raise RuntimeError(
                "Pre-patch X13A run() missing expected fragment: "
                f"{fragment!r}"
            )

    forbidden = [
        ".eli_stage2_resume",
        "scope_fingerprint",
        "IN_PROGRESS",
        "État de reprise persistant détecté",
    ]

    for fragment in forbidden:
        if fragment in current:
            raise RuntimeError(
                "X13B persistence patch appears already present: "
                f"{fragment!r}"
            )


def validate_post_patch(
    source: str,
) -> None:
    tree = ast.parse(source)
    compile(
        source,
        str(ELI_PATH),
        "exec",
    )

    current = current_function_source(
        source,
        "run",
    )

    required = [
        ".eli_stage2_resume",
        "scope_fingerprint",
        '"status": "PENDING"',
        '"status"] = "IN_PROGRESS"',
        "_persist_state(",
        "tmp_path.replace(state_path)",
        "_pending_positions()",
        "state_path.unlink()",
        "Budget de reprise persistant épuisé",
        "return final_results",
    ]

    for fragment in required:
        if fragment not in current:
            raise RuntimeError(
                "Post-patch run() missing required fragment: "
                f"{fragment!r}"
            )

    run_nodes = [
        node
        for node in tree.body
        if (
            isinstance(
                node,
                ast.FunctionDef,
            )
            and node.name == "run"
        )
    ]

    if len(run_nodes) != 1:
        raise RuntimeError(
            "Expected exactly one run() after patch, "
            f"got {len(run_nodes)}"
        )


def replace_run(
    source: str,
) -> str:
    start, end = function_span(
        source,
        "run",
    )

    lines = source.splitlines(
        keepends=True
    )

    replacement = NEW_RUN

    if not replacement.endswith("\n"):
        replacement += "\n"

    return "".join(
        lines[:start - 1]
        + replacement.splitlines(
            keepends=True
        )
        + lines[end:]
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X13B — APPLY PERSISTENT CROSS-PROCESS AUTO-RESUME PATCH"
    )
    print("=" * 120)

    actual_hashes = {
        "main.py": digest(MAIN_PATH),
        "config.py": digest(CONFIG_PATH),
        "modules/eli_scraper.py": digest(ELI_PATH),
    }

    print()
    print("1. PRE-PATCH HASH GATES")

    for name, expected in EXPECTED_PRE_HASHES.items():
        actual = actual_hashes[name]
        print(
            f"{name}: "
            + (
                "PASS"
                if actual == expected
                else "FAIL"
            )
        )
        print("  expected:", expected)
        print("  actual:  ", actual)

        if actual != expected:
            raise RuntimeError(
                f"{name} baseline hash mismatch; refusing patch."
            )

    raw = ELI_PATH.read_bytes()
    newline = newline_style(raw)
    source = normalized_source(raw)

    validate_pre_patch_run(source)

    transformed = replace_run(source)

    if transformed == source:
        raise RuntimeError(
            "Guarded transform made no change."
        )

    validate_post_patch(transformed)

    encoded = transformed.replace(
        "\n",
        newline,
    ).encode("utf-8")

    expected_post_hash = sha256(
        encoded
    ).hexdigest()

    print()
    print("2. GUARDED TRANSFORM")
    print("Target: modules/eli_scraper.py::run() ONLY")
    print(
        "Persistent scope isolation: "
        "SHA256 exact worklist fingerprint"
    )
    print(
        "Attempt counter persisted before acquisition call: YES"
    )
    print("Complete-success state cleanup: YES")
    print(
        "Exhausted-failure state retained for restart safety: YES"
    )
    print("main.py modified: NO")
    print("config.py modified: NO")
    print("AST/compile/structural checks: PASS")
    print(
        "Expected post-patch SHA256:",
        expected_post_hash,
    )

    backup = ELI_PATH.with_suffix(
        ELI_PATH.suffix
        + ".p1_06x13b_pre_patch.bak"
    )

    if backup.exists():
        raise RuntimeError(
            "Backup already exists; refusing to overwrite: "
            f"{backup}"
        )

    backup.write_bytes(raw)
    ELI_PATH.write_bytes(encoded)

    actual_post_hash = digest(ELI_PATH)

    if actual_post_hash != expected_post_hash:
        raise RuntimeError(
            "Post-write SHA256 mismatch: "
            f"expected {expected_post_hash}, "
            f"got {actual_post_hash}"
        )

    if digest(MAIN_PATH) != EXPECTED_PRE_HASHES["main.py"]:
        raise RuntimeError(
            "main.py changed unexpectedly during patch."
        )

    if digest(CONFIG_PATH) != EXPECTED_PRE_HASHES["config.py"]:
        raise RuntimeError(
            "config.py changed unexpectedly during patch."
        )

    print()
    print("3. RESULT")
    print("Backup:", backup)
    print(
        "modules/eli_scraper.py BEFORE:",
        actual_hashes["modules/eli_scraper.py"],
    )
    print(
        "modules/eli_scraper.py AFTER: ",
        actual_post_hash,
    )
    print("main.py unchanged: PASS")
    print("config.py unchanged: PASS")
    print("P1-06X13B PATCH: APPLIED")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
