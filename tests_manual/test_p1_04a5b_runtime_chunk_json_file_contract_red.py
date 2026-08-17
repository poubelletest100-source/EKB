from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking
import modules.legal_addresses as legal_addresses


CHUNKING = ROOT / "modules" / "chunking.py"
LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"

J5B = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

A4E_GATE = (
    ROOT
    / "tests_manual"
    / "test_p1_04a4e_chunk_legal_address_integration_green_gate.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a5b"
OUTPUT_JSON = OUTPUT_DIR / "runtime_chunk_json_file_contract_red.json"
ACTUAL_CHUNKED_JSON = OUTPUT_DIR / "runtime_actual_chunked.json"

EXPECTED_HASHES = {
    "modules/chunking.py":
        "c5a6abcbe5cded117802160defa67a016d9407f8b6ecd63240793222d0d2ff5b",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "tests_manual/test_p1_04a4e_chunk_legal_address_integration_green_gate.py":
        "718ca34471c10ac4281037fbece544e997ebe9395ed7c432a95c7832a7c1973d",
}

EXPECTED_DOCUMENTS = 738
EXPECTED_ARTICLES = 737
EXPECTED_CHUNKS = 3012
EXPECTED_OCCURRENCES = 6117
EXPECTED_STATUS = {
    "RESOLVED": 5572,
    "EXTERNAL_ACT": 526,
    "UNRESOLVED": 19,
}

CHUNK_OCCURRENCES_KEY = "legal_address_occurrences"

REQUIRED_OCCURRENCE_KEYS = {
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


def load_module(
    name: str,
    path: Path,
):
    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load helper module: {path}"
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[
        name
    ] = module
    spec.loader.exec_module(
        module
    )

    return module


def semantic_occurrence_payload(
    occurrence,
) -> dict:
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


def expected_identity(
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


def actual_identity(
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


def document_signature(
    doc: dict,
) -> tuple:
    metadata = doc.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        metadata = {}

    article = ""

    for key in (
        "Article_number",
        "article_number",
        "Article",
        "article",
    ):
        value = metadata.get(
            key
        )

        if value is not None and str(
            value
        ).strip():
            article = str(
                value
            ).strip()
            break

    return (
        article,
        str(
            doc.get(
                "text",
                "",
            )
            or ""
        ),
    )


def discover_stage3_source(
    expected_documents: list[dict],
) -> tuple[Path, list[dict], list[dict]]:
    data_path = (
        __import__(
            "config"
        ).DATA_PATH
        / __import__(
            "config"
        ).INPUTS_FOLDER
    )

    expected_signatures = Counter(
        document_signature(
            doc
        )
        for doc
        in expected_documents
    )

    candidates = []
    parse_failures = []

    if not data_path.exists():
        return (
            Path(),
            candidates,
            [
                {
                    "type":
                        "DATA_PATH_MISSING",
                    "path":
                        str(
                            data_path
                        ),
                }
            ],
        )

    for json_path in sorted(
        data_path.glob(
            "*/json/*.json"
        )
    ):
        if json_path.name.endswith(
            "_chunked.json"
        ):
            continue

        try:
            payload = json.loads(
                json_path.read_text(
                    encoding="utf-8"
                )
            )
        except Exception as exc:
            parse_failures.append(
                {
                    "path":
                        str(
                            json_path
                        ),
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

        if not isinstance(
            payload,
            list,
        ):
            continue

        if len(
            payload
        ) != len(
            expected_documents
        ):
            continue

        signatures = Counter(
            document_signature(
                doc
            )
            for doc
            in payload
            if isinstance(
                doc,
                dict,
            )
        )

        if signatures == expected_signatures:
            candidates.append(
                {
                    "path":
                        json_path,
                    "documents":
                        payload,
                }
            )

    if len(
        candidates
    ) != 1:
        return (
            Path(),
            [
                {
                    "path":
                        str(
                            row[
                                "path"
                            ]
                        ),
                    "documents":
                        len(
                            row[
                                "documents"
                            ]
                        ),
                }
                for row
                in candidates
            ],
            parse_failures,
        )

    return (
        candidates[
            0
        ][
            "path"
        ],
        candidates,
        parse_failures,
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A5B - RUNTIME chunk_json_file LEGAL-ADDRESS CONTRACT - RED"
    )
    print("=" * 120)

    required = (
        CHUNKING,
        LEGAL_ADDRESSES,
        XML_PARSER,
        J5B,
        A4E_GATE,
    )

    for path in required:
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

    actual_hashes = {
        "modules/chunking.py":
            digest(
                CHUNKING
            ),
        "modules/legal_addresses.py":
            digest(
                LEGAL_ADDRESSES
            ),
        "modules/xml_parser.py":
            digest(
                XML_PARSER
            ),
        "tests_manual/test_p1_04a4e_chunk_legal_address_integration_green_gate.py":
            digest(
                A4E_GATE
            ),
    }

    print()
    print("=" * 120)
    print("1. FROZEN GREEN BASELINE")
    print("=" * 120)

    for relative, expected in EXPECTED_HASHES.items():
        actual = actual_hashes[
            relative
        ]

        okay = (
            actual
            == expected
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

        if not okay:
            raise RuntimeError(
                f"Frozen hash mismatch: {relative}"
            )

    helper = load_module(
        "p1_04a5b_j5b_helper",
        J5B,
    )

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    expected_occurrences = []
    expected_status = Counter()

    for article in sorted(
        articles
    ):
        document = articles[
            article
        ]

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                str(
                    document.get(
                        "text",
                        "",
                    )
                    or ""
                ),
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
            expected_status[
                str(
                    occurrence.resolution_status
                    or ""
                )
            ] += 1

    (
        source_json,
        source_candidates,
        source_parse_failures,
    ) = discover_stage3_source(
        documents
    )

    source_discovered = (
        source_json.is_file()
    )

    print()
    print("=" * 120)
    print("2. AUTHORITATIVE EXPECTATION")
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
        "Active paths:",
        len(
            active_paths
        ),
    )
    print(
        "Hierarchy parse failures:",
        len(
            hierarchy_parse_failures
        ),
    )
    print(
        "Expected occurrences:",
        len(
            expected_occurrences
        ),
    )
    print(
        "Expected status:",
        dict(
            expected_status
        ),
    )

    print()
    print("=" * 120)
    print("3. RUNTIME SOURCE DISCOVERY")
    print("=" * 120)
    print(
        "Source discovered:",
        source_discovered,
    )
    print(
        "Source JSON:",
        source_json
        if source_discovered
        else "<NOT UNIQUE>",
    )
    print(
        "Candidate count:",
        len(
            source_candidates
        ),
    )
    print(
        "Discovery parse failures:",
        len(
            source_parse_failures
        ),
    )

    runtime_chunks = []
    runtime_call_failure = None

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if ACTUAL_CHUNKED_JSON.exists():
        ACTUAL_CHUNKED_JSON.unlink()

    if source_discovered:
        try:
            runtime_chunks = (
                chunking.chunk_json_file(
                    source_json,
                    output_path=ACTUAL_CHUNKED_JSON,
                )
            )
        except Exception as exc:
            runtime_call_failure = {
                "type":
                    type(
                        exc
                    ).__name__,
                "message":
                    str(
                        exc
                    ),
            }

    attached_payloads = []
    runtime_status = Counter()
    schema_failures = []
    local_roundtrip_failures = []
    source_roundtrip_failures = []

    for chunk in runtime_chunks:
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
                    "type":
                        "METADATA_NOT_DICT",
                }
            )
            continue

        payloads = metadata.get(
            CHUNK_OCCURRENCES_KEY,
            None,
        )

        if not isinstance(
            payloads,
            list,
        ):
            schema_failures.append(
                {
                    "type":
                        "LEGAL_ADDRESS_OCCURRENCES_NOT_LIST",
                    "chunk_index":
                        metadata.get(
                            "chunk_index"
                        ),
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
                        "type":
                            "OCCURRENCE_NOT_DICT",
                        "chunk_index":
                            metadata.get(
                                "chunk_index"
                            ),
                    }
                )
                continue

            missing = sorted(
                REQUIRED_OCCURRENCE_KEYS
                - set(
                    payload
                )
            )

            if missing:
                schema_failures.append(
                    {
                        "type":
                            "MISSING_OCCURRENCE_KEYS",
                        "chunk_index":
                            metadata.get(
                                "chunk_index"
                            ),
                        "missing":
                            missing,
                    }
                )
                continue

            attached_payloads.append(
                payload
            )

            runtime_status[
                str(
                    payload.get(
                        "resolution_status",
                        "",
                    )
                    or ""
                )
            ] += 1

            chunk_text = str(
                chunk.get(
                    "text",
                    "",
                )
                or ""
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

            if chunk_text[
                local_start:
                local_end
            ] != matched_text:
                local_roundtrip_failures.append(
                    {
                        "chunk_index":
                            metadata.get(
                                "chunk_index"
                            ),
                        "local_start":
                            local_start,
                        "local_end":
                            local_end,
                        "matched_text":
                            matched_text,
                    }
                )

    source_docs = []

    if source_discovered:
        source_docs = json.loads(
            source_json.read_text(
                encoding="utf-8"
            )
        )

    source_by_article = {}

    for doc in source_docs:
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

        article = ""

        for key in (
            "Article_number",
            "article_number",
            "Article",
            "article",
        ):
            value = metadata.get(
                key
            )

            if value is not None and str(
                value
            ).strip():
                article = str(
                    value
                ).strip()
                break

        if article:
            source_by_article[
                article
            ] = str(
                doc.get(
                    "text",
                    "",
                )
                or ""
            )

    for payload in attached_payloads:
        article = str(
            payload[
                "source_article"
            ]
            or ""
        )

        source_text = source_by_article.get(
            article,
            "",
        )

        start = int(
            payload[
                "source_char_start"
            ]
        )

        end = int(
            payload[
                "source_char_end"
            ]
        )

        matched_text = str(
            payload[
                "matched_text"
            ]
            or ""
        )

        if source_text[
            start:
            end
        ] != matched_text:
            source_roundtrip_failures.append(
                {
                    "article":
                        article,
                    "source_start":
                        start,
                    "source_end":
                        end,
                    "matched_text":
                        matched_text,
                }
            )

    expected_multiset = Counter(
        expected_identity(
            occurrence
        )
        for occurrence
        in expected_occurrences
    )

    actual_multiset = Counter(
        actual_identity(
            payload
        )
        for payload
        in attached_payloads
    )

    duplicate_assignments = sum(
        count - 1
        for count
        in actual_multiset.values()
        if count > 1
    )

    missing_identity_count = sum(
        (
            expected_multiset
            - actual_multiset
        ).values()
    )

    unexpected_identity_count = sum(
        (
            actual_multiset
            - expected_multiset
        ).values()
    )

    print()
    print("=" * 120)
    print("4. ACTUAL RUNTIME RESULT")
    print("=" * 120)
    print(
        "Runtime call failure:",
        runtime_call_failure,
    )
    print(
        "Runtime chunks:",
        len(
            runtime_chunks
        ),
    )
    print(
        "Attached occurrences:",
        len(
            attached_payloads
        ),
    )
    print(
        "Runtime status:",
        dict(
            runtime_status
        ),
    )
    print(
        "Duplicate assignments:",
        duplicate_assignments,
    )
    print(
        "Missing authoritative identities:",
        missing_identity_count,
    )
    print(
        "Unexpected runtime identities:",
        unexpected_identity_count,
    )

    print()
    print("=" * 120)
    print("5. FAILURE COUNTS")
    print("=" * 120)
    print(
        "Runtime call failures:",
        0
        if runtime_call_failure
        is None
        else 1,
    )
    print(
        "Occurrence schema failures:",
        len(
            schema_failures
        ),
    )
    print(
        "Source roundtrip failures:",
        len(
            source_roundtrip_failures
        ),
    )
    print(
        "Local roundtrip failures:",
        len(
            local_roundtrip_failures
        ),
    )

    checks = {
        "frozen_green_hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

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

        "source_json_discovered_exactly_once":
            source_discovered
            and len(
                source_candidates
            )
            == 1,

        "source_discovery_parse_failures_0":
            not source_parse_failures,

        "authoritative_occurrences_6117":
            len(
                expected_occurrences
            )
            == EXPECTED_OCCURRENCES,

        "authoritative_status_exact":
            dict(
                expected_status
            )
            == EXPECTED_STATUS,

        "runtime_call_failure_0":
            runtime_call_failure
            is None,

        "runtime_chunks_3012":
            len(
                runtime_chunks
            )
            == EXPECTED_CHUNKS,

        "runtime_occurrence_schema_failures_0":
            not schema_failures,

        "runtime_attached_occurrences_6117":
            len(
                attached_payloads
            )
            == EXPECTED_OCCURRENCES,

        "runtime_status_exact":
            dict(
                runtime_status
            )
            == EXPECTED_STATUS,

        "runtime_identity_multiset_exact":
            actual_multiset
            == expected_multiset,

        "runtime_duplicate_assignments_0":
            duplicate_assignments
            == 0,

        "runtime_missing_authoritative_identities_0":
            missing_identity_count
            == 0,

        "runtime_unexpected_identities_0":
            unexpected_identity_count
            == 0,

        "runtime_source_roundtrip_failures_0":
            not source_roundtrip_failures,

        "runtime_local_roundtrip_failures_0":
            not local_roundtrip_failures,

        "production_code_unmodified":
            (
                digest(
                    CHUNKING
                )
                == EXPECTED_HASHES[
                    "modules/chunking.py"
                ]
                and digest(
                    LEGAL_ADDRESSES
                )
                == EXPECTED_HASHES[
                    "modules/legal_addresses.py"
                ]
                and digest(
                    XML_PARSER
                )
                == EXPECTED_HASHES[
                    "modules/xml_parser.py"
                ]
            ),

        "network_not_used":
            True,
    }

    expected_red_checks = {
        "runtime_attached_occurrences_6117",
        "runtime_status_exact",
        "runtime_identity_multiset_exact",
        "runtime_missing_authoritative_identities_0",
    }

    failing_checks = {
        name
        for name, passed
        in checks.items()
        if not passed
    }

    contract_is_red = bool(
        failing_checks
        & expected_red_checks
    )

    payload = {
        "phase":
            "P1-04A5B",
        "purpose":
            (
                "Functional RED contract at the production chunk_json_file "
                "boundary. The real runtime Stage3 JSON is chunked to a test "
                "output path and compared against the authoritative contextual "
                "P1-03 legal-address extraction. The contract does not prescribe "
                "how runtime context is constructed; it requires only exact "
                "3012-chunk preservation and exact 6117-occurrence projection."
            ),
        "hashes":
            actual_hashes,
        "source": {
            "json_path":
                str(
                    source_json
                )
                if source_discovered
                else "",
            "candidate_count":
                len(
                    source_candidates
                ),
            "parse_failures":
                source_parse_failures,
        },
        "authoritative": {
            "documents":
                len(
                    documents
                ),
            "articles":
                len(
                    articles
                ),
            "active_paths":
                len(
                    active_paths
                ),
            "occurrences":
                len(
                    expected_occurrences
                ),
            "status":
                dict(
                    expected_status
                ),
        },
        "runtime": {
            "chunks":
                len(
                    runtime_chunks
                ),
            "attached_occurrences":
                len(
                    attached_payloads
                ),
            "status":
                dict(
                    runtime_status
                ),
            "duplicate_assignments":
                duplicate_assignments,
            "missing_authoritative_identities":
                missing_identity_count,
            "unexpected_runtime_identities":
                unexpected_identity_count,
            "output_path":
                str(
                    ACTUAL_CHUNKED_JSON
                ),
        },
        "failure_counts": {
            "runtime_call":
                0
                if runtime_call_failure
                is None
                else 1,
            "schema":
                len(
                    schema_failures
                ),
            "source_roundtrip":
                len(
                    source_roundtrip_failures
                ),
            "local_roundtrip":
                len(
                    local_roundtrip_failures
                ),
        },
        "checks":
            checks,
        "failing_checks":
            sorted(
                failing_checks
            ),
        "expected_red_checks":
            sorted(
                expected_red_checks
            ),
        "contract_is_red":
            contract_is_red,
        "production_code_modified":
            False,
        "network_used":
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
    print("7. RED CONTRACT RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        sorted(
            failing_checks
        ),
    )
    print(
        "Expected RED intersection:",
        sorted(
            failing_checks
            & expected_red_checks
        ),
    )
    print(
        "Contract is RED as expected:",
        contract_is_red,
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Runtime test output:",
        ACTUAL_CHUNKED_JSON,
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

    return 0 if contract_is_red else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
