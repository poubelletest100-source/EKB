from __future__ import annotations

from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.http_client import build_session


PHASE = "P1-06X6-CLEAN-RED"

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x6"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "http_202_transport_retry_clean_red.json"
)

X3_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x3_per_format_fallback_post_patch_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "b8407ca79cdb27af6f32ad87bc7e0b249aa38da63556eb014e761ee909c04004",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06x5_http_202_transport_resolution_anatomy.py":
        "11dd2d0ebb99c58f0347394e80671f3f88905da0768ab59e8085e88ea92126a3",

    "X3/MANIFEST.json":
        "477ec54887185bd9baf231d4238a84cc1a131c395ab4cea817effd724ce48492",

    "X3/SHA256SUMS.txt":
        "2ff53bc955e29e468b2c527f73e1fd3610dd526401be4ae1531b7811c7a749d8",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06x5_http_202_transport_resolution_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x5_http_202_transport_resolution_anatomy.py",

    "X3/MANIFEST.json":
        X3_CHECKPOINT / "MANIFEST.json",

    "X3/SHA256SUMS.txt":
        X3_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


class SequenceServer:
    def __init__(
        self,
        statuses: list[int],
    ) -> None:
        self.statuses = list(
            statuses
        )
        self.requests: list[
            dict[str, Any]
        ] = []
        self.lock = threading.Lock()

        outer = self

        class Handler(
            BaseHTTPRequestHandler
        ):
            protocol_version = "HTTP/1.1"

            def do_GET(
                self,
            ) -> None:
                with outer.lock:
                    index = len(
                        outer.requests
                    )

                    status = (
                        outer.statuses[
                            index
                        ]
                        if index
                        < len(
                            outer.statuses
                        )
                        else outer.statuses[
                            -1
                        ]
                    )

                    outer.requests.append(
                        {
                            "index":
                                index + 1,

                            "method":
                                "GET",

                            "path":
                                self.path,

                            "status":
                                status,
                        }
                    )

                if status == 202:
                    body = b""

                    self.send_response(
                        202
                    )
                    self.send_header(
                        "Content-Type",
                        "text/html; charset=UTF-8",
                    )
                    self.send_header(
                        "Content-Length",
                        "0",
                    )
                    self.end_headers()
                    return

                body = (
                    b"READY-CONTENT"
                )

                self.send_response(
                    status
                )
                self.send_header(
                    "Content-Type",
                    "text/plain; charset=UTF-8",
                )
                self.send_header(
                    "Content-Length",
                    str(
                        len(
                            body
                        )
                    ),
                )
                self.end_headers()
                self.wfile.write(
                    body
                )

            def log_message(
                self,
                format: str,
                *args: Any,
            ) -> None:
                return

        self.server = (
            ThreadingHTTPServer(
                (
                    "127.0.0.1",
                    0,
                ),
                Handler,
            )
        )

        self.thread = threading.Thread(
            target=self.server.serve_forever,
            daemon=True,
        )

    @property
    def url(
        self,
    ) -> str:
        host, port = (
            self.server.server_address
        )

        return (
            f"http://{host}:{port}"
            "/resource"
        )

    def __enter__(
        self,
    ) -> "SequenceServer":
        self.thread.start()
        return self

    def __exit__(
        self,
        exc_type,
        exc,
        tb,
    ) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(
            timeout=5
        )


def retry_contract(
) -> dict[str, Any]:
    session = build_session(
        None
    )

    try:
        adapter = (
            session.get_adapter(
                "http://"
            )
        )

        retry = (
            adapter.max_retries
        )

        return {
            "total":
                retry.total,

            "connect":
                retry.connect,

            "read":
                retry.read,

            "status":
                retry.status,

            "backoff_factor":
                retry.backoff_factor,

            "status_forcelist":
                list(
                    retry.status_forcelist
                ),

            "allowed_methods":
                (
                    sorted(
                        retry.allowed_methods
                    )
                    if retry.allowed_methods
                    else None
                ),

            "respect_retry_after_header":
                retry.respect_retry_after_header,
        }

    finally:
        session.close()


def run_sequence(
    statuses: list[int],
) -> dict[str, Any]:
    with SequenceServer(
        statuses
    ) as local:
        session = build_session(
            None
        )

        response = None
        exception = None

        try:
            response = session.get(
                local.url,
                timeout=(
                    3,
                    10,
                ),
            )

        except Exception as exc:
            exception = {
                "type":
                    type(
                        exc
                    ).__name__,

                "message":
                    str(
                        exc
                    ),
            }

        finally:
            session.close()

        return {
            "configured_statuses":
                statuses,

            "request_count":
                len(
                    local.requests
                ),

            "requests":
                local.requests,

            "exception":
                exception,

            "final_status":
                (
                    response.status_code
                    if response
                    is not None
                    else None
                ),

            "final_body":
                (
                    response.text
                    if response
                    is not None
                    else None
                ),
        }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X6 - HTTP 202 -> 200 TRANSPORT RETRY CLEAN RED"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + X3 SEAL GATES")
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
    print("2. CURRENT RETRY CONTRACT")
    print("=" * 120)

    retry = retry_contract()

    print(
        json.dumps(
            retry,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("3. LOCAL 503 -> 200 CONTROL")
    print("=" * 120)

    control_503 = run_sequence(
        [
            503,
            200,
        ]
    )

    print(
        json.dumps(
            control_503,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("4. LOCAL 202 -> 200 TARGET")
    print("=" * 120)

    target_202 = run_sequence(
        [
            202,
            200,
        ]
    )

    print(
        json.dumps(
            target_202,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    factual_checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "retry_total_4":
            retry.get(
                "total"
            )
            == 4,

        "retry_backoff_1_5":
            retry.get(
                "backoff_factor"
            )
            == 1.5,

        "retry_get_enabled":
            "GET"
            in (
                retry.get(
                    "allowed_methods"
                )
                or []
            ),

        "current_status_forcelist_excludes_202":
            202
            not in (
                retry.get(
                    "status_forcelist"
                )
                or []
            ),

        "503_control_retries":
            (
                control_503[
                    "exception"
                ]
                is None
                and control_503[
                    "request_count"
                ]
                == 2
                and control_503[
                    "final_status"
                ]
                == 200
                and control_503[
                    "final_body"
                ]
                == "READY-CONTENT"
            ),

        "202_first_response_observed":
            (
                target_202[
                    "request_count"
                ]
                >= 1
                and target_202[
                    "requests"
                ][
                    0
                ][
                    "status"
                ]
                == 202
            ),

        "external_network_not_used":
            True,

        "production_code_unmodified":
            True,
    }

    product_contract_checks = {
        "202_is_retried":
            target_202[
                "request_count"
            ]
            == 2,

        "202_then_200_recovers":
            (
                target_202[
                    "exception"
                ]
                is None
                and target_202[
                    "final_status"
                ]
                == 200
                and target_202[
                    "final_body"
                ]
                == "READY-CONTENT"
            ),
    }

    all_checks = {
        **factual_checks,
        **product_contract_checks,
    }

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    all_checks[
        "hashes_unchanged"
    ] = (
        final_hashes
        == EXPECTED_HASHES
    )

    expected_clean_red = [
        "202_is_retried",
        "202_then_200_recovers",
    ]

    actual_failures = [
        name
        for name, passed
        in all_checks.items()
        if not passed
    ]

    clean_red_exact = (
        actual_failures
        == expected_clean_red
    )

    print()
    print("=" * 120)
    print("5. CLEAN RED ASSERTIONS")
    print("=" * 120)

    for name, passed in all_checks.items():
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
                "Controlled local proof that EUR-Lex-style HTTP 202 "
                "responses are not retried by the current shared transport, "
                "while existing 503 retry behavior remains functional."
            ),

        "real_world_evidence":
            {
                "x4":
                    (
                        "EUR-Lex ELI/XML/PDF returned HTTP 202 and prevented "
                        "the real 32014R0526 scrape from starting."
                    ),

                "x5":
                    (
                        "The same endpoints later returned HTTP 200 and the "
                        "real production path succeeded, proving the 202 "
                        "regime was transient."
                    ),
            },

        "retry_contract":
            retry,

        "control_503":
            control_503,

        "target_202":
            target_202,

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
    print("6. RESULT")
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
        "Overall P1-06X6 HTTP 202 transport contract:",
        (
            "CLEAN RED"
            if clean_red_exact
            else "HARNESS/UNEXPECTED RED"
        ),
    )

    print(
        "503 control request count:",
        control_503[
            "request_count"
        ],
    )

    print(
        "503 control final status:",
        control_503[
            "final_status"
        ],
    )

    print(
        "202 target request count:",
        target_202[
            "request_count"
        ],
    )

    print(
        "202 target final status:",
        target_202[
            "final_status"
        ],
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
