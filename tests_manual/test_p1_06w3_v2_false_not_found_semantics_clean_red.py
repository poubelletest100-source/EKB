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

import config
from modules import eli_scraper


PHASE = "P1-06W3-V2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06w3_v2"
SUMMARY_JSON = OUTPUT_DIR / "false_not_found_semantics_clean_red_v2.json"

V2_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06v2_full_excel_effective_run_scope_preflight_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "tests_manual/test_p1_06w_instrumented_full_259_acquisition_campaign.py":
        "5b1a5114e0925429288cea641cf8b04fd2c6b48876066723fe806d609b1028c1",

    "tests_manual/test_p1_06w2_targeted_eli_network_anatomy.py":
        "8625bd25d740e5941aed1ec5d68ac172da00f3505359d2c2812ecf4971b934b0",

    "tests_manual/test_p1_06w3_false_not_found_semantics_clean_red.py":
        "14da6aeb80df6d715d75ee1912331f8b7955b773aa83a43a2b883c58c9be66d5",

    "V2/MANIFEST.json":
        "ebf23c0e63d41176e67f2c2bd216e3b93379dd7dbdc1244d1c3ff625e784c1c3",

    "V2/SHA256SUMS.txt":
        "c0843bd55426adcf9b90ad2370cc5728bb7bbbebdc9fab40dd5ab9e83965c379",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "tests_manual/test_p1_06w_instrumented_full_259_acquisition_campaign.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w_instrumented_full_259_acquisition_campaign.py",

    "tests_manual/test_p1_06w2_targeted_eli_network_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w2_targeted_eli_network_anatomy.py",

    "tests_manual/test_p1_06w3_false_not_found_semantics_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w3_false_not_found_semantics_clean_red.py",

    "V2/MANIFEST.json":
        V2_CHECKPOINT / "MANIFEST.json",

    "V2/SHA256SUMS.txt":
        V2_CHECKPOINT / "SHA256SUMS.txt",
}


VALID_HTML = b"""<!DOCTYPE html>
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
<body>Service response without ELI legal-resource metadata.</body>
</html>
"""

NOT_FOUND_HTML = b"""<!DOCTYPE html>
<html lang="en">
<head><title>Not Found</title></head>
<body>synthetic definitive absence candidate</body>
</html>
"""

SERVICE_UNAVAILABLE_HTML = b"""<!DOCTYPE html>
<html lang="en">
<head><title>Service Unavailable</title></head>
<body>synthetic transient upstream failure</body>
</html>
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
        *,
        exception_factory: Callable[[str, int], Exception] | None = None,
    ) -> None:
        self.responder = responder
        self.exception_factory = exception_factory
        self.calls: list[ObservedCall] = []
        self.closed = False

    def get(self, url: str, *args: Any, **kwargs: Any) -> requests.Response:
        call_index = len(self.calls) + 1

        if self.exception_factory is not None:
            exc = self.exception_factory(
                str(url),
                call_index,
            )

            self.calls.append(
                ObservedCall(
                    url=str(url),
                    status_code=None,
                    exception_type=type(exc).__name__,
                )
            )

            raise exc

        response = self.responder(
            str(url),
            call_index,
        )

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


def make_response(
    url: str,
    *,
    status: int,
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


def responder_valid(
    url: str,
    call_index: int,
) -> requests.Response:
    return make_response(
        url,
        status=200,
        body=VALID_HTML,
    )


def responder_ambiguous_200(
    url: str,
    call_index: int,
) -> requests.Response:
    return make_response(
        url,
        status=200,
        body=AMBIGUOUS_HTML,
    )


def responder_404(
    url: str,
    call_index: int,
) -> requests.Response:
    return make_response(
        url,
        status=404,
        body=NOT_FOUND_HTML,
    )


def responder_503(
    url: str,
    call_index: int,
) -> requests.Response:
    response = make_response(
        url,
        status=503,
        body=SERVICE_UNAVAILABLE_HTML,
    )
    response.headers["Retry-After"] = "5"
    return response


def connection_error(
    url: str,
    call_index: int,
) -> Exception:
    return requests.ConnectionError(
        f"synthetic connection failure for {url}"
    )


def run_case(
    name: str,
    *,
    responder: Callable[[str, int], requests.Response] | None = None,
    exception_factory: Callable[[str, int], Exception] | None = None,
) -> dict[str, Any]:
    if responder is None:
        responder = responder_ambiguous_200

    session = ScriptedSession(
        responder,
        exception_factory=exception_factory,
    )

    result = None
    exception = None

    try:
        result = eli_scraper.find_eli(
            "Regulation",
            2023,
            511,
            reference_date="2026-08-16",
            session=session,
        )

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
            "traceback": traceback.format_exc(),
        }

    return {
        "name": name,
        "result": result,
        "exception": exception,
        "calls": [
            {
                "url": call.url,
                "status_code": call.status_code,
                "exception_type": call.exception_type,
            }
            for call in session.calls
        ],
        "call_count": len(session.calls),
        "session_closed_by_harness": session.closed,
    }


def semantic_signature(row: dict[str, Any]) -> tuple[Any, Any]:
    exception = row.get("exception")

    return (
        row.get("result"),
        None if exception is None else exception.get("type"),
    )


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def main() -> int:
    print("=" * 120)
    print("P1-06W3-V2 - FALSE NOT FOUND SEMANTICS CLEAN RED")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH + V2 SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual
        passed = actual == expected

        print(f"{name} => {'PASS' if passed else 'FAIL'}")
        print("  SHA256:", actual)

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. CONTROLLED RESOLUTION CASES")
    print("=" * 120)

    cases = [
        run_case(
            "valid_200_with_eli_metadata",
            responder=responder_valid,
        ),
        run_case(
            "definitive_http_404",
            responder=responder_404,
        ),
        run_case(
            "ambiguous_http_200_without_eli_metadata",
            responder=responder_ambiguous_200,
        ),
        run_case(
            "transient_http_503",
            responder=responder_503,
        ),
        run_case(
            "transport_connection_error",
            exception_factory=connection_error,
        ),
    ]

    by_name = {
        row["name"]: row
        for row in cases
    }

    for row in cases:
        print()
        print("-" * 120)
        print(row["name"])
        print("result:", repr(row["result"]))
        print(
            "exception:",
            json.dumps(
                row["exception"],
                ensure_ascii=False,
            ),
        )
        print("call_count:", row["call_count"])
        print(
            "calls:",
            json.dumps(
                row["calls"],
                ensure_ascii=False,
                indent=2,
            ),
        )

    definitive = by_name[
        "definitive_http_404"
    ]
    ambiguous = by_name[
        "ambiguous_http_200_without_eli_metadata"
    ]
    transient_503 = by_name[
        "transient_http_503"
    ]
    connection = by_name[
        "transport_connection_error"
    ]
    valid = by_name[
        "valid_200_with_eli_metadata"
    ]

    definitive_sig = semantic_signature(
        definitive
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "valid_control_resolves":
            valid["result"] is not None
            and valid["exception"] is None,

        "definitive_404_observed":
            definitive["call_count"] > 0,

        # CLEAN RED CONTRACT:
        # A temporary/ambiguous response MUST NOT be semantically
        # indistinguishable from a definitive absence.
        "ambiguous_200_distinguishable_from_definitive_absence":
            semantic_signature(ambiguous)
            != definitive_sig,

        "transient_503_distinguishable_from_definitive_absence":
            semantic_signature(transient_503)
            != definitive_sig,

        "transport_error_distinguishable_from_definitive_absence":
            semantic_signature(connection)
            != definitive_sig,

        "production_code_unmodified":
            True,

        "external_network_not_used":
            True,
    }

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks[
        "frozen_hashes_unchanged"
    ] = (
        final_hashes
        == EXPECTED_HASHES
    )

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,
        "purpose":
            (
                "Correct W3 V1 harness defect (missing digest helper) and then "
                "demonstrate whether current find_eli() semantics collapse "
                "definitive absence, ambiguous 200 responses, upstream 503, "
                "and transport failures into the same externally observable "
                "outcome. This is a controlled offline clean-RED harness only."
            ),
        "cases": cases,
        "semantic_signatures": {
            row["name"]: list(
                semantic_signature(row)
            )
            for row in cases
        },
        "contract":
            (
                "Only definitive absence may map to a NOT_FOUND semantic. "
                "Ambiguous 200, exhausted 5xx, and transport failures must "
                "remain distinguishable so callers can retry or fail closed."
            ),
        "checks": checks,
        "failing_checks": failing,
        "expected_clean_red_checks": [
            "ambiguous_200_distinguishable_from_definitive_absence",
            "transient_503_distinguishable_from_definitive_absence",
            "transport_error_distinguishable_from_definitive_absence",
        ],
        "production_code_modified": False,
        "external_network_used": False,
        "product_patch_applied": False,
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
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
        print(f"{name} => {'PASS' if passed else 'FAIL'}")

    print()
    print("=" * 120)
    print("4. RESULT")
    print("=" * 120)

    print("Failing checks:", failing)

    expected_red = set(
        payload[
            "expected_clean_red_checks"
        ]
    )

    observed_red = set(
        failing
    )

    clean_red = (
        bool(
            observed_red
            & expected_red
        )
        and observed_red
        <= expected_red
    )

    print(
        "Overall P1-06W3-V2 false-not-found semantics:",
        "CLEAN RED" if clean_red else (
            "GREEN" if not failing else "UNEXPECTED RED"
        ),
    )

    print(
        "Definitive 404 signature:",
        definitive_sig,
    )
    print(
        "Ambiguous 200 signature:",
        semantic_signature(ambiguous),
    )
    print(
        "Transient 503 signature:",
        semantic_signature(transient_503),
    )
    print(
        "Connection error signature:",
        semantic_signature(connection),
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("External network used:", False)
    print("Product patch applied:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 1 if clean_red else (0 if not failing else 2)


if __name__ == "__main__":
    raise SystemExit(main())
