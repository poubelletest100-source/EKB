from __future__ import annotations

"""
P1-07C1D — READ-ONLY LEGAL-ADDRESS PAYLOAD FAILURE ANATOMY

Purpose
-------
Diagnose the ONLY failing invariant from P1-07C1C without rerunning Stage 4
and without modifying the preserved C1C worktree.

Frozen C1C facts:
- real Stage 4 executed 256/256 documents;
- 239,271 chunks;
- 5,118 non-empty Stage3 objects chunked;
- 56 empty preambles -> 0 chunks;
- structural/object/chunk provenance failures = 0;
- 29,515 legal-address occurrences attached;
- status counts:
    EXTERNAL_ACT 6,397
    RESOLVED    22,509
    UNRESOLVED     609
- C1C recorded 23,176 *failure rows* in occurrence auditing;
- Stage4 chunk checksum seal SHA256:
    be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0

Important
---------
23,176 is a count of invariant-violation rows, NOT necessarily a count of
distinct bad occurrences. One occurrence may violate multiple checks.

This harness:
1. verifies the preserved C1C chunk corpus byte-for-byte against its checksum
   seal;
2. independently re-evaluates every serialized legal-address payload;
3. distinguishes:
   - failing OCCURRENCES,
   - failure ROWS,
   - failure TYPES,
   - failure COMBINATIONS;
4. cross-tabulates failures by resolution_status, document, and source article;
5. audits the coordinate identity:
       source_char_start == chunk_source_char_start + chunk_char_start
       source_char_end   == chunk_source_char_start + chunk_char_end
6. for roundtrip failures, locates the nearest exact occurrence of matched_text
   in source/chunk text and records offset deltas;
7. diagnoses source_article mismatches, including a conservative
   leading-zero canonical comparison.

READ-ONLY:
- no chunking call;
- no Stage 4 rerun;
- no production write;
- no corpus write;
- writes only tests_manual/test_p1_07c1d/... evidence.
"""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


C1C_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
)

WORKTREE = (
    C1C_ROOT
    / "stage4_worktree"
)

C1C_EVIDENCE = (
    C1C_ROOT
    / "real_stage4_integrity_audit.json"
)

STAGE4_SUMS = (
    C1C_ROOT
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1d"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "legal_address_payload_failure_anatomy.json"
)

EXPECTED_HASHES = {
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "tests_manual/test_p1_07c1b5_independent_post_patch_behavioral_green.py":
        "8365010005c7a9eec6266b32c95b76f887fbff7dab2541e2b81e3ccc330c1c31",
    "tests_manual/test_p1_07c1c_post_patch_real_stage4_isolated_integrity.py":
        "5b34d0c1ae54509adb1dead903c40066494ef5fec09ce8a8100e4db6cf1c25f4",
    "tests_manual/test_p1_07b3c/RECONCILED_STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_STAGE3_OBJECTS = 5174
EXPECTED_CHUNKS = 239271
EXPECTED_OCCURRENCES = 29515

EXPECTED_STATUS_COUNTS = {
    "EXTERNAL_ACT":
        6397,
    "RESOLVED":
        22509,
    "UNRESOLVED":
        609,
}

EXPECTED_C1C_FAILURE_ROWS = 23176

OCCURRENCE_REQUIRED_KEYS = {
    "source_celex",
    "source_article",
    "matched_text",
    "source_char_start",
    "source_char_end",
    "chunk_char_start",
    "chunk_char_end",
    "resolution_status",
    "targets",
    "reference_kind",
    "detection_pattern",
    "external_act_text",
    "effective_scope_celex",
    "external_target_celex",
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


def parse_sums(
    path: Path,
) -> dict[str, str]:
    result = {}

    for line_number, line in enumerate(
        path.read_text(
            encoding="utf-8"
        ).splitlines(),
        start=1,
    ):
        if not line.strip():
            continue

        if "  " not in line:
            raise RuntimeError(
                f"Invalid SHA256SUMS line {line_number}: {line!r}"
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
                f"Duplicate SHA256SUMS path: {relative}"
            )

        result[
            relative
        ] = hash_value.strip().lower()

    return result


def verify_sum_tree(
    base: Path,
    expected: dict[str, str],
) -> dict[str, Any]:
    missing = []
    mismatches = []

    for relative, expected_hash in (
        expected.items()
    ):
        path = (
            base
            / Path(relative)
        )

        if not path.is_file():
            missing.append(
                relative
            )
            continue

        actual = digest(
            path
        )

        if actual != expected_hash:
            mismatches.append(
                {
                    "path":
                        relative,
                    "expected":
                        expected_hash,
                    "actual":
                        actual,
                }
            )

    return {
        "entry_count":
            len(expected),
        "missing":
            missing,
        "mismatches":
            mismatches,
        "green":
            (
                not missing
                and not mismatches
            ),
    }


def c1c_red_gate() -> dict[str, Any]:
    if not C1C_EVIDENCE.is_file():
        return {
            "green":
                False,
            "reason":
                "C1C evidence missing",
        }

    payload = load_json(
        C1C_EVIDENCE
    )

    audit = (
        payload.get(
            "audit"
        )
        or payload.get(
            "stage4_audit"
        )
        or {}
    )

    checks = (
        payload.get(
            "checks"
        )
        or {}
    )

    # Evidence schema from the harness may store the audit under "audit".
    # Fall back to visible known totals in top-level keys if necessary.
    occurrence_count = (
        audit.get(
            "legal_address_occurrence_count"
        )
        if isinstance(
            audit,
            dict,
        )
        else None
    )

    occurrence_failure_count = (
        audit.get(
            "occurrence_failure_count"
        )
        if isinstance(
            audit,
            dict,
        )
        else None
    )

    total_chunks = (
        audit.get(
            "total_chunks"
        )
        if isinstance(
            audit,
            dict,
        )
        else None
    )

    gate = (
        payload.get("phase")
        == "P1-07C1C"
        and payload.get("status")
        == "RED"
        and checks.get(
            "all_legal_address_payload_spans_schema_green"
        )
        is False
        and checks.get(
            "all_chunk_source_spans_and_metadata_green"
        )
        is True
        and checks.get(
            "real_stage4_summary_256_green"
        )
        is True
        and checks.get(
            "stage4_summary_matches_independent_chunk_count"
        )
        is True
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "runtime_data_input_modified"
        )
        is False
        and payload.get(
            "b2_worktree_modified"
        )
        is False
        and payload.get(
            "external_network_used"
        )
        is False
        and payload.get(
            "recursive_reference_crawl_invoked"
        )
        is False
        and (
            occurrence_count
            in (
                None,
                EXPECTED_OCCURRENCES,
            )
        )
        and (
            occurrence_failure_count
            in (
                None,
                EXPECTED_C1C_FAILURE_ROWS,
            )
        )
        and (
            total_chunks
            in (
                None,
                EXPECTED_CHUNKS,
            )
        )
    )

    return {
        "green":
            gate,
        "phase":
            payload.get(
                "phase"
            ),
        "status":
            payload.get(
                "status"
            ),
        "occurrence_count":
            occurrence_count,
        "occurrence_failure_count":
            occurrence_failure_count,
        "total_chunks":
            total_chunks,
    }


def stage3_by_id(
    stage3_expected: dict[str, str],
) -> dict[str, dict[str, Any]]:
    result = {}

    for relative in sorted(
        stage3_expected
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

            metadata_id = str(
                metadata.get(
                    "id",
                    "",
                )
                or ""
            )

            if not metadata_id:
                raise RuntimeError(
                    f"Stage3 object missing metadata.id: {relative} index={object_index}"
                )

            if metadata_id in result:
                raise RuntimeError(
                    f"Duplicate Stage3 metadata.id: {metadata_id}"
                )

            result[
                metadata_id
            ] = {
                "document":
                    document,
                "relative":
                    relative,
                "object_index":
                    object_index,
                "text":
                    str(
                        obj.get(
                            "text",
                            "",
                        )
                        or ""
                    ),
                "metadata":
                    metadata,
            }

    return result


def conservative_article_canonical(
    value: Any,
) -> str:
    """
    Conservative diagnostic normalization only.

    - uppercase/trim;
    - remove spaces;
    - if the token begins with a decimal integer, remove ONLY leading zeros
      from that decimal prefix;
    - preserve any suffix exactly apart from case/space.

    Examples:
        001   -> 1
        069A  -> 69A
        069-A -> 69-A
        IV    -> IV
    """
    text = re.sub(
        r"\s+",
        "",
        str(
            value
            or ""
        ).strip().upper(),
    )

    match = re.fullmatch(
        r"0*(\d+)(.*)",
        text,
    )

    if match is None:
        return text

    number = str(
        int(
            match.group(1)
        )
    )

    return (
        number
        + match.group(2)
    )


def all_exact_positions(
    haystack: str,
    needle: str,
    *,
    limit: int = 1000,
) -> list[int]:
    if not needle:
        return []

    positions = []
    start = 0

    while (
        len(
            positions
        )
        < limit
    ):
        index = haystack.find(
            needle,
            start,
        )

        if index < 0:
            break

        positions.append(
            index
        )

        start = (
            index
            + 1
        )

    return positions


def nearest_position(
    positions: list[int],
    declared: int,
) -> tuple[
    int | None,
    int | None,
]:
    if not positions:
        return (
            None,
            None,
        )

    nearest = min(
        positions,
        key=lambda position:
            (
                abs(
                    position
                    - declared
                ),
                position,
            ),
    )

    return (
        nearest,
        nearest
        - declared,
    )


def classify_occurrence(
    occurrence: Any,
    *,
    source_text: str,
    chunk_text: str,
    chunk_source_start: int,
    raw_source_article: str,
) -> dict[str, Any]:
    failure_types = []
    diagnostics = {}

    if not isinstance(
        occurrence,
        dict,
    ):
        return {
            "failure_types":
                [
                    "OCCURRENCE_NOT_DICT"
                ],
            "diagnostics":
                diagnostics,
        }

    missing_keys = sorted(
        OCCURRENCE_REQUIRED_KEYS
        - set(
            occurrence.keys()
        )
    )

    if missing_keys:
        return {
            "failure_types":
                [
                    "OCCURRENCE_MISSING_KEYS"
                ],
            "diagnostics": {
                "missing_keys":
                    missing_keys,
            },
        }

    try:
        source_start = int(
            occurrence[
                "source_char_start"
            ]
        )
        source_end = int(
            occurrence[
                "source_char_end"
            ]
        )
        local_start = int(
            occurrence[
                "chunk_char_start"
            ]
        )
        local_end = int(
            occurrence[
                "chunk_char_end"
            ]
        )
    except Exception as exc:
        return {
            "failure_types":
                [
                    "OCCURRENCE_SPAN_NOT_INT"
                ],
            "diagnostics": {
                "error":
                    f"{type(exc).__name__}: {exc}",
            },
        }

    matched = str(
        occurrence.get(
            "matched_text",
            "",
        )
        or ""
    )

    source_roundtrip = (
        0
        <= source_start
        <= source_end
        <= len(
            source_text
        )
        and source_text[
            source_start:
            source_end
        ]
        == matched
    )

    chunk_roundtrip = (
        0
        <= local_start
        <= local_end
        <= len(
            chunk_text
        )
        and chunk_text[
            local_start:
            local_end
        ]
        == matched
    )

    if not source_roundtrip:
        failure_types.append(
            "OCCURRENCE_SOURCE_ROUNDTRIP"
        )

        positions = (
            all_exact_positions(
                source_text,
                matched,
            )
        )

        nearest, delta = (
            nearest_position(
                positions,
                source_start,
            )
        )

        diagnostics[
            "source_exact_match_count"
        ] = len(
            positions
        )

        diagnostics[
            "source_nearest_exact_start"
        ] = nearest

        diagnostics[
            "source_nearest_start_delta"
        ] = delta

    if not chunk_roundtrip:
        failure_types.append(
            "OCCURRENCE_CHUNK_ROUNDTRIP"
        )

        positions = (
            all_exact_positions(
                chunk_text,
                matched,
            )
        )

        nearest, delta = (
            nearest_position(
                positions,
                local_start,
            )
        )

        diagnostics[
            "chunk_exact_match_count"
        ] = len(
            positions
        )

        diagnostics[
            "chunk_nearest_exact_start"
        ] = nearest

        diagnostics[
            "chunk_nearest_start_delta"
        ] = delta

    actual_source_article = str(
        occurrence.get(
            "source_article",
            "",
        )
        or ""
    )

    source_article_exact = (
        actual_source_article
        == raw_source_article
    )

    if not source_article_exact:
        failure_types.append(
            "OCCURRENCE_SOURCE_ARTICLE_MISMATCH"
        )

        diagnostics[
            "source_article_raw_expected"
        ] = raw_source_article

        diagnostics[
            "source_article_actual"
        ] = actual_source_article

        diagnostics[
            "source_article_canonical_equal"
        ] = (
            conservative_article_canonical(
                actual_source_article
            )
            == conservative_article_canonical(
                raw_source_article
            )
        )

    targets_is_list = isinstance(
        occurrence.get(
            "targets"
        ),
        list,
    )

    if not targets_is_list:
        failure_types.append(
            "OCCURRENCE_TARGETS_NOT_LIST"
        )

    coordinate_start_expected = (
        chunk_source_start
        + local_start
    )

    coordinate_end_expected = (
        chunk_source_start
        + local_end
    )

    coordinate_translation_green = (
        source_start
        == coordinate_start_expected
        and source_end
        == coordinate_end_expected
    )

    diagnostics[
        "coordinate_translation_green"
    ] = coordinate_translation_green

    if not coordinate_translation_green:
        diagnostics[
            "coordinate_source_start_minus_translated"
        ] = (
            source_start
            - coordinate_start_expected
        )

        diagnostics[
            "coordinate_source_end_minus_translated"
        ] = (
            source_end
            - coordinate_end_expected
        )

    diagnostics[
        "source_roundtrip_green"
    ] = source_roundtrip

    diagnostics[
        "chunk_roundtrip_green"
    ] = chunk_roundtrip

    diagnostics[
        "source_article_exact"
    ] = source_article_exact

    diagnostics[
        "targets_is_list"
    ] = targets_is_list

    return {
        "failure_types":
            failure_types,
        "diagnostics":
            diagnostics,
        "source_start":
            source_start,
        "source_end":
            source_end,
        "local_start":
            local_start,
        "local_end":
            local_end,
        "matched_text":
            matched,
        "actual_source_article":
            actual_source_article,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1D — READ-ONLY LEGAL-ADDRESS PAYLOAD FAILURE ANATOMY"
    )
    print("=" * 120)

    print()
    print("1. FROZEN C1C / PRODUCTION / CHECKSUM GATES")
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

    c1c_gate = (
        c1c_red_gate()
    )

    print(
        "C1C preserved RED gate:",
        c1c_gate,
    )

    if not (
        hashes_green
        and c1c_gate[
            "green"
        ]
    ):
        print(
            "P1-07C1D: ABORT — frozen C1C RED baseline changed."
        )
        return 2

    print()
    print("2. PRESERVED STAGE3 / STAGE4 BYTE SEALS")
    print("-" * 120)

    stage3_expected = (
        parse_sums(
            STAGE3_SUMS
        )
    )

    stage4_expected = (
        parse_sums(
            STAGE4_SUMS
        )
    )

    stage3_gate = (
        verify_sum_tree(
            B2_WORKTREE,
            stage3_expected,
        )
    )

    stage4_gate = (
        verify_sum_tree(
            WORKTREE,
            stage4_expected,
        )
    )

    actual_chunk_files = {
        path.relative_to(
            WORKTREE
        ).as_posix()
        for path in WORKTREE.glob(
            "*/json/*_chunked.json"
        )
        if path.is_file()
    }

    expected_chunk_files = set(
        stage4_expected
    )

    stage4_surface_green = (
        len(
            expected_chunk_files
        )
        == EXPECTED_DOCUMENTS
        and actual_chunk_files
        == expected_chunk_files
    )

    print(
        "Stage3 seal:",
        stage3_gate,
    )
    print(
        "Stage4 seal:",
        stage4_gate,
    )
    print(
        "Stage4 expected chunk files:",
        len(
            expected_chunk_files
        ),
    )
    print(
        "Stage4 actual chunk files:",
        len(
            actual_chunk_files
        ),
    )
    print(
        "Stage4 output surface exact:",
        stage4_surface_green,
    )

    if not (
        stage3_gate[
            "green"
        ]
        and stage4_gate[
            "green"
        ]
        and stage4_surface_green
    ):
        print(
            "P1-07C1D: ABORT — preserved Stage3/Stage4 evidence changed."
        )
        return 2

    sources = stage3_by_id(
        stage3_expected
    )

    if len(
        sources
    ) != EXPECTED_STAGE3_OBJECTS:
        print(
            "P1-07C1D: ABORT — Stage3 object count changed:",
            len(
                sources
            ),
        )
        return 2

    print()
    print("3. FULL 29,515-OCCURRENCE FAILURE RECLASSIFICATION")
    print("-" * 120)

    total_chunks = 0
    occurrence_count = 0
    failing_occurrence_count = 0
    failure_row_count = 0

    status_counts = Counter()
    failure_type_counts = Counter()
    failure_combo_counts = Counter()
    failure_type_by_status = defaultdict(
        Counter
    )
    failing_occurrences_by_status = Counter()
    failing_documents = Counter()
    failure_rows_by_document = Counter()

    coordinate_translation_failures = 0
    coordinate_translation_failures_by_status = Counter()

    source_article_mismatch_count = 0
    source_article_canonical_equal_count = 0
    source_article_pair_counts = Counter()

    source_roundtrip_failure_count = 0
    source_roundtrip_match_found_count = 0
    source_roundtrip_unique_match_count = 0
    source_roundtrip_delta_counts = Counter()

    chunk_roundtrip_failure_count = 0
    chunk_roundtrip_match_found_count = 0
    chunk_roundtrip_unique_match_count = 0
    chunk_roundtrip_delta_counts = Counter()

    samples_by_failure_type = defaultdict(
        list
    )
    samples_by_combo = defaultdict(
        list
    )

    for relative in sorted(
        stage4_expected
    ):
        chunk_file = (
            WORKTREE
            / Path(relative)
        )

        payload = load_json(
            chunk_file
        )

        if not isinstance(
            payload,
            list,
        ):
            raise RuntimeError(
                f"Chunk file not list despite C1C seal: {relative}"
            )

        for chunk_file_index, chunk in enumerate(
            payload
        ):
            total_chunks += 1

            if not isinstance(
                chunk,
                dict,
            ):
                raise RuntimeError(
                    f"Chunk not dict despite C1C structural GREEN: {relative} index={chunk_file_index}"
                )

            metadata = chunk.get(
                "metadata",
                {}
            )

            if not isinstance(
                metadata,
                dict,
            ):
                raise RuntimeError(
                    f"Chunk metadata invalid despite C1C structural GREEN: {relative} index={chunk_file_index}"
                )

            metadata_id = str(
                metadata.get(
                    "id",
                    "",
                )
                or ""
            )

            source = sources.get(
                metadata_id
            )

            if source is None:
                raise RuntimeError(
                    f"Unknown Stage3 metadata.id despite C1C structural GREEN: {metadata_id}"
                )

            source_text = source[
                "text"
            ]

            source_metadata = source[
                "metadata"
            ]

            raw_source_article = str(
                source_metadata.get(
                    "Article_number",
                    "",
                )
                or ""
            ).strip()

            chunk_text = str(
                chunk.get(
                    "text",
                    "",
                )
                or ""
            )

            chunk_source_start = int(
                metadata.get(
                    "source_char_start"
                )
            )

            occurrences = metadata.get(
                "legal_address_occurrences",
                [],
            )

            if not isinstance(
                occurrences,
                list,
            ):
                raise RuntimeError(
                    f"legal_address_occurrences not list despite C1C structural GREEN: {metadata_id}"
                )

            for occurrence_index, occurrence in enumerate(
                occurrences
            ):
                occurrence_count += 1

                status = (
                    str(
                        occurrence.get(
                            "resolution_status",
                            "",
                        )
                        or ""
                    )
                    if isinstance(
                        occurrence,
                        dict,
                    )
                    else "<NON_DICT>"
                )

                status_counts[
                    status
                ] += 1

                result = classify_occurrence(
                    occurrence,
                    source_text=source_text,
                    chunk_text=chunk_text,
                    chunk_source_start=chunk_source_start,
                    raw_source_article=raw_source_article,
                )

                failure_types = (
                    result[
                        "failure_types"
                    ]
                )

                diagnostics = (
                    result[
                        "diagnostics"
                    ]
                )

                if not diagnostics.get(
                    "coordinate_translation_green",
                    True,
                ):
                    coordinate_translation_failures += 1
                    coordinate_translation_failures_by_status[
                        status
                    ] += 1

                if (
                    "OCCURRENCE_SOURCE_ARTICLE_MISMATCH"
                    in failure_types
                ):
                    source_article_mismatch_count += 1

                    expected_article = str(
                        diagnostics.get(
                            "source_article_raw_expected",
                            "",
                        )
                    )

                    actual_article = str(
                        diagnostics.get(
                            "source_article_actual",
                            "",
                        )
                    )

                    source_article_pair_counts[
                        (
                            expected_article,
                            actual_article,
                        )
                    ] += 1

                    if diagnostics.get(
                        "source_article_canonical_equal"
                    ):
                        source_article_canonical_equal_count += 1

                if (
                    "OCCURRENCE_SOURCE_ROUNDTRIP"
                    in failure_types
                ):
                    source_roundtrip_failure_count += 1

                    match_count = int(
                        diagnostics.get(
                            "source_exact_match_count",
                            0,
                        )
                        or 0
                    )

                    if match_count > 0:
                        source_roundtrip_match_found_count += 1

                    if match_count == 1:
                        source_roundtrip_unique_match_count += 1

                    delta = diagnostics.get(
                        "source_nearest_start_delta"
                    )

                    if delta is not None:
                        source_roundtrip_delta_counts[
                            int(
                                delta
                            )
                        ] += 1

                if (
                    "OCCURRENCE_CHUNK_ROUNDTRIP"
                    in failure_types
                ):
                    chunk_roundtrip_failure_count += 1

                    match_count = int(
                        diagnostics.get(
                            "chunk_exact_match_count",
                            0,
                        )
                        or 0
                    )

                    if match_count > 0:
                        chunk_roundtrip_match_found_count += 1

                    if match_count == 1:
                        chunk_roundtrip_unique_match_count += 1

                    delta = diagnostics.get(
                        "chunk_nearest_start_delta"
                    )

                    if delta is not None:
                        chunk_roundtrip_delta_counts[
                            int(
                                delta
                            )
                        ] += 1

                if not failure_types:
                    continue

                failing_occurrence_count += 1
                failing_occurrences_by_status[
                    status
                ] += 1

                combo = (
                    " + ".join(
                        sorted(
                            failure_types
                        )
                    )
                )

                failure_combo_counts[
                    combo
                ] += 1

                document = source[
                    "document"
                ]

                failing_documents[
                    document
                ] += 1

                failure_row_count += len(
                    failure_types
                )

                failure_rows_by_document[
                    document
                ] += len(
                    failure_types
                )

                for failure_type in failure_types:
                    failure_type_counts[
                        failure_type
                    ] += 1

                    failure_type_by_status[
                        failure_type
                    ][
                        status
                    ] += 1

                    if len(
                        samples_by_failure_type[
                            failure_type
                        ]
                    ) < 20:
                        samples_by_failure_type[
                            failure_type
                        ].append(
                            {
                                "document":
                                    document,
                                "metadata_id":
                                    metadata_id,
                                "Article_number":
                                    raw_source_article,
                                "chunk_file":
                                    relative,
                                "chunk_index":
                                    metadata.get(
                                        "chunk_index"
                                    ),
                                "occurrence_index":
                                    occurrence_index,
                                "status":
                                    status,
                                "failure_combo":
                                    combo,
                                "matched_text":
                                    (
                                        result.get(
                                            "matched_text",
                                            ""
                                        )
                                    )[:500],
                                "diagnostics":
                                    diagnostics,
                            }
                        )

                if len(
                    samples_by_combo[
                        combo
                    ]
                ) < 10:
                    samples_by_combo[
                        combo
                    ].append(
                        {
                            "document":
                                document,
                            "metadata_id":
                                metadata_id,
                            "Article_number":
                                raw_source_article,
                            "chunk_file":
                                relative,
                            "chunk_index":
                                metadata.get(
                                    "chunk_index"
                                ),
                            "occurrence_index":
                                occurrence_index,
                            "status":
                                status,
                            "matched_text":
                                (
                                    result.get(
                                        "matched_text",
                                        ""
                                    )
                                )[:500],
                            "diagnostics":
                                diagnostics,
                        }
                    )

    print(
        "total chunks:",
        total_chunks,
    )
    print(
        "legal-address occurrences:",
        occurrence_count,
    )
    print(
        "status counts:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )
    print(
        "distinct failing occurrences:",
        failing_occurrence_count,
    )
    print(
        "failure rows:",
        failure_row_count,
    )
    print(
        "failure type counts:",
        dict(
            failure_type_counts.most_common()
        ),
    )
    print(
        "failure combination counts:",
        dict(
            failure_combo_counts.most_common()
        ),
    )
    print(
        "failing occurrences by status:",
        dict(
            sorted(
                failing_occurrences_by_status.items()
            )
        ),
    )
    print(
        "failure types by status:",
        {
            key:
                dict(
                    sorted(
                        value.items()
                    )
                )
            for key, value in sorted(
                failure_type_by_status.items()
            )
        },
    )

    print()
    print("4. COORDINATE / ROUNDTRIP ANATOMY")
    print("-" * 120)

    print(
        "coordinate translation failures:",
        coordinate_translation_failures,
    )
    print(
        "coordinate translation failures by status:",
        dict(
            sorted(
                coordinate_translation_failures_by_status.items()
            )
        ),
    )
    print(
        "source roundtrip failures:",
        source_roundtrip_failure_count,
    )
    print(
        "source roundtrip matched_text found somewhere in source:",
        source_roundtrip_match_found_count,
    )
    print(
        "source roundtrip matched_text unique in source:",
        source_roundtrip_unique_match_count,
    )
    print(
        "top source nearest-start deltas:",
        source_roundtrip_delta_counts.most_common(
            30
        ),
    )
    print(
        "chunk roundtrip failures:",
        chunk_roundtrip_failure_count,
    )
    print(
        "chunk roundtrip matched_text found somewhere in chunk:",
        chunk_roundtrip_match_found_count,
    )
    print(
        "chunk roundtrip matched_text unique in chunk:",
        chunk_roundtrip_unique_match_count,
    )
    print(
        "top chunk nearest-start deltas:",
        chunk_roundtrip_delta_counts.most_common(
            30
        ),
    )

    print()
    print("5. SOURCE-ARTICLE IDENTITY ANATOMY")
    print("-" * 120)

    print(
        "source_article mismatches:",
        source_article_mismatch_count,
    )
    print(
        "source_article mismatches canonically equal after conservative leading-zero normalization:",
        source_article_canonical_equal_count,
    )
    print(
        "top source_article expected/actual pairs:",
        source_article_pair_counts.most_common(
            50
        ),
    )

    print()
    print("6. DOCUMENT CONCENTRATION")
    print("-" * 120)

    print(
        "documents with failing occurrences:",
        len(
            failing_documents
        ),
    )
    print(
        "top documents by failing occurrence count:",
        failing_documents.most_common(
            30
        ),
    )
    print(
        "top documents by failure-row count:",
        failure_rows_by_document.most_common(
            30
        ),
    )

    print()
    print("7. RESULT / CLASSIFICATION INPUTS")
    print("-" * 120)

    frozen_profile_green = (
        total_chunks
        == EXPECTED_CHUNKS
        and occurrence_count
        == EXPECTED_OCCURRENCES
        and dict(
            status_counts
        )
        == EXPECTED_STATUS_COUNTS
        and failure_row_count
        == EXPECTED_C1C_FAILURE_ROWS
    )

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c1c_preserved_red_gate":
            c1c_gate[
                "green"
            ],
        "stage3_source_seal_green":
            stage3_gate[
                "green"
            ],
        "stage4_output_seal_green":
            (
                stage4_gate[
                    "green"
                ]
                and stage4_surface_green
            ),
        "stage3_object_count_5174":
            len(
                sources
            )
            == EXPECTED_STAGE3_OBJECTS,
        "c1c_239271_chunks_reproduced":
            total_chunks
            == EXPECTED_CHUNKS,
        "c1c_29515_occurrences_reproduced":
            occurrence_count
            == EXPECTED_OCCURRENCES,
        "c1c_status_counts_reproduced":
            dict(
                status_counts
            )
            == EXPECTED_STATUS_COUNTS,
        "c1c_23176_failure_rows_reproduced":
            failure_row_count
            == EXPECTED_C1C_FAILURE_ROWS,
        "diagnostic_profile_frozen":
            frozen_profile_green,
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
            "P1-07C1D",
        "status":
            (
                "GREEN_DIAGNOSTIC"
                if not failures
                else "HARNESS_FAILURE"
            ),
        "checks":
            checks,
        "failures":
            failures,
        "totals": {
            "chunks":
                total_chunks,
            "occurrences":
                occurrence_count,
            "failing_occurrences":
                failing_occurrence_count,
            "failure_rows":
                failure_row_count,
            "status_counts":
                dict(
                    status_counts
                ),
        },
        "failure_type_counts":
            dict(
                failure_type_counts
            ),
        "failure_combo_counts":
            dict(
                failure_combo_counts
            ),
        "failing_occurrences_by_status":
            dict(
                failing_occurrences_by_status
            ),
        "failure_type_by_status": {
            key:
                dict(
                    value
                )
            for key, value in (
                failure_type_by_status.items()
            )
        },
        "coordinate_anatomy": {
            "translation_failures":
                coordinate_translation_failures,
            "translation_failures_by_status":
                dict(
                    coordinate_translation_failures_by_status
                ),
            "source_roundtrip_failures":
                source_roundtrip_failure_count,
            "source_matched_text_found":
                source_roundtrip_match_found_count,
            "source_matched_text_unique":
                source_roundtrip_unique_match_count,
            "source_nearest_start_delta_counts":
                dict(
                    source_roundtrip_delta_counts
                ),
            "chunk_roundtrip_failures":
                chunk_roundtrip_failure_count,
            "chunk_matched_text_found":
                chunk_roundtrip_match_found_count,
            "chunk_matched_text_unique":
                chunk_roundtrip_unique_match_count,
            "chunk_nearest_start_delta_counts":
                dict(
                    chunk_roundtrip_delta_counts
                ),
        },
        "source_article_anatomy": {
            "mismatch_count":
                source_article_mismatch_count,
            "canonical_equal_count":
                source_article_canonical_equal_count,
            "pair_counts": [
                {
                    "expected":
                        pair[
                            0
                        ],
                    "actual":
                        pair[
                            1
                        ],
                    "count":
                        count,
                }
                for pair, count in (
                    source_article_pair_counts.most_common()
                )
            ],
        },
        "document_concentration": {
            "documents_with_failures":
                len(
                    failing_documents
                ),
            "failing_occurrences":
                dict(
                    failing_documents
                ),
            "failure_rows":
                dict(
                    failure_rows_by_document
                ),
        },
        "samples_by_failure_type":
            dict(
                samples_by_failure_type
            ),
        "samples_by_combo":
            dict(
                samples_by_combo
            ),
        "production_code_modified":
            False,
        "stage4_invoked":
            False,
        "stage4_worktree_modified":
            False,
        "b2_worktree_modified":
            False,
        "external_network_used":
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
    print(
        "Preserved C1C worktree modified:",
        False,
    )

    if failures:
        print(
            "P1-07C1D: HARNESS FAILURE — the preserved C1C profile was not "
            "reproduced exactly; do not draw a product conclusion."
        )
        return 2

    print(
        "P1-07C1D: GREEN DIAGNOSTIC — the preserved C1C legal-address RED "
        "has been decomposed into distinct failing occurrences, failure-row "
        "types/combinations, status/document concentration, coordinate "
        "translation behavior, and source-article identity behavior. Use "
        "these exact aggregates to decide whether the next step is a product "
        "patch or a reconciled audit-contract correction."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
