from __future__ import annotations

"""
P1-06X14A — CLEAN RED — IDENTITY FILTER PLACEMENT IN find_eli()

Purpose
-------
Localize the P1-06X14 requested/selected-identity defect before patching.

X14 already proved that scrape_from_tuple() accepts a mismatched selected ELI.
This harness asks the upstream question:

    If the first ELI candidate resolves to the WRONG legal identity,
    but a later candidate resolves to the CORRECT requested identity,
    does find_eli() skip the wrong resource and continue?

Required contract:
- matching first candidate -> return it;
- wrong first candidate + correct later candidate -> skip wrong, return correct;
- wrong-only candidates -> return None;
- document-type mismatch -> reject/continue, never return wrong identity.

No network. No filesystem corpus writes. No production patch.
"""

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
        "095ceecbcbdbe7c76a1cf4c3ea8051444a8873f94a89d1b449f70573f2b5b135",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
}

EVIDENCE = (
    ROOT
    / "tests_manual"
    / "p1_06x14a_find_eli_identity_filter_placement_red.json"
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
    return sha256(path.read_bytes()).hexdigest()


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

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(
                f"synthetic HTTP {self.status_code}: {self.url}"
            )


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

        marker = (
            "<html><body>"
            f"<div id='requested-url'>{url}</div>"
            "</body></html>"
        )

        return FakeResponse(
            url=str(url),
            text=marker,
            status_code=200,
        )

    def close(self) -> None:
        self.closed = True


def candidate_token_from_landing_url(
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


def run_case(
    *,
    name: str,
    doc_type: str,
    year: int,
    number: int,
    resources_by_candidate: dict[
        str,
        list[str],
    ],
    expected: str | None,
) -> dict[str, Any]:
    original_build_session = (
        eli_scraper.build_session
    )
    original_legal_resources = (
        eli_scraper._legal_resources
    )

    session = FakeSession()

    def fake_build_session(
        proxies=None,
    ):
        return session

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

        token = (
            candidate_token_from_landing_url(
                match.group(1)
            )
        )

        if token is None:
            return []

        return list(
            resources_by_candidate.get(
                token,
                [],
            )
        )

    result = None
    exception = None

    try:
        eli_scraper.build_session = (
            fake_build_session
        )
        eli_scraper._legal_resources = (
            fake_legal_resources
        )

        result = eli_scraper.find_eli(
            doc_type,
            year,
            number,
            proxies=None,
            reference_date="2026-08-16",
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
        eli_scraper.build_session = (
            original_build_session
        )
        eli_scraper._legal_resources = (
            original_legal_resources
        )

    requested = requested_celex(
        doc_type,
        year,
        number,
    )

    actual_base = eli_base_celex(
        result
    )

    expected_base = eli_base_celex(
        expected
    )

    passed = (
        exception is None
        and result == expected
    )

    return {
        "name":
            name,
        "requested_celex":
            requested,
        "candidate_order":
            list(
                eli_scraper._eli_candidates(
                    doc_type
                )
            ),
        "resources_by_candidate":
            resources_by_candidate,
        "result":
            result,
        "result_base_celex":
            actual_base,
        "expected":
            expected,
        "expected_base_celex":
            expected_base,
        "result_identity_matches_request":
            (
                actual_base == requested
                if actual_base
                else None
            ),
        "session_calls":
            session.calls,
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
        "P1-06X14A — CLEAN RED — IDENTITY FILTER PLACEMENT IN find_eli()"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH GATES")
    print("-" * 120)

    hashes_ok = True

    for relative, expected in (
        EXPECTED_HASHES.items()
    ):
        actual = digest(
            ROOT / relative
        )

        passed = (
            actual == expected
        )

        hashes_ok = (
            hashes_ok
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

    if not hashes_ok:
        print(
            "P1-06X14A: ABORT — production baseline changed."
        )
        return 2

    print()
    print("2. CURRENT CANDIDATE ORDER / SOURCE")
    print("-" * 120)

    regulation_candidates = list(
        eli_scraper._eli_candidates(
            "Regulation"
        )
    )

    directive_candidates = list(
        eli_scraper._eli_candidates(
            "Directive"
        )
    )

    decision_candidates = list(
        eli_scraper._eli_candidates(
            "Decision"
        )
    )

    print(
        "Regulation candidates:",
        regulation_candidates,
    )
    print(
        "Directive candidates:",
        directive_candidates,
    )
    print(
        "Decision candidates:",
        decision_candidates,
    )

    find_source = inspect.getsource(
        eli_scraper.find_eli
    )

    print(
        "find_eli source SHA256:",
        sha256(
            find_source.encode(
                "utf-8"
            )
        ).hexdigest(),
    )
    print(
        "find_eli references requested identity helper:",
        (
            "_requested"
            in find_source.lower()
            or "identity"
            in find_source.lower()
            or "celex"
            in find_source.lower()
        ),
    )

    if len(
        regulation_candidates
    ) < 2:
        print(
            "P1-06X14A: HARNESS ASSUMPTION FAILURE — "
            "Regulation needs at least two ELI candidate types."
        )
        return 2

    first_reg = (
        regulation_candidates[
            0
        ]
    )
    second_reg = (
        regulation_candidates[
            1
        ]
    )

    print()
    print(
        "Chosen first/second Regulation candidate tokens:",
        first_reg,
        "/",
        second_reg,
    )

    matching_requested = (
        "http://data.europa.eu/"
        "eli/reg/2016/99/oj"
    )

    wrong_regulation = (
        "http://data.europa.eu/"
        "eli/reg_impl/2025/790/oj"
    )

    wrong_type = (
        "http://data.europa.eu/"
        "eli/dir/2016/99/oj"
    )

    print()
    print("3. CONTROLLED find_eli() CASES")
    print("-" * 120)

    cases = []

    cases.append(
        run_case(
            name="matching_first_candidate",
            doc_type="Regulation",
            year=2016,
            number=99,
            resources_by_candidate={
                first_reg: [
                    matching_requested,
                ],
            },
            expected=matching_requested,
        )
    )

    cases.append(
        run_case(
            name="wrong_first_correct_later",
            doc_type="Regulation",
            year=2016,
            number=99,
            resources_by_candidate={
                first_reg: [
                    wrong_regulation,
                ],
                second_reg: [
                    matching_requested,
                ],
            },
            expected=matching_requested,
        )
    )

    cases.append(
        run_case(
            name="wrong_only",
            doc_type="Regulation",
            year=2016,
            number=99,
            resources_by_candidate={
                first_reg: [
                    wrong_regulation,
                ],
            },
            expected=None,
        )
    )

    cases.append(
        run_case(
            name="wrong_document_type_first_correct_later",
            doc_type="Regulation",
            year=2016,
            number=99,
            resources_by_candidate={
                first_reg: [
                    wrong_type,
                ],
                second_reg: [
                    matching_requested,
                ],
            },
            expected=matching_requested,
        )
    )

    for row in cases:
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
            " expected:",
            row[
                "expected"
            ],
        )
        print(
            " session_call_count:",
            len(
                row[
                    "session_calls"
                ]
            ),
        )
        print(
            " session_calls:",
            row[
                "session_calls"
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
                else "RED"
            ),
        )

    by_name = {
        row["name"]: row
        for row in cases
    }

    nominal_green = (
        by_name[
            "matching_first_candidate"
        ][
            "passed"
        ]
    )

    wrong_first_correct_later_green = (
        by_name[
            "wrong_first_correct_later"
        ][
            "passed"
        ]
    )

    wrong_only_green = (
        by_name[
            "wrong_only"
        ][
            "passed"
        ]
    )

    wrong_type_green = (
        by_name[
            "wrong_document_type_first_correct_later"
        ][
            "passed"
        ]
    )

    upstream_identity_filter_green = all(
        (
            wrong_first_correct_later_green,
            wrong_only_green,
            wrong_type_green,
        )
    )

    print()
    print("4. PATCH-PLACEMENT DECISION")
    print("-" * 120)

    print(
        "Matching first candidate preserved:",
        nominal_green,
    )
    print(
        "Wrong first candidate skipped in favour of correct later candidate:",
        wrong_first_correct_later_green,
    )
    print(
        "Wrong-only candidates rejected:",
        wrong_only_green,
    )
    print(
        "Wrong document type skipped in favour of correct later candidate:",
        wrong_type_green,
    )
    print(
        "find_eli upstream identity filtering already sufficient:",
        upstream_identity_filter_green,
    )

    needs_find_eli_filter = (
        nominal_green
        and not upstream_identity_filter_green
    )

    print(
        "Identity filtering must be added inside find_eli:",
        needs_find_eli_filter,
    )
    print(
        "scrape_from_tuple terminal guard still required by X14:",
        True,
    )

    payload = {
        "phase":
            "P1-06X14A",
        "hashes_ok":
            hashes_ok,
        "candidate_order": {
            "Regulation":
                regulation_candidates,
            "Directive":
                directive_candidates,
            "Decision":
                decision_candidates,
        },
        "find_eli_source_sha256":
            sha256(
                find_source.encode(
                    "utf-8"
                )
            ).hexdigest(),
        "cases":
            cases,
        "checks": {
            "nominal_green":
                nominal_green,
            "upstream_identity_filter_green":
                upstream_identity_filter_green,
            "needs_find_eli_filter":
                needs_find_eli_filter,
            "scrape_from_tuple_terminal_guard_required":
                True,
        },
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

    print()
    print("5. RESULT")
    print("-" * 120)

    if not (
        hashes_ok
        and nominal_green
    ):
        print(
            "P1-06X14A: RED WITH HARNESS/NOMINAL REGRESSION — "
            "do not patch."
        )
        return 1

    if needs_find_eli_filter:
        print(
            "P1-06X14A: EXPECTED CLEAN RED — "
            "find_eli returns the first selected legal_resource without "
            "enforcing requested legal identity; upstream filtering is required."
        )
        return 1

    if upstream_identity_filter_green:
        print(
            "P1-06X14A: GREEN — upstream identity filtering already works; "
            "X14 patch can be limited to the scrape_from_tuple terminal guard."
        )
        return 0

    print(
        "P1-06X14A: INDETERMINATE — diagnose before patch."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
