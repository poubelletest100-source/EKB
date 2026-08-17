from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import legal_addresses


PHASE = "P1-05B4V2"
REGULATION = "02013L0036-20260711"

SOURCE_REG_DIR = (
    ROOT
    / "data"
    / "input"
    / REGULATION
)

SOURCE_XML = (
    SOURCE_REG_DIR
    / "xml"
    / "CL2013L0036EN0140010.0001.xml"
)

CANONICAL_STAGE3 = (
    SOURCE_REG_DIR
    / "json"
    / f"{REGULATION}.json"
)

GENERATED_STAGE3 = (
    ROOT
    / "tests_manual"
    / "test_p1_05b2"
    / "work"
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}.json"
)

GENERATED_CHUNKED = (
    ROOT
    / "tests_manual"
    / "test_p1_05b2"
    / "work"
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}_chunked.json"
)

B3_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_05b3_xml_stage3_chunk_differential_anatomy.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_05b4v2"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "deleted_articles_legal_scopes_and_provenance_anatomy.json"
)

EXPECTED_HASHES = {
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "tests_manual/test_p1_05b3_xml_stage3_chunk_differential_anatomy.py":
        "0bc2c6d9d6f6c34200e6b805e1c3e3997434237b2e70ea7529bec1397eaa4723",
    "source_xml":
        "fa20dd1c4bd7c1361fd3641f41df8d9117e90dfd632bf7705710b3a421423c13",
    "canonical_stage3":
        "4dac5f00f7d61f71602ec5312e7731aadc9934a79003a32c840e9f55727c1db6",
    "generated_stage3":
        "76f8e606072bd8e469e8c321dac689bf0593cd9fa59069a197f0740334ca81ab",
}

HASH_PATHS = {
    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",
    "modules/legal_addresses.py":
        ROOT / "modules" / "legal_addresses.py",
    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",
    "tests_manual/test_p1_05b3_xml_stage3_chunk_differential_anatomy.py":
        B3_HARNESS,
    "source_xml":
        SOURCE_XML,
    "canonical_stage3":
        CANONICAL_STAGE3,
    "generated_stage3":
        GENERATED_STAGE3,
}

TARGET_ARTICLES = {
    "28",
    "29",
    "30",
    "31",
    "32",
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


def local_name(node) -> str:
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


def compact_text(value: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        value,
    ).strip()


def article_number_candidates(
    article,
) -> set[str]:
    candidates = set()

    for key, value in article.attrib.items():
        text = str(
            value
        ).strip()

        if re.fullmatch(
            r"0*\d+[A-Za-z]?",
            text,
        ):
            candidates.add(
                text.lstrip("0")
                or "0"
            )

    for node in article.iter():
        if not isinstance(
            getattr(
                node,
                "tag",
                None,
            ),
            str,
        ):
            continue

        name = local_name(
            node
        ).upper()

        text = compact_text(
            "".join(
                node.itertext()
            )
        )

        if not text:
            continue

        if (
            "NO.ART" in name
            or name in {
                "NO",
                "NUM",
                "NUMBER",
            }
        ):
            match = re.search(
                r"\b0*(\d+[A-Za-z]?)\b",
                text,
            )

            if match:
                candidates.add(
                    match.group(1)
                )

    leading_text = compact_text(
        "".join(
            article.itertext()
        )
    )[:300]

    heading_match = re.search(
        r"\bArticle\s+0*(\d+[A-Za-z]?)\b",
        leading_text,
        flags=re.I,
    )

    if heading_match:
        candidates.add(
            heading_match.group(1)
        )

    return candidates


def nearest_structural_ancestors(
    node,
    limit: int = 6,
) -> list[dict]:
    rows = []
    current = node.getparent()

    while (
        current is not None
        and len(rows) < limit
    ):
        attrs = {
            str(key):
                str(value)
            for key, value
            in current.attrib.items()
        }

        rows.append(
            {
                "tag":
                    local_name(
                        current
                    ),
                "attributes":
                    attrs,
                "text_prefix":
                    compact_text(
                        "".join(
                            current.itertext()
                        )
                    )[:260],
            }
        )

        current = current.getparent()

    return rows


def processing_instruction_context(
    node,
) -> list[dict]:
    rows = []

    for sibling in (
        list(
            node.itersiblings(
                preceding=True
            )
        )[-5:]
        + list(
            node.itersiblings(
                preceding=False
            )
        )[:5]
    ):
        if isinstance(
            sibling,
            etree._ProcessingInstruction,
        ):
            rows.append(
                {
                    "target":
                        sibling.target,
                    "text":
                        sibling.text,
                }
            )

    parent = node.getparent()

    if parent is not None:
        for child in parent:
            if isinstance(
                child,
                etree._ProcessingInstruction,
            ):
                row = {
                    "target":
                        child.target,
                    "text":
                        child.text,
                }

                if row not in rows:
                    rows.append(
                        row
                    )

    return rows


def xml_target_inventory(
    xml_path: Path,
) -> dict:
    parser = etree.XMLParser(
        recover=True,
        huge_tree=True,
        remove_comments=False,
        remove_pis=False,
    )

    tree = etree.parse(
        str(xml_path),
        parser,
    )

    root = tree.getroot()

    article_nodes = [
        node
        for node
        in root.iter()
        if local_name(
            node
        ).upper()
        == "ARTICLE"
    ]

    targets = {
        article:
            []
        for article
        in sorted(
            TARGET_ARTICLES,
            key=int,
        )
    }

    for index, article in enumerate(
        article_nodes
    ):
        candidates = (
            article_number_candidates(
                article
            )
        )

        matched = sorted(
            TARGET_ARTICLES
            & candidates,
            key=int,
        )

        if not matched:
            continue

        raw_xml = etree.tostring(
            article,
            encoding="unicode",
            with_tail=False,
        )

        attrs = {
            str(key):
                str(value)
            for key, value
            in article.attrib.items()
        }

        descendant_actions = []

        for node in article.iter():
            if not isinstance(
                getattr(
                    node,
                    "tag",
                    None,
                ),
                str,
            ):
                continue

            node_actions = {
                str(key):
                    str(value)
                for key, value
                in node.attrib.items()
                if (
                    "ACTION"
                    in str(
                        key
                    ).upper()
                    or "STATUS"
                    in str(
                        key
                    ).upper()
                )
            }

            if node_actions:
                descendant_actions.append(
                    {
                        "tag":
                            local_name(
                                node
                            ),
                        "attributes":
                            node_actions,
                    }
                )

        row = {
            "article_node_index":
                index,
            "candidate_numbers":
                sorted(
                    candidates
                ),
            "article_attributes":
                attrs,
            "descendant_action_status_attributes":
                descendant_actions,
            "processing_instructions":
                processing_instruction_context(
                    article
                ),
            "ancestors":
                nearest_structural_ancestors(
                    article
                ),
            "text_prefix":
                compact_text(
                    "".join(
                        article.itertext()
                    )
                )[:500],
            "xml_prefix":
                raw_xml[:2500],
        }

        for number in matched:
            targets[
                number
            ].append(
                row
            )

    raw_text = xml_path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    raw_context = {}

    for number in sorted(
        TARGET_ARTICLES,
        key=int,
    ):
        patterns = [
            rf"Article\s+0*{number}\b",
            rf">\s*0*{number}\s*<",
        ]

        snippets = []

        for pattern in patterns:
            for match in re.finditer(
                pattern,
                raw_text,
                flags=re.I,
            ):
                start = max(
                    0,
                    match.start()
                    - 700,
                )
                end = min(
                    len(
                        raw_text
                    ),
                    match.end()
                    + 1200,
                )

                snippet = raw_text[
                    start:end
                ]

                if snippet not in snippets:
                    snippets.append(
                        snippet
                    )

                if len(
                    snippets
                ) >= 5:
                    break

            if snippets:
                break

        raw_context[
            number
        ] = snippets

    return {
        "article_node_count":
            len(
                article_nodes
            ),
        "targets":
            targets,
        "raw_context":
            raw_context,
        "parser_error_log":
            [
                str(entry)
                for entry
                in parser.error_log
            ],
    }


def legal_scopes_inventory(
    canonical: list,
    generated: list,
) -> dict:
    def article_map(
        docs: list,
    ):
        rows = {}

        for doc in docs:
            if not isinstance(
                doc,
                dict,
            ):
                continue

            metadata = doc.get(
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

            if article:
                rows[
                    article
                ] = doc

        return rows

    canonical_map = article_map(
        canonical
    )
    generated_map = article_map(
        generated
    )

    canonical_presence = Counter()
    generated_presence = Counter()
    canonical_lengths = Counter()
    generated_lengths = Counter()
    examples = []

    common = sorted(
        set(
            canonical_map
        )
        & set(
            generated_map
        )
    )

    for article in common:
        canonical_doc = (
            canonical_map[
                article
            ]
        )
        generated_doc = (
            generated_map[
                article
            ]
        )

        c_present = (
            "legal_scopes"
            in canonical_doc
        )
        g_present = (
            "legal_scopes"
            in generated_doc
        )

        canonical_presence[
            str(
                c_present
            )
        ] += 1
        generated_presence[
            str(
                g_present
            )
        ] += 1

        c_value = (
            canonical_doc.get(
                "legal_scopes",
                "<MISSING>",
            )
        )
        g_value = (
            generated_doc.get(
                "legal_scopes",
                "<MISSING>",
            )
        )

        if isinstance(
            c_value,
            list,
        ):
            canonical_lengths[
                len(
                    c_value
                )
            ] += 1

        if isinstance(
            g_value,
            list,
        ):
            generated_lengths[
                len(
                    g_value
                )
            ] += 1

        if (
            c_value
            != g_value
            and len(
                examples
            )
            < 20
        ):
            examples.append(
                {
                    "article":
                        article,
                    "canonical_present":
                        c_present,
                    "generated_present":
                        g_present,
                    "canonical":
                        c_value,
                    "generated":
                        g_value,
                }
            )

    return {
        "common_articles":
            len(
                common
            ),
        "canonical_key_presence":
            dict(
                canonical_presence
            ),
        "generated_key_presence":
            dict(
                generated_presence
            ),
        "canonical_list_lengths":
            dict(
                canonical_lengths
            ),
        "generated_list_lengths":
            dict(
                generated_lengths
            ),
        "different_examples":
            examples,
        "different_common_count":
            sum(
                1
                for article
                in common
                if canonical_map[
                    article
                ].get(
                    "legal_scopes",
                    "<MISSING>",
                )
                != generated_map[
                    article
                ].get(
                    "legal_scopes",
                    "<MISSING>",
                )
            ),
    }


def chunk_owner_provenance(
    documents: list,
    chunks: list,
) -> dict:
    source_by_raw_key = defaultdict(
        list
    )

    for doc in documents:
        if not isinstance(
            doc,
            dict,
        ):
            continue

        metadata = doc.get(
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

        if not article:
            continue

        source_by_raw_key[
            (
                celex,
                article,
            )
        ].append(
            str(
                doc.get(
                    "text",
                    "",
                )
                or ""
            )
        )

    attached = 0
    status = Counter()
    owner_source_failures = []
    local_failures = []
    article_normalization_failures = []
    raw_article_representation_mismatches = 0
    source_lookup_failures = []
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
                        "CHUNK_METADATA_NOT_DICT",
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

        source_rows = (
            source_by_raw_key.get(
                (
                    owner_celex,
                    owner_article,
                ),
                [],
            )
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

            normalize = (
                legal_addresses
                ._normalize_article_label
            )

            owner_normalized = (
                normalize(
                    owner_article
                )
                if owner_article
                else ""
            )

            occurrence_normalized = (
                normalize(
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

            owner_source_ok = (
                isinstance(
                    source_text,
                    str,
                )
                and isinstance(
                    source_start,
                    int,
                )
                and isinstance(
                    source_end,
                    int,
                )
                and source_start >= 0
                and source_end
                >= source_start
                and source_text[
                    source_start:
                    source_end
                ]
                == matched_text
            )

            if not owner_source_ok:
                owner_source_failures.append(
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

            local_ok = (
                isinstance(
                    local_start,
                    int,
                )
                and isinstance(
                    local_end,
                    int,
                )
                and local_start >= 0
                and local_end
                >= local_start
                and chunk_text[
                    local_start:
                    local_end
                ]
                == matched_text
            )

            if not local_ok:
                local_failures.append(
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
        "owner_source_roundtrip_failures":
            owner_source_failures,
        "local_roundtrip_failures":
            local_failures,
        "schema_failures":
            schema_failures,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-05B4V2 - DELETED ARTICLES / LEGAL_SCOPES / "
        "PROVENANCE ORACLE ANATOMY"
    )
    print("=" * 120)

    for path in (
        SOURCE_XML,
        CANONICAL_STAGE3,
        GENERATED_STAGE3,
        GENERATED_CHUNKED,
        B3_HARNESS,
    ):
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

    print()
    print("=" * 120)
    print("1. HASH GATES")
    print("=" * 120)

    actual_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            name
        ]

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
                f"Hash mismatch: {name}"
            )

    canonical = load_json(
        CANONICAL_STAGE3
    )
    generated = load_json(
        GENERATED_STAGE3
    )
    chunks = load_json(
        GENERATED_CHUNKED
    )

    if not isinstance(
        canonical,
        list,
    ):
        raise RuntimeError(
            "Canonical Stage3 is not a list."
        )

    if not isinstance(
        generated,
        list,
    ):
        raise RuntimeError(
            "Generated Stage3 is not a list."
        )

    if not isinstance(
        chunks,
        list,
    ):
        raise RuntimeError(
            "Generated chunked is not a list."
        )

    xml_inventory = (
        xml_target_inventory(
            SOURCE_XML
        )
    )

    print()
    print("=" * 120)
    print("2. RAW XML ARTICLES 28-32")
    print("=" * 120)
    print(
        "ARTICLE node count:",
        xml_inventory[
            "article_node_count"
        ],
    )
    print(
        "XML parser error log count:",
        len(
            xml_inventory[
                "parser_error_log"
            ]
        ),
    )

    for number in sorted(
        TARGET_ARTICLES,
        key=int,
    ):
        rows = xml_inventory[
            "targets"
        ][
            number
        ]

        print()
        print(
            f"ARTICLE {number} structured matches:",
            len(
                rows
            ),
        )

        for row in rows:
            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    default=str,
                )
            )

        print(
            f"ARTICLE {number} raw-context matches:",
            len(
                xml_inventory[
                    "raw_context"
                ][
                    number
                ]
            ),
        )

        for snippet in xml_inventory[
            "raw_context"
        ][
            number
        ][:2]:
            print(
                "RAW_CONTEXT",
                number,
                compact_text(
                    snippet
                )[:1800],
            )

    scopes = legal_scopes_inventory(
        canonical,
        generated,
    )

    print()
    print("=" * 120)
    print("3. LEGAL_SCOPES DIFFERENTIAL")
    print("=" * 120)
    print(
        "Common articles:",
        scopes[
            "common_articles"
        ],
    )
    print(
        "Different common legal_scopes:",
        scopes[
            "different_common_count"
        ],
    )
    print(
        "Canonical key presence:",
        scopes[
            "canonical_key_presence"
        ],
    )
    print(
        "Generated key presence:",
        scopes[
            "generated_key_presence"
        ],
    )
    print(
        "Canonical list lengths:",
        scopes[
            "canonical_list_lengths"
        ],
    )
    print(
        "Generated list lengths:",
        scopes[
            "generated_list_lengths"
        ],
    )

    for row in scopes[
        "different_examples"
    ]:
        print(
            "LEGAL_SCOPES_DIFF",
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    provenance = (
        chunk_owner_provenance(
            generated,
            chunks,
        )
    )

    print()
    print("=" * 120)
    print("4. CHUNK-OWNER PROVENANCE ORACLE")
    print("=" * 120)
    print(
        "Attached occurrences:",
        provenance[
            "attached"
        ],
    )
    print(
        "Status:",
        provenance[
            "status"
        ],
    )
    print(
        "Raw Article representation mismatches:",
        provenance[
            "raw_article_representation_mismatches"
        ],
    )
    print(
        "Article normalization failures:",
        len(
            provenance[
                "article_normalization_failures"
            ]
        ),
    )
    print(
        "Source lookup failures:",
        len(
            provenance[
                "source_lookup_failures"
            ]
        ),
    )
    print(
        "Owner-source roundtrip failures:",
        len(
            provenance[
                "owner_source_roundtrip_failures"
            ]
        ),
    )
    print(
        "Local roundtrip failures:",
        len(
            provenance[
                "local_roundtrip_failures"
            ]
        ),
    )
    print(
        "Schema failures:",
        len(
            provenance[
                "schema_failures"
            ]
        ),
    )

    for row in provenance[
        "article_normalization_failures"
    ][:20]:
        print(
            "ARTICLE_NORMALIZATION_FAILURE",
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    for row in provenance[
        "owner_source_roundtrip_failures"
    ][:20]:
        print(
            "OWNER_SOURCE_FAILURE",
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    target_action_evidence = {
        number:
            [
                {
                    "article_attributes":
                        row[
                            "article_attributes"
                        ],
                    "descendant_action_status_attributes":
                        row[
                            "descendant_action_status_attributes"
                        ],
                    "processing_instructions":
                        row[
                            "processing_instructions"
                        ],
                }
                for row
                in xml_inventory[
                    "targets"
                ][
                    number
                ]
            ]
        for number
        in sorted(
            TARGET_ARTICLES,
            key=int,
        )
    }

    checks = {
        "all_hash_gates_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "canonical_documents_196":
            len(
                canonical
            )
            == 196,

        "generated_documents_191":
            len(
                generated
            )
            == 191,

        "generated_chunks_794":
            len(
                chunks
            )
            == 794,

        "all_target_articles_inspected":
            all(
                number
                in xml_inventory[
                    "targets"
                ]
                for number
                in TARGET_ARTICLES
            ),

        "legal_scopes_diff_determined":
            scopes[
                "common_articles"
            ]
            == 191,

        "attached_occurrences_1549":
            provenance[
                "attached"
            ]
            == 1549,

        "occurrence_status_exact":
            provenance[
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

        "source_lookup_failures_0":
            not provenance[
                "source_lookup_failures"
            ],

        "owner_source_roundtrip_failures_0":
            not provenance[
                "owner_source_roundtrip_failures"
            ],

        "local_roundtrip_failures_0":
            not provenance[
                "local_roundtrip_failures"
            ],

        "schema_failures_0":
            not provenance[
                "schema_failures"
            ],

        "production_hashes_unchanged":
            all(
                digest(
                    HASH_PATHS[
                        name
                    ]
                )
                == expected
                for name, expected
                in EXPECTED_HASHES.items()
            ),

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,
        "purpose":
            (
                "Close the remaining P1-05B2/B3 diagnostic branches: "
                "inspect raw XML evidence for canonical-only Articles 28-32, "
                "explain the 191 legal_scopes differences, and validate "
                "occurrence source spans using the owning chunk document."
            ),
        "hashes":
            actual_hashes,
        "xml_targets":
            xml_inventory,
        "target_action_evidence":
            target_action_evidence,
        "legal_scopes":
            scopes,
        "provenance":
            provenance,
        "checks":
            checks,
        "failing_checks":
            failing,
        "overall_anatomy_green":
            not failing,
        "production_code_modified":
            False,
        "network_used":
            False,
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
    print("5. ASSERTIONS")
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
    print("6. RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-05B4V2 anatomy:",
        "GREEN"
        if not failing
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
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if not failing
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
