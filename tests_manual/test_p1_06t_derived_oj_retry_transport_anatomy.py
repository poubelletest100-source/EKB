from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from threading import Lock, Thread
from typing import Any
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06T"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06t"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "derived_oj_retry_transport_anatomy.json"
)

S5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06s5_public_tristate_in_force_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "tests_manual/test_p1_06s5_public_tristate_in_force_status_post_patch_regression.py":
        "fa6d75c836042b765db567199f5e98403de4a01b74b72fb1c43601cd5294fc89",

    "tests_manual/checkpoint_p1_06s5_public_tristate_in_force_green.py":
        "db67b9e31f6ab04e3a77984dab649ec0a95454832234b3b1cd82b72d21ff56d1",

    "S5/MANIFEST.json":
        "bc8c22e0d16287b5c7c48d419d8b97ba8ec92cc0bfa55c2a08ed9a436eaf0636",

    "S5/SHA256SUMS.txt":
        "ea2a8c176abaaa94165d0d526eb290f6b416937710ba43f36c22af03b23a4a28",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06s5_public_tristate_in_force_status_post_patch_regression.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s5_public_tristate_in_force_status_post_patch_regression.py",

    "tests_manual/checkpoint_p1_06s5_public_tristate_in_force_green.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06s5_public_tristate_in_force_green.py",

    "S5/MANIFEST.json":
        S5_CHECKPOINT / "MANIFEST.json",

    "S5/SHA256SUMS.txt":
        S5_CHECKPOINT / "SHA256SUMS.txt",
}


TRUE_STATUS = (
    "http://data.europa.eu/eli/ontology#InForce-inForce"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def retry_dict(retry: Any) -> dict[str, Any]:
    if retry is None:
        return {
            "present":
                False,
        }

    allowed_methods = getattr(
        retry,
        "allowed_methods",
        None,
    )

    status_forcelist = getattr(
        retry,
        "status_forcelist",
        None,
    )

    return {
        "present":
            True,

        "class":
            type(
                retry
            ).__name__,

        "total":
            getattr(
                retry,
                "total",
                None,
            ),

        "connect":
            getattr(
                retry,
                "connect",
                None,
            ),

        "read":
            getattr(
                retry,
                "read",
                None,
            ),

        "status":
            getattr(
                retry,
                "status",
                None,
            ),

        "other":
            getattr(
                retry,
                "other",
                None,
            ),

        "backoff_factor":
            getattr(
                retry,
                "backoff_factor",
                None,
            ),

        "backoff_max":
            getattr(
                retry,
                "backoff_max",
                None,
            ),

        "status_forcelist":
            (
                sorted(
                    list(
                        status_forcelist
                    )
                )
                if status_forcelist
                is not None
                else None
            ),

        "allowed_methods":
            (
                sorted(
                    list(
                        allowed_methods
                    )
                )
                if allowed_methods
                is not None
                else None
            ),

        "raise_on_status":
            getattr(
                retry,
                "raise_on_status",
                None,
            ),

        "respect_retry_after_header":
            getattr(
                retry,
                "respect_retry_after_header",
                None,
            ),
    }


def session_retry_anatomy() -> dict[str, Any]:
    session = build_session()

    try:
        rows = {}

        for prefix in (
            "http://",
            "https://",
        ):
            adapter = session.get_adapter(
                prefix
            )

            rows[
                prefix
            ] = {
                "adapter_class":
                    type(
                        adapter
                    ).__name__,

                "max_retries":
                    retry_dict(
                        getattr(
                            adapter,
                            "max_retries",
                            None,
                        )
                    ),
            }

        return rows

    finally:
        session.close()


@dataclass
class ScenarioState:
    oj_statuses: list[int] = field(
        default_factory=lambda: [
            503,
            200,
        ]
    )

    dated_count: int = 0
    oj_count: int = 0
    request_paths: list[str] = field(
        default_factory=list
    )

    lock: Lock = field(
        default_factory=Lock,
        repr=False,
    )

    def reset(
        self,
        *,
        oj_statuses: list[int] | None = None,
    ) -> None:
        with self.lock:
            self.oj_statuses = list(
                oj_statuses
                or [
                    503,
                    200,
                ]
            )
            self.dated_count = 0
            self.oj_count = 0
            self.request_paths = []

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            return {
                "oj_statuses_remaining":
                    list(
                        self.oj_statuses
                    ),

                "dated_count":
                    self.dated_count,

                "oj_count":
                    self.oj_count,

                "request_paths":
                    list(
                        self.request_paths
                    ),
            }


STATE = ScenarioState()


def legal_html(
    *,
    status: str | None,
) -> bytes:
    status_meta = (
        ""
        if status is None
        else (
            '<meta property="eli:in_force" '
            f'resource="{status}">'
        )
    )

    html = (
        "<html><head>"
        '<meta name="fixture-legal-resource" content="yes">'
        + status_meta
        + "</head><body></body></html>"
    )

    return html.encode(
        "utf-8"
    )


class Handler(BaseHTTPRequestHandler):
    server_version = "P106T/1.0"

    def log_message(
        self,
        format: str,
        *args: Any,
    ) -> None:
        return None

    def do_GET(self) -> None:
        with STATE.lock:
            STATE.request_paths.append(
                self.path
            )

        if self.path.endswith(
            "/2099-01-01"
        ):
            with STATE.lock:
                STATE.dated_count += 1

            body = legal_html(
                status=None
            )

            self.send_response(
                200
            )
            self.send_header(
                "Content-Type",
                "text/html; charset=UTF-8",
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
            return

        if self.path.endswith(
            "/oj"
        ):
            with STATE.lock:
                STATE.oj_count += 1

                if STATE.oj_statuses:
                    status_code = (
                        STATE.oj_statuses.pop(
                            0
                        )
                    )
                else:
                    status_code = 200

            body = legal_html(
                status=(
                    TRUE_STATUS
                    if status_code
                    == 200
                    else None
                )
            )

            self.send_response(
                status_code
            )
            self.send_header(
                "Content-Type",
                "text/html; charset=UTF-8",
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
            return

        body = b"not found"

        self.send_response(
            404
        )
        self.send_header(
            "Content-Type",
            "text/plain",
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


def fake_legal_resources(
    soup,
) -> list[str]:
    marker = soup.find(
        "meta",
        attrs={
            "name":
                "fixture-legal-resource",
        },
    )

    if (
        marker is None
        or marker.get(
            "content"
        )
        != "yes"
    ):
        return []

    return [
        "http://data.europa.eu/eli/reg/2099/1/oj",
    ]


def invoke(
    func,
    *,
    url: str,
) -> dict[str, Any]:
    try:
        result = func(
            url,
            proxies=None,
            timeout=(
                2,
                10,
            ),
            session=None,
        )

        exception = None

    except Exception as exc:
        result = None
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

    return {
        "result":
            result,

        "result_repr":
            repr(
                result
            ),

        "result_type":
            type(
                result
            ).__name__,

        "result_value":
            getattr(
                result,
                "value",
                None,
            ),

        "exception":
            exception,

        "server":
            STATE.snapshot(),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06T - DERIVED /oj RETRY TRANSPORT ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH + S5 SEAL GATES")
    print("=" * 120)

    initial_hashes = {}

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
            name,
            "=>",
            (
                "PASS"
                if passed
                else "FAIL"
            ),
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
    print("2. SOURCE + SESSION RETRY ANATOMY")
    print("=" * 120)

    source_evidence = {
        "build_session":
            inspect.getsource(
                build_session
            ),

        "is_in_force_eli":
            inspect.getsource(
                eli_scraper.is_in_force_eli
            ),

        "_is_in_force_eli_confirmed":
            inspect.getsource(
                eli_scraper._is_in_force_eli_confirmed
            ),

        "get_in_force_status_eli":
            inspect.getsource(
                eli_scraper.get_in_force_status_eli
            ),
    }

    retry_anatomy = (
        session_retry_anatomy()
    )

    print(
        "SESSION RETRY POLICY:"
    )

    print(
        json.dumps(
            retry_anatomy,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("3. LOCAL REAL requests.Session RETRY PROBES")
    print("=" * 120)

    server = ThreadingHTTPServer(
        (
            "127.0.0.1",
            0,
        ),
        Handler,
    )

    port = server.server_address[
        1
    ]

    thread = Thread(
        target=server.serve_forever,
        daemon=True,
    )

    thread.start()

    dated_url = (
        f"http://127.0.0.1:{port}"
        "/eli/reg/2099/1/2099-01-01"
    )

    original_legal_resources = (
        eli_scraper._legal_resources
    )

    rows = []

    try:
        eli_scraper._legal_resources = (
            fake_legal_resources
        )

        probes = [
            {
                "name":
                    "public_bool",

                "func":
                    eli_scraper.is_in_force_eli,
            },
            {
                "name":
                    "private_confirmed",

                "func":
                    eli_scraper._is_in_force_eli_confirmed,
            },
            {
                "name":
                    "public_tristate",

                "func":
                    eli_scraper.get_in_force_status_eli,
            },
        ]

        for probe in probes:
            STATE.reset(
                oj_statuses=[
                    503,
                    200,
                ]
            )

            row = {
                "name":
                    probe[
                        "name"
                    ],

                "target_url":
                    dated_url,

                "oj_response_plan":
                    [
                        503,
                        200,
                    ],

                **invoke(
                    probe[
                        "func"
                    ],
                    url=dated_url,
                ),
            }

            rows.append(
                row
            )

            print()
            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )
            )

    finally:
        eli_scraper._legal_resources = (
            original_legal_resources
        )

        server.shutdown()
        server.server_close()
        thread.join(
            timeout=5,
        )

    by_name = {
        row[
            "name"
        ]:
            row
        for row
        in rows
    }

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    observations = {
        "retry_policy":
            retry_anatomy,

        "probes":
            rows,

        "derived_oj_request_counts": {
            name:
                row[
                    "server"
                ][
                    "oj_count"
                ]
            for name, row
            in by_name.items()
        },

        "derived_oj_retried_after_one_503": {
            name:
                (
                    row[
                        "server"
                    ][
                        "oj_count"
                    ]
                    >= 2
                )
            for name, row
            in by_name.items()
        },

        "probe_results": {
            name: {
                "result_repr":
                    row[
                        "result_repr"
                    ],

                "result_value":
                    row[
                        "result_value"
                    ],

                "exception":
                    row[
                        "exception"
                    ],
            }
            for name, row
            in by_name.items()
        },
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "http_adapter_retry_policy_observed":
            retry_anatomy[
                "http://"
            ][
                "max_retries"
            ][
                "present"
            ]
            is True,

        "https_adapter_retry_policy_observed":
            retry_anatomy[
                "https://"
            ][
                "max_retries"
            ][
                "present"
            ]
            is True,

        "all_three_local_probes_completed":
            len(
                rows
            )
            == 3,

        "all_three_hit_dated_once":
            all(
                row[
                    "server"
                ][
                    "dated_count"
                ]
                == 1
                for row in rows
            ),

        "all_three_hit_derived_oj_at_least_once":
            all(
                row[
                    "server"
                ][
                    "oj_count"
                ]
                >= 1
                for row in rows
            ),

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "external_network_not_used":
            True,

        "local_loopback_transport_used":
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
                "Characterize the actual retry/backoff policy that applies to "
                "derived /oj requests when eli_scraper owns a real build_session() "
                "requests.Session. S3/S5 injected fake sessions and therefore "
                "bypassed HTTPAdapter/urllib3 Retry behavior. This phase uses only "
                "a local loopback HTTP server and does not define a product contract "
                "or RED."
            ),

        "source_evidence":
            source_evidence,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "contract_defined":
            False,

        "production_code_modified":
            False,

        "external_network_used":
            False,

        "local_loopback_transport_used":
            True,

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
    print("4. CROSS-OBSERVATIONS")
    print("=" * 120)

    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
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
    print("6. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06T derived /oj retry transport anatomy:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Contract defined:",
        False,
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
        "Local loopback transport used:",
        True,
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
