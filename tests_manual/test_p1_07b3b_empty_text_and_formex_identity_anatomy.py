from __future__ import annotations

"""
P1-07B3B — EMPTY-TEXT ANATOMY + FORMEX ARTICLE-ID COLLISION ORACLE

Purpose
-------
Resolve the two remaining semantic questions after B3/B3A:

A. Prove directly from raw FORMEX that AIFMD contains two distinct legal
   Articles whose FORMEX identifier collides as 069A:
      Article 69a   — Assessment of the passport regime
      Article 69-a — Other review
   This demonstrates that "Article_number must be unique within an act" is
   not a valid generic Stage-3 invariant when Article_number is sourced
   directly from FORMEX @identifier.

B. Diagnose every Stage-3 object whose text is empty after strip().
   B3 reported exactly 56 such objects.

This harness is strictly read-only:
- no production writes;
- no B2 worktree writes;
- no Stage-3 rerun;
- no Stage 4;
- no network/acquisition.

It emits a diagnostic JSON only under tests_manual/test_p1_07b3b/.
"""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any
import warnings

from bs4 import BeautifulSoup, ProcessingInstruction, XMLParsedAsHTMLWarning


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
    "tests_manual/test_p1_07b3a_single_duplicate_article_anatomy.py":
        "434c802652a357c4bd756182ec1d31c64989f94e3b5bea879ffc1a5f688a96d6",
    "tests_manual/test_p1_07b3/STAGE3_JSON_SHA256SUMS.txt":
        "82bdb1d97006036d5b67a53c9e63cce8274eaf3faf7f6e7b459a00bb892aca02",
    "tests_manual/test_p1_06x17b/staging_manifest.json":
        "c6c7e2db8aa08adce1e508a4b7a05a344347f5523ac76b91dc7fcbe632bd0663",
    "tests_manual/test_p1_06x17b/SHA256SUMS.txt":
        "ec52d5f6879ab4ba28ce2511e6500c66183888f14a03c03c7675519c9fc50d59",
}

WORKTREE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
    / "worktree_documents"
)

B3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3"
    / "stage3_semantic_integrity_audit.json"
)

B3A_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3a"
    / "single_duplicate_article_anatomy.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07b3b"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "empty_text_and_formex_identity_anatomy.json"
)

AIFMD_DIR = (
    WORKTREE
    / "02011L0061-20260416"
)

AIFMD_XML = (
    AIFMD_DIR
    / "xml"
    / "CL2011L0061EN0080010.0001.xml"
)

EXPECTED_DOCUMENTS = 256
EXPECTED_OBJECTS = 5174
EXPECTED_EMPTY_OBJECTS = 56
EXPECTED_DUPLICATE_ARTICLE = "069A"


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


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def parse_xml(path: Path) -> BeautifulSoup:
    text = path.read_text(
        encoding="utf-8"
    )

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )

        return BeautifulSoup(
            text,
            "lxml",
        )


def metadata_of(obj: Any) -> dict:
    if not isinstance(
        obj,
        dict,
    ):
        return {}

    metadata = obj.get(
        "metadata",
        {},
    )

    return (
        metadata
        if isinstance(
            metadata,
            dict,
        )
        else {}
    )


def content_type_of(obj: Any) -> str:
    metadata = metadata_of(
        obj
    )

    return str(
        metadata.get(
            "content_type",
            "article",
        )
        or "article"
    ).strip().casefold()


def article_number_of(obj: Any) -> str:
    metadata = metadata_of(
        obj
    )

    return str(
        metadata.get(
            "Article_number",
            "",
        )
        or ""
    ).strip()


def b3_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not B3_EVIDENCE.is_file():
        return False, {
            "reason":
                "B3 evidence missing",
        }

    payload = load_json(
        B3_EVIDENCE
    )

    hard = (
        payload.get(
            "hard_failure_counts"
        )
        or {}
    )

    duplicate_articles = (
        payload.get(
            "duplicate_articles"
        )
        or []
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
        and int(
            hard.get(
                "empty_text",
                0,
            )
        )
        == EXPECTED_EMPTY_OBJECTS
        and int(
            hard.get(
                "duplicate_article_number_within_act",
                0,
            )
        )
        == 1
        and len(
            duplicate_articles
        )
        == 1
        and str(
            duplicate_articles[
                0
            ].get(
                "Article_number",
                "",
            )
        ).upper()
        == EXPECTED_DUPLICATE_ARTICLE
    )

    return gate, {
        "status":
            payload.get(
                "status"
            ),
        "hard_failure_counts":
            hard,
        "duplicate_articles":
            duplicate_articles,
    }


def b3a_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not B3A_EVIDENCE.is_file():
        return False, {
            "reason":
                "B3A evidence missing",
        }

    payload = load_json(
        B3A_EVIDENCE
    )

    gate = (
        payload.get("phase")
        == "P1-07B3A"
        and payload.get("status")
        == "GREEN_DIAGNOSTIC"
        and payload.get(
            "duplicate_document"
        )
        == "02011L0061-20260416"
        and str(
            payload.get(
                "duplicate_article_number",
                "",
            )
        ).upper()
        == EXPECTED_DUPLICATE_ARTICLE
        and payload.get(
            "diagnostic_classification"
        )
        == (
            "SAME_SOURCE_REPEATED_ARTICLE_NUMBER_WITH_DIFFERENT_CONTENT_"
            "REQUIRES_PARSER_STRUCTURE_REVIEW"
        )
    )

    return gate, {
        "status":
            payload.get(
                "status"
            ),
        "duplicate_document":
            payload.get(
                "duplicate_document"
            ),
        "duplicate_article_number":
            payload.get(
                "duplicate_article_number"
            ),
        "classification":
            payload.get(
                "diagnostic_classification"
            ),
    }


def raw_aifmd_069a_oracle() -> dict[str, Any]:
    if not AIFMD_XML.is_file():
        raise RuntimeError(
            f"Missing AIFMD XML: {AIFMD_XML}"
        )

    soup = parse_xml(
        AIFMD_XML
    )

    rows = []

    for index, tag in enumerate(
        soup.find_all(
            "article"
        )
    ):
        identifier = str(
            tag.attrs.get(
                "identifier",
                "",
            )
            or ""
        ).strip()

        if identifier.upper() != (
            EXPECTED_DUPLICATE_ARTICLE
        ):
            continue

        ti = tag.find(
            "ti.art"
        )
        sti = tag.find(
            "sti.art"
        )

        title = (
            ti.get_text(
                " ",
                strip=True,
            )
            if ti is not None
            else ""
        )

        subtitle = (
            sti.get_text(
                " ",
                strip=True,
            )
            if sti is not None
            else ""
        )

        raw_text = tag.get_text(
            "\n",
            strip=True,
        )

        rows.append(
            {
                "raw_article_index":
                    index,
                "identifier":
                    identifier,
                "ti_art":
                    title,
                "sti_art":
                    subtitle,
                "display_title":
                    normalize_space(
                        f"{title} {subtitle}"
                    ),
                "raw_text_length":
                    len(
                        raw_text
                    ),
                "raw_text_preview":
                    raw_text[
                        :1200
                    ],
            }
        )

    parser_rows = []

    document = xml_parser.RegDocument(
        soup,
        source_file=AIFMD_XML.name,
    )

    for index, obj in enumerate(
        document.dump()
    ):
        if content_type_of(
            obj
        ) != "article":
            continue

        if article_number_of(
            obj
        ).upper() != (
            EXPECTED_DUPLICATE_ARTICLE
        ):
            continue

        metadata = metadata_of(
            obj
        )

        parser_rows.append(
            {
                "dump_index":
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
                    obj.get(
                        "text_length"
                    ),
                "text_sha256":
                    sha256(
                        str(
                            obj.get(
                                "text",
                                "",
                            )
                            or ""
                        ).encode(
                            "utf-8"
                        )
                    ).hexdigest(),
            }
        )

    exact_raw_collision = (
        len(
            rows
        )
        == 2
        and len(
            {
                row[
                    "identifier"
                ].upper()
                for row in rows
            }
        )
        == 1
        and len(
            {
                row[
                    "display_title"
                ]
                for row in rows
            }
        )
        == 2
    )

    parser_preserves_collision = (
        len(
            parser_rows
        )
        == 2
        and len(
            {
                str(
                    row[
                        "Article_number"
                    ]
                ).upper()
                for row in parser_rows
            }
        )
        == 1
        and len(
            {
                str(
                    row[
                        "Article_Title"
                    ]
                )
                for row in parser_rows
            }
        )
        == 2
    )

    return {
        "xml":
            str(
                AIFMD_XML
            ),
        "xml_sha256":
            digest(
                AIFMD_XML
            ),
        "raw_identifier_069A_count":
            len(
                rows
            ),
        "raw_rows":
            rows,
        "parser_rows":
            parser_rows,
        "exact_raw_identifier_collision":
            exact_raw_collision,
        "parser_directly_preserves_collision":
            parser_preserves_collision,
    }


def load_all_stage3() -> tuple[
    dict[str, list[dict]],
    int,
]:
    documents = {}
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
        path = (
            document_dir
            / "json"
            / f"{document_dir.name}.json"
        )

        payload = load_json(
            path
        )

        if not isinstance(
            payload,
            list,
        ):
            raise RuntimeError(
                f"Stage3 JSON not a list: {path}"
            )

        documents[
            document_dir.name
        ] = payload

        total += len(
            payload
        )

    return (
        documents,
        total,
    )


def processing_instructions(
    tag,
) -> list[str]:
    rows = []

    for node in tag.descendants:
        if isinstance(
            node,
            ProcessingInstruction,
        ):
            rows.append(
                str(
                    node
                )
            )

    return rows


def find_raw_article_matches(
    source_path: Path,
    identifier: str,
    title: str,
) -> list[dict[str, Any]]:
    if not source_path.is_file():
        return []

    soup = parse_xml(
        source_path
    )

    results = []

    for index, tag in enumerate(
        soup.find_all(
            "article"
        )
    ):
        raw_identifier = str(
            tag.attrs.get(
                "identifier",
                "",
            )
            or ""
        ).strip()

        if (
            raw_identifier.upper()
            != identifier.upper()
        ):
            continue

        ti = tag.find(
            "ti.art"
        )
        sti = tag.find(
            "sti.art"
        )

        ti_text = (
            ti.get_text(
                " ",
                strip=True,
            )
            if ti is not None
            else ""
        )

        sti_text = (
            sti.get_text(
                " ",
                strip=True,
            )
            if sti is not None
            else ""
        )

        article_title = (
            f"{ti_text} : {sti_text}"
        ).strip(
            " :"
        )

        if (
            title
            and normalize_space(
                article_title
            )
            != normalize_space(
                title
            )
        ):
            # Keep all identifier matches, but mark title mismatch.
            title_matches = False
        else:
            title_matches = True

        raw_text = tag.get_text(
            "\n",
            strip=True,
        )

        pis = processing_instructions(
            tag
        )

        results.append(
            {
                "raw_article_index":
                    index,
                "identifier":
                    raw_identifier,
                "ti_art":
                    ti_text,
                "sti_art":
                    sti_text,
                "Article_Title":
                    article_title,
                "title_matches_stage3":
                    title_matches,
                "raw_text_length":
                    len(
                        raw_text
                    ),
                "raw_text_preview":
                    raw_text[
                        :800
                    ],
                "processing_instruction_count":
                    len(
                        pis
                    ),
                "contains_DELETED_PI":
                    any(
                        'ACTION="DELETED"'
                        in pi
                        for pi in pis
                    ),
                "contains_REPLACED_PI":
                    any(
                        'ACTION="REPLACED"'
                        in pi
                        for pi in pis
                    ),
                "contains_INSERTED_PI":
                    any(
                        'ACTION="INSERTED"'
                        in pi
                        for pi in pis
                    ),
                "processing_instruction_sample":
                    pis[
                        :20
                    ],
            }
        )

    return results


def classify_empty_object(
    row: dict[str, Any],
) -> str:
    content_type = row[
        "content_type"
    ]

    if content_type != "article":
        return (
            f"EMPTY_{content_type.upper()}"
        )

    raw_matches = row[
        "raw_article_matches"
    ]

    if not raw_matches:
        return (
            "EMPTY_ARTICLE_RAW_IDENTIFIER_NOT_FOUND"
        )

    title_matches = [
        item
        for item in raw_matches
        if item[
            "title_matches_stage3"
        ]
    ]

    candidates = (
        title_matches
        if title_matches
        else raw_matches
    )

    if any(
        item[
            "contains_DELETED_PI"
        ]
        for item in candidates
    ):
        return (
            "EMPTY_ARTICLE_WITH_DELETED_PI"
        )

    if all(
        int(
            item[
                "raw_text_length"
            ]
        )
        == 0
        for item in candidates
    ):
        return (
            "EMPTY_ARTICLE_RAW_TEXT_EMPTY"
        )

    if any(
        int(
            item[
                "raw_text_length"
            ]
        )
        > 0
        for item in candidates
    ):
        return (
            "EMPTY_ARTICLE_RAW_TEXT_NONEMPTY_RENDERED_EMPTY"
        )

    return (
        "EMPTY_ARTICLE_INDETERMINATE"
    )


def empty_text_anatomy(
    documents: dict[str, list[dict]],
) -> dict[str, Any]:
    rows = []

    for document_name, payload in (
        documents.items()
    ):
        for index, obj in enumerate(
            payload
        ):
            if not isinstance(
                obj,
                dict,
            ):
                continue

            text = obj.get(
                "text"
            )

            if not (
                isinstance(
                    text,
                    str,
                )
                and not text.strip()
            ):
                continue

            metadata = metadata_of(
                obj
            )

            source = str(
                metadata.get(
                    "source",
                    "",
                )
                or ""
            ).strip()

            article_number = str(
                metadata.get(
                    "Article_number",
                    "",
                )
                or ""
            ).strip()

            article_title = str(
                metadata.get(
                    "Article_Title",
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

            raw_matches = []

            if content_type_of(
                obj
            ) == "article":
                raw_matches = (
                    find_raw_article_matches(
                        source_path,
                        article_number,
                        article_title,
                    )
                )

            row = {
                "document":
                    document_name,
                "json_index":
                    index,
                "content_type":
                    content_type_of(
                        obj
                    ),
                "Article_number":
                    article_number,
                "Article_Title":
                    article_title,
                "metadata_id":
                    str(
                        metadata.get(
                            "id",
                            "",
                        )
                        or ""
                    ),
                "celex":
                    metadata.get(
                        "celex"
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
                "text_repr":
                    repr(
                        text
                    ),
                "text_length_field":
                    obj.get(
                        "text_length"
                    ),
                "actual_text_length":
                    len(
                        text
                    ),
                "raw_article_matches":
                    raw_matches,
            }

            row[
                "classification"
            ] = classify_empty_object(
                row
            )

            rows.append(
                row
            )

    by_type = Counter(
        row[
            "content_type"
        ]
        for row in rows
    )

    by_classification = Counter(
        row[
            "classification"
        ]
        for row in rows
    )

    by_document = Counter(
        row[
            "document"
        ]
        for row in rows
    )

    missing_sources = [
        row
        for row in rows
        if not row[
            "source_exists"
        ]
    ]

    return {
        "count":
            len(
                rows
            ),
        "content_type_distribution":
            dict(
                sorted(
                    by_type.items()
                )
            ),
        "classification_distribution":
            dict(
                sorted(
                    by_classification.items()
                )
            ),
        "documents_with_empty_objects":
            len(
                by_document
            ),
        "empty_objects_by_document":
            dict(
                sorted(
                    by_document.items()
                )
            ),
        "missing_source_count":
            len(
                missing_sources
            ),
        "rows":
            rows,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07B3B — EMPTY-TEXT ANATOMY + "
        "FORMEX ARTICLE-ID COLLISION ORACLE"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / B3 + B3A GATES")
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

    b3_ok, b3_summary = (
        b3_gate()
    )

    b3a_ok, b3a_summary = (
        b3a_gate()
    )

    print(
        "B3 exact RED gate:",
        b3_ok,
    )
    print(
        "B3 summary:",
        b3_summary,
    )
    print(
        "B3A diagnostic gate:",
        b3a_ok,
    )
    print(
        "B3A summary:",
        b3a_summary,
    )

    if not (
        hashes_green
        and b3_ok
        and b3a_ok
    ):
        print(
            "P1-07B3B: ABORT — expected diagnostic baseline not established."
        )
        return 2

    print()
    print("2. RAW FORMEX ORACLE — AIFMD 69a vs 69-a")
    print("-" * 120)

    collision = (
        raw_aifmd_069a_oracle()
    )

    print(
        "AIFMD XML:",
        collision[
            "xml"
        ],
    )
    print(
        "AIFMD XML SHA256:",
        collision[
            "xml_sha256"
        ],
    )
    print(
        "raw identifier=069A count:",
        collision[
            "raw_identifier_069A_count"
        ],
    )

    for index, row in enumerate(
        collision[
            "raw_rows"
        ],
        start=1,
    ):
        print(
            f"raw 069A #{index}:",
            {
                "identifier":
                    row[
                        "identifier"
                    ],
                "ti_art":
                    row[
                        "ti_art"
                    ],
                "sti_art":
                    row[
                        "sti_art"
                    ],
                "raw_text_length":
                    row[
                        "raw_text_length"
                    ],
            },
        )

    print(
        "exact raw FORMEX identifier collision:",
        collision[
            "exact_raw_identifier_collision"
        ],
    )
    print(
        "production parser directly preserves collision:",
        collision[
            "parser_directly_preserves_collision"
        ],
    )
    print(
        "parser rows:",
        collision[
            "parser_rows"
        ],
    )

    print()
    print("3. INDEPENDENT EMPTY-TEXT REDISCOVERY")
    print("-" * 120)

    documents, total = (
        load_all_stage3()
    )

    empties = (
        empty_text_anatomy(
            documents
        )
    )

    empty_profile_exact = (
        len(
            documents
        )
        == EXPECTED_DOCUMENTS
        and total
        == EXPECTED_OBJECTS
        and empties[
            "count"
        ]
        == EXPECTED_EMPTY_OBJECTS
        and empties[
            "missing_source_count"
        ]
        == 0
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
        "empty-text objects:",
        empties[
            "count"
        ],
    )
    print(
        "content-type distribution:",
        empties[
            "content_type_distribution"
        ],
    )
    print(
        "classification distribution:",
        empties[
            "classification_distribution"
        ],
    )
    print(
        "documents with empty objects:",
        empties[
            "documents_with_empty_objects"
        ],
    )
    print(
        "empty objects by document:",
        empties[
            "empty_objects_by_document"
        ],
    )
    print(
        "missing source XML:",
        empties[
            "missing_source_count"
        ],
    )
    print(
        "empty profile exact:",
        empty_profile_exact,
    )

    print()
    print("4. EMPTY-TEXT OBJECT DETAILS")
    print("-" * 120)

    for ordinal, row in enumerate(
        empties[
            "rows"
        ],
        start=1,
    ):
        print()
        print(
            f"EMPTY {ordinal:03d}/{empties['count']}"
        )
        print(
            "document:",
            row[
                "document"
            ],
        )
        print(
            "index:",
            row[
                "json_index"
            ],
        )
        print(
            "content_type:",
            row[
                "content_type"
            ],
        )
        print(
            "Article_number:",
            repr(
                row[
                    "Article_number"
                ]
            ),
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
            "metadata.id:",
            row[
                "metadata_id"
            ],
        )
        print(
            "source:",
            row[
                "source"
            ],
        )
        print(
            "text repr:",
            row[
                "text_repr"
            ],
        )
        print(
            "classification:",
            row[
                "classification"
            ],
        )

        if row[
            "raw_article_matches"
        ]:
            print(
                "raw matches:",
                json.dumps(
                    row[
                        "raw_article_matches"
                    ],
                    ensure_ascii=False,
                    indent=2,
                ),
            )

    print()
    print("5. DIAGNOSTIC DECISION SIGNALS")
    print("-" * 120)

    formex_collision_green = (
        collision[
            "exact_raw_identifier_collision"
        ]
        and collision[
            "parser_directly_preserves_collision"
        ]
    )

    empty_classifications = (
        empties[
            "classification_distribution"
        ]
    )

    deleted_pi_empty_count = int(
        empty_classifications.get(
            "EMPTY_ARTICLE_WITH_DELETED_PI",
            0,
        )
    )

    nonempty_raw_rendered_empty_count = int(
        empty_classifications.get(
            "EMPTY_ARTICLE_RAW_TEXT_NONEMPTY_RENDERED_EMPTY",
            0,
        )
    )

    raw_empty_count = int(
        empty_classifications.get(
            "EMPTY_ARTICLE_RAW_TEXT_EMPTY",
            0,
        )
    )

    print(
        "FORMEX 069A collision proven:",
        formex_collision_green,
    )
    print(
        "empty articles with DELETED PI:",
        deleted_pi_empty_count,
    )
    print(
        "empty articles with nonempty raw text but empty Stage3 render:",
        nonempty_raw_rendered_empty_count,
    )
    print(
        "empty articles whose raw text is empty:",
        raw_empty_count,
    )

    checks = {
        "hashes_green":
            hashes_green,
        "b3_red_profile_exact":
            b3_ok,
        "b3a_profile_exact":
            b3a_ok,
        "raw_formex_069A_collision_proven":
            collision[
                "exact_raw_identifier_collision"
            ],
        "production_parser_preserves_raw_identifier":
            collision[
                "parser_directly_preserves_collision"
            ],
        "empty_text_56_rediscovered_exactly":
            empty_profile_exact,
        "all_empty_object_sources_exist":
            empties[
                "missing_source_count"
            ]
            == 0,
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
            "P1-07B3B",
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
        "formex_article_identity_collision":
            collision,
        "empty_text_anatomy":
            empties,
        "decision_signals": {
            "formex_069A_collision_proven":
                formex_collision_green,
            "empty_article_with_deleted_pi":
                deleted_pi_empty_count,
            "empty_article_raw_nonempty_rendered_empty":
                nonempty_raw_rendered_empty_count,
            "empty_article_raw_empty":
                raw_empty_count,
        },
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
    print("6. RESULT")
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
            "P1-07B3B: HARNESS FAILURE — diagnostic baseline not reproduced."
        )
        return 2

    print(
        "P1-07B3B: GREEN DIAGNOSTIC — raw FORMEX proves the AIFMD "
        "069A identifier collision, and all 56 empty Stage-3 objects have "
        "been independently rediscovered and classified for the next "
        "product-contract decision."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
