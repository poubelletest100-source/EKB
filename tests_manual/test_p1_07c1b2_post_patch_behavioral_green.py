from __future__ import annotations

"""
P1-07C1B2 — READ-ONLY POST-PATCH BEHAVIORAL GREEN

Purpose
-------
C1B successfully wrote the bounded production patch to modules/chunking.py
but its final semantic smoke loader failed because the patch harness loaded
chunking.py dynamically without first adding the project root to sys.path;
chunking.py then could not resolve its normal absolute ``import config``.

This harness performs NO production write. It validates the already-applied
patch in its real project import environment.

Hard gates
----------
- current production chunking.py has the exact post-C1B SHA256;
- C1B backup has the exact pre-patch SHA256;
- only _build_stage3_legal_address_contexts changed vs backup;
- imports/constants/other top-level functions/classes unchanged;
- normal ``from modules import chunking`` succeeds from project root;
- real AIFMD with both legitimate 069A objects now passes;
- exact duplicate metadata.id is still rejected;
- missing metadata.id is still rejected;
- all 256 reconciled Stage-3 JSON files can build legal-address contexts;
- all 4,580 Stage-3 Article objects receive a context entry;
- B3C-sealed Stage-3 JSON inputs remain byte-identical;
- failed C1 forensic worktree remains present with its six partial outputs.

No Stage 4 output is written.
"""

from collections import Counter
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking


CURRENT = ROOT / "modules" / "chunking.py"
BACKUP = ROOT / "modules" / "chunking.py.p1_07c1b_pre_patch.bak"

B3C_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3c"
    / "reconciled_stage3_semantic_green.json"
)

STAGE3_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3c"
    / "RECONCILED_STAGE3_JSON_SHA256SUMS.txt"
)

B2_WORKTREE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
    / "worktree_documents"
)

AIFMD_JSON = (
    B2_WORKTREE
    / "02011L0061-20260416"
    / "json"
    / "02011L0061-20260416.json"
)

FAILED_C1_WORKTREE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1"
    / "stage4_worktree"
)

FAILED_C1_LOG = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1"
    / "stage4_chunking.log"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "post_patch_behavioral_green.json"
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
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/chunking.py":
        "4924ad3e0d888256af3072d1984ac4bf4c76bfb078822cb6c3db902aeabc795f",
    "modules/chunking.py.p1_07c1b_pre_patch.bak":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "tests_manual/test_p1_07b3c_reconciled_semantic_stage3_green.py":
        "2d402b6acea2f0364c5e65e381c4c7ff008f378c41dba8d4778ee1a58e8f5492",
    "tests_manual/test_p1_07b3c/RECONCILED_STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
    "tests_manual/test_p1_07c1_real_stage4_isolated_integrity.py":
        "d23907c22491182ab59f098c2d1ba1e8d6d9a6c3006c96755e1828275f5f7cc3",
    "tests_manual/test_p1_07c1a_stage4_article_identity_clean_red.py":
        "0e71ce63bdcfaa1e04cb3cf7a7ab7ec69d026fadd5370f89fc28d9f3d9404b23",
    "tests_manual/apply_p1_07c1b_stage4_metadata_id_identity_patch.py":
        "946631c7cf2c79b8547307856812a5f44e9ed687d52aee5cf7d32c66dbdf6aff",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_STAGE3_OBJECTS = 5174
EXPECTED_ARTICLES = 4580
EXPECTED_EMPTY_PREAMBLES = 56
EXPECTED_FAILED_C1_PARTIAL_CHUNKS = 6

TARGET_FUNCTION = (
    "FunctionDef:"
    "_build_stage3_legal_address_contexts"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def normalize_newlines(text: str) -> str:
    return text.replace(
        "\r\n",
        "\n",
    ).replace(
        "\r",
        "\n",
    )


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def top_level_nodes(
    source: str,
) -> dict[str, str]:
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
                    f"Missing end_lineno: {node}"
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


def anonymous_top_level_dump(
    source: str,
) -> list[str]:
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


def parse_stage3_sums() -> dict[str, str]:
    result = {}

    for line_number, line in enumerate(
        STAGE3_SUMS.read_text(
            encoding="utf-8"
        ).splitlines(),
        start=1,
    ):
        if not line.strip():
            continue

        if "  " not in line:
            raise RuntimeError(
                f"Invalid Stage3 SHA256SUMS line {line_number}"
            )

        hash_value, relative = line.split(
            "  ",
            1,
        )

        relative = (
            relative.strip()
            .replace(
                "\\",
                "/",
            )
        )

        if relative in result:
            raise RuntimeError(
                f"Duplicate Stage3 checksum path: {relative}"
            )

        result[relative] = (
            hash_value.strip().lower()
        )

    return result


def verify_stage3_inputs(
    expected: dict[str, str],
) -> dict[str, Any]:
    missing = []
    mismatches = []

    for relative, expected_hash in (
        expected.items()
    ):
        path = (
            B2_WORKTREE
            / Path(relative)
        )

        if not path.is_file():
            missing.append(
                relative
            )
            continue

        if digest(path) != expected_hash:
            mismatches.append(
                relative
            )

    return {
        "expected_count":
            len(expected),
        "missing":
            sorted(missing),
        "mismatches":
            sorted(mismatches),
        "green":
            (
                len(expected)
                == EXPECTED_DOCUMENTS
                and missing == []
                and mismatches == []
            ),
    }


def b3c_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not B3C_EVIDENCE.is_file():
        return (
            False,
            {
                "reason":
                    "B3C evidence missing",
            },
        )

    payload = load_json(
        B3C_EVIDENCE
    )

    checks = (
        payload.get(
            "checks"
        )
        or {}
    )

    gate = (
        payload.get("phase")
        == "P1-07B3C"
        and payload.get("status")
        == "GREEN"
        and payload.get(
            "document_count"
        )
        == EXPECTED_DOCUMENTS
        and payload.get(
            "total_objects"
        )
        == EXPECTED_STAGE3_OBJECTS
        and payload.get(
            "empty_preamble_count"
        )
        == EXPECTED_EMPTY_PREAMBLES
        and payload.get(
            "duplicate_metadata_id_count"
        )
        == 0
        and bool(checks)
        and all(
            value is True
            for value in checks.values()
        )
        and payload.get("failures")
        == []
    )

    return (
        gate,
        {
            "status":
                payload.get("status"),
            "document_count":
                payload.get(
                    "document_count"
                ),
            "total_objects":
                payload.get(
                    "total_objects"
                ),
            "empty_preamble_count":
                payload.get(
                    "empty_preamble_count"
                ),
        },
    )


def collision_rows(
    docs: list[dict],
) -> list[dict[str, Any]]:
    rows = []

    for index, doc in enumerate(
        docs
    ):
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
                    "metadata_id":
                        str(
                            metadata.get(
                                "id",
                                "",
                            )
                            or ""
                        ),
                    "Article_Title":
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


def validate_aifmd_behavior() -> dict[str, Any]:
    docs = load_json(
        AIFMD_JSON
    )

    if not isinstance(
        docs,
        list,
    ):
        raise RuntimeError(
            "AIFMD Stage3 JSON is not a list."
        )

    rows = collision_rows(
        docs
    )

    if (
        len(rows) != 2
        or len(
            {
                row[
                    "metadata_id"
                ]
                for row in rows
            }
        )
        != 2
    ):
        raise RuntimeError(
            f"AIFMD collision profile changed: {rows}"
        )

    source_paths, active_paths = (
        chunking._build_stage3_legal_address_contexts(
            docs,
            AIFMD_JSON,
        )
    )

    article_count = sum(
        1
        for doc in docs
        if (
            isinstance(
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
    )

    if len(source_paths) != article_count:
        raise RuntimeError(
            "AIFMD context count does not equal Article count."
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

    duplicate_index = rows[1][
        "index"
    ]

    duplicate_doc = dict(
        duplicate_docs[
            duplicate_index
        ]
    )

    duplicate_metadata = dict(
        duplicate_doc[
            "metadata"
        ]
    )

    duplicate_metadata[
        "id"
    ] = rows[0][
        "metadata_id"
    ]

    duplicate_doc[
        "metadata"
    ] = duplicate_metadata

    duplicate_docs[
        duplicate_index
    ] = duplicate_doc

    duplicate_rejected = False
    duplicate_error = ""

    try:
        chunking._build_stage3_legal_address_contexts(
            duplicate_docs,
            AIFMD_JSON,
        )
    except ValueError as exc:
        duplicate_error = str(exc)
        duplicate_rejected = (
            "Duplicate Stage3 metadata.id while building "
            "legal-address context:"
            in duplicate_error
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

    missing_index = rows[0][
        "index"
    ]

    missing_doc = dict(
        missing_docs[
            missing_index
        ]
    )

    missing_metadata = dict(
        missing_doc[
            "metadata"
        ]
    )

    missing_metadata[
        "id"
    ] = ""

    missing_doc[
        "metadata"
    ] = missing_metadata

    missing_docs[
        missing_index
    ] = missing_doc

    missing_rejected = False
    missing_error = ""

    try:
        chunking._build_stage3_legal_address_contexts(
            missing_docs,
            AIFMD_JSON,
        )
    except ValueError as exc:
        missing_error = str(exc)
        missing_rejected = (
            "has no metadata.id."
            in missing_error
        )

    return {
        "collision_rows":
            rows,
        "article_count":
            article_count,
        "source_path_count":
            len(source_paths),
        "active_celex_count":
            len(active_paths),
        "real_aifmd_both_069A_pass":
            True,
        "duplicate_metadata_id_rejected":
            duplicate_rejected,
        "duplicate_error":
            duplicate_error,
        "missing_metadata_id_rejected":
            missing_rejected,
        "missing_error":
            missing_error,
        "green":
            (
                duplicate_rejected
                and missing_rejected
                and len(source_paths)
                == article_count
            ),
    }


def validate_all_256_contexts(
    expected: dict[str, str],
) -> dict[str, Any]:
    document_count = 0
    object_count = 0
    article_count = 0
    context_count = 0
    active_celex_counts = Counter()
    failures = []

    for relative in sorted(expected):
        path = (
            B2_WORKTREE
            / Path(relative)
        )

        payload = load_json(
            path
        )

        if not isinstance(
            payload,
            list,
        ):
            failures.append(
                {
                    "path":
                        relative,
                    "error":
                        "top-level JSON is not a list",
                }
            )
            continue

        document_count += 1
        object_count += len(payload)

        local_article_count = 0

        for doc in payload:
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
            ).strip().casefold() == "article":
                local_article_count += 1

        article_count += (
            local_article_count
        )

        try:
            source_paths, active_paths = (
                chunking._build_stage3_legal_address_contexts(
                    payload,
                    path,
                )
            )
        except Exception as exc:
            failures.append(
                {
                    "path":
                        relative,
                    "error":
                        (
                            f"{type(exc).__name__}: "
                            f"{exc}"
                        ),
                }
            )
            continue

        context_count += len(
            source_paths
        )

        if len(source_paths) != (
            local_article_count
        ):
            failures.append(
                {
                    "path":
                        relative,
                    "error":
                        (
                            "source_path_count "
                            f"{len(source_paths)} != "
                            f"article_count "
                            f"{local_article_count}"
                        ),
                }
            )

        active_celex_counts[
            len(active_paths)
        ] += 1

    return {
        "document_count":
            document_count,
        "object_count":
            object_count,
        "article_count":
            article_count,
        "context_count":
            context_count,
        "active_celex_count_distribution":
            dict(
                sorted(
                    active_celex_counts.items()
                )
            ),
        "failure_count":
            len(failures),
        "failures":
            failures,
        "green":
            (
                document_count
                == EXPECTED_DOCUMENTS
                and object_count
                == EXPECTED_STAGE3_OBJECTS
                and article_count
                == EXPECTED_ARTICLES
                and context_count
                == EXPECTED_ARTICLES
                and failures == []
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1B2 — READ-ONLY POST-PATCH BEHAVIORAL GREEN"
    )
    print("=" * 120)

    print()
    print("1. FROZEN POST-PATCH HASH GATES")
    print("-" * 120)

    hashes_green = True

    for relative, expected in (
        EXPECTED_HASHES.items()
    ):
        path = (
            ROOT
            / relative
        )

        actual = (
            digest(path)
            if path.is_file()
            else None
        )

        passed = (
            actual
            == expected
        )

        hashes_green = (
            hashes_green
            and passed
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

    if not hashes_green:
        print(
            "P1-07C1B2: ABORT — frozen post-patch baseline changed."
        )
        return 2

    print()
    print("2. BACKUP -> CURRENT PATCH ISOLATION")
    print("-" * 120)

    old_source = normalize_newlines(
        BACKUP.read_text(
            encoding="utf-8"
        )
    )

    new_source = normalize_newlines(
        CURRENT.read_text(
            encoding="utf-8"
        )
    )

    compile(
        new_source,
        str(CURRENT),
        "exec",
    )

    old_nodes = top_level_nodes(
        old_source
    )

    new_nodes = top_level_nodes(
        new_source
    )

    old_anon = anonymous_top_level_dump(
        old_source
    )

    new_anon = anonymous_top_level_dump(
        new_source
    )

    changed_named_nodes = sorted(
        key
        for key in old_nodes
        if (
            key in new_nodes
            and old_nodes[
                key
            ]
            != new_nodes[
                key
            ]
        )
    )

    node_sets_equal = (
        set(old_nodes)
        == set(new_nodes)
    )

    anonymous_unchanged = (
        old_anon
        == new_anon
    )

    target_source = new_nodes.get(
        TARGET_FUNCTION,
        "",
    )

    target_signals = {
        "seen_stage3_ids":
            "seen_stage3_ids"
            in target_source,
        "metadata_id_guard":
            "has no metadata.id."
            in target_source,
        "duplicate_metadata_id_guard":
            (
                "Duplicate Stage3 metadata.id "
                "while building"
                in target_source
            ),
        "old_seen_article_keys_absent":
            "seen_article_keys"
            not in target_source,
        "old_article_key_absent":
            "article_key = ("
            not in target_source,
    }

    isolation_green = (
        node_sets_equal
        and changed_named_nodes
        == [
            TARGET_FUNCTION
        ]
        and anonymous_unchanged
        and all(
            target_signals.values()
        )
    )

    print(
        "top-level named node sets equal:",
        node_sets_equal,
    )
    print(
        "changed named AST nodes:",
        changed_named_nodes,
    )
    print(
        "anonymous top-level unchanged:",
        anonymous_unchanged,
    )
    print(
        "target signals:",
        target_signals,
    )
    print(
        "patch isolation GREEN:",
        isolation_green,
    )

    if not isolation_green:
        print(
            "P1-07C1B2: ABORT — patch isolation differs from C1B contract."
        )
        return 2

    print()
    print("3. B3C / STAGE-3 INPUT IMMUTABILITY")
    print("-" * 120)

    b3c_green, b3c_summary = (
        b3c_gate()
    )

    expected_inputs = (
        parse_stage3_sums()
    )

    stage3_input_green = (
        verify_stage3_inputs(
            expected_inputs
        )
    )

    print(
        "B3C semantic GREEN:",
        b3c_green,
    )
    print(
        "B3C summary:",
        b3c_summary,
    )
    print(
        "Stage3 checksum entries:",
        len(expected_inputs),
    )
    print(
        "B2 Stage3 JSON immutable:",
        stage3_input_green[
            "green"
        ],
    )
    print(
        "missing Stage3 JSON:",
        stage3_input_green[
            "missing"
        ],
    )
    print(
        "Stage3 hash mismatches:",
        stage3_input_green[
            "mismatches"
        ],
    )

    if not (
        b3c_green
        and stage3_input_green[
            "green"
        ]
    ):
        print(
            "P1-07C1B2: ABORT — Stage3 baseline changed."
        )
        return 2

    print()
    print("4. REAL AIFMD POST-PATCH BEHAVIOR")
    print("-" * 120)

    aifmd = (
        validate_aifmd_behavior()
    )

    print(
        "collision rows:",
        aifmd[
            "collision_rows"
        ],
    )
    print(
        "real AIFMD both 069A pass:",
        aifmd[
            "real_aifmd_both_069A_pass"
        ],
    )
    print(
        "Article count:",
        aifmd[
            "article_count"
        ],
    )
    print(
        "source path count:",
        aifmd[
            "source_path_count"
        ],
    )
    print(
        "duplicate metadata.id rejected:",
        aifmd[
            "duplicate_metadata_id_rejected"
        ],
    )
    print(
        "duplicate error:",
        aifmd[
            "duplicate_error"
        ],
    )
    print(
        "missing metadata.id rejected:",
        aifmd[
            "missing_metadata_id_rejected"
        ],
    )
    print(
        "missing error:",
        aifmd[
            "missing_error"
        ],
    )
    print(
        "AIFMD semantic smoke GREEN:",
        aifmd[
            "green"
        ],
    )

    print()
    print("5. ALL-256 CONTEXT-BUILDER POST-PATCH AUDIT")
    print("-" * 120)

    full = (
        validate_all_256_contexts(
            expected_inputs
        )
    )

    print(
        "documents audited:",
        full[
            "document_count"
        ],
    )
    print(
        "Stage3 objects:",
        full[
            "object_count"
        ],
    )
    print(
        "Article objects:",
        full[
            "article_count"
        ],
    )
    print(
        "context entries:",
        full[
            "context_count"
        ],
    )
    print(
        "active CELEX count distribution:",
        full[
            "active_celex_count_distribution"
        ],
    )
    print(
        "context-builder failures:",
        full[
            "failure_count"
        ],
    )
    print(
        "failure details:",
        full[
            "failures"
        ],
    )
    print(
        "all-256 context builder GREEN:",
        full[
            "green"
        ],
    )

    print()
    print("6. FAILED-C1 FORENSIC STATE")
    print("-" * 120)

    partial_chunk_files = (
        sorted(
            [
                path
                for path in (
                    FAILED_C1_WORKTREE.glob(
                        "*/json/*_chunked.json"
                    )
                    if FAILED_C1_WORKTREE.is_dir()
                    else []
                )
                if path.is_file()
            ]
        )
    )

    forensic_green = (
        FAILED_C1_WORKTREE.is_dir()
        and len(
            partial_chunk_files
        )
        == EXPECTED_FAILED_C1_PARTIAL_CHUNKS
        and FAILED_C1_LOG.is_file()
    )

    print(
        "failed C1 worktree exists:",
        FAILED_C1_WORKTREE.is_dir(),
    )
    print(
        "partial chunk files preserved:",
        len(
            partial_chunk_files
        ),
    )
    print(
        "failed C1 log exists:",
        FAILED_C1_LOG.is_file(),
    )
    print(
        "forensic state preserved:",
        forensic_green,
    )

    print()
    print("7. RESULT")
    print("-" * 120)

    checks = {
        "frozen_post_patch_hashes_green":
            hashes_green,
        "patch_isolation_green":
            isolation_green,
        "b3c_semantic_stage3_green":
            b3c_green,
        "stage3_inputs_256_sha256_exact":
            stage3_input_green[
                "green"
            ],
        "aifmd_both_legitimate_069A_articles_pass":
            aifmd[
                "real_aifmd_both_069A_pass"
            ],
        "duplicate_metadata_id_still_rejected":
            aifmd[
                "duplicate_metadata_id_rejected"
            ],
        "missing_metadata_id_still_rejected":
            aifmd[
                "missing_metadata_id_rejected"
            ],
        "all_256_stage3_json_contexts_build":
            full[
                "green"
            ],
        "all_4580_articles_have_context_entry":
            (
                full[
                    "article_count"
                ]
                == EXPECTED_ARTICLES
                and full[
                    "context_count"
                ]
                == EXPECTED_ARTICLES
            ),
        "failed_c1_forensic_state_preserved":
            forensic_green,
        "post_patch_behavioral_green":
            (
                isolation_green
                and b3c_green
                and stage3_input_green[
                    "green"
                ]
                and aifmd[
                    "green"
                ]
                and full[
                    "green"
                ]
                and forensic_green
            ),
    }

    failures = [
        name
        for name, passed in (
            checks.items()
        )
        if not passed
    ]

    for name, passed in (
        checks.items()
    ):
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            "P1-07C1B2",
        "status":
            (
                "GREEN"
                if not failures
                else "RED"
            ),
        "checks":
            checks,
        "failures":
            failures,
        "production_chunking_sha256":
            digest(CURRENT),
        "backup_chunking_sha256":
            digest(BACKUP),
        "changed_named_ast_nodes":
            changed_named_nodes,
        "target_signals":
            target_signals,
        "aifmd_post_patch_behavior":
            aifmd,
        "all_256_context_builder_audit":
            full,
        "failed_c1_forensic_state": {
            "worktree_exists":
                FAILED_C1_WORKTREE.is_dir(),
            "partial_chunk_file_count":
                len(
                    partial_chunk_files
                ),
            "log_exists":
                FAILED_C1_LOG.is_file(),
        },
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "b2_worktree_modified":
            False,
        "failed_c1_worktree_modified":
            False,
        "external_network_used":
            False,
        "stage4_invoked":
            False,
    }

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(
            ROOT
        ),
    )
    print(
        "Production code modified by B2:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    if failures:
        print(
            "P1-07C1B2: RED — post-patch behavior is not fully certified; "
            "do not re-run full Stage 4."
        )
        return 1

    print(
        "P1-07C1B2: GREEN / POST-PATCH BEHAVIOR CERTIFIED — "
        "the C1B production patch is isolated to "
        "_build_stage3_legal_address_contexts, the legitimate AIFMD "
        "069A collision now passes, missing/duplicate metadata.id remains "
        "rejected, and legal-address contexts build for all 4,580 Article "
        "objects across all 256 sealed Stage-3 JSON files."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
