from __future__ import annotations

"""
P1-07C1C — POST-PATCH ISOLATED REAL STAGE-4 CHUNKING + INTEGRITY AUDIT

Consumes the semantically sealed P1-07B3C Stage-3 corpus and executes the
REAL production initial Stage-4 chunking path on a JSON-only isolated worktree.

Safety
------
- Never calls chunking.run(); therefore recursive acquisition is NOT invoked.
- Calls only chunking.chunk_all_json_files(isolated_worktree).
- Never writes into B2 worktree, X17 staging, or data/input.
- Copies exactly the 256 sealed Stage-3 JSON inputs into a dedicated worktree.
- Preserves a partial/failed worktree for diagnosis; no silent reset.

Hard audit
----------
- frozen production/evidence hashes;
- B3C semantic GREEN gate;
- 256 source JSON SHA256 exact before/after chunking;
- exactly 256 generated *_chunked.json files;
- every non-empty Stage-3 object produces >=1 chunk;
- exactly 56 known empty structural preambles produce zero chunks;
- every chunk maps to exactly one Stage-3 metadata.id;
- source span round-trip exact for every chunk;
- chunk_index/chunk_total complete and contiguous for every source object;
- inherited Stage-3 metadata preserved exactly;
- legal_address_occurrences schema exact;
- every legal-address source span and chunk-local span round-trips exactly;
- every legal-address occurrence is attached to exactly one chunk payload;
- AIFMD 069A/69-a objects remain distinct by metadata.id/title;
- no network, acquisition, recursive reference crawl, Stage-3 parse, or
  production corpus write.
"""

from collections import Counter, defaultdict
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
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
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",
    "tests_manual/test_p1_07b3c_reconciled_semantic_stage3_green.py":
        "2d402b6acea2f0364c5e65e381c4c7ff008f378c41dba8d4778ee1a58e8f5492",
    "tests_manual/test_p1_07b3c/RECONCILED_STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
    "tests_manual/test_p1_07c1b5_independent_post_patch_behavioral_green.py":
        "8365010005c7a9eec6266b32c95b76f887fbff7dab2541e2b81e3ccc330c1c31",
    "tests_manual/test_p1_06x17b/staging_manifest.json":
        "c6c7e2db8aa08adce1e508a4b7a05a344347f5523ac76b91dc7fcbe632bd0663",
    "tests_manual/test_p1_06x17b/SHA256SUMS.txt":
        "ec52d5f6879ab4ba28ce2511e6500c66183888f14a03c03c7675519c9fc50d59",
}

B3C_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3c"
    / "reconciled_stage3_semantic_green.json"
)

B5_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1b5"
    / "independent_post_patch_behavioral_green.json"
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

CAMPAIGN_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
)

WORKTREE = (
    CAMPAIGN_ROOT
    / "stage4_worktree"
)

TEMP_WORKTREE = (
    CAMPAIGN_ROOT
    / "stage4_worktree.tmp"
)

STAGE4_LOG = (
    CAMPAIGN_ROOT
    / "stage4_chunking.log"
)

OUTPUT_JSON = (
    CAMPAIGN_ROOT
    / "real_stage4_integrity_audit.json"
)

STAGE4_SUMS = (
    CAMPAIGN_ROOT
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

EXPECTED_DOCUMENTS = 256
EXPECTED_STAGE3_OBJECTS = 5174
EXPECTED_EMPTY_PREAMBLES = 56
EXPECTED_NONEMPTY_OBJECTS = (
    EXPECTED_STAGE3_OBJECTS
    - EXPECTED_EMPTY_PREAMBLES
)

AIFMD_DOCUMENT = "02011L0061-20260416"
AIFMD_ARTICLE_NUMBER = "069A"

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


class AuditError(RuntimeError):
    pass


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


def atomic_json_write(
    path: Path,
    payload: dict[str, Any],
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    tmp = path.with_suffix(
        path.suffix + ".tmp"
    )
    tmp.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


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
            raise AuditError(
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
            raise AuditError(
                f"Duplicate Stage3 checksum path: {relative}"
            )

        result[
            relative
        ] = hash_value.strip().lower()

    return result


def b3c_gate() -> tuple[bool, dict[str, Any]]:
    if not B3C_EVIDENCE.is_file():
        return (
            False,
            {
                "reason":
                    "B3C evidence missing",
            },
        )

    payload = load_json(
        B3C_EVIDENCE
    )

    checks = (
        payload.get(
            "checks"
        )
        or {}
    )

    gate = (
        payload.get("phase")
        == "P1-07B3C"
        and payload.get("status")
        == "GREEN"
        and bool(checks)
        and all(
            value is True
            for value in checks.values()
        )
        and payload.get("failures")
        == []
        and payload.get(
            "document_count"
        )
        == EXPECTED_DOCUMENTS
        and payload.get(
            "total_objects"
        )
        == EXPECTED_STAGE3_OBJECTS
        and payload.get(
            "empty_preamble_count"
        )
        == EXPECTED_EMPTY_PREAMBLES
        and payload.get(
            "duplicate_metadata_id_count"
        )
        == 0
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "b2_worktree_modified"
        )
        is False
        and payload.get(
            "stage4_files_written"
        )
        is False
    )

    return (
        gate,
        {
            "status":
                payload.get(
                    "status"
                ),
            "document_count":
                payload.get(
                    "document_count"
                ),
            "total_objects":
                payload.get(
                    "total_objects"
                ),
            "empty_preamble_count":
                payload.get(
                    "empty_preamble_count"
                ),
            "failures":
                payload.get(
                    "failures"
                ),
        },
    )


def b5_gate() -> tuple[bool, dict[str, Any]]:
    if not B5_EVIDENCE.is_file():
        return (
            False,
            {
                "reason":
                    "B5 evidence missing",
            },
        )

    payload = load_json(
        B5_EVIDENCE
    )

    checks = (
        payload.get(
            "checks"
        )
        or {}
    )

    gate = (
        payload.get("phase")
        == "P1-07C1B5"
        and payload.get("status")
        == "GREEN"
        and bool(checks)
        and all(
            value is True
            for value in checks.values()
        )
        and payload.get("failures")
        == []
        and payload.get(
            "current_chunking_sha256"
        )
        == "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917"
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "production_corpus_modified"
        )
        is False
        and payload.get(
            "b2_worktree_modified"
        )
        is False
        and payload.get(
            "stage4_invoked"
        )
        is False
    )

    return (
        gate,
        {
            "status":
                payload.get(
                    "status"
                ),
            "current_chunking_sha256":
                payload.get(
                    "current_chunking_sha256"
                ),
            "failures":
                payload.get(
                    "failures"
                ),
            "post_patch_behavioral_green":
                checks.get(
                    "post_patch_behavioral_green"
                ),
        },
    )


def stage3_source_path(
    relative: str,
) -> Path:
    return (
        B2_WORKTREE
        / Path(
            relative
        )
    )


def stage4_source_path(
    relative: str,
) -> Path:
    return (
        WORKTREE
        / Path(
            relative
        )
    )


def compare_json_inputs(
    root: Path,
    expected: dict[str, str],
) -> dict[str, Any]:
    missing = []
    mismatches = []

    for relative, expected_hash in (
        expected.items()
    ):
        path = (
            root
            / Path(
                relative
            )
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
        "expected_count":
            len(
                expected
            ),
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
                len(
                    expected
                )
                == EXPECTED_DOCUMENTS
                and missing
                == []
                and mismatches
                == []
            ),
    }


def generated_chunk_files(
    root: Path,
) -> list[Path]:
    return sorted(
        [
            path
            for path in root.glob(
                "*/json/*_chunked.json"
            )
            if path.is_file()
        ],
        key=lambda path:
            path.as_posix().casefold(),
    )


def build_worktree(
    expected: dict[str, str],
) -> str:
    CAMPAIGN_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    if TEMP_WORKTREE.exists():
        raise AuditError(
            "Temporary C1 worktree already exists; refusing silent reset: "
            f"{TEMP_WORKTREE}"
        )

    if WORKTREE.exists():
        return "EXISTING"

    TEMP_WORKTREE.mkdir(
        parents=True,
        exist_ok=False,
    )

    for relative, expected_hash in sorted(
        expected.items()
    ):
        source = (
            B2_WORKTREE
            / Path(
                relative
            )
        )

        if not source.is_file():
            raise AuditError(
                f"Missing B2 Stage3 JSON: {source}"
            )

        if digest(
            source
        ) != expected_hash:
            raise AuditError(
                f"B2 Stage3 JSON hash mismatch: {source}"
            )

        destination = (
            TEMP_WORKTREE
            / Path(
                relative
            )
        )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        shutil.copy2(
            source,
            destination,
        )

    temp_compare = compare_json_inputs(
        TEMP_WORKTREE,
        expected,
    )

    if not temp_compare[
        "green"
    ]:
        raise AuditError(
            f"Temporary Stage4 worktree failed hash gate: {temp_compare}"
        )

    if generated_chunk_files(
        TEMP_WORKTREE
    ):
        raise AuditError(
            "Temporary Stage4 worktree unexpectedly contains chunk outputs."
        )

    TEMP_WORKTREE.rename(
        WORKTREE
    )

    return "BUILT_NEW"


def load_stage3_documents(
    expected: dict[str, str],
) -> tuple[
    dict[str, dict],
    dict[str, list[str]],
    int,
    int,
]:
    by_id = {}
    ids_by_document = defaultdict(
        list
    )
    empty_count = 0
    total = 0

    for relative in sorted(
        expected
    ):
        path = stage4_source_path(
            relative
        )

        payload = load_json(
            path
        )

        if not isinstance(
            payload,
            list,
        ):
            raise AuditError(
                f"Stage3 source is not a list: {path}"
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
                    f"Stage3 object not dict: {document_name}[{index}]"
                )

            metadata = obj.get(
                "metadata",
                {},
            )

            if not isinstance(
                metadata,
                dict,
            ):
                raise AuditError(
                    f"Stage3 metadata not dict: {document_name}[{index}]"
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
                    f"Missing Stage3 metadata.id: {document_name}[{index}]"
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

            content_type = str(
                metadata.get(
                    "content_type",
                    "article",
                )
                or "article"
            ).strip().casefold()

            is_empty = not text.strip()

            if is_empty:
                empty_count += 1

                if content_type != "preamble":
                    raise AuditError(
                        "Reconciled Stage3 contract changed: "
                        f"empty non-preamble {metadata_id}"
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
                "object":
                    obj,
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


def audit_occurrence(
    payload: Any,
    *,
    source_text: str,
    chunk_text: str,
    source_article: str,
) -> list[dict[str, Any]]:
    failures = []

    if not isinstance(
        payload,
        dict,
    ):
        return [
            {
                "type":
                    "OCCURRENCE_NOT_DICT",
            }
        ]

    missing_keys = sorted(
        OCCURRENCE_REQUIRED_KEYS
        - set(
            payload.keys()
        )
    )

    if missing_keys:
        failures.append(
            {
                "type":
                    "OCCURRENCE_MISSING_KEYS",
                "keys":
                    missing_keys,
            }
        )
        return failures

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
        failures.append(
            {
                "type":
                    "OCCURRENCE_SPAN_NOT_INT",
                "error":
                    f"{type(exc).__name__}: {exc}",
            }
        )
        return failures

    matched = str(
        payload.get(
            "matched_text",
            "",
        )
        or ""
    )

    if not (
        0 <= source_start
        <= source_end
        <= len(
            source_text
        )
        and source_text[
            source_start:
            source_end
        ]
        == matched
    ):
        failures.append(
            {
                "type":
                    "OCCURRENCE_SOURCE_ROUNDTRIP",
                "span":
                    [
                        source_start,
                        source_end,
                    ],
                "matched_text":
                    matched,
            }
        )

    if not (
        0 <= local_start
        <= local_end
        <= len(
            chunk_text
        )
        and chunk_text[
            local_start:
            local_end
        ]
        == matched
    ):
        failures.append(
            {
                "type":
                    "OCCURRENCE_CHUNK_ROUNDTRIP",
                "span":
                    [
                        local_start,
                        local_end,
                    ],
                "matched_text":
                    matched,
            }
        )

    if str(
        payload.get(
            "source_article",
            "",
        )
        or ""
    ) != source_article:
        failures.append(
            {
                "type":
                    "OCCURRENCE_SOURCE_ARTICLE_MISMATCH",
                "expected":
                    source_article,
                "actual":
                    payload.get(
                        "source_article"
                    ),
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

    return failures


def audit_chunk_outputs(
    stage3_by_id: dict[str, dict],
    expected_source_files: dict[str, str],
) -> dict[str, Any]:
    chunk_files = generated_chunk_files(
        WORKTREE
    )

    expected_chunk_paths = {
        (
            Path(relative).parent
            / (
                Path(relative).stem
                + "_chunked.json"
            )
        ).as_posix()
        for relative in expected_source_files
    }

    actual_chunk_paths = {
        path.relative_to(
            WORKTREE
        ).as_posix()
        for path in chunk_files
    }

    missing_chunk_files = sorted(
        expected_chunk_paths
        - actual_chunk_paths
    )

    extra_chunk_files = sorted(
        actual_chunk_paths
        - expected_chunk_paths
    )

    chunks_by_id = defaultdict(
        list
    )
    structural_failures = []
    occurrence_failures = []
    status_counts = Counter()
    occurrence_count = 0
    total_chunks = 0
    chunk_hash_rows = []

    for chunk_file in chunk_files:
        chunk_hash_rows.append(
            (
                chunk_file.relative_to(
                    WORKTREE
                ).as_posix(),
                digest(
                    chunk_file
                ),
            )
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
                    "file":
                        str(
                            chunk_file
                        ),
                    "type":
                        "CHUNK_FILE_NOT_LIST",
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
                        "file":
                            str(
                                chunk_file
                            ),
                        "index":
                            file_index,
                        "type":
                            "CHUNK_NOT_DICT",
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
                        "file":
                            str(
                                chunk_file
                            ),
                        "index":
                            file_index,
                        "type":
                            "METADATA_NOT_DICT",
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

            if metadata_id not in stage3_by_id:
                structural_failures.append(
                    {
                        "file":
                            str(
                                chunk_file
                            ),
                        "index":
                            file_index,
                        "type":
                            "UNKNOWN_STAGE3_ID",
                        "metadata_id":
                            metadata_id,
                    }
                )
                continue

            source = stage3_by_id[
                metadata_id
            ]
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
                        "metadata_id":
                            metadata_id,
                        "type":
                            "EMPTY_OR_NONSTRING_CHUNK_TEXT",
                    }
                )
                continue

            if text_length != len(
                text
            ):
                structural_failures.append(
                    {
                        "metadata_id":
                            metadata_id,
                        "type":
                            "CHUNK_TEXT_LENGTH_MISMATCH",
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
                            "metadata_id":
                                metadata_id,
                            "type":
                                "INHERITED_METADATA_MISMATCH",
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
                        "metadata_id":
                            metadata_id,
                        "type":
                            "CHUNK_INDEX_OR_SPAN_NOT_INT",
                    }
                )
            elif not (
                0 <= start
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
                        "metadata_id":
                            metadata_id,
                        "type":
                            "CHUNK_SOURCE_ROUNDTRIP",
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
                        "metadata_id":
                            metadata_id,
                        "type":
                            "LEGAL_ADDRESS_OCCURRENCES_NOT_LIST",
                    }
                )
                occurrences = []

            source_article = str(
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

                rows = audit_occurrence(
                    occurrence,
                    source_text=source_text,
                    chunk_text=text,
                    source_article=source_article,
                )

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
                        chunk_file.relative_to(
                            WORKTREE
                        ).as_posix(),
                    "chunk_index":
                        chunk_index,
                    "chunk_total":
                        chunk_total,
                    "text_length":
                        len(
                            text
                        ),
                    "Article_Title":
                        metadata.get(
                            "Article_Title"
                        ),
                    "Article_number":
                        metadata.get(
                            "Article_number"
                        ),
                    "occurrence_count":
                        len(
                            occurrences
                        ),
                }
            )

    object_chunk_failures = []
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
                        "metadata_id":
                            metadata_id,
                        "type":
                            "EMPTY_STAGE3_OBJECT_PRODUCED_CHUNKS",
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
                    "metadata_id":
                        metadata_id,
                    "type":
                        "NONEMPTY_STAGE3_OBJECT_HAS_NO_CHUNKS",
                }
            )
            continue

        nonempty_with_chunks += 1

        actual_indices = sorted(
            row[
                "chunk_index"
            ]
            for row in rows
            if isinstance(
                row[
                    "chunk_index"
                ],
                int,
            )
        )

        totals = {
            row[
                "chunk_total"
            ]
            for row in rows
        }

        expected_indices = list(
            range(
                len(
                    rows
                )
            )
        )

        if (
            actual_indices
            != expected_indices
            or totals
            != {
                len(
                    rows
                )
            }
        ):
            object_chunk_failures.append(
                {
                    "metadata_id":
                        metadata_id,
                    "type":
                        "CHUNK_INDEX_TOTAL_SEQUENCE",
                    "actual_indices":
                        actual_indices,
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
        if source[
            "document_name"
        ] != AIFMD_DOCUMENT:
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
        ).strip().upper() != AIFMD_ARTICLE_NUMBER:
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
                                row[
                                    "Article_Title"
                                ]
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
                chunk_files
            ),
        "missing_chunk_files":
            missing_chunk_files,
        "extra_chunk_files":
            extra_chunk_files,
        "total_chunks":
            total_chunks,
        "source_object_ids_with_chunks":
            len(
                chunks_by_id
            ),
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
        "aifmd_069A_rows":
            aifmd_rows,
        "aifmd_069A_distinct":
            aifmd_distinct,
        "chunk_hash_rows":
            chunk_hash_rows,
        "green":
            (
                len(
                    chunk_files
                )
                == EXPECTED_DOCUMENTS
                and missing_chunk_files
                == []
                and extra_chunk_files
                == []
                and total_chunks
                > 0
                and nonempty_with_chunks
                == EXPECTED_NONEMPTY_OBJECTS
                and empty_with_zero_chunks
                == EXPECTED_EMPTY_PREAMBLES
                and structural_failures
                == []
                and object_chunk_failures
                == []
                and occurrence_failures
                == []
                and aifmd_distinct
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C1C — POST-PATCH ISOLATED REAL STAGE-4 CHUNKING + INTEGRITY AUDIT"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / B3C + B5 GREEN GATES")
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

    b3c_green, b3c_summary = (
        b3c_gate()
    )

    print(
        "B3C semantic GREEN gate:",
        b3c_green,
    )
    print(
        "B3C summary:",
        b3c_summary,
    )

    b5_green, b5_summary = (
        b5_gate()
    )

    print(
        "B5 independent post-patch GREEN gate:",
        b5_green,
    )
    print(
        "B5 summary:",
        b5_summary,
    )

    if not (
        hashes_green
        and b3c_green
        and b5_green
    ):
        print(
            "P1-07C1C: ABORT — frozen Stage-3 / post-patch Stage-4 contract not established."
        )
        return 2

    print()
    print("2. STAGE-3 JSON INPUT SEAL / ISOLATED WORKTREE")
    print("-" * 120)

    expected_inputs = (
        parse_stage3_sums()
    )

    b2_input_gate = (
        compare_json_inputs(
            B2_WORKTREE,
            expected_inputs,
        )
    )

    print(
        "sealed Stage3 JSON entries:",
        len(
            expected_inputs
        ),
    )
    print(
        "B2 source JSON exact:",
        b2_input_gate[
            "green"
        ],
    )

    if not b2_input_gate[
        "green"
    ]:
        print(
            "P1-07C1C: ABORT — B2 Stage3 JSON no longer matches B3C seal."
        )
        return 2

    build_mode = build_worktree(
        expected_inputs
    )

    worktree_input_pre = (
        compare_json_inputs(
            WORKTREE,
            expected_inputs,
        )
    )

    existing_chunks = (
        generated_chunk_files(
            WORKTREE
        )
    )

    print(
        "build mode:",
        build_mode,
    )
    print(
        "Stage4 worktree:",
        WORKTREE,
    )
    print(
        "worktree source JSON exact before Stage4:",
        worktree_input_pre[
            "green"
        ],
    )
    print(
        "pre-existing chunk files:",
        len(
            existing_chunks
        ),
    )

    if not worktree_input_pre[
        "green"
    ]:
        print(
            "P1-07C1C: ABORT — isolated Stage4 source copy is not exact."
        )
        return 2

    if (
        existing_chunks
        and len(
            existing_chunks
        )
        != EXPECTED_DOCUMENTS
    ):
        print(
            "P1-07C1C: ABORT — partial existing Stage4 output detected; "
            "preserve it for diagnosis and do not silently resume/reset."
        )
        return 2

    stage3_by_id, _, stage3_total, empty_count = (
        load_stage3_documents(
            expected_inputs
        )
    )

    stage3_profile_green = (
        len(
            stage3_by_id
        )
        == EXPECTED_STAGE3_OBJECTS
        and stage3_total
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
        "empty structural preambles:",
        empty_count,
    )
    print(
        "Stage3 input profile exact:",
        stage3_profile_green,
    )

    if not stage3_profile_green:
        print(
            "P1-07C1C: ABORT — Stage3 object profile changed."
        )
        return 2

    print()
    print("3. REAL PRODUCTION INITIAL STAGE-4 EXECUTION")
    print("-" * 120)

    if len(
        existing_chunks
    ) == EXPECTED_DOCUMENTS:
        execution_mode = (
            "VALIDATE_EXISTING"
        )
        summary = None
        print(
            "Complete existing Stage4 output detected; validating without rerun."
        )
    else:
        buffer = io.StringIO()

        try:
            with (
                redirect_stdout(
                    buffer
                ),
                redirect_stderr(
                    buffer
                ),
            ):
                summary = (
                    chunking.chunk_all_json_files(
                        WORKTREE
                    )
                )
        except Exception:
            STAGE4_LOG.write_text(
                buffer.getvalue(),
                encoding="utf-8",
                newline="",
            )
            raise

        STAGE4_LOG.write_text(
            buffer.getvalue(),
            encoding="utf-8",
            newline="",
        )
        execution_mode = (
            "EXECUTED"
        )

    if summary is not None:
        summary_green = (
            isinstance(
                summary,
                dict,
            )
            and len(
                summary
            )
            == EXPECTED_DOCUMENTS
            and all(
                isinstance(
                    value,
                    int,
                )
                and value > 0
                for value in summary.values()
            )
        )
        summary_total = sum(
            summary.values()
        ) if isinstance(
            summary,
            dict,
        ) else None
    else:
        summary_green = True
        summary_total = None

    print(
        "execution mode:",
        execution_mode,
    )
    print(
        "summary entries:",
        (
            len(
                summary
            )
            if isinstance(
                summary,
                dict,
            )
            else None
        ),
    )
    print(
        "summary total chunks:",
        summary_total,
    )
    print(
        "summary green:",
        summary_green,
    )
    print(
        "Stage4 log:",
        (
            STAGE4_LOG.relative_to(
                ROOT
            )
            if STAGE4_LOG.exists()
            else None
        ),
    )

    print()
    print("4. INDEPENDENT FULL CHUNK / PROVENANCE AUDIT")
    print("-" * 120)

    audit = audit_chunk_outputs(
        stage3_by_id,
        expected_inputs,
    )

    print(
        "chunk files:",
        audit[
            "chunk_file_count"
        ],
    )
    print(
        "missing chunk files:",
        audit[
            "missing_chunk_files"
        ],
    )
    print(
        "extra chunk files:",
        audit[
            "extra_chunk_files"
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
        "legal-address occurrences attached:",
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
        "legal-address span/schema failures:",
        audit[
            "occurrence_failure_count"
        ],
    )
    print(
        "AIFMD 069A output rows:",
        audit[
            "aifmd_069A_rows"
        ],
    )
    print(
        "AIFMD 069A remains distinct:",
        audit[
            "aifmd_069A_distinct"
        ],
    )
    print(
        "full Stage4 output audit green:",
        audit[
            "green"
        ],
    )

    print()
    print("5. INPUT IMMUTABILITY AFTER STAGE 4")
    print("-" * 120)

    worktree_input_post = (
        compare_json_inputs(
            WORKTREE,
            expected_inputs,
        )
    )

    b2_input_post = (
        compare_json_inputs(
            B2_WORKTREE,
            expected_inputs,
        )
    )

    print(
        "Stage4 worktree source JSON unchanged:",
        worktree_input_post[
            "green"
        ],
    )
    print(
        "B2 Stage3 source JSON unchanged:",
        b2_input_post[
            "green"
        ],
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    if (
        summary_total is not None
        and summary_total
        != audit[
            "total_chunks"
        ]
    ):
        summary_matches_audit = False
    else:
        summary_matches_audit = True

    checks = {
        "hashes_green":
            hashes_green,
        "b3c_semantic_stage3_green":
            b3c_green,
        "b5_independent_post_patch_stage4_code_green":
            b5_green,
        "sealed_stage3_inputs_256_exact":
            b2_input_gate[
                "green"
            ],
        "isolated_worktree_inputs_exact_before_stage4":
            worktree_input_pre[
                "green"
            ],
        "stage3_5174_objects_56_empty_preambles_exact":
            stage3_profile_green,
        "real_stage4_summary_256_green":
            summary_green,
        "stage4_summary_matches_independent_chunk_count":
            summary_matches_audit,
        "exactly_256_chunked_outputs":
            (
                audit[
                    "chunk_file_count"
                ]
                == EXPECTED_DOCUMENTS
                and audit[
                    "missing_chunk_files"
                ]
                == []
                and audit[
                    "extra_chunk_files"
                ]
                == []
            ),
        "all_5118_nonempty_stage3_objects_chunked":
            audit[
                "nonempty_stage3_objects_with_chunks"
            ]
            == EXPECTED_NONEMPTY_OBJECTS,
        "all_56_empty_preambles_zero_chunks":
            audit[
                "empty_stage3_objects_with_zero_chunks"
            ]
            == EXPECTED_EMPTY_PREAMBLES,
        "all_chunk_source_spans_and_metadata_green":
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
        "all_legal_address_payload_spans_schema_green":
            audit[
                "occurrence_failure_count"
            ]
            == 0,
        "aifmd_069A_articles_remain_distinct":
            audit[
                "aifmd_069A_distinct"
            ],
        "stage4_worktree_source_json_immutable":
            worktree_input_post[
                "green"
            ],
        "b2_stage3_source_json_immutable":
            b2_input_post[
                "green"
            ],
        "real_initial_stage4_integrity_green":
            (
                b5_green
                and audit[
                    "green"
                ]
                and summary_green
                and summary_matches_audit
                and worktree_input_post[
                    "green"
                ]
                and b2_input_post[
                    "green"
                ]
            ),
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

    STAGE4_SUMS.write_text(
        "".join(
            f"{hash_value}  {relative}\n"
            for relative, hash_value in sorted(
                audit[
                    "chunk_hash_rows"
                ],
                key=lambda row:
                    row[
                        0
                    ].casefold(),
            )
        ),
        encoding="utf-8",
        newline="",
    )

    evidence_audit = {
        key:
            value
        for key, value in (
            audit.items()
        )
        if key not in {
            "chunk_hash_rows",
        }
    }

    payload = {
        "phase":
            "P1-07C1C",
        "status":
            (
                "GREEN"
                if not failures
                else "RED"
            ),
        "execution_mode":
            execution_mode,
        "build_mode":
            build_mode,
        "checks":
            checks,
        "failures":
            failures,
        "stage3_object_count":
            stage3_total,
        "stage3_empty_preamble_count":
            empty_count,
        "b5_summary":
            b5_summary,
        "summary":
            summary,
        "audit":
            evidence_audit,
        "stage4_sha256sums":
            str(
                STAGE4_SUMS
            ),
        "stage4_sha256sums_sha256":
            digest(
                STAGE4_SUMS
            ),
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "runtime_data_input_modified":
            False,
        "b2_worktree_modified":
            False,
        "x17_sealed_staging_modified":
            False,
        "external_network_used":
            False,
        "acquisition_invoked":
            False,
        "recursive_reference_crawl_invoked":
            False,
        "stage3_parser_invoked":
            False,
        "real_initial_stage4_invoked":
            execution_mode
            == "EXECUTED",
    }

    atomic_json_write(
        OUTPUT_JSON,
        payload,
    )

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(
            ROOT
        ),
    )
    print(
        "Stage4 SHA256SUMS:",
        STAGE4_SUMS.relative_to(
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
        "runtime data/input modified:",
        False,
    )
    print(
        "B2 worktree modified:",
        False,
    )
    print(
        "External network used:",
        False,
    )
    print(
        "Recursive reference crawl invoked:",
        False,
    )

    if failures:
        print(
            "P1-07C1C: RED — preserve the isolated Stage4 worktree and "
            "do not promote chunked outputs; diagnose the failing invariant."
        )
        return 1

    print(
        "P1-07C1C: GREEN / POST-PATCH REAL STAGE-4 SEALED — production chunking "
        "successfully processed the independently certified post-patch 256-document Stage-3 corpus in "
        "isolation; every non-empty source object has exact-provenance chunks, "
        "the 56 structural empty preambles produce zero chunks, all serialized "
        "legal-address spans round-trip, the AIFMD 069A legal identities remain "
        "distinct, and all sealed Stage-3 inputs remain byte-identical."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
