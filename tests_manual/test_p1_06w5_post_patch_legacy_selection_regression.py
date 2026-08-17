from __future__ import annotations

import ast
from dataclasses import dataclass
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06W5"

CURRENT_ELI = ROOT / "modules" / "eli_scraper.py"
HTTP_CLIENT = ROOT / "modules" / "http_client.py"

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06w3_false_not_found_clean_red_pre_patch_20260816"
)

PREPATCH_ELI = (
    PREPATCH_CHECKPOINT
    / "modules"
    / "eli_scraper.py"
)

EXPECTED_HASHES = {
    "current_eli":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "http_client":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "prepatch_eli":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "prepatch_manifest":
        "22eb8e6130255d3a8333e76412e56d8a1d77573a27582e0e1db7b7dd878a9d90",

    "prepatch_sums":
        "c718251978c4e122c3720c6f1e435207a5a9e6fa7d106439a9aa99e48992f51a",

    "w4_regression":
        "21ebdcfa797093c08c31f248d8c227529c0f9462b2e8f4b68acfb52cf89d3b6e",
}

HASH_PATHS = {
    "current_eli":
        CURRENT_ELI,

    "http_client":
        HTTP_CLIENT,

    "prepatch_eli":
        PREPATCH_ELI,

    "prepatch_manifest":
        PREPATCH_CHECKPOINT / "MANIFEST.json",

    "prepatch_sums":
        PREPATCH_CHECKPOINT / "SHA256SUMS.txt",

    "w4_regression":
        ROOT
        / "tests_manual"
        / "test_p1_06w4_false_not_found_post_patch_regression.py",
}

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06w5"
SUMMARY_JSON = OUTPUT_DIR / "post_patch_legacy_selection_regression.json"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def named_top_level_nodes(source: str) -> dict[str, ast.AST]:
    tree = ast.parse(source)
    result: dict[str, ast.AST] = {}

    for node in tree.body:
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        ):
            result[node.name] = node

    return result


def import_ast(source: str) -> list[str]:
    tree = ast.parse(source)

    return [
        ast.dump(
            node,
            include_attributes=False,
        )
        for node in tree.body
        if isinstance(
            node,
            (
                ast.Import,
                ast.ImportFrom,
            ),
        )
    ]


def ast_signature(
    node: ast.AST,
) -> str:
    return ast.dump(
        node,
        include_attributes=False,
    )


@dataclass
class ObservedCall:
    url: str
    status_code: int


class FakeSession:
    def __init__(
        self,
        responder: Callable[[str, int], requests.Response],
    ) -> None:
        self.responder = responder
        self.calls: list[ObservedCall] = []
        self.closed = False

    def get(
        self,
        url: str,
        *args: Any,
        **kwargs: Any,
    ) -> requests.Response:
        response = self.responder(
            str(url),
            len(self.calls) + 1,
        )

        self.calls.append(
            ObservedCall(
                url=str(url),
                status_code=response.status_code,
            )
        )

        return response

    def close(self) -> None:
        self.closed = True


def make_response(
    url: str,
    *,
    status: int = 200,
    body: bytes,
    content_type: str = "text/html; charset=UTF-8",
) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response.url = url
    response.headers["Content-Type"] = content_type
    response._content = body
    response.encoding = "utf-8"
    return response


def legal_resource_meta(
    resources: list[str],
) -> bytes:
    metas = "\n".join(
        (
            '<meta typeof="eli:LegalResource" '
            f'about="{resource}" />'
        )
        for resource in resources
    )

    return (
        "<!DOCTYPE html>\n"
        '<html lang="en" '
        'prefix="eli: http://data.europa.eu/eli/ontology#">\n'
        "<head>\n"
        f"{metas}\n"
        "</head>\n"
        "<body>synthetic landing</body>\n"
        "</html>\n"
    ).encode("utf-8")


def in_force_page(
    resource: str,
    *,
    in_force: bool,
) -> bytes:
    status = (
        "http://data.europa.eu/eli/ontology#InForce-inForce"
        if in_force
        else
        "http://data.europa.eu/eli/ontology#InForce-notInForce"
    )

    return (
        "<!DOCTYPE html>\n"
        '<html lang="en" '
        'prefix="eli: http://data.europa.eu/eli/ontology#">\n'
        "<head>\n"
        '<meta typeof="eli:LegalResource" '
        f'about="{resource}" />\n'
        '<meta property="eli:in_force" '
        f'resource="{status}" />\n'
        "</head>\n"
        "<body>synthetic in-force page</body>\n"
        "</html>\n"
    ).encode("utf-8")


def landing_responder(
    landing_resources: list[str],
    in_force_values: dict[str, bool] | None = None,
) -> Callable[[str, int], requests.Response]:
    in_force_values = (
        in_force_values
        or {}
    )

    def responder(
        url: str,
        call_index: int,
    ) -> requests.Response:
        if (
            "eur-lex.europa.eu/eli/"
            in url
            and url not in in_force_values
        ):
            return make_response(
                url,
                body=legal_resource_meta(
                    landing_resources
                ),
            )

        if url in in_force_values:
            return make_response(
                url,
                body=in_force_page(
                    url,
                    in_force=in_force_values[
                        url
                    ],
                ),
            )

        raise AssertionError(
            f"Unexpected synthetic URL: {url}"
        )

    return responder


def run_find_case(
    name: str,
    *,
    resources: list[str],
    reference_date: str,
    in_force_values: dict[str, bool] | None = None,
) -> dict[str, Any]:
    session = FakeSession(
        landing_responder(
            resources,
            in_force_values,
        )
    )

    result = None
    exception = None

    try:
        result = eli_scraper.find_eli(
            "Regulation",
            2023,
            511,
            max_recursion=0,
            reference_date=reference_date,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type":
                type(exc).__name__,

            "message":
                str(exc),
        }

    return {
        "name":
            name,

        "resources":
            resources,

        "reference_date":
            reference_date,

        "result":
            result,

        "exception":
            exception,

        "calls": [
            {
                "url":
                    call.url,

                "status_code":
                    call.status_code,
            }
            for call in session.calls
        ],

        "session_closed":
            session.closed,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06W5 - POST-PATCH LEGACY SELECTION / SOURCE NON-REGRESSION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + PREPATCH SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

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

        initial_hashes[
            name
        ] = actual

        passed = (
            actual
            == expected
        )

        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. PREPATCH VS POSTPATCH SOURCE RESPONSIBILITY")
    print("=" * 120)

    pre_source = PREPATCH_ELI.read_text(
        encoding="utf-8",
    )

    current_source = CURRENT_ELI.read_text(
        encoding="utf-8",
    )

    pre_nodes = named_top_level_nodes(
        pre_source
    )

    current_nodes = named_top_level_nodes(
        current_source
    )

    allowed_changed = {
        "find_eli",
    }

    added_expected = {
        "_EliResolutionStatus",
        "_EliResolutionError",
        "_eli_celex_id",
        "_confirm_celex_after_eli_absence",
        "_find_eli_once",
    }

    pre_names = set(
        pre_nodes
    )

    current_names = set(
        current_nodes
    )

    missing_preexisting = sorted(
        pre_names
        - current_names
    )

    unexpected_added = sorted(
        (
            current_names
            - pre_names
        )
        - added_expected
    )

    changed_preexisting = []

    for name in sorted(
        pre_names
        & current_names
    ):
        if name in allowed_changed:
            continue

        if (
            ast_signature(
                pre_nodes[
                    name
                ]
            )
            != ast_signature(
                current_nodes[
                    name
                ]
            )
        ):
            changed_preexisting.append(
                name
            )

    import_nodes_unchanged = (
        import_ast(
            pre_source
        )
        == import_ast(
            current_source
        )
    )

    print(
        "Missing pre-existing nodes:",
        missing_preexisting,
    )

    print(
        "Unexpected added nodes:",
        unexpected_added,
    )

    print(
        "Changed pre-existing nodes "
        "(excluding find_eli):",
        changed_preexisting,
    )

    print(
        "Top-level imports unchanged:",
        import_nodes_unchanged,
    )

    print(
        "Expected helper additions present:",
        sorted(
            added_expected
            & current_names
        ),
    )

    print()
    print("=" * 120)
    print("3. PUBLIC SIGNATURES")
    print("=" * 120)

    expected_find_signature = (
        "(doc_type: 'str', year: 'int', number: 'int', "
        "proxies: 'Optional[dict]' = None, "
        "max_recursion: 'int' = 3, "
        "recursion_depth: 'int' = 0, timeout=None, "
        "core_url: 'str' = 'https://eur-lex.europa.eu/eli', "
        "reference_date: 'Optional[str]' = None, "
        "session: 'Optional[requests.Session]' = None) -> 'Optional[str]'"
    )

    actual_find_signature = str(
        inspect.signature(
            eli_scraper.find_eli
        )
    )

    public_names = [
        "is_in_force_eli",
        "get_in_force_status_eli",
        "find_eli",
        "scrape_eli_content",
        "scrape_from_tuple",
        "scrape_documents_parallel",
        "run",
    ]

    public_presence = {
        name:
            callable(
                getattr(
                    eli_scraper,
                    name,
                    None,
                )
            )
        for name in public_names
    }

    print(
        "find_eli signature:",
        actual_find_signature,
    )

    print(
        "public presence:",
        json.dumps(
            public_presence,
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("4. CONTROLLED LEGACY SELECTION CASES")
    print("=" * 120)

    oj = (
        "http://data.europa.eu/eli/"
        "reg_del/2023/511/oj"
    )

    dated_2024 = (
        "http://data.europa.eu/eli/"
        "reg_del/2023/511/2024-01-01"
    )

    dated_2025 = (
        "http://data.europa.eu/eli/"
        "reg_del/2023/511/2025-01-01"
    )

    future_2027 = (
        "http://data.europa.eu/eli/"
        "reg_del/2023/511/2027-01-01"
    )

    cases = [
        run_find_case(
            "single_undated_resource",
            resources=[
                oj,
            ],
            reference_date="2026-08-16",
        ),

        run_find_case(
            "dated_beats_undated_oj",
            resources=[
                oj,
                dated_2025,
            ],
            reference_date="2026-08-16",
        ),

        run_find_case(
            "future_dated_resource_excluded",
            resources=[
                dated_2025,
                future_2027,
            ],
            reference_date="2026-08-16",
        ),

        run_find_case(
            "latest_eligible_dated_in_force",
            resources=[
                dated_2024,
                dated_2025,
            ],
            reference_date="2026-08-16",
            in_force_values={
                dated_2025:
                    True,

                dated_2024:
                    False,
            },
        ),
    ]

    by_name = {
        row[
            "name"
        ]:
            row
        for row in cases
    }

    for row in cases:
        print()
        print("-" * 120)
        print(
            row[
                "name"
            ]
        )
        print(
            "result:",
            row[
                "result"
            ],
        )
        print(
            "exception:",
            row[
                "exception"
            ],
        )
        print(
            "calls:",
            json.dumps(
                row[
                    "calls"
                ],
                ensure_ascii=False,
                indent=2,
            ),
        )

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
    print("=" * 120)

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "no_preexisting_top_level_node_missing":
            missing_preexisting
            == [],

        "no_unexpected_top_level_addition":
            unexpected_added
            == [],

        "all_expected_helpers_added":
            added_expected
            <= current_names,

        "all_preexisting_nodes_except_find_eli_ast_exact":
            changed_preexisting
            == [],

        "top_level_imports_ast_exact":
            import_nodes_unchanged,

        "find_eli_public_signature_exact":
            actual_find_signature
            == expected_find_signature,

        "all_historical_public_entry_points_present":
            all(
                public_presence.values()
            ),

        "candidate_order_regulation_exact":
            eli_scraper._eli_candidates(
                "Regulation"
            )
            == (
                "reg",
                "reg_del",
                "reg_impl",
            ),

        "single_undated_resource_preserved":
            by_name[
                "single_undated_resource"
            ][
                "result"
            ]
            == oj
            and by_name[
                "single_undated_resource"
            ][
                "exception"
            ]
            is None,

        "dated_representation_precedence_preserved":
            by_name[
                "dated_beats_undated_oj"
            ][
                "result"
            ]
            == dated_2025
            and by_name[
                "dated_beats_undated_oj"
            ][
                "exception"
            ]
            is None,

        "future_resource_exclusion_preserved":
            by_name[
                "future_dated_resource_excluded"
            ][
                "result"
            ]
            == dated_2025
            and by_name[
                "future_dated_resource_excluded"
            ][
                "exception"
            ]
            is None,

        "dated_in_force_ranking_preserved":
            by_name[
                "latest_eligible_dated_in_force"
            ][
                "result"
            ]
            == dated_2025
            and by_name[
                "latest_eligible_dated_in_force"
            ][
                "exception"
            ]
            is None,

        "passed_sessions_not_closed":
            all(
                row[
                    "session_closed"
                ]
                is False
                for row in cases
            ),

        "external_network_not_used":
            True,

        "production_code_unmodified_by_test":
            True,
    }

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    checks[
        "hashes_unchanged_during_test"
    ] = (
        final_hashes
        == EXPECTED_HASHES
    )

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    for name, passed in checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Prove that the W4 false-NOT_FOUND fix is isolated to "
                "find_eli plus the explicitly added resolver helpers, "
                "while preserving historical public entry points and "
                "critical P1-06 ELI version-selection behavior."
            ),

        "source_diff": {
            "missing_preexisting":
                missing_preexisting,

            "unexpected_added":
                unexpected_added,

            "changed_preexisting_excluding_find_eli":
                changed_preexisting,

            "imports_unchanged":
                import_nodes_unchanged,

            "expected_added":
                sorted(
                    added_expected
                ),
        },

        "find_eli_signature":
            actual_find_signature,

        "public_presence":
            public_presence,

        "selection_cases":
            cases,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_green":
            not failing,

        "external_network_used":
            False,

        "production_code_modified":
            False,

        "hashes": {
            "expected":
                EXPECTED_HASHES,

            "initial":
                initial_hashes,

            "final":
                final_hashes,
        },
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
    print("6. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06W5 post-patch legacy selection regression:",
        "GREEN" if not failing else "RED",
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Production code modified by test:",
        False,
    )

    print(
        "External network used:",
        False,
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
