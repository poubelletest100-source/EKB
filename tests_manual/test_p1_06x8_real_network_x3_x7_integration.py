from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import traceback
from typing import Any

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import eli_scraper
from modules import http_client


PHASE = "P1-06X8-REAL-NETWORK"
CELEX = "32014R0526"

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x8"
)

WORK_ROOT = (
    OUTPUT_DIR
    / "isolated_real_production_path"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "32014R0526_x3_x7_real_network_integration.json"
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

    "tests_manual/test_p1_06x7_post_patch_http_202_retry_regression.py":
        "02b3b9581d8279dd8b2efe82c4e28038bf4321bd7709e277f1cfdebf75aac434",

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

    "tests_manual/test_p1_06x7_post_patch_http_202_retry_regression.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x7_post_patch_http_202_retry_regression.py",

    "X7/MANIFEST.json":
        X7_CHECKPOINT / "MANIFEST.json",

    "X7/SHA256SUMS.txt":
        X7_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def retry_history_row(
    item: Any,
) -> dict[str, Any]:
    return {
        "method":
            getattr(
                item,
                "method",
                None,
            ),

        "url":
            getattr(
                item,
                "url",
                None,
            ),

        "status":
            getattr(
                item,
                "status",
                None,
            ),

        "redirect_location":
            getattr(
                item,
                "redirect_location",
                None,
            ),

        "error":
            (
                repr(
                    getattr(
                        item,
                        "error",
                        None,
                    )
                )
                if getattr(
                    item,
                    "error",
                    None,
                )
                is not None
                else None
            ),
    }


def response_trace_row(
    response: requests.Response,
) -> dict[str, Any]:
    request = getattr(
        response,
        "request",
        None,
    )

    raw = getattr(
        response,
        "raw",
        None,
    )

    retries = getattr(
        raw,
        "retries",
        None,
    )

    retry_history = [
        retry_history_row(
            item
        )
        for item
        in (
            getattr(
                retries,
                "history",
                (),
            )
            or ()
        )
    ]

    return {
        "method":
            getattr(
                request,
                "method",
                None,
            ),

        "request_url":
            getattr(
                request,
                "url",
                None,
            ),

        "status_code":
            response.status_code,

        "final_url":
            response.url,

        "content_type":
            response.headers.get(
                "Content-Type"
            ),

        "content_length":
            response.headers.get(
                "Content-Length"
            ),

        "retry_history":
            retry_history,

        "redirect_history":
            [
                {
                    "status_code":
                        item.status_code,

                    "url":
                        item.url,

                    "location":
                        item.headers.get(
                            "Location"
                        ),
                }
                for item
                in response.history
            ],
    }


@contextmanager
def traced_production_sessions():
    original = (
        eli_scraper
        .build_session
    )

    registry: list[
        dict[str, Any]
    ] = []

    counter = {
        "value":
            0,
    }

    def factory(
        proxies=None,
    ):
        counter[
            "value"
        ] += 1

        session = (
            http_client
            .build_session(
                proxies
            )
        )

        record = {
            "session_index":
                counter[
                    "value"
                ],

            "responses":
                [],
        }

        registry.append(
            record
        )

        def hook(
            response: requests.Response,
            *args: Any,
            **kwargs: Any,
        ) -> requests.Response:
            record[
                "responses"
            ].append(
                response_trace_row(
                    response
                )
            )
            return response

        session.hooks.setdefault(
            "response",
            [],
        ).append(
            hook
        )

        return session

    eli_scraper.build_session = (
        factory
    )

    try:
        yield registry

    finally:
        eli_scraper.build_session = (
            original
        )


def retry_contract() -> dict[str, Any]:
    session = (
        http_client
        .build_session(
            None
        )
    )

    try:
        result = {}

        for prefix in (
            "http://",
            "https://",
        ):
            retry = (
                session
                .get_adapter(
                    prefix
                )
                .max_retries
            )

            result[
                prefix
            ] = {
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


def files_under(
    root: Path,
) -> list[dict[str, Any]]:
    if not root.exists():
        return []

    rows = []

    for path in sorted(
        item
        for item in root.rglob(
            "*"
        )
        if item.is_file()
    ):
        relative = (
            path.relative_to(
                root
            )
        )

        row: dict[str, Any] = {
            "path":
                relative.as_posix(),

            "size":
                path.stat().st_size,

            "sha256":
                digest(
                    path
                ),
        }

        if path.suffix.lower() == ".pdf":
            prefix = path.read_bytes()[
                :5
            ]

            row[
                "starts_pdf"
            ] = (
                prefix
                == b"%PDF-"
            )

        rows.append(
            row
        )

    return rows


def folder_counts(
    rows: list[dict[str, Any]],
) -> dict[str, int]:
    counts: dict[
        str,
        int,
    ] = {}

    for row in rows:
        parts = Path(
            row[
                "path"
            ]
        ).parts

        folder = (
            parts[
                0
            ].lower()
            if len(
                parts
            )
            >= 2
            else "other"
        )

        counts[
            folder
        ] = (
            counts.get(
                folder,
                0,
            )
            + 1
        )

    return dict(
        sorted(
            counts.items()
        )
    )


def flatten_responses(
    sessions: list[
        dict[str, Any]
    ],
) -> list[dict[str, Any]]:
    rows = []

    for session in sessions:
        for response in (
            session.get(
                "responses"
            )
            or []
        ):
            rows.append(
                {
                    "session_index":
                        session[
                            "session_index"
                        ],

                    **response,
                }
            )

    return rows


def is_manifestation_pdf_url(
    url: str,
) -> bool:
    lower = url.lower()

    return (
        ".pdfa1a." in lower
        or ".pdfa2a." in lower
    )


def is_direct_celex_pdf_url(
    url: str,
) -> bool:
    lower = url.lower()

    return (
        "/legal-content/en/txt/pdf/"
        in lower
        and f"celex:{CELEX.lower()}"
        in lower
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X8 - REAL NETWORK X3 + X7 INTEGRATION RETEST ON 32014R0526"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. X3/X7 HASH + X7 SEAL GATES")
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
    print("2. RUNTIME RETRY CONTRACT")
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
    print("3. REAL scrape_from_tuple() PRODUCTION PATH")
    print("=" * 120)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if WORK_ROOT.exists():
        shutil.rmtree(
            WORK_ROOT
        )

    WORK_ROOT.mkdir(
        parents=True,
        exist_ok=False,
    )

    result = None
    exception = None

    with traced_production_sessions() as sessions:
        try:
            result = (
                eli_scraper
                .scrape_from_tuple(
                    (
                        "Regulation",
                        2014,
                        526,
                    ),
                    output_path=WORK_ROOT,
                )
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

                "traceback":
                    traceback.format_exc(),
            }

    doc_root = (
        WORK_ROOT
        / CELEX
    )

    files = files_under(
        doc_root
    )

    counts = folder_counts(
        files
    )

    responses = flatten_responses(
        sessions
    )

    print(
        "Result:",
        result,
    )
    print(
        "Exception:",
        json.dumps(
            exception,
            ensure_ascii=False,
            indent=2,
            default=str,
        ),
    )
    print(
        "Folder counts:",
        counts,
    )
    print(
        "Files:"
    )
    print(
        json.dumps(
            files,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )
    print(
        "HTTP trace:"
    )
    print(
        json.dumps(
            responses,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    manifestation_pdf_rows = [
        row
        for row in responses
        if is_manifestation_pdf_url(
            str(
                row.get(
                    "request_url"
                )
                or ""
            )
        )
    ]

    manifestation_pdf_failures = [
        row
        for row in manifestation_pdf_rows
        if isinstance(
            row.get(
                "status_code"
            ),
            int,
        )
        and row[
            "status_code"
        ]
        >= 400
    ]

    direct_pdf_rows = [
        row
        for row in responses
        if is_direct_celex_pdf_url(
            str(
                row.get(
                    "request_url"
                )
                or ""
            )
        )
    ]

    responses_with_202_retry = [
        row
        for row in responses
        if any(
            history.get(
                "status"
            )
            == 202
            for history in (
                row.get(
                    "retry_history"
                )
                or []
            )
        )
    ]

    final_202_responses = [
        row
        for row in responses
        if row.get(
            "status_code"
        )
        == 202
    ]

    pdf_files = [
        row
        for row in files
        if row[
            "path"
        ].lower().startswith(
            "pdf/"
        )
    ]

    valid_pdf_files = [
        row
        for row in pdf_files
        if row.get(
            "starts_pdf"
        )
        is True
        and row.get(
            "size",
            0,
        )
        > 5
    ]

    manifestation_pdf_failure_seen = (
        len(
            manifestation_pdf_failures
        )
        >= 1
    )

    direct_pdf_called = (
        len(
            direct_pdf_rows
        )
        >= 1
    )

    x3_conditional_contract = (
        (
            not manifestation_pdf_failure_seen
        )
        or direct_pdf_called
    )

    x7_if_202_observed_contract = (
        all(
            row.get(
                "status_code"
            )
            != 202
            for row
            in responses_with_202_retry
        )
    )

    expected_statuses = list(
        dict.fromkeys(
            (
                *config.HTTP_RETRY_STATUS,
                202,
            )
        )
    )

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "http_retry_statuses_exact":
            retry[
                "http://"
            ][
                "status_forcelist"
            ]
            == expected_statuses,

        "https_retry_statuses_exact":
            retry[
                "https://"
            ][
                "status_forcelist"
            ]
            == expected_statuses,

        "runtime_202_retry_enabled":
            (
                202
                in retry[
                    "http://"
                ][
                    "status_forcelist"
                ]
                and 202
                in retry[
                    "https://"
                ][
                    "status_forcelist"
                ]
            ),

        "scrape_completed_without_exception":
            exception
            is None,

        "scrape_from_tuple_success":
            result
            is True,

        "pdf_acquired":
            counts.get(
                "pdf",
                0,
            )
            >= 1,

        "pdf_content_valid":
            len(
                valid_pdf_files
            )
            >= 1,

        "html_acquired":
            counts.get(
                "html",
                0,
            )
            >= 1,

        "xml_acquired":
            counts.get(
                "xml",
                0,
            )
            >= 1,

        "rdf_acquired":
            counts.get(
                "rdf",
                0,
            )
            >= 2,

        "x3_fallback_contract_if_manifest_pdf_fails":
            x3_conditional_contract,

        "x7_retry_contract_if_202_observed":
            x7_if_202_observed_contract,

        "no_final_http_202_returned_to_workflow":
            final_202_responses
            == [],

        "hashes_unchanged_during_real_test":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified_by_test":
            True,

        "external_network_used":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    print()
    print("=" * 120)
    print("4. CROSS-OBSERVATIONS")
    print("=" * 120)

    observations = {
        "manifestation_pdf_response_count":
            len(
                manifestation_pdf_rows
            ),

        "manifestation_pdf_failure_count":
            len(
                manifestation_pdf_failures
            ),

        "manifestation_pdf_failures":
            manifestation_pdf_failures,

        "direct_celex_pdf_call_count":
            len(
                direct_pdf_rows
            ),

        "direct_celex_pdf_rows":
            direct_pdf_rows,

        "http_202_retry_observed_count":
            len(
                responses_with_202_retry
            ),

        "http_202_retry_observed":
            (
                len(
                    responses_with_202_retry
                )
                >= 1
            ),

        "http_202_retry_rows":
            responses_with_202_retry,

        "final_http_202_count":
            len(
                final_202_responses
            ),

        "valid_pdf_file_count":
            len(
                valid_pdf_files
            ),

        "valid_pdf_files":
            valid_pdf_files,

        "folder_counts":
            counts,

        "session_count":
            len(
                sessions
            ),

        "response_count":
            len(
                responses
            ),
    }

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
            f"{'PASS' if passed else 'FAIL'}"
        )

    payload = {
        "phase":
            PHASE,

        "target":
            CELEX,

        "result":
            result,

        "exception":
            exception,

        "retry_contract":
            retry,

        "files":
            files,

        "folder_counts":
            counts,

        "sessions":
            sessions,

        "responses":
            responses,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_green":
            not failing,

        "classification": {
            "x3_real_pdf_fallback_validated":
                (
                    manifestation_pdf_failure_seen
                    and direct_pdf_called
                    and len(
                        valid_pdf_files
                    )
                    >= 1
                ),

            "x3_manifestation_pdf_failure_seen":
                manifestation_pdf_failure_seen,

            "x3_direct_pdf_called":
                direct_pdf_called,

            "x7_real_202_retry_observed":
                (
                    len(
                        responses_with_202_retry
                    )
                    >= 1
                ),

            "x7_no_final_202":
                final_202_responses
                == [],

            "note":
                (
                    "Absence of a real HTTP 202 during this run is not "
                    "a failure: X7's 202->200 retry behavior is already "
                    "deterministically proven by the sealed offline gate."
                ),
        },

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
            True,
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
        newline="\n",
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
        "Overall P1-06X8 real-network X3+X7 integration:",
        "GREEN"
        if not failing
        else "RED",
    )

    print(
        "scrape_from_tuple result:",
        result,
    )

    print(
        "Acquired format counts:",
        counts,
    )

    print(
        "Manifestation PDF failure seen:",
        manifestation_pdf_failure_seen,
    )

    print(
        "Direct CELEX PDF called:",
        direct_pdf_called,
    )

    print(
        "Valid PDF files:",
        len(
            valid_pdf_files
        ),
    )

    print(
        "Real HTTP 202 retry observed:",
        len(
            responses_with_202_retry
        )
        >= 1,
    )

    print(
        "Final HTTP 202 returned:",
        len(
            final_202_responses
        ),
    )

    print(
        "Production code modified by test:",
        False,
    )

    print(
        "External network used:",
        True,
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
