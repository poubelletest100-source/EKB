from __future__ import annotations

"""
P1-07C1B — GUARDED PATCH: STAGE-4 CONTEXT IDENTITY = metadata.id

Applies one bounded production change to modules/chunking.py.

BEFORE
------
_build_stage3_legal_address_contexts() rejects duplicate:
    (source_celex, source_article)

AFTER
-----
The function requires and guards the authoritative Stage-3:
    metadata.id

This permits legitimate FORMEX Article_number collisions (AIFMD 069A) while
still rejecting actual duplicate Stage-3 object identities.

Safety
------
- frozen pre-patch production/evidence hashes;
- exact pre-patch source fragment required;
- one backup written before production replacement;
- only _build_stage3_legal_address_contexts() may change at AST-function level;
- all other top-level functions/classes/imports remain source-identical;
- post-patch compile + semantic smoke tests;
- no corpus write, no Stage 4 execution, no network.
"""

import ast
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "chunking.py"
BACKUP = ROOT / "modules" / "chunking.py.p1_07c1b_pre_patch.bak"

AIFMD_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
    / "worktree_documents"
    / "02011L0061-20260416"
    / "json"
    / "02011L0061-20260416.json"
)

EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "0cad94c76b90e2d09f93917fc304e4ae25c01e5c6ebb9a7e13c58712bf59c886",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "tests_manual/test_p1_07b3c_reconciled_semantic_stage3_green.py":
        "2d402b6acea2f0364c5e65e381c4c7ff008f378c41dba8d4778ee1a58e8f5492",
    "tests_manual/test_p1_07b3c/RECONCILED_STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
    "tests_manual/test_p1_07c1_real_stage4_isolated_integrity.py":
        "d23907c22491182ab59f098c2d1ba1e8d6d9a6c3006c96755e1828275f5f7cc3",
    "tests_manual/test_p1_07c1a_stage4_article_identity_clean_red.py":
        "0e71ce63bdcfaa1e04cb3cf7a7ab7ec69d026fadd5370f89fc28d9f3d9404b23",
}

OLD_FUNCTION = 'def _build_stage3_legal_address_contexts(\n    docs: List[Dict],\n    json_path: Path,\n) -> Tuple[\n    Dict[int, str],\n    Dict[str, Tuple[str, ...]],\n]:\n    """Reconstruct legal-address structure context from Stage3 metadata only.\n\n    ``source_path`` is stored by document index so duplicate Article numbers\n    across different acts cannot collide. ``active_paths`` is grouped by\n    source CELEX, keeping the reconstruction generic even if one input file\n    contains more than one act.\n    """\n    source_path_by_index: Dict[int, str] = {}\n    active_nodes_by_celex: Dict[\n        str,\n        Set[Tuple[Tuple[str, str], ...]],\n    ] = {}\n\n    seen_article_keys: Set[Tuple[str, str]] = set()\n\n    for index, doc in enumerate(docs):\n        if not isinstance(\n            doc,\n            dict,\n        ):\n            raise ValueError(\n                f"Stage3 document {index} is not a mapping."\n            )\n\n        if not _is_stage3_article_document(\n            doc\n        ):\n            continue\n\n        metadata = doc.get(\n            "metadata",\n            {},\n        )\n\n        if not isinstance(\n            metadata,\n            dict,\n        ):\n            raise ValueError(\n                f"Stage3 Article document {index} has invalid metadata."\n            )\n\n        source_celex = _source_celex_from_document(\n            doc,\n            json_path,\n        )\n\n        source_article = _source_article_from_document(\n            doc\n        )\n\n        if not source_celex:\n            raise ValueError(\n                f"Stage3 Article document {index} has no source CELEX."\n            )\n\n        if not source_article:\n            raise ValueError(\n                f"Stage3 Article document {index} has no Article identifier."\n            )\n\n        article_key = (\n            source_celex,\n            source_article,\n        )\n\n        if article_key in seen_article_keys:\n            raise ValueError(\n                "Duplicate Stage3 Article identity while building "\n                f"legal-address context: {article_key!r}"\n            )\n\n        seen_article_keys.add(\n            article_key\n        )\n\n        levels = []\n\n        for key, value in metadata.items():\n            match = _STAGE3_LEVEL_KEY_RE.fullmatch(\n                str(key).strip()\n            )\n\n            if match is None:\n                continue\n\n            levels.append(\n                (\n                    int(\n                        match.group(\n                            "level"\n                        )\n                    ),\n                    str(\n                        value\n                        or ""\n                    ),\n                )\n            )\n\n        levels.sort()\n\n        path_parts = []\n\n        for level, raw in levels:\n            parsed = _parse_stage3_structure_heading(\n                raw\n            )\n\n            if parsed is None:\n                raise ValueError(\n                    "Unable to parse Stage3 structure heading "\n                    f"for CELEX={source_celex!r}, "\n                    f"Article={source_article!r}, "\n                    f"level={level}, raw={raw!r}."\n                )\n\n            path_parts.append(\n                parsed\n            )\n\n        path = tuple(\n            path_parts\n        )\n\n        source_path_by_index[\n            index\n        ] = _stage3_structure_path_id(\n            path\n        )\n\n        active_nodes = active_nodes_by_celex.setdefault(\n            source_celex,\n            set(),\n        )\n\n        for path_index in range(\n            len(path)\n        ):\n            active_nodes.add(\n                tuple(\n                    path[\n                        : path_index + 1\n                    ]\n                )\n            )\n\n    active_paths_by_celex = {\n        source_celex:\n            tuple(\n                sorted(\n                    _stage3_structure_path_id(\n                        path\n                    )\n                    for path\n                    in active_nodes\n                )\n            )\n        for source_celex, active_nodes\n        in active_nodes_by_celex.items()\n    }\n\n    return (\n        source_path_by_index,\n        active_paths_by_celex,\n    )\n'
NEW_FUNCTION = 'def _build_stage3_legal_address_contexts(\n    docs: List[Dict],\n    json_path: Path,\n) -> Tuple[\n    Dict[int, str],\n    Dict[str, Tuple[str, ...]],\n]:\n    """Reconstruct legal-address structure context from Stage3 metadata only.\n\n    ``source_path`` is stored by document index, so legal Article-number\n    collisions do not conflate document-local structure context. Stage3\n    object identity is guarded by ``metadata.id``; ``active_paths`` remains\n    grouped by source CELEX, keeping reconstruction generic even if one input\n    file contains more than one act.\n    """\n    source_path_by_index: Dict[int, str] = {}\n    active_nodes_by_celex: Dict[\n        str,\n        Set[Tuple[Tuple[str, str], ...]],\n    ] = {}\n\n    seen_stage3_ids: Set[str] = set()\n\n    for index, doc in enumerate(docs):\n        if not isinstance(\n            doc,\n            dict,\n        ):\n            raise ValueError(\n                f"Stage3 document {index} is not a mapping."\n            )\n\n        if not _is_stage3_article_document(\n            doc\n        ):\n            continue\n\n        metadata = doc.get(\n            "metadata",\n            {},\n        )\n\n        if not isinstance(\n            metadata,\n            dict,\n        ):\n            raise ValueError(\n                f"Stage3 Article document {index} has invalid metadata."\n            )\n\n        stage3_id = str(\n            metadata.get(\n                "id",\n                "",\n            )\n            or ""\n        ).strip()\n\n        if not stage3_id:\n            raise ValueError(\n                f"Stage3 Article document {index} has no metadata.id."\n            )\n\n        if stage3_id in seen_stage3_ids:\n            raise ValueError(\n                "Duplicate Stage3 metadata.id while building "\n                f"legal-address context: {stage3_id!r}"\n            )\n\n        seen_stage3_ids.add(\n            stage3_id\n        )\n\n        source_celex = _source_celex_from_document(\n            doc,\n            json_path,\n        )\n\n        source_article = _source_article_from_document(\n            doc\n        )\n\n        if not source_celex:\n            raise ValueError(\n                f"Stage3 Article document {index} has no source CELEX."\n            )\n\n        if not source_article:\n            raise ValueError(\n                f"Stage3 Article document {index} has no Article identifier."\n            )\n\n        levels = []\n\n        for key, value in metadata.items():\n            match = _STAGE3_LEVEL_KEY_RE.fullmatch(\n                str(key).strip()\n            )\n\n            if match is None:\n                continue\n\n            levels.append(\n                (\n                    int(\n                        match.group(\n                            "level"\n                        )\n                    ),\n                    str(\n                        value\n                        or ""\n                    ),\n                )\n            )\n\n        levels.sort()\n\n        path_parts = []\n\n        for level, raw in levels:\n            parsed = _parse_stage3_structure_heading(\n                raw\n            )\n\n            if parsed is None:\n                raise ValueError(\n                    "Unable to parse Stage3 structure heading "\n                    f"for CELEX={source_celex!r}, "\n                    f"Article={source_article!r}, "\n                    f"level={level}, raw={raw!r}."\n                )\n\n            path_parts.append(\n                parsed\n            )\n\n        path = tuple(\n            path_parts\n        )\n\n        source_path_by_index[\n            index\n        ] = _stage3_structure_path_id(\n            path\n        )\n\n        active_nodes = active_nodes_by_celex.setdefault(\n            source_celex,\n            set(),\n        )\n\n        for path_index in range(\n            len(path)\n        ):\n            active_nodes.add(\n                tuple(\n                    path[\n                        : path_index + 1\n                    ]\n                )\n            )\n\n    active_paths_by_celex = {\n        source_celex:\n            tuple(\n                sorted(\n                    _stage3_structure_path_id(\n                        path\n                    )\n                    for path\n                    in active_nodes\n                )\n            )\n        for source_celex, active_nodes\n        in active_nodes_by_celex.items()\n    }\n\n    return (\n        source_path_by_index,\n        active_paths_by_celex,\n    )\n'


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def newline_style(raw: bytes) -> str:
    return "\r\n" if b"\r\n" in raw else "\n"


def top_level_nodes(source: str) -> dict[str, str]:
    tree = ast.parse(source)
    lines = source.splitlines()
    result = {}

    for node in tree.body:
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        ):
            if node.end_lineno is None:
                raise RuntimeError(
                    f"Missing end_lineno for {node.name}"
                )

            key = (
                f"{type(node).__name__}:"
                f"{node.name}"
            )

            result[key] = "\n".join(
                lines[
                    node.lineno - 1:
                    node.end_lineno
                ]
            )

    return result


def anonymous_top_level_dump(source: str) -> list[str]:
    tree = ast.parse(source)
    return [
        ast.dump(
            node,
            include_attributes=False,
        )
        for node in tree.body
        if not isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        )
    ]


def load_standard_module_from_path(
    path: Path,
    module_name: str,
):
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        module_name,
        path,
    )

    if (
        spec is None
        or spec.loader is None
    ):
        raise RuntimeError(
            f"Unable to load module from {path}"
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def collision_rows(
    docs: list[dict],
) -> list[dict]:
    rows = []

    for index, doc in enumerate(docs):
        if not isinstance(
            doc,
            dict,
        ):
            continue

        metadata = doc.get(
            "metadata",
            {},
        )

        if not isinstance(
            metadata,
            dict,
        ):
            continue

        if str(
            metadata.get(
                "content_type",
                "article",
            )
            or "article"
        ).strip().casefold() != "article":
            continue

        if (
            str(
                metadata.get(
                    "celex",
                    "",
                )
                or ""
            ).strip()
            == "32011L0061"
            and str(
                metadata.get(
                    "Article_number",
                    "",
                )
                or ""
            ).strip().upper()
            == "069A"
        ):
            rows.append(
                {
                    "index":
                        index,
                    "id":
                        str(
                            metadata.get(
                                "id",
                                "",
                            )
                            or ""
                        ),
                    "title":
                        str(
                            metadata.get(
                                "Article_Title",
                                "",
                            )
                            or ""
                        ),
                }
            )

    return rows


def validate_semantic_smoke(
    module,
) -> dict[str, Any]:
    docs = json.loads(
        AIFMD_JSON.read_text(
            encoding="utf-8"
        )
    )

    rows = collision_rows(
        docs
    )

    if len(rows) != 2:
        raise RuntimeError(
            f"Expected two AIFMD 069A rows; got {rows}"
        )

    source_paths, active_paths = (
        module._build_stage3_legal_address_contexts(
            docs,
            AIFMD_JSON,
        )
    )

    article_count = sum(
        1
        for doc in docs
        if isinstance(
            doc,
            dict,
        )
        and isinstance(
            doc.get(
                "metadata",
                {},
            ),
            dict,
        )
        and str(
            doc[
                "metadata"
            ].get(
                "content_type",
                "article",
            )
            or "article"
        ).strip().casefold()
        == "article"
    )

    if len(source_paths) != article_count:
        raise RuntimeError(
            "Context builder did not return one source path "
            "per Article document."
        )

    duplicate_docs = [
        (
            dict(doc)
            if isinstance(
                doc,
                dict,
            )
            else doc
        )
        for doc in docs
    ]

    second_index = rows[1]["index"]
    original_second = duplicate_docs[
        second_index
    ]

    duplicate_second = dict(
        original_second
    )
    duplicate_second_metadata = dict(
        original_second[
            "metadata"
        ]
    )
    duplicate_second_metadata[
        "id"
    ] = rows[0]["id"]
    duplicate_second[
        "metadata"
    ] = duplicate_second_metadata
    duplicate_docs[
        second_index
    ] = duplicate_second

    duplicate_rejected = False
    duplicate_message = ""

    try:
        module._build_stage3_legal_address_contexts(
            duplicate_docs,
            AIFMD_JSON,
        )
    except ValueError as exc:
        duplicate_message = str(exc)
        duplicate_rejected = (
            "Duplicate Stage3 metadata.id while building "
            "legal-address context:"
            in duplicate_message
        )

    if not duplicate_rejected:
        raise RuntimeError(
            "Duplicate metadata.id was not rejected "
            "by patched context builder."
        )

    missing_docs = [
        (
            dict(doc)
            if isinstance(
                doc,
                dict,
            )
            else doc
        )
        for doc in docs
    ]

    first_index = rows[0]["index"]
    original_first = missing_docs[
        first_index
    ]

    missing_first = dict(
        original_first
    )
    missing_metadata = dict(
        original_first[
            "metadata"
        ]
    )
    missing_metadata[
        "id"
    ] = ""
    missing_first[
        "metadata"
    ] = missing_metadata
    missing_docs[
        first_index
    ] = missing_first

    missing_rejected = False
    missing_message = ""

    try:
        module._build_stage3_legal_address_contexts(
            missing_docs,
            AIFMD_JSON,
        )
    except ValueError as exc:
        missing_message = str(exc)
        missing_rejected = (
            "has no metadata.id."
            in missing_message
        )

    if not missing_rejected:
        raise RuntimeError(
            "Missing metadata.id was not rejected "
            "by patched context builder."
        )

    return {
        "aifmd_069A_rows":
            rows,
        "real_aifmd_context_passes":
            True,
        "article_count":
            article_count,
        "source_path_count":
            len(source_paths),
        "active_celex_count":
            len(active_paths),
        "duplicate_metadata_id_rejected":
            duplicate_rejected,
        "duplicate_error":
            duplicate_message,
        "missing_metadata_id_rejected":
            missing_rejected,
        "missing_error":
            missing_message,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1B — GUARDED PATCH: "
        "STAGE-4 CONTEXT IDENTITY = metadata.id"
    )
    print("=" * 120)

    print()
    print("1. FROZEN PRE-PATCH HASH GATES")
    print("-" * 120)

    for relative, expected in (
        EXPECTED_HASHES.items()
    ):
        path = ROOT / relative
        actual = (
            digest(path)
            if path.is_file()
            else None
        )
        passed = (
            actual
            == expected
        )

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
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
            print(
                "P1-07C1B: ABORT — frozen pre-patch baseline changed."
            )
            return 2

    if BACKUP.exists():
        print(
            "P1-07C1B: ABORT — backup already exists; refusing overwrite:"
        )
        print(BACKUP)
        return 2

    raw = TARGET.read_bytes()
    style = newline_style(raw)

    source = normalize_newlines(
        raw.decode(
            "utf-8"
        )
    )
    old_normalized = normalize_newlines(
        OLD_FUNCTION
    )
    new_normalized = normalize_newlines(
        NEW_FUNCTION
    )

    print()
    print("2. PRE-PATCH SOURCE SHAPE GATES")
    print("-" * 120)

    old_count = source.count(
        old_normalized
    )
    new_count = source.count(
        new_normalized
    )

    print(
        "exact old function occurrences:",
        old_count,
    )
    print(
        "exact new function occurrences:",
        new_count,
    )

    if (
        old_count != 1
        or new_count != 0
    ):
        print(
            "P1-07C1B: ABORT — exact pre-patch function shape not found once."
        )
        return 2

    before_nodes = top_level_nodes(
        source
    )
    before_anon = anonymous_top_level_dump(
        source
    )

    target_key = (
        "FunctionDef:"
        "_build_stage3_legal_address_contexts"
    )

    if target_key not in before_nodes:
        print(
            "P1-07C1B: ABORT — target function AST node missing."
        )
        return 2

    print(
        "target function AST located:",
        True,
    )

    print()
    print("3. BUILD / VALIDATE PATCH IN MEMORY")
    print("-" * 120)

    patched = source.replace(
        old_normalized,
        new_normalized,
        1,
    )

    compile(
        patched,
        str(TARGET),
        "exec",
    )

    after_nodes = top_level_nodes(
        patched
    )
    after_anon = anonymous_top_level_dump(
        patched
    )

    if set(
        before_nodes
    ) != set(
        after_nodes
    ):
        print(
            "P1-07C1B: ABORT — top-level named AST node set changed."
        )
        return 2

    changed_named_nodes = sorted(
        key
        for key in before_nodes
        if before_nodes[
            key
        ] != after_nodes[
            key
        ]
    )

    anonymous_unchanged = (
        before_anon
        == after_anon
    )

    print(
        "changed named AST nodes:",
        changed_named_nodes,
    )
    print(
        "anonymous top-level sequence unchanged:",
        anonymous_unchanged,
    )

    if changed_named_nodes != [
        target_key
    ]:
        print(
            "P1-07C1B: ABORT — patch changes more than target function."
        )
        return 2

    if not anonymous_unchanged:
        print(
            "P1-07C1B: ABORT — imports/constants/top-level AST changed."
        )
        return 2

    target_after = after_nodes[
        target_key
    ]

    required_signals = {
        "seen_stage3_ids":
            "seen_stage3_ids" in target_after,
        "metadata_id_read":
            '"id"' in target_after
            and "stage3_id" in target_after,
        "missing_id_guard":
            "has no metadata.id." in target_after,
        "duplicate_id_guard":
            "Duplicate Stage3 metadata.id while building"
            in target_after,
        "old_seen_article_keys_absent":
            "seen_article_keys"
            not in target_after,
        "old_article_key_absent":
            "article_key = ("
            not in target_after,
    }

    print(
        "post-patch target signals:",
        required_signals,
    )

    if not all(
        required_signals.values()
    ):
        print(
            "P1-07C1B: ABORT — target semantic signals incomplete."
        )
        return 2

    print()
    print("4. BACKUP + ATOMIC PRODUCTION WRITE")
    print("-" * 120)

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    backup_hash = digest(
        BACKUP
    )

    if backup_hash != EXPECTED_HASHES[
        "modules/chunking.py"
    ]:
        print(
            "P1-07C1B: ABORT — backup hash mismatch."
        )
        return 2

    patched_bytes = patched.replace(
        "\n",
        style,
    ).encode(
        "utf-8"
    )

    tmp = TARGET.with_suffix(
        TARGET.suffix
        + ".p1_07c1b.tmp"
    )

    if tmp.exists():
        print(
            "P1-07C1B: ABORT — temporary patch file already exists:",
            tmp,
        )
        return 2

    tmp.write_bytes(
        patched_bytes
    )

    compile(
        normalize_newlines(
            tmp.read_text(
                encoding="utf-8"
            )
        ),
        str(TARGET),
        "exec",
    )

    tmp.replace(
        TARGET
    )

    new_hash = digest(
        TARGET
    )

    print(
        "backup:",
        BACKUP.relative_to(
            ROOT
        ),
    )
    print(
        "backup SHA256:",
        backup_hash,
    )
    print(
        "production SHA256 after patch:",
        new_hash,
    )

    if new_hash == EXPECTED_HASHES[
        "modules/chunking.py"
    ]:
        print(
            "P1-07C1B: ABORT — production hash did not change."
        )
        return 2

    print()
    print("5. POST-WRITE ISOLATION / SEMANTIC SMOKE")
    print("-" * 120)

    production_source = normalize_newlines(
        TARGET.read_text(
            encoding="utf-8"
        )
    )
    post_nodes = top_level_nodes(
        production_source
    )
    post_anon = anonymous_top_level_dump(
        production_source
    )

    changed_post = sorted(
        key
        for key in before_nodes
        if before_nodes[
            key
        ] != post_nodes[
            key
        ]
    )

    isolation_green = (
        changed_post
        == [
            target_key
        ]
        and before_anon
        == post_anon
    )

    print(
        "changed production named AST nodes:",
        changed_post,
    )
    print(
        "production anonymous top-level unchanged:",
        before_anon
        == post_anon,
    )
    print(
        "patch isolation GREEN:",
        isolation_green,
    )

    if not isolation_green:
        print(
            "P1-07C1B: ABORT — post-write isolation gate failed."
        )
        return 2

    patched_module = load_standard_module_from_path(
        TARGET,
        "modules.chunking_p1_07c1b_smoke",
    )

    smoke = validate_semantic_smoke(
        patched_module
    )

    print(
        "semantic smoke:",
        smoke,
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    print(
        "Pre-patch chunking SHA256:",
        EXPECTED_HASHES[
            "modules/chunking.py"
        ],
    )
    print(
        "Backup SHA256:",
        backup_hash,
    )
    print(
        "Post-patch chunking SHA256:",
        new_hash,
    )
    print(
        "Production code modified:",
        True,
    )
    print(
        "Modified production function only:",
        "_build_stage3_legal_address_contexts",
    )
    print(
        "Production corpus modified:",
        False,
    )
    print(
        "B2 worktree modified:",
        False,
    )
    print(
        "Failed C1 worktree modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    print(
        "P1-07C1B: PATCH APPLIED / GUARDED GREEN — "
        "_build_stage3_legal_address_contexts now guards Stage3 "
        "Article identity with metadata.id, permits the legitimate "
        "AIFMD 069A Article-number collision, and still rejects "
        "missing/duplicate metadata.id values. A distinct post-patch "
        "behavioral GREEN harness is still required before full Stage 4."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
