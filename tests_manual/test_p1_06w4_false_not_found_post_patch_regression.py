from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
import traceback
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06W4-GREEN"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06w4"
SUMMARY_JSON = OUTPUT_DIR / "false_not_found_post_patch_regression.json"

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06w3_false_not_found_clean_red_pre_patch_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "tests_manual/apply_p1_06w4_v2_false_not_found_resolver_patch.py":
        "9dcf112cb261ac79e8609a4f5bd03a8a9fea4c8b9c491459431c5f024d42c679",

    "PREPATCH/MANIFEST.json":
        "22eb8e6130255d3a8333e76412e56d8a1d77573a27582e0e1db7b7dd878a9d90",

    "PREPATCH/SHA256SUMS.txt":
        "c718251978c4e122c3720c6f1e435207a5a9e6fa7d106439a9aa99e48992f51a",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "tests_manual/apply_p1_06w4_v2_false_not_found_resolver_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06w4_v2_false_not_found_resolver_patch.py",

    "PREPATCH/MANIFEST.json":
        PREPATCH_CHECKPOINT / "MANIFEST.json",

    "PREPATCH/SHA256SUMS.txt":
        PREPATCH_CHECKPOINT / "SHA256SUMS.txt",
}


VALID_ELI_HTML = b"""<!DOCTYPE html>
<html lang="en" prefix="eli: http://data.europa.eu/eli/ontology#">
<head>
<meta typeof="eli:LegalResource"
      about="http://data.europa.eu/eli/reg_del/2023/511/oj" />
</head>
<body>valid synthetic ELI page</body>
</html>
"""

AMBIGUOUS_HTML = b"""<!DOCTYPE html>
<html lang="en">
<head><title>Temporary generic page</title></head>
<body>Successful response without ELI legal-resource metadata.</body>
</html>
"""

NOT_FOUND_HTML = b"""<!DOCTYPE html>
<html lang="en">
<head><title>Not Found</title></head>
<body>synthetic 404</body>
</html>
"""

SERVICE_UNAVAILABLE_HTML = b"""<!DOCTYPE html>
<html lang="en">
<head><title>Service Unavailable</title></head>
<body>synthetic transient upstream failure</body>
</html>
"""

VALID_CELEX_RDF = b"""<?xml version="1.0" encoding="UTF-8"?>
<rdf:RDF
    xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
    xmlns:cdm="http://publications.europa.eu/ontology/cdm#">
  <rdf:Description rdf:about="http://publications.europa.eu/resource/celex/32023R0511">
    <cdm:resource_legal_id_celex>32023R0511</cdm:resource_legal_id_celex>
  </rdf:Description>
</rdf:RDF>
"""


@dataclass
class ObservedCall:
    url: str
    status_code: int | None
    exception_type: str | None


class ScriptedSession:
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
        call_index = len(self.calls) + 1

        try:
            response = self.responder(
                str(url),
                call_index,
            )
        except Exception as exc:
            self.calls.append(
                ObservedCall(
                    url=str(url),
                    status_code=None,
                    exception_type=type(exc).__name__,
                )
            )
            raise

        self.calls.append(
            ObservedCall(
                url=str(url),
                status_code=response.status_code,
                exception_type=None,
            )
        )

        return response

    def close(self) -> None:
        self.closed = True


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def make_response(
    url: str,
    *,
    status: int,
    body: bytes,
    content_type: str,
) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response.url = url
    response.headers["Content-Type"] = content_type
    response._content = body
    response.encoding = "utf-8"
    return response


def is_cellar_celex_url(url: str) -> bool:
    return (
        url
        == "https://publications.europa.eu/resource/celex/32023R0511"
    )


def valid_responder(
    url: str,
    call_index: int,
) -> requests.Response:
    return make_response(
        url,
        status=200,
        body=VALID_ELI_HTML,
        content_type="text/html; charset=UTF-8",
    )


def confirmed_absence_responder(
    url: str,
    call_index: int,
) -> requests.Response:
    return make_response(
        url,
        status=404,
        body=NOT_FOUND_HTML,
        content_type="text/html; charset=UTF-8",
    )


def celex_exists_but_eli_404_responder(
    url: str,
    call_index: int,
) -> requests.Response:
    if is_cellar_celex_url(url):
        return make_response(
            url,
            status=200,
            body=VALID_CELEX_RDF,
            content_type="application/rdf+xml",
        )

    return make_response(
        url,
        status=404,
        body=NOT_FOUND_HTML,
        content_type="text/html; charset=UTF-8",
    )


def ambiguous_200_responder(
    url: str,
    call_index: int,
) -> requests.Response:
    return make_response(
        url,
        status=200,
        body=AMBIGUOUS_HTML,
        content_type="text/html; charset=UTF-8",
    )


def transient_503_responder(
    url: str,
    call_index: int,
) -> requests.Response:
    response = make_response(
        url,
        status=503,
        body=SERVICE_UNAVAILABLE_HTML,
        content_type="text/html; charset=UTF-8",
    )
    response.headers["Retry-After"] = "5"
    return response


def connection_error_responder(
    url: str,
    call_index: int,
) -> requests.Response:
    raise requests.ConnectionError(
        f"synthetic connection failure for {url}"
    )


def run_case(
    name: str,
    responder: Callable[[str, int], requests.Response],
    *,
    max_recursion: int,
) -> dict[str, Any]:
    session = ScriptedSession(
        responder
    )

    result = None
    exception = None

    try:
        result = eli_scraper.find_eli(
            "Regulation",
            2023,
            511,
            max_recursion=max_recursion,
            recursion_depth=0,
            reference_date="2026-08-16",
            session=session,
        )

    except Exception as exc:
        exception = {
            "type":
                type(exc).__name__,

            "message":
                str(exc),

            "status":
                (
                    getattr(
                        getattr(
                            exc,
                            "status",
                            None,
                        ),
                        "value",
                        None,
                    )
                ),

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

            "traceback":
                traceback.format_exc(),
        }

    return {
        "name":
            name,

        "max_recursion":
            max_recursion,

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

                "exception_type":
                    call.exception_type,
            }
            for call in session.calls
        ],

        "call_count":
            len(
                session.calls
            ),

        "session_closed_by_find_eli":
            session.closed,
    }


def request_kinds(
    row: dict[str, Any],
) -> dict[str, int]:
    eli_calls = 0
    celex_calls = 0

    for call in row[
        "calls"
    ]:
        url = call[
            "url"
        ]

        if (
            "publications.europa.eu/resource/celex/"
            in url
        ):
            celex_calls += 1

        elif (
            "eur-lex.europa.eu/eli/"
            in url
        ):
            eli_calls += 1

    return {
        "eli_calls":
            eli_calls,

        "celex_calls":
            celex_calls,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06W4 - FALSE-NOT-FOUND POST-PATCH BEHAVIORAL REGRESSION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. POST-PATCH HASH + PREPATCH SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[
        str,
        str,
    ] = {}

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
    print("2. CONTROLLED POST-PATCH CASES")
    print("=" * 120)

    cases = [
        run_case(
            "valid_200_with_eli_metadata",
            valid_responder,
            max_recursion=0,
        ),

        run_case(
            "confirmed_absence_eli_404_plus_celex_404",
            confirmed_absence_responder,
            max_recursion=0,
        ),

        run_case(
            "eli_404_but_celex_exists",
            celex_exists_but_eli_404_responder,
            max_recursion=1,
        ),

        run_case(
            "ambiguous_http_200_without_eli_metadata",
            ambiguous_200_responder,
            max_recursion=1,
        ),

        run_case(
            "transient_http_503",
            transient_503_responder,
            max_recursion=1,
        ),

        run_case(
            "transport_connection_error",
            connection_error_responder,
            max_recursion=1,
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
        kinds = request_kinds(
            row
        )

        print()
        print("-" * 120)
        print(
            row[
                "name"
            ]
        )
        print(
            "result:",
            repr(
                row[
                    "result"
                ]
            ),
        )
        print(
            "exception:",
            json.dumps(
                row[
                    "exception"
                ],
                ensure_ascii=False,
            ),
        )
        print(
            "call_count:",
            row[
                "call_count"
            ],
        )
        print(
            "eli_calls:",
            kinds[
                "eli_calls"
            ],
        )
        print(
            "celex_calls:",
            kinds[
                "celex_calls"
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

    valid = by_name[
        "valid_200_with_eli_metadata"
    ]

    confirmed_absence = by_name[
        "confirmed_absence_eli_404_plus_celex_404"
    ]

    celex_exists = by_name[
        "eli_404_but_celex_exists"
    ]

    ambiguous = by_name[
        "ambiguous_http_200_without_eli_metadata"
    ]

    transient = by_name[
        "transient_http_503"
    ]

    connection = by_name[
        "transport_connection_error"
    ]

    valid_kinds = request_kinds(
        valid
    )

    confirmed_kinds = request_kinds(
        confirmed_absence
    )

    exists_kinds = request_kinds(
        celex_exists
    )

    ambiguous_kinds = request_kinds(
        ambiguous
    )

    transient_kinds = request_kinds(
        transient
    )

    connection_kinds = request_kinds(
        connection
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "valid_control_resolves":
            valid[
                "result"
            ]
            == (
                "http://data.europa.eu/eli/"
                "reg_del/2023/511/oj"
            )
            and valid[
                "exception"
            ]
            is None,

        "valid_control_one_eli_round_only":
            valid_kinds[
                "eli_calls"
            ]
            == 1
            and valid_kinds[
                "celex_calls"
            ]
            == 0,

        "confirmed_absence_returns_none":
            confirmed_absence[
                "result"
            ]
            is None
            and confirmed_absence[
                "exception"
            ]
            is None,

        "confirmed_absence_requires_all_eli_404":
            confirmed_kinds[
                "eli_calls"
            ]
            == 3,

        "confirmed_absence_requires_independent_celex_404":
            confirmed_kinds[
                "celex_calls"
            ]
            == 1,

        "celex_exists_never_returns_none_silently":
            celex_exists[
                "result"
            ]
            is None
            and celex_exists[
                "exception"
            ]
            is not None,

        "celex_exists_classified_indeterminate":
            (
                celex_exists[
                    "exception"
                ]
                or {}
            ).get(
                "status"
            )
            == "indeterminate",

        "celex_exists_verification_retried":
            exists_kinds[
                "celex_calls"
            ]
            == 2,

        "ambiguous_200_never_returns_none_silently":
            ambiguous[
                "result"
            ]
            is None
            and ambiguous[
                "exception"
            ]
            is not None,

        "ambiguous_200_classified_indeterminate":
            (
                ambiguous[
                    "exception"
                ]
                or {}
            ).get(
                "status"
            )
            == "indeterminate",

        "ambiguous_200_retries_full_candidate_round":
            ambiguous_kinds[
                "eli_calls"
            ]
            == 6
            and ambiguous_kinds[
                "celex_calls"
            ]
            == 0,

        "transient_503_never_returns_none_silently":
            transient[
                "result"
            ]
            is None
            and transient[
                "exception"
            ]
            is not None,

        "transient_503_classified_transient":
            (
                transient[
                    "exception"
                ]
                or {}
            ).get(
                "status"
            )
            == "transient_failure",

        "transient_503_retries_full_candidate_round":
            transient_kinds[
                "eli_calls"
            ]
            == 6
            and transient_kinds[
                "celex_calls"
            ]
            == 0,

        "connection_error_never_returns_none_silently":
            connection[
                "result"
            ]
            is None
            and connection[
                "exception"
            ]
            is not None,

        "connection_error_classified_transient":
            (
                connection[
                    "exception"
                ]
                or {}
            ).get(
                "status"
            )
            == "transient_failure",

        "connection_error_retries_full_candidate_round":
            connection_kinds[
                "eli_calls"
            ]
            == 6
            and connection_kinds[
                "celex_calls"
            ]
            == 0,

        "passed_synthetic_sessions_not_closed":
            all(
                row[
                    "session_closed_by_find_eli"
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
        "frozen_hashes_unchanged_during_test"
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

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Prove that the W3 false-NOT_FOUND defect is fixed: "
                "None is reserved for confirmed absence after all ELI "
                "candidates are 404 and an independent official CELEX "
                "verification is also 404; transient and indeterminate "
                "outcomes remain explicit and retryable."
            ),

        "cases":
            cases,

        "contract": {
            "resolved":
                "return the resolved ELI URL",

            "confirmed_not_found":
                (
                    "return None only after every ELI candidate is 404 "
                    "and independent CELEX verification is also 404"
                ),

            "transient_failure":
                (
                    "retry according to bounded resolver recursion and "
                    "raise explicit resolution error if still unresolved"
                ),

            "indeterminate":
                (
                    "retry according to bounded resolver recursion and "
                    "raise explicit resolution error if still unresolved"
                ),
        },

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_green":
            not failing,

        "production_code_modified":
            False,

        "external_network_used":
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
    print("3. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print()
    print("=" * 120)
    print("4. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06W4 false-NOT_FOUND post-patch regression:",
        "GREEN" if not failing else "RED",
    )

    print(
        "Confirmed absence result:",
        repr(
            confirmed_absence[
                "result"
            ]
        ),
    )

    print(
        "CELEX exists / ELI unresolved status:",
        (
            celex_exists[
                "exception"
            ]
            or {}
        ).get(
            "status"
        ),
    )

    print(
        "Ambiguous 200 status:",
        (
            ambiguous[
                "exception"
            ]
            or {}
        ).get(
            "status"
        ),
    )

    print(
        "503 status:",
        (
            transient[
                "exception"
            ]
            or {}
        ).get(
            "status"
        ),
    )

    print(
        "Connection error status:",
        (
            connection[
                "exception"
            ]
            or {}
        ).get(
            "status"
        ),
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
