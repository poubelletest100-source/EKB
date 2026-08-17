from __future__ import annotations

"""
P1-07C1A — CLEAN RED: STAGE-4 CONTEXT MUST USE STAGE-3 OBJECT IDENTITY

Purpose
-------
Freeze the real Stage-4 failure exposed by P1-07C1 without modifying
production code.

The current _build_stage3_legal_address_contexts() rejects two distinct
Stage-3 Article objects when they share (source_celex, Article_number).
B3C has already proven that this assumption is false for the real AIFMD
corpus: Article 69a and Article 69-a are distinct legal Articles but both
carry raw FORMEX identifier / Stage-3 Article_number "069A".

Target product contract
-----------------------
- Stage-3 object identity is metadata.id.
- Distinct Article objects with distinct metadata.id MUST NOT be rejected
  merely because (source_celex, Article_number) collides.
- The context builder SHOULD retain a duplicate guard, but that guard must
  be based on the authoritative Stage-3 object identity, not Article_number.
- Exact duplicate metadata.id values must remain invalid.

This harness is read-only.
"""

from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking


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
}

B3C_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3c"
    / "reconciled_stage3_semantic_green.json"
)

AIFMD_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
    / "worktree_documents"
    / "02011L0061-20260416"
    / "json"
    / "02011L0061-20260416.json"
)

C1_WORKTREE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1"
    / "stage4_worktree"
)

C1_LOG = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1"
    / "stage4_chunking.log"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "stage4_article_identity_clean_red.json"
)

EXPECTED_DOCUMENT = "02011L0061-20260416"
EXPECTED_CELEX = "32011L0061"
EXPECTED_ARTICLE = "069A"
EXPECTED_TITLES = {
    "Article 69a : Assessment of the passport regime",
    "Article 69-a : Other review",
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def metadata(obj: dict) -> dict:
    value = obj.get(
        "metadata",
        {},
    )
    return (
        value
        if isinstance(
            value,
            dict,
        )
        else {}
    )


def is_article(obj: dict) -> bool:
    md = metadata(
        obj
    )
    return str(
        md.get(
            "content_type",
            "article",
        )
        or "article"
    ).strip().casefold() == "article"


def find_collision_rows(
    docs: list[dict],
) -> list[dict[str, Any]]:
    rows = []

    for index, obj in enumerate(
        docs
    ):
        if not isinstance(
            obj,
            dict,
        ):
            continue

        if not is_article(
            obj
        ):
            continue

        md = metadata(
            obj
        )

        celex = str(
            md.get(
                "celex",
                "",
            )
            or ""
        ).strip()

        article = str(
            md.get(
                "Article_number",
                "",
            )
            or ""
        ).strip().upper()

        if (
            celex == EXPECTED_CELEX
            and article == EXPECTED_ARTICLE
        ):
            rows.append(
                {
                    "index":
                        index,
                    "metadata_id":
                        str(
                            md.get(
                                "id",
                                "",
                            )
                            or ""
                        ),
                    "celex":
                        celex,
                    "Article_number":
                        article,
                    "Article_Title":
                        str(
                            md.get(
                                "Article_Title",
                                "",
                            )
                            or ""
                        ),
                    "text_sha256":
                        sha256(
                            str(
                                obj.get(
                                    "text",
                                    "",
                                )
                                or ""
                            ).encode(
                                "utf-8"
                            )
                        ).hexdigest(),
                }
            )

    return rows


def call_context_builder(
    docs: list[dict],
) -> dict[str, Any]:
    try:
        source_paths, active_paths = (
            chunking._build_stage3_legal_address_contexts(
                docs,
                AIFMD_JSON,
            )
        )
    except Exception as exc:
        return {
            "ok":
                False,
            "exception_type":
                type(exc).__name__,
            "exception":
                str(
                    exc
                ),
        }

    return {
        "ok":
            True,
        "source_path_count":
            len(
                source_paths
            ),
        "active_celex_count":
            len(
                active_paths
            ),
        "aifmd_active_path_count":
            len(
                active_paths.get(
                    EXPECTED_CELEX,
                    (),
                )
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1A — CLEAN RED: STAGE-4 CONTEXT MUST USE STAGE-3 OBJECT IDENTITY"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / B3C GATES")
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
            digest(
                path
            )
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

    b3c = (
        load_json(
            B3C_EVIDENCE
        )
        if B3C_EVIDENCE.is_file()
        else {}
    )

    b3c_gate = (
        b3c.get("phase")
        == "P1-07B3C"
        and b3c.get("status")
        == "GREEN"
        and b3c.get(
            "document_count"
        )
        == 256
        and b3c.get(
            "total_objects"
        )
        == 5174
        and b3c.get(
            "duplicate_metadata_id_count"
        )
        == 0
        and all(
            value is True
            for value in (
                b3c.get(
                    "checks",
                    {}
                ).values()
            )
        )
    )

    print(
        "B3C semantic GREEN gate:",
        b3c_gate,
    )

    if not (
        hashes_green
        and b3c_gate
    ):
        print(
            "P1-07C1A: ABORT — frozen baseline not established."
        )
        return 2

    print()
    print("2. REAL AIFMD COLLISION ORACLE")
    print("-" * 120)

    docs = load_json(
        AIFMD_JSON
    )

    if not isinstance(
        docs,
        list,
    ):
        print(
            "P1-07C1A: ABORT — AIFMD Stage3 JSON is not a list."
        )
        return 2

    rows = find_collision_rows(
        docs
    )

    exact_collision = (
        len(
            rows
        )
        == 2
        and len(
            {
                row[
                    "metadata_id"
                ]
                for row in rows
            }
        )
        == 2
        and {
            row[
                "Article_Title"
            ]
            for row in rows
        }
        == EXPECTED_TITLES
        and len(
            {
                row[
                    "text_sha256"
                ]
                for row in rows
            }
        )
        == 2
    )

    print(
        "AIFMD Stage3 objects:",
        len(
            docs
        ),
    )
    print(
        "collision rows:",
        rows,
    )
    print(
        "same (CELEX, Article_number), distinct metadata.id/title/text:",
        exact_collision,
    )

    if not exact_collision:
        print(
            "P1-07C1A: ABORT — proven B3C collision profile changed."
        )
        return 2

    print()
    print("3. CURRENT PRODUCT GUARD ANATOMY")
    print("-" * 120)

    function_source = inspect.getsource(
        chunking._build_stage3_legal_address_contexts
    )

    source_signals = {
        "seen_article_keys_declared":
            (
                "seen_article_keys"
                in function_source
            ),
        "article_key_uses_source_celex":
            (
                "source_celex"
                in function_source
                and "source_article"
                in function_source
            ),
        "duplicate_identity_error_present":
            (
                "Duplicate Stage3 Article identity"
                in function_source
            ),
        "source_path_is_index_keyed":
            (
                "source_path_by_index"
                in function_source
            ),
    }

    print(
        "source signals:",
        source_signals,
    )

    print()
    print("4. REAL CONTEXT-BUILDER DIFFERENTIAL")
    print("-" * 120)

    both_result = call_context_builder(
        docs
    )

    first_index = rows[
        0
    ][
        "index"
    ]
    second_index = rows[
        1
    ][
        "index"
    ]

    without_first = [
        obj
        for index, obj in enumerate(
            docs
        )
        if index != first_index
    ]

    without_second = [
        obj
        for index, obj in enumerate(
            docs
        )
        if index != second_index
    ]

    without_first_result = (
        call_context_builder(
            without_first
        )
    )

    without_second_result = (
        call_context_builder(
            without_second
        )
    )

    exact_current_failure = (
        both_result.get(
            "ok"
        )
        is False
        and both_result.get(
            "exception_type"
        )
        == "ValueError"
        and (
            "Duplicate Stage3 Article identity while building "
            "legal-address context: ('32011L0061', '069A')"
        )
        in str(
            both_result.get(
                "exception",
                "",
            )
        )
    )

    individual_variants_pass = (
        without_first_result.get(
            "ok"
        )
        is True
        and without_second_result.get(
            "ok"
        )
        is True
    )

    print(
        "with both distinct 069A Articles:",
        both_result,
    )
    print(
        "remove Article 69a only:",
        without_first_result,
    )
    print(
        "remove Article 69-a only:",
        without_second_result,
    )
    print(
        "exact current collision failure:",
        exact_current_failure,
    )
    print(
        "either Article alone passes:",
        individual_variants_pass,
    )

    print()
    print("5. TARGET CONTRACT / RED ASSERTIONS")
    print("-" * 120)

    # Existing real failed C1 worktree is evidence and must not be reset here.
    partial_chunks = (
        sorted(
            C1_WORKTREE.glob(
                "*/json/*_chunked.json"
            )
        )
        if C1_WORKTREE.is_dir()
        else []
    )

    print(
        "C1 worktree exists:",
        C1_WORKTREE.is_dir(),
    )
    print(
        "C1 partial chunk outputs preserved:",
        len(
            partial_chunks
        ),
    )
    print(
        "C1 log exists:",
        C1_LOG.is_file(),
    )

    current_product_red = (
        hashes_green
        and b3c_gate
        and exact_collision
        and all(
            source_signals.values()
        )
        and exact_current_failure
        and individual_variants_pass
    )

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "b3c_semantic_green":
            b3c_gate,
        "real_formex_collision_is_two_distinct_stage3_ids":
            exact_collision,
        "current_guard_keys_on_celex_plus_article_number":
            (
                source_signals[
                    "seen_article_keys_declared"
                ]
                and source_signals[
                    "article_key_uses_source_celex"
                ]
                and source_signals[
                    "duplicate_identity_error_present"
                ]
            ),
        "context_storage_is_already_document_index_keyed":
            source_signals[
                "source_path_is_index_keyed"
            ],
        "both_legitimate_069A_articles_are_rejected":
            exact_current_failure,
        "each_legitimate_069A_article_passes_when_alone":
            individual_variants_pass,
        "target_contract_requires_metadata_id_identity":
            False,  # RED_EXPECTED until production guard is repaired.
    }

    for name, passed in (
        checks.items()
    ):
        if (
            name
            == "target_contract_requires_metadata_id_identity"
        ):
            print(
                f"{name}: "
                "RED_EXPECTED"
            )
        else:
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
            "P1-07C1A",
        "status":
            (
                "CLEAN_PRODUCT_RED"
                if current_product_red
                else "HARNESS_FAILURE"
            ),
        "collision_rows":
            rows,
        "source_signals":
            source_signals,
        "both_result":
            both_result,
        "without_first_result":
            without_first_result,
        "without_second_result":
            without_second_result,
        "checks":
            checks,
        "target_contract": {
            "authoritative_stage3_identity":
                "metadata.id",
            "distinct_metadata_ids_with_same_celex_article_number_allowed":
                True,
            "duplicate_metadata_id_must_remain_invalid":
                True,
        },
        "c1_failed_worktree": {
            "exists":
                C1_WORKTREE.is_dir(),
            "partial_chunk_file_count":
                len(
                    partial_chunks
                ),
            "log_exists":
                C1_LOG.is_file(),
        },
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "b2_worktree_modified":
            False,
        "c1_failed_worktree_modified":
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

    print()
    print("6. RESULT")
    print("-" * 120)
    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(
            ROOT
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Failed C1 worktree modified:",
        False,
    )

    if not current_product_red:
        print(
            "P1-07C1A: HARNESS FAILURE — expected product RED was not reproduced."
        )
        return 2

    print(
        "P1-07C1A: EXPECTED CLEAN PRODUCT RED — production Stage-4 "
        "legal-address context rejects two legitimate AIFMD Article objects "
        "because it uses (source_celex, Article_number) as an identity guard; "
        "the target contract is to guard on unique Stage-3 metadata.id instead."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
