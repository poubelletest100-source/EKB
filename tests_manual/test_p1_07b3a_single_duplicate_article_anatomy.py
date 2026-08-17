from __future__ import annotations

"""
P1-07B3A — TARGETED ANATOMY OF THE SINGLE DUPLICATE ARTICLE IDENTITY

Purpose
-------
Diagnose the one and only semantic blocker reported by P1-07B3:
exactly one duplicated Article_number within one act.

This harness is strictly read-only. It does not parse the whole corpus again,
does not write into the B2 worktree, and does not invoke chunking.

It:
- freezes the current production/B1/B2/B3 harness hashes;
- requires the exact B3 RED profile (5,174 objects, 5,174 unique IDs,
  one duplicate Article_number group, zero duplicate metadata IDs);
- independently re-discovers duplicate article-number groups from the 256 JSON;
- prints every involved object with source XML, metadata ID, title, text length,
  text preview, metadata keys and selected metadata;
- compares the duplicate objects (text/title/source/metadata equality);
- re-parses ONLY the involved source XML file(s) with the unchanged production
  RegDocument to prove which source emits which article object;
- inventories raw <article> tag counts in those source files;
- records SHA256 of involved JSON/XML files;
- classifies the 305 zero-object XML files by filename family for context.

No production writes. No network. No acquisition. No Stage 3 execution.
No Stage 4.
"""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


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
    "tests_manual/test_p1_07b2_real_stage3_isolated_worktree.py":
        "dc0a5e49030dfe1bfdbefb96f0b26b0e131519309d478fd0f40da3a6cd160e14",
    "tests_manual/test_p1_07b3_stage3_semantic_integrity_audit_v2.py":
        "07c7fd02c29db0b0c757ea4689e9e32896b338af5144109fe2294d4498654e60",
    "tests_manual/test_p1_07b3/STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
    "tests_manual/test_p1_06x17b/staging_manifest.json":
        "c6c7e2db8aa08adce1e508a4b7a05a344347f5523ac76b91dc7fcbe632bd0663",
    "tests_manual/test_p1_06x17b/SHA256SUMS.txt":
        "ec52d5f6879ab4ba28ce2511e6500c66183888f14a03c03c7675519c9fc50d59",
}

B3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3"
    / "stage3_semantic_integrity_audit.json"
)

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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "single_duplicate_article_anatomy.json"
)

EXPECTED_DOCUMENTS = 256
EXPECTED_OBJECTS = 5174
EXPECTED_UNIQUE_IDS = 5174
EXPECTED_XML = 899
EXPECTED_ZERO_OBJECT_XML = 305


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def normalize_space(value: Any) -> str:
    return " ".join(
        str(
            value
            if value is not None
            else ""
        ).split()
    )


def article_number(obj: dict) -> str:
    metadata = obj.get(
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
    ).strip().upper()


def content_type(obj: dict) -> str:
    metadata = obj.get(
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
            "content_type",
            "article",
        )
        or "article"
    ).strip().casefold()


def b3_red_gate() -> tuple[bool, dict[str, Any]]:
    if not B3_EVIDENCE.is_file():
        return False, {
            "reason":
                "B3 evidence missing",
        }

    payload = json.loads(
        B3_EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    duplicate_articles = (
        payload.get(
            "duplicate_articles"
        )
        or []
    )

    duplicate_ids = (
        payload.get(
            "duplicate_metadata_ids"
        )
        or {}
    )

    checks = (
        payload.get(
            "checks"
        )
        or {}
    )

    gate = (
        payload.get("phase")
        == "P1-07B3"
        and payload.get("status")
        == "RED"
        and payload.get(
            "document_count"
        )
        == EXPECTED_DOCUMENTS
        and payload.get(
            "total_objects"
        )
        == EXPECTED_OBJECTS
        and payload.get(
            "unique_metadata_ids"
        )
        == EXPECTED_UNIQUE_IDS
        and len(
            duplicate_articles
        )
        == 1
        and duplicate_ids
        == {}
        and checks.get(
            "all_metadata_ids_recompute_exact"
        )
        is True
        and checks.get(
            "all_metadata_celex_match_folder_identity"
        )
        is True
        and checks.get(
            "all_metadata_sources_reference_real_xml"
        )
        is True
        and checks.get(
            "zero_duplicate_metadata_ids"
        )
        is True
        and checks.get(
            "zero_duplicate_article_numbers_within_act"
        )
        is False
        and checks.get(
            "semantic_stage3_ready_for_chunking_audit"
        )
        is False
    )

    return gate, {
        "status":
            payload.get(
                "status"
            ),
        "duplicate_articles":
            duplicate_articles,
        "hard_failure_counts":
            payload.get(
                "hard_failure_counts"
            ),
        "failures":
            payload.get(
                "failures"
            ),
    }


def load_all_stage3() -> tuple[
    dict[str, list[dict]],
    int,
]:
    by_document = {}
    total = 0

    for document_dir in sorted(
        [
            path
            for path in WORKTREE.iterdir()
            if path.is_dir()
        ],
        key=lambda path:
            path.name.casefold(),
    ):
        json_path = (
            document_dir
            / "json"
            / f"{document_dir.name}.json"
        )

        payload = json.loads(
            json_path.read_text(
                encoding="utf-8"
            )
        )

        if not isinstance(
            payload,
            list,
        ):
            raise RuntimeError(
                f"JSON not list: {json_path}"
            )

        by_document[
            document_dir.name
        ] = payload

        total += len(
            payload
        )

    return (
        by_document,
        total,
    )


def independently_find_duplicate_articles(
    documents: dict[str, list[dict]],
) -> list[dict[str, Any]]:
    groups = []

    for document_name, rows in (
        documents.items()
    ):
        mapping = defaultdict(
            list
        )

        for index, obj in enumerate(
            rows
        ):
            if not isinstance(
                obj,
                dict,
            ):
                continue

            if content_type(
                obj
            ) != "article":
                continue

            number = article_number(
                obj
            )

            if number:
                mapping[
                    number
                ].append(
                    (
                        index,
                        obj,
                    )
                )

        for number, occurrences in (
            mapping.items()
        ):
            if len(
                occurrences
            ) > 1:
                groups.append(
                    {
                        "document":
                            document_name,
                        "Article_number":
                            number,
                        "occurrences":
                            occurrences,
                    }
                )

    return groups


def selected_metadata(
    metadata: dict,
) -> dict[str, Any]:
    preferred = [
        "id",
        "Article_number",
        "Article_Title",
        "content_type",
        "celex",
        "source",
        "document",
        "no.oj",
        "level 1",
        "level 2",
        "level 3",
        "level 4",
        "level 5",
    ]

    return {
        key:
            metadata.get(
                key
            )
        for key in preferred
        if key in metadata
    }


def object_row(
    document_name: str,
    index: int,
    obj: dict,
) -> dict[str, Any]:
    metadata = obj.get(
        "metadata",
        {},
    )

    text = str(
        obj.get(
            "text",
            "",
        )
        or ""
    )

    source = str(
        metadata.get(
            "source",
            "",
        )
        or ""
    ).strip()

    source_path = (
        WORKTREE
        / document_name
        / "xml"
        / source
    )

    return {
        "document":
            document_name,
        "index":
            index,
        "Article_number":
            str(
                metadata.get(
                    "Article_number",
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
        "content_type":
            str(
                metadata.get(
                    "content_type",
                    "article",
                )
                or "article"
            ),
        "metadata_id":
            str(
                metadata.get(
                    "id",
                    "",
                )
                or ""
            ),
        "source":
            source,
        "source_exists":
            source_path.is_file(),
        "source_sha256":
            (
                digest(
                    source_path
                )
                if source_path.is_file()
                else None
            ),
        "text_length_field":
            obj.get(
                "text_length"
            ),
        "actual_text_length":
            len(
                text
            ),
        "text_sha256":
            sha256(
                text.encode(
                    "utf-8"
                )
            ).hexdigest(),
        "text_preview":
            text[:1000],
        "normalized_text_preview":
            normalize_space(
                text
            )[:1000],
        "metadata_keys":
            sorted(
                metadata.keys()
            ),
        "selected_metadata":
            selected_metadata(
                metadata
            ),
    }


def compare_objects(
    rows: list[dict[str, Any]],
    raw_objects: list[dict],
) -> dict[str, Any]:
    if len(
        rows
    ) != 2:
        return {
            "pairwise":
                False,
            "reason":
                f"expected 2 rows, got {len(rows)}",
        }

    left = rows[0]
    right = rows[1]

    left_obj = raw_objects[0]
    right_obj = raw_objects[1]

    left_metadata = (
        left_obj.get(
            "metadata",
            {}
        )
    )

    right_metadata = (
        right_obj.get(
            "metadata",
            {}
        )
    )

    metadata_diff = {}

    for key in sorted(
        set(
            left_metadata
        )
        | set(
            right_metadata
        )
    ):
        if left_metadata.get(
            key
        ) != right_metadata.get(
            key
        ):
            metadata_diff[
                key
            ] = {
                "left":
                    left_metadata.get(
                        key
                    ),
                "right":
                    right_metadata.get(
                        key
                    ),
            }

    left_text = str(
        left_obj.get(
            "text",
            "",
        )
        or ""
    )

    right_text = str(
        right_obj.get(
            "text",
            "",
        )
        or ""
    )

    return {
        "pairwise":
            True,
        "same_metadata_id":
            left[
                "metadata_id"
            ]
            == right[
                "metadata_id"
            ],
        "same_source":
            left[
                "source"
            ]
            == right[
                "source"
            ],
        "same_title":
            left[
                "Article_Title"
            ]
            == right[
                "Article_Title"
            ],
        "same_text_exact":
            left_text
            == right_text,
        "same_text_normalized":
            normalize_space(
                left_text
            )
            == normalize_space(
                right_text
            ),
        "same_text_sha256":
            left[
                "text_sha256"
            ]
            == right[
                "text_sha256"
            ],
        "metadata_diff":
            metadata_diff,
    }


def raw_article_tag_inventory(
    source_path: Path,
) -> dict[str, Any]:
    xml_text = source_path.read_text(
        encoding="utf-8"
    )

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )

        soup = BeautifulSoup(
            xml_text,
            "lxml",
        )

    article_tags = soup.find_all(
        "article"
    )

    root_names = []

    for child in soup.contents:
        name = getattr(
            child,
            "name",
            None,
        )

        if name:
            root_names.append(
                str(
                    name
                )
            )

    return {
        "source":
            source_path.name,
        "sha256":
            digest(
                source_path
            ),
        "bytes":
            source_path.stat().st_size,
        "root_names":
            root_names,
        "raw_article_tag_count":
            len(
                article_tags
            ),
        "raw_annex_tag_count":
            len(
                soup.find_all(
                    "annex"
                )
            ),
        "raw_preamble_tag_count":
            len(
                soup.find_all(
                    "preamble"
                )
            ),
    }


def reparse_source(
    source_path: Path,
    target_article: str,
) -> dict[str, Any]:
    xml_text = source_path.read_text(
        encoding="utf-8"
    )

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )

        soup = BeautifulSoup(
            xml_text,
            "lxml",
        )

    documents = xml_parser.RegDocument(
        soup,
        source_file=source_path.name,
    ).dump()

    matches = []

    for index, obj in enumerate(
        documents
    ):
        if not isinstance(
            obj,
            dict,
        ):
            continue

        if content_type(
            obj
        ) != "article":
            continue

        if article_number(
            obj
        ) != target_article.upper():
            continue

        metadata = obj.get(
            "metadata",
            {},
        )

        text = str(
            obj.get(
                "text",
                "",
            )
            or ""
        )

        matches.append(
            {
                "index":
                    index,
                "Article_number":
                    metadata.get(
                        "Article_number"
                    ),
                "Article_Title":
                    metadata.get(
                        "Article_Title"
                    ),
                "text_length":
                    len(
                        text
                    ),
                "text_sha256":
                    sha256(
                        text.encode(
                            "utf-8"
                        )
                    ).hexdigest(),
                "text_preview":
                    text[:1000],
                "metadata":
                    selected_metadata(
                        metadata
                    ),
            }
        )

    return {
        "source":
            source_path.name,
        "dump_object_count":
            len(
                documents
            ),
        "target_article_match_count":
            len(
                matches
            ),
        "target_article_matches":
            matches,
    }


def zero_object_xml_inventory() -> dict[str, Any]:
    referenced = set()
    all_xml = set()

    for document_dir in sorted(
        [
            path
            for path in WORKTREE.iterdir()
            if path.is_dir()
        ],
        key=lambda path:
            path.name.casefold(),
    ):
        for xml_path in (
            document_dir
            / "xml"
        ).glob(
            "*.xml"
        ):
            if xml_path.is_file():
                all_xml.add(
                    (
                        document_dir.name,
                        xml_path.name,
                    )
                )

        json_path = (
            document_dir
            / "json"
            / f"{document_dir.name}.json"
        )

        payload = json.loads(
            json_path.read_text(
                encoding="utf-8"
            )
        )

        for obj in payload:
            metadata = (
                obj.get(
                    "metadata",
                    {}
                )
                if isinstance(
                    obj,
                    dict,
                )
                else {}
            )

            if not isinstance(
                metadata,
                dict,
            ):
                continue

            source = str(
                metadata.get(
                    "source",
                    "",
                )
                or ""
            ).strip()

            if source:
                referenced.add(
                    (
                        document_dir.name,
                        source,
                    )
                )

    zero = sorted(
        all_xml
        - referenced
    )

    families = Counter()

    for _, filename in zero:
        lower = filename.casefold()

        if lower.endswith(
            ".doc.xml"
        ):
            family = (
                "doc_wrapper_xml"
            )
        elif ".annex" in lower:
            family = (
                "annex_named_xml"
            )
        elif lower.endswith(
            ".xml"
        ):
            family = (
                "other_xml"
            )
        else:
            family = (
                "other"
            )

        families[
            family
        ] += 1

    return {
        "all_xml_count":
            len(
                all_xml
            ),
        "referenced_xml_count":
            len(
                referenced
            ),
        "zero_object_xml_count":
            len(
                zero
            ),
        "families":
            dict(
                sorted(
                    families.items()
                )
            ),
        "sample":
            zero[:50],
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07B3A — TARGETED ANATOMY OF THE SINGLE "
        "DUPLICATE ARTICLE IDENTITY"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / B3 RED PROFILE GATES")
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

    b3_red, b3_summary = (
        b3_red_gate()
    )

    print(
        "B3 exact isolated RED profile:",
        b3_red,
    )
    print(
        "B3 summary:",
        b3_summary,
    )

    if not (
        hashes_green
        and b3_red
    ):
        print(
            "P1-07B3A: ABORT — expected isolated B3 RED baseline not established."
        )
        return 2

    print()
    print("2. INDEPENDENT DUPLICATE REDISCOVERY")
    print("-" * 120)

    documents, total = (
        load_all_stage3()
    )

    groups = (
        independently_find_duplicate_articles(
            documents
        )
    )

    rediscovery_green = (
        len(
            documents
        )
        == EXPECTED_DOCUMENTS
        and total
        == EXPECTED_OBJECTS
        and len(
            groups
        )
        == 1
        and len(
            groups[0][
                "occurrences"
            ]
        )
        == 2
    )

    print(
        "documents:",
        len(
            documents
        ),
    )
    print(
        "objects:",
        total,
    )
    print(
        "duplicate article groups:",
        len(
            groups
        ),
    )
    print(
        "independent rediscovery exact:",
        rediscovery_green,
    )

    if not rediscovery_green:
        print(
            "P1-07B3A: ABORT — duplicate profile changed."
        )
        return 2

    group = groups[
        0
    ]

    document_name = group[
        "document"
    ]
    target_article = group[
        "Article_number"
    ]
    occurrences = group[
        "occurrences"
    ]

    print(
        "duplicate document:",
        document_name,
    )
    print(
        "duplicate Article_number:",
        target_article,
    )
    print(
        "occurrences:",
        len(
            occurrences
        ),
    )

    print()
    print("3. DUPLICATE OBJECT DETAILS")
    print("-" * 120)

    detailed_rows = []
    raw_objects = []

    for ordinal, (
        index,
        obj,
    ) in enumerate(
        occurrences,
        start=1,
    ):
        row = object_row(
            document_name,
            index,
            obj,
        )

        detailed_rows.append(
            row
        )
        raw_objects.append(
            obj
        )

        print()
        print(
            f"OCCURRENCE {ordinal}"
        )
        print(
            "index:",
            row[
                "index"
            ],
        )
        print(
            "metadata.id:",
            row[
                "metadata_id"
            ],
        )
        print(
            "Article_Title:",
            repr(
                row[
                    "Article_Title"
                ]
            ),
        )
        print(
            "source:",
            row[
                "source"
            ],
        )
        print(
            "source SHA256:",
            row[
                "source_sha256"
            ],
        )
        print(
            "text length:",
            row[
                "actual_text_length"
            ],
        )
        print(
            "text SHA256:",
            row[
                "text_sha256"
            ],
        )
        print(
            "selected metadata:",
            json.dumps(
                row[
                    "selected_metadata"
                ],
                ensure_ascii=False,
                sort_keys=True,
            ),
        )
        print(
            "text preview:",
            repr(
                row[
                    "text_preview"
                ]
            ),
        )

    comparison = compare_objects(
        detailed_rows,
        raw_objects,
    )

    print()
    print("4. PAIRWISE COMPARISON")
    print("-" * 120)

    for key, value in (
        comparison.items()
    ):
        print(
            f"{key}:",
            value,
        )

    print()
    print("5. INVOLVED SOURCE XML ANATOMY")
    print("-" * 120)

    involved_sources = sorted(
        {
            row[
                "source"
            ]
            for row in (
                detailed_rows
            )
        },
        key=str.casefold,
    )

    source_anatomy = []

    for source_name in (
        involved_sources
    ):
        source_path = (
            WORKTREE
            / document_name
            / "xml"
            / source_name
        )

        raw_inventory = (
            raw_article_tag_inventory(
                source_path
            )
        )

        reparsed = (
            reparse_source(
                source_path,
                target_article,
            )
        )

        row = {
            "raw":
                raw_inventory,
            "reparsed":
                reparsed,
        }

        source_anatomy.append(
            row
        )

        print()
        print(
            "source:",
            source_name,
        )
        print(
            "raw root names:",
            raw_inventory[
                "root_names"
            ],
        )
        print(
            "raw <article> tags:",
            raw_inventory[
                "raw_article_tag_count"
            ],
        )
        print(
            "raw <annex> tags:",
            raw_inventory[
                "raw_annex_tag_count"
            ],
        )
        print(
            "RegDocument dump objects:",
            reparsed[
                "dump_object_count"
            ],
        )
        print(
            "target article matches from this source:",
            reparsed[
                "target_article_match_count"
            ],
        )
        print(
            "target matches:",
            json.dumps(
                reparsed[
                    "target_article_matches"
                ],
                ensure_ascii=False,
                indent=2,
            ),
        )

    print()
    print("6. ZERO-OBJECT XML CONTEXT")
    print("-" * 120)

    zero_inventory = (
        zero_object_xml_inventory()
    )

    for key, value in (
        zero_inventory.items()
    ):
        print(
            f"{key}:",
            value,
        )

    print()
    print("7. DIAGNOSTIC CLASSIFICATION SIGNALS")
    print("-" * 120)

    same_source = bool(
        comparison.get(
            "same_source"
        )
    )

    same_text = bool(
        comparison.get(
            "same_text_exact"
        )
    )

    same_normalized_text = bool(
        comparison.get(
            "same_text_normalized"
        )
    )

    same_title = bool(
        comparison.get(
            "same_title"
        )
    )

    source_count = len(
        involved_sources
    )

    if (
        same_source
        and same_text
    ):
        classification = (
            "HIGH_CONFIDENCE_DUPLICATE_EMISSION_SAME_SOURCE"
        )
    elif (
        source_count
        > 1
        and same_text
    ):
        classification = (
            "HIGH_CONFIDENCE_DUPLICATE_CONTENT_ACROSS_SOURCE_XML"
        )
    elif (
        source_count
        > 1
        and same_normalized_text
    ):
        classification = (
            "LIKELY_DUPLICATE_CONTENT_ACROSS_SOURCE_XML_FORMATTING_ONLY"
        )
    elif (
        source_count
        > 1
        and not same_normalized_text
    ):
        classification = (
            "SAME_ARTICLE_NUMBER_DIFFERENT_CONTENT_ACROSS_SOURCE_XML_REQUIRES_LEGAL_STRUCTURE_REVIEW"
        )
    elif (
        same_source
        and not same_normalized_text
    ):
        classification = (
            "SAME_SOURCE_REPEATED_ARTICLE_NUMBER_WITH_DIFFERENT_CONTENT_REQUIRES_PARSER_STRUCTURE_REVIEW"
        )
    else:
        classification = (
            "INDETERMINATE"
        )

    print(
        "same source:",
        same_source,
    )
    print(
        "same title:",
        same_title,
    )
    print(
        "same exact text:",
        same_text,
    )
    print(
        "same normalized text:",
        same_normalized_text,
    )
    print(
        "involved source XML count:",
        source_count,
    )
    print(
        "classification:",
        classification,
    )

    checks = {
        "hashes_green":
            hashes_green,
        "b3_isolated_red_profile_exact":
            b3_red,
        "duplicate_rediscovered_independently":
            rediscovery_green,
        "exactly_one_duplicate_group":
            len(
                groups
            )
            == 1,
        "exactly_two_article_occurrences":
            len(
                occurrences
            )
            == 2,
        "both_duplicate_sources_exist":
            all(
                row[
                    "source_exists"
                ]
                for row in (
                    detailed_rows
                )
            ),
        "involved_sources_reparse_target_article":
            all(
                row[
                    "reparsed"
                ][
                    "target_article_match_count"
                ]
                >= 1
                for row in (
                    source_anatomy
                )
            ),
        "zero_object_xml_inventory_matches_b3":
            (
                zero_inventory[
                    "all_xml_count"
                ]
                == EXPECTED_XML
                and zero_inventory[
                    "zero_object_xml_count"
                ]
                == EXPECTED_ZERO_OBJECT_XML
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

    payload = {
        "phase":
            "P1-07B3A",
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
        "duplicate_document":
            document_name,
        "duplicate_article_number":
            target_article,
        "duplicate_objects":
            detailed_rows,
        "pairwise_comparison":
            comparison,
        "source_anatomy":
            source_anatomy,
        "zero_object_xml_inventory":
            zero_inventory,
        "diagnostic_classification":
            classification,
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

    print()
    print("8. RESULT")
    print("-" * 120)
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
        "B2 worktree modified:",
        False,
    )
    print(
        "Stage 4 invoked:",
        False,
    )

    if failures:
        print(
            "P1-07B3A: HARNESS FAILURE — diagnostic baseline could not be reproduced."
        )
        return 2

    print(
        "P1-07B3A: GREEN DIAGNOSTIC — the single duplicate Article_number "
        "has been isolated to two concrete Stage-3 objects and their source XML; "
        "use the classification/details above before deciding whether a production "
        "deduplication or parser fix is warranted."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
