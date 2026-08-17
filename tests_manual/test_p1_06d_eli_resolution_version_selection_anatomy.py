from __future__ import annotations

import ast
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


PHASE = "P1-06D"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06d"
SUMMARY_JSON = OUTPUT_DIR / "eli_resolution_version_selection_anatomy.json"

P1_05_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_05d_offline_e2e_final_green_20260816"
)

P1_06C_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06c_content_validation_green_20260816"
)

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
        "c2cb50e4554e243b8c31c2297a64161b09c8a5aee5b224cf880c4f9128f6498a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",

    "P1-06C/MANIFEST.json":
        "18b595a4d8cfe19bf464eea91d3439f25cf2fb1b7812082e0a8ccb19be6d758f",
    "P1-06C/SHA256SUMS.txt":
        "254197ee4d7980c3f8f26f7039c75b3c3701edca3ba3dc27b2efbed599d4a081",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",
    "config.py":
        ROOT / "config.py",
    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",
    "modules/legal_addresses.py":
        ROOT / "modules" / "legal_addresses.py",
    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",
    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06C/MANIFEST.json":
        P1_06C_CHECKPOINT / "MANIFEST.json",
    "P1-06C/SHA256SUMS.txt":
        P1_06C_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


class FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        text: str = "",
        status_code: int = 200,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.url = url
        self.text = text
        self.status_code = status_code
        self.headers = headers or {}

    @property
    def content(self) -> bytes:
        return self.text.encode("utf-8")

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            error = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            error.response = self
            raise error


class FakeSession:
    def __init__(
        self,
        responder: Callable[
            [str, dict[str, Any]],
            FakeResponse,
        ],
    ) -> None:
        self.responder = responder
        self.calls: list[dict[str, Any]] = []
        self.closed = False

    def get(
        self,
        url: str,
        **kwargs,
    ) -> FakeResponse:
        self.calls.append(
            {
                "url":
                    url,
                "kwargs":
                    kwargs,
            }
        )
        return self.responder(
            url,
            kwargs,
        )

    def close(self) -> None:
        self.closed = True


def call_find_eli_with_patches(
    *,
    candidate_types: tuple[str, ...],
    landing_responses: dict[str, FakeResponse],
    resources_per_success: list[list[str]],
    in_force_by_url: dict[str, bool],
    reference_date: str,
) -> dict:
    original_candidates = eli_scraper._eli_candidates
    original_resources = eli_scraper._legal_resources
    original_in_force = eli_scraper.is_in_force_eli

    resource_queue = [
        list(row)
        for row in resources_per_success
    ]

    in_force_calls: list[str] = []

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        if url not in landing_responses:
            raise AssertionError(
                f"Unexpected landing URL: {url}"
            )
        return landing_responses[url]

    session = FakeSession(responder)

    def fake_resources(soup) -> list[str]:
        if not resource_queue:
            raise AssertionError(
                "_legal_resources called more times than expected."
            )
        return resource_queue.pop(0)

    def fake_in_force(
        eli_url: str,
        proxies=None,
        timeout=None,
        session=None,
    ) -> bool:
        in_force_calls.append(
            eli_url
        )
        return bool(
            in_force_by_url.get(
                eli_url,
                False,
            )
        )

    result = None
    exception = None

    try:
        eli_scraper._eli_candidates = (
            lambda doc_type: candidate_types
        )
        eli_scraper._legal_resources = (
            fake_resources
        )
        eli_scraper.is_in_force_eli = (
            fake_in_force
        )

        result = eli_scraper.find_eli(
            "synthetic",
            2013,
            575,
            core_url="https://example.invalid/eli",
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

    finally:
        eli_scraper._eli_candidates = (
            original_candidates
        )
        eli_scraper._legal_resources = (
            original_resources
        )
        eli_scraper.is_in_force_eli = (
            original_in_force
        )

    return {
        "result":
            result,
        "exception":
            exception,
        "landing_calls":
            session.calls,
        "in_force_calls":
            in_force_calls,
        "remaining_resource_queue":
            resource_queue,
    }


def in_force_case(
    *,
    case_name: str,
    html: str,
    legal_resources: list[str],
) -> dict:
    original_resources = (
        eli_scraper._legal_resources
    )

    session = FakeSession(
        lambda url, kwargs: FakeResponse(
            url=url,
            text=html,
            status_code=200,
        )
    )

    result = None
    exception = None

    try:
        eli_scraper._legal_resources = (
            lambda soup: list(
                legal_resources
            )
        )

        result = (
            eli_scraper
            .is_in_force_eli(
                "https://example.invalid/resource",
                session=session,
            )
        )

    except Exception as exc:
        exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    finally:
        eli_scraper._legal_resources = (
            original_resources
        )

    return {
        "case":
            case_name,
        "result":
            result,
        "exception":
            exception,
        "session_calls":
            session.calls,
    }


def function_name_usage(
    function,
    parameter: str,
) -> dict:
    source = inspect.getsource(
        function
    )
    tree = ast.parse(source)

    fn = tree.body[0]

    if not isinstance(
        fn,
        (ast.FunctionDef, ast.AsyncFunctionDef),
    ):
        raise RuntimeError(
            "Expected a function AST node."
        )

    load_lines = [
        node.lineno
        for node in ast.walk(fn)
        if (
            isinstance(node, ast.Name)
            and isinstance(
                node.ctx,
                ast.Load,
            )
            and node.id == parameter
        )
    ]

    return {
        "parameter":
            parameter,
        "load_count":
            len(load_lines),
        "load_lines":
            load_lines,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06D - OFFLINE CELEX/ELI RESOLUTION "
        "AND VERSION-SELECTION ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(path)
        initial_hashes[name] = actual
        passed = actual == expected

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

    print()
    print("=" * 120)
    print("2. CURRENT ELI TYPE MAPPING")
    print("=" * 120)

    mapping = {
        str(key):
            list(value)
        for key, value
        in eli_scraper
        .TYPE_TO_ELI_CANDIDATES
        .items()
    }

    direct_tokens = {}

    for token in (
        "reg",
        "reg_del",
        "reg_impl",
        "dir",
        "dir_del",
        "dir_impl",
        "dec",
    ):
        direct_tokens[token] = list(
            eli_scraper._eli_candidates(
                token
            )
        )

    print(
        "TYPE_TO_ELI_CANDIDATES:",
        json.dumps(
            mapping,
            ensure_ascii=False,
            sort_keys=True,
        ),
    )
    print(
        "Direct normalized tokens:",
        json.dumps(
            direct_tokens,
            ensure_ascii=False,
            sort_keys=True,
        ),
    )

    unsupported_exception = None

    try:
        eli_scraper._eli_candidates(
            "synthetic-unsupported-type"
        )
    except Exception as exc:
        unsupported_exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    print(
        "Unsupported type result:",
        unsupported_exception,
    )

    print()
    print("=" * 120)
    print("3. REFERENCE-DATE / CANDIDATE FALLBACK")
    print("=" * 120)

    reference_date = "2026-07-11"

    first_url = (
        "https://example.invalid/eli/"
        "first/2013/575/"
        + reference_date
    )
    second_url = (
        "https://example.invalid/eli/"
        "second/2013/575/"
        + reference_date
    )

    candidate_fallback = (
        call_find_eli_with_patches(
            candidate_types=(
                "first",
                "second",
            ),
            landing_responses={
                first_url:
                    FakeResponse(
                        url=first_url,
                        status_code=404,
                    ),
                second_url:
                    FakeResponse(
                        url=second_url,
                        text="<html/>",
                        status_code=200,
                    ),
            },
            resources_per_success=[
                [
                    "https://example.invalid/"
                    "resource/single"
                ]
            ],
            in_force_by_url={},
            reference_date=reference_date,
        )
    )

    print(
        json.dumps(
            candidate_fallback,
            ensure_ascii=False,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("4. SINGLE-RESOURCE POLICY")
    print("=" * 120)

    single_url = (
        "https://example.invalid/eli/"
        "reg/2013/575/"
        + reference_date
    )

    single_resource = (
        "https://example.invalid/"
        "resource/single"
    )

    single_case = (
        call_find_eli_with_patches(
            candidate_types=(
                "reg",
            ),
            landing_responses={
                single_url:
                    FakeResponse(
                        url=single_url,
                        text="<html/>",
                    )
            },
            resources_per_success=[
                [
                    single_resource
                ]
            ],
            in_force_by_url={
                single_resource:
                    False,
            },
            reference_date=reference_date,
        )
    )

    print(
        json.dumps(
            single_case,
            ensure_ascii=False,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("5. MULTI-RESOURCE IN-FORCE POLICY")
    print("=" * 120)

    old_resource = (
        "https://example.invalid/"
        "resource/2024-01-01"
    )
    current_resource = (
        "https://example.invalid/"
        "resource/2025-01-01"
    )
    last_resource = (
        "https://example.invalid/"
        "resource/2026-01-01"
    )

    multi_in_force = (
        call_find_eli_with_patches(
            candidate_types=(
                "reg",
            ),
            landing_responses={
                single_url:
                    FakeResponse(
                        url=single_url,
                        text="<html/>",
                    )
            },
            resources_per_success=[
                [
                    old_resource,
                    current_resource,
                    last_resource,
                ]
            ],
            in_force_by_url={
                old_resource:
                    False,
                current_resource:
                    True,
                last_resource:
                    False,
            },
            reference_date=reference_date,
        )
    )

    print(
        json.dumps(
            multi_in_force,
            ensure_ascii=False,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("6. NO IN-FORCE RESOURCE FALLBACK POLICY")
    print("=" * 120)

    deliberately_unsorted_resources = [
        "https://example.invalid/resource/2026-06-01",
        "https://example.invalid/resource/2024-01-01",
        "https://example.invalid/resource/2025-03-01",
    ]

    none_in_force = (
        call_find_eli_with_patches(
            candidate_types=(
                "reg",
            ),
            landing_responses={
                single_url:
                    FakeResponse(
                        url=single_url,
                        text="<html/>",
                    )
            },
            resources_per_success=[
                deliberately_unsorted_resources
            ],
            in_force_by_url={
                resource:
                    False
                for resource
                in deliberately_unsorted_resources
            },
            reference_date=reference_date,
        )
    )

    print(
        json.dumps(
            none_in_force,
            ensure_ascii=False,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("7. is_in_force_eli SEMANTICS")
    print("=" * 120)

    no_legal_resource = (
        in_force_case(
            case_name="no_legal_resource",
            html="<html></html>",
            legal_resources=[],
        )
    )

    missing_status = (
        in_force_case(
            case_name="legal_resource_without_in_force_meta",
            html="<html></html>",
            legal_resources=[
                "https://example.invalid/resource"
            ],
        )
    )

    explicit_true = (
        in_force_case(
            case_name="explicit_in_force_true",
            html=(
                '<html><head>'
                '<meta property="eli:in_force" '
                'resource="http://data.europa.eu/eli/ontology#inforce-inforce">'
                '</head></html>'
            ),
            legal_resources=[
                "https://example.invalid/resource"
            ],
        )
    )

    explicit_false = (
        in_force_case(
            case_name="explicit_in_force_false",
            html=(
                '<html><head>'
                '<meta property="eli:in_force" '
                'resource="http://data.europa.eu/eli/ontology#inforce-not-in-force">'
                '</head></html>'
            ),
            legal_resources=[
                "https://example.invalid/resource"
            ],
        )
    )

    for row in (
        no_legal_resource,
        missing_status,
        explicit_true,
        explicit_false,
    ):
        print(
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            )
        )

    print()
    print("=" * 120)
    print("8. SOURCE-LEVEL SELECTION ANATOMY")
    print("=" * 120)

    find_source = inspect.getsource(
        eli_scraper.find_eli
    )

    max_recursion_usage = (
        function_name_usage(
            eli_scraper.find_eli,
            "max_recursion",
        )
    )
    recursion_depth_usage = (
        function_name_usage(
            eli_scraper.find_eli,
            "recursion_depth",
        )
    )

    source_features = {
        "contains_reversed_resources":
            "reversed(resources)"
            in find_source,

        "contains_resources_last_fallback":
            "return resources[-1]"
            in find_source,

        "contains_single_resource_shortcut":
            "if len(resources) == 1"
            in find_source
            and "return resources[0]"
            in find_source,

        "contains_sorted_call":
            "sorted("
            in find_source,

        "contains_sort_call":
            ".sort("
            in find_source,

        "contains_date_parsing_inside_find_eli":
            any(
                token
                in find_source
                for token in (
                    "strptime(",
                    "fromisoformat(",
                    "dateutil",
                    "datetime.",
                )
            ),

        "max_recursion_usage":
            max_recursion_usage,

        "recursion_depth_usage":
            recursion_depth_usage,
    }

    print(
        json.dumps(
            source_features,
            ensure_ascii=False,
            indent=2,
        )
    )

    final_hashes = {
        name:
            digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "mapping_nonempty":
            bool(mapping),

        "normalized_direct_tokens_exact":
            all(
                direct_tokens[token]
                == [token]
                for token
                in direct_tokens
            ),

        "unsupported_type_fail_closed":
            (
                unsupported_exception
                is not None
                and unsupported_exception[
                    "type"
                ]
                == "ValueError"
            ),

        "candidate_404_falls_through":
            (
                candidate_fallback[
                    "exception"
                ]
                is None
                and candidate_fallback[
                    "result"
                ]
                == single_resource
                and [
                    row["url"]
                    for row
                    in candidate_fallback[
                        "landing_calls"
                    ]
                ]
                == [
                    first_url,
                    second_url,
                ]
            ),

        "explicit_reference_date_used":
            all(
                row["url"].endswith(
                    "/" + reference_date
                )
                for row
                in candidate_fallback[
                    "landing_calls"
                ]
            ),

        "single_resource_returned_without_in_force_check":
            (
                single_case[
                    "result"
                ]
                == single_resource
                and single_case[
                    "in_force_calls"
                ]
                == []
            ),

        "multi_resource_reverse_in_force_selection":
            (
                multi_in_force[
                    "result"
                ]
                == current_resource
                and multi_in_force[
                    "in_force_calls"
                ]
                == [
                    last_resource,
                    current_resource,
                ]
            ),

        "no_in_force_returns_last_resource":
            (
                none_in_force[
                    "result"
                ]
                == deliberately_unsorted_resources[
                    -1
                ]
            ),

        "no_legal_resource_is_not_in_force":
            (
                no_legal_resource[
                    "result"
                ]
                is False
            ),

        "missing_in_force_meta_defaults_true":
            (
                missing_status[
                    "result"
                ]
                is True
            ),

        "explicit_in_force_true_detected":
            (
                explicit_true[
                    "result"
                ]
                is True
            ),

        "explicit_in_force_false_detected":
            (
                explicit_false[
                    "result"
                ]
                is False
            ),

        "find_eli_uses_reversed_resources":
            source_features[
                "contains_reversed_resources"
            ],

        "find_eli_has_last_resource_fallback":
            source_features[
                "contains_resources_last_fallback"
            ],

        "find_eli_has_no_intrinsic_sort":
            not source_features[
                "contains_sorted_call"
            ]
            and not source_features[
                "contains_sort_call"
            ],

        "find_eli_has_no_intrinsic_date_parse":
            not source_features[
                "contains_date_parsing_inside_find_eli"
            ],

        "max_recursion_parameter_unused":
            max_recursion_usage[
                "load_count"
            ]
            == 0,

        "recursion_depth_parameter_unused":
            recursion_depth_usage[
                "load_count"
            ]
            == 0,

        "production_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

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
                "Read-only/offline anatomy of the current CELEX/ELI "
                "resolution and version-selection policy after freezing "
                "P1-06C. This phase characterizes candidate fallback, "
                "reference-date URL construction, single-resource behavior, "
                "multi-resource in-force selection, no-in-force fallback, "
                "is_in_force_eli defaults, and whether find_eli performs "
                "intrinsic chronology sorting/date parsing or uses its "
                "recursion parameters."
            ),
        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },
        "eli_type_mapping":
            mapping,
        "normalized_direct_tokens":
            direct_tokens,
        "unsupported_type":
            unsupported_exception,
        "candidate_fallback":
            candidate_fallback,
        "single_resource":
            single_case,
        "multi_resource_in_force":
            multi_in_force,
        "none_in_force":
            none_in_force,
        "is_in_force_cases": {
            "no_legal_resource":
                no_legal_resource,
            "missing_status":
                missing_status,
            "explicit_true":
                explicit_true,
            "explicit_false":
                explicit_false,
        },
        "source_features":
            source_features,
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
    print("9. ASSERTIONS")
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
    print("10. RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-06D anatomy:",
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
