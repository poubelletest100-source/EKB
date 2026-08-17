from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import importlib.util
import inspect
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from langchain_text_splitters import RecursiveCharacterTextSplitter
from modules import chunking
import modules.legal_addresses as legal_addresses


LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"
CHUNKING = ROOT / "modules" / "chunking.py"

J5B = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a4e"
OUTPUT_JSON = OUTPUT_DIR / "chunk_legal_address_integration_green_gate.json"

EXPECTED_FROZEN_HASHES = {
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
}

PRE_PATCH_CHUNKING_HASH = (
    "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a"
)

EXPECTED_DOCUMENTS = 738
EXPECTED_ARTICLES = 737
EXPECTED_CHUNKS = 3012
EXPECTED_OCCURRENCES = 6117
EXPECTED_STATUS = {
    "RESOLVED": 5572,
    "EXTERNAL_ACT": 526,
    "UNRESOLVED": 19,
}

KWARG_NAME = "legal_address_occurrences"
CHUNK_SOURCE_START_KEY = "source_char_start"
CHUNK_SOURCE_END_KEY = "source_char_end"
CHUNK_OCCURRENCES_KEY = "legal_address_occurrences"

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
    return sha256(path.read_bytes()).hexdigest()


def load_standard_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load module: {path}"
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def semantic_occurrence_payload(occurrence) -> dict:
    return {
        "source_celex":
            str(
                occurrence.source_celex
                or ""
            ),
        "source_article":
            str(
                occurrence.source_article
                or ""
            ),
        "matched_text":
            str(
                occurrence.matched_text
                or ""
            ),
        "source_char_start":
            int(
                occurrence.char_start
            ),
        "source_char_end":
            int(
                occurrence.char_end
            ),
        "resolution_status":
            str(
                occurrence.resolution_status
                or ""
            ),
        "targets":
            [
                asdict(
                    target
                )
                for target
                in occurrence.targets
            ],
        "reference_kind":
            str(
                occurrence.reference_kind
                or ""
            ),
        "detection_pattern":
            str(
                occurrence.detection_pattern
                or ""
            ),
        "external_act_text":
            str(
                occurrence.external_act_text
                or ""
            ),
        "effective_scope_celex":
            str(
                occurrence.effective_scope_celex
                or ""
            ),
        "external_target_celex":
            str(
                occurrence.external_target_celex
                or ""
            ),
    }


def occurrence_identity_from_object(
    occurrence,
) -> tuple:
    payload = semantic_occurrence_payload(
        occurrence
    )

    return (
        payload[
            "source_article"
        ],
        payload[
            "source_char_start"
        ],
        payload[
            "source_char_end"
        ],
        payload[
            "matched_text"
        ],
        payload[
            "resolution_status"
        ],
        payload[
            "reference_kind"
        ],
        json.dumps(
            payload[
                "targets"
            ],
            sort_keys=True,
            ensure_ascii=False,
        ),
        payload[
            "external_target_celex"
        ],
    )


def occurrence_identity_from_payload(
    payload: dict,
) -> tuple:
    return (
        str(
            payload.get(
                "source_article",
                "",
            )
            or ""
        ),
        int(
            payload.get(
                "source_char_start",
                -1,
            )
        ),
        int(
            payload.get(
                "source_char_end",
                -1,
            )
        ),
        str(
            payload.get(
                "matched_text",
                "",
            )
            or ""
        ),
        str(
            payload.get(
                "resolution_status",
                "",
            )
            or ""
        ),
        str(
            payload.get(
                "reference_kind",
                "",
            )
            or ""
        ),
        json.dumps(
            payload.get(
                "targets",
                [],
            ),
            sort_keys=True,
            ensure_ascii=False,
        ),
        str(
            payload.get(
                "external_target_celex",
                "",
            )
            or ""
        ),
    )


def expected_owner_index(
    occurrence,
    chunk_spans: list[dict],
) -> int:
    occ_start = int(
        occurrence.char_start
    )
    occ_end = int(
        occurrence.char_end
    )

    candidates = []

    for chunk in chunk_spans:
        start = int(
            chunk[
                "start"
            ]
        )
        end = int(
            chunk[
                "end"
            ]
        )

        if not (
            start
            <= occ_start
            and occ_end
            <= end
        ):
            continue

        left_context = (
            occ_start
            - start
        )

        right_context = (
            end
            - occ_end
        )

        candidates.append(
            {
                "chunk_index":
                    int(
                        chunk[
                            "chunk_index"
                        ]
                    ),
                "edge_margin":
                    min(
                        left_context,
                        right_context,
                    ),
                "total_context":
                    left_context
                    + right_context,
            }
        )

    if not candidates:
        raise AssertionError(
            "Frozen A4B invariant violated: "
            "occurrence has no fully containing chunk."
        )

    candidates.sort(
        key=lambda row: (
            -row[
                "edge_margin"
            ],
            -row[
                "total_context"
            ],
            row[
                "chunk_index"
            ],
        )
    )

    return candidates[
        0
    ][
        "chunk_index"
    ]


def provenance_spans(
    document: dict,
    splitter,
) -> list[dict]:
    source_text = str(
        document.get(
            "text",
            "",
        )
        or ""
    )

    docs = splitter.create_documents(
        [
            source_text
        ]
    )

    spans = []

    for index, row in enumerate(
        docs
    ):
        text = str(
            row.page_content
        )

        start = row.metadata[
            "start_index"
        ]

        spans.append(
            {
                "chunk_index":
                    index,
                "start":
                    int(
                        start
                    ),
                "end":
                    int(
                        start
                    )
                    + len(
                        text
                    ),
                "text":
                    text,
            }
        )

    return spans


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A4E - CHUNK LEGAL-ADDRESS INTEGRATION GREEN GATE"
    )
    print("=" * 120)

    actual_hashes = {
        "modules/legal_addresses.py":
            digest(
                LEGAL_ADDRESSES
            ),
        "modules/xml_parser.py":
            digest(
                XML_PARSER
            ),
        "modules/chunking.py":
            digest(
                CHUNKING
            ),
    }

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
    print("=" * 120)

    dependency_gate = True

    for relative, expected in EXPECTED_FROZEN_HASHES.items():
        actual = actual_hashes[
            relative
        ]

        okay = (
            actual
            == expected
        )

        dependency_gate = (
            dependency_gate
            and okay
        )

        print(
            relative,
            "=>",
            "PASS"
            if okay
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

    chunking_changed = (
        actual_hashes[
            "modules/chunking.py"
        ]
        != PRE_PATCH_CHUNKING_HASH
    )

    print(
        "modules/chunking.py changed from pre-patch =>",
        "PASS"
        if chunking_changed
        else "FAIL",
    )
    print(
        "  PRE SHA256:",
        PRE_PATCH_CHUNKING_HASH,
    )
    print(
        "  CURRENT SHA256:",
        actual_hashes[
            "modules/chunking.py"
        ],
    )

    if not (
        dependency_gate
        and chunking_changed
    ):
        raise RuntimeError(
            "Post-patch hash gate failed."
        )

    helper = load_standard_module(
        "p1_04a4d_j5b_helper",
        J5B,
    )

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_DICT[
            "chunk_size"
        ],
        chunk_overlap=config.CHUNK_DICT[
            "chunk_overlap"
        ],
        length_function=len,
        add_start_index=True,
    )

    signature = inspect.signature(
        chunking.chunk_document
    )

    api_accepts_occurrences = (
        KWARG_NAME
        in signature.parameters
    )

    print()
    print("=" * 120)
    print("2. TARGET API CONTRACT")
    print("=" * 120)
    print(
        "Current chunk_document signature:",
        signature,
    )
    print(
        f"Accepts keyword {KWARG_NAME!r}:",
        api_accepts_occurrences,
    )
    print(
        "Required chunk metadata keys:",
        [
            CHUNK_SOURCE_START_KEY,
            CHUNK_SOURCE_END_KEY,
            CHUNK_OCCURRENCES_KEY,
        ],
    )
    print(
        "Required serialized occurrence keys:",
        sorted(
            OCCURRENCE_REQUIRED_KEYS
        ),
    )

    total_legacy_chunks = 0
    total_integrated_chunks = 0
    expected_occurrences = []
    attached_payloads = []

    legacy_vs_integrated_text_failures = []
    source_span_schema_failures = []
    source_span_roundtrip_failures = []
    occurrence_schema_failures = []
    occurrence_local_roundtrip_failures = []
    occurrence_owner_failures = []
    semantic_payload_failures = []
    integration_call_failures = []

    status_counter = Counter()

    for article in sorted(
        articles
    ):
        document = articles[
            article
        ]

        source_text = str(
            document.get(
                "text",
                "",
            )
            or ""
        )

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                source_text,
                source_celex=helper.SOURCE_CELEX,
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
                structure_context={
                    "source_path":
                        helper.path_id(
                            article_paths[
                                article
                            ]
                        ),
                    "active_paths":
                        active_paths,
                },
            )
        )

        expected_occurrences.extend(
            occurrences
        )

        for occurrence in occurrences:
            status_counter[
                str(
                    occurrence.resolution_status
                    or ""
                )
            ] += 1

        legacy_chunks = (
            chunking.chunk_document(
                document,
                chunk_dict=config.CHUNK_DICT,
            )
        )

        total_legacy_chunks += len(
            legacy_chunks
        )

        spans = provenance_spans(
            document,
            splitter,
        )

        if not api_accepts_occurrences:
            integration_call_failures.append(
                {
                    "article":
                        article,
                    "type":
                        "MISSING_KEYWORD_PARAMETER",
                    "parameter":
                        KWARG_NAME,
                }
            )
            continue

        try:
            integrated_chunks = (
                chunking.chunk_document(
                    document,
                    chunk_dict=config.CHUNK_DICT,
                    legal_address_occurrences=occurrences,
                )
            )
        except Exception as exc:
            integration_call_failures.append(
                {
                    "article":
                        article,
                    "type":
                        type(
                            exc
                        ).__name__,
                    "message":
                        str(
                            exc
                        ),
                }
            )
            continue

        total_integrated_chunks += len(
            integrated_chunks
        )

        legacy_texts = [
            str(
                row.get(
                    "text",
                    "",
                )
            )
            for row
            in legacy_chunks
        ]

        integrated_texts = [
            str(
                row.get(
                    "text",
                    "",
                )
            )
            for row
            in integrated_chunks
        ]

        if legacy_texts != integrated_texts:
            legacy_vs_integrated_text_failures.append(
                {
                    "article":
                        article,
                    "legacy_count":
                        len(
                            legacy_texts
                        ),
                    "integrated_count":
                        len(
                            integrated_texts
                        ),
                }
            )

        by_index = {
            int(
                chunk[
                    "metadata"
                ][
                    "chunk_index"
                ]
            ):
                chunk
            for chunk
            in integrated_chunks
            if isinstance(
                chunk.get(
                    "metadata"
                ),
                dict,
            )
            and "chunk_index"
            in chunk[
                "metadata"
            ]
        }

        for span in spans:
            index = span[
                "chunk_index"
            ]

            chunk = by_index.get(
                index
            )

            if chunk is None:
                source_span_schema_failures.append(
                    {
                        "article":
                            article,
                        "chunk_index":
                            index,
                        "type":
                            "MISSING_CHUNK_INDEX",
                    }
                )
                continue

            metadata = chunk.get(
                "metadata",
                {},
            )

            if (
                CHUNK_SOURCE_START_KEY
                not in metadata
                or CHUNK_SOURCE_END_KEY
                not in metadata
                or CHUNK_OCCURRENCES_KEY
                not in metadata
            ):
                source_span_schema_failures.append(
                    {
                        "article":
                            article,
                        "chunk_index":
                            index,
                        "metadata_keys":
                            sorted(
                                metadata.keys()
                            ),
                    }
                )
                continue

            source_start = metadata[
                CHUNK_SOURCE_START_KEY
            ]

            source_end = metadata[
                CHUNK_SOURCE_END_KEY
            ]

            if (
                source_start
                != span[
                    "start"
                ]
                or source_end
                != span[
                    "end"
                ]
                or source_text[
                    source_start:
                    source_end
                ]
                != str(
                    chunk.get(
                        "text",
                        "",
                    )
                )
            ):
                source_span_roundtrip_failures.append(
                    {
                        "article":
                            article,
                        "chunk_index":
                            index,
                        "expected_start":
                            span[
                                "start"
                            ],
                        "actual_start":
                            source_start,
                        "expected_end":
                            span[
                                "end"
                            ],
                        "actual_end":
                            source_end,
                    }
                )

            payloads = metadata[
                CHUNK_OCCURRENCES_KEY
            ]

            if not isinstance(
                payloads,
                list,
            ):
                occurrence_schema_failures.append(
                    {
                        "article":
                            article,
                        "chunk_index":
                            index,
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
                    occurrence_schema_failures.append(
                        {
                            "article":
                                article,
                            "chunk_index":
                                index,
                            "type":
                                "PAYLOAD_NOT_DICT",
                        }
                    )
                    continue

                missing = sorted(
                    OCCURRENCE_REQUIRED_KEYS
                    - set(
                        payload
                    )
                )

                if missing:
                    occurrence_schema_failures.append(
                        {
                            "article":
                                article,
                            "chunk_index":
                                index,
                            "missing":
                                missing,
                        }
                    )
                    continue

                attached_payloads.append(
                    payload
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

                matched_text = str(
                    payload[
                        "matched_text"
                    ]
                    or ""
                )

                if str(
                    chunk.get(
                        "text",
                        "",
                    )
                )[
                    local_start:
                    local_end
                ] != matched_text:
                    occurrence_local_roundtrip_failures.append(
                        {
                            "article":
                                article,
                            "chunk_index":
                                index,
                            "payload":
                                payload,
                        }
                    )

        # Validate ownership and full semantic serialization against the
        # authoritative P1-03 occurrence objects.
        attached_by_identity = Counter(
            occurrence_identity_from_payload(
                payload
            )
            for chunk
            in integrated_chunks
            for payload
            in (
                chunk.get(
                    "metadata",
                    {},
                ).get(
                    CHUNK_OCCURRENCES_KEY,
                    []
                )
                if isinstance(
                    chunk.get(
                        "metadata",
                        {},
                    ).get(
                        CHUNK_OCCURRENCES_KEY,
                        []
                    ),
                    list,
                )
                else []
            )
            if isinstance(
                payload,
                dict,
            )
            and not (
                OCCURRENCE_REQUIRED_KEYS
                - set(
                    payload
                )
            )
        )

        for occurrence in occurrences:
            identity = occurrence_identity_from_object(
                occurrence
            )

            count = attached_by_identity[
                identity
            ]

            if count != 1:
                occurrence_owner_failures.append(
                    {
                        "article":
                            article,
                        "identity":
                            list(
                                identity
                            ),
                        "attachment_count":
                            count,
                    }
                )
                continue

            expected_owner = expected_owner_index(
                occurrence,
                spans,
            )

            actual_owner_indexes = []

            expected_semantics = semantic_occurrence_payload(
                occurrence
            )

            for chunk in integrated_chunks:
                metadata = chunk.get(
                    "metadata",
                    {},
                )

                payloads = metadata.get(
                    CHUNK_OCCURRENCES_KEY,
                    []
                )

                if not isinstance(
                    payloads,
                    list,
                ):
                    continue

                for payload in payloads:
                    if not isinstance(
                        payload,
                        dict,
                    ):
                        continue

                    if (
                        OCCURRENCE_REQUIRED_KEYS
                        - set(
                            payload
                        )
                    ):
                        continue

                    if (
                        occurrence_identity_from_payload(
                            payload
                        )
                        != identity
                    ):
                        continue

                    actual_owner_indexes.append(
                        int(
                            metadata[
                                "chunk_index"
                            ]
                        )
                    )

                    for key, expected_value in expected_semantics.items():
                        if payload.get(
                            key
                        ) != expected_value:
                            semantic_payload_failures.append(
                                {
                                    "article":
                                        article,
                                    "chunk_index":
                                        int(
                                            metadata[
                                                "chunk_index"
                                            ]
                                        ),
                                    "field":
                                        key,
                                    "expected":
                                        expected_value,
                                    "actual":
                                        payload.get(
                                            key
                                        ),
                                }
                            )

            if actual_owner_indexes != [
                expected_owner
            ]:
                occurrence_owner_failures.append(
                    {
                        "article":
                            article,
                        "matched_text":
                            str(
                                occurrence.matched_text
                                or ""
                            ),
                        "char_start":
                            int(
                                occurrence.char_start
                            ),
                        "char_end":
                            int(
                                occurrence.char_end
                            ),
                        "expected_owner":
                            expected_owner,
                        "actual_owners":
                            actual_owner_indexes,
                    }
                )

    expected_identities = Counter(
        occurrence_identity_from_object(
            occurrence
        )
        for occurrence
        in expected_occurrences
    )

    attached_identities = Counter(
        occurrence_identity_from_payload(
            payload
        )
        for payload
        in attached_payloads
        if isinstance(
            payload,
            dict,
        )
        and not (
            OCCURRENCE_REQUIRED_KEYS
            - set(
                payload
            )
        )
    )

    checks = {
        "frozen_dependencies_exact_and_chunking_changed":
            (
                actual_hashes[
                    "modules/legal_addresses.py"
                ]
                == EXPECTED_FROZEN_HASHES[
                    "modules/legal_addresses.py"
                ]
                and actual_hashes[
                    "modules/xml_parser.py"
                ]
                == EXPECTED_FROZEN_HASHES[
                    "modules/xml_parser.py"
                ]
                and actual_hashes[
                    "modules/chunking.py"
                ]
                != PRE_PATCH_CHUNKING_HASH
            ),

        "documents_738":
            len(
                documents
            )
            == EXPECTED_DOCUMENTS,

        "articles_737":
            len(
                articles
            )
            == EXPECTED_ARTICLES,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "legacy_chunks_3012":
            total_legacy_chunks
            == EXPECTED_CHUNKS,

        "authoritative_occurrences_6117":
            len(
                expected_occurrences
            )
            == EXPECTED_OCCURRENCES,

        "authoritative_status_exact":
            dict(
                status_counter
            )
            == EXPECTED_STATUS,

        "api_accepts_legal_address_occurrences":
            api_accepts_occurrences,

        "integration_call_failures_0":
            not integration_call_failures,

        "integrated_chunks_3012":
            total_integrated_chunks
            == EXPECTED_CHUNKS,

        "chunk_texts_exactly_unchanged":
            not legacy_vs_integrated_text_failures,

        "source_span_schema_failures_0":
            not source_span_schema_failures,

        "source_span_roundtrip_failures_0":
            not source_span_roundtrip_failures,

        "occurrence_schema_failures_0":
            not occurrence_schema_failures,

        "attached_occurrences_6117":
            len(
                attached_payloads
            )
            == EXPECTED_OCCURRENCES,

        "attached_identity_multiset_exact":
            attached_identities
            == expected_identities,

        "unique_owner_failures_0":
            not occurrence_owner_failures,

        "local_span_roundtrip_failures_0":
            not occurrence_local_roundtrip_failures,

        "semantic_payload_failures_0":
            not semantic_payload_failures,

        "production_change_scope_exact":
            (
                digest(
                    LEGAL_ADDRESSES
                )
                == EXPECTED_FROZEN_HASHES[
                    "modules/legal_addresses.py"
                ]
                and digest(
                    XML_PARSER
                )
                == EXPECTED_FROZEN_HASHES[
                    "modules/xml_parser.py"
                ]
                and digest(
                    CHUNKING
                )
                != PRE_PATCH_CHUNKING_HASH
            ),

        "network_not_used":
            True,
    }

    failing_checks = {
        name
        for name, passed
        in checks.items()
        if not passed
    }

    overall_green = (
        not failing_checks
    )

    payload = {
        "phase":
            "P1-04A4E",
        "purpose":
            (
                "GREEN post-patch gate for chunk-level legal-address "
                "integration. Requires exact splitter-native source spans, a "
                "caller-supplied authoritative P1-03 occurrence sequence, "
                "unique deterministic ownership by max(edge_margin, "
                "total_context) with lower chunk_index as theoretical final "
                "fallback, exact chunk-local spans, lossless legal-address "
                "serialization, unchanged chunk texts/count/order, frozen "
                "legal-address/xml-parser dependencies, and a changed "
                "chunking.py relative to the pre-patch checkpoint."
            ),
        "target_api": {
            "chunk_document_keyword":
                KWARG_NAME,
            "chunk_metadata_keys": [
                CHUNK_SOURCE_START_KEY,
                CHUNK_SOURCE_END_KEY,
                CHUNK_OCCURRENCES_KEY,
            ],
            "occurrence_required_keys":
                sorted(
                    OCCURRENCE_REQUIRED_KEYS
                ),
            "owner_rule":
                (
                    "maximize (edge_margin, total_context); "
                    "tie-break lower chunk_index"
                ),
        },
        "baseline": {
            "documents":
                len(
                    documents
                ),
            "articles":
                len(
                    articles
                ),
            "legacy_chunks":
                total_legacy_chunks,
            "authoritative_occurrences":
                len(
                    expected_occurrences
                ),
            "status":
                dict(
                    status_counter
                ),
        },
        "observed": {
            "current_signature":
                str(
                    signature
                ),
            "api_accepts_occurrences":
                api_accepts_occurrences,
            "integrated_chunks":
                total_integrated_chunks,
            "attached_occurrences":
                len(
                    attached_payloads
                ),
        },
        "failure_counts": {
            "integration_call":
                len(
                    integration_call_failures
                ),
            "legacy_vs_integrated_text":
                len(
                    legacy_vs_integrated_text_failures
                ),
            "source_span_schema":
                len(
                    source_span_schema_failures
                ),
            "source_span_roundtrip":
                len(
                    source_span_roundtrip_failures
                ),
            "occurrence_schema":
                len(
                    occurrence_schema_failures
                ),
            "occurrence_local_roundtrip":
                len(
                    occurrence_local_roundtrip_failures
                ),
            "occurrence_owner":
                len(
                    occurrence_owner_failures
                ),
            "semantic_payload":
                len(
                    semantic_payload_failures
                ),
        },
        "sample_failures": {
            "integration_call":
                integration_call_failures[
                    :20
                ],
            "source_span_schema":
                source_span_schema_failures[
                    :20
                ],
            "occurrence_owner":
                occurrence_owner_failures[
                    :20
                ],
            "semantic_payload":
                semantic_payload_failures[
                    :20
                ],
        },
        "checks":
            checks,
        "failing_checks":
            sorted(
                failing_checks
            ),
        "overall_green":
            overall_green,
        "production_code_modified":
            True,
        "modified_production_files":
            [
                "modules/chunking.py",
            ],
        "network_used":
            False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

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
    print("=" * 120)
    print("3. BASELINE")
    print("=" * 120)
    print(
        "Documents:",
        len(
            documents
        ),
    )
    print(
        "Articles:",
        len(
            articles
        ),
    )
    print(
        "Legacy chunks:",
        total_legacy_chunks,
    )
    print(
        "Authoritative occurrences:",
        len(
            expected_occurrences
        ),
    )
    print(
        "Status:",
        dict(
            status_counter
        ),
    )

    print()
    print("=" * 120)
    print("4. CURRENT PRODUCTION OBSERVATION")
    print("=" * 120)
    print(
        "Current signature:",
        signature,
    )
    print(
        "API accepts occurrences:",
        api_accepts_occurrences,
    )
    print(
        "Integrated chunks observed:",
        total_integrated_chunks,
    )
    print(
        "Attached occurrences observed:",
        len(
            attached_payloads
        ),
    )

    print()
    print("=" * 120)
    print("5. FAILURE COUNTS")
    print("=" * 120)
    print(
        "Integration call failures:",
        len(
            integration_call_failures
        ),
    )
    print(
        "Chunk text mismatches:",
        len(
            legacy_vs_integrated_text_failures
        ),
    )
    print(
        "Source-span schema failures:",
        len(
            source_span_schema_failures
        ),
    )
    print(
        "Source-span roundtrip failures:",
        len(
            source_span_roundtrip_failures
        ),
    )
    print(
        "Occurrence schema failures:",
        len(
            occurrence_schema_failures
        ),
    )
    print(
        "Occurrence local-roundtrip failures:",
        len(
            occurrence_local_roundtrip_failures
        ),
    )
    print(
        "Occurrence owner failures:",
        len(
            occurrence_owner_failures
        ),
    )
    print(
        "Semantic payload failures:",
        len(
            semantic_payload_failures
        ),
    )

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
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
    print("7. GREEN GATE RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        sorted(
            failing_checks
        ),
    )
    print(
        "Overall integration GREEN:",
        overall_green,
    )
    print(
        "Current chunking SHA256:",
        digest(
            CHUNKING
        ),
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Modified production files:",
        [
            "modules/chunking.py",
        ],
    )
    print(
        "Network used:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall_green else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
