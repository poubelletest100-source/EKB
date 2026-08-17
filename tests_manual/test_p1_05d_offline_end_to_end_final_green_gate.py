from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import socket
import sys
from typing import Any

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
import main as pipeline_main
from modules import (
    chunking,
    eli_scraper,
    legal_addresses,
    rts_download,
    xml_parser,
)


PHASE = "P1-05D"
REGULATION = "02013L0036-20260711"

SOURCE_REG_DIR = (
    ROOT
    / "data"
    / "input"
    / REGULATION
)

SOURCE_XML_DIR = (
    SOURCE_REG_DIR
    / "xml"
)

SOURCE_XML = (
    SOURCE_XML_DIR
    / "CL2013L0036EN0140010.0001.xml"
)

HISTORICAL_STAGE3 = (
    SOURCE_REG_DIR
    / "json"
    / f"{REGULATION}.json"
)

C4_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_05c4_formula_definition_whitespace_xml_structure_anatomy.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_05d"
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
    / REGULATION
)

TEST_XML_DIR = (
    TEST_REG_DIR
    / "xml"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "offline_end_to_end_final_green_gate.json"
)

DIRECT_CHUNK_OUTPUT = (
    OUTPUT_DIR
    / "direct_current_stage3_chunked.json"
)

DELETED_ARTICLES = {
    "028",
    "029",
    "030",
    "031",
    "032",
}

DLIST_NORMALIZATION_TARGETS = {
    "133": 12,
    "141": 2,
    "141B": 2,
}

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
    "source_xml":
        "fa20dd1c4bd7c1361fd3641f41df8d9117e90dfd632bf7705710b3a421423c13",
    "historical_stage3":
        "4dac5f00f7d61f71602ec5312e7731aadc9934a79003a32c840e9f55727c1db6",
    "p1_05c4_harness":
        "67c9b27fdf6352aba7ae979e5d72b1b872b04ddd45fcf9f05279bda803ebeac1",
}

HASH_PATHS = {
    "main.py":
        ROOT
        / "main.py",
    "config.py":
        ROOT
        / "config.py",
    "modules/chunking.py":
        ROOT
        / "modules"
        / "chunking.py",
    "modules/legal_addresses.py":
        ROOT
        / "modules"
        / "legal_addresses.py",
    "modules/xml_parser.py":
        ROOT
        / "modules"
        / "xml_parser.py",
    "modules/eli_scraper.py":
        ROOT
        / "modules"
        / "eli_scraper.py",
    "modules/rts_download.py":
        ROOT
        / "modules"
        / "rts_download.py",
    "source_xml":
        SOURCE_XML,
    "historical_stage3":
        HISTORICAL_STAGE3,
    "p1_05c4_harness":
        C4_HARNESS,
}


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


def local_name(
    node,
) -> str:
    tag = getattr(
        node,
        "tag",
        "",
    )

    if not isinstance(
        tag,
        str,
    ):
        return ""

    if "}" in tag:
        return tag.rsplit(
            "}",
            1,
        )[1]

    return tag


def article_number(
    document: dict,
) -> str:
    metadata = document.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        return ""

    return str(
        metadata.get(
            "Article_number",
            "",
        )
        or ""
    )


def xml_article_map(
    xml_path: Path,
) -> dict[str, etree._Element]:
    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_comments=False,
        remove_pis=False,
    )

    tree = etree.parse(
        str(
            xml_path
        ),
        parser,
    )

    rows = {}

    for node in tree.getroot().iter():
        if (
            local_name(
                node
            ).upper()
            != "ARTICLE"
        ):
            continue

        identifier = str(
            node.attrib.get(
                "IDENTIFIER",
                "",
            )
            or ""
        ).upper()

        if identifier:
            rows[
                identifier
            ] = node

    return rows


def dlist_serialization_from_xml(
    article: etree._Element,
) -> dict:
    dlists = [
        node
        for node
        in article.iter()
        if (
            isinstance(
                getattr(
                    node,
                    "tag",
                    None,
                ),
                str,
            )
            and local_name(
                node
            ).upper()
            == "DLIST"
        )
    ]

    candidate_rows = []

    for dlist in dlists:
        items = [
            child
            for child
            in dlist
            if (
                isinstance(
                    getattr(
                        child,
                        "tag",
                        None,
                    ),
                    str,
                )
                and local_name(
                    child
                ).upper()
                == "DLIST.ITEM"
            )
        ]

        pairs = []

        for item in items:
            term = None
            definition = None

            for child in item:
                if not isinstance(
                    getattr(
                        child,
                        "tag",
                        None,
                    ),
                    str,
                ):
                    continue

                name = local_name(
                    child
                ).upper()

                if name == "TERM":
                    term = "".join(
                        child.itertext()
                    )

                elif name == "DEFINITION":
                    definition = "".join(
                        child.itertext()
                    )

            if (
                term is None
                or definition is None
            ):
                pairs = []
                break

            pairs.append(
                (
                    term,
                    definition,
                )
            )

        if not pairs:
            continue

        old_serialization = "".join(
            term
            + definition
            for term, definition
            in pairs
        )

        current_serialization = (
            "\n".join(
                term
                + " "
                + definition
                for term, definition
                in pairs
            )
            + "\n"
        )

        candidate_rows.append(
            {
                "pairs":
                    pairs,
                "old_serialization":
                    old_serialization,
                "current_serialization":
                    current_serialization,
                "delta":
                    len(
                        current_serialization
                    )
                    - len(
                        old_serialization
                    ),
            }
        )

    return {
        "candidate_count":
            len(
                candidate_rows
            ),
        "candidates":
            candidate_rows,
    }


def deleted_title_iv_evidence(
    xml_text: str,
) -> dict:
    marker_pattern = re.compile(
        r'<\?CLG\.MDFO\b'
        r'(?=[^?]*\bACTION="DELETED")'
        r'(?=[^?]*\bLEVEL="STRUCTURE")'
        r'(?=[^?]*\bACTIVE\.DOC="32019L2034")'
        r'[^?]*\?>\s*'
        r'<DIVISION>\s*'
        r'<TITLE>.*?'
        r'TITLE\s*IV.*?'
        r'INITIAL\s+CAPITAL\s+OF\s+INVESTMENT\s+FIRMS',
        flags=re.I | re.S,
    )

    marker = marker_pattern.search(
        xml_text
    )

    identifiers = {
        number:
            bool(
                re.search(
                    rf'<ARTICLE\b[^>]*\bIDENTIFIER="{number}"',
                    xml_text,
                    flags=re.I,
                )
            )
        for number
        in sorted(
            DELETED_ARTICLES
        )
    }

    return {
        "deleted_structure_marker_found":
            marker is not None,
        "deleted_article_identifiers_present":
            identifiers,
    }


def normalize_historical_stage3(
    documents: list[dict],
    xml_path: Path,
) -> tuple[list[dict], dict]:
    articles = xml_article_map(
        xml_path
    )

    normalized = []
    dlist_evidence = {}

    for document in documents:
        if not isinstance(
            document,
            dict,
        ):
            raise ValueError(
                "Historical Stage3 contains a non-dict document."
            )

        article = article_number(
            document
        )

        if article in DELETED_ARTICLES:
            continue

        candidate = deepcopy(
            document
        )

        candidate.setdefault(
            "legal_scopes",
            [],
        )

        if article in DLIST_NORMALIZATION_TARGETS:
            xml_article = articles.get(
                article.upper()
            )

            if xml_article is None:
                raise RuntimeError(
                    f"XML Article {article} not found."
                )

            inventory = (
                dlist_serialization_from_xml(
                    xml_article
                )
            )

            matching = [
                row
                for row
                in inventory[
                    "candidates"
                ]
                if (
                    row[
                        "delta"
                    ]
                    == DLIST_NORMALIZATION_TARGETS[
                        article
                    ]
                    and row[
                        "old_serialization"
                    ]
                    in str(
                        candidate.get(
                            "text",
                            "",
                        )
                        or ""
                    )
                )
            ]

            if len(
                matching
            ) != 1:
                raise RuntimeError(
                    f"Article {article}: expected exactly one "
                    f"XML-derived DLIST normalization candidate, "
                    f"got {len(matching)}."
                )

            row = matching[
                0
            ]

            old_text = str(
                candidate.get(
                    "text",
                    "",
                )
                or ""
            )

            replacement_count = (
                old_text.count(
                    row[
                        "old_serialization"
                    ]
                )
            )

            if replacement_count != 1:
                raise RuntimeError(
                    f"Article {article}: historical DLIST serialization "
                    f"occurs {replacement_count} times."
                )

            new_text = old_text.replace(
                row[
                    "old_serialization"
                ],
                row[
                    "current_serialization"
                ],
                1,
            )

            actual_delta = (
                len(
                    new_text
                )
                - len(
                    old_text
                )
            )

            if (
                actual_delta
                != DLIST_NORMALIZATION_TARGETS[
                    article
                ]
            ):
                raise RuntimeError(
                    f"Article {article}: unexpected text delta "
                    f"{actual_delta}."
                )

            candidate[
                "text"
            ] = new_text

            candidate[
                "text_length"
            ] = len(
                new_text
            )

            dlist_evidence[
                article
            ] = {
                "pair_count":
                    len(
                        row[
                            "pairs"
                        ]
                    ),
                "pairs":
                    row[
                        "pairs"
                    ],
                "historical_serialization":
                    row[
                        "old_serialization"
                    ],
                "xml_structured_serialization":
                    row[
                        "current_serialization"
                    ],
                "delta":
                    actual_delta,
                "replacement_count":
                    replacement_count,
            }

        normalized.append(
            candidate
        )

    return (
        normalized,
        dlist_evidence,
    )


def chunk_source_roundtrip(
    documents: list[dict],
    chunks: list[dict],
) -> list[dict]:
    sources = defaultdict(
        list
    )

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

        if key[
            1
        ]:
            sources[
                key
            ].append(
                str(
                    document.get(
                        "text",
                        "",
                    )
                    or ""
                )
            )

    failures = []

    for chunk_index, chunk in enumerate(
        chunks
    ):
        if not isinstance(
            chunk,
            dict,
        ):
            failures.append(
                {
                    "chunk_index":
                        chunk_index,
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
                    "chunk_index":
                        chunk_index,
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

        rows = sources.get(
            key,
            [],
        )

        if len(
            rows
        ) != 1:
            failures.append(
                {
                    "chunk_index":
                        chunk_index,
                    "type":
                        "SOURCE_LOOKUP",
                    "key":
                        key,
                    "count":
                        len(
                            rows
                        ),
                }
            )
            continue

        source_text = rows[
            0
        ]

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

        if (
            not isinstance(
                start,
                int,
            )
            or not isinstance(
                end,
                int,
            )
            or start < 0
            or end < start
            or source_text[
                start:end
            ]
            != chunk_text
        ):
            failures.append(
                {
                    "chunk_index":
                        chunk_index,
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


def occurrence_inventory(
    documents: list[dict],
    chunks: list[dict],
) -> dict:
    sources = defaultdict(
        list
    )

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

        celex = str(
            metadata.get(
                "celex",
                "",
            )
            or ""
        )

        article = str(
            metadata.get(
                "Article_number",
                "",
            )
            or ""
        )

        if article:
            sources[
                (
                    celex,
                    article,
                )
            ].append(
                str(
                    document.get(
                        "text",
                        "",
                    )
                    or ""
                )
            )

    attached = 0
    status = Counter()
    raw_article_representation_mismatches = 0
    article_normalization_failures = []
    source_lookup_failures = []
    source_roundtrip_failures = []
    local_roundtrip_failures = []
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
            schema_failures.append(
                {
                    "chunk_index":
                        chunk_index,
                    "type":
                        "METADATA_NOT_DICT",
                }
            )
            continue

        owner_celex = str(
            metadata.get(
                "celex",
                "",
            )
            or ""
        )

        owner_article = str(
            metadata.get(
                "Article_number",
                "",
            )
            or ""
        )

        source_rows = sources.get(
            (
                owner_celex,
                owner_article,
            ),
            [],
        )

        if (
            owner_article
            and len(
                source_rows
            )
            != 1
        ):
            source_lookup_failures.append(
                {
                    "chunk_index":
                        chunk_index,
                    "owner_celex":
                        owner_celex,
                    "owner_article":
                        owner_article,
                    "source_count":
                        len(
                            source_rows
                        ),
                }
            )

        source_text = (
            source_rows[
                0
            ]
            if len(
                source_rows
            )
            == 1
            else None
        )

        chunk_text = str(
            chunk.get(
                "text",
                "",
            )
            or ""
        )

        payloads = metadata.get(
            "legal_address_occurrences"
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
                        "OCCURRENCES_NOT_LIST",
                }
            )
            continue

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

            status[
                str(
                    payload.get(
                        "resolution_status",
                        "",
                    )
                    or ""
                )
            ] += 1

            occurrence_celex = str(
                payload.get(
                    "source_celex",
                    "",
                )
                or ""
            )

            occurrence_article = str(
                payload.get(
                    "source_article",
                    "",
                )
                or ""
            )

            if (
                owner_article
                != occurrence_article
            ):
                raw_article_representation_mismatches += 1

            owner_normalized = (
                legal_addresses
                ._normalize_article_label(
                    owner_article
                )
                if owner_article
                else ""
            )

            occurrence_normalized = (
                legal_addresses
                ._normalize_article_label(
                    occurrence_article
                )
                if occurrence_article
                else ""
            )

            if (
                owner_celex
                != occurrence_celex
                or owner_normalized
                != occurrence_normalized
            ):
                article_normalization_failures.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "owner_celex":
                            owner_celex,
                        "occurrence_celex":
                            occurrence_celex,
                        "owner_article":
                            owner_article,
                        "occurrence_article":
                            occurrence_article,
                        "owner_normalized":
                            owner_normalized,
                        "occurrence_normalized":
                            occurrence_normalized,
                    }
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
                ]
                != matched_text
            ):
                source_roundtrip_failures.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "owner_article":
                            owner_article,
                        "occurrence_article":
                            occurrence_article,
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
                ]
                != matched_text
            ):
                local_roundtrip_failures.append(
                    {
                        "chunk_index":
                            chunk_index,
                        "owner_article":
                            owner_article,
                        "occurrence_article":
                            occurrence_article,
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
            dict(
                status
            ),
        "raw_article_representation_mismatches":
            raw_article_representation_mismatches,
        "article_normalization_failures":
            article_normalization_failures,
        "source_lookup_failures":
            source_lookup_failures,
        "source_roundtrip_failures":
            source_roundtrip_failures,
        "local_roundtrip_failures":
            local_roundtrip_failures,
        "schema_failures":
            schema_failures,
    }


def main() -> int:
    print(
        "="
        * 120
    )
    print(
        "P1-05D - OFFLINE XML -> STAGE3 -> CHUNKS FINAL GREEN GATE"
    )
    print(
        "="
        * 120
    )

    print()
    print(
        "="
        * 120
    )
    print(
        "1. FROZEN HASH GATES"
    )
    print(
        "="
        * 120
    )

    actual_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            name
        ]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        actual_hashes[
            name
        ] = actual

        passed = (
            actual
            == expected
        )

        print(
            name,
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
                f"Frozen hash mismatch: {name}"
            )

    if not SOURCE_XML_DIR.is_dir():
        raise FileNotFoundError(
            SOURCE_XML_DIR
        )

    source_xml_files = sorted(
        path
        for path
        in SOURCE_XML_DIR.glob(
            "*.xml"
        )
        if path.is_file()
    )

    if not source_xml_files:
        raise RuntimeError(
            "No source XML fixture files."
        )

    historical = load_json(
        HISTORICAL_STAGE3
    )

    if not isinstance(
        historical,
        list,
    ):
        raise RuntimeError(
            "Historical Stage3 is not a list."
        )

    (
        historical_normalized,
        dlist_evidence,
    ) = normalize_historical_stage3(
        historical,
        SOURCE_XML,
    )

    xml_text = SOURCE_XML.read_text(
        encoding="utf-8",
        errors="replace",
    )

    deletion_evidence = (
        deleted_title_iv_evidence(
            xml_text
        )
    )

    print()
    print(
        "="
        * 120
    )
    print(
        "2. XML-PROVEN HISTORICAL ORACLE NORMALIZATION"
    )
    print(
        "="
        * 120
    )
    print(
        "Historical documents:",
        len(
            historical
        ),
    )
    print(
        "Deleted Article oracle:",
        sorted(
            DELETED_ARTICLES
        ),
    )
    print(
        "Normalized historical documents:",
        len(
            historical_normalized
        ),
    )
    print(
        "Deleted TITLE IV structure marker found:",
        deletion_evidence[
            "deleted_structure_marker_found"
        ],
    )
    print(
        "Deleted Article identifiers present:",
        deletion_evidence[
            "deleted_article_identifiers_present"
        ],
    )
    print(
        "DLIST normalization targets:",
        DLIST_NORMALIZATION_TARGETS,
    )

    for article, row in sorted(
        dlist_evidence.items()
    ):
        print(
            "DLIST_NORMALIZATION",
            article,
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    xml_hashes_before = {
        path.name:
            digest(
                path
            )
        for path
        in source_xml_files
    }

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
        for path
        in sorted(
            TEST_XML_DIR.glob(
                "*.xml"
            )
        )
    }

    if (
        copied_xml_hashes
        != xml_hashes_before
    ):
        raise RuntimeError(
            "Copied XML fixture hashes differ."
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

    originals = {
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
        xml_parser
        .process_all_regulations_parallel
    )

    original_recursive = (
        chunking
        .run_recursive_references
    )

    def forbidden_rts_run(
        *args,
        **kwargs,
    ):
        acquisition_calls[
            "rts_download.run"
        ] += 1
        raise AssertionError(
            "rts_download.run called in offline P1-05D"
        )

    def forbidden_eli_run(
        *args,
        **kwargs,
    ):
        acquisition_calls[
            "eli_scraper.run"
        ] += 1
        raise AssertionError(
            "eli_scraper.run called in offline P1-05D"
        )

    def forbidden_recursive_scrape(
        *args,
        **kwargs,
    ):
        acquisition_calls[
            "eli_scraper.scrape_from_tuple"
        ] += 1
        raise AssertionError(
            "eli_scraper.scrape_from_tuple called in offline P1-05D"
        )

    def serial_parallel(
        data_path,
        regulation_ids=None,
        n_jobs=None,
        verbose=None,
    ):
        return original_parallel(
            data_path,
            regulation_ids=
                regulation_ids,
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
            pipeline_main
            .run_pipeline(
                from_step=3,
                max_documents=None,
                with_confluence=False,
            )
        )

    except Exception as exc:
        pipeline_exception = {
            "type":
                type(
                    exc
                ).__name__,
            "message":
                str(
                    exc
                ),
        }

    finally:
        config.DATA_PATH = originals[
            "DATA_PATH"
        ]
        config.FILE_CLEANER_PATH = originals[
            "FILE_CLEANER_PATH"
        ]
        config.MAX_DEPTH = originals[
            "MAX_DEPTH"
        ]
        rts_download.run = originals[
            "rts_download.run"
        ]
        eli_scraper.run = originals[
            "eli_scraper.run"
        ]
        eli_scraper.scrape_from_tuple = originals[
            "eli_scraper.scrape_from_tuple"
        ]
        chunking.run_recursive_references = originals[
            "chunking.run_recursive_references"
        ]
        xml_parser.process_all_regulations_parallel = originals[
            "xml_parser.process_all_regulations_parallel"
        ]
        socket.create_connection = originals[
            "socket.create_connection"
        ]
        socket.socket.connect = originals[
            "socket.socket.connect"
        ]

    generated_json_dir = (
        TEST_REG_DIR
        / "json"
    )

    generated_stage3_files = (
        sorted(
            path
            for path
            in generated_json_dir.glob(
                "*.json"
            )
            if not path.name.endswith(
                "_chunked.json"
            )
        )
        if generated_json_dir.is_dir()
        else []
    )

    generated_chunked_files = (
        sorted(
            generated_json_dir.glob(
                "*_chunked.json"
            )
        )
        if generated_json_dir.is_dir()
        else []
    )

    generated_stage3 = (
        load_json(
            generated_stage3_files[
                0
            ]
        )
        if len(
            generated_stage3_files
        )
        == 1
        else None
    )

    generated_chunks = (
        load_json(
            generated_chunked_files[
                0
            ]
        )
        if len(
            generated_chunked_files
        )
        == 1
        else None
    )

    normalized_historical_exact = (
        isinstance(
            generated_stage3,
            list,
        )
        and generated_stage3
        == historical_normalized
    )

    generated_articles = (
        {
            article_number(
                doc
            )
            for doc
            in generated_stage3
            if isinstance(
                doc,
                dict,
            )
        }
        if isinstance(
            generated_stage3,
            list,
        )
        else set()
    )

    generated_deleted_articles_present = sorted(
        generated_articles
        & DELETED_ARTICLES
    )

    legal_scopes_key_count = 0
    legal_scopes_nonempty_count = 0

    if isinstance(
        generated_stage3,
        list,
    ):
        for doc in generated_stage3:
            if not isinstance(
                doc,
                dict,
            ):
                continue

            if "legal_scopes" in doc:
                legal_scopes_key_count += 1

            scopes = doc.get(
                "legal_scopes",
                [],
            )

            if (
                isinstance(
                    scopes,
                    list,
                )
                and scopes
            ):
                legal_scopes_nonempty_count += 1

    direct_chunks = []
    direct_chunk_exception = None

    try:
        if len(
            generated_stage3_files
        ) != 1:
            raise RuntimeError(
                "Generated Stage3 file count is not 1."
            )

        direct_chunks = (
            chunking.chunk_json_file(
                generated_stage3_files[
                    0
                ],
                output_path=
                    DIRECT_CHUNK_OUTPUT,
            )
        )

    except Exception as exc:
        direct_chunk_exception = {
            "type":
                type(
                    exc
                ).__name__,
            "message":
                str(
                    exc
                ),
        }

    generated_equals_direct_chunks = (
        isinstance(
            generated_chunks,
            list,
        )
        and generated_chunks
        == direct_chunks
    )

    chunk_failures = (
        chunk_source_roundtrip(
            generated_stage3,
            generated_chunks,
        )
        if (
            isinstance(
                generated_stage3,
                list,
            )
            and isinstance(
                generated_chunks,
                list,
            )
        )
        else [
            {
                "type":
                    "NO_GENERATED_OUTPUT",
            }
        ]
    )

    occurrences = (
        occurrence_inventory(
            generated_stage3,
            generated_chunks,
        )
        if (
            isinstance(
                generated_stage3,
                list,
            )
            and isinstance(
                generated_chunks,
                list,
            )
        )
        else {
            "attached":
                0,
            "status":
                {},
            "raw_article_representation_mismatches":
                0,
            "article_normalization_failures":
                [
                    {
                        "type":
                            "NO_GENERATED_OUTPUT",
                    }
                ],
            "source_lookup_failures":
                [
                    {
                        "type":
                            "NO_GENERATED_OUTPUT",
                    }
                ],
            "source_roundtrip_failures":
                [
                    {
                        "type":
                            "NO_GENERATED_OUTPUT",
                    }
                ],
            "local_roundtrip_failures":
                [
                    {
                        "type":
                            "NO_GENERATED_OUTPUT",
                    }
                ],
            "schema_failures":
                [
                    {
                        "type":
                            "NO_GENERATED_OUTPUT",
                    }
                ],
        }
    )

    xml_hashes_after = {
        path.name:
            digest(
                path
            )
        for path
        in source_xml_files
    }

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    print()
    print(
        "="
        * 120
    )
    print(
        "3. OFFLINE PIPELINE EXECUTION"
    )
    print(
        "="
        * 120
    )
    print(
        "Pipeline return:",
        pipeline_return,
    )
    print(
        "Pipeline exception:",
        pipeline_exception,
    )
    print(
        "Acquisition calls:",
        acquisition_calls,
    )
    print(
        "Network attempts:",
        network_attempts,
    )

    print()
    print(
        "="
        * 120
    )
    print(
        "4. XML -> CURRENT STAGE3 FINAL CONTRACT"
    )
    print(
        "="
        * 120
    )
    print(
        "Generated documents:",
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
        "XML-normalized historical documents:",
        len(
            historical_normalized
        ),
    )
    print(
        "Generated == XML-normalized historical exact:",
        normalized_historical_exact,
    )
    print(
        "Deleted Articles present in current Stage3:",
        generated_deleted_articles_present,
    )
    print(
        "legal_scopes key count:",
        legal_scopes_key_count,
    )
    print(
        "legal_scopes non-empty count:",
        legal_scopes_nonempty_count,
    )

    if len(
        generated_stage3_files
    ) == 1:
        print(
            "Generated current Stage3 SHA256:",
            digest(
                generated_stage3_files[
                    0
                ]
            ),
        )

    print()
    print(
        "="
        * 120
    )
    print(
        "5. CURRENT STAGE3 -> CHUNKS FINAL CONTRACT"
    )
    print(
        "="
        * 120
    )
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
        "Direct current chunks:",
        len(
            direct_chunks
        ),
    )
    print(
        "Direct chunk exception:",
        direct_chunk_exception,
    )
    print(
        "Generated chunks == direct current chunks:",
        generated_equals_direct_chunks,
    )
    print(
        "Chunk source roundtrip failures:",
        len(
            chunk_failures
        ),
    )

    print()
    print(
        "="
        * 120
    )
    print(
        "6. LEGAL-ADDRESS PROVENANCE FINAL CONTRACT"
    )
    print(
        "="
        * 120
    )
    print(
        "Attached occurrences:",
        occurrences[
            "attached"
        ],
    )
    print(
        "Status:",
        occurrences[
            "status"
        ],
    )
    print(
        "Raw Article representation mismatches:",
        occurrences[
            "raw_article_representation_mismatches"
        ],
    )
    print(
        "Article normalization failures:",
        len(
            occurrences[
                "article_normalization_failures"
            ]
        ),
    )
    print(
        "Source lookup failures:",
        len(
            occurrences[
                "source_lookup_failures"
            ]
        ),
    )
    print(
        "Source roundtrip failures:",
        len(
            occurrences[
                "source_roundtrip_failures"
            ]
        ),
    )
    print(
        "Local roundtrip failures:",
        len(
            occurrences[
                "local_roundtrip_failures"
            ]
        ),
    )
    print(
        "Schema failures:",
        len(
            occurrences[
                "schema_failures"
            ]
        ),
    )

    checks = {
        "all_initial_hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "xml_fixture_copy_exact":
            copied_xml_hashes
            == xml_hashes_before,

        "deleted_title_iv_structure_marker_found":
            deletion_evidence[
                "deleted_structure_marker_found"
            ],

        "deleted_article_identifiers_all_present_in_xml":
            all(
                deletion_evidence[
                    "deleted_article_identifiers_present"
                ].values()
            ),

        "historical_documents_196":
            len(
                historical
            )
            == 196,

        "xml_normalized_historical_documents_191":
            len(
                historical_normalized
            )
            == 191,

        "dlist_targets_exact":
            set(
                dlist_evidence
            )
            == set(
                DLIST_NORMALIZATION_TARGETS
            ),

        "dlist_article_133_delta_12":
            dlist_evidence[
                "133"
            ][
                "delta"
            ]
            == 12,

        "dlist_article_141_delta_2":
            dlist_evidence[
                "141"
            ][
                "delta"
            ]
            == 2,

        "dlist_article_141b_delta_2":
            dlist_evidence[
                "141B"
            ][
                "delta"
            ]
            == 2,

        "dlist_total_delta_16":
            sum(
                row[
                    "delta"
                ]
                for row
                in dlist_evidence.values()
            )
            == 16,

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

        "generated_documents_191":
            (
                isinstance(
                    generated_stage3,
                    list,
                )
                and len(
                    generated_stage3
                )
                == 191
            ),

        "generated_exact_xml_normalized_historical":
            normalized_historical_exact,

        "deleted_articles_absent_from_current_stage3":
            not generated_deleted_articles_present,

        "legal_scopes_key_count_191":
            legal_scopes_key_count
            == 191,

        "legal_scopes_nonempty_count_0":
            legal_scopes_nonempty_count
            == 0,

        "direct_chunk_exception_none":
            direct_chunk_exception
            is None,

        "generated_chunks_794":
            (
                isinstance(
                    generated_chunks,
                    list,
                )
                and len(
                    generated_chunks
                )
                == 794
            ),

        "direct_chunks_794":
            len(
                direct_chunks
            )
            == 794,

        "generated_chunks_exact_direct":
            generated_equals_direct_chunks,

        "chunk_source_roundtrip_failures_0":
            not chunk_failures,

        "attached_occurrences_1549":
            occurrences[
                "attached"
            ]
            == 1549,

        "occurrence_status_exact":
            occurrences[
                "status"
            ]
            == {
                "RESOLVED":
                    1070,
                "EXTERNAL_ACT":
                    432,
                "UNRESOLVED":
                    47,
            },

        "raw_article_representation_mismatches_856":
            occurrences[
                "raw_article_representation_mismatches"
            ]
            == 856,

        "article_normalization_failures_0":
            not occurrences[
                "article_normalization_failures"
            ],

        "source_lookup_failures_0":
            not occurrences[
                "source_lookup_failures"
            ],

        "source_roundtrip_failures_0":
            not occurrences[
                "source_roundtrip_failures"
            ],

        "local_roundtrip_failures_0":
            not occurrences[
                "local_roundtrip_failures"
            ],

        "schema_failures_0":
            not occurrences[
                "schema_failures"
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

    overall = not failing

    payload = {
        "phase":
            PHASE,
        "purpose":
            (
                "Final offline end-to-end P1-05 gate. "
                "The historical CRD Stage3 oracle is normalized only from "
                "independently proven XML facts: deleted TITLE IV Articles "
                "28-32, current legal_scopes=[] schema, and XML DLIST "
                "TERM/DEFINITION structure for Articles 133, 141 and 141B."
            ),
        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                actual_hashes,
            "final":
                final_hashes,
        },
        "oracle": {
            "historical_documents":
                len(
                    historical
                ),
            "normalized_documents":
                len(
                    historical_normalized
                ),
            "deleted_articles":
                sorted(
                    DELETED_ARTICLES
                ),
            "deletion_evidence":
                deletion_evidence,
            "dlist_evidence":
                dlist_evidence,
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
                    str(
                        path
                    )
                    for path
                    in generated_stage3_files
                ],
            "documents":
                (
                    len(
                        generated_stage3
                    )
                    if isinstance(
                        generated_stage3,
                        list,
                    )
                    else None
                ),
            "exact_xml_normalized_historical":
                normalized_historical_exact,
            "deleted_articles_present":
                generated_deleted_articles_present,
            "legal_scopes_key_count":
                legal_scopes_key_count,
            "legal_scopes_nonempty_count":
                legal_scopes_nonempty_count,
            "sha256":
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
                    str(
                        path
                    )
                    for path
                    in generated_chunked_files
                ],
            "generated_chunks":
                (
                    len(
                        generated_chunks
                    )
                    if isinstance(
                        generated_chunks,
                        list,
                    )
                    else None
                ),
            "direct_chunks":
                len(
                    direct_chunks
                ),
            "direct_exception":
                direct_chunk_exception,
            "generated_exact_direct":
                generated_equals_direct_chunks,
            "source_roundtrip_failures":
                chunk_failures,
        },
        "legal_addresses":
            occurrences,
        "checks":
            checks,
        "failing_checks":
            failing,
        "overall_final_green":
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
    print(
        "="
        * 120
    )
    print(
        "7. ASSERTIONS"
    )
    print(
        "="
        * 120
    )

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
    print(
        "="
        * 120
    )
    print(
        "8. RESULT"
    )
    print(
        "="
        * 120
    )
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-05D final offline E2E:",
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
    print(
        "="
        * 120
    )
    print(
        "FIN"
    )
    print(
        "="
        * 120
    )

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
