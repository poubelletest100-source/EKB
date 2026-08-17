from __future__ import annotations

"""
P1-07C1B3 V2 — RECONCILED CLEAN RED:
STAGE-3 STRUCTURE HEADING TITLE + PARENTHETICAL LEGAL-BASIS SUFFIX

Why V2 exists
-------------
V1 correctly identified the root-cause family but incorrectly expected only
three unique failing raw headings. Its exhaustive sweep proved the real corpus
profile is:

- 256 Stage-3 JSON documents
- 5,174 Stage-3 objects
- 4,580 Article objects
- 7,713 persisted ``level N`` heading occurrences
- 142 currently unparseable occurrences
- 25 unique currently unparseable raw headings
- exactly 3 affected documents
    * 02013R0231-20240212: 115 occurrences / 19 unique raw headings
    * 02016R0438-20200401: 25 occurrences / 4 unique raw headings
    * 32017R0392: 2 occurrences / 2 unique raw headings
- kind distribution among failing occurrences:
    * SECTION: 117
    * CHAPTER: 25
- unique failing-kind distribution:
    * SECTION: 21
    * CHAPTER: 4

Every one of the 25 unique failing values has the SAME syntax family:

    <structure-kind><identifier><duplicated human title>
    <balanced parenthetical legal-basis suffix>
     : <same duplicated human title>

The current _strip_stage3_heading_title() only removes the duplicate title if
the left side ENDS with the title, so it leaves the legal-basis-bearing left
side intact and the strict structure regex cannot safely find the identifier.

Target production contract
--------------------------
Keep _STAGE3_STRUCTURE_HEADING_RE unchanged, including its word-boundary
safety. Change only the heading-title stripping behavior so that, when:

1. the right-side title appears at the end of the semantic title portion of
   the left side;
2. what follows it is one complete balanced parenthetical suffix;

the helper removes BOTH the duplicated title and the parenthetical suffix,
leaving only the structural label, e.g.:

    SECTION 1Calculation of assets under management
    (Article 3(2) of Directive 2011/61/EU)
     : Calculation of assets under management

becomes:

    SECTION 1

This V2 is READ-ONLY. It does not patch production and does not run Stage 4.
It also simulates the proposed stripping logic and proves that the UNCHANGED
production structure regex then parses all 142 failing occurrences.
"""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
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
}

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

C1B2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b2"
    / "post_patch_behavioral_green.json"
)

B3_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b3"
    / "structure_heading_legal_basis_clean_red.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b3_v2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "reconciled_structure_heading_clean_red.json"
)

EXPECTED_DOCUMENTS = 256
EXPECTED_OBJECTS = 5174
EXPECTED_ARTICLES = 4580
EXPECTED_LEVEL_HEADINGS = 7713
EXPECTED_UNPARSEABLE_OCCURRENCES = 142
EXPECTED_UNIQUE_UNPARSEABLE = 25

EXPECTED_FAILURES_BY_DOCUMENT = {
    "02013R0231-20240212":
        115,
    "02016R0438-20200401":
        25,
    "32017R0392":
        2,
}

EXPECTED_UNIQUE_FAILURES_BY_DOCUMENT = {
    "02013R0231-20240212":
        19,
    "02016R0438-20200401":
        4,
    "32017R0392":
        2,
}

EXPECTED_FAILURE_KIND_COUNTS = {
    "CHAPTER":
        25,
    "SECTION":
        117,
}

EXPECTED_UNIQUE_FAILURE_KIND_COUNTS = {
    "CHAPTER":
        4,
    "SECTION":
        21,
}

NORMAL_CONTROLS = {
    "PART ONE : GENERAL PROVISIONS":
        (
            "PART",
            "1",
        ),
    "TITLE II : PRUDENTIAL REQUIREMENTS":
        (
            "TITLE",
            "II",
        ),
    "CHAPTER 5A : Own funds":
        (
            "CHAPTER",
            "5A",
        ),
    "SECTION 3 : Credit assessments":
        (
            "SECTION",
            "3",
        ),
    "SUBSECTION 2 : General provisions":
        (
            "SUBSECTION",
            "2",
        ),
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


def c1b2_expected_red_gate() -> dict[str, Any]:
    if not C1B2_EVIDENCE.is_file():
        return {
            "green":
                False,
            "reason":
                "C1B2 evidence missing",
        }

    payload = load_json(
        C1B2_EVIDENCE
    )

    audit = (
        payload.get(
            "all_256_context_builder_audit"
        )
        or {}
    )

    failures = (
        audit.get(
            "failures"
        )
        or []
    )

    actual_paths = {
        str(
            row.get(
                "path",
                "",
            )
        ).replace(
            "\\",
            "/",
        )
        for row in failures
        if isinstance(
            row,
            dict,
        )
    }

    expected_paths = {
        (
            "02013R0231-20240212/json/"
            "02013R0231-20240212.json"
        ),
        (
            "02016R0438-20200401/json/"
            "02016R0438-20200401.json"
        ),
        (
            "32017R0392/json/"
            "32017R0392.json"
        ),
    }

    green = (
        payload.get("phase")
        == "P1-07C1B2"
        and payload.get("status")
        == "RED"
        and audit.get(
            "document_count"
        )
        == EXPECTED_DOCUMENTS
        and audit.get(
            "object_count"
        )
        == EXPECTED_OBJECTS
        and audit.get(
            "article_count"
        )
        == EXPECTED_ARTICLES
        and audit.get(
            "failure_count"
        )
        == 3
        and actual_paths
        == expected_paths
        and (
            payload.get(
                "aifmd_post_patch_behavior",
                {}
            ).get(
                "green"
            )
            is True
        )
    )

    return {
        "green":
            green,
        "status":
            payload.get(
                "status"
            ),
        "failure_count":
            audit.get(
                "failure_count"
            ),
        "failure_paths":
            sorted(
                actual_paths
            ),
        "aifmd_green":
            payload.get(
                "aifmd_post_patch_behavior",
                {}
            ).get(
                "green"
            ),
    }


def b3_v1_false_red_gate() -> dict[str, Any]:
    if not B3_V1_EVIDENCE.is_file():
        return {
            "green":
                False,
            "reason":
                "B3 V1 evidence missing",
        }

    payload = load_json(
        B3_V1_EVIDENCE
    )

    actual_doc_counts = {
        str(key):
            int(value)
        for key, value in (
            payload.get(
                "unparseable_document_counts",
                {}
            )
            or {}
        ).items()
    }

    green = (
        payload.get("phase")
        == "P1-07C1B3"
        and payload.get("status")
        == "HARNESS_FAILURE"
        and payload.get(
            "stage3_object_count"
        )
        == EXPECTED_OBJECTS
        and payload.get(
            "article_count"
        )
        == EXPECTED_ARTICLES
        and payload.get(
            "level_heading_occurrence_count"
        )
        == EXPECTED_LEVEL_HEADINGS
        and payload.get(
            "unparseable_occurrence_count"
        )
        == EXPECTED_UNPARSEABLE_OCCURRENCES
        and payload.get(
            "unique_unparseable_raw_count"
        )
        == EXPECTED_UNIQUE_UNPARSEABLE
        and actual_doc_counts
        == EXPECTED_FAILURES_BY_DOCUMENT
    )

    return {
        "green":
            green,
        "status":
            payload.get(
                "status"
            ),
        "level_heading_occurrence_count":
            payload.get(
                "level_heading_occurrence_count"
            ),
        "unparseable_occurrence_count":
            payload.get(
                "unparseable_occurrence_count"
            ),
        "unique_unparseable_raw_count":
            payload.get(
                "unique_unparseable_raw_count"
            ),
        "unparseable_document_counts":
            actual_doc_counts,
    }


def heading_kind(
    raw: str,
) -> str:
    match = re.match(
        r"^(PART|TITLE|CHAPTER|SECTION|SUB[\s-]*SECTION)\b",
        raw,
        flags=re.IGNORECASE,
    )

    if match is None:
        return ""

    kind = re.sub(
        r"[^A-Za-z]",
        "",
        match.group(1),
    ).upper()

    return (
        "SUBSECTION"
        if kind
        == "SUBSECTION"
        else kind
    )


def collect_heading_rows(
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
                f"Stage3 JSON is not a list: {path}"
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

            for key, raw in (
                metadata.items()
            ):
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

                parsed = (
                    chunking._parse_stage3_structure_heading(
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
                        "kind":
                            heading_kind(
                                raw_text
                            ),
                        "raw":
                            raw_text,
                        "current_stripped":
                            chunking._strip_stage3_heading_title(
                                raw_text
                            ),
                        "current_parsed":
                            (
                                list(
                                    parsed
                                )
                                if parsed is not None
                                else None
                            ),
                    }
                )

    return (
        rows,
        object_count,
        article_count,
    )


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


def analyze_failure_shape(
    raw: str,
) -> dict[str, Any]:
    if " : " not in raw:
        return {
            "has_stage3_separator":
                False,
            "green":
                False,
        }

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

    left_cf = (
        left.casefold()
    )
    right_cf = (
        right.casefold()
    )

    position = (
        left_cf.rfind(
            right_cf
        )
        if right
        else -1
    )

    before_title = (
        left[
            : position
        ].rstrip()
        if position >= 0
        else ""
    )

    trailing = (
        left[
            position
            + len(
                right
            ):
        ].strip()
        if position >= 0
        else ""
    )

    return {
        "has_stage3_separator":
            True,
        "right_title":
            right,
        "right_title_occurs_in_left":
            position >= 0,
        "left_endswith_right_title":
            bool(
                right
                and left_cf.endswith(
                    right_cf
                )
            ),
        "before_title":
            before_title,
        "trailing_after_duplicate_title":
            trailing,
        "trailing_is_one_balanced_parenthetical_suffix":
            balanced_single_parenthetical_suffix(
                trailing
            ),
        "green":
            (
                bool(
                    right
                )
                and position >= 0
                and not left_cf.endswith(
                    right_cf
                )
                and balanced_single_parenthetical_suffix(
                    trailing
                )
            ),
    }


def proposed_strip_stage3_heading_title(
    value: str,
) -> str:
    """
    Read-only prototype of the intended bounded production behavior.

    This intentionally preserves the current simple ``endswith`` behavior,
    then adds only the proven duplicated-title + balanced-parenthetical-suffix
    case.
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
            : len(
                left
            )
            - len(
                right
            )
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


def parse_with_existing_regex_after_proposed_strip(
    raw: str,
) -> tuple[
    str,
    tuple[str, str] | None,
]:
    stripped = (
        proposed_strip_stage3_heading_title(
            raw
        )
    )

    match = (
        chunking._STAGE3_STRUCTURE_HEADING_RE.match(
            stripped
        )
    )

    if match is None:
        return (
            stripped,
            None,
        )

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
        stripped,
        (
            kind,
            identifier,
        ),
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1B3 V2 — RECONCILED CLEAN RED: "
        "STAGE-3 STRUCTURE HEADING TITLE + "
        "PARENTHETICAL LEGAL-BASIS SUFFIX"
    )
    print("=" * 120)

    print()
    print("1. FROZEN POST-C1B / V1 EVIDENCE HASH GATES")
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

    c1b2_gate = (
        c1b2_expected_red_gate()
    )
    v1_gate = (
        b3_v1_false_red_gate()
    )

    print(
        "C1B2 exact three-document RED gate:",
        c1b2_gate[
            "green"
        ],
    )
    print(
        "C1B2 summary:",
        c1b2_gate,
    )
    print(
        "B3 V1 immutable false-red evidence gate:",
        v1_gate[
            "green"
        ],
    )
    print(
        "B3 V1 summary:",
        v1_gate,
    )

    if not (
        hashes_green
        and c1b2_gate[
            "green"
        ]
        and v1_gate[
            "green"
        ]
    ):
        print(
            "P1-07C1B3 V2: ABORT — frozen/evidence baseline changed."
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
        "Stage3 checksum entries:",
        input_gate[
            "entry_count"
        ],
    )
    print(
        "missing Stage3 JSON:",
        input_gate[
            "missing"
        ],
    )
    print(
        "Stage3 hash mismatches:",
        input_gate[
            "mismatches"
        ],
    )
    print(
        "sealed Stage3 input GREEN:",
        input_gate[
            "green"
        ],
    )

    if not input_gate[
        "green"
    ]:
        print(
            "P1-07C1B3 V2: ABORT — sealed Stage3 inputs changed."
        )
        return 2

    print()
    print("3. FULL 256-DOCUMENT CURRENT-PARSER INVENTORY")
    print("-" * 120)

    (
        heading_rows,
        object_count,
        article_count,
    ) = collect_heading_rows(
        expected_inputs
    )

    failing_rows = [
        row
        for row in heading_rows
        if row[
            "current_parsed"
        ] is None
    ]

    unique_failing_raw = sorted(
        {
            row[
                "raw"
            ]
            for row in failing_rows
        }
    )

    failures_by_document = Counter(
        row[
            "document"
        ]
        for row in failing_rows
    )

    unique_failures_by_document = {
        document:
            len(
                {
                    row[
                        "raw"
                    ]
                    for row in failing_rows
                    if row[
                        "document"
                    ]
                    == document
                }
            )
        for document in sorted(
            failures_by_document
        )
    }

    failure_kind_counts = Counter(
        row[
            "kind"
        ]
        for row in failing_rows
    )

    unique_failure_kind_counts = Counter(
        heading_kind(
            raw
        )
        for raw in unique_failing_raw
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
        "level-heading occurrences:",
        len(
            heading_rows
        ),
    )
    print(
        "unparseable heading occurrences:",
        len(
            failing_rows
        ),
    )
    print(
        "unique unparseable raw headings:",
        len(
            unique_failing_raw
        ),
    )
    print(
        "failures by document:",
        dict(
            sorted(
                failures_by_document.items()
            )
        ),
    )
    print(
        "unique failures by document:",
        unique_failures_by_document,
    )
    print(
        "failing kind counts:",
        dict(
            sorted(
                failure_kind_counts.items()
            )
        ),
    )
    print(
        "unique failing kind counts:",
        dict(
            sorted(
                unique_failure_kind_counts.items()
            )
        ),
    )

    exact_inventory = (
        object_count
        == EXPECTED_OBJECTS
        and article_count
        == EXPECTED_ARTICLES
        and len(
            heading_rows
        )
        == EXPECTED_LEVEL_HEADINGS
        and len(
            failing_rows
        )
        == EXPECTED_UNPARSEABLE_OCCURRENCES
        and len(
            unique_failing_raw
        )
        == EXPECTED_UNIQUE_UNPARSEABLE
        and dict(
            failures_by_document
        )
        == EXPECTED_FAILURES_BY_DOCUMENT
        and unique_failures_by_document
        == EXPECTED_UNIQUE_FAILURES_BY_DOCUMENT
        and dict(
            failure_kind_counts
        )
        == EXPECTED_FAILURE_KIND_COUNTS
        and dict(
            unique_failure_kind_counts
        )
        == EXPECTED_UNIQUE_FAILURE_KIND_COUNTS
    )

    print(
        "reconciled failure inventory exact:",
        exact_inventory,
    )

    print()
    print("4. ALL 25 UNIQUE FAILURES — ROOT-CAUSE FAMILY")
    print("-" * 120)

    shape_rows = []

    for ordinal, raw in enumerate(
        unique_failing_raw,
        start=1,
    ):
        shape = (
            analyze_failure_shape(
                raw
            )
        )

        shape_rows.append(
            {
                "ordinal":
                    ordinal,
                "kind":
                    heading_kind(
                        raw
                    ),
                "raw":
                    raw,
                **shape,
            }
        )

        print(
            f"[{ordinal:02d}] "
            f"{heading_kind(raw)} "
            f"green={shape['green']}"
        )
        print(
            "  raw:",
            repr(
                raw
            ),
        )
        print(
            "  duplicated title:",
            repr(
                shape.get(
                    "right_title"
                )
            ),
        )
        print(
            "  before title:",
            repr(
                shape.get(
                    "before_title"
                )
            ),
        )
        print(
            "  trailing:",
            repr(
                shape.get(
                    "trailing_after_duplicate_title"
                )
            ),
        )

    all_25_same_root_family = (
        len(
            shape_rows
        )
        == EXPECTED_UNIQUE_UNPARSEABLE
        and all(
            row[
                "green"
            ]
            for row in shape_rows
        )
    )

    print(
        "all 25 unique failures share exact root-cause family:",
        all_25_same_root_family,
    )

    print()
    print("5. READ-ONLY PROPOSED-STRIP DIFFERENTIAL")
    print("-" * 120)

    simulated_rows = []
    simulated_failures = []

    for raw in unique_failing_raw:
        (
            proposed_stripped,
            parsed,
        ) = (
            parse_with_existing_regex_after_proposed_strip(
                raw
            )
        )

        row = {
            "raw":
                raw,
            "current_stripped":
                chunking._strip_stage3_heading_title(
                    raw
                ),
            "proposed_stripped":
                proposed_stripped,
            "parsed_with_unchanged_production_regex":
                (
                    list(
                        parsed
                    )
                    if parsed is not None
                    else None
                ),
        }

        simulated_rows.append(
            row
        )

        if parsed is None:
            simulated_failures.append(
                raw
            )

    all_25_unique_parse_after_proposed_strip = (
        len(
            simulated_failures
        )
        == 0
        and len(
            simulated_rows
        )
        == EXPECTED_UNIQUE_UNPARSEABLE
    )

    print(
        "unique failing headings simulated:",
        len(
            simulated_rows
        ),
    )
    print(
        "unique headings still failing after proposed strip:",
        len(
            simulated_failures
        ),
    )
    print(
        "all 25 parse with unchanged production regex:",
        all_25_unique_parse_after_proposed_strip,
    )

    occurrence_simulated_failures = []

    for row in failing_rows:
        (
            proposed_stripped,
            parsed,
        ) = (
            parse_with_existing_regex_after_proposed_strip(
                row[
                    "raw"
                ]
            )
        )

        if parsed is None:
            occurrence_simulated_failures.append(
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
                    "proposed_stripped":
                        proposed_stripped,
                }
            )

    all_142_occurrences_parse_after_proposed_strip = (
        len(
            failing_rows
        )
        == EXPECTED_UNPARSEABLE_OCCURRENCES
        and not occurrence_simulated_failures
    )

    print(
        "all 142 failing occurrences parse after proposed strip:",
        all_142_occurrences_parse_after_proposed_strip,
    )

    print()
    print("6. NORMAL / NON-TARGET REGRESSION CONTROLS")
    print("-" * 120)

    normal_results = []

    for raw, expected_parse in (
        NORMAL_CONTROLS.items()
    ):
        current = (
            chunking._parse_stage3_structure_heading(
                raw
            )
        )

        proposed_stripped = (
            proposed_strip_stage3_heading_title(
                raw
            )
        )

        (
            _,
            simulated_parse,
        ) = (
            parse_with_existing_regex_after_proposed_strip(
                raw
            )
        )

        passed = (
            current
            == expected_parse
            and simulated_parse
            == expected_parse
        )

        normal_results.append(
            {
                "raw":
                    raw,
                "current":
                    (
                        list(
                            current
                        )
                        if current is not None
                        else None
                    ),
                "proposed_stripped":
                    proposed_stripped,
                "simulated_parse":
                    (
                        list(
                            simulated_parse
                        )
                        if simulated_parse is not None
                        else None
                    ),
                "expected":
                    list(
                        expected_parse
                    ),
                "pass":
                    passed,
            }
        )

        print(
            raw,
            "=> current",
            current,
            "/ simulated",
            simulated_parse,
            "PASS" if passed else "FAIL",
        )

    normal_controls_green = all(
        row[
            "pass"
        ]
        for row in normal_results
    )

    print(
        "normal controls unchanged:",
        normal_controls_green,
    )

    # A negative control: duplicated right text occurs in left, but trailing
    # text is NOT a balanced parenthetical suffix. Proposed behavior must not
    # strip it.
    negative_control = (
        "SECTION 9Synthetic title [not a legal-basis suffix] : "
        "Synthetic title"
    )

    negative_current = (
        chunking._strip_stage3_heading_title(
            negative_control
        )
    )

    negative_proposed = (
        proposed_strip_stage3_heading_title(
            negative_control
        )
    )

    negative_control_green = (
        negative_proposed
        == negative_current
    )

    print(
        "negative non-parenthetical control preserved:",
        negative_control_green,
    )
    print(
        "negative current:",
        repr(
            negative_current
        ),
    )
    print(
        "negative proposed:",
        repr(
            negative_proposed
        ),
    )

    print()
    print("7. FINAL CLEAN-RED RESULT")
    print("-" * 120)

    checks = {
        "frozen_post_c1b_hashes_green":
            hashes_green,
        "c1b2_three_document_red_evidence_green":
            c1b2_gate[
                "green"
            ],
        "b3_v1_false_red_evidence_preserved":
            v1_gate[
                "green"
            ],
        "sealed_stage3_inputs_green":
            input_gate[
                "green"
            ],
        "reconciled_inventory_7713_142_25_exact":
            exact_inventory,
        "affected_documents_exactly_3_with_115_25_2":
            dict(
                failures_by_document
            )
            == EXPECTED_FAILURES_BY_DOCUMENT,
        "unique_failure_distribution_19_4_2":
            unique_failures_by_document
            == EXPECTED_UNIQUE_FAILURES_BY_DOCUMENT,
        "failure_kinds_117_section_25_chapter":
            dict(
                failure_kind_counts
            )
            == EXPECTED_FAILURE_KIND_COUNTS,
        "all_25_unique_failures_same_root_family":
            all_25_same_root_family,
        "all_25_unique_parse_with_proposed_strip_and_unchanged_regex":
            all_25_unique_parse_after_proposed_strip,
        "all_142_occurrences_parse_with_proposed_strip_and_unchanged_regex":
            all_142_occurrences_parse_after_proposed_strip,
        "normal_heading_controls_unchanged":
            normal_controls_green,
        "negative_non_parenthetical_control_unchanged":
            negative_control_green,
        "production_target_contract_still_red":
            False,
    }

    clean_red = all(
        passed
        for name, passed in (
            checks.items()
        )
        if name
        != "production_target_contract_still_red"
    )

    for name, passed in (
        checks.items()
    ):
        if name == (
            "production_target_contract_still_red"
        ):
            print(
                f"{name}: RED_EXPECTED"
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
            "P1-07C1B3-V2",
        "status":
            (
                "CLEAN_PRODUCT_RED"
                if clean_red
                else "HARNESS_FAILURE"
            ),
        "checks":
            checks,
        "reconciled_inventory": {
            "documents":
                EXPECTED_DOCUMENTS,
            "stage3_objects":
                object_count,
            "article_objects":
                article_count,
            "level_heading_occurrences":
                len(
                    heading_rows
                ),
            "unparseable_occurrences":
                len(
                    failing_rows
                ),
            "unique_unparseable_raw":
                len(
                    unique_failing_raw
                ),
            "failure_counts_by_document":
                dict(
                    failures_by_document
                ),
            "unique_failure_counts_by_document":
                unique_failures_by_document,
            "failure_kind_counts":
                dict(
                    failure_kind_counts
                ),
            "unique_failure_kind_counts":
                dict(
                    unique_failure_kind_counts
                ),
        },
        "unique_failure_shapes":
            shape_rows,
        "proposed_strip_simulation":
            simulated_rows,
        "occurrence_simulation_failures":
            occurrence_simulated_failures,
        "normal_controls":
            normal_results,
        "negative_control": {
            "raw":
                negative_control,
            "current":
                negative_current,
            "proposed":
                negative_proposed,
            "preserved":
                negative_control_green,
        },
        "target_patch_contract": {
            "change_target":
                "_strip_stage3_heading_title only",
            "keep_structure_regex_unchanged":
                True,
            "keep_regex_word_boundary_unchanged":
                True,
            "recognize_duplicate_right_title_inside_left":
                True,
            "require_trailing_balanced_parenthetical_suffix":
                True,
            "remove_duplicate_title_and_suffix_to_leave_structure_label":
                True,
            "all_142_current_failures_must_parse":
                True,
            "all_256_context_builders_must_pass":
                True,
            "all_4580_articles_must_receive_context":
                True,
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
        "Production code modified:",
        False,
    )
    print(
        "Stage4 invoked:",
        False,
    )

    if not clean_red:
        print(
            "P1-07C1B3 V2: HARNESS FAILURE — the reconciled "
            "142/25 heading-parser RED profile was not reproduced exactly."
        )
        return 2

    print(
        "P1-07C1B3 V2: EXPECTED CLEAN PRODUCT RED — all 142 current "
        "heading-parser failures (25 unique values across exactly 3 acts) "
        "share one proven persisted Stage3 syntax family; a bounded change "
        "to _strip_stage3_heading_title alone is sufficient in read-only "
        "simulation for the unchanged strict structure regex to parse "
        "142/142, while normal and negative controls remain unchanged."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
