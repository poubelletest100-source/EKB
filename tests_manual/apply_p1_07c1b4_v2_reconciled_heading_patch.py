from __future__ import annotations

"""
P1-07C1B4 V2 — GUARDED PATCH WITH RECONCILED 290-HEADING ORACLE

V1 correctly aborted before production write because its differential contract
mistakenly treated 148 historical false-positive parses as regressions.

P1-07C1B4A independently proved:
- 7,713 total Stage-3 level headings
- 7,423 genuinely unaffected parses remain exact
- 142 current None values are corrected by the candidate
- 148 current non-None values are historical false-positive identifiers
- all 290 affected rows equal an independent source-prefix oracle
- candidate leaves zero unparseable headings
- candidate builds 4,580/4,580 Article contexts across 256 JSON documents

V2 preserves V1 and B4A as immutable evidence and applies the same bounded
production source change, but with the corrected differential contract.

ONLY _strip_stage3_heading_title() may change.
The strict structure regex, metadata.id identity patch, context builder,
legal-address extraction, chunking functions, imports and constants must remain
source-identical.

No Stage-4 chunk outputs are generated.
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

from modules import chunking as current_chunking


TARGET = ROOT / "modules" / "chunking.py"

BACKUP = (
    ROOT
    / "modules"
    / "chunking.py.p1_07c1b4v2_pre_patch.bak"
)

CANDIDATE = (
    ROOT
    / "tests_manual"
    / ".p1_07c1b4v2_chunking_candidate.py"
)

B2_WORKTREE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
    / "worktree_documents"
)

STAGE3_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3c"
    / "RECONCILED_STAGE3_JSON_SHA256SUMS.txt"
)

B3_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b3_v2"
    / "reconciled_structure_heading_clean_red.json"
)

B4_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b4"
    / "patch_evidence.json"
)

B4A_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b4a"
    / "false_positive_heading_anatomy.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b4_v2"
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
    "tests_manual/test_p1_07c1b3_reconciled_structure_heading_clean_red_v2.py":
        "4e80847494f73b314272a264516e65b126632501d2b2a6c7b4286b465d3de304",
    "tests_manual/apply_p1_07c1b4_structure_heading_suffix_patch.py":
        "45aa4633ed36a3f1b77a317f229f29230904cbd7e810485ac4ba4319e59810b7",
    "tests_manual/test_p1_07c1b4a_false_positive_heading_anatomy.py":
        "e41b909978865d9a98ffe041c2dd6942c2e41eb89e3c3dc3eff486c3ed920edc",
    "tests_manual/test_p1_07b3c/RECONCILED_STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_OBJECTS = 5174
EXPECTED_ARTICLES = 4580
EXPECTED_HEADINGS = 7713
EXPECTED_UNAFFECTED = 7423
EXPECTED_FIXED_NONE = 142
EXPECTED_FALSE_POSITIVE_CORRECTIONS = 148
EXPECTED_AFFECTED = 290

TARGET_FUNCTION_KEY = (
    "FunctionDef:_strip_stage3_heading_title"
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
    return sha256(path.read_bytes()).hexdigest()


def normalize_newlines(text: str) -> str:
    return (
        text
        .replace("\r\n", "\n")
        .replace("\r", "\n")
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


def load_module_from_path(
    path: Path,
    module_name: str,
):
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
            .replace("\\", "/")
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

    for relative, expected_hash in expected.items():
        path = B2_WORKTREE / Path(relative)

        if not path.is_file():
            missing.append(relative)
            continue

        if digest(path) != expected_hash:
            mismatches.append(relative)

    return {
        "entry_count":
            len(expected),
        "missing":
            sorted(missing),
        "mismatches":
            sorted(mismatches),
        "green":
            (
                len(expected)
                == EXPECTED_DOCUMENTS
                and not missing
                and not mismatches
            ),
    }


def evidence_gates() -> dict[str, Any]:
    if not all(
        path.is_file()
        for path in (
            B3_V2_EVIDENCE,
            B4_V1_EVIDENCE,
            B4A_EVIDENCE,
        )
    ):
        return {
            "green":
                False,
            "reason":
                "one or more evidence files missing",
        }

    b3 = load_json(B3_V2_EVIDENCE)
    b4 = load_json(B4_V1_EVIDENCE)
    b4a = load_json(B4A_EVIDENCE)

    b3_green = (
        b3.get("phase")
        == "P1-07C1B3-V2"
        and b3.get("status")
        == "CLEAN_PRODUCT_RED"
    )

    b4_diff = (
        b4.get(
            "heading_differential"
        )
        or {}
    )

    b4_green = (
        b4.get("phase")
        == "P1-07C1B4"
        and b4.get("status")
        == "CANDIDATE_RED"
        and b4.get(
            "production_written"
        )
        is False
        and b4_diff.get(
            "level_heading_count"
        )
        == EXPECTED_HEADINGS
        and b4_diff.get(
            "already_correct_preserved_exact"
        )
        == EXPECTED_UNAFFECTED
        and b4_diff.get(
            "previously_failing_now_fixed"
        )
        == EXPECTED_FIXED_NONE
        and b4_diff.get(
            "regression_count"
        )
        == EXPECTED_FALSE_POSITIVE_CORRECTIONS
        and b4_diff.get(
            "still_failing_count"
        )
        == 0
    )

    b4a_checks = (
        b4a.get(
            "checks"
        )
        or {}
    )

    b4a_green = (
        b4a.get("phase")
        == "P1-07C1B4A"
        and b4a.get("status")
        == "GREEN_DIAGNOSTIC"
        and bool(b4a_checks)
        and all(
            value is True
            for value in b4a_checks.values()
        )
        and b4a.get(
            "failures"
        )
        == []
        and (
            b4a.get(
                "inventory",
                {}
            ).get(
                "total_affected"
            )
            == EXPECTED_AFFECTED
        )
    )

    return {
        "green":
            (
                b3_green
                and b4_green
                and b4a_green
            ),
        "b3_v2":
            b3_green,
        "b4_v1_prewrite_abort":
            b4_green,
        "b4a_oracle":
            b4a_green,
    }


def balanced_single_parenthetical_suffix(
    value: str,
) -> bool:
    text = str(
        value
        or ""
    ).strip()

    if (
        len(text) < 2
        or not text.startswith("(")
        or not text.endswith(")")
    ):
        return False

    depth = 0

    for index, char in enumerate(text):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1

            if depth < 0:
                return False

        if (
            depth == 0
            and index != len(text) - 1
        ):
            return False

    return depth == 0


def source_prefix_oracle(
    module,
    raw: str,
) -> dict[str, Any]:
    text = str(
        raw
        or ""
    ).strip()

    if " : " not in text:
        return {
            "green":
                False,
        }

    left, right = text.split(
        " : ",
        1,
    )

    left = left.strip()
    right = right.strip()

    if not right:
        return {
            "green":
                False,
        }

    position = (
        left.casefold().rfind(
            right.casefold()
        )
    )

    if position < 0:
        return {
            "green":
                False,
        }

    prefix = left[
        : position
    ].rstrip()

    trailing = left[
        position + len(right):
    ].strip()

    if not balanced_single_parenthetical_suffix(
        trailing
    ):
        return {
            "green":
                False,
        }

    match = (
        module._STAGE3_STRUCTURE_HEADING_RE.match(
            prefix
        )
    )

    if match is None:
        return {
            "green":
                False,
        }

    kind = (
        module._canonical_stage3_structure_kind(
            match.group("kind")
        )
    )

    identifier = (
        module._normalize_stage3_structure_identifier(
            kind,
            match.group("identifier"),
        )
    )

    return {
        "green":
            True,
        "prefix":
            prefix,
        "parse":
            (
                kind,
                identifier,
            ),
    }


def collect_heading_rows(
    module,
    expected_inputs: dict[str, str],
) -> tuple[
    list[dict[str, Any]],
    int,
    int,
]:
    rows = []
    object_count = 0
    article_count = 0

    for relative in sorted(expected_inputs):
        path = B2_WORKTREE / Path(relative)
        payload = load_json(path)

        if not isinstance(
            payload,
            list,
        ):
            raise RuntimeError(
                f"Stage3 JSON not list: {path}"
            )

        document = path.parent.parent.name

        for object_index, obj in enumerate(payload):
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
                        str(key).strip()
                    )
                )

                if match is None:
                    continue

                raw_text = str(
                    raw
                    or ""
                )

                rows.append(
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
                            module._parse_stage3_structure_heading(
                                raw_text
                            ),
                    }
                )

    return (
        rows,
        object_count,
        article_count,
    )


def reconciled_differential(
    candidate_module,
    expected_inputs: dict[str, str],
) -> dict[str, Any]:
    (
        before,
        before_objects,
        before_articles,
    ) = collect_heading_rows(
        current_chunking,
        expected_inputs,
    )

    (
        after,
        after_objects,
        after_articles,
    ) = collect_heading_rows(
        candidate_module,
        expected_inputs,
    )

    if len(before) != len(after):
        raise RuntimeError(
            "Heading inventory cardinality changed."
        )

    unchanged = 0
    fixed_none = 0
    false_positive_corrections = 0
    still_none = []
    invalid_changes = []
    oracle_failures = []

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
            old_row[field]
            != new_row[field]
            for field in identity_fields
        ):
            raise RuntimeError(
                f"Heading identity mismatch at row {index}"
            )

        old_parse = old_row["parsed"]
        new_parse = new_row["parsed"]

        if new_parse is None:
            still_none.append(
                {
                    "row":
                        index,
                    **{
                        field:
                            old_row[field]
                        for field in identity_fields
                    },
                }
            )
            continue

        if old_parse == new_parse:
            unchanged += 1
            continue

        oracle = source_prefix_oracle(
            candidate_module,
            old_row["raw"],
        )

        if not (
            oracle.get("green")
            and new_parse
            == oracle.get("parse")
        ):
            oracle_failures.append(
                {
                    "row":
                        index,
                    "document":
                        old_row["document"],
                    "Article_number":
                        old_row["Article_number"],
                    "level":
                        old_row["level"],
                    "raw":
                        old_row["raw"],
                    "old_parse":
                        old_parse,
                    "new_parse":
                        new_parse,
                    "oracle":
                        oracle,
                }
            )
            continue

        if old_parse is None:
            fixed_none += 1
        else:
            false_positive_corrections += 1

    total = len(before)

    green = (
        before_objects
        == EXPECTED_OBJECTS
        and after_objects
        == EXPECTED_OBJECTS
        and before_articles
        == EXPECTED_ARTICLES
        and after_articles
        == EXPECTED_ARTICLES
        and total
        == EXPECTED_HEADINGS
        and unchanged
        == EXPECTED_UNAFFECTED
        and fixed_none
        == EXPECTED_FIXED_NONE
        and false_positive_corrections
        == EXPECTED_FALSE_POSITIVE_CORRECTIONS
        and not still_none
        and not invalid_changes
        and not oracle_failures
        and (
            unchanged
            + fixed_none
            + false_positive_corrections
            == total
        )
    )

    return {
        "object_count":
            before_objects,
        "article_count":
            before_articles,
        "level_heading_count":
            total,
        "unchanged_exact":
            unchanged,
        "fixed_from_none":
            fixed_none,
        "false_positive_corrections":
            false_positive_corrections,
        "total_oracle_corrections":
            (
                fixed_none
                + false_positive_corrections
            ),
        "still_none_count":
            len(still_none),
        "oracle_failure_count":
            len(oracle_failures),
        "invalid_change_count":
            len(invalid_changes),
        "still_none":
            still_none[:50],
        "oracle_failures":
            oracle_failures[:50],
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

    for relative in sorted(expected_inputs):
        path = B2_WORKTREE / Path(relative)
        payload = load_json(path)

        if not isinstance(
            payload,
            list,
        ):
            failures.append(
                {
                    "path":
                        relative,
                    "error":
                        "top-level JSON not list",
                }
            )
            continue

        document_count += 1
        object_count += len(payload)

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

        article_count += local_articles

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

        context_count += len(source_paths)

        if len(source_paths) != local_articles:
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
            len(failures),
        "failures":
            failures,
        "green":
            (
                document_count
                == EXPECTED_DOCUMENTS
                and object_count
                == EXPECTED_OBJECTS
                and article_count
                == EXPECTED_ARTICLES
                and context_count
                == EXPECTED_ARTICLES
                and not failures
            ),
    }


def controls_audit(
    module,
) -> dict[str, Any]:
    normal = []

    for raw, expected in NORMAL_CONTROLS.items():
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
                    list(expected),
                "actual":
                    (
                        list(actual)
                        if actual is not None
                        else None
                    ),
                "pass":
                    actual == expected,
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
        current_negative
        == candidate_negative
    )

    return {
        "normal":
            normal,
        "normal_green":
            all(
                row["pass"]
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
                    row["pass"]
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
        "P1-07C1B4 V2 — GUARDED PATCH WITH "
        "RECONCILED 290-HEADING ORACLE"
    )
    print("=" * 120)

    print()
    print("1. FROZEN PRE-PATCH / EVIDENCE GATES")
    print("-" * 120)

    hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = (
            digest(path)
            if path.is_file()
            else None
        )

        passed = (
            actual == expected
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

    evidence = evidence_gates()

    print(
        "evidence gates:",
        evidence,
    )

    if not (
        hashes_green
        and evidence["green"]
    ):
        print(
            "P1-07C1B4 V2: ABORT — frozen/evidence baseline changed."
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

    if not input_gate["green"]:
        print(
            "P1-07C1B4 V2: ABORT — Stage3 input seal changed."
        )
        return 2

    if BACKUP.exists():
        print(
            "P1-07C1B4 V2: ABORT — V2 backup already exists:"
        )
        print(BACKUP)
        return 2

    if CANDIDATE.exists():
        print(
            "P1-07C1B4 V2: ABORT — V2 candidate temp already exists:"
        )
        print(CANDIDATE)
        return 2

    raw = TARGET.read_bytes()
    style = newline_style(raw)

    source = normalize_newlines(
        raw.decode("utf-8")
    )

    old_normalized = normalize_newlines(
        OLD_FUNCTION
    )

    new_normalized = normalize_newlines(
        NEW_FUNCTION
    )

    print()
    print("2. SOURCE SHAPE / AST ISOLATION")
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
            "P1-07C1B4 V2: ABORT — exact pre-patch target shape not found once."
        )
        return 2

    before_nodes = top_level_nodes(source)
    before_anon = anonymous_top_level_dump(
        source
    )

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

    after_nodes = top_level_nodes(patched)
    after_anon = anonymous_top_level_dump(
        patched
    )

    changed_named = sorted(
        key
        for key in before_nodes
        if before_nodes[key]
        != after_nodes[key]
    )

    isolation_green = (
        set(before_nodes)
        == set(after_nodes)
        and changed_named
        == [
            TARGET_FUNCTION_KEY
        ]
        and before_anon
        == after_anon
    )

    protected = (
        "FunctionDef:_parse_stage3_structure_heading",
        "FunctionDef:_build_stage3_legal_address_contexts",
        "FunctionDef:_extract_stage3_legal_address_occurrences",
        "FunctionDef:chunk_document",
        "FunctionDef:chunk_json_file",
        "FunctionDef:chunk_all_json_files",
    )

    protected_green = all(
        before_nodes.get(key)
        == after_nodes.get(key)
        for key in protected
    )

    print(
        "changed named AST nodes:",
        changed_named,
    )
    print(
        "anonymous top-level unchanged:",
        before_anon
        == after_anon,
    )
    print(
        "patch isolation GREEN:",
        isolation_green,
    )
    print(
        "protected parser/context/chunk functions unchanged:",
        protected_green,
    )

    if not (
        isolation_green
        and protected_green
    ):
        print(
            "P1-07C1B4 V2: ABORT — patch isolation failed."
        )
        return 2

    print()
    print("3. PRE-WRITE V2 CANDIDATE CERTIFICATION")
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

    candidate_module = load_module_from_path(
        CANDIDATE,
        "p1_07c1b4v2_candidate_chunking",
    )

    diff = reconciled_differential(
        candidate_module,
        expected_inputs,
    )

    contexts = all_contexts_audit(
        candidate_module,
        expected_inputs,
    )

    controls = controls_audit(
        candidate_module
    )

    print(
        "reconciled heading differential:",
        diff,
    )
    print(
        "all-256 context audit:",
        contexts,
    )
    print(
        "controls:",
        controls,
    )

    candidate_green = (
        diff["green"]
        and contexts["green"]
        and controls["green"]
    )

    print(
        "pre-write V2 candidate GREEN:",
        candidate_green,
    )

    if not candidate_green:
        write_evidence(
            {
                "phase":
                    "P1-07C1B4-V2",
                "status":
                    "CANDIDATE_RED",
                "production_written":
                    False,
                "heading_differential":
                    diff,
                "context_audit":
                    contexts,
                "controls":
                    controls,
            }
        )

        print(
            "P1-07C1B4 V2: ABORT — candidate not GREEN; production untouched."
        )
        return 2

    CANDIDATE.unlink()

    print()
    print("4. BACKUP + ATOMIC PRODUCTION WRITE")
    print("-" * 120)

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    backup_hash = digest(BACKUP)

    if backup_hash != EXPECTED_HASHES[
        "modules/chunking.py"
    ]:
        print(
            "P1-07C1B4 V2: ABORT — backup hash mismatch."
        )
        return 2

    tmp = TARGET.with_suffix(
        TARGET.suffix
        + ".p1_07c1b4v2.tmp"
    )

    if tmp.exists():
        print(
            "P1-07C1B4 V2: ABORT — production temp already exists:"
        )
        print(tmp)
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
        str(TARGET),
        "exec",
    )

    tmp.replace(TARGET)

    post_hash = digest(TARGET)

    print(
        "backup:",
        BACKUP.relative_to(ROOT),
    )
    print(
        "backup SHA256:",
        backup_hash,
    )
    print(
        "production SHA256 after patch:",
        post_hash,
    )

    if post_hash == EXPECTED_HASHES[
        "modules/chunking.py"
    ]:
        print(
            "P1-07C1B4 V2: ABORT — production hash did not change."
        )
        return 2

    print()
    print("5. POST-WRITE ACTUAL PRODUCTION CERTIFICATION")
    print("-" * 120)

    production_source = normalize_newlines(
        TARGET.read_text(
            encoding="utf-8"
        )
    )

    production_nodes = top_level_nodes(
        production_source
    )

    production_anon = anonymous_top_level_dump(
        production_source
    )

    post_changed_named = sorted(
        key
        for key in before_nodes
        if before_nodes[key]
        != production_nodes[key]
    )

    post_isolation_green = (
        set(before_nodes)
        == set(production_nodes)
        and post_changed_named
        == [
            TARGET_FUNCTION_KEY
        ]
        and before_anon
        == production_anon
    )

    production_module = load_module_from_path(
        TARGET,
        "p1_07c1b4v2_actual_production_chunking",
    )

    post_diff = reconciled_differential(
        production_module,
        expected_inputs,
    )

    post_contexts = all_contexts_audit(
        production_module,
        expected_inputs,
    )

    post_controls = controls_audit(
        production_module
    )

    print(
        "post-write changed named AST nodes:",
        post_changed_named,
    )
    print(
        "post-write patch isolation GREEN:",
        post_isolation_green,
    )
    print(
        "post-write reconciled heading differential:",
        post_diff,
    )
    print(
        "post-write all-256 context audit:",
        post_contexts,
    )
    print(
        "post-write controls:",
        post_controls,
    )

    checks = {
        "frozen_prepatch_hashes_green":
            hashes_green,
        "evidence_chain_green":
            evidence["green"],
        "sealed_stage3_inputs_green":
            input_gate["green"],
        "patch_isolated_to_strip_helper":
            isolation_green,
        "protected_functions_unchanged":
            protected_green,
        "prewrite_7423_unaffected_exact":
            (
                diff["unchanged_exact"]
                == EXPECTED_UNAFFECTED
            ),
        "prewrite_142_none_fixed_by_oracle":
            (
                diff["fixed_from_none"]
                == EXPECTED_FIXED_NONE
            ),
        "prewrite_148_false_positives_corrected_by_oracle":
            (
                diff["false_positive_corrections"]
                == EXPECTED_FALSE_POSITIVE_CORRECTIONS
            ),
        "prewrite_290_total_oracle_corrections":
            (
                diff["total_oracle_corrections"]
                == EXPECTED_AFFECTED
            ),
        "prewrite_zero_unparseable_headings":
            (
                diff["still_none_count"]
                == 0
            ),
        "prewrite_all_7713_headings_reconciled_green":
            diff["green"],
        "prewrite_all_4580_contexts_green":
            contexts["green"],
        "prewrite_controls_green":
            controls["green"],
        "backup_hash_exact":
            (
                backup_hash
                == EXPECTED_HASHES[
                    "modules/chunking.py"
                ]
            ),
        "postwrite_patch_isolation_green":
            post_isolation_green,
        "postwrite_7423_unaffected_exact":
            (
                post_diff["unchanged_exact"]
                == EXPECTED_UNAFFECTED
            ),
        "postwrite_142_none_fixed_by_oracle":
            (
                post_diff["fixed_from_none"]
                == EXPECTED_FIXED_NONE
            ),
        "postwrite_148_false_positives_corrected_by_oracle":
            (
                post_diff["false_positive_corrections"]
                == EXPECTED_FALSE_POSITIVE_CORRECTIONS
            ),
        "postwrite_290_total_oracle_corrections":
            (
                post_diff["total_oracle_corrections"]
                == EXPECTED_AFFECTED
            ),
        "postwrite_zero_unparseable_headings":
            (
                post_diff["still_none_count"]
                == 0
            ),
        "postwrite_all_7713_headings_reconciled_green":
            post_diff["green"],
        "postwrite_all_256_json_4580_contexts_green":
            post_contexts["green"],
        "postwrite_controls_green":
            post_controls["green"],
        "guarded_patch_green":
            (
                post_isolation_green
                and post_diff["green"]
                and post_contexts["green"]
                and post_controls["green"]
            ),
    }

    failures = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    print()
    print("6. RESULT")
    print("-" * 120)

    for name, passed in checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    payload = {
        "phase":
            "P1-07C1B4-V2",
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
            post_changed_named,
        "prewrite_heading_differential":
            diff,
        "prewrite_context_audit":
            contexts,
        "prewrite_controls":
            controls,
        "postwrite_heading_differential":
            post_diff,
        "postwrite_context_audit":
            post_contexts,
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

    write_evidence(payload)

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(ROOT),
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
        "Structure regex modified:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    if failures:
        print(
            "P1-07C1B4 V2: POST-WRITE RED — do not run full Stage 4 "
            "and do not silently restore/reset."
        )
        return 1

    print(
        "P1-07C1B4 V2: PATCH APPLIED / GUARDED GREEN — only "
        "_strip_stage3_heading_title changed; 7,423 unaffected heading parses "
        "remain exact, 142 prior None values and 148 historical false-positive "
        "identifiers are corrected by the independent source-prefix oracle "
        "(290 total), all 7,713 headings now parse, and all 4,580 Article "
        "contexts build across the 256 sealed Stage-3 JSON files. A distinct "
        "post-patch behavioral GREEN harness is still required before full "
        "Stage 4."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
