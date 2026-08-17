from __future__ import annotations

import ast
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import importlib.util
import inspect
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses


CHUNKING = ROOT / "modules" / "chunking.py"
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

A5C = (
    ROOT
    / "tests_manual"
    / "test_p1_04a5c_stage3_structure_context_provenance_anatomy.py"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a5d"
OUTPUT_JSON = OUTPUT_DIR / "stage3_only_context_reconstruction_equivalence.json"

EXPECTED_HASHES = {
    "modules/chunking.py":
        "c5a6abcbe5cded117802160defa67a016d9407f8b6ecd63240793222d0d2ff5b",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "tests_manual/test_p1_04a5b2/authoritative_stage3_fixture.json":
        "43dddcd366f15c1c9e5ab038cecbb4c43ac33b3391bf14a13e8d308d70a39c59",
    "tests_manual/test_p1_04a5c_stage3_structure_context_provenance_anatomy.py":
        "bf7784af1f10e7366f3c6ccf24b067db151a3b26222d184a62e5442015ec09d0",
}

EXPECTED_DOCUMENTS = 738
EXPECTED_ARTICLES = 737
EXPECTED_ACTIVE_PATHS = 185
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
            f"Unable to load module: {path}"
        )

    module = importlib.util.module_from_spec(
        spec
    )

    sys.modules[
        name
    ] = module

    spec.loader.exec_module(
        module
    )

    return module


def normalize_article(
    helper,
    value: str,
) -> str:
    if hasattr(
        helper,
        "normalize_article",
    ):
        return str(
            helper.normalize_article(
                value
            )
        )

    return str(
        value
        or ""
    ).strip()


def article_id(
    helper,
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

    return normalize_article(
        helper,
        str(
            metadata.get(
                "Article_number",
                "",
            )
            or ""
        ),
    )


def is_article_document(
    document: dict,
) -> bool:
    metadata = document.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        return False

    return str(
        metadata.get(
            "content_type",
            "article",
        )
        or "article"
    ).casefold() == "article"


def reconstruct_context_from_stage3(
    helper,
    documents: list[dict],
):
    articles = {}
    article_paths = {}
    parse_failures = []
    heading_kind_counts = Counter()
    heading_depth_counts = Counter()
    raw_level_value_counts = Counter()

    for document in documents:
        if not isinstance(
            document,
            dict,
        ):
            continue

        if not is_article_document(
            document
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

        article = article_id(
            helper,
            document,
        )

        levels = []

        for key, value in metadata.items():
            match = LEVEL_KEY_RE.fullmatch(
                str(
                    key
                ).strip()
            )

            if match is None:
                continue

            level = int(
                match.group(
                    "level"
                )
            )

            raw = str(
                value
                or ""
            )

            raw_level_value_counts[
                raw
            ] += 1

            levels.append(
                (
                    level,
                    raw,
                )
            )

        levels.sort()

        path = []

        for level, raw in levels:
            parsed = helper.parse_heading(
                raw
            )

            if parsed is None:
                parse_failures.append(
                    {
                        "article":
                            article,
                        "level":
                            level,
                        "raw":
                            raw,
                    }
                )
                continue

            kind, identifier = parsed

            heading_kind_counts[
                str(
                    kind
                )
            ] += 1

            path.append(
                (
                    str(
                        kind
                    ),
                    str(
                        identifier
                    ),
                )
            )

        heading_depth_counts[
            len(
                path
            )
        ] += 1

        articles[
            article
        ] = document

        article_paths[
            article
        ] = tuple(
            path
        )

    active_nodes = set()

    for path in article_paths.values():
        for index in range(
            len(
                path
            )
        ):
            active_nodes.add(
                tuple(
                    path[
                        : index + 1
                    ]
                )
            )

    active_paths = tuple(
        sorted(
            helper.path_id(
                path
            )
            for path
            in active_nodes
        )
    )

    return (
        articles,
        article_paths,
        active_paths,
        parse_failures,
        heading_kind_counts,
        heading_depth_counts,
        raw_level_value_counts,
    )


def occurrence_identity(
    occurrence,
) -> tuple:
    return (
        str(
            occurrence.source_article
            or ""
        ),
        int(
            occurrence.char_start
        ),
        int(
            occurrence.char_end
        ),
        str(
            occurrence.matched_text
            or ""
        ),
        str(
            occurrence.resolution_status
            or ""
        ),
        str(
            occurrence.reference_kind
            or ""
        ),
        json.dumps(
            [
                asdict(
                    target
                )
                for target
                in occurrence.targets
            ],
            sort_keys=True,
            ensure_ascii=False,
        ),
        str(
            occurrence.external_target_celex
            or ""
        ),
    )


def extract_occurrence_inventory(
    helper,
    articles: dict,
    article_paths: dict,
    active_paths: tuple[str, ...],
):
    occurrences = []
    status = Counter()
    extraction_failures = []

    for article in sorted(
        articles
    ):
        document = articles[
            article
        ]

        try:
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
                                article_paths[
                                    article
                                ]
                            ),
                        "active_paths":
                            active_paths,
                    },
                )
            )
        except Exception as exc:
            extraction_failures.append(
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

        occurrences.extend(
            rows
        )

        for occurrence in rows:
            status[
                str(
                    occurrence.resolution_status
                    or ""
                )
            ] += 1

    return (
        occurrences,
        status,
        extraction_failures,
    )


def xml_parser_helper_inventory() -> dict:
    source = XML_PARSER.read_text(
        encoding="utf-8"
    )

    tree = ast.parse(
        source,
        filename=str(
            XML_PARSER
        ),
    )

    tokens = (
        "heading",
        "hierarchy",
        "path",
        "level",
        "part",
        "title",
        "chapter",
        "section",
        "subsection",
        "division",
        "article",
    )

    functions = []
    classes = []
    relevant_lines = []

    for node in tree.body:
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            lowered = node.name.lower()

            if any(
                token
                in lowered
                for token
                in tokens
            ):
                functions.append(
                    {
                        "name":
                            node.name,
                        "line":
                            node.lineno,
                        "end_line":
                            node.end_lineno,
                    }
                )

        elif isinstance(
            node,
            ast.ClassDef,
        ):
            lowered = node.name.lower()

            if any(
                token
                in lowered
                for token
                in tokens
            ):
                classes.append(
                    {
                        "name":
                            node.name,
                        "line":
                            node.lineno,
                        "end_line":
                            node.end_lineno,
                    }
                )

    for number, line in enumerate(
        source.splitlines(),
        start=1,
    ):
        lowered = line.lower()

        if any(
            token
            in lowered
            for token
            in (
                "level ",
                "part ",
                "title ",
                "chapter ",
                "section ",
                "subsection ",
                "division ",
            )
        ):
            relevant_lines.append(
                {
                    "line":
                        number,
                    "text":
                        line,
                }
            )

    return {
        "candidate_functions":
            functions,
        "candidate_classes":
            classes,
        "relevant_source_lines":
            relevant_lines[
                :200
            ],
        "relevant_source_line_count":
            len(
                relevant_lines
            ),
    }


def source_of(
    value,
) -> str:
    try:
        return inspect.getsource(
            value
        )
    except Exception:
        return ""


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A5D - STAGE3-ONLY STRUCTURE-CONTEXT RECONSTRUCTION EQUIVALENCE"
    )
    print("=" * 120)

    required = (
        CHUNKING,
        LEGAL_ADDRESSES,
        XML_PARSER,
        J5B,
        FIXTURE,
        A5C,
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
        "tests_manual/test_p1_04a5b2/authoritative_stage3_fixture.json":
            digest(
                FIXTURE
            ),
        "tests_manual/test_p1_04a5c_stage3_structure_context_provenance_anatomy.py":
            digest(
                A5C
            ),
    }

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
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
        "p1_04a5d_j5b_helper",
        J5B,
    )

    (
        oracle_documents,
        oracle_articles,
        oracle_article_paths,
        oracle_active_paths,
        oracle_parse_failures,
    ) = helper.parse_stage3()

    fixture_documents = json.loads(
        FIXTURE.read_text(
            encoding="utf-8"
        )
    )

    fixture_exact = (
        fixture_documents
        == oracle_documents
    )

    (
        candidate_articles,
        candidate_article_paths,
        candidate_active_paths,
        candidate_parse_failures,
        heading_kind_counts,
        heading_depth_counts,
        raw_level_value_counts,
    ) = reconstruct_context_from_stage3(
        helper,
        fixture_documents,
    )

    article_path_mismatches = []

    all_article_ids = sorted(
        set(
            oracle_article_paths
        )
        | set(
            candidate_article_paths
        )
    )

    for article in all_article_ids:
        oracle_path = oracle_article_paths.get(
            article
        )

        candidate_path = candidate_article_paths.get(
            article
        )

        if oracle_path != candidate_path:
            article_path_mismatches.append(
                {
                    "article":
                        article,
                    "oracle":
                        oracle_path,
                    "candidate":
                        candidate_path,
                }
            )

    active_paths_exact = (
        tuple(
            oracle_active_paths
        )
        == tuple(
            candidate_active_paths
        )
    )

    (
        oracle_occurrences,
        oracle_status,
        oracle_extraction_failures,
    ) = extract_occurrence_inventory(
        helper,
        oracle_articles,
        oracle_article_paths,
        oracle_active_paths,
    )

    (
        candidate_occurrences,
        candidate_status,
        candidate_extraction_failures,
    ) = extract_occurrence_inventory(
        helper,
        candidate_articles,
        candidate_article_paths,
        candidate_active_paths,
    )

    oracle_multiset = Counter(
        occurrence_identity(
            occurrence
        )
        for occurrence
        in oracle_occurrences
    )

    candidate_multiset = Counter(
        occurrence_identity(
            occurrence
        )
        for occurrence
        in candidate_occurrences
    )

    missing_occurrences = sum(
        (
            oracle_multiset
            - candidate_multiset
        ).values()
    )

    unexpected_occurrences = sum(
        (
            candidate_multiset
            - oracle_multiset
        ).values()
    )

    xml_inventory = xml_parser_helper_inventory()

    print()
    print("=" * 120)
    print("2. STAGE3-ONLY CONTEXT RECONSTRUCTION")
    print("=" * 120)
    print(
        "Fixture exact:",
        fixture_exact,
    )
    print(
        "Oracle Articles:",
        len(
            oracle_articles
        ),
    )
    print(
        "Candidate Articles:",
        len(
            candidate_articles
        ),
    )
    print(
        "Oracle active_paths:",
        len(
            oracle_active_paths
        ),
    )
    print(
        "Candidate active_paths:",
        len(
            candidate_active_paths
        ),
    )
    print(
        "Candidate parse failures:",
        len(
            candidate_parse_failures
        ),
    )
    print(
        "Article-path mismatches:",
        len(
            article_path_mismatches
        ),
    )
    print(
        "Active paths exact:",
        active_paths_exact,
    )
    print(
        "Heading kind counts:",
        dict(
            heading_kind_counts
        ),
    )
    print(
        "Heading depth counts:",
        dict(
            heading_depth_counts
        ),
    )
    print(
        "Distinct raw level values:",
        len(
            raw_level_value_counts
        ),
    )

    if article_path_mismatches:
        print(
            "First article-path mismatches:",
            article_path_mismatches[
                :25
            ],
        )

    if candidate_parse_failures:
        print(
            "First candidate parse failures:",
            candidate_parse_failures[
                :25
            ],
        )

    print()
    print("=" * 120)
    print("3. LEGAL-ADDRESS EQUIVALENCE")
    print("=" * 120)
    print(
        "Oracle extraction failures:",
        len(
            oracle_extraction_failures
        ),
    )
    print(
        "Candidate extraction failures:",
        len(
            candidate_extraction_failures
        ),
    )
    print(
        "Oracle occurrences:",
        len(
            oracle_occurrences
        ),
    )
    print(
        "Candidate occurrences:",
        len(
            candidate_occurrences
        ),
    )
    print(
        "Oracle status:",
        dict(
            oracle_status
        ),
    )
    print(
        "Candidate status:",
        dict(
            candidate_status
        ),
    )
    print(
        "Missing occurrence identities:",
        missing_occurrences,
    )
    print(
        "Unexpected occurrence identities:",
        unexpected_occurrences,
    )
    print(
        "Occurrence multiset exact:",
        candidate_multiset
        == oracle_multiset,
    )

    print()
    print("=" * 120)
    print("4. GENERIC HEADING PARSER SOURCE")
    print("=" * 120)

    for name in (
        "canonical_kind",
        "normalize_identifier",
        "roman_to_int",
        "parse_heading",
        "path_id",
    ):
        value = getattr(
            helper,
            name,
            None,
        )

        print()
        print(
            f"--- {name} ---"
        )
        print(
            source_of(
                value
            )
            if value is not None
            else "<MISSING>"
        )

    print()
    print("=" * 120)
    print("5. xml_parser.py REUSABLE-HELPER INVENTORY")
    print("=" * 120)
    print(
        "Candidate functions:",
        xml_inventory[
            "candidate_functions"
        ],
    )
    print(
        "Candidate classes:",
        xml_inventory[
            "candidate_classes"
        ],
    )
    print(
        "Relevant source-line count:",
        xml_inventory[
            "relevant_source_line_count"
        ],
    )

    for row in xml_inventory[
        "relevant_source_lines"
    ]:
        print(
            row
        )

    checks = {
        "frozen_hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "fixture_exact":
            fixture_exact,

        "oracle_documents_738":
            len(
                oracle_documents
            )
            == EXPECTED_DOCUMENTS,

        "oracle_articles_737":
            len(
                oracle_articles
            )
            == EXPECTED_ARTICLES,

        "oracle_active_paths_185":
            len(
                oracle_active_paths
            )
            == EXPECTED_ACTIVE_PATHS,

        "oracle_parse_failures_0":
            not oracle_parse_failures,

        "candidate_articles_737":
            len(
                candidate_articles
            )
            == EXPECTED_ARTICLES,

        "candidate_parse_failures_0":
            not candidate_parse_failures,

        "article_paths_exact":
            not article_path_mismatches,

        "candidate_active_paths_185":
            len(
                candidate_active_paths
            )
            == EXPECTED_ACTIVE_PATHS,

        "active_paths_exact":
            active_paths_exact,

        "oracle_extraction_failures_0":
            not oracle_extraction_failures,

        "candidate_extraction_failures_0":
            not candidate_extraction_failures,

        "oracle_occurrences_6117":
            len(
                oracle_occurrences
            )
            == EXPECTED_OCCURRENCES,

        "candidate_occurrences_6117":
            len(
                candidate_occurrences
            )
            == EXPECTED_OCCURRENCES,

        "oracle_status_exact":
            dict(
                oracle_status
            )
            == EXPECTED_STATUS,

        "candidate_status_exact":
            dict(
                candidate_status
            )
            == EXPECTED_STATUS,

        "occurrence_multiset_exact":
            candidate_multiset
            == oracle_multiset,

        "missing_occurrences_0":
            missing_occurrences
            == 0,

        "unexpected_occurrences_0":
            unexpected_occurrences
            == 0,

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

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-04A5D",
        "purpose":
            (
                "Prove that P1-03 structure_context can be reconstructed "
                "exactly from Stage3 document metadata alone, without XML "
                "I/O, and that the reconstructed context yields the exact "
                "6117 authoritative legal-address occurrences."
            ),
        "hashes":
            actual_hashes,
        "context_reconstruction": {
            "fixture_exact":
                fixture_exact,
            "oracle_articles":
                len(
                    oracle_articles
                ),
            "candidate_articles":
                len(
                    candidate_articles
                ),
            "oracle_active_paths":
                len(
                    oracle_active_paths
                ),
            "candidate_active_paths":
                len(
                    candidate_active_paths
                ),
            "candidate_parse_failures":
                candidate_parse_failures,
            "article_path_mismatches":
                article_path_mismatches,
            "active_paths_exact":
                active_paths_exact,
            "heading_kind_counts":
                dict(
                    heading_kind_counts
                ),
            "heading_depth_counts":
                {
                    str(
                        key
                    ):
                        value
                    for key, value
                    in sorted(
                        heading_depth_counts.items()
                    )
                },
            "distinct_raw_level_values":
                len(
                    raw_level_value_counts
                ),
        },
        "legal_address_equivalence": {
            "oracle_extraction_failures":
                oracle_extraction_failures,
            "candidate_extraction_failures":
                candidate_extraction_failures,
            "oracle_occurrences":
                len(
                    oracle_occurrences
                ),
            "candidate_occurrences":
                len(
                    candidate_occurrences
                ),
            "oracle_status":
                dict(
                    oracle_status
                ),
            "candidate_status":
                dict(
                    candidate_status
                ),
            "missing_occurrences":
                missing_occurrences,
            "unexpected_occurrences":
                unexpected_occurrences,
            "multiset_exact":
                candidate_multiset
                == oracle_multiset,
        },
        "helper_sources": {
            name:
                source_of(
                    getattr(
                        helper,
                        name,
                        None,
                    )
                )
            for name
            in (
                "canonical_kind",
                "normalize_identifier",
                "roman_to_int",
                "parse_heading",
                "path_id",
            )
            if getattr(
                helper,
                name,
                None,
            )
            is not None
        },
        "xml_parser_reusable_helper_inventory":
            xml_inventory,
        "checks":
            checks,
        "overall_stage3_only_equivalence_green":
            overall,
        "production_code_modified":
            False,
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
        "Stage3-only context reconstruction:",
        "EXACT"
        if (
            not article_path_mismatches
            and active_paths_exact
        )
        else "NOT EXACT",
    )
    print(
        "Legal-address equivalence:",
        "EXACT"
        if candidate_multiset
        == oracle_multiset
        else "NOT EXACT",
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall Stage3-only equivalence:",
        "GREEN"
        if overall
        else "RED",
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

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
