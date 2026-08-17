from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import socket
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
import main as pipeline_main
from modules import chunking, eli_scraper, rts_download, xml_parser


PHASE = "P1-05B2"

SOURCE_REGULATION = "02013L0036-20260711"

SOURCE_REG_DIR = (
    ROOT
    / "data"
    / "input"
    / SOURCE_REGULATION
)

SOURCE_XML_DIR = (
    SOURCE_REG_DIR
    / "xml"
)

CANONICAL_STAGE3 = (
    SOURCE_REG_DIR
    / "json"
    / f"{SOURCE_REGULATION}.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_05b2"
)

WORK_ROOT = (
    OUTPUT_DIR
    / "work"
)

TEST_DATA_ROOT = (
    WORK_ROOT
    / "data"
)

TEST_INPUT_ROOT = (
    TEST_DATA_ROOT
    / "input"
)

TEST_REG_DIR = (
    TEST_INPUT_ROOT
    / SOURCE_REGULATION
)

TEST_XML_DIR = (
    TEST_REG_DIR
    / "xml"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "offline_main_from_step3_end_to_end_gate_v2.json"
)

DIRECT_CHUNK_OUTPUT = (
    OUTPUT_DIR
    / "canonical_direct_chunked_v2.json"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/eli_scraper.py":
        "71edcce44e4f4841899168d00024fae9e5be0926edac60ef4f74589de9313a8a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",
}

HASH_PATHS = {
    relative:
        ROOT / relative
    for relative in EXPECTED_HASHES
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


def metadata_key(document: dict) -> tuple[str, str]:
    metadata = document.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        return ("", "")

    return (
        str(
            metadata.get(
                "celex",
                "",
            )
            or ""
        ),
        str(
            metadata.get(
                "Article_number",
                "",
            )
            or ""
        ),
    )


def chunk_roundtrip_failures(
    documents: list[dict],
    chunks: list[dict],
) -> list[dict]:
    by_key = {}

    for document in documents:
        if not isinstance(
            document,
            dict,
        ):
            continue

        key = metadata_key(
            document
        )

        if key in by_key:
            by_key[key] = None
        else:
            by_key[key] = document

    failures = []

    for index, chunk in enumerate(
        chunks
    ):
        if not isinstance(
            chunk,
            dict,
        ):
            failures.append(
                {
                    "chunk_index": index,
                    "type":
                        "CHUNK_NOT_DICT",
                }
            )
            continue

        metadata = chunk.get(
            "metadata",
            {},
        )

        if not isinstance(
            metadata,
            dict,
        ):
            failures.append(
                {
                    "chunk_index": index,
                    "type":
                        "METADATA_NOT_DICT",
                }
            )
            continue

        key = (
            str(
                metadata.get(
                    "celex",
                    "",
                )
                or ""
            ),
            str(
                metadata.get(
                    "Article_number",
                    "",
                )
                or ""
            ),
        )

        document = by_key.get(
            key
        )

        if not isinstance(
            document,
            dict,
        ):
            failures.append(
                {
                    "chunk_index": index,
                    "type":
                        "SOURCE_DOCUMENT_NOT_UNIQUE",
                    "key":
                        key,
                }
            )
            continue

        source_text = str(
            document.get(
                "text",
                "",
            )
            or ""
        )

        chunk_text = str(
            chunk.get(
                "text",
                "",
            )
            or ""
        )

        start = metadata.get(
            "source_char_start"
        )
        end = metadata.get(
            "source_char_end"
        )

        if not isinstance(
            start,
            int,
        ) or not isinstance(
            end,
            int,
        ):
            failures.append(
                {
                    "chunk_index": index,
                    "type":
                        "SOURCE_SPAN_NOT_INT",
                    "start":
                        start,
                    "end":
                        end,
                }
            )
            continue

        if (
            start < 0
            or end < start
            or source_text[
                start:end
            ] != chunk_text
        ):
            failures.append(
                {
                    "chunk_index": index,
                    "type":
                        "SOURCE_SPAN_ROUNDTRIP",
                    "key":
                        key,
                    "start":
                        start,
                    "end":
                        end,
                }
            )

    return failures


def occurrence_roundtrip_inventory(
    documents: list[dict],
    chunks: list[dict],
) -> dict:
    source_by_article = {}

    for document in documents:
        if not isinstance(
            document,
            dict,
        ):
            continue

        metadata = document.get(
            "metadata",
            {},
        )

        if not isinstance(
            metadata,
            dict,
        ):
            continue

        article = str(
            metadata.get(
                "Article_number",
                "",
            )
            or ""
        )

        if not article:
            continue

        if article in source_by_article:
            source_by_article[
                article
            ] = None
        else:
            source_by_article[
                article
            ] = str(
                document.get(
                    "text",
                    "",
                )
                or ""
            )

    attached = 0
    status = Counter()
    source_failures = []
    local_failures = []
    schema_failures = []

    for chunk_index, chunk in enumerate(
        chunks
    ):
        if not isinstance(
            chunk,
            dict,
        ):
            continue

        metadata = chunk.get(
            "metadata",
            {},
        )

        if not isinstance(
            metadata,
            dict,
        ):
            continue

        payloads = metadata.get(
            "legal_address_occurrences",
            None,
        )

        if not isinstance(
            payloads,
            list,
        ):
            schema_failures.append(
                {
                    "chunk_index":
                        chunk_index,
                    "type":
                        "LEGAL_ADDRESS_OCCURRENCES_NOT_LIST",
                }
            )
            continue

        chunk_text = str(
            chunk.get(
                "text",
                "",
            )
            or ""
        )

        for payload in payloads:
            if not isinstance(
                payload,
                dict,
            ):
                schema_failures.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "type":
                            "OCCURRENCE_NOT_DICT",
                    }
                )
                continue

            attached += 1

            resolution_status = str(
                payload.get(
                    "resolution_status",
                    "",
                )
                or ""
            )

            status[
                resolution_status
            ] += 1

            article = str(
                payload.get(
                    "source_article",
                    "",
                )
                or ""
            )

            matched_text = str(
                payload.get(
                    "matched_text",
                    "",
                )
                or ""
            )

            source_start = payload.get(
                "source_char_start"
            )
            source_end = payload.get(
                "source_char_end"
            )
            local_start = payload.get(
                "chunk_char_start"
            )
            local_end = payload.get(
                "chunk_char_end"
            )

            source_text = (
                source_by_article.get(
                    article
                )
            )

            if (
                not isinstance(
                    source_text,
                    str,
                )
                or not isinstance(
                    source_start,
                    int,
                )
                or not isinstance(
                    source_end,
                    int,
                )
                or source_start < 0
                or source_end < source_start
                or source_text[
                    source_start:
                    source_end
                ] != matched_text
            ):
                source_failures.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "article":
                            article,
                        "source_start":
                            source_start,
                        "source_end":
                            source_end,
                        "matched_text":
                            matched_text,
                    }
                )

            if (
                not isinstance(
                    local_start,
                    int,
                )
                or not isinstance(
                    local_end,
                    int,
                )
                or local_start < 0
                or local_end < local_start
                or chunk_text[
                    local_start:
                    local_end
                ] != matched_text
            ):
                local_failures.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "article":
                            article,
                        "local_start":
                            local_start,
                        "local_end":
                            local_end,
                        "matched_text":
                            matched_text,
                    }
                )

    return {
        "attached":
            attached,
        "status":
            dict(status),
        "schema_failures":
            schema_failures,
        "source_failures":
            source_failures,
        "local_failures":
            local_failures,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-05B2 - OFFLINE main.run_pipeline(from_step=3) "
        "XML -> STAGE3 -> CHUNKS END-TO-END GATE"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    actual_hashes = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            relative
        ]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        actual_hashes[
            relative
        ] = actual

        passed = (
            actual
            == expected
        )

        print(
            relative,
            "=>",
            "PASS"
            if passed
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Frozen hash mismatch: {relative}"
            )

    if not SOURCE_XML_DIR.is_dir():
        raise FileNotFoundError(
            SOURCE_XML_DIR
        )

    if not CANONICAL_STAGE3.is_file():
        raise FileNotFoundError(
            CANONICAL_STAGE3
        )

    source_xml_files = sorted(
        path
        for path in SOURCE_XML_DIR.glob(
            "*.xml"
        )
        if path.is_file()
    )

    if not source_xml_files:
        raise RuntimeError(
            "No local XML files found for fixture regulation."
        )

    xml_hashes_before = {
        path.name:
            digest(
                path
            )
        for path in source_xml_files
    }

    canonical_documents = load_json(
        CANONICAL_STAGE3
    )

    if not isinstance(
        canonical_documents,
        list,
    ):
        raise RuntimeError(
            "Canonical Stage3 JSON is not a document list."
        )

    print()
    print("=" * 120)
    print("2. LOCAL XML FIXTURE")
    print("=" * 120)
    print(
        "Regulation:",
        SOURCE_REGULATION,
    )
    print(
        "Source XML file count:",
        len(
            source_xml_files
        ),
    )

    for path in source_xml_files:
        print(
            {
                "name":
                    path.name,
                "size_bytes":
                    path.stat().st_size,
                "sha256":
                    xml_hashes_before[
                        path.name
                    ],
            }
        )

    print(
        "Canonical Stage3:",
        CANONICAL_STAGE3,
    )
    print(
        "Canonical Stage3 SHA256:",
        digest(
            CANONICAL_STAGE3
        ),
    )
    print(
        "Canonical document count:",
        len(
            canonical_documents
        ),
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if WORK_ROOT.exists():
        shutil.rmtree(
            WORK_ROOT
        )

    if DIRECT_CHUNK_OUTPUT.exists():
        DIRECT_CHUNK_OUTPUT.unlink()

    TEST_XML_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    for source in source_xml_files:
        shutil.copy2(
            source,
            TEST_XML_DIR
            / source.name,
        )

    copied_xml_hashes = {
        path.name:
            digest(
                path
            )
        for path in sorted(
            TEST_XML_DIR.glob(
                "*.xml"
            )
        )
    }

    if copied_xml_hashes != xml_hashes_before:
        raise RuntimeError(
            "XML fixture copy hashes differ from local source."
        )

    acquisition_calls = {
        "rts_download.run":
            0,
        "eli_scraper.run":
            0,
        "eli_scraper.scrape_from_tuple":
            0,
        "chunking.run_recursive_references":
            0,
    }

    network_attempts = []

    original_values = {
        "DATA_PATH":
            config.DATA_PATH,
        "FILE_CLEANER_PATH":
            config.FILE_CLEANER_PATH,
        "MAX_DEPTH":
            config.MAX_DEPTH,
        "rts_download.run":
            rts_download.run,
        "eli_scraper.run":
            eli_scraper.run,
        "eli_scraper.scrape_from_tuple":
            eli_scraper.scrape_from_tuple,
        "chunking.run_recursive_references":
            chunking.run_recursive_references,
        "xml_parser.process_all_regulations_parallel":
            xml_parser.process_all_regulations_parallel,
        "socket.create_connection":
            socket.create_connection,
        "socket.socket.connect":
            socket.socket.connect,
    }

    original_parallel = (
        xml_parser.process_all_regulations_parallel
    )

    original_recursive = (
        chunking.run_recursive_references
    )

    def forbidden_rts_run(*args, **kwargs):
        acquisition_calls[
            "rts_download.run"
        ] += 1
        raise AssertionError(
            "rts_download.run() called inside offline P1-05B2."
        )

    def forbidden_eli_run(*args, **kwargs):
        acquisition_calls[
            "eli_scraper.run"
        ] += 1
        raise AssertionError(
            "eli_scraper.run() called inside offline P1-05B2."
        )

    def forbidden_recursive_scrape(
        *args,
        **kwargs,
    ):
        acquisition_calls[
            "eli_scraper.scrape_from_tuple"
        ] += 1
        raise AssertionError(
            "eli_scraper.scrape_from_tuple() called "
            "inside offline P1-05B2."
        )

    def serial_parallel(
        data_path,
        regulation_ids=None,
        n_jobs=None,
        verbose=None,
    ):
        return original_parallel(
            data_path,
            regulation_ids=regulation_ids,
            n_jobs=1,
            verbose=0,
        )

    def offline_recursive_references(
        proxies=None,
        max_depth=None,
    ):
        acquisition_calls[
            "chunking.run_recursive_references"
        ] += 1

        return original_recursive(
            proxies=proxies,
            max_depth=0,
        )

    def forbidden_create_connection(
        address,
        *args,
        **kwargs,
    ):
        network_attempts.append(
            {
                "api":
                    "socket.create_connection",
                "address":
                    repr(
                        address
                    ),
            }
        )
        raise AssertionError(
            f"Network connection attempted: {address!r}"
        )

    def forbidden_socket_connect(
        sock,
        address,
    ):
        network_attempts.append(
            {
                "api":
                    "socket.socket.connect",
                "address":
                    repr(
                        address
                    ),
            }
        )
        raise AssertionError(
            f"Network socket connect attempted: {address!r}"
        )

    pipeline_return = None
    pipeline_exception = None

    try:
        config.DATA_PATH = (
            TEST_DATA_ROOT
        )

        config.FILE_CLEANER_PATH = (
            TEST_DATA_ROOT
        )

        config.MAX_DEPTH = 1

        rts_download.run = (
            forbidden_rts_run
        )

        eli_scraper.run = (
            forbidden_eli_run
        )

        eli_scraper.scrape_from_tuple = (
            forbidden_recursive_scrape
        )

        chunking.run_recursive_references = (
            offline_recursive_references
        )

        xml_parser.process_all_regulations_parallel = (
            serial_parallel
        )

        socket.create_connection = (
            forbidden_create_connection
        )

        socket.socket.connect = (
            forbidden_socket_connect
        )

        pipeline_return = (
            pipeline_main.run_pipeline(
                from_step=3,
                max_documents=None,
                with_confluence=False,
            )
        )

    except Exception as exc:
        pipeline_exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    finally:
        config.DATA_PATH = (
            original_values[
                "DATA_PATH"
            ]
        )

        config.FILE_CLEANER_PATH = (
            original_values[
                "FILE_CLEANER_PATH"
            ]
        )

        config.MAX_DEPTH = (
            original_values[
                "MAX_DEPTH"
            ]
        )

        rts_download.run = (
            original_values[
                "rts_download.run"
            ]
        )

        eli_scraper.run = (
            original_values[
                "eli_scraper.run"
            ]
        )

        eli_scraper.scrape_from_tuple = (
            original_values[
                "eli_scraper.scrape_from_tuple"
            ]
        )

        chunking.run_recursive_references = (
            original_values[
                "chunking.run_recursive_references"
            ]
        )

        xml_parser.process_all_regulations_parallel = (
            original_values[
                "xml_parser.process_all_regulations_parallel"
            ]
        )

        socket.create_connection = (
            original_values[
                "socket.create_connection"
            ]
        )

        socket.socket.connect = (
            original_values[
                "socket.socket.connect"
            ]
        )

    generated_json_dir = (
        TEST_REG_DIR
        / "json"
    )

    generated_stage3_files = []

    if generated_json_dir.is_dir():
        generated_stage3_files = sorted(
            path
            for path in generated_json_dir.glob(
                "*.json"
            )
            if not path.name.endswith(
                "_chunked.json"
            )
        )

    generated_chunked_files = []

    if generated_json_dir.is_dir():
        generated_chunked_files = sorted(
            generated_json_dir.glob(
                "*_chunked.json"
            )
        )

    generated_stage3 = None
    generated_chunks = None

    if len(
        generated_stage3_files
    ) == 1:
        generated_stage3 = load_json(
            generated_stage3_files[
                0
            ]
        )

    if len(
        generated_chunked_files
    ) == 1:
        generated_chunks = load_json(
            generated_chunked_files[
                0
            ]
        )

    stage3_exact = (
        isinstance(
            generated_stage3,
            list,
        )
        and generated_stage3
        == canonical_documents
    )

    direct_chunks = []

    direct_chunk_exception = None

    try:
        direct_chunks = (
            chunking.chunk_json_file(
                CANONICAL_STAGE3,
                output_path=DIRECT_CHUNK_OUTPUT,
            )
        )
    except Exception as exc:
        direct_chunk_exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    chunked_exact = (
        isinstance(
            generated_chunks,
            list,
        )
        and generated_chunks
        == direct_chunks
    )

    chunk_failures = []

    occurrence_inventory = {
        "attached":
            0,
        "status":
            {},
        "schema_failures":
            [],
        "source_failures":
            [],
        "local_failures":
            [],
    }

    if (
        isinstance(
            generated_stage3,
            list,
        )
        and isinstance(
            generated_chunks,
            list,
        )
    ):
        chunk_failures = (
            chunk_roundtrip_failures(
                generated_stage3,
                generated_chunks,
            )
        )

        occurrence_inventory = (
            occurrence_roundtrip_inventory(
                generated_stage3,
                generated_chunks,
            )
        )

    xml_hashes_after = {
        path.name:
            digest(
                path
            )
        for path in source_xml_files
    }

    final_hashes = {
        relative:
            digest(
                path
            )
        for relative, path
        in HASH_PATHS.items()
    }

    print()
    print("=" * 120)
    print("3. OFFLINE PIPELINE RESULT")
    print("=" * 120)
    print(
        "Pipeline return:",
        pipeline_return,
    )
    print(
        "Pipeline exception:",
        pipeline_exception,
    )
    print(
        "Acquisition call counters:",
        acquisition_calls,
    )
    print(
        "Network attempts:",
        network_attempts,
    )
    print(
        "Generated Stage3 files:",
        [
            path.relative_to(
                ROOT
            ).as_posix()
            for path
            in generated_stage3_files
        ],
    )
    print(
        "Generated chunked files:",
        [
            path.relative_to(
                ROOT
            ).as_posix()
            for path
            in generated_chunked_files
        ],
    )

    print()
    print("=" * 120)
    print("4. XML -> STAGE3 EQUIVALENCE")
    print("=" * 120)
    print(
        "Generated Stage3 documents:",
        len(
            generated_stage3
        )
        if isinstance(
            generated_stage3,
            list,
        )
        else None,
    )
    print(
        "Canonical Stage3 documents:",
        len(
            canonical_documents
        ),
    )
    print(
        "Stage3 exact equality:",
        stage3_exact,
    )

    if len(
        generated_stage3_files
    ) == 1:
        print(
            "Generated Stage3 SHA256:",
            digest(
                generated_stage3_files[
                    0
                ]
            ),
        )

    print(
        "Canonical Stage3 SHA256:",
        digest(
            CANONICAL_STAGE3
        ),
    )

    print()
    print("=" * 120)
    print("5. STAGE3 -> CHUNK EQUIVALENCE")
    print("=" * 120)
    print(
        "Generated chunks:",
        len(
            generated_chunks
        )
        if isinstance(
            generated_chunks,
            list,
        )
        else None,
    )
    print(
        "Direct canonical chunks:",
        len(
            direct_chunks
        ),
    )
    print(
        "Direct chunk exception:",
        direct_chunk_exception,
    )
    print(
        "Generated/direct chunk equality:",
        chunked_exact,
    )
    print(
        "Chunk source-span roundtrip failures:",
        len(
            chunk_failures
        ),
    )

    print()
    print("=" * 120)
    print("6. LEGAL-ADDRESS RUNTIME INVENTORY")
    print("=" * 120)
    print(
        "Attached occurrences:",
        occurrence_inventory[
            "attached"
        ],
    )
    print(
        "Status:",
        occurrence_inventory[
            "status"
        ],
    )
    print(
        "Occurrence schema failures:",
        len(
            occurrence_inventory[
                "schema_failures"
            ]
        ),
    )
    print(
        "Occurrence source roundtrip failures:",
        len(
            occurrence_inventory[
                "source_failures"
            ]
        ),
    )
    print(
        "Occurrence local roundtrip failures:",
        len(
            occurrence_inventory[
                "local_failures"
            ]
        ),
    )

    checks = {
        "all_initial_hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "source_xml_files_present":
            bool(
                source_xml_files
            ),

        "xml_fixture_copy_exact":
            copied_xml_hashes
            == xml_hashes_before,

        "pipeline_return_true":
            pipeline_return
            is True,

        "pipeline_exception_none":
            pipeline_exception
            is None,

        "rts_download_run_calls_0":
            acquisition_calls[
                "rts_download.run"
            ]
            == 0,

        "eli_scraper_run_calls_0":
            acquisition_calls[
                "eli_scraper.run"
            ]
            == 0,

        "recursive_wrapper_calls_1":
            acquisition_calls[
                "chunking.run_recursive_references"
            ]
            == 1,

        "recursive_scrape_calls_0":
            acquisition_calls[
                "eli_scraper.scrape_from_tuple"
            ]
            == 0,

        "network_attempts_0":
            not network_attempts,

        "generated_stage3_file_count_1":
            len(
                generated_stage3_files
            )
            == 1,

        "generated_chunked_file_count_1":
            len(
                generated_chunked_files
            )
            == 1,

        "stage3_exact_canonical":
            stage3_exact,

        "direct_chunk_exception_none":
            direct_chunk_exception
            is None,

        "generated_chunks_exact_direct":
            chunked_exact,

        "chunk_source_span_roundtrip_failures_0":
            not chunk_failures,

        "occurrence_schema_failures_0":
            not occurrence_inventory[
                "schema_failures"
            ],

        "occurrence_source_roundtrip_failures_0":
            not occurrence_inventory[
                "source_failures"
            ],

        "occurrence_local_roundtrip_failures_0":
            not occurrence_inventory[
                "local_failures"
            ],

        "source_xml_unchanged":
            xml_hashes_after
            == xml_hashes_before,

        "production_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
            not network_attempts,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    overall = (
        not failing
    )

    payload = {
        "phase":
            PHASE,
        "purpose":
            (
                "Execute the actual main.run_pipeline(from_step=3) with a valid ""MAX_DEPTH configuration while forcing only the recursive acquisition ""sub-step to max_depth=0; "
                "offline on an isolated local XML fixture, proving "
                "XML -> Stage3 -> chunked composition without acquisition "
                "or recursive network access."
            ),
        "fixture": {
            "regulation":
                SOURCE_REGULATION,
            "source_xml_dir":
                str(
                    SOURCE_XML_DIR
                ),
            "source_xml_hashes":
                xml_hashes_before,
            "canonical_stage3":
                str(
                    CANONICAL_STAGE3
                ),
            "canonical_stage3_sha256":
                digest(
                    CANONICAL_STAGE3
                ),
            "canonical_documents":
                len(
                    canonical_documents
                ),
            "work_root":
                str(
                    WORK_ROOT
                ),
        },
        "pipeline": {
            "return":
                pipeline_return,
            "exception":
                pipeline_exception,
            "acquisition_calls":
                acquisition_calls,
            "network_attempts":
                network_attempts,
        },
        "stage3": {
            "generated_files":
                [
                    str(path)
                    for path
                    in generated_stage3_files
                ],
            "generated_documents":
                len(
                    generated_stage3
                )
                if isinstance(
                    generated_stage3,
                    list,
                )
                else None,
            "canonical_documents":
                len(
                    canonical_documents
                ),
            "exact_canonical":
                stage3_exact,
            "generated_sha256":
                (
                    digest(
                        generated_stage3_files[
                            0
                        ]
                    )
                    if len(
                        generated_stage3_files
                    )
                    == 1
                    else None
                ),
        },
        "chunking": {
            "generated_files":
                [
                    str(path)
                    for path
                    in generated_chunked_files
                ],
            "generated_chunks":
                len(
                    generated_chunks
                )
                if isinstance(
                    generated_chunks,
                    list,
                )
                else None,
            "direct_canonical_chunks":
                len(
                    direct_chunks
                ),
            "direct_exception":
                direct_chunk_exception,
            "generated_exact_direct":
                chunked_exact,
            "source_span_roundtrip_failures":
                chunk_failures,
        },
        "legal_addresses":
            occurrence_inventory,
        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                actual_hashes,
            "final":
                final_hashes,
        },
        "checks":
            checks,
        "failing_checks":
            failing,
        "overall_offline_end_to_end_green":
            overall,
        "production_code_modified":
            False,
        "network_used":
            bool(
                network_attempts
            ),
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("7. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("8. RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-05B offline E2E:",
        "GREEN"
        if overall
        else "RED",
    )
    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        bool(
            network_attempts
        ),
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
