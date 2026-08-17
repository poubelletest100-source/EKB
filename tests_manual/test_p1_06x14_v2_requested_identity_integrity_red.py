from __future__ import annotations

"""
P1-06X14 V2 — CLEAN RED — REQUESTED CELEX / SELECTED ELI IDENTITY INTEGRITY

Purpose
-------
Freeze and prove the acquisition identity defect surfaced again by P1-07A3B.

Contract:
- scrape_from_tuple(requested document) MUST NOT call scrape_eli_content()
  when find_eli() returns an ELI whose base legal identity does not match the
  requested Type/Year/Number.
- Matching OJ or consolidated ELI identities remain accepted.
- Rejection occurs before acquisition, so a wrong legal act can never be
  counted SUCCESS merely because its artifacts downloaded successfully.

This RED:
1) freezes current production hashes;
2) replays the historical X12 latest-result evidence and identifies the exact
   parseable requested->resolved base-CELEX mismatches;
3) runs deterministic offline synthetic scrape_from_tuple() cases with no
   network and no production filesystem write;
4) expects current product to FAIL the mismatch-rejection contract while
   preserving nominal matching cases.

No production patch. No EUR-Lex network access.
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

X12_JSONL = (
    ROOT
    / "tests_manual"
    / "test_p1_06x12"
    / "full_acquisition_results.jsonl"
)

EVIDENCE = (
    ROOT
    / "tests_manual"
    / "p1_06x14_requested_identity_integrity_red.json"
)

EXPECTED_X12_FINAL_MISMATCHES = {
    "32016R0098": "32025R0791",
    "32016R0099": "32025R0790",
    "32021R0931": "32025R0855",
    "32022R1210": "32026R1291",
    "32022R1994": "32024R3117",
    "32022R2060": "32025R0878",
    "32024R0855": "32024R3117",
}

EXPECTED_X12_UNPARSABLE_STORAGE_IDENTITIES = [
    {
        "requested_celex": "32014D0077",
        "folder": "22014D0077",
        "eli_url": "http://data.europa.eu/eli/dec/2014/77/oj",
    }
]

FOLDER_RE = re.compile(
    r"^(?P<sector>[03])"
    r"(?P<year>\d{4})"
    r"(?P<kind>[RLD])"
    r"(?P<number>\d{4})"
    r"(?:-(?P<date>\d{8}))?$",
    re.IGNORECASE,
)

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


def resolved_base_from_folder(
    name: str,
) -> str | None:
    match = FOLDER_RE.match(
        name
    )
    if not match:
        return None

    return (
        "3"
        + match.group("year")
        + match.group("kind").upper()
        + match.group("number")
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

    kind = (
        match.group("kind")
        .lower()
    )

    celex_kind = (
        ELI_KIND_TO_CELEX_KIND
        .get(kind)
    )

    if celex_kind is None:
        return None

    return (
        "3"
        + match.group("year")
        + celex_kind
        + f"{int(match.group('number')):04d}"
    )


def load_latest_x12() -> tuple[
    dict[str, dict[str, Any]],
    int,
]:
    latest: dict[
        str,
        dict[str, Any],
    ] = {}

    row_count = 0

    for raw in X12_JSONL.read_text(
        encoding="utf-8"
    ).splitlines():
        raw = raw.strip()
        if not raw:
            continue

        row_count += 1
        row = json.loads(raw)

        celex = str(
            row.get(
                "celex",
                "",
            )
        ).strip().upper()

        if celex:
            latest[celex] = row

    return latest, row_count


class FakeSession:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


def run_synthetic_case(
    *,
    name: str,
    doc_tuple: tuple[str, int, int],
    selected_eli: str,
    expected_result: bool,
    expected_scrape_calls: int,
) -> dict[str, Any]:
    original_build_session = (
        eli_scraper.build_session
    )
    original_find_eli = (
        eli_scraper.find_eli
    )
    original_scrape = (
        eli_scraper.scrape_eli_content
    )

    session = FakeSession()
    scrape_calls: list[
        dict[str, Any]
    ] = []

    def fake_build_session(
        proxies=None,
    ):
        return session

    def fake_find_eli(
        doc_type,
        year,
        number,
        **kwargs,
    ):
        return selected_eli

    def fake_scrape_eli_content(
        eli_url,
        proxies=None,
        timeout=None,
        output_path=".",
        extract_zips=True,
        session=None,
    ):
        scrape_calls.append(
            {
                "eli_url":
                    str(eli_url),
                "output_path":
                    str(output_path),
            }
        )
        # Deliberately do not write anything.
        return str(
            Path(output_path)
            / (
                eli_base_celex(
                    str(eli_url)
                )
                or "SYNTHETIC"
            )
        )

    result = None
    exception = None

    try:
        eli_scraper.build_session = (
            fake_build_session
        )
        eli_scraper.find_eli = (
            fake_find_eli
        )
        eli_scraper.scrape_eli_content = (
            fake_scrape_eli_content
        )

        result = (
            eli_scraper.scrape_from_tuple(
                doc_tuple,
                proxies=None,
                output_path=(
                    ROOT
                    / "tests_manual"
                    / "_p1_06x14_no_write"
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
            original_build_session
        )
        eli_scraper.find_eli = (
            original_find_eli
        )
        eli_scraper.scrape_eli_content = (
            original_scrape
        )

    requested = requested_celex(
        *doc_tuple
    )
    selected_base = eli_base_celex(
        selected_eli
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
        "doc_tuple":
            list(
                doc_tuple
            ),
        "requested_celex":
            requested,
        "selected_eli":
            selected_eli,
        "selected_base_celex":
            selected_base,
        "identity_match":
            requested
            == selected_base,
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
        "P1-06X14 V2 — CLEAN RED — REQUESTED CELEX / SELECTED ELI IDENTITY INTEGRITY"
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
        print()
        print(
            "P1-06X14: ABORT — frozen production baseline changed."
        )
        return 2

    if not X12_JSONL.is_file():
        print(
            "P1-06X14: ABORT — X12 JSONL evidence missing:",
            X12_JSONL,
        )
        return 2

    print()
    print("2. HISTORICAL X12 IDENTITY EVIDENCE")
    print("-" * 120)

    latest, jsonl_rows = (
        load_latest_x12()
    )

    mismatches: dict[
        str,
        str,
    ] = {}

    unparsable = []

    for celex, row in sorted(
        latest.items()
    ):
        returned = row.get(
            "returned_path"
        )

        if not returned:
            continue

        folder = Path(
            str(returned)
        ).name

        base = (
            resolved_base_from_folder(
                folder
            )
        )

        if base is None:
            unparsable.append(
                {
                    "requested_celex":
                        celex,
                    "folder":
                        folder,
                    "eli_url":
                        row.get(
                            "eli_url"
                        ),
                }
            )
            continue

        if base != celex:
            mismatches[
                celex
            ] = base

    x12_mismatch_exact = (
        mismatches
        == EXPECTED_X12_FINAL_MISMATCHES
    )

    storage_identity_exact = (
        unparsable
        == EXPECTED_X12_UNPARSABLE_STORAGE_IDENTITIES
    )

    print(
        "JSONL rows:",
        jsonl_rows,
    )
    print(
        "Latest requested CELEX:",
        len(latest),
    )
    print(
        "Parseable requested->resolved mismatches:",
        len(mismatches),
    )

    for source, target in (
        sorted(
            mismatches.items()
        )
    ):
        print(
            " ",
            source,
            "->",
            target,
        )

    print(
        "Unparsable returned-folder identities:",
        len(unparsable),
    )

    for row in unparsable:
        print(
            " ",
            row,
        )

    print(
        "X12-final mismatch set equals frozen 7-case oracle:",
        x12_mismatch_exact,
    )
    print(
        "X12 Decision storage-identity anomaly exact:",
        storage_identity_exact,
    )

    print()
    print("3. CURRENT scrape_from_tuple() SOURCE CONTRACT")
    print("-" * 120)

    scrape_source = inspect.getsource(
        eli_scraper.scrape_from_tuple
    )

    print(
        "Signature:",
        inspect.signature(
            eli_scraper.scrape_from_tuple
        ),
    )

    print(
        "Source references find_eli:",
        "find_eli(" in scrape_source,
    )
    print(
        "Source references scrape_eli_content:",
        "scrape_eli_content(" in scrape_source,
    )

    print()
    print("4. CONTROLLED OFFLINE IDENTITY CASES")
    print("-" * 120)

    cases = [
        run_synthetic_case(
            name="mismatch_regulation",
            doc_tuple=(
                "Regulation",
                2016,
                99,
            ),
            selected_eli=(
                "http://data.europa.eu/"
                "eli/reg_impl/2025/790/oj"
            ),
            expected_result=False,
            expected_scrape_calls=0,
        ),
        run_synthetic_case(
            name="mismatch_document_type",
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
        run_synthetic_case(
            name="matching_implementing_regulation",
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
        run_synthetic_case(
            name="matching_consolidated_regulation",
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
        run_synthetic_case(
            name="matching_decision",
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

    for row in cases:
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
            " selected_base_celex:",
            row[
                "selected_base_celex"
            ],
        )
        print(
            " identity_match:",
            row[
                "identity_match"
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
                else "RED"
            ),
        )

    mismatch_cases = [
        row
        for row in cases
        if not row[
            "identity_match"
        ]
    ]

    matching_cases = [
        row
        for row in cases
        if row[
            "identity_match"
        ]
    ]

    mismatch_rejection_green = all(
        row[
            "passed"
        ]
        for row in mismatch_cases
    )

    nominal_green = all(
        row[
            "passed"
        ]
        for row in matching_cases
    )

    wrong_act_download_attempted = any(
        row[
            "scrape_call_count"
        ]
        > 0
        for row in mismatch_cases
    )

    print()
    print("5. RESULT")
    print("-" * 120)

    print(
        "Frozen production hashes:",
        hashes_ok,
    )
    print(
        "X12-final 7-case selected-ELI identity oracle exact:",
        x12_mismatch_exact,
    )
    print(
        "X12 Decision storage-identity anomaly exact:",
        storage_identity_exact,
    )
    print(
        "Matching identities remain accepted:",
        nominal_green,
    )
    print(
        "Mismatched identities rejected before acquisition:",
        mismatch_rejection_green,
    )
    print(
        "Wrong-act scrape attempted by current product:",
        wrong_act_download_attempted,
    )

    payload = {
        "phase":
            "P1-06X14-V2",
        "status":
            (
                "GREEN"
                if (
                    hashes_ok
                    and x12_mismatch_exact
                    and storage_identity_exact
                    and nominal_green
                    and mismatch_rejection_green
                )
                else "RED"
            ),
        "hashes_ok":
            hashes_ok,
        "historical": {
            "jsonl_rows":
                jsonl_rows,
            "latest_requested_celex":
                len(latest),
            "mismatches":
                mismatches,
            "expected_mismatches":
                EXPECTED_X12_FINAL_MISMATCHES,
            "selected_eli_identity_exact":
                x12_mismatch_exact,
            "unparsable":
                unparsable,
            "expected_unparsable":
                EXPECTED_X12_UNPARSABLE_STORAGE_IDENTITIES,
            "storage_identity_exact":
                storage_identity_exact,
        },
        "cases":
            cases,
        "checks": {
            "nominal_green":
                nominal_green,
            "mismatch_rejection_green":
                mismatch_rejection_green,
            "wrong_act_download_attempted":
                wrong_act_download_attempted,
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

    if not (
        hashes_ok
        and x12_mismatch_exact
        and storage_identity_exact
        and nominal_green
    ):
        print(
            "P1-06X14: RED WITH BASELINE/HARNESS REGRESSION — "
            "diagnose before any product patch."
        )
        return 1

    if not mismatch_rejection_green:
        print(
            "P1-06X14: EXPECTED CLEAN RED — "
            "scrape_from_tuple currently accepts a selected ELI whose "
            "legal identity does not match the requested Type/Year/Number."
        )
        return 1

    print(
        "P1-06X14: GREEN — requested/selected legal identity is enforced."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
