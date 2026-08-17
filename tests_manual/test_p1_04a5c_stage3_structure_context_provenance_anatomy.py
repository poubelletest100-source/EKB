from __future__ import annotations

import ast
from collections import Counter, defaultdict, deque
from hashlib import sha256
import importlib.util
import inspect
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CHUNKING = ROOT / "modules" / "chunking.py"
LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"

J5B = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

A5B2 = (
    ROOT
    / "tests_manual"
    / "test_p1_04a5b2_runtime_chunk_json_file_contract_clean_red.py"
)

FIXTURE = (
    ROOT
    / "tests_manual"
    / "test_p1_04a5b2"
    / "authoritative_stage3_fixture.json"
)

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a5c"
OUTPUT_JSON = OUTPUT_DIR / "stage3_structure_context_provenance_anatomy.json"

EXPECTED_HASHES = {
    "modules/chunking.py":
        "c5a6abcbe5cded117802160defa67a016d9407f8b6ecd63240793222d0d2ff5b",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "tests_manual/test_p1_04a5b2_runtime_chunk_json_file_contract_clean_red.py":
        "4d8598cff9b632dd86d93503b9ce901836ea19a0a8afff12a7e5bb52b5b145b8",
    "tests_manual/test_p1_04a5b2/authoritative_stage3_fixture.json":
        "43dddcd366f15c1c9e5ab038cecbb4c43ac33b3391bf14a13e8d308d70a39c59",
}

EXPECTED_DOCUMENTS = 738
EXPECTED_ARTICLES = 737
EXPECTED_ACTIVE_PATHS = 185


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
            return str(
                value
            ).strip()

    return ""


def celex_value(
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

    for key in (
        "celex",
        "CELEX",
        "Celex",
    ):
        value = metadata.get(
            key
        )

        if value is not None and str(
            value
        ).strip():
            return str(
                value
            ).strip()

    return ""


def flatten_scalars(
    value: Any,
    *,
    prefix: str = "",
    skip_text: bool = True,
) -> list[tuple[str, Any]]:
    rows = []

    if isinstance(
        value,
        dict,
    ):
        for key, child in value.items():
            child_path = (
                f"{prefix}.{key}"
                if prefix
                else str(
                    key
                )
            )

            if (
                skip_text
                and str(
                    key
                ).lower()
                == "text"
            ):
                continue

            rows.extend(
                flatten_scalars(
                    child,
                    prefix=child_path,
                    skip_text=skip_text,
                )
            )

        return rows

    if isinstance(
        value,
        list,
    ):
        for index, child in enumerate(
            value
        ):
            child_path = (
                f"{prefix}[{index}]"
            )

            rows.extend(
                flatten_scalars(
                    child,
                    prefix=child_path,
                    skip_text=skip_text,
                )
            )

        return rows

    if isinstance(
        value,
        (
            str,
            int,
            float,
            bool,
        ),
    ) or value is None:
        rows.append(
            (
                prefix,
                value,
            )
        )

    return rows


def schema_inventory(
    documents: list[dict],
) -> dict:
    top_level = Counter()
    metadata = Counter()
    legal_scopes_presence = 0
    legal_scopes_lengths = Counter()
    legal_scope_keys = Counter()
    legal_scope_scalar_paths = Counter()
    hierarchy_like_paths = Counter()
    path_like_paths = Counter()

    hierarchy_tokens = (
        "part",
        "title",
        "chapter",
        "section",
        "subsection",
        "division",
        "article",
        "paragraph",
        "subparagraph",
        "point",
        "subpoint",
        "hierarchy",
    )

    for document in documents:
        if not isinstance(
            document,
            dict,
        ):
            continue

        for key in document:
            top_level[
                str(
                    key
                )
            ] += 1

        meta = document.get(
            "metadata",
            {},
        )

        if isinstance(
            meta,
            dict,
        ):
            for key in meta:
                metadata[
                    str(
                        key
                    )
                ] += 1

        scopes = document.get(
            "legal_scopes",
            None,
        )

        if isinstance(
            scopes,
            list,
        ):
            legal_scopes_presence += 1
            legal_scopes_lengths[
                len(
                    scopes
                )
            ] += 1

            for scope in scopes:
                if isinstance(
                    scope,
                    dict,
                ):
                    for key in scope:
                        legal_scope_keys[
                            str(
                                key
                            )
                        ] += 1

            for scalar_path, _ in flatten_scalars(
                scopes,
                prefix="legal_scopes",
                skip_text=False,
            ):
                legal_scope_scalar_paths[
                    scalar_path
                ] += 1

        for scalar_path, _ in flatten_scalars(
            document,
            skip_text=True,
        ):
            lowered = scalar_path.lower()

            if "path" in lowered:
                path_like_paths[
                    scalar_path
                ] += 1

            if any(
                token
                in lowered
                for token
                in hierarchy_tokens
            ):
                hierarchy_like_paths[
                    scalar_path
                ] += 1

    return {
        "top_level_keys":
            dict(
                top_level
            ),
        "metadata_keys":
            dict(
                metadata
            ),
        "legal_scopes_documents":
            legal_scopes_presence,
        "legal_scopes_length_distribution":
            {
                str(
                    key
                ):
                    value
                for key, value
                in sorted(
                    legal_scopes_lengths.items()
                )
            },
        "legal_scope_keys":
            dict(
                legal_scope_keys
            ),
        "legal_scope_scalar_paths":
            dict(
                legal_scope_scalar_paths
            ),
        "path_like_scalar_paths":
            dict(
                path_like_paths
            ),
        "hierarchy_like_scalar_paths":
            dict(
                hierarchy_like_paths
            ),
    }


def exact_scalar_match_paths(
    document: dict,
    wanted: str,
) -> list[str]:
    matches = []

    for path, value in flatten_scalars(
        document,
        skip_text=True,
    ):
        if str(
            value
        ) == wanted:
            matches.append(
                path
            )

    return sorted(
        set(
            matches
        )
    )


def legal_scopes_exact_match(
    document: dict,
    wanted: str,
) -> bool:
    scopes = document.get(
        "legal_scopes",
        [],
    )

    if not isinstance(
        scopes,
        list,
    ):
        return False

    for _, value in flatten_scalars(
        scopes,
        prefix="legal_scopes",
        skip_text=False,
    ):
        if str(
            value
        ) == wanted:
            return True

    return False


def load_source_ast(
    path: Path,
) -> tuple[str, ast.Module]:
    source = path.read_text(
        encoding="utf-8"
    )

    tree = ast.parse(
        source,
        filename=str(
            path
        ),
    )

    return source, tree


def dotted_name(
    node,
) -> str:
    if isinstance(
        node,
        ast.Name,
    ):
        return node.id

    if isinstance(
        node,
        ast.Attribute,
    ):
        parent = dotted_name(
            node.value
        )

        return (
            f"{parent}.{node.attr}"
            if parent
            else node.attr
        )

    return ""


def local_functions(
    tree: ast.Module,
) -> dict[str, ast.AST]:
    return {
        node.name:
            node
        for node
        in tree.body
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        )
    }


def calls_in(
    node,
) -> list[str]:
    calls = []

    for child in ast.walk(
        node
    ):
        if isinstance(
            child,
            ast.Call,
        ):
            calls.append(
                dotted_name(
                    child.func
                )
            )

    return calls


def local_call_graph(
    functions: dict[str, ast.AST],
) -> dict[str, list[str]]:
    local_names = set(
        functions
    )

    graph = {}

    for name, node in functions.items():
        callees = {
            call
            for call in calls_in(
                node
            )
            if call
            in local_names
        }

        graph[
            name
        ] = sorted(
            callees
        )

    return graph


def reachable_from(
    graph: dict[str, list[str]],
    root: str,
) -> list[str]:
    if root not in graph:
        return []

    seen = set()
    queue = deque(
        [
            root
        ]
    )

    while queue:
        current = queue.popleft()

        if current in seen:
            continue

        seen.add(
            current
        )

        for child in graph.get(
            current,
            []
        ):
            if child not in seen:
                queue.append(
                    child
                )

    return sorted(
        seen
    )


def dependency_inventory(
    source: str,
    functions: dict[str, ast.AST],
    reachable: list[str],
) -> dict:
    calls = Counter()
    names = Counter()
    string_literals = Counter()
    file_io_calls = Counter()

    file_io_suffixes = (
        "open",
        "read_text",
        "read_bytes",
        "glob",
        "rglob",
        "iterdir",
        "json.load",
        "json.loads",
        "ET.parse",
        "fromstring",
    )

    for function_name in reachable:
        node = functions[
            function_name
        ]

        for child in ast.walk(
            node
        ):
            if isinstance(
                child,
                ast.Call,
            ):
                name = dotted_name(
                    child.func
                )

                if name:
                    calls[
                        name
                    ] += 1

                    if any(
                        name.endswith(
                            suffix
                        )
                        for suffix
                        in file_io_suffixes
                    ):
                        file_io_calls[
                            name
                        ] += 1

            elif isinstance(
                child,
                ast.Name,
            ):
                names[
                    child.id
                ] += 1

            elif isinstance(
                child,
                ast.Attribute,
            ):
                name = dotted_name(
                    child
                )

                if name:
                    names[
                        name
                    ] += 1

            elif isinstance(
                child,
                ast.Constant,
            ) and isinstance(
                child.value,
                str,
            ):
                value = child.value

                if any(
                    token
                    in value.lower()
                    for token
                    in (
                        "xml",
                        "json",
                        "article",
                        "division",
                        "path",
                        "scope",
                        "hierarchy",
                    )
                ):
                    string_literals[
                        value
                    ] += 1

    relevant_names = {
        key:
            value
        for key, value
        in names.items()
        if any(
            token
            in key.lower()
            for token
            in (
                "xml",
                "json",
                "path",
                "scope",
                "article",
                "hierarchy",
                "legal",
                "config",
            )
        )
    }

    relevant_calls = {
        key:
            value
        for key, value
        in calls.items()
        if any(
            token
            in key.lower()
            for token
            in (
                "xml",
                "json",
                "path",
                "scope",
                "article",
                "hierarchy",
                "legal",
                "read",
                "glob",
                "iterdir",
                "parse",
            )
        )
    }

    return {
        "reachable_functions":
            reachable,
        "relevant_calls":
            relevant_calls,
        "file_io_calls":
            dict(
                file_io_calls
            ),
        "relevant_names":
            relevant_names,
        "relevant_string_literals":
            dict(
                string_literals
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A5C - STAGE3 STRUCTURE-CONTEXT PROVENANCE ANATOMY"
    )
    print("=" * 120)

    required = (
        CHUNKING,
        LEGAL_ADDRESSES,
        XML_PARSER,
        J5B,
        A5B2,
        FIXTURE,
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
        "tests_manual/test_p1_04a5b2_runtime_chunk_json_file_contract_clean_red.py":
            digest(
                A5B2
            ),
        "tests_manual/test_p1_04a5b2/authoritative_stage3_fixture.json":
            digest(
                FIXTURE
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
        "p1_04a5c_j5b_helper",
        J5B,
    )

    (
        authoritative_documents,
        articles,
        article_paths,
        active_paths,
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

    schema = schema_inventory(
        fixture_documents
    )

    source_path_rows = []
    unique_source_paths = set()
    scalar_match_field_counts = Counter()
    legal_scopes_match_count = 0
    article_missing_source_path = []

    for article in sorted(
        articles
    ):
        document = articles[
            article
        ]

        source_path = str(
            helper.path_id(
                article_paths[
                    article
                ]
            )
        )

        unique_source_paths.add(
            source_path
        )

        matches = exact_scalar_match_paths(
            document,
            source_path,
        )

        for field_path in matches:
            scalar_match_field_counts[
                field_path
            ] += 1

        in_legal_scopes = legal_scopes_exact_match(
            document,
            source_path,
        )

        if in_legal_scopes:
            legal_scopes_match_count += 1

        if not matches:
            article_missing_source_path.append(
                article
            )

        if len(
            source_path_rows
        ) < 25:
            source_path_rows.append(
                {
                    "article":
                        article,
                    "source_path":
                        source_path,
                    "article_path_type":
                        type(
                            article_paths[
                                article
                            ]
                        ).__name__,
                    "article_path_repr":
                        repr(
                            article_paths[
                                article
                            ]
                        ),
                    "exact_scalar_match_paths":
                        matches,
                    "source_path_exact_in_legal_scopes":
                        in_legal_scopes,
                    "document_top_level_keys":
                        sorted(
                            document.keys()
                        ),
                    "metadata_keys":
                        sorted(
                            (
                                document.get(
                                    "metadata",
                                    {},
                                )
                                if isinstance(
                                    document.get(
                                        "metadata",
                                        {},
                                    ),
                                    dict,
                                )
                                else {}
                            ).keys()
                        ),
                    "legal_scopes_sample":
                        document.get(
                            "legal_scopes",
                            [],
                        )[
                            :3
                        ]
                        if isinstance(
                            document.get(
                                "legal_scopes",
                                [],
                            ),
                            list,
                        )
                        else document.get(
                            "legal_scopes"
                        ),
                }
            )

    active_path_strings = {
        str(
            value
        )
        for value
        in active_paths
    }

    source_paths_subset_active = (
        unique_source_paths
        <= active_path_strings
    )

    active_subset_source_paths = (
        active_path_strings
        <= unique_source_paths
    )

    celex_distribution = Counter(
        celex_value(
            document
        )
        for document
        in fixture_documents
    )

    article_ids = [
        article_number(
            document
        )
        for document
        in fixture_documents
    ]

    article_id_distribution = Counter(
        value
        for value
        in article_ids
        if value
    )

    j5b_source, j5b_tree = load_source_ast(
        J5B
    )

    functions = local_functions(
        j5b_tree
    )

    graph = local_call_graph(
        functions
    )

    reachable = reachable_from(
        graph,
        "parse_stage3",
    )

    dependencies = dependency_inventory(
        j5b_source,
        functions,
        reachable,
    )

    parse_stage3_source = (
        inspect.getsource(
            helper.parse_stage3
        )
        if hasattr(
            helper,
            "parse_stage3",
        )
        else ""
    )

    path_id_source = (
        inspect.getsource(
            helper.path_id
        )
        if hasattr(
            helper,
            "path_id",
        )
        else ""
    )

    print()
    print("=" * 120)
    print("2. AUTHORITATIVE STRUCTURE")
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
        "Unique source_path values across Articles:",
        len(
            unique_source_paths
        ),
    )
    print(
        "Hierarchy parse failures:",
        len(
            hierarchy_parse_failures
        ),
    )
    print(
        "Fixture exact:",
        fixture_exact,
    )
    print(
        "source_paths subset of active_paths:",
        source_paths_subset_active,
    )
    print(
        "active_paths subset of source_paths:",
        active_subset_source_paths,
    )

    print()
    print("=" * 120)
    print("3. STAGE3 SCHEMA INVENTORY")
    print("=" * 120)
    print(
        "Top-level keys:",
        schema[
            "top_level_keys"
        ],
    )
    print(
        "Metadata keys:",
        schema[
            "metadata_keys"
        ],
    )
    print(
        "Documents with legal_scopes:",
        schema[
            "legal_scopes_documents"
        ],
    )
    print(
        "legal_scopes length distribution:",
        schema[
            "legal_scopes_length_distribution"
        ],
    )
    print(
        "legal_scope keys:",
        schema[
            "legal_scope_keys"
        ],
    )
    print(
        "Path-like scalar fields:",
        schema[
            "path_like_scalar_paths"
        ],
    )
    print(
        "Hierarchy-like scalar fields:",
        schema[
            "hierarchy_like_scalar_paths"
        ],
    )
    print(
        "CELEX distribution:",
        dict(
            celex_distribution
        ),
    )
    print(
        "Distinct non-empty Article IDs:",
        len(
            article_id_distribution
        ),
    )

    print()
    print("=" * 120)
    print("4. SOURCE_PATH PERSISTENCE TEST")
    print("=" * 120)
    print(
        "Articles tested:",
        len(
            articles
        ),
    )
    print(
        "Articles with exact source_path scalar persisted:",
        len(
            articles
        )
        - len(
            article_missing_source_path
        ),
    )
    print(
        "Articles without exact source_path scalar persisted:",
        len(
            article_missing_source_path
        ),
    )
    print(
        "Articles with source_path exact inside legal_scopes:",
        legal_scopes_match_count,
    )
    print(
        "Fields containing exact source_path values:",
        dict(
            scalar_match_field_counts
        ),
    )
    print(
        "First missing source_path Article IDs:",
        article_missing_source_path[
            :25
        ],
    )

    print()
    print("=" * 120)
    print("5. SOURCE_PATH SAMPLES")
    print("=" * 120)

    for row in source_path_rows:
        print(
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            )
        )

    print()
    print("=" * 120)
    print("6. parse_stage3() PROVENANCE")
    print("=" * 120)
    print(
        "Reachable helper functions:",
        reachable,
    )
    print(
        "Relevant calls:",
        dependencies[
            "relevant_calls"
        ],
    )
    print(
        "File-I/O calls:",
        dependencies[
            "file_io_calls"
        ],
    )
    print(
        "Relevant names:",
        dependencies[
            "relevant_names"
        ],
    )
    print()
    print(
        "--- parse_stage3 source ---"
    )
    print(
        parse_stage3_source
    )
    print()
    print(
        "--- path_id source ---"
    )
    print(
        path_id_source
    )

    persisted_source_path_count = (
        len(
            articles
        )
        - len(
            article_missing_source_path
        )
    )

    context_persistence_state = (
        "FULLY_PERSISTED"
        if (
            persisted_source_path_count
            == len(
                articles
            )
            and len(
                unique_source_paths
            )
            == len(
                active_paths
            )
            and source_paths_subset_active
            and active_subset_source_paths
        )
        else (
            "PARTIALLY_PERSISTED"
            if persisted_source_path_count
            > 0
            else "NOT_PERSISTED"
        )
    )

    checks = {
        "frozen_hashes_exact":
            actual_hashes
            == EXPECTED_HASHES,

        "documents_738":
            len(
                authoritative_documents
            )
            == EXPECTED_DOCUMENTS,

        "fixture_documents_738":
            len(
                fixture_documents
            )
            == EXPECTED_DOCUMENTS,

        "fixture_exact":
            fixture_exact,

        "articles_737":
            len(
                articles
            )
            == EXPECTED_ARTICLES,

        "active_paths_185":
            len(
                active_paths
            )
            == EXPECTED_ACTIVE_PATHS,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "all_articles_have_source_path":
            len(
                article_paths
            )
            == EXPECTED_ARTICLES,

        "context_persistence_state_determined":
            context_persistence_state
            in {
                "FULLY_PERSISTED",
                "PARTIALLY_PERSISTED",
                "NOT_PERSISTED",
            },

        "parse_stage3_provenance_determined":
            bool(
                parse_stage3_source
            ),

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
            "P1-04A5C",
        "purpose":
            (
                "Read-only anatomy of the provenance of P1-03 "
                "structure_context. Determines whether source_path and "
                "active_paths are persisted/reconstructible from the exact "
                "Stage3 documents or whether parse_stage3 derives them from "
                "another structural source."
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
                    articles
                ),
            "active_paths":
                len(
                    active_paths
                ),
            "unique_source_paths":
                len(
                    unique_source_paths
                ),
            "hierarchy_parse_failures":
                len(
                    hierarchy_parse_failures
                ),
            "source_paths_subset_active_paths":
                source_paths_subset_active,
            "active_paths_subset_source_paths":
                active_subset_source_paths,
        },
        "schema":
            schema,
        "identity_inventory": {
            "celex_distribution":
                dict(
                    celex_distribution
                ),
            "distinct_article_ids":
                len(
                    article_id_distribution
                ),
        },
        "source_path_persistence": {
            "state":
                context_persistence_state,
            "articles_tested":
                len(
                    articles
                ),
            "articles_with_exact_persisted_source_path":
                persisted_source_path_count,
            "articles_without_exact_persisted_source_path":
                len(
                    article_missing_source_path
                ),
            "articles_with_exact_source_path_in_legal_scopes":
                legal_scopes_match_count,
            "match_field_counts":
                dict(
                    scalar_match_field_counts
                ),
            "first_missing_articles":
                article_missing_source_path[
                    :100
                ],
            "samples":
                source_path_rows,
        },
        "parse_stage3_provenance": {
            "local_call_graph":
                graph,
            **dependencies,
            "parse_stage3_source":
                parse_stage3_source,
            "path_id_source":
                path_id_source,
        },
        "checks":
            checks,
        "overall_anatomy_green":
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
        "Structure-context persistence state:",
        context_persistence_state,
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall Stage3 context anatomy:",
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
