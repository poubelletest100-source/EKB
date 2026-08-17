from __future__ import annotations

"""
P1-07C1E — RECONCILED READ-ONLY FULL STAGE-4 GREEN

Purpose
-------
Close the P1-07C1C RED without rerunning Stage 4.

C1D proved that the 23,176 C1C failures were not span/schema corruption:
all 23,176 were ONLY raw-vs-canonical source_article identity mismatches.
There were:
- 0 source roundtrip failures;
- 0 chunk roundtrip failures;
- 0 coordinate translation failures;
- 23,176 source_article mismatches;
- 23,176 / 23,176 canonically equal after Article-label normalization.

Production contract
-------------------
modules.legal_addresses.extract_internal_reference_occurrences() canonicalizes
the caller-supplied Stage3 metadata.Article_number through
_normalize_article_label() before producing InternalReferenceOccurrence.

Therefore the correct serialized provenance contract is:

    occurrence.source_article
    ==
    legal_addresses._normalize_article_label(
        stage3.metadata.Article_number
    )

NOT byte equality with the raw FORMEX Article_number.

This harness independently re-audits the preserved C1C Stage4 worktree:
- 256 sealed chunked JSON files;
- 239,271 chunks;
- 5,174 Stage3 objects;
- 5,118 non-empty objects with chunks;
- 56 empty preambles with zero chunks;
- all chunk source spans / inherited metadata / chunk sequences;
- all 29,515 legal-address payload schemas;
- all source and chunk roundtrips;
- source<->chunk coordinate translation;
- canonical source_article provenance;
- exact legal-address status totals;
- AIFMD duplicated raw 069A objects remain distinct.

It does NOT invoke Stage4 and does NOT write production/corpus data.
It writes only:
    tests_manual/test_p1_07c1e/reconciled_full_stage4_green.json
"""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import legal_addresses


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

C1D_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1d"
    / "legal_address_payload_failure_anatomy.json"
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
    / "test_p1_07c1e"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "reconciled_full_stage4_green.json"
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
    "tests_manual/test_p1_07c1d_legal_address_payload_failure_anatomy.py":
        "f3372915418464f977aa781a3a7a6e71d165af0b7606fb379e1de2675e133769",
    "tests_manual/test_p1_07b3c/RECONCILED_STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_STAGE3_OBJECTS = 5174
EXPECTED_NONEMPTY_OBJECTS = 5118
EXPECTED_EMPTY_PREAMBLES = 56
EXPECTED_CHUNKS = 239271

EXPECTED_OCCURRENCES = 29515
EXPECTED_RAW_ARTICLE_MISMATCHES = 23176
EXPECTED_RAW_ARTICLE_EQUAL = (
    EXPECTED_OCCURRENCES
    - EXPECTED_RAW_ARTICLE_MISMATCHES
)

EXPECTED_STATUS_COUNTS = {
    "EXTERNAL_ACT":
        6397,
    "RESOLVED":
        22509,
    "UNRESOLVED":
        609,
}

AIFMD_DOCUMENT = (
    "02011L0061-20260416"
)

AIFMD_ARTICLE_NUMBER = (
    "069A"
)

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


class AuditError(
    RuntimeError
):
    pass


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
            raise AuditError(
                f"Invalid SHA256SUMS line {line_number}: {line!r}"
            )

        hash_value, relative = (
            line.split(
                "  ",
                1,
            )
        )

        relative = (
            relative
            .strip()
            .replace(
                "\\",
                "/",
            )
        )

        if relative in result:
            raise AuditError(
                f"Duplicate SHA256SUMS path: {relative}"
            )

        result[
            relative
        ] = (
            hash_value
            .strip()
            .lower()
        )

    return result


def verify_tree(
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
            / Path(
                relative
            )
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
            len(
                expected
            ),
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
        or payload.get(
            "stage4_audit"
        )
        or {}
    )

    gate = (
        payload.get(
            "phase"
        )
        == "P1-07C1C"
        and payload.get(
            "status"
        )
        == "RED"
        and checks.get(
            "all_chunk_source_spans_and_metadata_green"
        )
        is True
        and checks.get(
            "all_legal_address_payload_spans_schema_green"
        )
        is False
        and checks.get(
            "real_stage4_summary_256_green"
        )
        is True
        and checks.get(
            "stage4_summary_matches_independent_chunk_count"
        )
        is True
        and checks.get(
            "exactly_256_chunked_outputs"
        )
        is True
        and checks.get(
            "all_5118_nonempty_stage3_objects_chunked"
        )
        is True
        and checks.get(
            "all_56_empty_preambles_zero_chunks"
        )
        is True
        and checks.get(
            "aifmd_069A_articles_remain_distinct"
        )
        is True
        and (
            audit.get(
                "total_chunks"
            )
            in (
                None,
                EXPECTED_CHUNKS,
            )
        )
        and (
            audit.get(
                "legal_address_occurrence_count"
            )
            in (
                None,
                EXPECTED_OCCURRENCES,
            )
        )
        and (
            audit.get(
                "occurrence_failure_count"
            )
            in (
                None,
                EXPECTED_RAW_ARTICLE_MISMATCHES,
            )
        )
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
        "legal_address_occurrence_count":
            audit.get(
                "legal_address_occurrence_count"
            ),
        "occurrence_failure_count":
            audit.get(
                "occurrence_failure_count"
            ),
    }


def c1d_diagnostic_gate() -> dict[str, Any]:
    if not C1D_EVIDENCE.is_file():
        return {
            "green":
                False,
            "reason":
                "C1D evidence missing",
        }

    payload = load_json(
        C1D_EVIDENCE
    )

    checks = (
        payload.get(
            "checks"
        )
        or {}
    )

    totals = (
        payload.get(
            "totals"
        )
        or {}
    )

    failure_types = (
        payload.get(
            "failure_type_counts"
        )
        or {}
    )

    combos = (
        payload.get(
            "failure_combo_counts"
        )
        or {}
    )

    coordinates = (
        payload.get(
            "coordinate_anatomy"
        )
        or {}
    )

    source_article = (
        payload.get(
            "source_article_anatomy"
        )
        or {}
    )

    gate = (
        payload.get(
            "phase"
        )
        == "P1-07C1D"
        and payload.get(
            "status"
        )
        == "GREEN_DIAGNOSTIC"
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
        and totals.get(
            "chunks"
        )
        == EXPECTED_CHUNKS
        and totals.get(
            "occurrences"
        )
        == EXPECTED_OCCURRENCES
        and totals.get(
            "failing_occurrences"
        )
        == EXPECTED_RAW_ARTICLE_MISMATCHES
        and totals.get(
            "failure_rows"
        )
        == EXPECTED_RAW_ARTICLE_MISMATCHES
        and totals.get(
            "status_counts"
        )
        == EXPECTED_STATUS_COUNTS
        and failure_types
        == {
            "OCCURRENCE_SOURCE_ARTICLE_MISMATCH":
                EXPECTED_RAW_ARTICLE_MISMATCHES
        }
        and combos
        == {
            "OCCURRENCE_SOURCE_ARTICLE_MISMATCH":
                EXPECTED_RAW_ARTICLE_MISMATCHES
        }
        and coordinates.get(
            "translation_failures"
        )
        == 0
        and coordinates.get(
            "source_roundtrip_failures"
        )
        == 0
        and coordinates.get(
            "chunk_roundtrip_failures"
        )
        == 0
        and source_article.get(
            "mismatch_count"
        )
        == EXPECTED_RAW_ARTICLE_MISMATCHES
        and source_article.get(
            "canonical_equal_count"
        )
        == EXPECTED_RAW_ARTICLE_MISMATCHES
    )

    return {
        "green":
            gate,
        "status":
            payload.get(
                "status"
            ),
        "totals":
            totals,
        "failure_type_counts":
            failure_types,
        "coordinate_anatomy":
            {
                "translation_failures":
                    coordinates.get(
                        "translation_failures"
                    ),
                "source_roundtrip_failures":
                    coordinates.get(
                        "source_roundtrip_failures"
                    ),
                "chunk_roundtrip_failures":
                    coordinates.get(
                        "chunk_roundtrip_failures"
                    ),
            },
        "source_article_anatomy":
            {
                "mismatch_count":
                    source_article.get(
                        "mismatch_count"
                    ),
                "canonical_equal_count":
                    source_article.get(
                        "canonical_equal_count"
                    ),
            },
    }


def canonical_article(
    value: Any,
) -> str:
    normalized = (
        legal_addresses
        ._normalize_article_label(
            str(
                value
                or ""
            )
        )
    )

    return str(
        normalized
        or ""
    )


def production_canonicalization_gate() -> dict[str, Any]:
    probes = {
        "001":
            "1",
        "006":
            "6",
        "021A":
            "21A",
        "045C":
            "45C",
        "069A":
            "69A",
        "092A":
            "92A",
        "1":
            "1",
        "520":
            "520",
    }

    actual = {
        raw:
            canonical_article(
                raw
            )
        for raw in probes
    }

    return {
        "probes":
            actual,
        "expected":
            probes,
        "green":
            actual
            == probes,
    }


def build_stage3_index(
    stage3_expected: dict[str, str],
) -> tuple[
    dict[str, dict[str, Any]],
    dict[str, list[str]],
    int,
    int,
]:
    by_id = {}
    ids_by_document = defaultdict(
        list
    )

    total = 0
    empty_count = 0

    for relative in sorted(
        stage3_expected
    ):
        path = (
            B2_WORKTREE
            / Path(
                relative
            )
        )

        payload = load_json(
            path
        )

        if not isinstance(
            payload,
            list,
        ):
            raise AuditError(
                f"Stage3 JSON not list: {path}"
            )

        document_name = (
            path.parent.parent.name
        )

        for index, obj in enumerate(
            payload
        ):
            total += 1

            if not isinstance(
                obj,
                dict,
            ):
                raise AuditError(
                    f"Stage3 object not dict: {relative} index={index}"
                )

            metadata = obj.get(
                "metadata"
            )

            if not isinstance(
                metadata,
                dict,
            ):
                raise AuditError(
                    f"Stage3 metadata not dict: {relative} index={index}"
                )

            metadata_id = str(
                metadata.get(
                    "id",
                    "",
                )
                or ""
            )

            if not metadata_id:
                raise AuditError(
                    f"Stage3 metadata.id missing: {relative} index={index}"
                )

            if metadata_id in by_id:
                raise AuditError(
                    f"Duplicate Stage3 metadata.id: {metadata_id}"
                )

            text = str(
                obj.get(
                    "text",
                    "",
                )
                or ""
            )

            is_empty = (
                not text.strip()
            )

            if is_empty:
                empty_count += 1

                if str(
                    metadata.get(
                        "content_type",
                        "",
                    )
                    or ""
                ).strip().casefold() != "preamble":
                    raise AuditError(
                        f"Empty non-preamble Stage3 object: {metadata_id}"
                    )

            by_id[
                metadata_id
            ] = {
                "document_name":
                    document_name,
                "json_path":
                    path,
                "index":
                    index,
                "metadata":
                    metadata,
                "text":
                    text,
                "is_empty":
                    is_empty,
            }

            ids_by_document[
                document_name
            ].append(
                metadata_id
            )

    return (
        by_id,
        dict(
            ids_by_document
        ),
        total,
        empty_count,
    )


def audit_occurrence_reconciled(
    payload: Any,
    *,
    source_text: str,
    chunk_text: str,
    chunk_source_start: int,
    raw_source_article: str,
) -> tuple[
    list[dict[str, Any]],
    dict[str, Any],
]:
    failures = []

    diagnostics = {
        "raw_source_article":
            raw_source_article,
        "canonical_source_article":
            canonical_article(
                raw_source_article
            ),
        "raw_article_equal":
            False,
        "canonical_article_equal":
            False,
    }

    if not isinstance(
        payload,
        dict,
    ):
        return (
            [
                {
                    "type":
                        "OCCURRENCE_NOT_DICT",
                }
            ],
            diagnostics,
        )

    missing_keys = sorted(
        OCCURRENCE_REQUIRED_KEYS
        - set(
            payload.keys()
        )
    )

    if missing_keys:
        return (
            [
                {
                    "type":
                        "OCCURRENCE_MISSING_KEYS",
                    "keys":
                        missing_keys,
                }
            ],
            diagnostics,
        )

    try:
        source_start = int(
            payload[
                "source_char_start"
            ]
        )

        source_end = int(
            payload[
                "source_char_end"
            ]
        )

        local_start = int(
            payload[
                "chunk_char_start"
            ]
        )

        local_end = int(
            payload[
                "chunk_char_end"
            ]
        )
    except Exception as exc:
        return (
            [
                {
                    "type":
                        "OCCURRENCE_SPAN_NOT_INT",
                    "error":
                        f"{type(exc).__name__}: {exc}",
                }
            ],
            diagnostics,
        )

    matched = str(
        payload.get(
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

    if not source_roundtrip:
        failures.append(
            {
                "type":
                    "OCCURRENCE_SOURCE_ROUNDTRIP",
                "span":
                    [
                        source_start,
                        source_end,
                    ],
            }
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

    if not chunk_roundtrip:
        failures.append(
            {
                "type":
                    "OCCURRENCE_CHUNK_ROUNDTRIP",
                "span":
                    [
                        local_start,
                        local_end,
                    ],
            }
        )

    translated_start = (
        chunk_source_start
        + local_start
    )

    translated_end = (
        chunk_source_start
        + local_end
    )

    if not (
        source_start
        == translated_start
        and source_end
        == translated_end
    ):
        failures.append(
            {
                "type":
                    "OCCURRENCE_COORDINATE_TRANSLATION",
                "source":
                    [
                        source_start,
                        source_end,
                    ],
                "translated":
                    [
                        translated_start,
                        translated_end,
                    ],
            }
        )

    actual_source_article = str(
        payload.get(
            "source_article",
            "",
        )
        or ""
    )

    expected_canonical_article = (
        canonical_article(
            raw_source_article
        )
    )

    diagnostics[
        "actual_source_article"
    ] = actual_source_article

    diagnostics[
        "raw_article_equal"
    ] = (
        actual_source_article
        == raw_source_article
    )

    diagnostics[
        "canonical_article_equal"
    ] = (
        actual_source_article
        == expected_canonical_article
    )

    if not diagnostics[
        "canonical_article_equal"
    ]:
        failures.append(
            {
                "type":
                    "OCCURRENCE_CANONICAL_SOURCE_ARTICLE_MISMATCH",
                "raw_stage3_article":
                    raw_source_article,
                "expected_canonical":
                    expected_canonical_article,
                "actual":
                    actual_source_article,
            }
        )

    if not isinstance(
        payload.get(
            "targets"
        ),
        list,
    ):
        failures.append(
            {
                "type":
                    "OCCURRENCE_TARGETS_NOT_LIST",
            }
        )

    return (
        failures,
        diagnostics,
    )


def audit_chunk_outputs(
    stage3_by_id: dict[str, dict[str, Any]],
    stage4_expected: dict[str, str],
) -> dict[str, Any]:
    actual_chunk_files = sorted(
        path
        for path in WORKTREE.glob(
            "*/json/*_chunked.json"
        )
        if path.is_file()
    )

    expected_paths = set(
        stage4_expected
    )

    actual_paths = {
        path.relative_to(
            WORKTREE
        ).as_posix()
        for path in actual_chunk_files
    }

    structural_failures = []
    occurrence_failures = []
    object_chunk_failures = []

    chunks_by_id = defaultdict(
        list
    )

    total_chunks = 0
    occurrence_count = 0
    status_counts = Counter()

    raw_article_equal_count = 0
    canonicalization_required_count = 0
    canonical_article_match_count = 0

    for chunk_file in actual_chunk_files:
        relative = (
            chunk_file
            .relative_to(
                WORKTREE
            )
            .as_posix()
        )

        if relative not in expected_paths:
            structural_failures.append(
                {
                    "type":
                        "UNEXPECTED_CHUNK_FILE",
                    "file":
                        relative,
                }
            )

        payload = load_json(
            chunk_file
        )

        if not isinstance(
            payload,
            list,
        ):
            structural_failures.append(
                {
                    "type":
                        "CHUNK_FILE_NOT_LIST",
                    "file":
                        relative,
                }
            )
            continue

        for file_index, chunk in enumerate(
            payload
        ):
            total_chunks += 1

            if not isinstance(
                chunk,
                dict,
            ):
                structural_failures.append(
                    {
                        "type":
                            "CHUNK_NOT_DICT",
                        "file":
                            relative,
                        "index":
                            file_index,
                    }
                )
                continue

            metadata = chunk.get(
                "metadata"
            )

            text = chunk.get(
                "text"
            )

            text_length = chunk.get(
                "text_length"
            )

            if not isinstance(
                metadata,
                dict,
            ):
                structural_failures.append(
                    {
                        "type":
                            "METADATA_NOT_DICT",
                        "file":
                            relative,
                        "index":
                            file_index,
                    }
                )
                continue

            metadata_id = str(
                metadata.get(
                    "id",
                    "",
                )
                or ""
            )

            source = stage3_by_id.get(
                metadata_id
            )

            if source is None:
                structural_failures.append(
                    {
                        "type":
                            "UNKNOWN_STAGE3_ID",
                        "metadata_id":
                            metadata_id,
                    }
                )
                continue

            source_text = source[
                "text"
            ]

            source_metadata = source[
                "metadata"
            ]

            if not isinstance(
                text,
                str,
            ) or not text:
                structural_failures.append(
                    {
                        "type":
                            "EMPTY_OR_NONSTRING_CHUNK_TEXT",
                        "metadata_id":
                            metadata_id,
                    }
                )
                continue

            if text_length != len(
                text
            ):
                structural_failures.append(
                    {
                        "type":
                            "CHUNK_TEXT_LENGTH_MISMATCH",
                        "metadata_id":
                            metadata_id,
                    }
                )

            for key, value in (
                source_metadata.items()
            ):
                if metadata.get(
                    key
                ) != value:
                    structural_failures.append(
                        {
                            "type":
                                "INHERITED_METADATA_MISMATCH",
                            "metadata_id":
                                metadata_id,
                            "key":
                                key,
                        }
                    )

            chunk_index = metadata.get(
                "chunk_index"
            )

            chunk_total = metadata.get(
                "chunk_total"
            )

            start = metadata.get(
                "source_char_start"
            )

            end = metadata.get(
                "source_char_end"
            )

            if not all(
                isinstance(
                    value,
                    int,
                )
                for value in (
                    chunk_index,
                    chunk_total,
                    start,
                    end,
                )
            ):
                structural_failures.append(
                    {
                        "type":
                            "CHUNK_INDEX_OR_SPAN_NOT_INT",
                        "metadata_id":
                            metadata_id,
                    }
                )

                chunk_source_start = 0
            else:
                chunk_source_start = start

                if not (
                    0
                    <= start
                    <= end
                    <= len(
                        source_text
                    )
                    and source_text[
                        start:
                        end
                    ]
                    == text
                ):
                    structural_failures.append(
                        {
                            "type":
                                "CHUNK_SOURCE_ROUNDTRIP",
                            "metadata_id":
                                metadata_id,
                            "start":
                                start,
                            "end":
                                end,
                        }
                    )

            occurrences = metadata.get(
                "legal_address_occurrences"
            )

            if not isinstance(
                occurrences,
                list,
            ):
                structural_failures.append(
                    {
                        "type":
                            "LEGAL_ADDRESS_OCCURRENCES_NOT_LIST",
                        "metadata_id":
                            metadata_id,
                    }
                )

                occurrences = []

            raw_source_article = str(
                source_metadata.get(
                    "Article_number",
                    "",
                )
                or ""
            ).strip()

            for occurrence_index, occurrence in enumerate(
                occurrences
            ):
                occurrence_count += 1

                if isinstance(
                    occurrence,
                    dict,
                ):
                    status_counts[
                        str(
                            occurrence.get(
                                "resolution_status",
                                "",
                            )
                            or ""
                        )
                    ] += 1

                rows, diagnostics = (
                    audit_occurrence_reconciled(
                        occurrence,
                        source_text=source_text,
                        chunk_text=text,
                        chunk_source_start=chunk_source_start,
                        raw_source_article=raw_source_article,
                    )
                )

                if diagnostics.get(
                    "canonical_article_equal"
                ):
                    canonical_article_match_count += 1

                if diagnostics.get(
                    "raw_article_equal"
                ):
                    raw_article_equal_count += 1
                elif diagnostics.get(
                    "canonical_article_equal"
                ):
                    canonicalization_required_count += 1

                for row in rows:
                    occurrence_failures.append(
                        {
                            "metadata_id":
                                metadata_id,
                            "chunk_index":
                                chunk_index,
                            "occurrence_index":
                                occurrence_index,
                            **row,
                        }
                    )

            chunks_by_id[
                metadata_id
            ].append(
                {
                    "file":
                        relative,
                    "chunk_index":
                        chunk_index,
                    "chunk_total":
                        chunk_total,
                    "Article_Title":
                        metadata.get(
                            "Article_Title"
                        ),
                }
            )

    nonempty_with_chunks = 0
    empty_with_zero_chunks = 0

    for metadata_id, source in (
        stage3_by_id.items()
    ):
        rows = chunks_by_id.get(
            metadata_id,
            [],
        )

        if source[
            "is_empty"
        ]:
            if rows:
                object_chunk_failures.append(
                    {
                        "type":
                            "EMPTY_STAGE3_OBJECT_PRODUCED_CHUNKS",
                        "metadata_id":
                            metadata_id,
                        "chunk_count":
                            len(
                                rows
                            ),
                    }
                )
            else:
                empty_with_zero_chunks += 1

            continue

        if not rows:
            object_chunk_failures.append(
                {
                    "type":
                        "NONEMPTY_STAGE3_OBJECT_HAS_NO_CHUNKS",
                    "metadata_id":
                        metadata_id,
                }
            )
            continue

        nonempty_with_chunks += 1

        indices = sorted(
            row[
                "chunk_index"
            ]
            for row in rows
            if isinstance(
                row.get(
                    "chunk_index"
                ),
                int,
            )
        )

        totals = {
            row.get(
                "chunk_total"
            )
            for row in rows
        }

        if (
            indices
            != list(
                range(
                    len(
                        rows
                    )
                )
            )
            or totals
            != {
                len(
                    rows
                )
            }
        ):
            object_chunk_failures.append(
                {
                    "type":
                        "CHUNK_INDEX_TOTAL_SEQUENCE",
                    "metadata_id":
                        metadata_id,
                    "actual_indices":
                        indices,
                    "totals":
                        sorted(
                            str(
                                value
                            )
                            for value in totals
                        ),
                    "expected_count":
                        len(
                            rows
                        ),
                }
            )

    aifmd_rows = []

    for metadata_id, source in (
        stage3_by_id.items()
    ):
        if (
            source[
                "document_name"
            ]
            != AIFMD_DOCUMENT
        ):
            continue

        metadata = source[
            "metadata"
        ]

        if str(
            metadata.get(
                "Article_number",
                "",
            )
            or ""
        ).strip().upper() != (
            AIFMD_ARTICLE_NUMBER
        ):
            continue

        rows = chunks_by_id.get(
            metadata_id,
            [],
        )

        aifmd_rows.append(
            {
                "metadata_id":
                    metadata_id,
                "Article_Title":
                    metadata.get(
                        "Article_Title"
                    ),
                "chunk_count":
                    len(
                        rows
                    ),
                "output_titles":
                    sorted(
                        {
                            str(
                                row.get(
                                    "Article_Title"
                                )
                            )
                            for row in rows
                        }
                    ),
            }
        )

    aifmd_distinct = (
        len(
            aifmd_rows
        )
        == 2
        and len(
            {
                row[
                    "metadata_id"
                ]
                for row in aifmd_rows
            }
        )
        == 2
        and len(
            {
                str(
                    row[
                        "Article_Title"
                    ]
                )
                for row in aifmd_rows
            }
        )
        == 2
        and all(
            row[
                "chunk_count"
            ] > 0
            and row[
                "output_titles"
            ]
            == [
                str(
                    row[
                        "Article_Title"
                    ]
                )
            ]
            for row in aifmd_rows
        )
    )

    return {
        "chunk_file_count":
            len(
                actual_chunk_files
            ),
        "chunk_output_surface_exact":
            (
                actual_paths
                == expected_paths
            ),
        "total_chunks":
            total_chunks,
        "nonempty_stage3_objects_with_chunks":
            nonempty_with_chunks,
        "empty_stage3_objects_with_zero_chunks":
            empty_with_zero_chunks,
        "structural_failure_count":
            len(
                structural_failures
            ),
        "structural_failures":
            structural_failures[:200],
        "object_chunk_failure_count":
            len(
                object_chunk_failures
            ),
        "object_chunk_failures":
            object_chunk_failures[:200],
        "legal_address_occurrence_count":
            occurrence_count,
        "legal_address_status_counts":
            dict(
                sorted(
                    status_counts.items()
                )
            ),
        "occurrence_failure_count":
            len(
                occurrence_failures
            ),
        "occurrence_failures":
            occurrence_failures[:200],
        "raw_source_article_equal_count":
            raw_article_equal_count,
        "canonicalization_required_count":
            canonicalization_required_count,
        "canonical_source_article_match_count":
            canonical_article_match_count,
        "aifmd_069A_rows":
            aifmd_rows,
        "aifmd_069A_distinct":
            aifmd_distinct,
        "green":
            (
                len(
                    actual_chunk_files
                )
                == EXPECTED_DOCUMENTS
                and actual_paths
                == expected_paths
                and total_chunks
                == EXPECTED_CHUNKS
                and nonempty_with_chunks
                == EXPECTED_NONEMPTY_OBJECTS
                and empty_with_zero_chunks
                == EXPECTED_EMPTY_PREAMBLES
                and structural_failures
                == []
                and object_chunk_failures
                == []
                and occurrence_count
                == EXPECTED_OCCURRENCES
                and dict(
                    status_counts
                )
                == EXPECTED_STATUS_COUNTS
                and occurrence_failures
                == []
                and canonical_article_match_count
                == EXPECTED_OCCURRENCES
                and raw_article_equal_count
                == EXPECTED_RAW_ARTICLE_EQUAL
                and canonicalization_required_count
                == EXPECTED_RAW_ARTICLE_MISMATCHES
                and aifmd_distinct
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1E — RECONCILED READ-ONLY FULL STAGE-4 GREEN"
    )
    print("=" * 120)

    print()
    print("1. FROZEN PRODUCTION / C1C / C1D HASH GATES")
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

    c1d_gate = (
        c1d_diagnostic_gate()
    )

    canonicalization_gate = (
        production_canonicalization_gate()
    )

    print(
        "C1C preserved HARNESS-CONTRACT RED gate:",
        c1c_gate,
    )

    print(
        "C1D GREEN diagnostic gate:",
        c1d_gate,
    )

    print(
        "production Article canonicalization probes:",
        canonicalization_gate,
    )

    if not (
        hashes_green
        and c1c_gate[
            "green"
        ]
        and c1d_gate[
            "green"
        ]
        and canonicalization_gate[
            "green"
        ]
    ):
        print(
            "P1-07C1E: ABORT — frozen/evidence/canonicalization contract changed."
        )

        return 2

    print()
    print("2. STAGE3 / PRESERVED STAGE4 BYTE SEALS")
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
        verify_tree(
            B2_WORKTREE,
            stage3_expected,
        )
    )

    stage4_gate = (
        verify_tree(
            WORKTREE,
            stage4_expected,
        )
    )

    print(
        "Stage3 seal:",
        stage3_gate,
    )

    print(
        "Stage4 seal:",
        stage4_gate,
    )

    if not (
        stage3_gate[
            "green"
        ]
        and stage4_gate[
            "green"
        ]
        and len(
            stage3_expected
        )
        == EXPECTED_DOCUMENTS
        and len(
            stage4_expected
        )
        == EXPECTED_DOCUMENTS
    ):
        print(
            "P1-07C1E: ABORT — preserved source/output byte seals changed."
        )

        return 2

    (
        stage3_by_id,
        ids_by_document,
        stage3_total,
        empty_count,
    ) = build_stage3_index(
        stage3_expected
    )

    stage3_profile_green = (
        stage3_total
        == EXPECTED_STAGE3_OBJECTS
        and len(
            stage3_by_id
        )
        == EXPECTED_STAGE3_OBJECTS
        and empty_count
        == EXPECTED_EMPTY_PREAMBLES
    )

    print(
        "Stage3 objects:",
        stage3_total,
    )

    print(
        "unique Stage3 metadata IDs:",
        len(
            stage3_by_id
        ),
    )

    print(
        "empty preambles:",
        empty_count,
    )

    print(
        "Stage3 profile GREEN:",
        stage3_profile_green,
    )

    if not stage3_profile_green:
        print(
            "P1-07C1E: ABORT — Stage3 profile changed."
        )

        return 2

    print()
    print("3. RECONCILED FULL 239,271-CHUNK / 29,515-OCCURRENCE AUDIT")
    print("-" * 120)

    audit = audit_chunk_outputs(
        stage3_by_id,
        stage4_expected,
    )

    print(
        "chunk files:",
        audit[
            "chunk_file_count"
        ],
    )

    print(
        "chunk output surface exact:",
        audit[
            "chunk_output_surface_exact"
        ],
    )

    print(
        "total chunks:",
        audit[
            "total_chunks"
        ],
    )

    print(
        "nonempty Stage3 objects with chunks:",
        audit[
            "nonempty_stage3_objects_with_chunks"
        ],
    )

    print(
        "empty Stage3 objects with zero chunks:",
        audit[
            "empty_stage3_objects_with_zero_chunks"
        ],
    )

    print(
        "structural failures:",
        audit[
            "structural_failure_count"
        ],
    )

    print(
        "object/chunk sequence failures:",
        audit[
            "object_chunk_failure_count"
        ],
    )

    print(
        "legal-address occurrences:",
        audit[
            "legal_address_occurrence_count"
        ],
    )

    print(
        "legal-address status counts:",
        audit[
            "legal_address_status_counts"
        ],
    )

    print(
        "reconciled legal-address failures:",
        audit[
            "occurrence_failure_count"
        ],
    )

    print(
        "source_article already raw-equal:",
        audit[
            "raw_source_article_equal_count"
        ],
    )

    print(
        "source_article requiring canonicalization:",
        audit[
            "canonicalization_required_count"
        ],
    )

    print(
        "canonical source_article matches:",
        audit[
            "canonical_source_article_match_count"
        ],
    )

    print(
        "AIFMD 069A rows:",
        audit[
            "aifmd_069A_rows"
        ],
    )

    print(
        "AIFMD 069A distinct:",
        audit[
            "aifmd_069A_distinct"
        ],
    )

    print(
        "reconciled full Stage4 audit GREEN:",
        audit[
            "green"
        ],
    )

    print()
    print("4. RESULT")
    print("-" * 120)

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c1c_preserved_harness_contract_red_green":
            c1c_gate[
                "green"
            ],
        "c1d_green_diagnostic_gate":
            c1d_gate[
                "green"
            ],
        "production_article_canonicalization_contract_green":
            canonicalization_gate[
                "green"
            ],
        "stage3_source_byte_seal_green":
            stage3_gate[
                "green"
            ],
        "stage4_output_byte_seal_green":
            stage4_gate[
                "green"
            ],
        "stage3_5174_objects_56_empty_preambles_green":
            stage3_profile_green,
        "exactly_256_chunked_outputs":
            (
                audit[
                    "chunk_file_count"
                ]
                == EXPECTED_DOCUMENTS
                and audit[
                    "chunk_output_surface_exact"
                ]
            ),
        "exactly_239271_chunks":
            audit[
                "total_chunks"
            ]
            == EXPECTED_CHUNKS,
        "all_5118_nonempty_objects_chunked":
            audit[
                "nonempty_stage3_objects_with_chunks"
            ]
            == EXPECTED_NONEMPTY_OBJECTS,
        "all_56_empty_preambles_zero_chunks":
            audit[
                "empty_stage3_objects_with_zero_chunks"
            ]
            == EXPECTED_EMPTY_PREAMBLES,
        "chunk_spans_metadata_sequences_green":
            (
                audit[
                    "structural_failure_count"
                ]
                == 0
                and audit[
                    "object_chunk_failure_count"
                ]
                == 0
            ),
        "exactly_29515_legal_address_occurrences":
            audit[
                "legal_address_occurrence_count"
            ]
            == EXPECTED_OCCURRENCES,
        "legal_address_status_counts_exact":
            audit[
                "legal_address_status_counts"
            ]
            == EXPECTED_STATUS_COUNTS,
        "all_29515_occurrence_schema_spans_coordinates_green":
            audit[
                "occurrence_failure_count"
            ]
            == 0,
        "all_29515_source_articles_match_production_canonical_contract":
            audit[
                "canonical_source_article_match_count"
            ]
            == EXPECTED_OCCURRENCES,
        "23176_raw_formex_vs_canonical_differences_reconciled":
            (
                audit[
                    "canonicalization_required_count"
                ]
                == EXPECTED_RAW_ARTICLE_MISMATCHES
                and audit[
                    "raw_source_article_equal_count"
                ]
                == EXPECTED_RAW_ARTICLE_EQUAL
            ),
        "aifmd_069A_articles_remain_distinct":
            audit[
                "aifmd_069A_distinct"
            ],
        "reconciled_real_stage4_integrity_green":
            audit[
                "green"
            ],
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
            "P1-07C1E",
        "status":
            (
                "GREEN"
                if not failures
                else "RED"
            ),
        "classification":
            "C1C_HARNESS_CONTRACT_RED_RECONCILED",
        "checks":
            checks,
        "failures":
            failures,
        "production_contract": {
            "source_article":
                (
                    "serialized occurrence.source_article must equal "
                    "legal_addresses._normalize_article_label("
                    "Stage3 metadata.Article_number)"
                ),
            "raw_formex_article_number_is_not_the_serialized_identity_contract":
                True,
        },
        "canonicalization_probes":
            canonicalization_gate,
        "audit":
            audit,
        "stage4_chunked_sha256sums_sha256":
            digest(
                STAGE4_SUMS
            ),
        "stage4_chunked_file_count":
            len(
                stage4_expected
            ),
        "production_code_modified":
            False,
        "stage4_invoked":
            False,
        "stage4_worktree_modified":
            False,
        "b2_worktree_modified":
            False,
        "runtime_data_input_modified":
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
        "Stage4 SHA256SUMS SHA256:",
        digest(
            STAGE4_SUMS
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
            "P1-07C1E: RED — reconciled independent audit did not close "
            "the preserved Stage4 corpus; do not promote outputs."
        )

        return 1

    print(
        "P1-07C1E: GREEN / RECONCILED REAL STAGE-4 INTEGRITY CERTIFIED — "
        "the preserved 256-document C1C execution contains exactly 239,271 "
        "chunks and 29,515 legal-address occurrences; all chunk and occurrence "
        "schemas/spans/coordinate roundtrips are valid, all serialized "
        "source_article values match the production canonical Article-label "
        "contract, the 23,176 former C1C failures are solely raw FORMEX versus "
        "canonical provenance comparisons, and AIFMD 069A objects remain "
        "distinct. No Stage4 rerun or production patch was required."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
