from __future__ import annotations

# P1-06X13C — guarded campaign-finalization patch.
#
# Scope:
# - add eli_scraper.finalize_campaign();
# - call it from main.run_pipeline() only after every enabled stage has
#   completed without exception;
# - preserve X13B state on any downstream exception;
# - allow a later genuine pipeline campaign to start with a fresh budget.

import ast
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAIN_PATH = ROOT / "main.py"
ELI_PATH = ROOT / "modules" / "eli_scraper.py"
CONFIG_PATH = ROOT / "config.py"

EXPECTED_PRE_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "f510e47f2a4cd71c3654c0eee11d65f908c05acc67b99183e1cd3c1adef8b3ed",
}


FINALIZE_FUNCTION = r"""
def finalize_campaign(
    df_links: pd.DataFrame,
    limit: Optional[int] = None,
) -> bool:
    # Finalize the exact Stage-2 campaign only after successful pipeline
    # completion. X13B state is deliberately retained on failure/restart.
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

    if len(all_docs) == 0:
        return False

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
    state_path = state_dir / f"{scope_fingerprint}.json"

    if not state_path.is_file():
        return False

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
            "Stage-2 campaign state cannot be finalized because "
            f"it is unreadable: {state_path}"
        ) from exc

    if (
        state.get("version") != 1
        or state.get("scope_fingerprint") != scope_fingerprint
        or state.get("scope") != scope
    ):
        raise RuntimeError(
            "Stage-2 campaign state cannot be finalized because "
            "it does not match the current acquisition scope: "
            f"{state_path}"
        )

    documents = state.get("documents")

    if (
        not isinstance(documents, list)
        or len(documents) != len(scope)
    ):
        raise RuntimeError(
            "Stage-2 campaign state cannot be finalized because "
            "its document cardinality is invalid."
        )

    state_path.unlink()

    try:
        state_dir.rmdir()
    except OSError:
        pass

    print(
        "[eli_scraper] "
        "Campagne Stage 2 clôturée après succès de la pipeline: "
        f"{scope_fingerprint}"
    )

    return True
"""


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def newline_style(raw: bytes) -> str:
    return "\r\n" if b"\r\n" in raw else "\n"


def normalized_source(raw: bytes) -> str:
    return raw.decode("utf-8").replace("\r\n", "\n")


def function_node(source: str, name: str) -> ast.FunctionDef:
    tree = ast.parse(source)
    matches = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == name
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one top-level {name}(), got {len(matches)}"
        )

    return matches[0]


def function_source(source: str, name: str) -> str:
    node = function_node(source, name)

    if node.end_lineno is None:
        raise RuntimeError(
            f"AST has no end_lineno for {name}()"
        )

    return "\n".join(
        source.splitlines()[
            node.lineno - 1:node.end_lineno
        ]
    )


def validate_pre_patch(
    main_source: str,
    eli_source: str,
) -> None:
    main_run = function_source(
        main_source,
        "run_pipeline",
    )
    eli_run = function_source(
        eli_source,
        "run",
    )

    for fragment in (
        "eli_scraper.run(",
        "xml_parser.run()",
        "chunking.run()",
        "if with_confluence:",
        "except Exception:",
        "return False",
        "return True",
    ):
        if fragment not in main_run:
            raise RuntimeError(
                "Pre-patch main.run_pipeline() missing expected fragment: "
                f"{fragment!r}"
            )

    if "finalize_campaign(" in main_source:
        raise RuntimeError(
            "X13C main.py finalization appears already present."
        )

    for fragment in (
        ".eli_stage2_resume",
        "scope_fingerprint",
        '"status": "PENDING"',
        '"status"] = "IN_PROGRESS"',
        "Budget de reprise persistant épuisé",
    ):
        if fragment not in eli_run:
            raise RuntimeError(
                "Pre-patch X13B eli_scraper.run() missing expected fragment: "
                f"{fragment!r}"
            )

    tree = ast.parse(eli_source)
    if any(
        isinstance(node, ast.FunctionDef)
        and node.name == "finalize_campaign"
        for node in tree.body
    ):
        raise RuntimeError(
            "X13C eli_scraper.finalize_campaign() appears already present."
        )


def patch_main(source: str) -> str:
    old = """        if with_confluence:
            print("\\n=== ETAPE 5 : Confluence ===")
            confluencer.run()

    except Exception:
"""

    new = """        if with_confluence:
            print("\\n=== ETAPE 5 : Confluence ===")
            confluencer.run()

        if from_step <= 2:
            eli_scraper.finalize_campaign(
                df_links,
                limit=max_documents,
            )

    except Exception:
"""

    if source.count(old) != 1:
        raise RuntimeError(
            "Could not locate the unique guarded main.py insertion point."
        )

    return source.replace(
        old,
        new,
        1,
    )


def patch_eli(source: str) -> str:
    if not source.endswith("\n"):
        source += "\n"

    return source + "\n" + FINALIZE_FUNCTION.lstrip("\n")


def validate_post_patch(
    main_source: str,
    eli_source: str,
) -> None:
    ast.parse(main_source)
    ast.parse(eli_source)

    compile(
        main_source,
        str(MAIN_PATH),
        "exec",
    )
    compile(
        eli_source,
        str(ELI_PATH),
        "exec",
    )

    main_run = function_source(
        main_source,
        "run_pipeline",
    )

    for fragment in (
        "if from_step <= 2:",
        "eli_scraper.finalize_campaign(",
        "df_links,",
        "limit=max_documents,",
        "except Exception:",
    ):
        if fragment not in main_run:
            raise RuntimeError(
                "Post-patch main.run_pipeline() missing required fragment: "
                f"{fragment!r}"
            )

    finalize_pos = main_run.find(
        "eli_scraper.finalize_campaign("
    )
    except_pos = main_run.find(
        "except Exception:"
    )

    if (
        finalize_pos < 0
        or except_pos < 0
        or finalize_pos > except_pos
    ):
        raise RuntimeError(
            "Campaign finalization is not guarded by run_pipeline() try/except."
        )

    finalize_source = function_source(
        eli_source,
        "finalize_campaign",
    )

    for fragment in (
        ".eli_stage2_resume",
        "scope_fingerprint",
        "state_path.is_file()",
        "state_path.unlink()",
        "state_dir.rmdir()",
        'state.get("scope") != scope',
        "Campagne Stage 2 clôturée après succès de la pipeline",
        "return True",
    ):
        if fragment not in finalize_source:
            raise RuntimeError(
                "Post-patch finalize_campaign() missing required fragment: "
                f"{fragment!r}"
            )

    tree = ast.parse(eli_source)
    finalize_nodes = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "finalize_campaign"
    ]

    if len(finalize_nodes) != 1:
        raise RuntimeError(
            "Expected exactly one finalize_campaign(), "
            f"got {len(finalize_nodes)}"
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X13C — APPLY CAMPAIGN FINALIZATION / FUTURE RETRY RESET PATCH"
    )
    print("=" * 120)

    actual_pre = {
        "main.py":
            digest(MAIN_PATH),
        "config.py":
            digest(CONFIG_PATH),
        "modules/eli_scraper.py":
            digest(ELI_PATH),
    }

    print()
    print("1. PRE-PATCH HASH GATES")

    for name, expected in EXPECTED_PRE_HASHES.items():
        actual = actual_pre[name]
        passed = actual == expected

        print(
            f"{name}: {'PASS' if passed else 'FAIL'}"
        )
        print(
            "  expected:",
            expected,
        )
        print(
            "  actual:  ",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"{name} baseline hash mismatch; refusing patch."
            )

    main_raw = MAIN_PATH.read_bytes()
    eli_raw = ELI_PATH.read_bytes()

    main_newline = newline_style(main_raw)
    eli_newline = newline_style(eli_raw)

    main_source = normalized_source(main_raw)
    eli_source = normalized_source(eli_raw)

    validate_pre_patch(
        main_source,
        eli_source,
    )

    patched_main = patch_main(
        main_source
    )
    patched_eli = patch_eli(
        eli_source
    )

    if patched_main == main_source:
        raise RuntimeError(
            "Guarded main.py transform made no change."
        )

    if patched_eli == eli_source:
        raise RuntimeError(
            "Guarded eli_scraper.py transform made no change."
        )

    validate_post_patch(
        patched_main,
        patched_eli,
    )

    encoded_main = patched_main.replace(
        "\n",
        main_newline,
    ).encode("utf-8")

    encoded_eli = patched_eli.replace(
        "\n",
        eli_newline,
    ).encode("utf-8")

    expected_main_post = sha256(
        encoded_main
    ).hexdigest()

    expected_eli_post = sha256(
        encoded_eli
    ).hexdigest()

    print()
    print("2. GUARDED TRANSFORM")
    print(
        "main.py: finalization only after all enabled stages complete"
    )
    print(
        "eli_scraper.py: exact-scope finalize_campaign() added"
    )
    print(
        "Failure path finalization: NO"
    )
    print(
        "Future genuine campaign gets fresh retry budget: YES"
    )
    print(
        "config.py modified: NO"
    )
    print(
        "AST/compile/structural checks: PASS"
    )
    print(
        "Expected post-patch main.py SHA256:",
        expected_main_post,
    )
    print(
        "Expected post-patch modules/eli_scraper.py SHA256:",
        expected_eli_post,
    )

    main_backup = MAIN_PATH.with_suffix(
        MAIN_PATH.suffix
        + ".p1_06x13c_pre_patch.bak"
    )
    eli_backup = ELI_PATH.with_suffix(
        ELI_PATH.suffix
        + ".p1_06x13c_pre_patch.bak"
    )

    if main_backup.exists():
        raise RuntimeError(
            "Backup already exists; refusing to overwrite: "
            f"{main_backup}"
        )

    if eli_backup.exists():
        raise RuntimeError(
            "Backup already exists; refusing to overwrite: "
            f"{eli_backup}"
        )

    # Back up both files before either production write.
    main_backup.write_bytes(
        main_raw
    )
    eli_backup.write_bytes(
        eli_raw
    )

    MAIN_PATH.write_bytes(
        encoded_main
    )
    ELI_PATH.write_bytes(
        encoded_eli
    )

    actual_main_post = digest(
        MAIN_PATH
    )
    actual_eli_post = digest(
        ELI_PATH
    )

    if actual_main_post != expected_main_post:
        raise RuntimeError(
            "Post-write main.py SHA256 mismatch: "
            f"expected {expected_main_post}, got {actual_main_post}"
        )

    if actual_eli_post != expected_eli_post:
        raise RuntimeError(
            "Post-write eli_scraper.py SHA256 mismatch: "
            f"expected {expected_eli_post}, got {actual_eli_post}"
        )

    if digest(CONFIG_PATH) != EXPECTED_PRE_HASHES["config.py"]:
        raise RuntimeError(
            "config.py changed unexpectedly during patch."
        )

    print()
    print("3. RESULT")
    print(
        "main.py backup:",
        main_backup,
    )
    print(
        "eli_scraper.py backup:",
        eli_backup,
    )
    print(
        "main.py BEFORE:",
        actual_pre["main.py"],
    )
    print(
        "main.py AFTER: ",
        actual_main_post,
    )
    print(
        "modules/eli_scraper.py BEFORE:",
        actual_pre["modules/eli_scraper.py"],
    )
    print(
        "modules/eli_scraper.py AFTER: ",
        actual_eli_post,
    )
    print(
        "config.py unchanged: PASS"
    )
    print(
        "P1-06X13C PATCH: APPLIED"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
