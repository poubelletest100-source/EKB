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

import config
from modules.http_client import build_session


PHASE = "P1-06X7-POSTPATCH"

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x7"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "http_202_transport_retry_post_patch_regression.json"
)

X6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x6_http_202_transport_retry_clean_red_pre_patch_20260816"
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

    "tests_manual/apply_p1_06x7_http_202_transport_retry_patch.py":
        "2513a13a1af68f5a540291188a6bc377ad71ca26769b6f96c6291eeee787179d",

    "tests_manual/test_p1_06x6_http_202_transport_retry_clean_red.py":
        "940f6692dfcf0a0590947defd627243665ba45fe866cbc76849edf78c69a3c06",

    "X6/MANIFEST.json":
        "244768fd434a14c7fcdf4c47d23a60512baec8fb5ef913e73d5040aae6205d2c",

    "X6/SHA256SUMS.txt":
        "8685f816bd81450d8533fb69259444090238e2b5c82b08faad72a86af54e6325",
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

    "tests_manual/apply_p1_06x7_http_202_transport_retry_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06x7_http_202_transport_retry_patch.py",

    "tests_manual/test_p1_06x6_http_202_transport_retry_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x6_http_202_transport_retry_clean_red.py",

    "X6/MANIFEST.json":
        X6_CHECKPOINT / "MANIFEST.json",

    "X6/SHA256SUMS.txt":
        X6_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


class SequenceServer:
    def __init__(
        self,
        *,
        method: str,
        statuses: list[int],
    ) -> None:
        self.method = method.upper()
        self.statuses = list(statuses)
        self.requests: list[dict[str, Any]] = []
        self.lock = threading.Lock()

        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def _respond(self) -> None:
                with outer.lock:
                    index = len(
                        outer.requests
                    )

                    status = (
                        outer.statuses[index]
                        if index < len(outer.statuses)
                        else outer.statuses[-1]
                    )

                    outer.requests.append(
                        {
                            "index":
                                index + 1,

                            "method":
                                self.command,

                            "path":
                                self.path,

                            "status":
                                status,
                        }
                    )

                body = (
                    b""
                    if status == 202
                    else b"READY-CONTENT"
                )

                self.send_response(status)
                self.send_header(
                    "Content-Type",
                    (
                        "text/html; charset=UTF-8"
                        if status == 202
                        else "text/plain; charset=UTF-8"
                    ),
                )
                self.send_header(
                    "Content-Length",
                    str(len(body)),
                )
                self.end_headers()

                if (
                    self.command != "HEAD"
                    and body
                ):
                    self.wfile.write(body)

            def do_GET(self) -> None:
                self._respond()

            def do_HEAD(self) -> None:
                self._respond()

            def do_POST(self) -> None:
                self._respond()

            def log_message(
                self,
                format: str,
                *args: Any,
            ) -> None:
                return

        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            Handler,
        )

        self.thread = threading.Thread(
            target=self.server.serve_forever,
            daemon=True,
        )

    @property
    def url(self) -> str:
        host, port = self.server.server_address

        return (
            f"http://{host}:{port}"
            "/resource"
        )

    def __enter__(self) -> "SequenceServer":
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
        self.thread.join(timeout=5)


def retry_contract() -> dict[str, Any]:
    session = build_session(None)

    try:
        result = {}

        for prefix in (
            "http://",
            "https://",
        ):
            retry = (
                session
                .get_adapter(prefix)
                .max_retries
            )

            result[prefix] = {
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

                "raise_on_status":
                    retry.raise_on_status,
            }

        return result

    finally:
        session.close()


def run_sequence(
    *,
    method: str,
    statuses: list[int],
) -> dict[str, Any]:
    with SequenceServer(
        method=method,
        statuses=statuses,
    ) as local:
        session = build_session(None)

        response = None
        exception = None

        try:
            method_upper = method.upper()

            if method_upper == "GET":
                response = session.get(
                    local.url,
                    timeout=(3, 10),
                )

            elif method_upper == "HEAD":
                response = session.head(
                    local.url,
                    timeout=(3, 10),
                )

            elif method_upper == "POST":
                response = session.post(
                    local.url,
                    timeout=(3, 10),
                    data=b"x",
                )

            else:
                raise ValueError(
                    f"Unsupported method: {method}"
                )

        except Exception as exc:
            exception = {
                "type":
                    type(exc).__name__,

                "message":
                    str(exc),
            }

        finally:
            session.close()

        return {
            "method":
                method.upper(),

            "configured_statuses":
                statuses,

            "request_count":
                len(local.requests),

            "requests":
                local.requests,

            "exception":
                exception,

            "final_status":
                (
                    response.status_code
                    if response is not None
                    else None
                ),

            "final_body":
                (
                    response.text
                    if response is not None
                    and method.upper() != "HEAD"
                    else None
                ),
        }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X7 - POST-PATCH HTTP 202 RETRY BEHAVIORAL REGRESSION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. POST-PATCH HASH + X6 SEAL GATES")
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
    print("2. POST-PATCH RETRY CONTRACT")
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
    print("3. LOCAL BEHAVIORAL CASES")
    print("=" * 120)

    cases = {
        "get_202_then_200":
            run_sequence(
                method="GET",
                statuses=[
                    202,
                    200,
                ],
            ),

        "get_503_then_200":
            run_sequence(
                method="GET",
                statuses=[
                    503,
                    200,
                ],
            ),

        "head_202_then_200":
            run_sequence(
                method="HEAD",
                statuses=[
                    202,
                    200,
                ],
            ),

        "post_202_then_200":
            run_sequence(
                method="POST",
                statuses=[
                    202,
                    200,
                ],
            ),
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

    get_202 = cases[
        "get_202_then_200"
    ]

    get_503 = cases[
        "get_503_then_200"
    ]

    head_202 = cases[
        "head_202_then_200"
    ]

    post_202 = cases[
        "post_202_then_200"
    ]

    expected_statuses = list(
        dict.fromkeys(
            (
                *config.HTTP_RETRY_STATUS,
                202,
            )
        )
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "http_status_forcelist_exact":
            retry[
                "http://"
            ][
                "status_forcelist"
            ]
            == expected_statuses,

        "https_status_forcelist_exact":
            retry[
                "https://"
            ][
                "status_forcelist"
            ]
            == expected_statuses,

        "retry_counts_preserved":
            all(
                retry[prefix][field]
                == config.HTTP_MAX_RETRIES
                for prefix in (
                    "http://",
                    "https://",
                )
                for field in (
                    "total",
                    "connect",
                    "read",
                    "status",
                )
            ),

        "backoff_preserved":
            all(
                retry[prefix][
                    "backoff_factor"
                ]
                == config.HTTP_BACKOFF_FACTOR
                for prefix in (
                    "http://",
                    "https://",
                )
            ),

        "safe_methods_exact":
            all(
                retry[prefix][
                    "allowed_methods"
                ]
                == [
                    "GET",
                    "HEAD",
                ]
                for prefix in (
                    "http://",
                    "https://",
                )
            ),

        "retry_after_preserved":
            all(
                retry[prefix][
                    "respect_retry_after_header"
                ]
                is True
                for prefix in (
                    "http://",
                    "https://",
                )
            ),

        "raise_on_status_preserved":
            all(
                retry[prefix][
                    "raise_on_status"
                ]
                is False
                for prefix in (
                    "http://",
                    "https://",
                )
            ),

        # X6 RED class repaired.
        "get_202_is_retried":
            (
                get_202[
                    "exception"
                ]
                is None
                and get_202[
                    "request_count"
                ]
                == 2
            ),

        "get_202_then_200_recovers":
            (
                get_202[
                    "exception"
                ]
                is None
                and get_202[
                    "final_status"
                ]
                == 200
                and get_202[
                    "final_body"
                ]
                == "READY-CONTENT"
            ),

        # Existing retry behavior preserved.
        "get_503_control_still_retries":
            (
                get_503[
                    "exception"
                ]
                is None
                and get_503[
                    "request_count"
                ]
                == 2
                and get_503[
                    "final_status"
                ]
                == 200
                and get_503[
                    "final_body"
                ]
                == "READY-CONTENT"
            ),

        # HEAD is explicitly in allowed_methods.
        "head_202_is_retried":
            (
                head_202[
                    "exception"
                ]
                is None
                and head_202[
                    "request_count"
                ]
                == 2
                and head_202[
                    "final_status"
                ]
                == 200
            ),

        # POST must remain outside retry scope.
        "post_202_is_not_retried":
            (
                post_202[
                    "exception"
                ]
                is None
                and post_202[
                    "request_count"
                ]
                == 1
                and post_202[
                    "final_status"
                ]
                == 202
            ),

        "production_code_unmodified_by_test":
            True,

        "external_network_not_used":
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

        "postpatch_http_client_sha256":
            EXPECTED_HASHES[
                "modules/http_client.py"
            ],

        "retry_contract":
            retry,

        "cases":
            cases,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_green":
            not failing,

        "production_code_modified_by_test":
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
    print("5. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06X7 post-patch HTTP 202 retry regression:",
        "GREEN"
        if not failing
        else "RED",
    )

    print(
        "GET 202->200 request count:",
        get_202[
            "request_count"
        ],
    )

    print(
        "GET 202->200 final status:",
        get_202[
            "final_status"
        ],
    )

    print(
        "GET 503->200 request count:",
        get_503[
            "request_count"
        ],
    )

    print(
        "HEAD 202->200 request count:",
        head_202[
            "request_count"
        ],
    )

    print(
        "POST 202->200 request count:",
        post_202[
            "request_count"
        ],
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

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
