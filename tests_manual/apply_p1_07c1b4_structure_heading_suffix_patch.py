from __future__ import annotations

"""
P1-07C1B4 — GUARDED PATCH:
STAGE-3 STRUCTURE HEADING TITLE + PARENTHETICAL LEGAL-BASIS SUFFIX

Applies one bounded production change to modules/chunking.py:

TARGET ONLY
-----------
    _strip_stage3_heading_title()

The strict _STAGE3_STRUCTURE_HEADING_RE, its word-boundary safety, the
metadata.id identity repair from C1B, legal-address extraction, chunking
algorithms, imports, constants, and every other top-level function/class
must remain source-identical.

Proven pre-patch corpus oracle (B3 V2)
--------------------------------------
- 256 Stage-3 JSON documents
- 5,174 Stage-3 objects
- 4,580 Article objects
- 7,713 persisted level headings
- 7,571 currently parseable
- 142 currently unparseable
- 25 unique failing raw headings
- exactly 3 affected acts:
    02013R0231-20240212: 115
    02016R0438-20200401: 25
    32017R0392: 2

All 142 failures share:
    <structure><identifier><duplicated title>
    <one balanced parenthetical legal-basis suffix>
     : <same duplicated title>

Safety strategy
---------------
1. Freeze current production/evidence hashes.
2. Require the exact pre-patch target function once.
3. Build the patch in memory.
4. AST-isolation gate: only _strip_stage3_heading_title may change.
5. Write a temporary candidate module under tests_manual and import it in the
   normal project environment BEFORE any production write.
6. Differential over all 7,713 headings:
   - 7,571 already-correct parses must remain EXACTLY identical.
   - exactly 142 previously failing parses must become non-None.
   - candidate must parse 7,713 / 7,713.
7. Candidate must build legal-address contexts for all 4,580 Article objects
   across all 256 Stage-3 JSON files, preserving the C1B metadata.id fix.
8. Normal and negative controls must remain unchanged.
9. Only after all candidate gates pass: create a frozen pre-B4 backup and
   atomically replace modules/chunking.py.
10. Re-load the actual production file and repeat the core behavioral gates.

No Stage-4 chunk files are generated.
No Stage-3/acquisition corpus is modified.
No network is used.
"""

import ast
from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Import the current pre-B4 production module for the baseline differential.
from modules import chunking as current_chunking


TARGET = (
    ROOT
    / "modules"
    / "chunking.py"
)

BACKUP = (
    ROOT
    / "modules"
    / "chunking.py.p1_07c1b4_pre_patch.bak"
)

CANDIDATE = (
    ROOT
    / "tests_manual"
    / ".p1_07c1b4_chunking_candidate.py"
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

B3_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b3_v2"
    / "reconciled_structure_heading_clean_red.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b4"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "patch_evidence.json"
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
    "tests_manual/test_p1_07c1a_stage4_article_identity_clean_red.py":
        "0e71ce63bdcfaa1e04cb3cf7a7ab7ec69d026fadd5370f89fc28d9f3d9404b23",
    "tests_manual/apply_p1_07c1b_stage4_metadata_id_identity_patch.py":
        "946631c7cf2c79b8547307856812a5f44e9ed687d52aee5cf7d32c66dbdf6aff",
    "tests_manual/test_p1_07c1b2_post_patch_behavioral_green.py":
        "f04743e950377aac005864575e6b5b71f1dd2e0b691094b11c28b0ec0813efbb",
    "tests_manual/test_p1_07c1b3_structure_heading_legal_basis_clean_red.py":
        "94dcb674fdedb29ad4eb1a6a09fe1e54b64a2e35788c3d65307cf5a7b3ea5b36",
    "tests_manual/test_p1_07c1b3_reconciled_structure_heading_clean_red_v2.py":
        "4e80847494f73b314272a264516e65b126632501d2b2a6c7b4286b465d3de304",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_OBJECTS = 5174
EXPECTED_ARTICLES = 4580
EXPECTED_LEVEL_HEADINGS = 7713
EXPECTED_PREVIOUSLY_PARSEABLE = 7571
EXPECTED_PREVIOUSLY_UNPARSEABLE = 142
EXPECTED_UNIQUE_FAILURES = 25

EXPECTED_FAILURES_BY_DOCUMENT = {
    "02013R0231-20240212":
        115,
    "02016R0438-20200401":
        25,
    "32017R0392":
        2,
}

TARGET_FUNCTION_KEY = (
    "FunctionDef:"
    "_strip_stage3_heading_title"
)

OLD_FUNCTION = 'def _strip_stage3_heading_title(value: str) -> str:\n    """Remove the duplicated Stage3 heading title, preserving the label."""\n    raw = str(value or "").strip()\n\n    if " : " not in raw:\n        return raw\n\n    left, right = raw.split(\n        " : ",\n        1,\n    )\n\n    left = left.strip()\n    right = right.strip()\n\n    if (\n        right\n        and left.casefold().endswith(\n            right.casefold()\n        )\n    ):\n        return left[\n            : len(left) - len(right)\n        ].rstrip()\n\n    return left\n'
NEW_FUNCTION = 'def _strip_stage3_heading_title(value: str) -> str:\n    """Remove duplicated Stage3 heading title/suffix, preserving the label."""\n    raw = str(value or "").strip()\n\n    if " : " not in raw:\n        return raw\n\n    left, right = raw.split(\n        " : ",\n        1,\n    )\n\n    left = left.strip()\n    right = right.strip()\n\n    if (\n        right\n        and left.casefold().endswith(\n            right.casefold()\n        )\n    ):\n        return left[\n            : len(left) - len(right)\n        ].rstrip()\n\n    if not right:\n        return left\n\n    position = left.casefold().rfind(\n        right.casefold()\n    )\n\n    if position < 0:\n        return left\n\n    trailing = left[\n        position + len(right):\n    ].strip()\n\n    if (\n        len(trailing) < 2\n        or not trailing.startswith("(")\n        or not trailing.endswith(")")\n    ):\n        return left\n\n    depth = 0\n\n    for index, char in enumerate(trailing):\n        if char == "(":\n            depth += 1\n        elif char == ")":\n            depth -= 1\n\n            if depth < 0:\n                return left\n\n        if (\n            depth == 0\n            and index != len(trailing) - 1\n        ):\n            return left\n\n    if depth != 0:\n        return left\n\n    return left[\n        : position\n    ].rstrip()\n'

NORMAL_CONTROLS = {
    "PART ONE : GENERAL PROVISIONS":
        ("PART", "1"),
    "TITLE II : PRUDENTIAL REQUIREMENTS":
        ("TITLE", "II"),
    "CHAPTER 5A : Own funds":
        ("CHAPTER", "5A"),
    "SECTION 3 : Credit assessments":
        ("SECTION", "3"),
    "SUBSECTION 2 : General provisions":
        ("SUBSECTION", "2"),
}

NEGATIVE_CONTROL = (
    "SECTION 9Synthetic title [not a legal-basis suffix] : "
    "Synthetic title"
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def normalize_newlines(text: str) -> str:
    return text.replace(
        "\r\n",
        "\n",
    ).replace(
        "\r",
        "\n",
    )


def newline_style(raw: bytes) -> str:
    return (
        "\r\n"
        if b"\r\n" in raw
        else "\n"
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
    tree = ast.parse(
        source
    )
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


def anonymous_top_level_dump(
    source: str,
) -> list[str]:
    tree = ast.parse(
        source
    )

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


def load_module_from_path(
    path: Path,
    module_name: str,
):
    spec = (
        importlib.util.spec_from_file_location(
            module_name,
            path,
        )
    )

    if (
        spec is None
        or spec.loader is None
    ):
        raise RuntimeError(
            f"Unable to load candidate module: {path}"
        )

    module = (
        importlib.util.module_from_spec(
            spec
        )
    )

    sys.modules[
        module_name
    ] = module

    spec.loader.exec_module(
        module
    )

    return module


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
                f"Invalid Stage3 checksum line {line_number}"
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

        result[
            relative
        ] = hash_value.strip().lower()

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

        if digest(
            path
        ) != expected_hash:
            mismatches.append(
                relative
            )

    return {
        "entry_count":
            len(expected),
        "missing":
            sorted(
                missing
            ),
        "mismatches":
            sorted(
                mismatches
            ),
        "green":
            (
                len(expected)
                == EXPECTED_DOCUMENTS
                and not missing
                and not mismatches
            ),
    }


def b3_v2_clean_red_gate() -> dict[str, Any]:
    if not B3_V2_EVIDENCE.is_file():
        return {
            "green":
                False,
            "reason":
                "B3 V2 evidence missing",
        }

    payload = load_json(
        B3_V2_EVIDENCE
    )

    checks = (
        payload.get(
            "checks"
        )
        or {}
    )

    inventory = (
        payload.get(
            "reconciled_inventory"
        )
        or {}
    )

    required_true = {
        key:
            value
        for key, value in checks.items()
        if key
        != "production_target_contract_still_red"
    }

    green = (
        payload.get("phase")
        == "P1-07C1B3-V2"
        and payload.get("status")
        == "CLEAN_PRODUCT_RED"
        and bool(
            required_true
        )
        and all(
            value is True
            for value in required_true.values()
        )
        and checks.get(
            "production_target_contract_still_red"
        )
        is False
        and inventory.get(
            "documents"
        )
        == EXPECTED_DOCUMENTS
        and inventory.get(
            "stage3_objects"
        )
        == EXPECTED_OBJECTS
        and inventory.get(
            "article_objects"
        )
        == EXPECTED_ARTICLES
        and inventory.get(
            "level_heading_occurrences"
        )
        == EXPECTED_LEVEL_HEADINGS
        and inventory.get(
            "unparseable_occurrences"
        )
        == EXPECTED_PREVIOUSLY_UNPARSEABLE
        and inventory.get(
            "unique_unparseable_raw"
        )
        == EXPECTED_UNIQUE_FAILURES
        and inventory.get(
            "failure_counts_by_document"
        )
        == EXPECTED_FAILURES_BY_DOCUMENT
    )

    return {
        "green":
            green,
        "status":
            payload.get(
                "status"
            ),
        "inventory":
            inventory,
    }


def collect_heading_records(
    module,
    expected_inputs: dict[str, str],
) -> tuple[
    list[dict[str, Any]],
    int,
    int,
]:
    records = []
    object_count = 0
    article_count = 0

    for relative in sorted(
        expected_inputs
    ):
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
            raise RuntimeError(
                f"Stage3 JSON not list: {path}"
            )

        document = (
            path.parent.parent.name
        )

        for object_index, obj in enumerate(
            payload
        ):
            object_count += 1

            if not isinstance(
                obj,
                dict,
            ):
                continue

            metadata = obj.get(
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

            article_count += 1

            article_number = str(
                metadata.get(
                    "Article_number",
                    "",
                )
                or ""
            ).strip()

            for key, raw in metadata.items():
                match = (
                    module._STAGE3_LEVEL_KEY_RE.fullmatch(
                        str(
                            key
                        ).strip()
                    )
                )

                if match is None:
                    continue

                raw_text = str(
                    raw
                    or ""
                )

                parsed = (
                    module._parse_stage3_structure_heading(
                        raw_text
                    )
                )

                records.append(
                    {
                        "document":
                            document,
                        "json_relative":
                            relative,
                        "object_index":
                            object_index,
                        "Article_number":
                            article_number,
                        "level":
                            int(
                                match.group(
                                    "level"
                                )
                            ),
                        "raw":
                            raw_text,
                        "stripped":
                            module._strip_stage3_heading_title(
                                raw_text
                            ),
                        "parsed":
                            parsed,
                    }
                )

    return (
        records,
        object_count,
        article_count,
    )


def differential_heading_audit(
    candidate_module,
    expected_inputs: dict[str, str],
) -> dict[str, Any]:
    (
        before,
        before_objects,
        before_articles,
    ) = collect_heading_records(
        current_chunking,
        expected_inputs,
    )

    (
        after,
        after_objects,
        after_articles,
    ) = collect_heading_records(
        candidate_module,
        expected_inputs,
    )

    if len(
        before
    ) != len(
        after
    ):
        raise RuntimeError(
            "Heading inventory cardinality changed between modules."
        )

    previously_parseable = 0
    previously_unparseable = 0
    preserved_exact = 0
    fixed = 0
    regressions = []
    still_failing = []
    unexpected_changes = []
    failure_documents = Counter()
    unique_failure_raw = set()

    identity_fields = (
        "document",
        "json_relative",
        "object_index",
        "Article_number",
        "level",
        "raw",
    )

    for index, (
        old_row,
        new_row,
    ) in enumerate(
        zip(
            before,
            after,
        )
    ):
        if any(
            old_row[
                field
            ]
            != new_row[
                field
            ]
            for field in identity_fields
        ):
            raise RuntimeError(
                f"Heading inventory identity mismatch at row {index}."
            )

        old_parsed = (
            old_row[
                "parsed"
            ]
        )
        new_parsed = (
            new_row[
                "parsed"
            ]
        )

        if old_parsed is None:
            previously_unparseable += 1
            failure_documents[
                old_row[
                    "document"
                ]
            ] += 1
            unique_failure_raw.add(
                old_row[
                    "raw"
                ]
            )

            if new_parsed is None:
                still_failing.append(
                    {
                        **old_row,
                    }
                )
            else:
                fixed += 1
        else:
            previously_parseable += 1

            if new_parsed == old_parsed:
                preserved_exact += 1
            else:
                regressions.append(
                    {
                        "row":
                            index,
                        "document":
                            old_row[
                                "document"
                            ],
                        "Article_number":
                            old_row[
                                "Article_number"
                            ],
                        "level":
                            old_row[
                                "level"
                            ],
                        "raw":
                            old_row[
                                "raw"
                            ],
                        "old_parsed":
                            old_parsed,
                        "new_parsed":
                            new_parsed,
                    }
                )

        if (
            old_row[
                "stripped"
            ]
            != new_row[
                "stripped"
            ]
            and old_parsed is not None
        ):
            # A changed stripped representation for an already-correct heading
            # is only acceptable if the final parse remains exactly identical.
            if new_parsed != old_parsed:
                unexpected_changes.append(
                    {
                        "row":
                            index,
                        "raw":
                            old_row[
                                "raw"
                            ],
                    }
                )

    green = (
        before_objects
        == EXPECTED_OBJECTS
        and after_objects
        == EXPECTED_OBJECTS
        and before_articles
        == EXPECTED_ARTICLES
        and after_articles
        == EXPECTED_ARTICLES
        and len(
            before
        )
        == EXPECTED_LEVEL_HEADINGS
        and len(
            after
        )
        == EXPECTED_LEVEL_HEADINGS
        and previously_parseable
        == EXPECTED_PREVIOUSLY_PARSEABLE
        and previously_unparseable
        == EXPECTED_PREVIOUSLY_UNPARSEABLE
        and preserved_exact
        == EXPECTED_PREVIOUSLY_PARSEABLE
        and fixed
        == EXPECTED_PREVIOUSLY_UNPARSEABLE
        and not regressions
        and not still_failing
        and not unexpected_changes
        and dict(
            failure_documents
        )
        == EXPECTED_FAILURES_BY_DOCUMENT
        and len(
            unique_failure_raw
        )
        == EXPECTED_UNIQUE_FAILURES
    )

    return {
        "object_count":
            before_objects,
        "article_count":
            before_articles,
        "level_heading_count":
            len(
                before
            ),
        "previously_parseable":
            previously_parseable,
        "previously_unparseable":
            previously_unparseable,
        "already_correct_preserved_exact":
            preserved_exact,
        "previously_failing_now_fixed":
            fixed,
        "still_failing_count":
            len(
                still_failing
            ),
        "regression_count":
            len(
                regressions
            ),
        "unexpected_change_count":
            len(
                unexpected_changes
            ),
        "failure_counts_by_document":
            dict(
                failure_documents
            ),
        "unique_prepatch_failure_raw":
            len(
                unique_failure_raw
            ),
        "still_failing":
            still_failing[:50],
        "regressions":
            regressions[:50],
        "green":
            green,
    }


def all_contexts_audit(
    module,
    expected_inputs: dict[str, str],
) -> dict[str, Any]:
    document_count = 0
    object_count = 0
    article_count = 0
    context_count = 0
    failures = []

    for relative in sorted(
        expected_inputs
    ):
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
                        "top-level JSON is not list",
                }
            )
            continue

        document_count += 1
        object_count += len(
            payload
        )

        local_articles = 0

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
                local_articles += 1

        article_count += (
            local_articles
        )

        try:
            source_paths, _ = (
                module._build_stage3_legal_address_contexts(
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

        if len(
            source_paths
        ) != local_articles:
            failures.append(
                {
                    "path":
                        relative,
                    "error":
                        (
                            f"context_count={len(source_paths)} "
                            f"article_count={local_articles}"
                        ),
                }
            )

    green = (
        document_count
        == EXPECTED_DOCUMENTS
        and object_count
        == EXPECTED_OBJECTS
        and article_count
        == EXPECTED_ARTICLES
        and context_count
        == EXPECTED_ARTICLES
        and not failures
    )

    return {
        "document_count":
            document_count,
        "object_count":
            object_count,
        "article_count":
            article_count,
        "context_count":
            context_count,
        "failure_count":
            len(
                failures
            ),
        "failures":
            failures,
        "green":
            green,
    }


def control_audit(
    module,
) -> dict[str, Any]:
    normal = []

    for raw, expected in (
        NORMAL_CONTROLS.items()
    ):
        actual = (
            module._parse_stage3_structure_heading(
                raw
            )
        )

        normal.append(
            {
                "raw":
                    raw,
                "expected":
                    list(
                        expected
                    ),
                "actual":
                    (
                        list(
                            actual
                        )
                        if actual is not None
                        else None
                    ),
                "pass":
                    actual
                    == expected,
            }
        )

    current_negative = (
        current_chunking._strip_stage3_heading_title(
            NEGATIVE_CONTROL
        )
    )

    candidate_negative = (
        module._strip_stage3_heading_title(
            NEGATIVE_CONTROL
        )
    )

    negative_green = (
        candidate_negative
        == current_negative
    )

    return {
        "normal":
            normal,
        "normal_green":
            all(
                row[
                    "pass"
                ]
                for row in normal
            ),
        "negative_current":
            current_negative,
        "negative_candidate":
            candidate_negative,
        "negative_green":
            negative_green,
        "green":
            (
                all(
                    row[
                        "pass"
                    ]
                    for row in normal
                )
                and negative_green
            ),
    }


def write_evidence(
    payload: dict[str, Any],
) -> None:
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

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


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1B4 — GUARDED PATCH: "
        "STAGE-3 STRUCTURE HEADING TITLE + "
        "PARENTHETICAL LEGAL-BASIS SUFFIX"
    )
    print("=" * 120)

    print()
    print("1. FROZEN PRE-PATCH / RED-EVIDENCE HASH GATES")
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

    red_gate = (
        b3_v2_clean_red_gate()
    )

    print(
        "B3 V2 CLEAN PRODUCT RED gate:",
        red_gate[
            "green"
        ],
    )
    print(
        "B3 V2 summary:",
        red_gate,
    )

    if not (
        hashes_green
        and red_gate[
            "green"
        ]
    ):
        print(
            "P1-07C1B4: ABORT — frozen pre-patch/RED baseline changed."
        )
        return 2

    expected_inputs = (
        parse_stage3_sums()
    )

    input_gate = (
        verify_stage3_inputs(
            expected_inputs
        )
    )

    print(
        "sealed Stage3 inputs:",
        input_gate,
    )

    if not input_gate[
        "green"
    ]:
        print(
            "P1-07C1B4: ABORT — Stage3 input seal changed."
        )
        return 2

    if BACKUP.exists():
        print(
            "P1-07C1B4: ABORT — backup already exists; refusing overwrite:"
        )
        print(
            BACKUP
        )
        return 2

    if CANDIDATE.exists():
        print(
            "P1-07C1B4: ABORT — candidate temp already exists; "
            "refusing silent reset:"
        )
        print(
            CANDIDATE
        )
        return 2

    raw = TARGET.read_bytes()
    style = newline_style(
        raw
    )

    source = normalize_newlines(
        raw.decode(
            "utf-8"
        )
    )

    old_normalized = (
        normalize_newlines(
            OLD_FUNCTION
        )
    )

    new_normalized = (
        normalize_newlines(
            NEW_FUNCTION
        )
    )

    print()
    print("2. EXACT SOURCE SHAPE / AST ISOLATION")
    print("-" * 120)

    old_count = source.count(
        old_normalized
    )

    new_count = source.count(
        new_normalized
    )

    print(
        "exact old target occurrences:",
        old_count,
    )
    print(
        "exact new target occurrences:",
        new_count,
    )

    if (
        old_count != 1
        or new_count != 0
    ):
        print(
            "P1-07C1B4: ABORT — exact target source shape not found once."
        )
        return 2

    before_nodes = top_level_nodes(
        source
    )

    before_anon = (
        anonymous_top_level_dump(
            source
        )
    )

    if TARGET_FUNCTION_KEY not in (
        before_nodes
    ):
        print(
            "P1-07C1B4: ABORT — target function AST node missing."
        )
        return 2

    patched = source.replace(
        old_normalized,
        new_normalized,
        1,
    )

    compile(
        patched,
        str(
            TARGET
        ),
        "exec",
    )

    after_nodes = top_level_nodes(
        patched
    )

    after_anon = (
        anonymous_top_level_dump(
            patched
        )
    )

    node_sets_equal = (
        set(
            before_nodes
        )
        == set(
            after_nodes
        )
    )

    changed_named = sorted(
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

    isolation_green = (
        node_sets_equal
        and changed_named
        == [
            TARGET_FUNCTION_KEY
        ]
        and anonymous_unchanged
    )

    print(
        "top-level named node sets equal:",
        node_sets_equal,
    )
    print(
        "changed named AST nodes:",
        changed_named,
    )
    print(
        "anonymous top-level unchanged:",
        anonymous_unchanged,
    )
    print(
        "patch isolation candidate GREEN:",
        isolation_green,
    )

    if not isolation_green:
        print(
            "P1-07C1B4: ABORT — patch is not isolated to target function."
        )
        return 2

    # Explicitly prove protected source nodes are unchanged.
    protected = (
        "FunctionDef:_parse_stage3_structure_heading",
        "FunctionDef:_build_stage3_legal_address_contexts",
        "FunctionDef:_extract_stage3_legal_address_occurrences",
        "FunctionDef:chunk_document",
        "FunctionDef:chunk_json_file",
        "FunctionDef:chunk_all_json_files",
    )

    protected_green = all(
        before_nodes.get(
            key
        )
        == after_nodes.get(
            key
        )
        for key in protected
    )

    print(
        "protected parser/context/chunk functions unchanged:",
        protected_green,
    )

    if not protected_green:
        print(
            "P1-07C1B4: ABORT — protected production functions changed."
        )
        return 2

    print()
    print("3. PRE-WRITE TEMP-CANDIDATE FULL CORPUS DIFFERENTIAL")
    print("-" * 120)

    candidate_bytes = patched.replace(
        "\n",
        style,
    ).encode(
        "utf-8"
    )

    CANDIDATE.write_bytes(
        candidate_bytes
    )

    try:
        candidate_module = (
            load_module_from_path(
                CANDIDATE,
                "p1_07c1b4_candidate_chunking",
            )
        )

        heading_diff = (
            differential_heading_audit(
                candidate_module,
                expected_inputs,
            )
        )

        context_audit = (
            all_contexts_audit(
                candidate_module,
                expected_inputs,
            )
        )

        controls = (
            control_audit(
                candidate_module
            )
        )

        print(
            "heading differential:",
            heading_diff,
        )
        print(
            "all-256 context audit:",
            context_audit,
        )
        print(
            "controls:",
            controls,
        )

        candidate_green = (
            heading_diff[
                "green"
            ]
            and context_audit[
                "green"
            ]
            and controls[
                "green"
            ]
        )

        print(
            "pre-write candidate behavioral GREEN:",
            candidate_green,
        )

        if not candidate_green:
            print(
                "P1-07C1B4: ABORT — candidate behavior is not GREEN; "
                "production remains untouched."
            )

            write_evidence(
                {
                    "phase":
                        "P1-07C1B4",
                    "status":
                        "CANDIDATE_RED",
                    "production_written":
                        False,
                    "heading_differential":
                        heading_diff,
                    "context_audit":
                        context_audit,
                    "controls":
                        controls,
                }
            )
            return 2
    except Exception:
        # Preserve candidate on failure for diagnosis.
        raise

    # Candidate fully validated; remove the ephemeral file before production
    # transaction. A later failure cannot confuse it with production evidence.
    CANDIDATE.unlink()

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
            "P1-07C1B4: ABORT — backup hash mismatch before production write."
        )
        return 2

    tmp = TARGET.with_suffix(
        TARGET.suffix
        + ".p1_07c1b4.tmp"
    )

    if tmp.exists():
        print(
            "P1-07C1B4: ABORT — production temp already exists:"
        )
        print(
            tmp
        )
        return 2

    tmp.write_bytes(
        candidate_bytes
    )

    compile(
        normalize_newlines(
            tmp.read_text(
                encoding="utf-8"
            )
        ),
        str(
            TARGET
        ),
        "exec",
    )

    tmp.replace(
        TARGET
    )

    post_hash = digest(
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
        post_hash,
    )

    if post_hash == (
        EXPECTED_HASHES[
            "modules/chunking.py"
        ]
    ):
        print(
            "P1-07C1B4: ABORT — production hash did not change."
        )
        return 2

    print()
    print("5. POST-WRITE ACTUAL-PRODUCTION CERTIFICATION")
    print("-" * 120)

    production_source = (
        normalize_newlines(
            TARGET.read_text(
                encoding="utf-8"
            )
        )
    )

    production_nodes = (
        top_level_nodes(
            production_source
        )
    )

    production_anon = (
        anonymous_top_level_dump(
            production_source
        )
    )

    production_changed_named = sorted(
        key
        for key in before_nodes
        if before_nodes[
            key
        ] != production_nodes[
            key
        ]
    )

    post_isolation_green = (
        set(
            before_nodes
        )
        == set(
            production_nodes
        )
        and production_changed_named
        == [
            TARGET_FUNCTION_KEY
        ]
        and before_anon
        == production_anon
    )

    print(
        "post-write changed named AST nodes:",
        production_changed_named,
    )
    print(
        "post-write anonymous top-level unchanged:",
        before_anon
        == production_anon,
    )
    print(
        "post-write patch isolation GREEN:",
        post_isolation_green,
    )

    production_module = (
        load_module_from_path(
            TARGET,
            "p1_07c1b4_actual_production_chunking",
        )
    )

    post_heading_diff = (
        differential_heading_audit(
            production_module,
            expected_inputs,
        )
    )

    post_context_audit = (
        all_contexts_audit(
            production_module,
            expected_inputs,
        )
    )

    post_controls = (
        control_audit(
            production_module
        )
    )

    print(
        "post-write heading differential:",
        post_heading_diff,
    )
    print(
        "post-write all-256 context audit:",
        post_context_audit,
    )
    print(
        "post-write controls:",
        post_controls,
    )

    semantic_green = (
        post_isolation_green
        and post_heading_diff[
            "green"
        ]
        and post_context_audit[
            "green"
        ]
        and post_controls[
            "green"
        ]
    )

    print(
        "post-write semantic GREEN:",
        semantic_green,
    )

    checks = {
        "frozen_prepatch_hashes_green":
            hashes_green,
        "b3_v2_clean_product_red_green":
            red_gate[
                "green"
            ],
        "sealed_stage3_inputs_green":
            input_gate[
                "green"
            ],
        "patch_isolated_to_strip_helper":
            isolation_green,
        "protected_parser_context_chunk_functions_unchanged":
            protected_green,
        "prewrite_7571_existing_parses_preserved_exact":
            (
                heading_diff[
                    "already_correct_preserved_exact"
                ]
                == EXPECTED_PREVIOUSLY_PARSEABLE
            ),
        "prewrite_142_failures_fixed":
            (
                heading_diff[
                    "previously_failing_now_fixed"
                ]
                == EXPECTED_PREVIOUSLY_UNPARSEABLE
                and heading_diff[
                    "still_failing_count"
                ]
                == 0
            ),
        "prewrite_all_7713_headings_green":
            heading_diff[
                "green"
            ],
        "prewrite_all_4580_contexts_green":
            context_audit[
                "green"
            ],
        "prewrite_controls_green":
            controls[
                "green"
            ],
        "backup_hash_exact":
            (
                backup_hash
                == EXPECTED_HASHES[
                    "modules/chunking.py"
                ]
            ),
        "postwrite_patch_isolation_green":
            post_isolation_green,
        "postwrite_7571_existing_parses_preserved_exact":
            (
                post_heading_diff[
                    "already_correct_preserved_exact"
                ]
                == EXPECTED_PREVIOUSLY_PARSEABLE
            ),
        "postwrite_142_failures_fixed":
            (
                post_heading_diff[
                    "previously_failing_now_fixed"
                ]
                == EXPECTED_PREVIOUSLY_UNPARSEABLE
                and post_heading_diff[
                    "still_failing_count"
                ]
                == 0
            ),
        "postwrite_all_7713_headings_green":
            post_heading_diff[
                "green"
            ],
        "postwrite_all_256_json_4580_contexts_green":
            post_context_audit[
                "green"
            ],
        "postwrite_normal_negative_controls_green":
            post_controls[
                "green"
            ],
        "guarded_patch_green":
            semantic_green,
    }

    failures = [
        name
        for name, passed in (
            checks.items()
        )
        if not passed
    ]

    print()
    print("6. RESULT")
    print("-" * 120)

    for name, passed in (
        checks.items()
    ):
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    payload = {
        "phase":
            "P1-07C1B4",
        "status":
            (
                "PATCH_APPLIED_GUARDED_GREEN"
                if not failures
                else "POST_WRITE_RED"
            ),
        "checks":
            checks,
        "failures":
            failures,
        "prepatch_chunking_sha256":
            EXPECTED_HASHES[
                "modules/chunking.py"
            ],
        "backup_chunking_sha256":
            backup_hash,
        "postpatch_chunking_sha256":
            post_hash,
        "changed_named_ast_nodes":
            production_changed_named,
        "prewrite_heading_differential":
            heading_diff,
        "prewrite_context_audit":
            context_audit,
        "prewrite_controls":
            controls,
        "postwrite_heading_differential":
            post_heading_diff,
        "postwrite_context_audit":
            post_context_audit,
        "postwrite_controls":
            post_controls,
        "production_code_modified":
            True,
        "modified_production_function_only":
            "_strip_stage3_heading_title",
        "structure_regex_modified":
            False,
        "metadata_id_identity_patch_preserved":
            True,
        "production_corpus_modified":
            False,
        "b2_worktree_modified":
            False,
        "failed_c1_forensic_worktree_modified":
            False,
        "external_network_used":
            False,
        "stage4_invoked":
            False,
    }

    write_evidence(
        payload
    )

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(
            ROOT
        ),
    )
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
        post_hash,
    )
    print(
        "Production code modified:",
        True,
    )
    print(
        "Modified production function only:",
        "_strip_stage3_heading_title",
    )
    print(
        "Structure regex modified:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    if failures:
        print(
            "P1-07C1B4: POST-WRITE RED — production write occurred but "
            "post-write certification failed; do not run full Stage 4 and "
            "do not silently restore/reset."
        )
        return 1

    print(
        "P1-07C1B4: PATCH APPLIED / GUARDED GREEN — only "
        "_strip_stage3_heading_title changed; all 7,571 previously-correct "
        "heading parses remain exactly identical, all 142 previously-failing "
        "headings now parse with the unchanged strict structure regex, and "
        "legal-address contexts build for all 4,580 Article objects across "
        "all 256 sealed Stage-3 JSON files. A distinct post-patch behavioral "
        "GREEN harness is still required before full Stage 4."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
