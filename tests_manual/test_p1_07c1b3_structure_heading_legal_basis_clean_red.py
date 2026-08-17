from __future__ import annotations

"""
P1-07C1B3 — CLEAN RED: STAGE-3 STRUCTURE HEADING TITLE + LEGAL-BASIS SUFFIX

Background
----------
C1B2 proved the metadata.id identity patch works, but the all-256 sweep exposed
three Stage-3 JSON files whose hierarchy headings cannot be parsed.

The three observed raw forms are:

1. SECTION 1Calculation of assets under management
   (Article 3(2) of Directive 2011/61/EU)
   : Calculation of assets under management

2. CHAPTER 1DEFINITIONS AND DETAILS OF THE WRITTEN CONTRACT
   (Article 22(2) of Directive 2009/65/EC)
   : DEFINITIONS AND DETAILS OF THE WRITTEN CONTRACT

3. SECTION 1Criteria justifying refusal of access
   (Articles 33(3), 49(3), 52(2) and 53(3) of Regulation (EU) No 909/2014)
   : Criteria justifying refusal of access

The persisted Stage-3 format duplicates the human title after the structural
label and then appends a parenthetical legal-basis note. The current
_strip_stage3_heading_title() only strips the duplicate title when the left
side ENDS with that title. Therefore it leaves:
    SECTION 1Calculation...(Article ...)
and _STAGE3_STRUCTURE_HEADING_RE cannot safely recover identifier "1".

Target contract
---------------
- preserve the strict structure regex;
- do NOT remove its word-boundary safety;
- teach _strip_stage3_heading_title() to recognize:
      <STRUCTURE LABEL><duplicated title><parenthetical suffix>
      " : " <duplicated title>
  and return only <STRUCTURE LABEL>;
- existing normal heading behavior must remain unchanged;
- the all-256 corpus must then have zero unparseable Stage-3 level headings.

This harness is READ-ONLY and intentionally CLEAN RED pre-patch.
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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "structure_heading_legal_basis_clean_red.json"
)

EXPECTED_DOCUMENTS = 256
EXPECTED_OBJECTS = 5174
EXPECTED_ARTICLES = 4580

EXPECTED_CASES = {
    (
        "02013R0231-20240212",
        "002",
        2,
        (
            "SECTION 1Calculation of assets under management"
            "(Article 3(2) of Directive 2011/61/EU) : "
            "Calculation of assets under management"
        ),
    ): (
        "SECTION",
        "1",
    ),
    (
        "02016R0438-20200401",
        "001",
        1,
        (
            "CHAPTER 1DEFINITIONS AND DETAILS OF THE WRITTEN CONTRACT"
            "(Article 22(2) of Directive 2009/65/EC) : "
            "DEFINITIONS AND DETAILS OF THE WRITTEN CONTRACT"
        ),
    ): (
        "CHAPTER",
        "1",
    ),
    (
        "32017R0392",
        "089",
        2,
        (
            "SECTION 1Criteria justifying refusal of access"
            "(Articles 33(3), 49(3), 52(2) and 53(3) "
            "of Regulation (EU) No 909/2014) : "
            "Criteria justifying refusal of access"
        ),
    ): (
        "SECTION",
        "1",
    ),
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


def stage3_inputs_green(
    expected: dict[str, str],
) -> bool:
    if len(
        expected
    ) != EXPECTED_DOCUMENTS:
        return False

    for relative, expected_hash in (
        expected.items()
    ):
        path = (
            B2_WORKTREE
            / Path(
                relative
            )
        )

        if not path.is_file():
            return False

        if digest(
            path
        ) != expected_hash:
            return False

    return True


def c1b2_expected_red_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not C1B2_EVIDENCE.is_file():
        return (
            False,
            {
                "reason":
                    "C1B2 evidence missing",
            },
        )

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

    gate = (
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

    return (
        gate,
        {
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
        },
    )


def all_level_heading_rows(
    expected: dict[str, str],
) -> tuple[
    list[dict[str, Any]],
    int,
    int,
]:
    rows = []
    object_count = 0
    article_count = 0

    for relative in sorted(
        expected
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

        for index, obj in enumerate(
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
                key_text = str(
                    key
                ).strip()

                match = (
                    chunking._STAGE3_LEVEL_KEY_RE.fullmatch(
                        key_text
                    )
                )

                if match is None:
                    continue

                level = int(
                    match.group(
                        "level"
                    )
                )

                raw_text = str(
                    raw
                    or ""
                )

                stripped = (
                    chunking._strip_stage3_heading_title(
                        raw_text
                    )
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
                            index,
                        "Article_number":
                            article_number,
                        "level":
                            level,
                        "raw":
                            raw_text,
                        "stripped":
                            stripped,
                        "parsed":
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


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1B3 — CLEAN RED: STAGE-3 STRUCTURE "
        "HEADING TITLE + LEGAL-BASIS SUFFIX"
    )
    print("=" * 120)

    print()
    print("1. FROZEN POST-C1B HASH / C1B2 RED GATES")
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

    c1b2_red, c1b2_summary = (
        c1b2_expected_red_gate()
    )

    print(
        "C1B2 exact three-heading RED gate:",
        c1b2_red,
    )
    print(
        "C1B2 summary:",
        c1b2_summary,
    )

    if not (
        hashes_green
        and c1b2_red
    ):
        print(
            "P1-07C1B3: ABORT — expected post-C1B baseline not established."
        )
        return 2

    print()
    print("2. SEALED STAGE-3 INPUT GATE")
    print("-" * 120)

    expected_inputs = (
        parse_stage3_sums()
    )

    inputs_green = (
        stage3_inputs_green(
            expected_inputs
        )
    )

    print(
        "Stage3 checksum entries:",
        len(
            expected_inputs
        ),
    )
    print(
        "Stage3 inputs SHA256 exact:",
        inputs_green,
    )

    if not inputs_green:
        print(
            "P1-07C1B3: ABORT — Stage3 input seal changed."
        )
        return 2

    print()
    print("3. FULL 256-DOCUMENT HEADING PARSE INVENTORY")
    print("-" * 120)

    (
        heading_rows,
        object_count,
        article_count,
    ) = all_level_heading_rows(
        expected_inputs
    )

    failing_rows = [
        row
        for row in heading_rows
        if row[
            "parsed"
        ] is None
    ]

    failing_raw_counts = Counter(
        row[
            "raw"
        ]
        for row in failing_rows
    )

    failing_doc_counts = Counter(
        row[
            "document"
        ]
        for row in failing_rows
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
            failing_raw_counts
        ),
    )
    print(
        "documents with unparseable headings:",
        dict(
            sorted(
                failing_doc_counts.items()
            )
        ),
    )

    for ordinal, row in enumerate(
        failing_rows,
        start=1,
    ):
        print()
        print(
            f"FAILURE {ordinal:03d}"
        )
        print(
            "document:",
            row[
                "document"
            ],
        )
        print(
            "Article_number:",
            row[
                "Article_number"
            ],
        )
        print(
            "level:",
            row[
                "level"
            ],
        )
        print(
            "raw:",
            repr(
                row[
                    "raw"
                ]
            ),
        )
        print(
            "stripped:",
            repr(
                row[
                    "stripped"
                ]
            ),
        )
        print(
            "parsed:",
            row[
                "parsed"
            ],
        )

    print()
    print("4. EXACT THREE SOURCE SHAPES")
    print("-" * 120)

    expected_case_results = []

    for (
        document,
        article,
        level,
        raw,
    ), expected_parse in (
        EXPECTED_CASES.items()
    ):
        matching = [
            row
            for row in heading_rows
            if (
                row[
                    "document"
                ]
                == document
                and row[
                    "Article_number"
                ]
                == article
                and row[
                    "level"
                ]
                == level
                and row[
                    "raw"
                ]
                == raw
            )
        ]

        current_parse = (
            chunking._parse_stage3_structure_heading(
                raw
            )
        )

        stripped = (
            chunking._strip_stage3_heading_title(
                raw
            )
        )

        row = {
            "document":
                document,
            "Article_number":
                article,
            "level":
                level,
            "raw":
                raw,
            "expected_parse":
                list(
                    expected_parse
                ),
            "matching_corpus_occurrences":
                len(
                    matching
                ),
            "current_stripped":
                stripped,
            "current_parse":
                (
                    list(
                        current_parse
                    )
                    if current_parse is not None
                    else None
                ),
            "red_expected":
                current_parse is None,
        }

        expected_case_results.append(
            row
        )

        print(
            row
        )

    exact_cases_red = all(
        row[
            "matching_corpus_occurrences"
        ] >= 1
        and row[
            "red_expected"
        ]
        for row in expected_case_results
    )

    print(
        "all three exact source shapes currently RED:",
        exact_cases_red,
    )

    print()
    print("5. NORMAL HEADING REGRESSION CONTROLS")
    print("-" * 120)

    normal_rows = []

    for raw, expected_parse in (
        NORMAL_CONTROLS.items()
    ):
        actual = (
            chunking._parse_stage3_structure_heading(
                raw
            )
        )

        passed = (
            actual
            == expected_parse
        )

        normal_rows.append(
            {
                "raw":
                    raw,
                "expected":
                    list(
                        expected_parse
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
                    passed,
            }
        )

        print(
            raw,
            "=>",
            actual,
            "PASS" if passed else "FAIL",
        )

    normal_controls_green = all(
        row[
            "pass"
        ]
        for row in normal_rows
    )

    print(
        "normal controls GREEN:",
        normal_controls_green,
    )

    print()
    print("6. ROOT-CAUSE SIGNALS")
    print("-" * 120)

    root_signals = []

    for row in expected_case_results:
        raw = row[
            "raw"
        ]

        left, right = raw.split(
            " : ",
            1,
        )

        right_cf = (
            right.strip()
            .casefold()
        )

        left_cf = (
            left.strip()
            .casefold()
        )

        title_pos = (
            left_cf.find(
                right_cf
            )
        )

        trailing = (
            left[
                title_pos
                + len(
                    right
                ):
            ].strip()
            if title_pos >= 0
            else ""
        )

        signal = {
            "document":
                row[
                    "document"
                ],
            "right_title_occurs_in_left":
                title_pos >= 0,
            "left_endswith_right_title":
                left_cf.endswith(
                    right_cf
                ),
            "trailing_after_duplicate_title":
                trailing,
            "trailing_is_parenthetical":
                (
                    trailing.startswith(
                        "("
                    )
                    and trailing.endswith(
                        ")"
                    )
                ),
        }

        root_signals.append(
            signal
        )

        print(
            signal
        )

    root_cause_exact = all(
        row[
            "right_title_occurs_in_left"
        ]
        and not row[
            "left_endswith_right_title"
        ]
        and row[
            "trailing_is_parenthetical"
        ]
        for row in root_signals
    )

    print(
        "root cause exact:",
        root_cause_exact,
    )

    print()
    print("7. RESULT")
    print("-" * 120)

    # The whole-corpus RED profile is intentionally not hard-coded to exactly
    # three occurrences because a repeated heading may occur on many Articles.
    # It IS hard-coded to exactly the three unique raw forms / three documents.
    unique_failure_raw = set(
        failing_raw_counts
    )

    expected_raw = {
        key[
            3
        ]
        for key in EXPECTED_CASES
    }

    expected_documents = {
        key[
            0
        ]
        for key in EXPECTED_CASES
    }

    corpus_failure_profile_exact = (
        object_count
        == EXPECTED_OBJECTS
        and article_count
        == EXPECTED_ARTICLES
        and len(
            failing_rows
        ) > 0
        and unique_failure_raw
        == expected_raw
        and set(
            failing_doc_counts
        )
        == expected_documents
    )

    clean_product_red = (
        hashes_green
        and c1b2_red
        and inputs_green
        and corpus_failure_profile_exact
        and exact_cases_red
        and normal_controls_green
        and root_cause_exact
    )

    checks = {
        "frozen_post_c1b_hashes_green":
            hashes_green,
        "c1b2_three_heading_failure_profile_green":
            c1b2_red,
        "sealed_stage3_inputs_green":
            inputs_green,
        "all_5174_objects_4580_articles_reconciled":
            (
                object_count
                == EXPECTED_OBJECTS
                and article_count
                == EXPECTED_ARTICLES
            ),
        "unparseable_headings_are_exactly_three_unique_known_shapes":
            corpus_failure_profile_exact,
        "all_three_exact_cases_currently_return_none":
            exact_cases_red,
        "normal_heading_controls_still_parse":
            normal_controls_green,
        "failure_is_duplicate_title_plus_parenthetical_suffix":
            root_cause_exact,
        "target_contract_all_corpus_headings_parse":
            False,
    }

    for name, passed in checks.items():
        if (
            name
            == "target_contract_all_corpus_headings_parse"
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
            "P1-07C1B3",
        "status":
            (
                "CLEAN_PRODUCT_RED"
                if clean_product_red
                else "HARNESS_FAILURE"
            ),
        "checks":
            checks,
        "stage3_object_count":
            object_count,
        "article_count":
            article_count,
        "level_heading_occurrence_count":
            len(
                heading_rows
            ),
        "unparseable_occurrence_count":
            len(
                failing_rows
            ),
        "unique_unparseable_raw_count":
            len(
                failing_raw_counts
            ),
        "unparseable_raw_counts":
            dict(
                failing_raw_counts
            ),
        "unparseable_document_counts":
            dict(
                failing_doc_counts
            ),
        "failing_rows":
            failing_rows,
        "exact_case_results":
            expected_case_results,
        "normal_controls":
            normal_rows,
        "root_cause_signals":
            root_signals,
        "target_contract": {
            "preserve_structure_regex_word_boundary":
                True,
            "strip_duplicate_title_before_parenthetical_legal_basis":
                True,
            "all_256_stage3_contexts_must_build":
                True,
            "all_4580_article_contexts_must_exist":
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

    if not clean_product_red:
        print(
            "P1-07C1B3: HARNESS FAILURE — expected heading-parser "
            "product RED was not reproduced exactly."
        )
        return 2

    print(
        "P1-07C1B3: EXPECTED CLEAN PRODUCT RED — the Stage-4 hierarchy "
        "parser fails only on the proven persisted heading shape where a "
        "duplicated human title is followed by a parenthetical legal-basis "
        "suffix before ' : <title>'; the strict structure regex should remain "
        "unchanged and the stripping helper must handle this source shape."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
