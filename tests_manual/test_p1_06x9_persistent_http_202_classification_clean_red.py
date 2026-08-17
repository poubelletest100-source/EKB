from __future__ import annotations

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


PHASE = "P1-06X9-CLEAN-RED"

CELEX = "32014R0526"
DOC_TYPE = "Regulation"
YEAR = 2014
NUMBER = 526
REFERENCE_DATE = "2026-08-16"

CORE_URL = "https://synthetic.invalid/eli"

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x9"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "persistent_http_202_resolution_classification_clean_red.json"
)

X7_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x7_http_202_transport_retry_post_patch_green_20260816"
)

EXPECTED_HASHES = {
    "modules/http_client.py":
        "d4094a6336e51af80b4e71b84ccc615c8eb1b61f53bfee7156fdbd397e9bda49",

    "modules/eli_scraper.py":
        "b8407ca79cdb27af6f32ad87bc7e0b249aa38da63556eb014e761ee909c04004",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "tests_manual/test_p1_06x8_real_network_x3_x7_integration.py":
        "303fac3686557130bf06c337d964ecc69501d2a271c019b3c22038bc40c7b26c",

    "X7/MANIFEST.json":
        "6ce8d12d8688161308429843c3f7fc08c425cb5260b95e0e0010444a125cb9a8",

    "X7/SHA256SUMS.txt":
        "600f447275636aa725493ac46274c3892c83309e3bdb5553fce01f71ebd08691",
}

HASH_PATHS = {
    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "config.py":
        ROOT / "config.py",

    "tests_manual/test_p1_06x8_real_network_x3_x7_integration.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x8_real_network_x3_x7_integration.py",

    "X7/MANIFEST.json":
        X7_CHECKPOINT / "MANIFEST.json",

    "X7/SHA256SUMS.txt":
        X7_CHECKPOINT / "SHA256SUMS.txt",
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

VALID_CELEX_RDF = f"""<?xml version="1.0" encoding="UTF-8"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about="https://publications.europa.eu/resource/celex/{CELEX}" />
</rdf:RDF>
""".encode("utf-8")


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
        self.calls.append(
            {
                "url":
                    str(url),

                "kwargs":
                    kwargs,
            }
        )

        return self.responder(
            str(url),
            kwargs,
        )

    def close(self) -> None:
        self.closed = True


def is_celex_existence_url(url: str) -> bool:
    return (
        "publications.europa.eu/resource/celex/"
        in url.lower()
        and CELEX.lower()
        in url.lower()
    )


def run_case(
    name: str,
) -> dict[str, Any]:
    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> requests.Response:
        if is_celex_existence_url(url):
            return make_response(
                url=url,
                status=200,
                content=VALID_CELEX_RDF,
                content_type="application/rdf+xml",
            )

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

        "celex_existence_called":
            any(
                is_celex_existence_url(
                    row["url"]
                )
                for row in session.calls
            ),

        "external_network_used":
            False,

        "session_closed":
            session.closed,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X9 - PERSISTENT HTTP 202 RESOLUTION CLASSIFICATION CLEAN RED"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. X3/X7 HASH + X7 SEAL GATES")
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
    print("2. CONTROLLED OFFLINE RESOLUTION CASES")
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

    pending = cases["persistent_202"]
    ambiguous = cases["ambiguous_200"]
    unavailable = cases["http_503"]
    connection = cases["connection_error"]

    factual_checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "persistent_202_does_not_return_none":
            pending["result"]
            is None
            and pending["exception"]
            is not None,

        "persistent_202_current_status_observed":
            (
                pending["exception"]
                or {}
            ).get(
                "resolution_status"
            )
            == "indeterminate",

        "ambiguous_200_remains_indeterminate":
            (
                ambiguous["exception"]
                or {}
            ).get(
                "resolution_status"
            )
            == "indeterminate",

        "http_503_remains_transient":
            (
                unavailable["exception"]
                or {}
            ).get(
                "resolution_status"
            )
            == "transient_failure",

        "connection_error_remains_transient":
            (
                connection["exception"]
                or {}
            ).get(
                "resolution_status"
            )
            == "transient_failure",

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

        "external_network_not_used":
            all(
                row[
                    "external_network_used"
                ]
                is False
                for row in cases.values()
            ),

        "production_code_unmodified":
            True,
    }

    product_contract_checks = {
        "persistent_202_classified_transient":
            (
                pending["exception"]
                or {}
            ).get(
                "resolution_status"
            )
            == "transient_failure",
    }

    checks = {
        **factual_checks,
        **product_contract_checks,
    }

    final_hashes = {
        name:
            digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    checks[
        "hashes_unchanged"
    ] = (
        final_hashes
        == EXPECTED_HASHES
    )

    expected_clean_red = [
        "persistent_202_classified_transient",
    ]

    actual_failures = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    clean_red_exact = (
        actual_failures
        == expected_clean_red
    )

    print()
    print("=" * 120)
    print("3. CLEAN RED ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print(
        "expected_clean_red_failure_set_exact =>",
        (
            "PASS"
            if clean_red_exact
            else "FAIL"
        ),
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Prove that a persistent HTTP 202 remaining after "
                "the shared transport retry horizon is semantically "
                "a TRANSIENT_FAILURE, not INDETERMINATE."
            ),

        "real_world_evidence":
            {
                "x8":
                    (
                        "Real EUR-Lex returned persistent HTTP 202 after "
                        "all X7 transport retries across multiple semantic "
                        "resolution sessions; find_eli raised "
                        "_EliResolutionError(status=indeterminate)."
                    ),
            },

        "cases":
            cases,

        "factual_checks":
            factual_checks,

        "product_contract_checks":
            product_contract_checks,

        "expected_clean_red_failures":
            expected_clean_red,

        "actual_failures":
            actual_failures,

        "clean_red_exact":
            clean_red_exact,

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
    print("4. RESULT")
    print("=" * 120)

    print(
        "Expected CLEAN RED failures:",
        expected_clean_red,
    )

    print(
        "Actual failing checks:",
        actual_failures,
    )

    print(
        "Overall P1-06X9 persistent HTTP 202 classification contract:",
        (
            "CLEAN RED"
            if clean_red_exact
            else "HARNESS/UNEXPECTED RED"
        ),
    )

    print(
        "Persistent 202 current status:",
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
        "Production code modified:",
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
        1
        if clean_red_exact
        else 2
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
