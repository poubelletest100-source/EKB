from __future__ import annotations

"""
P1-07C1B5 — INDEPENDENT READ-ONLY POST-PATCH BEHAVIORAL GREEN

Purpose
-------
Independently certify the already-applied P1-07C1B4 V2 production patch before
any new full Stage-4 execution.

The current production contract is:

- modules/chunking.py SHA256 is the exact post-B4-V2 value.
- the pre-B4-V2 backup is the exact prior production value.
- only _strip_stage3_heading_title changed from that backup.
- the strict structure regex and all parser/context/chunk functions are
  source-identical to the backup.
- across the 256 sealed Stage-3 JSON files / 7,713 persisted level headings:
    * 7,423 parses are exactly unchanged;
    * 142 historical None parses are corrected;
    * 148 historical false-positive non-None parses are corrected;
    * all 290 changed parses equal an independently derived source-prefix
      oracle;
    * 0 headings remain unparseable.
- all 4,580 Article objects build legal-address contexts.
- the earlier metadata.id identity repair remains active:
    * both legitimate AIFMD 069A Articles pass together;
    * duplicate metadata.id is rejected;
    * missing metadata.id is rejected.
- sealed Stage-3 source JSON is byte-identical.
- the original failed C1 forensic worktree remains preserved.
- the aborted B4 V1 candidate remains preserved.
- the successful B4 V2 temporary candidate is absent.

This harness performs no production write and does not invoke Stage 4.
It writes only its own evidence JSON under tests_manual/test_p1_07c1b5.
"""


import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import types
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking as current_chunking


CURRENT = ROOT / "modules" / "chunking.py"

PRE_B4V2_BACKUP = (
    ROOT
    / "modules"
    / "chunking.py.p1_07c1b4v2_pre_patch.bak"
)

PRE_C1B_BACKUP = (
    ROOT
    / "modules"
    / "chunking.py.p1_07c1b_pre_patch.bak"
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

B4V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b4_v2"
    / "patch_evidence.json"
)

B4A_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b4a"
    / "false_positive_heading_anatomy.json"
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

B4_V1_CANDIDATE = (
    ROOT
    / "tests_manual"
    / ".p1_07c1b4_chunking_candidate.py"
)

B4_V2_CANDIDATE = (
    ROOT
    / "tests_manual"
    / ".p1_07c1b4v2_chunking_candidate.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b5"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "independent_post_patch_behavioral_green.json"
)

AIFMD_JSON = (
    B2_WORKTREE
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
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "modules/chunking.py.p1_07c1b4v2_pre_patch.bak":
        "4924ad3e0d888256af3072d1984ac4bf4c76bfb078822cb6c3db902aeabc795f",
    "modules/chunking.py.p1_07c1b_pre_patch.bak":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "tests_manual/test_p1_07b3c/RECONCILED_STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
    "tests_manual/test_p1_07c1b3_reconciled_structure_heading_clean_red_v2.py":
        "4e80847494f73b314272a264516e65b126632501d2b2a6c7b4286b465d3de304",
    "tests_manual/test_p1_07c1b4a_false_positive_heading_anatomy.py":
        "e41b909978865d9a98ffe041c2dd6942c2e41eb89e3c3dc3eff486c3ed920edc",
    "tests_manual/apply_p1_07c1b4_v2_reconciled_heading_patch.py":
        "7443e64997c687d59b82d27783e254598622615e7e3d56c65978bfa375ac0637",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_OBJECTS = 5174
EXPECTED_ARTICLES = 4580
EXPECTED_HEADINGS = 7713

EXPECTED_UNAFFECTED = 7423
EXPECTED_FIXED_NONE = 142
EXPECTED_FALSE_POSITIVE_CORRECTIONS = 148
EXPECTED_AFFECTED = 290
EXPECTED_UNIQUE_AFFECTED_RAW = 48

EXPECTED_AFFECTED_DOCUMENTS = {
    "02010L0043-20220801":
        43,
    "02013R0231-20240212":
        115,
    "02016R0438-20200401":
        25,
    "32017R0392":
        95,
    "32017R0394":
        12,
}

EXPECTED_FAILED_C1_PARTIAL_CHUNKS = 6

TARGET_FUNCTION = (
    "FunctionDef:_strip_stage3_heading_title"
)

IDENTITY_FUNCTION = (
    "FunctionDef:_build_stage3_legal_address_contexts"
)

PROTECTED_FUNCTIONS = (
    "FunctionDef:_parse_stage3_structure_heading",
    "FunctionDef:_build_stage3_legal_address_contexts",
    "FunctionDef:_extract_stage3_legal_address_occurrences",
    "FunctionDef:chunk_document",
    "FunctionDef:chunk_json_file",
    "FunctionDef:chunk_all_json_files",
)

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
    return (
        text
        .replace("\r\n", "\n")
        .replace("\r", "\n")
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


def load_module_from_source(
    path: Path,
    module_name: str,
):
    source = path.read_text(
        encoding="utf-8"
    )

    module = types.ModuleType(
        module_name
    )

    module.__file__ = str(path)
    module.__package__ = "modules"

    sys.modules[
        module_name
    ] = module

    exec(
        compile(
            source,
            str(path),
            "exec",
        ),
        module.__dict__,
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
            .replace("\\", "/")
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

        if digest(path) != expected_hash:
            mismatches.append(
                relative
            )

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


def evidence_gate() -> dict[str, Any]:
    if not (
        B4V2_EVIDENCE.is_file()
        and B4A_EVIDENCE.is_file()
    ):
        return {
            "green":
                False,
            "reason":
                "B4V2 or B4A evidence missing",
        }

    b4v2 = load_json(
        B4V2_EVIDENCE
    )

    b4a = load_json(
        B4A_EVIDENCE
    )

    b4v2_checks = (
        b4v2.get(
            "checks"
        )
        or {}
    )

    b4a_checks = (
        b4a.get(
            "checks"
        )
        or {}
    )

    b4v2_green = (
        b4v2.get("phase")
        == "P1-07C1B4-V2"
        and b4v2.get("status")
        == "PATCH_APPLIED_GUARDED_GREEN"
        and b4v2.get(
            "prepatch_chunking_sha256"
        )
        == EXPECTED_HASHES[
            "modules/chunking.py.p1_07c1b4v2_pre_patch.bak"
        ]
        and b4v2.get(
            "backup_chunking_sha256"
        )
        == EXPECTED_HASHES[
            "modules/chunking.py.p1_07c1b4v2_pre_patch.bak"
        ]
        and b4v2.get(
            "postpatch_chunking_sha256"
        )
        == EXPECTED_HASHES[
            "modules/chunking.py"
        ]
        and bool(
            b4v2_checks
        )
        and all(
            value is True
            for value in b4v2_checks.values()
        )
        and b4v2.get("failures")
        == []
        and b4v2.get(
            "modified_production_function_only"
        )
        == "_strip_stage3_heading_title"
        and b4v2.get(
            "structure_regex_modified"
        )
        is False
        and b4v2.get(
            "metadata_id_identity_patch_preserved"
        )
        is True
        and b4v2.get(
            "stage4_invoked"
        )
        is False
    )

    b4a_green = (
        b4a.get("phase")
        == "P1-07C1B4A"
        and b4a.get("status")
        == "GREEN_DIAGNOSTIC"
        and bool(
            b4a_checks
        )
        and all(
            value is True
            for value in b4a_checks.values()
        )
        and b4a.get("failures")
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
                b4v2_green
                and b4a_green
            ),
        "b4v2":
            b4v2_green,
        "b4a":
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


def independent_heading_differential(
    backup_module,
    current_module,
    expected_inputs: dict[str, str],
) -> dict[str, Any]:
    (
        before,
        before_objects,
        before_articles,
    ) = collect_heading_rows(
        backup_module,
        expected_inputs,
    )

    (
        after,
        after_objects,
        after_articles,
    ) = collect_heading_rows(
        current_module,
        expected_inputs,
    )

    if len(before) != len(after):
        raise RuntimeError(
            "Heading inventory size changed."
        )

    unchanged = 0
    fixed_none = 0
    false_positive_corrections = 0
    still_none = []
    oracle_failures = []
    identity_failures = []
    affected_docs = Counter()
    affected_raw = set()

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
            identity_failures.append(
                index
            )
            continue

        old_parse = old_row["parsed"]
        new_parse = new_row["parsed"]

        if new_parse is None:
            still_none.append(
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
                }
            )
            continue

        if new_parse == old_parse:
            unchanged += 1
            continue

        affected_docs[
            old_row["document"]
        ] += 1

        affected_raw.add(
            old_row["raw"]
        )

        oracle = source_prefix_oracle(
            current_module,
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
        "unique_affected_raw":
            len(affected_raw),
        "affected_documents":
            dict(
                sorted(
                    affected_docs.items()
                )
            ),
        "still_none_count":
            len(still_none),
        "oracle_failure_count":
            len(oracle_failures),
        "identity_failure_count":
            len(identity_failures),
        "still_none":
            still_none[:50],
        "oracle_failures":
            oracle_failures[:50],
        "green":
            (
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
                and (
                    fixed_none
                    + false_positive_corrections
                    == EXPECTED_AFFECTED
                )
                and len(affected_raw)
                == EXPECTED_UNIQUE_AFFECTED_RAW
                and dict(
                    affected_docs
                )
                == EXPECTED_AFFECTED_DOCUMENTS
                and not still_none
                and not oracle_failures
                and not identity_failures
            ),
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


def aifmd_identity_audit(
    module,
) -> dict[str, Any]:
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

    exact_collision = (
        len(rows) == 2
        and len(
            {
                row["metadata_id"]
                for row in rows
            }
        )
        == 2
    )

    if not exact_collision:
        return {
            "green":
                False,
            "reason":
                f"AIFMD 069A profile changed: {rows}",
        }

    source_paths, active_paths = (
        module._build_stage3_legal_address_contexts(
            docs,
            AIFMD_JSON,
        )
    )

    article_count = sum(
        1
        for doc in docs
        if (
            isinstance(doc, dict)
            and isinstance(
                doc.get(
                    "metadata",
                    {},
                ),
                dict,
            )
            and str(
                doc["metadata"].get(
                    "content_type",
                    "article",
                )
                or "article"
            ).strip().casefold()
            == "article"
        )
    )

    duplicate_docs = [
        (
            dict(doc)
            if isinstance(doc, dict)
            else doc
        )
        for doc in docs
    ]

    duplicate_index = rows[1]["index"]
    duplicate_doc = dict(
        duplicate_docs[
            duplicate_index
        ]
    )
    duplicate_metadata = dict(
        duplicate_doc["metadata"]
    )
    duplicate_metadata["id"] = (
        rows[0]["metadata_id"]
    )
    duplicate_doc["metadata"] = (
        duplicate_metadata
    )
    duplicate_docs[
        duplicate_index
    ] = duplicate_doc

    duplicate_rejected = False
    duplicate_error = ""

    try:
        module._build_stage3_legal_address_contexts(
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
            if isinstance(doc, dict)
            else doc
        )
        for doc in docs
    ]

    missing_index = rows[0]["index"]
    missing_doc = dict(
        missing_docs[
            missing_index
        ]
    )
    missing_metadata = dict(
        missing_doc["metadata"]
    )
    missing_metadata["id"] = ""
    missing_doc["metadata"] = (
        missing_metadata
    )
    missing_docs[
        missing_index
    ] = missing_doc

    missing_rejected = False
    missing_error = ""

    try:
        module._build_stage3_legal_address_contexts(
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
        "both_069A_pass":
            (
                len(source_paths)
                == article_count
            ),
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
                exact_collision
                and len(source_paths)
                == article_count
                and duplicate_rejected
                and missing_rejected
            ),
    }


def controls_audit(
    backup_module,
    current_module,
) -> dict[str, Any]:
    normal = []

    for raw, expected in (
        NORMAL_CONTROLS.items()
    ):
        before = (
            backup_module._parse_stage3_structure_heading(
                raw
            )
        )

        after = (
            current_module._parse_stage3_structure_heading(
                raw
            )
        )

        passed = (
            before == expected
            and after == expected
        )

        normal.append(
            {
                "raw":
                    raw,
                "expected":
                    list(expected),
                "backup":
                    (
                        list(before)
                        if before is not None
                        else None
                    ),
                "current":
                    (
                        list(after)
                        if after is not None
                        else None
                    ),
                "pass":
                    passed,
            }
        )

    negative_before = (
        backup_module._strip_stage3_heading_title(
            NEGATIVE_CONTROL
        )
    )

    negative_after = (
        current_module._strip_stage3_heading_title(
            NEGATIVE_CONTROL
        )
    )

    negative_green = (
        negative_before
        == negative_after
    )

    return {
        "normal":
            normal,
        "normal_green":
            all(
                row["pass"]
                for row in normal
            ),
        "negative_backup":
            negative_before,
        "negative_current":
            negative_after,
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


def forensic_state_audit() -> dict[str, Any]:
    partial_chunks = (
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

    return {
        "failed_c1_worktree_exists":
            FAILED_C1_WORKTREE.is_dir(),
        "failed_c1_partial_chunk_count":
            len(partial_chunks),
        "failed_c1_log_exists":
            FAILED_C1_LOG.is_file(),
        "b4_v1_candidate_preserved":
            B4_V1_CANDIDATE.is_file(),
        "b4_v2_candidate_absent":
            not B4_V2_CANDIDATE.exists(),
        "green":
            (
                FAILED_C1_WORKTREE.is_dir()
                and len(partial_chunks)
                == EXPECTED_FAILED_C1_PARTIAL_CHUNKS
                and FAILED_C1_LOG.is_file()
                and B4_V1_CANDIDATE.is_file()
                and not B4_V2_CANDIDATE.exists()
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1B5 — INDEPENDENT READ-ONLY POST-PATCH BEHAVIORAL GREEN"
    )
    print("=" * 120)

    print()
    print("1. FROZEN POST-PATCH HASH / EVIDENCE GATES")
    print("-" * 120)

    hashes_green = True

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

    evidence = evidence_gate()

    print(
        "B4V2/B4A evidence gate:",
        evidence,
    )

    if not (
        hashes_green
        and evidence["green"]
    ):
        print(
            "P1-07C1B5: ABORT — frozen post-patch/evidence baseline changed."
        )
        return 2

    print()
    print("2. BACKUP -> CURRENT AST ISOLATION")
    print("-" * 120)

    backup_source = normalize_newlines(
        PRE_B4V2_BACKUP.read_text(
            encoding="utf-8"
        )
    )

    current_source = normalize_newlines(
        CURRENT.read_text(
            encoding="utf-8"
        )
    )

    compile(
        backup_source,
        str(PRE_B4V2_BACKUP),
        "exec",
    )

    compile(
        current_source,
        str(CURRENT),
        "exec",
    )

    backup_nodes = top_level_nodes(
        backup_source
    )

    current_nodes = top_level_nodes(
        current_source
    )

    backup_anon = (
        anonymous_top_level_dump(
            backup_source
        )
    )

    current_anon = (
        anonymous_top_level_dump(
            current_source
        )
    )

    changed_named = sorted(
        key
        for key in backup_nodes
        if backup_nodes[key]
        != current_nodes[key]
    )

    node_sets_equal = (
        set(backup_nodes)
        == set(current_nodes)
    )

    anonymous_unchanged = (
        backup_anon
        == current_anon
    )

    protected_green = all(
        backup_nodes.get(key)
        == current_nodes.get(key)
        for key in PROTECTED_FUNCTIONS
    )

    identity_source = current_nodes.get(
        IDENTITY_FUNCTION,
        "",
    )

    identity_signals = {
        "seen_stage3_ids":
            "seen_stage3_ids"
            in identity_source,
        "missing_metadata_id_guard":
            "has no metadata.id."
            in identity_source,
        "duplicate_metadata_id_guard":
            (
                "Duplicate Stage3 metadata.id while building"
                in identity_source
            ),
        "old_seen_article_keys_absent":
            "seen_article_keys"
            not in identity_source,
        "old_article_key_absent":
            "article_key = ("
            not in identity_source,
    }

    isolation_green = (
        node_sets_equal
        and changed_named
        == [
            TARGET_FUNCTION
        ]
        and anonymous_unchanged
        and protected_green
        and all(
            identity_signals.values()
        )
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
        "protected functions unchanged:",
        protected_green,
    )
    print(
        "metadata.id identity signals:",
        identity_signals,
    )
    print(
        "patch isolation GREEN:",
        isolation_green,
    )

    if not isolation_green:
        print(
            "P1-07C1B5: ABORT — production diff is not the sealed B4V2 patch."
        )
        return 2

    print()
    print("3. SEALED STAGE-3 SOURCE INPUTS")
    print("-" * 120)

    expected_inputs = (
        parse_stage3_sums()
    )

    input_gate = (
        verify_stage3_inputs(
            expected_inputs
        )
    )

    b2_chunk_outputs = sorted(
        B2_WORKTREE.glob(
            "*/json/*_chunked.json"
        )
    )

    print(
        "Stage3 input gate:",
        input_gate,
    )
    print(
        "unexpected chunked files in B2 worktree:",
        len(b2_chunk_outputs),
    )

    inputs_green = (
        input_gate["green"]
        and not b2_chunk_outputs
    )

    print(
        "sealed B2 Stage3 inputs GREEN:",
        inputs_green,
    )

    if not inputs_green:
        print(
            "P1-07C1B5: ABORT — sealed Stage3 source worktree changed."
        )
        return 2

    print()
    print("4. INDEPENDENT 7,713-HEADING BACKUP/CURRENT DIFFERENTIAL")
    print("-" * 120)

    backup_module = load_module_from_source(
        PRE_B4V2_BACKUP,
        "p1_07c1b5_pre_b4v2_chunking",
    )

    diff = independent_heading_differential(
        backup_module,
        current_chunking,
        expected_inputs,
    )

    print(
        "heading differential:",
        diff,
    )

    print()
    print("5. ALL-256 CURRENT CONTEXT-BUILDER AUDIT")
    print("-" * 120)

    contexts = all_contexts_audit(
        current_chunking,
        expected_inputs,
    )

    print(
        "context audit:",
        contexts,
    )

    print()
    print("6. AIFMD metadata.id IDENTITY REGRESSION GATE")
    print("-" * 120)

    aifmd = aifmd_identity_audit(
        current_chunking
    )

    print(
        "AIFMD identity audit:",
        aifmd,
    )

    print()
    print("7. NORMAL / NEGATIVE CONTROLS")
    print("-" * 120)

    controls = controls_audit(
        backup_module,
        current_chunking,
    )

    print(
        "controls:",
        controls,
    )

    print()
    print("8. FORENSIC / IMMUTABLE RED STATE")
    print("-" * 120)

    forensic = forensic_state_audit()

    print(
        "forensic state:",
        forensic,
    )

    print()
    print("9. RESULT")
    print("-" * 120)

    checks = {
        "frozen_post_patch_hashes_green":
            hashes_green,
        "b4v2_b4a_evidence_chain_green":
            evidence["green"],
        "patch_isolated_to_strip_helper":
            isolation_green,
        "metadata_id_identity_patch_preserved":
            all(
                identity_signals.values()
            ),
        "sealed_stage3_inputs_256_exact":
            inputs_green,
        "heading_inventory_5174_4580_7713_exact":
            (
                diff["object_count"]
                == EXPECTED_OBJECTS
                and diff["article_count"]
                == EXPECTED_ARTICLES
                and diff["level_heading_count"]
                == EXPECTED_HEADINGS
            ),
        "7423_unaffected_parses_exact":
            (
                diff["unchanged_exact"]
                == EXPECTED_UNAFFECTED
            ),
        "142_prior_none_corrected":
            (
                diff["fixed_from_none"]
                == EXPECTED_FIXED_NONE
            ),
        "148_historical_false_positives_corrected":
            (
                diff[
                    "false_positive_corrections"
                ]
                == EXPECTED_FALSE_POSITIVE_CORRECTIONS
            ),
        "290_changes_match_independent_source_prefix_oracle":
            (
                diff[
                    "total_oracle_corrections"
                ]
                == EXPECTED_AFFECTED
                and diff[
                    "oracle_failure_count"
                ]
                == 0
            ),
        "affected_48_unique_raw_5_documents_exact":
            (
                diff[
                    "unique_affected_raw"
                ]
                == EXPECTED_UNIQUE_AFFECTED_RAW
                and diff[
                    "affected_documents"
                ]
                == EXPECTED_AFFECTED_DOCUMENTS
            ),
        "zero_unparseable_headings":
            diff[
                "still_none_count"
            ]
            == 0,
        "independent_heading_differential_green":
            diff["green"],
        "all_256_json_4580_contexts_green":
            contexts["green"],
        "aifmd_069A_metadata_id_identity_green":
            aifmd["green"],
        "normal_negative_controls_green":
            controls["green"],
        "prior_forensic_state_preserved":
            forensic["green"],
        "post_patch_behavioral_green":
            (
                diff["green"]
                and contexts["green"]
                and aifmd["green"]
                and controls["green"]
                and forensic["green"]
            ),
    }

    failures = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    for name, passed in checks.items():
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
            "P1-07C1B5",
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
        "current_chunking_sha256":
            digest(CURRENT),
        "pre_b4v2_backup_sha256":
            digest(PRE_B4V2_BACKUP),
        "pre_c1b_backup_sha256":
            digest(PRE_C1B_BACKUP),
        "changed_named_ast_nodes":
            changed_named,
        "metadata_id_identity_signals":
            identity_signals,
        "heading_differential":
            diff,
        "context_audit":
            contexts,
        "aifmd_identity_audit":
            aifmd,
        "controls":
            controls,
        "forensic_state":
            forensic,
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
        OUTPUT_JSON.relative_to(ROOT),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    if failures:
        print(
            "P1-07C1B5: RED — independent post-patch certification failed; "
            "do not rebuild or rerun full Stage 4."
        )
        return 1

    print(
        "P1-07C1B5: GREEN / INDEPENDENT POST-PATCH BEHAVIOR CERTIFIED — "
        "the current c5818451... production chunking.py differs from the "
        "pre-B4V2 backup only in _strip_stage3_heading_title; all 7,713 "
        "headings satisfy the reconciled 7,423 + 142 + 148 oracle, all 4,580 "
        "Article contexts build across 256 sealed Stage-3 JSON files, the "
        "AIFMD metadata.id identity repair remains enforced, and prior RED "
        "forensic evidence remains preserved. Full Stage 4 may now be rerun "
        "only in a new isolated worktree."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
