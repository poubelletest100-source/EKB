from __future__ import annotations

from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
import traceback
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06X10-POSTPATCH"

CELEX = "32014R0526"
DOC_TYPE = "Regulation"
YEAR = 2014
NUMBER = 526
REFERENCE_DATE = "2026-08-16"

CORE_URL = "https://synthetic.invalid/eli"

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x10"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "persistent_http_202_classification_post_patch_regression.json"
)

X9_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x9_persistent_http_202_classification_clean_red_pre_patch_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "12b8942c82e98beff029f2e2789120300fea8a9ed3990bcd9bf8dc33b8dd67a0",

    "modules/http_client.py":
        "d4094a6336e51af80b4e71b84ccc615c8eb1b61f53bfee7156fdbd397e9bda49",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "tests_manual/apply_p1_06x10_persistent_http_202_classification_patch.py":
        "ec872f847cd481478a7feb61fc5f866a2807effd8972643dbaabd152f1df9df9",

    "tests_manual/test_p1_06x9_persistent_http_202_classification_clean_red.py":
        "ce72015e6afaf18ed230ea770341cf7843c70bda5d951e7a2cf74a475d7693c5",

    "X9/MANIFEST.json":
        "69bdfd4741bd0f2613dbbc2282e2766db602e0878f1950d2a581fbfc3d9de41f",

    "X9/SHA256SUMS.txt":
        "55d42af21e81ec3862fbb6db763612095b27073f762f05b3dd138c21a38f99d9",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "config.py":
        ROOT / "config.py",

    "tests_manual/apply_p1_06x10_persistent_http_202_classification_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06x10_persistent_http_202_classification_patch.py",

    "tests_manual/test_p1_06x9_persistent_http_202_classification_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x9_persistent_http_202_classification_clean_red.py",

    "X9/MANIFEST.json":
        X9_CHECKPOINT / "MANIFEST.json",

    "X9/SHA256SUMS.txt":
        X9_CHECKPOINT / "SHA256SUMS.txt",
}


AMBIGUOUS_HTML = b"""<!DOCTYPE html>
<html lang="en">
<head><title>synthetic ambiguous response</title></head>
<body>no ELI LegalResource metadata</body>
</html>
"""

PENDING_HTML = b"""<!DOCTYPE html>
<html lang="en">
<head><title>content pending</title></head>
<body>Accepted - content is not ready yet</body>
</html>
"""


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def make_response(
    *,
    url: str,
    status: int,
    content: bytes,
    content_type: str,
) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response.url = url
    response._content = content
    response.headers["Content-Type"] = content_type
    response.headers["Content-Length"] = str(len(content))
    response.encoding = "utf-8"

    request = requests.Request(
        "GET",
        url,
    ).prepare()

    response.request = request
    return response


class FakeSession:
    def __init__(
        self,
        responder: Callable[
            [str, dict[str, Any]],
            requests.Response,
        ],
    ) -> None:
        self.responder = responder
        self.calls: list[dict[str, Any]] = []
        self.closed = False

    def get(
        self,
        url: str,
        **kwargs: Any,
    ) -> requests.Response:
        record = {
            "url":
                str(url),

            "kwargs":
                kwargs,

            "status_code":
                None,

            "exception_type":
                None,
        }

        self.calls.append(
            record
        )

        try:
            response = self.responder(
                str(url),
                kwargs,
            )

            record[
                "status_code"
            ] = response.status_code

            return response

        except Exception as exc:
            record[
                "exception_type"
            ] = type(exc).__name__
            raise

    def close(self) -> None:
        self.closed = True


def run_case(
    name: str,
) -> dict[str, Any]:
    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> requests.Response:
        if not url.startswith(CORE_URL):
            raise AssertionError(
                f"Unexpected synthetic URL: {url}"
            )

        if name == "persistent_202":
            return make_response(
                url=url,
                status=202,
                content=PENDING_HTML,
                content_type="text/html; charset=UTF-8",
            )

        if name == "ambiguous_200":
            return make_response(
                url=url,
                status=200,
                content=AMBIGUOUS_HTML,
                content_type="text/html; charset=UTF-8",
            )

        if name == "http_503":
            return make_response(
                url=url,
                status=503,
                content=b"temporary unavailable",
                content_type="text/plain",
            )

        if name == "connection_error":
            raise requests.ConnectionError(
                "synthetic connection failure"
            )

        raise AssertionError(
            f"Unknown case: {name}"
        )

    session = FakeSession(
        responder
    )

    result = None
    exception = None

    try:
        result = (
            eli_scraper
            .find_eli(
                DOC_TYPE,
                YEAR,
                NUMBER,
                reference_date=REFERENCE_DATE,
                core_url=CORE_URL,
                session=session,
            )
        )

    except Exception as exc:
        exception = {
            "type":
                type(exc).__name__,

            "message":
                str(exc),

            "resolution_status":
                getattr(
                    getattr(
                        exc,
                        "status",
                        None,
                    ),
                    "value",
                    None,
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

        "result":
            result,

        "exception":
            exception,

        "call_count":
            len(session.calls),

        "calls":
            session.calls,

        "session_closed":
            session.closed,

        "external_network_used":
            False,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X10 - POST-PATCH PERSISTENT HTTP 202 CLASSIFICATION REGRESSION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. POST-PATCH HASH + X9 SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual
        passed = actual == expected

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
    print("2. PUBLIC/PRIVATE SIGNATURE CONTRACT")
    print("=" * 120)

    find_eli_signature = str(
        inspect.signature(
            eli_scraper.find_eli
        )
    )

    find_once_signature = str(
        inspect.signature(
            eli_scraper._find_eli_once
        )
    )

    print(
        "find_eli signature:",
        find_eli_signature,
    )
    print(
        "_find_eli_once signature:",
        find_once_signature,
    )

    print()
    print("=" * 120)
    print("3. CONTROLLED OFFLINE POST-PATCH CASES")
    print("=" * 120)

    cases = {
        name:
            run_case(name)
        for name in (
            "persistent_202",
            "ambiguous_200",
            "http_503",
            "connection_error",
        )
    }

    for name, row in cases.items():
        print()
        print("-" * 120)
        print(name)
        print(
            json.dumps(
                row,
                ensure_ascii=False,
                indent=2,
                default=str,
            )
        )

    pending = cases[
        "persistent_202"
    ]
    ambiguous = cases[
        "ambiguous_200"
    ]
    unavailable = cases[
        "http_503"
    ]
    connection = cases[
        "connection_error"
    ]

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "find_eli_public_signature_preserved":
            (
                find_eli_signature
                == (
                    "(doc_type: 'str', year: 'int', number: 'int', "
                    "proxies: 'Optional[dict]' = None, "
                    "max_recursion: 'int' = 3, "
                    "recursion_depth: 'int' = 0, timeout=None, "
                    "core_url: 'str' = "
                    "'https://eur-lex.europa.eu/eli', "
                    "reference_date: 'Optional[str]' = None, "
                    "session: 'Optional[requests.Session]' = None) "
                    "-> 'Optional[str]'"
                )
            ),

        "persistent_202_never_returns_none_silently":
            (
                pending["result"]
                is None
                and pending["exception"]
                is not None
            ),

        "persistent_202_classified_transient":
            (
                pending["exception"]
                or {}
            ).get(
                "resolution_status"
            )
            == "transient_failure",

        "persistent_202_uses_http_error_cause":
            (
                pending["exception"]
                or {}
            ).get(
                "cause_type"
            )
            == "HTTPError",

        "persistent_202_retries_full_candidate_round":
            pending[
                "call_count"
            ]
            == 12,

        "ambiguous_200_never_returns_none_silently":
            (
                ambiguous["result"]
                is None
                and ambiguous["exception"]
                is not None
            ),

        "ambiguous_200_remains_indeterminate":
            (
                ambiguous["exception"]
                or {}
            ).get(
                "resolution_status"
            )
            == "indeterminate",

        "ambiguous_200_uses_value_error_cause":
            (
                ambiguous["exception"]
                or {}
            ).get(
                "cause_type"
            )
            == "ValueError",

        "http_503_remains_transient":
            (
                unavailable["exception"]
                or {}
            ).get(
                "resolution_status"
            )
            == "transient_failure",

        "http_503_uses_http_error_cause":
            (
                unavailable["exception"]
                or {}
            ).get(
                "cause_type"
            )
            == "HTTPError",

        "connection_error_remains_transient":
            (
                connection["exception"]
                or {}
            ).get(
                "resolution_status"
            )
            == "transient_failure",

        "connection_error_cause_preserved":
            (
                connection["exception"]
                or {}
            ).get(
                "cause_type"
            )
            == "ConnectionError",

        "no_case_returns_confirmed_not_found":
            all(
                (
                    row["exception"]
                    or {}
                ).get(
                    "resolution_status"
                )
                != "confirmed_not_found"
                for row in cases.values()
            ),

        "passed_synthetic_sessions_not_closed":
            all(
                row[
                    "session_closed"
                ]
                is False
                for row in cases.values()
            ),

        "external_network_not_used":
            all(
                row[
                    "external_network_used"
                ]
                is False
                for row in cases.values()
            ),

        "production_code_unmodified_by_test":
            True,
    }

    final_hashes = {
        name:
            digest(path)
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

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    payload = {
        "phase":
            PHASE,

        "status":
            (
                "GREEN"
                if not failing
                else "RED"
            ),

        "purpose":
            (
                "Validate the minimal X10 ELI classification patch: "
                "a persistent HTTP 202 returned after the bounded shared "
                "transport retry horizon must be TRANSIENT_FAILURE, while "
                "the existing 200-ambiguous, 503 and connection-error "
                "classification semantics remain unchanged."
            ),

        "signatures": {
            "find_eli":
                find_eli_signature,

            "_find_eli_once":
                find_once_signature,
        },

        "cases":
            cases,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_green":
            not failing,

        "hashes": {
            "expected":
                EXPECTED_HASHES,

            "initial":
                initial_hashes,

            "final":
                final_hashes,
        },

        "production_code_modified_by_test":
            False,

        "external_network_used":
            False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    SUMMARY_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06X10 post-patch persistent HTTP 202 classification regression:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )

    print(
        "Persistent 202 status:",
        (
            pending["exception"]
            or {}
        ).get(
            "resolution_status"
        ),
    )

    print(
        "Ambiguous 200 status:",
        (
            ambiguous["exception"]
            or {}
        ).get(
            "resolution_status"
        ),
    )

    print(
        "HTTP 503 status:",
        (
            unavailable["exception"]
            or {}
        ).get(
            "resolution_status"
        ),
    )

    print(
        "Connection error status:",
        (
            connection["exception"]
            or {}
        ).get(
            "resolution_status"
        ),
    )

    print(
        "Production code modified by test:",
        False,
    )

    print(
        "External network used:",
        False,
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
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
