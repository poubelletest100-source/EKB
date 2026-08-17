from __future__ import annotations

"""
P1-07B3 — READ-ONLY SEMANTIC INTEGRITY AUDIT OF REAL STAGE-3 JSON

Consumes the completed isolated B2 Stage-3 worktree.
Does NOT invoke parsing again.
Does NOT invoke chunking.
Does NOT modify the B2 worktree.

Hard semantic gates
-------------------
- 256 exact document folders / JSON files;
- exactly 5,174 Stage-3 objects (frozen B2 result);
- every object is a dict with metadata/text/text_length;
- metadata is a dict;
- text is non-empty str;
- text_length is int and exactly len(text);
- metadata.id, Article_number, Article_Title, celex, source are non-empty;
- metadata.id exactly equals xml_parser.create_id(metadata_without_id);
- metadata CELEX canonicalizes to the owning folder base CELEX;
- metadata.source names a real XML file in the owning document/xml directory;
- content_type is article, preamble or annex (default article);
- zero duplicate metadata.id globally;
- zero duplicate article numbers within one act for content_type=article;
- legal_scopes, when present, is a list and every element is a dict;
- all 2,490 sealed source files remain byte-identical;
- sealed X17 staging remains immutable.

Diagnostic-only inventories
---------------------------
- object/content-type distribution;
- per-document object counts;
- source XML files producing zero objects;
- duplicate annex semantic numbers;
- duplicate preamble semantic numbers;
- legal_scopes coverage/count.

No network. No acquisition. No Stage 4.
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

from modules import xml_parser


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
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",
    "tests_manual/test_p1_07b1_sealed_staging_stage3_dispatch.py":
        "a60b4c87476cd78c9cffe1a98d7172a4e6411e3cd33553fc54808067d432d9e6",
    "tests_manual/test_p1_07b2_real_stage3_isolated_worktree.py":
        "dc0a5e49030dfe1bfdbefb96f0b26b0e131519309d478fd0f40da3a6cd160e14",
    "tests_manual/test_p1_06x17b/staging_manifest.json":
        "c6c7e2db8aa08adce1e508a4b7a05a344347f5523ac76b91dc7fcbe632bd0663",
    "tests_manual/test_p1_06x17b/SHA256SUMS.txt":
        "ec52d5f6879ab4ba28ce2511e6500c66183888f14a03c03c7675519c9fc50d59",
}

B2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
    / "stage3_execution_audit.json"
)

WORKTREE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
    / "worktree_documents"
)

SEALED_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x17b"
    / "staging_documents"
)

SEALED_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_06x17b"
    / "SHA256SUMS.txt"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "stage3_semantic_integrity_audit.json"
)

STAGE3_JSON_SHA256SUMS = (
    OUTPUT_DIR
    / "STAGE3_JSON_SHA256SUMS.txt"
)

EXPECTED_DOCUMENT_COUNT = 256
EXPECTED_OBJECT_COUNT = 5174
EXPECTED_SEALED_SOURCE_FILE_COUNT = 2490
EXPECTED_XML_COUNT = 899

ALLOWED_CONTENT_TYPES = {
    "article",
    "preamble",
    "annex",
}

FOLDER_RE = re.compile(
    r"^(?P<sector>[023])"
    r"(?P<year>\d{4})"
    r"(?P<kind>[RLD])"
    r"(?P<number>\d{4})"
    r"(?:-(?P<date>\d{8}))?$",
    re.IGNORECASE,
)

CELEX_RE = re.compile(
    r"(?:CELEX:)?"
    r"(?P<sector>[023])"
    r"(?P<year>\d{4})"
    r"(?P<kind>[RLD])"
    r"(?P<number>\d{4})"
    r"(?:-(?P<date>\d{8}))?",
    re.IGNORECASE,
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def canonical_base_celex(value: Any) -> str | None:
    text = str(
        value
        if value is not None
        else ""
    ).strip().upper()

    if not text:
        return None

    match = CELEX_RE.search(
        text
    )

    if not match:
        return None

    return (
        "3"
        + match.group("year")
        + match.group("kind").upper()
        + match.group("number")
    )


def folder_base_celex(
    name: str,
) -> str | None:
    match = FOLDER_RE.fullmatch(
        name
    )

    if not match:
        return None

    return (
        "3"
        + match.group("year")
        + match.group("kind").upper()
        + match.group("number")
    )


def parse_sha256sums() -> dict[str, str]:
    result = {}

    for line_number, line in enumerate(
        SEALED_SUMS.read_text(
            encoding="utf-8"
        ).splitlines(),
        start=1,
    ):
        if not line.strip():
            continue

        if "  " not in line:
            raise RuntimeError(
                f"Invalid SHA256SUMS line {line_number}"
            )

        hash_value, relative = line.split(
            "  ",
            1,
        )

        hash_value = (
            hash_value.strip()
            .lower()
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
                f"Duplicate sealed source path: {relative}"
            )

        result[
            relative
        ] = hash_value

    return result


def compare_sealed_sources(
    root: Path,
    sealed: dict[str, str],
) -> dict[str, Any]:
    missing = []
    mismatches = []

    for relative, expected in sealed.items():
        path = (
            root
            / Path(relative)
        )

        if not path.is_file():
            missing.append(
                relative
            )
            continue

        if digest(
            path
        ) != expected:
            mismatches.append(
                relative
            )

    return {
        "expected":
            len(
                sealed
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
                    sealed
                )
                == EXPECTED_SEALED_SOURCE_FILE_COUNT
                and missing
                == []
                and mismatches
                == []
            ),
    }


def b2_semantic_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not B2_EVIDENCE.is_file():
        return (
            False,
            {
                "reason":
                    "B2 evidence missing",
            },
        )

    payload = json.loads(
        B2_EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    checks = (
        payload.get("checks")
        or {}
    )

    audit = (
        payload.get(
            "stage3_output_audit"
        )
        or {}
    )

    gate = (
        payload.get("phase")
        == "P1-07B2"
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
            "sealed_source_file_count"
        )
        == EXPECTED_SEALED_SOURCE_FILE_COUNT
        and audit.get(
            "document_count"
        )
        == EXPECTED_DOCUMENT_COUNT
        and audit.get(
            "total_json_objects"
        )
        == EXPECTED_OBJECT_COUNT
        and audit.get(
            "green"
        )
        is True
        and payload.get(
            "parser_error_marker_count"
        )
        == 0
        and payload.get(
            "missing_xml_warning_count"
        )
        == 0
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "runtime_data_input_modified"
        )
        is False
        and payload.get(
            "sealed_staging_modified"
        )
        is False
        and payload.get(
            "external_network_used"
        )
        is False
        and payload.get(
            "acquisition_invoked"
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
            "execution_mode":
                payload.get(
                    "execution_mode"
                ),
            "total_json_objects":
                audit.get(
                    "total_json_objects"
                ),
            "failures":
                payload.get(
                    "failures"
                ),
        },
    )


def document_dirs() -> list[Path]:
    return sorted(
        [
            path
            for path in WORKTREE.iterdir()
            if path.is_dir()
        ],
        key=lambda path:
            path.name.casefold(),
    )


def nonempty_string(
    value: Any,
) -> bool:
    return (
        isinstance(
            value,
            str,
        )
        and bool(
            value.strip()
        )
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07B3 — READ-ONLY SEMANTIC INTEGRITY "
        "AUDIT OF REAL STAGE-3 JSON"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / B2 GREEN GATES")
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
            digest(path)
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

    b2_green, b2_summary = (
        b2_semantic_gate()
    )

    print(
        "B2 semantic GREEN gate:",
        b2_green,
    )
    print(
        "B2 summary:",
        b2_summary,
    )

    if not (
        hashes_green
        and b2_green
    ):
        print(
            "P1-07B3: ABORT — frozen real Stage-3 baseline not established."
        )
        return 2

    print()
    print("2. WORKTREE / SEALED SOURCE IMMUTABILITY GATES")
    print("-" * 120)

    if not WORKTREE.is_dir():
        print(
            "P1-07B3: ABORT — B2 worktree missing."
        )
        return 2

    sealed = parse_sha256sums()

    worktree_sources = (
        compare_sealed_sources(
            WORKTREE,
            sealed,
        )
    )

    sealed_sources = (
        compare_sealed_sources(
            SEALED_ROOT,
            sealed,
        )
    )

    dirs = document_dirs()

    xml_count = sum(
        1
        for document_dir in dirs
        for path in (
            document_dir
            / "xml"
        ).glob(
            "*.xml"
        )
        if path.is_file()
    )

    physical_green = (
        len(
            dirs
        )
        == EXPECTED_DOCUMENT_COUNT
        and xml_count
        == EXPECTED_XML_COUNT
        and worktree_sources[
            "green"
        ]
        and sealed_sources[
            "green"
        ]
    )

    print(
        "document dirs:",
        len(
            dirs
        ),
    )
    print(
        "XML files:",
        xml_count,
    )
    print(
        "worktree sealed sources exact:",
        worktree_sources[
            "green"
        ],
    )
    print(
        "X17 sealed source exact:",
        sealed_sources[
            "green"
        ],
    )
    print(
        "physical baseline exact:",
        physical_green,
    )

    if not physical_green:
        print(
            "P1-07B3: ABORT — worktree/source baseline changed."
        )
        return 2

    print()
    print("3. LOAD / AUDIT ALL 256 STAGE-3 JSON FILES")
    print("-" * 120)

    failures_by_class = defaultdict(
        list
    )

    content_types = Counter()
    object_counts_by_document = {}
    object_counts_by_source = Counter()

    all_ids = defaultdict(
        list
    )

    per_act_article_numbers = defaultdict(
        lambda:
            defaultdict(
                list
            )
    )

    per_act_annex_numbers = defaultdict(
        lambda:
            defaultdict(
                list
            )
    )

    per_act_preamble_numbers = defaultdict(
        lambda:
            defaultdict(
                list
            )
    )

    source_xml_files = set()
    source_xml_with_objects = set()

    legal_scope_documents = 0
    legal_scope_objects = 0
    legal_scope_rows = 0
    invalid_legal_scope_types = []

    total_objects = 0
    json_hash_rows = []

    for document_dir in dirs:
        folder_name = (
            document_dir.name
        )

        folder_base = (
            folder_base_celex(
                folder_name
            )
        )

        xml_dir = (
            document_dir
            / "xml"
        )

        xml_names = {
            path.name
            for path in (
                xml_dir.glob(
                    "*.xml"
                )
            )
            if path.is_file()
        }

        for xml_name in xml_names:
            source_xml_files.add(
                (
                    folder_name,
                    xml_name,
                )
            )

        json_path = (
            document_dir
            / "json"
            / f"{folder_name}.json"
        )

        if not json_path.is_file():
            failures_by_class[
                "missing_json"
            ].append(
                folder_name
            )
            continue

        json_hash_rows.append(
            (
                json_path.relative_to(
                    WORKTREE
                ).as_posix(),
                digest(
                    json_path
                ),
            )
        )

        try:
            payload = json.loads(
                json_path.read_text(
                    encoding="utf-8"
                )
            )
        except Exception as exc:
            failures_by_class[
                "json_parse_error"
            ].append(
                {
                    "document":
                        folder_name,
                    "error":
                        f"{type(exc).__name__}: {exc}",
                }
            )
            continue

        if not isinstance(
            payload,
            list,
        ):
            failures_by_class[
                "json_not_list"
            ].append(
                folder_name
            )
            continue

        object_counts_by_document[
            folder_name
        ] = len(
            payload
        )

        total_objects += len(
            payload
        )

        document_has_legal_scopes = False

        for index, obj in enumerate(
            payload
        ):
            location = {
                "document":
                    folder_name,
                "index":
                    index,
            }

            if not isinstance(
                obj,
                dict,
            ):
                failures_by_class[
                    "object_not_dict"
                ].append(
                    location
                )
                continue

            metadata = obj.get(
                "metadata"
            )

            text = obj.get(
                "text"
            )

            text_length = obj.get(
                "text_length"
            )

            if not isinstance(
                metadata,
                dict,
            ):
                failures_by_class[
                    "metadata_not_dict"
                ].append(
                    location
                )
                continue

            if not isinstance(
                text,
                str,
            ):
                failures_by_class[
                    "text_not_str"
                ].append(
                    location
                )
            elif not text.strip():
                failures_by_class[
                    "empty_text"
                ].append(
                    location
                )

            if not isinstance(
                text_length,
                int,
            ):
                failures_by_class[
                    "text_length_not_int"
                ].append(
                    location
                )
            elif isinstance(
                text,
                str,
            ) and text_length != len(
                text
            ):
                failures_by_class[
                    "text_length_mismatch"
                ].append(
                    {
                        **location,
                        "stored":
                            text_length,
                        "actual":
                            len(
                                text
                            ),
                    }
                )

            required_metadata = (
                "id",
                "Article_number",
                "Article_Title",
                "celex",
                "source",
            )

            for key in required_metadata:
                if not nonempty_string(
                    metadata.get(
                        key
                    )
                ):
                    failures_by_class[
                        "missing_metadata_value"
                    ].append(
                        {
                            **location,
                            "key":
                                key,
                        }
                    )

            metadata_id = str(
                metadata.get(
                    "id",
                    "",
                )
                or ""
            )

            article_number = str(
                metadata.get(
                    "Article_number",
                    "",
                )
                or ""
            ).strip()

            content_type = str(
                metadata.get(
                    "content_type",
                    "article",
                )
                or "article"
            ).strip().casefold()

            content_types[
                content_type
            ] += 1

            if content_type not in (
                ALLOWED_CONTENT_TYPES
            ):
                failures_by_class[
                    "unknown_content_type"
                ].append(
                    {
                        **location,
                        "content_type":
                            content_type,
                    }
                )

            metadata_without_id = {
                key:
                    value
                for key, value in (
                    metadata.items()
                )
                if key != "id"
            }

            try:
                recomputed_id = (
                    xml_parser.create_id(
                        metadata_without_id
                    )
                )
            except Exception as exc:
                failures_by_class[
                    "id_recompute_error"
                ].append(
                    {
                        **location,
                        "error":
                            f"{type(exc).__name__}: {exc}",
                    }
                )
                recomputed_id = None

            if (
                recomputed_id
                is not None
                and metadata_id
                != recomputed_id
            ):
                failures_by_class[
                    "id_recompute_mismatch"
                ].append(
                    {
                        **location,
                        "stored_id":
                            metadata_id,
                        "recomputed_id":
                            recomputed_id,
                    }
                )

            if metadata_id:
                all_ids[
                    metadata_id
                ].append(
                    {
                        **location,
                        "article_number":
                            article_number,
                        "content_type":
                            content_type,
                    }
                )

            metadata_celex = (
                canonical_base_celex(
                    metadata.get(
                        "celex"
                    )
                )
            )

            if (
                folder_base
                is None
                or metadata_celex
                != folder_base
            ):
                failures_by_class[
                    "metadata_celex_mismatch"
                ].append(
                    {
                        **location,
                        "folder_base":
                            folder_base,
                        "metadata_celex_raw":
                            metadata.get(
                                "celex"
                            ),
                        "metadata_celex_base":
                            metadata_celex,
                    }
                )

            source_name = str(
                metadata.get(
                    "source",
                    "",
                )
                or ""
            ).strip()

            if source_name not in (
                xml_names
            ):
                failures_by_class[
                    "metadata_source_not_xml"
                ].append(
                    {
                        **location,
                        "source":
                            source_name,
                    }
                )
            else:
                source_xml_with_objects.add(
                    (
                        folder_name,
                        source_name,
                    )
                )

                object_counts_by_source[
                    (
                        folder_name,
                        source_name,
                    )
                ] += 1

            if article_number:
                semantic_row = {
                    **location,
                    "metadata_id":
                        metadata_id,
                    "source":
                        source_name,
                }

                if content_type == "article":
                    per_act_article_numbers[
                        folder_name
                    ][
                        article_number.upper()
                    ].append(
                        semantic_row
                    )

                elif content_type == "annex":
                    per_act_annex_numbers[
                        folder_name
                    ][
                        article_number.upper()
                    ].append(
                        semantic_row
                    )

                elif content_type == "preamble":
                    per_act_preamble_numbers[
                        folder_name
                    ][
                        article_number.upper()
                    ].append(
                        semantic_row
                    )

            if "legal_scopes" in obj:
                legal_scope_objects += 1
                document_has_legal_scopes = (
                    True
                )

                scopes = obj.get(
                    "legal_scopes"
                )

                if not isinstance(
                    scopes,
                    list,
                ):
                    invalid_legal_scope_types.append(
                        {
                            **location,
                            "type":
                                type(
                                    scopes
                                ).__name__,
                        }
                    )
                else:
                    legal_scope_rows += len(
                        scopes
                    )

                    for scope_index, scope in enumerate(
                        scopes
                    ):
                        if not isinstance(
                            scope,
                            dict,
                        ):
                            invalid_legal_scope_types.append(
                                {
                                    **location,
                                    "scope_index":
                                        scope_index,
                                    "type":
                                        type(
                                            scope
                                        ).__name__,
                                }
                            )

            if document_has_legal_scopes:
                pass

        if document_has_legal_scopes:
            legal_scope_documents += 1

    print(
        "documents with loaded JSON:",
        len(
            object_counts_by_document
        ),
    )
    print(
        "total Stage-3 objects:",
        total_objects,
    )
    print(
        "content types:",
        dict(
            sorted(
                content_types.items()
            )
        ),
    )

    print()
    print("4. ID / SEMANTIC DUPLICATE AUDIT")
    print("-" * 120)

    duplicate_ids = {
        metadata_id:
            rows
        for metadata_id, rows in (
            all_ids.items()
        )
        if len(
            rows
        )
        > 1
    }

    duplicate_articles = []

    for document, mapping in (
        per_act_article_numbers.items()
    ):
        for article, rows in (
            mapping.items()
        ):
            if len(rows) > 1:
                duplicate_articles.append(
                    {
                        "document":
                            document,
                        "Article_number":
                            article,
                        "occurrences":
                            rows,
                    }
                )

    duplicate_annexes = []

    for document, mapping in (
        per_act_annex_numbers.items()
    ):
        for annex, rows in (
            mapping.items()
        ):
            if len(rows) > 1:
                duplicate_annexes.append(
                    {
                        "document":
                            document,
                        "Article_number":
                            annex,
                        "occurrences":
                            rows,
                    }
                )

    duplicate_preambles = []

    for document, mapping in (
        per_act_preamble_numbers.items()
    ):
        for preamble, rows in (
            mapping.items()
        ):
            if len(rows) > 1:
                duplicate_preambles.append(
                    {
                        "document":
                            document,
                        "Article_number":
                            preamble,
                        "occurrences":
                            rows,
                    }
                )

    print(
        "unique metadata IDs:",
        len(
            all_ids
        ),
    )
    print(
        "duplicate metadata IDs:",
        len(
            duplicate_ids
        ),
    )
    print(
        "duplicate Article_number within act:",
        len(
            duplicate_articles
        ),
    )
    print(
        "duplicate Annex semantic numbers (diagnostic):",
        len(
            duplicate_annexes
        ),
    )
    print(
        "duplicate Preamble semantic numbers (diagnostic):",
        len(
            duplicate_preambles
        ),
    )

    print()
    print("5. XML SOURCE PROVENANCE / LEGAL_SCOPES INVENTORY")
    print("-" * 120)

    zero_object_xml = sorted(
        source_xml_files
        - source_xml_with_objects
    )

    print(
        "XML files in worktree:",
        len(
            source_xml_files
        ),
    )
    print(
        "XML files referenced by >=1 object:",
        len(
            source_xml_with_objects
        ),
    )
    print(
        "XML files producing zero Stage-3 objects:",
        len(
            zero_object_xml
        ),
    )
    print(
        "zero-object XML sample:",
        zero_object_xml[
            :30
        ],
    )
    print(
        "documents with legal_scopes key on >=1 object:",
        legal_scope_documents,
    )
    print(
        "objects with legal_scopes key:",
        legal_scope_objects,
    )
    print(
        "total legal_scopes rows:",
        legal_scope_rows,
    )
    print(
        "invalid legal_scopes values:",
        len(
            invalid_legal_scope_types
        ),
    )

    print()
    print("6. PER-DOCUMENT OBJECT COUNT DISTRIBUTION")
    print("-" * 120)

    object_count_distribution = dict(
        sorted(
            Counter(
                object_counts_by_document.values()
            ).items()
        )
    )

    largest_documents = sorted(
        object_counts_by_document.items(),
        key=lambda row:
            (
                -row[1],
                row[0].casefold(),
            ),
    )[:20]

    smallest_documents = sorted(
        object_counts_by_document.items(),
        key=lambda row:
            (
                row[1],
                row[0].casefold(),
            ),
    )[:20]

    print(
        "object-count distribution:",
        object_count_distribution,
    )
    print(
        "largest 20 documents:",
        largest_documents,
    )
    print(
        "smallest 20 documents:",
        smallest_documents,
    )

    print()
    print("7. FINAL HARD-GATE RESULT")
    print("-" * 120)

    if duplicate_ids:
        failures_by_class[
            "duplicate_metadata_id"
        ] = [
            {
                "metadata_id":
                    metadata_id,
                "occurrences":
                    rows,
            }
            for metadata_id, rows in (
                duplicate_ids.items()
            )
        ]

    if duplicate_articles:
        failures_by_class[
            "duplicate_article_number_within_act"
        ] = (
            duplicate_articles
        )

    if invalid_legal_scope_types:
        failures_by_class[
            "invalid_legal_scopes"
        ] = (
            invalid_legal_scope_types
        )

    hard_failure_counts = {
        name:
            len(
                rows
            )
        for name, rows in (
            failures_by_class.items()
        )
        if rows
    }

    object_structure_green = (
        total_objects
        == EXPECTED_OBJECT_COUNT
        and len(
            object_counts_by_document
        )
        == EXPECTED_DOCUMENT_COUNT
        and hard_failure_counts
        == {}
    )

    source_provenance_green = (
        len(
            source_xml_files
        )
        == EXPECTED_XML_COUNT
        and not failures_by_class.get(
            "metadata_source_not_xml"
        )
    )

    semantic_identity_green = (
        not failures_by_class.get(
            "metadata_celex_mismatch"
        )
        and not failures_by_class.get(
            "id_recompute_mismatch"
        )
        and not failures_by_class.get(
            "duplicate_metadata_id"
        )
        and not failures_by_class.get(
            "duplicate_article_number_within_act"
        )
    )

    checks = {
        "hashes_green":
            hashes_green,
        "b2_real_stage3_green":
            b2_green,
        "worktree_and_sealed_sources_immutable":
            physical_green,
        "stage3_256_json_5174_objects_exact":
            (
                len(
                    object_counts_by_document
                )
                == EXPECTED_DOCUMENT_COUNT
                and total_objects
                == EXPECTED_OBJECT_COUNT
            ),
        "all_objects_structurally_valid":
            object_structure_green,
        "all_metadata_ids_recompute_exact":
            not bool(
                failures_by_class.get(
                    "id_recompute_mismatch"
                )
                or failures_by_class.get(
                    "id_recompute_error"
                )
            ),
        "all_metadata_celex_match_folder_identity":
            not bool(
                failures_by_class.get(
                    "metadata_celex_mismatch"
                )
            ),
        "all_metadata_sources_reference_real_xml":
            source_provenance_green,
        "zero_duplicate_metadata_ids":
            len(
                duplicate_ids
            )
            == 0,
        "zero_duplicate_article_numbers_within_act":
            len(
                duplicate_articles
            )
            == 0,
        "legal_scopes_schema_valid_when_present":
            len(
                invalid_legal_scope_types
            )
            == 0,
        "semantic_stage3_ready_for_chunking_audit":
            (
                object_structure_green
                and source_provenance_green
                and semantic_identity_green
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

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    STAGE3_JSON_SHA256SUMS.write_text(
        "".join(
            f"{hash_value}  {relative}\n"
            for relative, hash_value in sorted(
                json_hash_rows,
                key=lambda row:
                    row[
                        0
                    ].casefold(),
            )
        ),
        encoding="utf-8",
        newline="",
    )

    payload = {
        "phase":
            "P1-07B3",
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
        "hard_failure_counts":
            hard_failure_counts,
        "document_count":
            len(
                object_counts_by_document
            ),
        "total_objects":
            total_objects,
        "content_type_distribution":
            dict(
                sorted(
                    content_types.items()
                )
            ),
        "unique_metadata_ids":
            len(
                all_ids
            ),
        "duplicate_metadata_ids":
            {
                key:
                    value
                for key, value in (
                    duplicate_ids.items()
                )
            },
        "duplicate_articles":
            duplicate_articles,
        "duplicate_annexes_diagnostic":
            duplicate_annexes,
        "duplicate_preambles_diagnostic":
            duplicate_preambles,
        "xml_file_count":
            len(
                source_xml_files
            ),
        "xml_files_referenced_by_objects":
            len(
                source_xml_with_objects
            ),
        "zero_object_xml_count":
            len(
                zero_object_xml
            ),
        "zero_object_xml":
            zero_object_xml,
        "legal_scope_documents":
            legal_scope_documents,
        "legal_scope_objects":
            legal_scope_objects,
        "legal_scope_rows":
            legal_scope_rows,
        "invalid_legal_scope_values":
            invalid_legal_scope_types,
        "object_count_distribution":
            object_count_distribution,
        "largest_documents":
            largest_documents,
        "smallest_documents":
            smallest_documents,
        "object_counts_by_document":
            object_counts_by_document,
        "object_counts_by_source": [
            {
                "document":
                    document,
                "source":
                    source,
                "objects":
                    count,
            }
            for (
                document,
                source
            ), count in sorted(
                object_counts_by_source.items(),
                key=lambda row:
                    (
                        row[0][0].casefold(),
                        row[0][1].casefold(),
                    ),
            )
        ],
        "stage3_json_sha256sums":
            str(
                STAGE3_JSON_SHA256SUMS
            ),
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "runtime_data_input_modified":
            False,
        "b2_worktree_modified":
            False,
        "sealed_staging_modified":
            False,
        "external_network_used":
            False,
        "acquisition_invoked":
            False,
        "stage3_parser_invoked":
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
        "Stage3 JSON SHA256SUMS:",
        STAGE3_JSON_SHA256SUMS.relative_to(
            ROOT
        ),
    )
    print(
        "Stage3 JSON SHA256SUMS SHA256:",
        digest(
            STAGE3_JSON_SHA256SUMS
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Production corpus modified:",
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
        "Sealed staging modified:",
        False,
    )
    print(
        "External network used:",
        False,
    )
    print(
        "Acquisition invoked:",
        False,
    )
    print(
        "Stage-3 parser invoked:",
        False,
    )
    print(
        "Stage 4 invoked:",
        False,
    )

    if failures:
        print(
            "P1-07B3: RED / SEMANTIC DIAGNOSTIC REQUIRED — "
            "preserve the B2 worktree and do not run chunking yet."
        )
        return 1

    print(
        "P1-07B3: GREEN / SEMANTIC STAGE-3 SEALED — "
        "all 5,174 Stage-3 objects across the 256-document worktree have "
        "valid structure, exact metadata IDs, matching CELEX/source provenance, "
        "zero duplicate IDs, zero duplicate Article identities, and are ready "
        "for an isolated Stage-4 chunking audit."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
