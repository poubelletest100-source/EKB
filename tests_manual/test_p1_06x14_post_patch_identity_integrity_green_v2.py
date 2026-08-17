from __future__ import annotations

"""
P1-06X14 — POST-PATCH GREEN V2 — REQUESTED/SELECTED ELI IDENTITY INTEGRITY

Offline closure gate for the X14 V2 production patch.

Proves:
1) frozen evidence / production / backup hashes;
2) patch isolation versus the exact pre-X14 backup;
3) upstream identity filtering in _find_eli_once():
   - matching first candidate is preserved;
   - wrong first candidate is skipped and a later correct candidate is used;
   - wrong document type is skipped;
   - wrong-only successful landing pages are INDETERMINATE, never RESOLVED
     to the wrong act and never false CONFIRMED_NOT_FOUND;
4) scrape_from_tuple() terminal guard:
   - mismatched selected ELI => False and zero acquisition calls;
   - matching selected ELI => acquisition proceeds;
5) X13 public find_eli(), run(), finalize_campaign() are source-identical to
   the pre-X14 backup; main.py remains frozen.

No external network. No production writes.
"""

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "2cfc63b91095567579e623d4ab9a7c75528804774fab926d40990da4cc237a36",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/eli_scraper.py.p1_06x14_pre_patch.bak":
        "095ceecbcbdbe7c76a1cf4c3ea8051444a8873f94a89d1b449f70573f2b5b135",
    "tests_manual/test_p1_06x14_v2_requested_identity_integrity_red.py":
        "5e5758c0c6515d85c0d4330d84683fd3d7315e1f070bdf50ec11a84b37bf5627",
    "tests_manual/test_p1_06x14a_find_eli_identity_filter_placement_red.py":
        "12a902959c935ea154eae2edda7c6665ad97ec465eab0b1a2dad7857e50b64b8",
    "tests_manual/test_p1_06x14b_patch_insertion_point_anatomy.py":
        "eac16fb19e52bf9a6da3618eedd81252f0d40dbbc6e9c897ab25e914ea118643",
    "tests_manual/apply_p1_06x14_v2_requested_identity_integrity_patch.py":
        "f886693a7e25df3ad7e8f825d1d56924ff4a6ffbd5d8a2ff945dfae981496417",
}

EVIDENCE = (
    ROOT
    / "tests_manual"
    / "p1_06x14_post_patch_green_v2.json"
)

CURRENT_ELI = (
    ROOT
    / "modules"
    / "eli_scraper.py"
)

BACKUP_ELI = (
    ROOT
    / "modules"
    / "eli_scraper.py.p1_06x14_pre_patch.bak"
)

TYPE_TO_CELEX_KIND = {
    "regulation": "R",
    "directive": "L",
    "decision": "D",
}

ELI_KIND_TO_CELEX_KIND = {
    "reg": "R",
    "reg_impl": "R",
    "reg_del": "R",
    "dir": "L",
    "dir_impl": "L",
    "dir_del": "L",
    "dec": "D",
    "dec_impl": "D",
    "dec_del": "D",
}

ELI_RE = re.compile(
    r"/eli/"
    r"(?P<kind>"
    r"reg(?:_impl|_del)?"
    r"|dir(?:_impl|_del)?"
    r"|dec(?:_impl|_del)?"
    r")/"
    r"(?P<year>\d{4})/"
    r"(?P<number>\d+)"
    r"(?:/|$)",
    re.IGNORECASE,
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def normalized(path: Path) -> str:
    return (
        path.read_bytes()
        .decode("utf-8")
        .replace("\r\n", "\n")
    )


def requested_celex(
    doc_type: str,
    year: int,
    number: int,
) -> str:
    code = TYPE_TO_CELEX_KIND[
        str(doc_type).strip().lower()
    ]
    return (
        f"3{int(year):04d}"
        f"{code}"
        f"{int(number):04d}"
    )


def eli_base_celex(
    eli_url: str | None,
) -> str | None:
    if not eli_url:
        return None

    match = ELI_RE.search(
        str(eli_url)
    )
    if not match:
        return None

    code = ELI_KIND_TO_CELEX_KIND.get(
        match.group("kind").lower()
    )
    if code is None:
        return None

    return (
        "3"
        + match.group("year")
        + code
        + f"{int(match.group('number')):04d}"
    )


def named_top_level_nodes(
    source: str,
) -> dict[str, ast.AST]:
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
            key = f"{type(node).__name__}:{node.name}"
            result[key] = node

    return result


def anonymous_top_level_sequence(
    source: str,
) -> list[str]:
    """Top-level non-named statements, order-preserving and index-independent."""
    tree = ast.parse(source)

    return [
        ast.dump(
            node,
            include_attributes=False,
        )
        for node in tree.body
        if not isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        )
    ]


def function_source(
    source: str,
    name: str,
) -> str:
    tree = ast.parse(source)
    matches = [
        node
        for node in tree.body
        if isinstance(
            node,
            ast.FunctionDef,
        )
        and node.name == name
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one top-level {name}(), got {len(matches)}"
        )

    node = matches[0]
    if node.end_lineno is None:
        raise RuntimeError(
            f"No end_lineno for {name}()"
        )

    lines = source.splitlines()
    return "\n".join(
        lines[
            node.lineno - 1:
            node.end_lineno
        ]
    )


def patch_isolation(
    before: str,
    after: str,
) -> dict[str, Any]:
    before_named = named_top_level_nodes(
        before
    )
    after_named = named_top_level_nodes(
        after
    )

    before_anon = anonymous_top_level_sequence(
        before
    )
    after_anon = anonymous_top_level_sequence(
        after
    )

    allowed_modified = {
        "FunctionDef:_find_eli_once",
        "FunctionDef:scrape_from_tuple",
    }

    allowed_added = {
        "FunctionDef:_eli_base_legal_identity",
        "FunctionDef:_requested_eli_base_legal_identity",
        "FunctionDef:_eli_resource_matches_request",
    }

    failures: list[str] = []

    # Non-function/class top-level statements must be byte-semantic AST
    # identical and stay in the same relative order. Their absolute numeric
    # index is intentionally ignored because adding named helper functions
    # before them shifts their top-level position without changing them.
    anonymous_sequence_unchanged = (
        before_anon
        == after_anon
    )

    if not anonymous_sequence_unchanged:
        failures.append(
            "anonymous_top_level_sequence_changed"
        )

    for key, node in before_named.items():
        if key in allowed_modified:
            if key not in after_named:
                failures.append(
                    f"modified_target_missing:{key}"
                )
            continue

        if key not in after_named:
            failures.append(
                f"preexisting_named_top_level_missing:{key}"
            )
            continue

        before_dump = ast.dump(
            node,
            include_attributes=False,
        )
        after_dump = ast.dump(
            after_named[key],
            include_attributes=False,
        )

        if before_dump != after_dump:
            failures.append(
                f"unexpected_named_top_level_change:{key}"
            )

    for key in after_named:
        if (
            key not in before_named
            and key not in allowed_added
        ):
            failures.append(
                f"unexpected_named_top_level_addition:{key}"
            )

    helper_exact = all(
        key in after_named
        and key not in before_named
        for key in allowed_added
    )

    modified_exact = all(
        key in before_named
        and key in after_named
        and ast.dump(
            before_named[key],
            include_attributes=False,
        )
        != ast.dump(
            after_named[key],
            include_attributes=False,
        )
        for key in allowed_modified
    )

    isolated = (
        anonymous_sequence_unchanged
        and helper_exact
        and modified_exact
        and not failures
    )

    return {
        "anonymous_top_level_sequence_unchanged":
            anonymous_sequence_unchanged,
        "helper_additions_exact":
            helper_exact,
        "allowed_modified_functions_exact":
            modified_exact,
        "unexpected_failures":
            failures,
        "isolated":
            isolated,
    }


class FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        text: str,
        status_code: int = 200,
    ) -> None:
        self.url = url
        self.text = text
        self.status_code = status_code
        self.headers = {
            "Content-Type":
                "text/html; charset=UTF-8",
        }

    @property
    def content(self) -> bytes:
        return self.text.encode(
            "utf-8"
        )

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            import requests

            error = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            error.response = self
            raise error


class FakeSession:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.closed = False

    def get(
        self,
        url,
        *args,
        **kwargs,
    ):
        self.calls.append(
            str(url)
        )

        return FakeResponse(
            url=str(url),
            text=(
                "<html><body>"
                "<div id='requested-url'>"
                f"{url}"
                "</div>"
                "</body></html>"
            ),
            status_code=200,
        )

    def close(self) -> None:
        self.closed = True


def candidate_token_from_url(
    url: str,
) -> str | None:
    match = re.search(
        r"/eli/([^/]+)/\d{4}/\d+/",
        str(url),
        re.IGNORECASE,
    )
    return (
        match.group(1).lower()
        if match
        else None
    )


def run_find_case(
    *,
    name: str,
    doc_type: str,
    year: int,
    number: int,
    resources_by_candidate: dict[
        str,
        list[str],
    ],
    expected_result: str | None,
    expect_indeterminate: bool = False,
) -> dict[str, Any]:
    original_candidates = (
        eli_scraper._eli_candidates
    )
    original_resources = (
        eli_scraper._legal_resources
    )
    original_in_force = (
        eli_scraper.is_in_force_eli
    )

    session = FakeSession()

    candidate_order = list(
        original_candidates(
            doc_type
        )
    )

    def fake_legal_resources(
        soup,
    ):
        text = str(
            soup
        )
        match = re.search(
            r"<div id=[\"']requested-url[\"']>"
            r"([^<]+)"
            r"</div>",
            text,
            re.IGNORECASE,
        )
        if not match:
            return []

        token = candidate_token_from_url(
            match.group(1)
        )
        if token is None:
            return []

        return list(
            resources_by_candidate.get(
                token,
                [],
            )
        )

    def fake_in_force(
        eli_url,
        proxies=None,
        timeout=None,
        session=None,
    ):
        # Only used if multiple non-dated matching resources survive.
        return True

    result = None
    exception = None
    resolution_status = None

    try:
        eli_scraper._legal_resources = (
            fake_legal_resources
        )
        eli_scraper.is_in_force_eli = (
            fake_in_force
        )

        result = eli_scraper.find_eli(
            doc_type,
            year,
            number,
            proxies=None,
            max_recursion=0,
            recursion_depth=0,
            reference_date="2026-08-16",
            session=session,
        )

    except Exception as exc:
        status = getattr(
            exc,
            "status",
            None,
        )
        resolution_status = (
            getattr(
                status,
                "value",
                None,
            )
            if status is not None
            else None
        )

        exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
            "resolution_status":
                resolution_status,
            "cause_type":
                (
                    type(
                        getattr(
                            exc,
                            "cause",
                            None,
                        )
                    ).__name__
                    if getattr(
                        exc,
                        "cause",
                        None,
                    )
                    is not None
                    else None
                ),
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

    requested = requested_celex(
        doc_type,
        year,
        number,
    )

    if expect_indeterminate:
        passed = (
            result is None
            and exception is not None
            and resolution_status
            == "indeterminate"
        )
    else:
        passed = (
            exception is None
            and result
            == expected_result
        )

    return {
        "name":
            name,
        "requested_celex":
            requested,
        "candidate_order":
            candidate_order,
        "resources_by_candidate":
            resources_by_candidate,
        "result":
            result,
        "result_base_celex":
            eli_base_celex(
                result
            ),
        "expected_result":
            expected_result,
        "expect_indeterminate":
            expect_indeterminate,
        "exception":
            exception,
        "session_calls":
            session.calls,
        "passed":
            passed,
    }


class ScrapeSession:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


def run_scrape_case(
    *,
    name: str,
    doc_tuple: tuple[str, int, int],
    selected_eli: str,
    expected_result: bool,
    expected_scrape_calls: int,
) -> dict[str, Any]:
    original_build = (
        eli_scraper.build_session
    )
    original_find = (
        eli_scraper.find_eli
    )
    original_scrape = (
        eli_scraper.scrape_eli_content
    )

    session = ScrapeSession()
    scrape_calls: list[str] = []

    def fake_build(
        proxies=None,
    ):
        return session

    def fake_find(
        doc_type,
        year,
        number,
        **kwargs,
    ):
        return selected_eli

    def fake_scrape(
        eli_url,
        proxies=None,
        timeout=None,
        output_path=".",
        extract_zips=True,
        session=None,
    ):
        scrape_calls.append(
            str(eli_url)
        )
        return str(
            Path(output_path)
            / "synthetic"
        )

    result = None
    exception = None

    try:
        eli_scraper.build_session = (
            fake_build
        )
        eli_scraper.find_eli = (
            fake_find
        )
        eli_scraper.scrape_eli_content = (
            fake_scrape
        )

        result = (
            eli_scraper.scrape_from_tuple(
                doc_tuple,
                proxies=None,
                output_path=(
                    ROOT
                    / "tests_manual"
                    / "_p1_06x14_green_no_write"
                ),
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
        eli_scraper.build_session = (
            original_build
        )
        eli_scraper.find_eli = (
            original_find
        )
        eli_scraper.scrape_eli_content = (
            original_scrape
        )

    requested = requested_celex(
        *doc_tuple
    )

    passed = (
        exception is None
        and result
        is expected_result
        and len(
            scrape_calls
        )
        == expected_scrape_calls
        and session.closed
    )

    return {
        "name":
            name,
        "requested_celex":
            requested,
        "selected_eli":
            selected_eli,
        "selected_base_celex":
            eli_base_celex(
                selected_eli
            ),
        "result":
            result,
        "expected_result":
            expected_result,
        "scrape_calls":
            scrape_calls,
        "scrape_call_count":
            len(
                scrape_calls
            ),
        "expected_scrape_calls":
            expected_scrape_calls,
        "session_closed":
            session.closed,
        "exception":
            exception,
        "passed":
            passed,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X14 — POST-PATCH GREEN — "
        "REQUESTED/SELECTED ELI IDENTITY INTEGRITY"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / EVIDENCE GATES")
    print("-" * 120)

    hash_checks = {}

    for relative, expected in (
        EXPECTED_HASHES.items()
    ):
        path = (
            ROOT / relative
        )

        exists = path.is_file()
        actual = (
            digest(path)
            if exists
            else None
        )
        passed = (
            exists
            and actual == expected
        )

        hash_checks[
            relative
        ] = passed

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

    hashes_green = all(
        hash_checks.values()
    )

    if not hashes_green:
        print()
        print(
            "P1-06X14 GREEN: ABORT — frozen evidence/hash gate failed."
        )
        return 2

    current_source = normalized(
        CURRENT_ELI
    )
    backup_source = normalized(
        BACKUP_ELI
    )

    print()
    print("2. PATCH ISOLATION / X13 PRESERVATION")
    print("-" * 120)

    isolation = patch_isolation(
        backup_source,
        current_source,
    )

    find_unchanged = (
        function_source(
            current_source,
            "find_eli",
        )
        == function_source(
            backup_source,
            "find_eli",
        )
    )
    run_unchanged = (
        function_source(
            current_source,
            "run",
        )
        == function_source(
            backup_source,
            "run",
        )
    )
    finalize_unchanged = (
        function_source(
            current_source,
            "finalize_campaign",
        )
        == function_source(
            backup_source,
            "finalize_campaign",
        )
    )

    print(
        "Only allowed top-level changes/additions:",
        isolation[
            "isolated"
        ],
    )
    print(
        "Anonymous top-level statement sequence unchanged:",
        isolation[
            "anonymous_top_level_sequence_unchanged"
        ],
    )
    print(
        "Identity helper additions exact:",
        isolation[
            "helper_additions_exact"
        ],
    )
    print(
        "_find_eli_once + scrape_from_tuple are the only modified functions:",
        isolation[
            "allowed_modified_functions_exact"
        ],
    )
    print(
        "Unexpected patch-isolation failures:",
        isolation[
            "unexpected_failures"
        ],
    )
    print(
        "find_eli() source unchanged vs pre-X14 backup:",
        find_unchanged,
    )
    print(
        "run() source unchanged vs pre-X14 backup:",
        run_unchanged,
    )
    print(
        "finalize_campaign() source unchanged vs pre-X14 backup:",
        finalize_unchanged,
    )

    print()
    print("3. UPSTREAM _find_eli_once() IDENTITY FILTER")
    print("-" * 120)

    regulation_candidates = list(
        eli_scraper._eli_candidates(
            "Regulation"
        )
    )

    if len(
        regulation_candidates
    ) < 2:
        print(
            "HARNESS FAILURE — Regulation candidate list has fewer than 2 entries."
        )
        return 2

    first = regulation_candidates[0]
    second = regulation_candidates[1]

    correct = (
        "http://data.europa.eu/"
        "eli/reg/2016/99/oj"
    )
    wrong_act = (
        "http://data.europa.eu/"
        "eli/reg_impl/2025/790/oj"
    )
    wrong_type = (
        "http://data.europa.eu/"
        "eli/dir/2016/99/oj"
    )

    find_cases = [
        run_find_case(
            name="matching_first_candidate",
            doc_type="Regulation",
            year=2016,
            number=99,
            resources_by_candidate={
                first: [
                    correct,
                ],
            },
            expected_result=correct,
        ),
        run_find_case(
            name="wrong_first_correct_later",
            doc_type="Regulation",
            year=2016,
            number=99,
            resources_by_candidate={
                first: [
                    wrong_act,
                ],
                second: [
                    correct,
                ],
            },
            expected_result=correct,
        ),
        run_find_case(
            name="wrong_document_type_first_correct_later",
            doc_type="Regulation",
            year=2016,
            number=99,
            resources_by_candidate={
                first: [
                    wrong_type,
                ],
                second: [
                    correct,
                ],
            },
            expected_result=correct,
        ),
        run_find_case(
            name="wrong_only_is_indeterminate",
            doc_type="Regulation",
            year=2016,
            number=99,
            resources_by_candidate={
                first: [
                    wrong_act,
                ],
            },
            expected_result=None,
            expect_indeterminate=True,
        ),
    ]

    for row in find_cases:
        print()
        print(
            row["name"]
        )
        print(
            " requested_celex:",
            row[
                "requested_celex"
            ],
        )
        print(
            " result:",
            row[
                "result"
            ],
        )
        print(
            " result_base_celex:",
            row[
                "result_base_celex"
            ],
        )
        print(
            " exception:",
            row[
                "exception"
            ],
        )
        print(
            " session_calls:",
            row[
                "session_calls"
            ],
        )
        print(
            " RESULT:",
            (
                "PASS"
                if row[
                    "passed"
                ]
                else "FAIL"
            ),
        )

    upstream_green = all(
        row[
            "passed"
        ]
        for row in find_cases
    )

    wrong_only = next(
        row
        for row in find_cases
        if row[
            "name"
        ]
        == "wrong_only_is_indeterminate"
    )

    wrong_only_never_wrong_resolved = (
        wrong_only[
            "result"
        ]
        is None
        and (
            wrong_only[
                "exception"
            ]
            or {}
        ).get(
            "resolution_status"
        )
        == "indeterminate"
    )

    print()
    print(
        "Upstream identity-filter cases all GREEN:",
        upstream_green,
    )
    print(
        "Wrong-only never returns wrong legal act:",
        wrong_only_never_wrong_resolved,
    )
    print(
        "Wrong-only preserves INDETERMINATE semantics:",
        (
            (
                wrong_only[
                    "exception"
                ]
                or {}
            ).get(
                "resolution_status"
            )
            == "indeterminate"
        ),
    )

    print()
    print("4. TERMINAL scrape_from_tuple() IDENTITY GUARD")
    print("-" * 120)

    scrape_cases = [
        run_scrape_case(
            name="terminal_mismatch_rejected",
            doc_tuple=(
                "Regulation",
                2016,
                99,
            ),
            selected_eli=wrong_act,
            expected_result=False,
            expected_scrape_calls=0,
        ),
        run_scrape_case(
            name="terminal_type_mismatch_rejected",
            doc_tuple=(
                "Directive",
                2013,
                36,
            ),
            selected_eli=(
                "http://data.europa.eu/"
                "eli/reg/2013/36/oj"
            ),
            expected_result=False,
            expected_scrape_calls=0,
        ),
        run_scrape_case(
            name="terminal_matching_implementing_regulation_allowed",
            doc_tuple=(
                "Regulation",
                2025,
                790,
            ),
            selected_eli=(
                "http://data.europa.eu/"
                "eli/reg_impl/2025/790/oj"
            ),
            expected_result=True,
            expected_scrape_calls=1,
        ),
        run_scrape_case(
            name="terminal_matching_consolidated_regulation_allowed",
            doc_tuple=(
                "Regulation",
                2013,
                575,
            ),
            selected_eli=(
                "http://data.europa.eu/"
                "eli/reg/2013/575/2026-06-26"
            ),
            expected_result=True,
            expected_scrape_calls=1,
        ),
        run_scrape_case(
            name="terminal_matching_decision_allowed",
            doc_tuple=(
                "Decision",
                2014,
                77,
            ),
            selected_eli=(
                "http://data.europa.eu/"
                "eli/dec/2014/77/oj"
            ),
            expected_result=True,
            expected_scrape_calls=1,
        ),
    ]

    for row in scrape_cases:
        print()
        print(
            row[
                "name"
            ]
        )
        print(
            " requested_celex:",
            row[
                "requested_celex"
            ],
        )
        print(
            " selected_base_celex:",
            row[
                "selected_base_celex"
            ],
        )
        print(
            " result:",
            row[
                "result"
            ],
            "| expected:",
            row[
                "expected_result"
            ],
        )
        print(
            " scrape_call_count:",
            row[
                "scrape_call_count"
            ],
            "| expected:",
            row[
                "expected_scrape_calls"
            ],
        )
        print(
            " session_closed:",
            row[
                "session_closed"
            ],
        )
        print(
            " exception:",
            row[
                "exception"
            ],
        )
        print(
            " RESULT:",
            (
                "PASS"
                if row[
                    "passed"
                ]
                else "FAIL"
            ),
        )

    terminal_green = all(
        row[
            "passed"
        ]
        for row in scrape_cases
    )

    mismatches = [
        row
        for row in scrape_cases
        if row[
            "expected_result"
        ]
        is False
    ]

    zero_wrong_act_scrapes = all(
        row[
            "scrape_call_count"
        ]
        == 0
        for row in mismatches
    )

    print()
    print(
        "Terminal guard cases all GREEN:",
        terminal_green,
    )
    print(
        "Mismatched selected ELI causes zero acquisition calls:",
        zero_wrong_act_scrapes,
    )

    print()
    print("5. RESULT")
    print("-" * 120)

    checks = {
        "hashes_green":
            hashes_green,
        "patch_isolated":
            isolation[
                "isolated"
            ],
        "find_eli_unchanged":
            find_unchanged,
        "x13_run_unchanged":
            run_unchanged,
        "x13_finalize_unchanged":
            finalize_unchanged,
        "upstream_identity_filter_green":
            upstream_green,
        "wrong_only_never_wrong_resolved":
            wrong_only_never_wrong_resolved,
        "wrong_only_indeterminate":
            (
                (
                    wrong_only[
                        "exception"
                    ]
                    or {}
                ).get(
                    "resolution_status"
                )
                == "indeterminate"
            ),
        "terminal_guard_green":
            terminal_green,
        "zero_wrong_act_scrapes":
            zero_wrong_act_scrapes,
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

    payload = {
        "phase":
            "P1-06X14-POSTPATCH-V2",
        "status":
            (
                "GREEN"
                if not failures
                else "RED"
            ),
        "expected_hashes":
            EXPECTED_HASHES,
        "hash_checks":
            hash_checks,
        "patch_isolation":
            isolation,
        "find_cases":
            find_cases,
        "scrape_cases":
            scrape_cases,
        "checks":
            checks,
        "failures":
            failures,
        "production_code_modified_by_test":
            False,
        "external_network_used":
            False,
    }

    EVIDENCE.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print(
        "Evidence:",
        EVIDENCE.relative_to(
            ROOT
        ),
    )
    print(
        "Production code modified by GREEN:",
        False,
    )
    print(
        "External network used:",
        False,
    )

    if failures:
        print(
            "P1-06X14 POST-PATCH V2: RED — "
            "do not close X14."
        )
        return 1

    print(
        "P1-06X14 POST-PATCH V2: GREEN — "
        "requested/selected ELI identity integrity enforced "
        "with X13 preserved."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
