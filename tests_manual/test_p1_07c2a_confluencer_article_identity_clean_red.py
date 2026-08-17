from __future__ import annotations

"""
P1-07C2A — CLEAN PRODUCT RED: DOWNSTREAM ARTICLE IDENTITY / CONFLUENCER

Purpose
-------
The real Stage-4 corpus is now independently CLOSED/GREEN by P1-07C1E.

That corpus contains a proven legal-identity collision in AIFMD:
- two legitimate Stage3 objects share raw FORMEX Article_number == "069A";
- their metadata.id values are distinct;
- their Article_Title values are distinct;
- Stage4 preserves them as distinct objects:
    Article 69a  -> 1 chunk
    Article 69-a -> 4 chunks.

Production modules.confluencer currently groups chunks by metadata.Article_number.
That key is not a unique Stage3/Stage4 object identity and can merge those two
legitimate Articles before Confluence publication.

This harness is a CLEAN RED diagnostic:
- read-only;
- no network;
- no Confluence write;
- no production write;
- no Stage4 rerun;
- preserved C1C Stage4 outputs remain untouched.

Target contract
---------------
Object-level downstream grouping/persistence must use authoritative
metadata.id (or an equivalent source-aware unique identity), while
Article_number remains a display/legal label and MUST NOT be the sole key.

The harness proves the defect on the real sealed AIFMD Stage4 output and
inspects confluencer call sites so the impact is bounded before patching.
"""

import ast
from collections import Counter
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import confluencer


CONFLUENCER = (
    ROOT
    / "modules"
    / "confluencer.py"
)

CHUNKING = (
    ROOT
    / "modules"
    / "chunking.py"
)

C1E_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1e_reconciled_full_stage4_green.py"
)

C1E_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1e"
    / "reconciled_full_stage4_green.json"
)

STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

AIFMD_CHUNKED = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "stage4_worktree"
    / "02011L0061-20260416"
    / "json"
    / "02011L0061-20260416_chunked.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "downstream_article_identity_clean_red.json"
)


EXPECTED_HASHES = {
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "modules/confluencer.py":
        "266e3e46c6cc566b4d9ebf33b8d1a837bb5cf38fc6c8420025ba898a66692805",
    "tests_manual/test_p1_07c1e_reconciled_full_stage4_green.py":
        "203badda1338780d2e2bbf437cfb8718595900f293711e88dcb57df89b90498a",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_AIFMD_DOCUMENT = (
    "02011L0061-20260416"
)

EXPECTED_COLLISION_ARTICLE_NUMBER = (
    "069A"
)

EXPECTED_COLLISION_ROWS = [
    {
        "metadata_id":
            (
                "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > "
                "174 > CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > "
                "Article 69a > 069A"
            ),
        "Article_Title":
            "Article 69a : Assessment of the passport regime",
        "chunk_count":
            1,
    },
    {
        "metadata_id":
            (
                "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > "
                "174 > CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > "
                "Article 69-a > 069A"
            ),
        "Article_Title":
            "Article 69-a : Other review",
        "chunk_count":
            4,
    },
]


def digest(
    path: Path,
) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_json(
    path: Path,
) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def c1e_gate() -> dict[str, Any]:
    if not C1E_EVIDENCE.is_file():
        return {
            "green":
                False,
            "reason":
                "C1E evidence missing",
        }

    payload = load_json(
        C1E_EVIDENCE
    )

    checks = (
        payload.get(
            "checks"
        )
        or {}
    )

    audit = (
        payload.get(
            "audit"
        )
        or {}
    )

    gate = (
        payload.get(
            "phase"
        )
        == "P1-07C1E"
        and payload.get(
            "status"
        )
        == "GREEN"
        and payload.get(
            "classification"
        )
        == "C1C_HARNESS_CONTRACT_RED_RECONCILED"
        and bool(
            checks
        )
        and all(
            value is True
            for value in checks.values()
        )
        and payload.get(
            "failures"
        )
        == []
        and audit.get(
            "total_chunks"
        )
        == 239271
        and audit.get(
            "legal_address_occurrence_count"
        )
        == 29515
        and audit.get(
            "aifmd_069A_distinct"
        )
        is True
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "stage4_invoked"
        )
        is False
    )

    return {
        "green":
            gate,
        "status":
            payload.get(
                "status"
            ),
        "total_chunks":
            audit.get(
                "total_chunks"
            ),
        "aifmd_069A_distinct":
            audit.get(
                "aifmd_069A_distinct"
            ),
    }


def parse_stage4_sum_for_aifmd() -> dict[str, Any]:
    if not STAGE4_SUMS.is_file():
        return {
            "green":
                False,
            "reason":
                "Stage4 checksum seal missing",
        }

    target_relative = (
        "02011L0061-20260416/json/"
        "02011L0061-20260416_chunked.json"
    )

    entries = {}

    for line_number, line in enumerate(
        STAGE4_SUMS.read_text(
            encoding="utf-8"
        ).splitlines(),
        start=1,
    ):
        if not line.strip():
            continue

        if "  " not in line:
            raise RuntimeError(
                f"Invalid Stage4 checksum line {line_number}"
            )

        hash_value, relative = (
            line.split(
                "  ",
                1,
            )
        )

        relative = (
            relative.strip()
            .replace(
                "\\",
                "/",
            )
        )

        entries[
            relative
        ] = hash_value.strip().lower()

    expected_hash = entries.get(
        target_relative
    )

    actual_hash = (
        digest(
            AIFMD_CHUNKED
        )
        if AIFMD_CHUNKED.is_file()
        else None
    )

    return {
        "entry_count":
            len(
                entries
            ),
        "aifmd_relative":
            target_relative,
        "expected_hash":
            expected_hash,
        "actual_hash":
            actual_hash,
        "green":
            (
                len(
                    entries
                )
                == 256
                and expected_hash
                is not None
                and actual_hash
                == expected_hash
            ),
    }


def collision_rows(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_id = {}

    for chunk in chunks:
        if not isinstance(
            chunk,
            dict,
        ):
            continue

        metadata = chunk.get(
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
                "Article_number",
                "",
            )
            or ""
        ).strip().upper() != (
            EXPECTED_COLLISION_ARTICLE_NUMBER
        ):
            continue

        metadata_id = str(
            metadata.get(
                "id",
                "",
            )
            or ""
        )

        row = by_id.setdefault(
            metadata_id,
            {
                "metadata_id":
                    metadata_id,
                "Article_number":
                    str(
                        metadata.get(
                            "Article_number",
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
                "chunk_count":
                    0,
                "chunk_indices":
                    [],
            },
        )

        row[
            "chunk_count"
        ] += 1

        row[
            "chunk_indices"
        ].append(
            metadata.get(
                "chunk_index"
            )
        )

    return sorted(
        by_id.values(),
        key=lambda row:
            row[
                "metadata_id"
            ],
    )


def expected_collision_rows_normalized() -> list[dict[str, Any]]:
    return sorted(
        [
            {
                "metadata_id":
                    row[
                        "metadata_id"
                    ],
                "Article_Title":
                    row[
                        "Article_Title"
                    ],
                "chunk_count":
                    row[
                        "chunk_count"
                    ],
            }
            for row in EXPECTED_COLLISION_ROWS
        ],
        key=lambda row:
            row[
                "metadata_id"
            ],
    )


def actual_collision_rows_normalized(
    rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return sorted(
        [
            {
                "metadata_id":
                    row[
                        "metadata_id"
                    ],
                "Article_Title":
                    row[
                        "Article_Title"
                    ],
                "chunk_count":
                    row[
                        "chunk_count"
                    ],
            }
            for row in rows
        ],
        key=lambda row:
            row[
                "metadata_id"
            ],
    )


def function_call_sites(
    source: str,
    callee_name: str,
) -> list[dict[str, Any]]:
    tree = ast.parse(
        source,
        filename=str(
            CONFLUENCER
        ),
    )

    rows = []

    for node in tree.body:
        if not isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            continue

        count = 0

        for child in ast.walk(
            node
        ):
            if not isinstance(
                child,
                ast.Call,
            ):
                continue

            func = child.func

            if (
                isinstance(
                    func,
                    ast.Name,
                )
                and func.id
                == callee_name
            ):
                count += 1

        if count:
            rows.append(
                {
                    "function":
                        node.name,
                    "call_count":
                        count,
                }
            )

    return rows


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C2A — CLEAN PRODUCT RED: "
        "DOWNSTREAM ARTICLE IDENTITY / CONFLUENCER"
    )
    print("=" * 120)

    print()
    print("1. FROZEN STAGE4 / CONFLUENCER / C1E GATES")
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

    c1e = c1e_gate()
    aifmd_seal = (
        parse_stage4_sum_for_aifmd()
    )

    print(
        "C1E GREEN gate:",
        c1e,
    )
    print(
        "sealed AIFMD Stage4 file:",
        aifmd_seal,
    )

    if not (
        hashes_green
        and c1e[
            "green"
        ]
        and aifmd_seal[
            "green"
        ]
    ):
        print(
            "P1-07C2A: ABORT — frozen Stage4/confluencer baseline changed."
        )
        return 2

    print()
    print("2. REAL SEALED AIFMD 069A OBJECT IDENTITY")
    print("-" * 120)

    chunks = load_json(
        AIFMD_CHUNKED
    )

    if not isinstance(
        chunks,
        list,
    ):
        print(
            "P1-07C2A: ABORT — AIFMD chunked payload is not a list."
        )
        return 2

    rows = collision_rows(
        chunks
    )

    actual_normalized = (
        actual_collision_rows_normalized(
            rows
        )
    )

    expected_normalized = (
        expected_collision_rows_normalized()
    )

    real_collision_profile_green = (
        actual_normalized
        == expected_normalized
        and len(
            {
                row[
                    "metadata_id"
                ]
                for row in rows
            }
        )
        == 2
        and len(
            {
                row[
                    "Article_Title"
                ]
                for row in rows
            }
        )
        == 2
        and {
            row[
                "Article_number"
            ]
            for row in rows
        }
        == {
            EXPECTED_COLLISION_ARTICLE_NUMBER
        }
    )

    print(
        "collision rows:",
        rows,
    )
    print(
        "two distinct metadata.id values:",
        len(
            {
                row[
                    "metadata_id"
                ]
                for row in rows
            }
        )
        == 2,
    )
    print(
        "two distinct titles:",
        len(
            {
                row[
                    "Article_Title"
                ]
                for row in rows
            }
        )
        == 2,
    )
    print(
        "shared Article_number:",
        {
            row[
                "Article_number"
            ]
            for row in rows
        },
    )
    print(
        "real AIFMD collision profile GREEN:",
        real_collision_profile_green,
    )

    if not real_collision_profile_green:
        print(
            "P1-07C2A: ABORT — proven AIFMD Stage4 collision profile changed."
        )
        return 2

    print()
    print("3. CURRENT PRODUCTION GROUPING BEHAVIOR")
    print("-" * 120)

    collision_chunks = [
        chunk
        for chunk in chunks
        if (
            isinstance(
                chunk,
                dict,
            )
            and isinstance(
                chunk.get(
                    "metadata",
                    {},
                ),
                dict,
            )
            and str(
                chunk[
                    "metadata"
                ].get(
                    "Article_number",
                    "",
                )
                or ""
            ).strip().upper()
            == EXPECTED_COLLISION_ARTICLE_NUMBER
        )
    ]

    grouped = (
        confluencer
        ._group_chunks_by_article(
            collision_chunks
        )
    )

    grouped_keys = sorted(
        grouped
    )

    group_sizes = {
        key:
            len(
                value
            )
        for key, value in (
            grouped.items()
        )
    }

    ids_inside_069a_group = sorted(
        {
            str(
                chunk.get(
                    "metadata",
                    {},
                ).get(
                    "id",
                    "",
                )
                or ""
            )
            for chunk in grouped.get(
                EXPECTED_COLLISION_ARTICLE_NUMBER,
                []
            )
        }
    )

    actual_merge = (
        grouped_keys
        == [
            EXPECTED_COLLISION_ARTICLE_NUMBER
        ]
        and group_sizes
        == {
            EXPECTED_COLLISION_ARTICLE_NUMBER:
                5
        }
        and len(
            ids_inside_069a_group
        )
        == 2
    )

    print(
        "collision chunks passed to production grouping:",
        len(
            collision_chunks
        ),
    )
    print(
        "production grouped keys:",
        grouped_keys,
    )
    print(
        "production group sizes:",
        group_sizes,
    )
    print(
        "distinct metadata.id values inside grouped 069A bucket:",
        ids_inside_069a_group,
    )
    print(
        "two legitimate Stage4 objects merged into one Article_number bucket:",
        actual_merge,
    )

    print()
    print("4. SOURCE / CALL-SITE ANATOMY")
    print("-" * 120)

    module_source = (
        CONFLUENCER.read_text(
            encoding="utf-8"
        )
    )

    grouping_source = inspect.getsource(
        confluencer
        ._group_chunks_by_article
    )

    summary_source = inspect.getsource(
        confluencer
        ._build_regulation_summary
    )

    source_signals = {
        "group_reads_Article_number":
            (
                'get("Article_number", "Unknown")'
                in grouping_source
            ),
        "group_uses_setdefault_article":
            (
                "grouped.setdefault(article"
                in grouping_source
            ),
        "group_does_not_read_metadata_id":
            (
                'get("id"'
                not in grouping_source
                and "metadata_id"
                not in grouping_source
            ),
        "summary_counts_grouped_article_keys":
            (
                "len(_group_chunks_by_article(chunks))"
                in summary_source
            ),
    }

    call_sites = function_call_sites(
        module_source,
        "_group_chunks_by_article",
    )

    print(
        "_group_chunks_by_article source:"
    )
    print(
        grouping_source
    )
    print(
        "source signals:",
        source_signals,
    )
    print(
        "_group_chunks_by_article call sites:",
        call_sites,
    )

    print()
    print("5. INDEPENDENT UNIQUE-OBJECT REFERENCE")
    print("-" * 120)

    by_metadata_id = {}

    for chunk in collision_chunks:
        metadata = chunk.get(
            "metadata",
            {}
        )

        metadata_id = str(
            metadata.get(
                "id",
                "",
            )
            or ""
        )

        by_metadata_id.setdefault(
            metadata_id,
            []
        ).append(
            chunk
        )

    reference_group_sizes = {
        metadata_id:
            len(
                values
            )
        for metadata_id, values in (
            by_metadata_id.items()
        )
    }

    reference_green = (
        len(
            by_metadata_id
        )
        == 2
        and sorted(
            reference_group_sizes.values()
        )
        == [
            1,
            4,
        ]
    )

    print(
        "metadata.id reference group count:",
        len(
            by_metadata_id
        ),
    )
    print(
        "metadata.id reference group sizes:",
        reference_group_sizes,
    )
    print(
        "unique-object reference GREEN:",
        reference_green,
    )

    print()
    print("6. CLEAN PRODUCT RED CONTRACT")
    print("-" * 120)

    clean_product_red = (
        real_collision_profile_green
        and actual_merge
        and reference_green
        and all(
            source_signals.values()
        )
    )

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c1e_full_stage4_green":
            c1e[
                "green"
            ],
        "sealed_aifmd_stage4_file_green":
            aifmd_seal[
                "green"
            ],
        "real_two_object_069A_collision_profile_green":
            real_collision_profile_green,
        "production_grouping_merges_two_metadata_ids":
            actual_merge,
        "metadata_id_reference_preserves_two_objects":
            reference_green,
        "grouping_source_keys_only_on_Article_number":
            all(
                source_signals.values()
            ),
        "clean_product_red":
            clean_product_red,
    }

    for name, passed in (
        checks.items()
    ):
        if name == "clean_product_red":
            print(
                f"{name}: "
                f"{'RED_EXPECTED' if passed else 'FAIL'}"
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
            "P1-07C2A",
        "status":
            (
                "CLEAN_PRODUCT_RED"
                if clean_product_red
                else "HARNESS_FAILURE"
            ),
        "checks":
            checks,
        "aifmd_collision_rows":
            rows,
        "production_grouping": {
            "grouped_keys":
                grouped_keys,
            "group_sizes":
                group_sizes,
            "metadata_ids_inside_069A_group":
                ids_inside_069a_group,
        },
        "metadata_id_reference_group_sizes":
            reference_group_sizes,
        "source_signals":
            source_signals,
        "grouping_call_sites":
            call_sites,
        "target_contract": {
            "authoritative_object_identity":
                "metadata.id",
            "Article_number_role":
                "display/legal label; not a unique grouping/persistence key",
            "expected_behavior_for_real_AIFMD_069A":
                "two distinct object groups with chunk counts 1 and 4",
        },
        "production_code_modified":
            False,
        "confluence_write_invoked":
            False,
        "network_used":
            False,
        "stage4_invoked":
            False,
        "stage4_worktree_modified":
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
        "Production code modified:",
        False,
    )
    print(
        "Confluence write invoked:",
        False,
    )
    print(
        "Network used:",
        False,
    )

    if not clean_product_red:
        print(
            "P1-07C2A: HARNESS FAILURE — do not patch confluencer from this run."
        )
        return 2

    print(
        "P1-07C2A: EXPECTED CLEAN PRODUCT RED — the real sealed AIFMD "
        "Stage4 output contains two legitimate objects sharing raw "
        "Article_number='069A' (1 and 4 chunks), while production "
        "_group_chunks_by_article collapses all five chunks into one 069A "
        "bucket because it uses Article_number as the sole grouping key. "
        "Downstream object grouping/persistence must use metadata.id (or an "
        "equivalent source-aware unique identity) and retain Article_number "
        "only as a legal/display label."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
