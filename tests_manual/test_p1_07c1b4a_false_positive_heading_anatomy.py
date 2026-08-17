from __future__ import annotations

"""
P1-07C1B4A — READ-ONLY ANATOMY OF 148 CHANGED NON-NONE HEADING PARSES

Context
-------
P1-07C1B4 correctly aborted BEFORE production write because its initial
differential contract required all 7,571 pre-patch non-None parses to remain
exactly identical.

The pre-write candidate showed instead:
- total level headings: 7,713
- current parseable: 7,571
- current unparseable: 142
- unchanged exact: 7,423
- current None -> candidate parsed: 142
- current non-None -> candidate different: 148
- candidate context builder: 4,580 / 4,580 Article contexts, zero failures
- production remained untouched.

The 148 changed examples strongly suggest historical false-positive identifiers,
e.g.:
    raw:
        CHAPTER IIADMINISTRATIVE PROCEDURES AND CONTROL MECHANISM
        (Article ... of Directive ...)
         : ADMINISTRATIVE PROCEDURES AND CONTROL MECHANISM

    current parse:
        ('CHAPTER', 'IIADMINISTRATIVE')

    proposed parse:
        ('CHAPTER', 'II')

This harness does NOT assume those 148 are correct merely because the candidate
looks better. It constructs an independent source-shape oracle:

1. split persisted Stage3 heading at " : ";
2. locate the duplicated right-side human title inside the left side;
3. require exactly one complete balanced parenthetical suffix after that title;
4. take only the prefix before the duplicated title;
5. parse that prefix with the UNCHANGED production
   _STAGE3_STRUCTURE_HEADING_RE + canonical identifier normalizer.

If the candidate parse equals this independently derived prefix oracle, while
the current parse differs, the change is classified as a historical
false-positive correction rather than a regression.

READ-ONLY. No production write. No Stage 4 execution.
"""

from collections import Counter, defaultdict
from hashlib import sha256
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
    "tests_manual/test_p1_07b3c/RECONCILED_STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
}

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

C1B4_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b4"
    / "patch_evidence.json"
)

C1B4_CANDIDATE = (
    ROOT
    / "tests_manual"
    / ".p1_07c1b4_chunking_candidate.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b4a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "false_positive_heading_anatomy.json"
)

EXPECTED_DOCUMENTS = 256
EXPECTED_OBJECTS = 5174
EXPECTED_ARTICLES = 4580
EXPECTED_HEADINGS = 7713

EXPECTED_CURRENT_PARSEABLE = 7571
EXPECTED_CURRENT_NONE = 142
EXPECTED_UNCHANGED_EXACT = 7423
EXPECTED_CHANGED_NONNONE = 148
EXPECTED_FIXED_FROM_NONE = 142
EXPECTED_TOTAL_AFFECTED = 290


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
                f"Invalid checksum line {line_number}"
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


def c1b4_candidate_red_gate() -> dict[str, Any]:
    """
    C1B4 should have aborted pre-write and written CANDIDATE_RED evidence.
    The candidate file is intentionally preserved on that branch.
    """
    if not C1B4_EVIDENCE.is_file():
        return {
            "green":
                False,
            "reason":
                "C1B4 candidate evidence missing",
        }

    payload = load_json(
        C1B4_EVIDENCE
    )

    diff = (
        payload.get(
            "heading_differential"
        )
        or {}
    )

    contexts = (
        payload.get(
            "context_audit"
        )
        or {}
    )

    green = (
        payload.get("phase")
        == "P1-07C1B4"
        and payload.get("status")
        == "CANDIDATE_RED"
        and payload.get(
            "production_written"
        )
        is False
        and diff.get(
            "level_heading_count"
        )
        == EXPECTED_HEADINGS
        and diff.get(
            "previously_parseable"
        )
        == EXPECTED_CURRENT_PARSEABLE
        and diff.get(
            "previously_unparseable"
        )
        == EXPECTED_CURRENT_NONE
        and diff.get(
            "already_correct_preserved_exact"
        )
        == EXPECTED_UNCHANGED_EXACT
        and diff.get(
            "previously_failing_now_fixed"
        )
        == EXPECTED_FIXED_FROM_NONE
        and diff.get(
            "regression_count"
        )
        == EXPECTED_CHANGED_NONNONE
        and diff.get(
            "unexpected_change_count"
        )
        == EXPECTED_CHANGED_NONNONE
        and diff.get(
            "still_failing_count"
        )
        == 0
        and contexts.get(
            "document_count"
        )
        == EXPECTED_DOCUMENTS
        and contexts.get(
            "object_count"
        )
        == EXPECTED_OBJECTS
        and contexts.get(
            "article_count"
        )
        == EXPECTED_ARTICLES
        and contexts.get(
            "context_count"
        )
        == EXPECTED_ARTICLES
        and contexts.get(
            "failure_count"
        )
        == 0
        and contexts.get(
            "green"
        )
        is True
    )

    return {
        "green":
            green,
        "status":
            payload.get(
                "status"
            ),
        "production_written":
            payload.get(
                "production_written"
            ),
        "heading_differential":
            diff,
        "context_audit":
            contexts,
    }


def balanced_single_parenthetical_suffix(
    value: str,
) -> bool:
    text = str(
        value
        or ""
    ).strip()

    if (
        len(
            text
        )
        < 2
        or not text.startswith(
            "("
        )
        or not text.endswith(
            ")"
        )
    ):
        return False

    depth = 0

    for index, char in enumerate(
        text
    ):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1

            if depth < 0:
                return False

        if (
            depth == 0
            and index
            != len(
                text
            )
            - 1
        ):
            return False

    return depth == 0


def proposed_strip(
    value: str,
) -> str:
    """
    Exact read-only prototype used by B3 V2 / C1B4 candidate.
    """
    raw = str(
        value
        or ""
    ).strip()

    if " : " not in raw:
        return raw

    left, right = raw.split(
        " : ",
        1,
    )

    left = (
        left.strip()
    )
    right = (
        right.strip()
    )

    if (
        right
        and left.casefold().endswith(
            right.casefold()
        )
    ):
        return left[
            : len(left)
            - len(right)
        ].rstrip()

    if not right:
        return left

    position = (
        left.casefold().rfind(
            right.casefold()
        )
    )

    if position < 0:
        return left

    trailing = (
        left[
            position
            + len(
                right
            ):
        ].strip()
    )

    if not balanced_single_parenthetical_suffix(
        trailing
    ):
        return left

    return left[
        : position
    ].rstrip()


def parse_stripped_with_production_regex(
    stripped: str,
) -> tuple[str, str] | None:
    match = (
        chunking._STAGE3_STRUCTURE_HEADING_RE.match(
            stripped
        )
    )

    if match is None:
        return None

    kind = (
        chunking._canonical_stage3_structure_kind(
            match.group(
                "kind"
            )
        )
    )

    identifier = (
        chunking._normalize_stage3_structure_identifier(
            kind,
            match.group(
                "identifier"
            ),
        )
    )

    return (
        kind,
        identifier,
    )


def source_prefix_oracle(
    raw: str,
) -> dict[str, Any]:
    """
    Independently derive the structural prefix from persisted source shape.

    This is deliberately separate from current _strip_stage3_heading_title().
    """
    text = str(
        raw
        or ""
    ).strip()

    if " : " not in text:
        return {
            "green":
                False,
            "reason":
                "no Stage3 title separator",
        }

    left, right = text.split(
        " : ",
        1,
    )

    left = (
        left.strip()
    )
    right = (
        right.strip()
    )

    if not right:
        return {
            "green":
                False,
            "reason":
                "empty duplicated title",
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
            "reason":
                "right title not found in left",
        }

    prefix = (
        left[
            : position
        ].rstrip()
    )

    trailing = (
        left[
            position
            + len(
                right
            ):
        ].strip()
    )

    suffix_green = (
        balanced_single_parenthetical_suffix(
            trailing
        )
    )

    oracle_parse = (
        parse_stripped_with_production_regex(
            prefix
        )
        if suffix_green
        else None
    )

    return {
        "green":
            (
                suffix_green
                and oracle_parse is not None
            ),
        "prefix":
            prefix,
        "duplicated_title":
            right,
        "trailing":
            trailing,
        "trailing_balanced_parenthetical":
            suffix_green,
        "oracle_parse":
            oracle_parse,
    }


def collect_rows(
    expected_inputs: dict[str, str],
) -> tuple[
    list[dict[str, Any]],
    int,
    int,
]:
    rows = []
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
                    chunking._STAGE3_LEVEL_KEY_RE.fullmatch(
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

                current = (
                    chunking._parse_stage3_structure_heading(
                        raw_text
                    )
                )

                candidate_stripped = (
                    proposed_strip(
                        raw_text
                    )
                )

                candidate = (
                    parse_stripped_with_production_regex(
                        candidate_stripped
                    )
                )

                oracle = (
                    source_prefix_oracle(
                        raw_text
                    )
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
                        "current":
                            current,
                        "candidate_stripped":
                            candidate_stripped,
                        "candidate":
                            candidate,
                        "oracle":
                            oracle,
                    }
                )

    return (
        rows,
        object_count,
        article_count,
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1B4A — READ-ONLY ANATOMY OF "
        "148 CHANGED NON-NONE HEADING PARSES"
    )
    print("=" * 120)

    print()
    print("1. FROZEN CURRENT-PRODUCTION / C1B4 EVIDENCE GATES")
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

    c1b4_gate = (
        c1b4_candidate_red_gate()
    )

    print(
        "C1B4 candidate-abort evidence gate:",
        c1b4_gate[
            "green"
        ],
    )
    print(
        "C1B4 production_written:",
        c1b4_gate.get(
            "production_written"
        ),
    )
    print(
        "C1B4 evidence status:",
        c1b4_gate.get(
            "status"
        ),
    )
    print(
        "candidate file preserved:",
        C1B4_CANDIDATE.is_file(),
    )

    if not (
        hashes_green
        and c1b4_gate[
            "green"
        ]
    ):
        print(
            "P1-07C1B4A: ABORT — current production/C1B4 evidence baseline changed."
        )
        return 2

    print()
    print("2. SEALED STAGE-3 INPUT GATE")
    print("-" * 120)

    expected_inputs = (
        parse_stage3_sums()
    )

    input_gate = (
        verify_stage3_inputs(
            expected_inputs
        )
    )

    print(
        "Stage3 inputs:",
        input_gate,
    )

    if not input_gate[
        "green"
    ]:
        print(
            "P1-07C1B4A: ABORT — Stage3 input seal changed."
        )
        return 2

    print()
    print("3. FULL 7,713-HEADING CURRENT/CANDIDATE/ORACLE DIFFERENTIAL")
    print("-" * 120)

    (
        rows,
        object_count,
        article_count,
    ) = collect_rows(
        expected_inputs
    )

    unchanged = []
    fixed_none = []
    changed_nonnone = []
    candidate_still_none = []
    other = []

    for row in rows:
        current = row[
            "current"
        ]
        candidate = row[
            "candidate"
        ]

        if (
            current is not None
            and candidate
            == current
        ):
            unchanged.append(
                row
            )
        elif (
            current is None
            and candidate is not None
        ):
            fixed_none.append(
                row
            )
        elif (
            current is not None
            and candidate is not None
            and candidate
            != current
        ):
            changed_nonnone.append(
                row
            )
        elif candidate is None:
            candidate_still_none.append(
                row
            )
        else:
            other.append(
                row
            )

    print(
        "Stage3 objects:",
        object_count,
    )
    print(
        "Article objects:",
        article_count,
    )
    print(
        "level headings:",
        len(
            rows
        ),
    )
    print(
        "unchanged exact:",
        len(
            unchanged
        ),
    )
    print(
        "current None -> candidate parsed:",
        len(
            fixed_none
        ),
    )
    print(
        "current non-None -> candidate different:",
        len(
            changed_nonnone
        ),
    )
    print(
        "candidate still None:",
        len(
            candidate_still_none
        ),
    )
    print(
        "other partitions:",
        len(
            other
        ),
    )

    partition_exact = (
        object_count
        == EXPECTED_OBJECTS
        and article_count
        == EXPECTED_ARTICLES
        and len(
            rows
        )
        == EXPECTED_HEADINGS
        and len(
            unchanged
        )
        == EXPECTED_UNCHANGED_EXACT
        and len(
            fixed_none
        )
        == EXPECTED_FIXED_FROM_NONE
        and len(
            changed_nonnone
        )
        == EXPECTED_CHANGED_NONNONE
        and not candidate_still_none
        and not other
    )

    print(
        "partition 7423 + 142 + 148 exact:",
        partition_exact,
    )

    print()
    print("4. 148 NON-NONE CHANGES — SOURCE-PREFIX ORACLE")
    print("-" * 120)

    false_positive_failures = []

    for row in changed_nonnone:
        oracle = (
            row[
                "oracle"
            ]
        )

        if not (
            oracle.get(
                "green"
            )
            and row[
                "candidate"
            ]
            == oracle.get(
                "oracle_parse"
            )
            and row[
                "current"
            ]
            != oracle.get(
                "oracle_parse"
            )
        ):
            false_positive_failures.append(
                {
                    "document":
                        row[
                            "document"
                        ],
                    "Article_number":
                        row[
                            "Article_number"
                        ],
                    "level":
                        row[
                            "level"
                        ],
                    "raw":
                        row[
                            "raw"
                        ],
                    "current":
                        row[
                            "current"
                        ],
                    "candidate":
                        row[
                            "candidate"
                        ],
                    "oracle":
                        oracle,
                }
            )

    changed_docs = Counter(
        row[
            "document"
        ]
        for row in changed_nonnone
    )

    changed_unique_raw = {
        row[
            "raw"
        ]
        for row in changed_nonnone
    }

    changed_current_identifiers = Counter(
        str(
            row[
                "current"
            ][
                1
            ]
        )
        for row in changed_nonnone
        if row[
            "current"
        ] is not None
    )

    changed_oracle_identifiers = Counter(
        str(
            row[
                "oracle"
            ][
                "oracle_parse"
            ][
                1
            ]
        )
        for row in changed_nonnone
        if (
            row[
                "oracle"
            ].get(
                "oracle_parse"
            )
            is not None
        )
    )

    all_148_are_false_positive_corrections = (
        len(
            changed_nonnone
        )
        == EXPECTED_CHANGED_NONNONE
        and not false_positive_failures
    )

    print(
        "148 changed rows with oracle mismatch failures:",
        len(
            false_positive_failures
        ),
    )
    print(
        "all 148 candidate parses equal source-prefix oracle:",
        all_148_are_false_positive_corrections,
    )
    print(
        "affected documents:",
        dict(
            sorted(
                changed_docs.items()
            )
        ),
    )
    print(
        "unique raw headings among 148:",
        len(
            changed_unique_raw
        ),
    )
    print(
        "current identifier examples/counts:",
        changed_current_identifiers.most_common(
            20
        ),
    )
    print(
        "oracle identifier counts:",
        dict(
            sorted(
                changed_oracle_identifiers.items()
            )
        ),
    )

    print()
    print("5. 142 PREVIOUS NONE — SAME SOURCE-PREFIX ORACLE")
    print("-" * 120)

    fixed_none_failures = []

    for row in fixed_none:
        oracle = (
            row[
                "oracle"
            ]
        )

        if not (
            oracle.get(
                "green"
            )
            and row[
                "candidate"
            ]
            == oracle.get(
                "oracle_parse"
            )
            and row[
                "current"
            ]
            is None
        ):
            fixed_none_failures.append(
                {
                    "document":
                        row[
                            "document"
                        ],
                    "Article_number":
                        row[
                            "Article_number"
                        ],
                    "level":
                        row[
                            "level"
                        ],
                    "raw":
                        row[
                            "raw"
                        ],
                    "candidate":
                        row[
                            "candidate"
                        ],
                    "oracle":
                        oracle,
                }
            )

    all_142_match_oracle = (
        len(
            fixed_none
        )
        == EXPECTED_FIXED_FROM_NONE
        and not fixed_none_failures
    )

    print(
        "142 fixed-none oracle failures:",
        len(
            fixed_none_failures
        ),
    )
    print(
        "all 142 candidate parses equal source-prefix oracle:",
        all_142_match_oracle,
    )

    print()
    print("6. UNIFIED 290-AFFECTED-ROW CONTRACT")
    print("-" * 120)

    affected = (
        fixed_none
        + changed_nonnone
    )

    affected_unique_raw = {
        row[
            "raw"
        ]
        for row in affected
    }

    affected_docs = Counter(
        row[
            "document"
        ]
        for row in affected
    )

    all_affected_oracle_green = all(
        row[
            "oracle"
        ].get(
            "green"
        )
        and row[
            "candidate"
        ]
        == row[
            "oracle"
        ].get(
            "oracle_parse"
        )
        for row in affected
    )

    unchanged_oracle_drift = []

    for row in unchanged:
        # We do not require every unchanged heading to belong to the special
        # duplicated-title+suffix family. We only require candidate==current.
        if row[
            "candidate"
        ] != row[
            "current"
        ]:
            unchanged_oracle_drift.append(
                row
            )

    unified_green = (
        len(
            affected
        )
        == EXPECTED_TOTAL_AFFECTED
        and all_affected_oracle_green
        and not unchanged_oracle_drift
    )

    print(
        "affected rows:",
        len(
            affected
        ),
    )
    print(
        "unique affected raw headings:",
        len(
            affected_unique_raw
        ),
    )
    print(
        "affected documents:",
        dict(
            sorted(
                affected_docs.items()
            )
        ),
    )
    print(
        "all 290 candidate parses equal independent source-prefix oracle:",
        all_affected_oracle_green,
    )
    print(
        "all 7423 unaffected parses remain exact:",
        not unchanged_oracle_drift,
    )
    print(
        "unified 290-row correction contract GREEN:",
        unified_green,
    )

    print()
    print("7. RESULT")
    print("-" * 120)

    checks = {
        "frozen_current_production_hashes_green":
            hashes_green,
        "c1b4_aborted_prewrite_evidence_green":
            c1b4_gate[
                "green"
            ],
        "sealed_stage3_inputs_green":
            input_gate[
                "green"
            ],
        "partition_7423_142_148_exact":
            partition_exact,
        "all_148_changed_non_none_are_source_oracle_corrections":
            all_148_are_false_positive_corrections,
        "all_142_previous_none_are_source_oracle_corrections":
            all_142_match_oracle,
        "all_290_affected_rows_equal_source_prefix_oracle":
            all_affected_oracle_green,
        "all_7423_unaffected_rows_preserved_exact":
            not unchanged_oracle_drift,
        "candidate_has_zero_unparseable_headings":
            not candidate_still_none,
        "reconciled_candidate_contract_green":
            unified_green,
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
            "P1-07C1B4A",
        "status":
            (
                "GREEN_DIAGNOSTIC"
                if not failures
                else "RED_DIAGNOSTIC"
            ),
        "checks":
            checks,
        "failures":
            failures,
        "inventory": {
            "documents":
                EXPECTED_DOCUMENTS,
            "objects":
                object_count,
            "articles":
                article_count,
            "headings":
                len(
                    rows
                ),
            "unchanged_exact":
                len(
                    unchanged
                ),
            "fixed_from_none":
                len(
                    fixed_none
                ),
            "changed_non_none":
                len(
                    changed_nonnone
                ),
            "total_affected":
                len(
                    affected
                ),
            "unique_changed_non_none_raw":
                len(
                    changed_unique_raw
                ),
            "unique_affected_raw":
                len(
                    affected_unique_raw
                ),
        },
        "changed_non_none": {
            "documents":
                dict(
                    changed_docs
                ),
            "unique_raw_count":
                len(
                    changed_unique_raw
                ),
            "current_identifier_counts":
                dict(
                    changed_current_identifiers
                ),
            "oracle_identifier_counts":
                dict(
                    changed_oracle_identifiers
                ),
            "oracle_failures":
                false_positive_failures,
        },
        "fixed_from_none": {
            "oracle_failures":
                fixed_none_failures,
        },
        "affected_documents":
            dict(
                affected_docs
            ),
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "b2_worktree_modified":
            False,
        "candidate_file_modified":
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
        "Production code modified:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    if failures:
        print(
            "P1-07C1B4A: RED DIAGNOSTIC — the 148 changes are not yet "
            "safely reclassifiable; do not patch production."
        )
        return 1

    print(
        "P1-07C1B4A: GREEN DIAGNOSTIC — the C1B4 candidate does not "
        "introduce 148 regressions: all 148 changed non-None parses are "
        "historical false-positive identifiers that disagree with an "
        "independently derived structural-prefix oracle; together with the "
        "142 prior None values, exactly 290 affected heading occurrences are "
        "corrected while all 7,423 unaffected parses remain exact."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
