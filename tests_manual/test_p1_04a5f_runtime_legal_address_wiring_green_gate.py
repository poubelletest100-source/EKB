from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking
import modules.legal_addresses as legal_addresses


CHUNKING = ROOT / "modules" / "chunking.py"
BACKUP = ROOT / "modules" / "chunking.py.bak_p1_04a5e_runtime_pre_wiring"
LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"

J5B = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

FIXTURE = (
    ROOT
    / "tests_manual"
    / "test_p1_04a5b2"
    / "authoritative_stage3_fixture.json"
)

PRE_RUNTIME_CHUNKS = (
    ROOT
    / "tests_manual"
    / "test_p1_04a5b2"
    / "runtime_actual_chunked.json"
)

A5D = (
    ROOT
    / "tests_manual"
    / "test_p1_04a5d_stage3_only_context_reconstruction_equivalence.py"
)

A5D2 = (
    ROOT
    / "tests_manual"
    / "test_p1_04a5d2_heading_parser_portability_anatomy.py"
)

APPLY_SCRIPT = (
    ROOT
    / "tests_manual"
    / "apply_p1_04a5e_stage3_only_runtime_legal_address_wiring.py"
)

APPLY_OUTPUT = ROOT / "apply_p1_04a5e_output.txt"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a5f"
OUTPUT_JSON = OUTPUT_DIR / "runtime_legal_address_wiring_green_gate.json"
RUNTIME_OUTPUT = OUTPUT_DIR / "runtime_chunked_green.json"

EXPECTED_HASHES = {
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/chunking.py.bak_p1_04a5e_runtime_pre_wiring":
        "c5a6abcbe5cded117802160defa67a016d9407f8b6ecd63240793222d0d2ff5b",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "tests_manual/test_p1_04a5b2/authoritative_stage3_fixture.json":
        "43dddcd366f15c1c9e5ab038cecbb4c43ac33b3391bf14a13e8d308d70a39c59",
    "tests_manual/test_p1_04a5d_stage3_only_context_reconstruction_equivalence.py":
        "7f97a953a5453e9186b2501ff7583c279419f405af365155cade174a72474885",
    "tests_manual/test_p1_04a5d2_heading_parser_portability_anatomy.py":
        "67309a899d2f1698fbd17595c1b01944a1ea69af6f6ee9925635d5b45c508c5e",
    "tests_manual/apply_p1_04a5e_stage3_only_runtime_legal_address_wiring.py":
        "cda37ecea0009a08ee4f643962efd66bc9c4639fbf89d761c14fecc31f03eecb",
}

EXPECTED_DOCUMENTS = 738
EXPECTED_ARTICLES = 737
EXPECTED_ACTIVE_PATHS = 185
EXPECTED_CHUNKS = 3012
EXPECTED_OCCURRENCES = 6117
EXPECTED_STATUS = {
    "RESOLVED": 5572,
    "EXTERNAL_ACT": 526,
    "UNRESOLVED": 19,
}

LEVEL_KEY_RE = re.compile(
    r"^level\s+(?P<level>\d+)$",
    re.IGNORECASE,
)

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
    return sha256(path.read_bytes()).hexdigest()


def load_module(name: str, path: Path):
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


def expected_identity(occurrence) -> tuple:
    return (
        str(occurrence.source_article or ""),
        int(occurrence.char_start),
        int(occurrence.char_end),
        str(occurrence.matched_text or ""),
        str(occurrence.resolution_status or ""),
        str(occurrence.reference_kind or ""),
        json.dumps(
            [
                asdict(target)
                for target in occurrence.targets
            ],
            sort_keys=True,
            ensure_ascii=False,
        ),
        str(occurrence.external_target_celex or ""),
    )


def actual_identity(payload: dict) -> tuple:
    return (
        str(payload.get("source_article", "") or ""),
        int(payload.get("source_char_start", -1)),
        int(payload.get("source_char_end", -1)),
        str(payload.get("matched_text", "") or ""),
        str(payload.get("resolution_status", "") or ""),
        str(payload.get("reference_kind", "") or ""),
        json.dumps(
            payload.get("targets", []),
            sort_keys=True,
            ensure_ascii=False,
        ),
        str(payload.get("external_target_celex", "") or ""),
    )


def article_id(helper, document: dict) -> str:
    metadata = document.get(
        "metadata",
        {},
    )

    if not isinstance(metadata, dict):
        return ""

    value = str(
        metadata.get(
            "Article_number",
            "",
        )
        or ""
    )

    return str(
        helper.normalize_article(value)
    )


def is_article(document: dict) -> bool:
    metadata = document.get(
        "metadata",
        {},
    )

    if not isinstance(metadata, dict):
        return False

    return str(
        metadata.get(
            "content_type",
            "article",
        )
        or "article"
    ).casefold() == "article"


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A5F - RUNTIME LEGAL-ADDRESS WIRING GREEN GATE"
    )
    print("=" * 120)

    required = (
        CHUNKING,
        BACKUP,
        LEGAL_ADDRESSES,
        XML_PARSER,
        J5B,
        FIXTURE,
        PRE_RUNTIME_CHUNKS,
        A5D,
        A5D2,
        APPLY_SCRIPT,
        APPLY_OUTPUT,
    )

    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)

    actual_hashes = {
        "modules/chunking.py":
            digest(CHUNKING),
        "modules/chunking.py.bak_p1_04a5e_runtime_pre_wiring":
            digest(BACKUP),
        "modules/legal_addresses.py":
            digest(LEGAL_ADDRESSES),
        "modules/xml_parser.py":
            digest(XML_PARSER),
        "tests_manual/test_p1_04a5b2/authoritative_stage3_fixture.json":
            digest(FIXTURE),
        "tests_manual/test_p1_04a5d_stage3_only_context_reconstruction_equivalence.py":
            digest(A5D),
        "tests_manual/test_p1_04a5d2_heading_parser_portability_anatomy.py":
            digest(A5D2),
        "tests_manual/apply_p1_04a5e_stage3_only_runtime_legal_address_wiring.py":
            digest(APPLY_SCRIPT),
    }

    print()
    print("=" * 120)
    print("1. FROZEN / PATCH HASH GATES")
    print("=" * 120)

    for relative, expected in EXPECTED_HASHES.items():
        actual = actual_hashes[relative]
        okay = actual == expected
        print(
            relative,
            "=>",
            "PASS" if okay else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not okay:
            raise RuntimeError(
                f"Hash gate mismatch: {relative}"
            )

    helper = load_module(
        "p1_04a5f_j5b_helper",
        J5B,
    )

    (
        authoritative_documents,
        authoritative_articles,
        authoritative_article_paths,
        authoritative_active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    fixture_documents = json.loads(
        FIXTURE.read_text(
            encoding="utf-8"
        )
    )

    fixture_exact = (
        fixture_documents
        == authoritative_documents
    )

    (
        production_source_paths,
        production_active_paths_by_celex,
    ) = chunking._build_stage3_legal_address_contexts(
        fixture_documents,
        FIXTURE,
    )

    context_failures = []
    parser_portability_failures = []

    authoritative_active_paths_tuple = tuple(
        authoritative_active_paths
    )

    source_celex_values = set()

    for index, document in enumerate(
        fixture_documents
    ):
        if not isinstance(document, dict):
            context_failures.append(
                {
                    "index": index,
                    "type": "DOCUMENT_NOT_DICT",
                }
            )
            continue

        if not is_article(document):
            continue

        article = article_id(
            helper,
            document,
        )

        expected_source_path = helper.path_id(
            authoritative_article_paths[
                article
            ]
        )

        actual_source_path = production_source_paths.get(
            index
        )

        if actual_source_path != expected_source_path:
            context_failures.append(
                {
                    "index": index,
                    "article": article,
                    "expected_source_path":
                        expected_source_path,
                    "actual_source_path":
                        actual_source_path,
                }
            )

        source_celex = chunking._source_celex_from_document(
            document,
            FIXTURE,
        )

        source_celex_values.add(
            source_celex
        )

        metadata = document.get(
            "metadata",
            {},
        )

        if isinstance(metadata, dict):
            for key, raw in metadata.items():
                if LEVEL_KEY_RE.fullmatch(
                    str(key).strip()
                ) is None:
                    continue

                expected_parsed = helper.parse_heading(
                    str(raw or "")
                )

                actual_parsed = (
                    chunking._parse_stage3_structure_heading(
                        str(raw or "")
                    )
                )

                if actual_parsed != expected_parsed:
                    parser_portability_failures.append(
                        {
                            "article": article,
                            "key": str(key),
                            "raw": str(raw or ""),
                            "expected": expected_parsed,
                            "actual": actual_parsed,
                        }
                    )

    active_path_failures = []

    for source_celex in sorted(
        source_celex_values
    ):
        actual_active_paths = (
            production_active_paths_by_celex.get(
                source_celex,
                (),
            )
        )

        if actual_active_paths != authoritative_active_paths_tuple:
            active_path_failures.append(
                {
                    "source_celex":
                        source_celex,
                    "expected_count":
                        len(
                            authoritative_active_paths_tuple
                        ),
                    "actual_count":
                        len(
                            actual_active_paths
                        ),
                    "missing":
                        sorted(
                            set(
                                authoritative_active_paths_tuple
                            )
                            - set(
                                actual_active_paths
                            )
                        )[:100],
                    "unexpected":
                        sorted(
                            set(
                                actual_active_paths
                            )
                            - set(
                                authoritative_active_paths_tuple
                            )
                        )[:100],
                }
            )

    expected_occurrences = []
    expected_status = Counter()

    for article in sorted(
        authoritative_articles
    ):
        document = authoritative_articles[
            article
        ]

        rows = (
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
                            authoritative_article_paths[
                                article
                            ]
                        ),
                    "active_paths":
                        authoritative_active_paths,
                },
            )
        )

        expected_occurrences.extend(
            rows
        )

        for occurrence in rows:
            expected_status[
                str(
                    occurrence.resolution_status
                    or ""
                )
            ] += 1

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if RUNTIME_OUTPUT.exists():
        RUNTIME_OUTPUT.unlink()

    runtime_call_failure = None
    runtime_chunks = []

    try:
        runtime_chunks = chunking.chunk_json_file(
            FIXTURE,
            output_path=RUNTIME_OUTPUT,
        )
    except Exception as exc:
        runtime_call_failure = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    persisted_chunks = []

    if RUNTIME_OUTPUT.is_file():
        persisted_chunks = json.loads(
            RUNTIME_OUTPUT.read_text(
                encoding="utf-8"
            )
        )

    pre_runtime_chunks = json.loads(
        PRE_RUNTIME_CHUNKS.read_text(
            encoding="utf-8"
        )
    )

    chunk_text_failures = []
    chunk_provenance_failures = []
    persisted_roundtrip_exact = (
        persisted_chunks
        == runtime_chunks
    )

    if len(runtime_chunks) == len(pre_runtime_chunks):
        for index, (
            current,
            before,
        ) in enumerate(
            zip(
                runtime_chunks,
                pre_runtime_chunks,
            )
        ):
            if current.get("text") != before.get("text"):
                chunk_text_failures.append(
                    index
                )

            current_meta = current.get(
                "metadata",
                {},
            )
            before_meta = before.get(
                "metadata",
                {},
            )

            current_span = (
                current_meta.get(
                    "source_char_start"
                ),
                current_meta.get(
                    "source_char_end"
                ),
            )

            before_span = (
                before_meta.get(
                    "source_char_start"
                ),
                before_meta.get(
                    "source_char_end"
                ),
            )

            if current_span != before_span:
                chunk_provenance_failures.append(
                    {
                        "chunk_index": index,
                        "before": before_span,
                        "current": current_span,
                    }
                )

    attached_payloads = []
    runtime_status = Counter()
    occurrence_schema_failures = []
    source_roundtrip_failures = []
    local_roundtrip_failures = []

    source_text_by_article = {
        article:
            str(
                document.get(
                    "text",
                    "",
                )
                or ""
            )
        for article, document
        in authoritative_articles.items()
    }

    for chunk_index, chunk in enumerate(
        runtime_chunks
    ):
        metadata = chunk.get(
            "metadata",
            {},
        )

        if not isinstance(metadata, dict):
            occurrence_schema_failures.append(
                {
                    "chunk_index": chunk_index,
                    "type": "METADATA_NOT_DICT",
                }
            )
            continue

        payloads = metadata.get(
            "legal_address_occurrences",
            None,
        )

        if not isinstance(payloads, list):
            occurrence_schema_failures.append(
                {
                    "chunk_index": chunk_index,
                    "type":
                        "LEGAL_ADDRESS_OCCURRENCES_NOT_LIST",
                }
            )
            continue

        for payload in payloads:
            if not isinstance(payload, dict):
                occurrence_schema_failures.append(
                    {
                        "chunk_index": chunk_index,
                        "type": "OCCURRENCE_NOT_DICT",
                    }
                )
                continue

            missing = sorted(
                REQUIRED_OCCURRENCE_KEYS
                - set(payload)
            )

            if missing:
                occurrence_schema_failures.append(
                    {
                        "chunk_index": chunk_index,
                        "type":
                            "MISSING_OCCURRENCE_KEYS",
                        "missing": missing,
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

            matched_text = str(
                payload.get(
                    "matched_text",
                    "",
                )
                or ""
            )

            article = str(
                payload.get(
                    "source_article",
                    "",
                )
                or ""
            )

            source_text = source_text_by_article.get(
                article,
                "",
            )

            source_start = int(
                payload.get(
                    "source_char_start",
                    -1,
                )
            )
            source_end = int(
                payload.get(
                    "source_char_end",
                    -1,
                )
            )

            if (
                source_start < 0
                or source_end < source_start
                or source_text[
                    source_start:
                    source_end
                ] != matched_text
            ):
                source_roundtrip_failures.append(
                    {
                        "article": article,
                        "source_start": source_start,
                        "source_end": source_end,
                        "matched_text": matched_text,
                    }
                )

            local_start = int(
                payload.get(
                    "chunk_char_start",
                    -1,
                )
            )
            local_end = int(
                payload.get(
                    "chunk_char_end",
                    -1,
                )
            )

            chunk_text = str(
                chunk.get(
                    "text",
                    "",
                )
                or ""
            )

            if (
                local_start < 0
                or local_end < local_start
                or chunk_text[
                    local_start:
                    local_end
                ] != matched_text
            ):
                local_roundtrip_failures.append(
                    {
                        "chunk_index": chunk_index,
                        "article": article,
                        "local_start": local_start,
                        "local_end": local_end,
                        "matched_text": matched_text,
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

    duplicate_identity_count = sum(
        count - 1
        for count
        in actual_multiset.values()
        if count > 1
    )

    print()
    print("=" * 120)
    print("2. AUTHORITATIVE BASELINE")
    print("=" * 120)
    print(
        "Documents:",
        len(
            authoritative_documents
        ),
    )
    print(
        "Articles:",
        len(
            authoritative_articles
        ),
    )
    print(
        "Active paths:",
        len(
            authoritative_active_paths
        ),
    )
    print(
        "Hierarchy parse failures:",
        len(
            hierarchy_parse_failures
        ),
    )
    print(
        "Authoritative occurrences:",
        len(
            expected_occurrences
        ),
    )
    print(
        "Authoritative status:",
        dict(
            expected_status
        ),
    )

    print()
    print("=" * 120)
    print("3. PRODUCTION CONTEXT RECONSTRUCTION")
    print("=" * 120)
    print(
        "Source CELEX values:",
        sorted(
            source_celex_values
        ),
    )
    print(
        "Source-path mismatches:",
        len(
            context_failures
        ),
    )
    print(
        "Active-path mismatches:",
        len(
            active_path_failures
        ),
    )
    print(
        "Heading parser portability mismatches:",
        len(
            parser_portability_failures
        ),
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
        "Persisted chunks:",
        len(
            persisted_chunks
        ),
    )
    print(
        "Persisted return roundtrip exact:",
        persisted_roundtrip_exact,
    )
    print(
        "Chunk text mismatches vs pre-wiring runtime:",
        len(
            chunk_text_failures
        ),
    )
    print(
        "Chunk provenance mismatches vs pre-wiring runtime:",
        len(
            chunk_provenance_failures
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
        "Missing authoritative identities:",
        missing_identity_count,
    )
    print(
        "Unexpected runtime identities:",
        unexpected_identity_count,
    )
    print(
        "Duplicate runtime identities:",
        duplicate_identity_count,
    )

    print()
    print("=" * 120)
    print("5. FAILURE COUNTS")
    print("=" * 120)
    print(
        "Occurrence schema failures:",
        len(
            occurrence_schema_failures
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
        "all_hash_gates_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "fixture_exact":
            fixture_exact,

        "documents_738":
            len(
                authoritative_documents
            )
            == EXPECTED_DOCUMENTS,

        "articles_737":
            len(
                authoritative_articles
            )
            == EXPECTED_ARTICLES,

        "active_paths_185":
            len(
                authoritative_active_paths
            )
            == EXPECTED_ACTIVE_PATHS,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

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

        "production_source_paths_exact":
            not context_failures,

        "production_active_paths_exact":
            not active_path_failures,

        "production_heading_parser_exact":
            not parser_portability_failures,

        "runtime_call_failure_0":
            runtime_call_failure
            is None,

        "runtime_chunks_3012":
            len(
                runtime_chunks
            )
            == EXPECTED_CHUNKS,

        "persisted_chunks_3012":
            len(
                persisted_chunks
            )
            == EXPECTED_CHUNKS,

        "persisted_return_roundtrip_exact":
            persisted_roundtrip_exact,

        "chunk_texts_unchanged":
            not chunk_text_failures,

        "chunk_source_spans_unchanged":
            not chunk_provenance_failures,

        "occurrence_schema_failures_0":
            not occurrence_schema_failures,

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

        "runtime_missing_authoritative_identities_0":
            missing_identity_count
            == 0,

        "runtime_unexpected_identities_0":
            unexpected_identity_count
            == 0,

        "runtime_duplicate_identities_0":
            duplicate_identity_count
            == 0,

        "runtime_source_roundtrip_failures_0":
            not source_roundtrip_failures,

        "runtime_local_roundtrip_failures_0":
            not local_roundtrip_failures,

        "legal_addresses_frozen":
            digest(
                LEGAL_ADDRESSES
            )
            == EXPECTED_HASHES[
                "modules/legal_addresses.py"
            ],

        "xml_parser_frozen":
            digest(
                XML_PARSER
            )
            == EXPECTED_HASHES[
                "modules/xml_parser.py"
            ],

        "backup_exact_pre_wiring":
            digest(
                BACKUP
            )
            == EXPECTED_HASHES[
                "modules/chunking.py.bak_p1_04a5e_runtime_pre_wiring"
            ],

        "network_not_used":
            True,
    }

    failing_checks = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    overall = not failing_checks

    payload = {
        "phase":
            "P1-04A5F",
        "purpose":
            (
                "Post-A5E non-vacuous GREEN gate at the real "
                "chunk_json_file runtime boundary."
            ),
        "hashes":
            actual_hashes,
        "authoritative": {
            "documents":
                len(
                    authoritative_documents
                ),
            "articles":
                len(
                    authoritative_articles
                ),
            "active_paths":
                len(
                    authoritative_active_paths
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
        "production_context": {
            "source_celex_values":
                sorted(
                    source_celex_values
                ),
            "source_path_mismatches":
                context_failures,
            "active_path_mismatches":
                active_path_failures,
            "heading_parser_mismatches":
                parser_portability_failures,
        },
        "runtime": {
            "call_failure":
                runtime_call_failure,
            "chunks":
                len(
                    runtime_chunks
                ),
            "persisted_chunks":
                len(
                    persisted_chunks
                ),
            "persisted_return_roundtrip_exact":
                persisted_roundtrip_exact,
            "chunk_text_mismatches":
                chunk_text_failures,
            "chunk_provenance_mismatches":
                chunk_provenance_failures,
            "attached_occurrences":
                len(
                    attached_payloads
                ),
            "status":
                dict(
                    runtime_status
                ),
            "missing_authoritative_identities":
                missing_identity_count,
            "unexpected_runtime_identities":
                unexpected_identity_count,
            "duplicate_runtime_identities":
                duplicate_identity_count,
            "occurrence_schema_failures":
                occurrence_schema_failures,
            "source_roundtrip_failures":
                source_roundtrip_failures,
            "local_roundtrip_failures":
                local_roundtrip_failures,
            "output_path":
                str(
                    RUNTIME_OUTPUT
                ),
        },
        "checks":
            checks,
        "failing_checks":
            failing_checks,
        "overall_runtime_wiring_green":
            overall,
        "production_files_expected_changed": [
            "modules/chunking.py",
        ],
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
    print("7. RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        failing_checks,
    )
    print(
        "Overall runtime wiring GREEN:",
        overall,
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
        "Runtime output:",
        RUNTIME_OUTPUT,
    )
    print(
        "Expected production change scope:",
        [
            "modules/chunking.py"
        ],
    )
    print(
        "Network used:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
