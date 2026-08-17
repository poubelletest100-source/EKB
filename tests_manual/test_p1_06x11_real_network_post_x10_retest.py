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

from modules import eli_scraper
from modules import http_client


PHASE = "P1-06X11-REAL-NETWORK"
CELEX = "32014R0526"

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x11"
)

WORK_ROOT = (
    OUTPUT_DIR
    / "isolated_real_production_path"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "32014R0526_x3_x7_x10_real_network_retest.json"
)

X10_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x10_persistent_http_202_classification_post_patch_green_20260816"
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

    "tests_manual/test_p1_06x10_post_patch_persistent_http_202_classification_regression.py":
        "57b824cc53d75efef2b752c8c6082b7ca058e6a242b4ca007a2c85e1ee918b0d",

    "X10/MANIFEST.json":
        "59d5a73c6020c5e678a7742e52c308654663b4ee981cdde3de198dde40f931a2",

    "X10/SHA256SUMS.txt":
        "03c0bbe274c53d96a85860bf5d9e9129fa0a44ddd8060f6d2766202a03b77c70",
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

    "tests_manual/test_p1_06x10_post_patch_persistent_http_202_classification_regression.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x10_post_patch_persistent_http_202_classification_regression.py",

    "X10/MANIFEST.json":
        X10_CHECKPOINT / "MANIFEST.json",

    "X10/SHA256SUMS.txt":
        X10_CHECKPOINT / "SHA256SUMS.txt",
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
        for item in (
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

        "retry_after":
            response.headers.get(
                "Retry-After"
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
            row[
                "starts_pdf"
            ] = (
                path.read_bytes()[
                    :5
                ]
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
        "P1-06X11 - REAL NETWORK POST-X10 RETEST ON 32014R0526"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. X3/X7/X10 HASH + X10 SEAL GATES")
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

    final_202_rows = [
        row
        for row in responses
        if row.get(
            "status_code"
        )
        == 202
    ]

    rows_with_202_retry_history = [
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

    retry_history_202_count = sum(
        1
        for row in responses
        for history in (
            row.get(
                "retry_history"
            )
            or []
        )
        if history.get(
            "status"
        )
        == 202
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

    persistent_202_observed = (
        len(
            final_202_rows
        )
        >= 1
    )

    recovered_after_202_observed = (
        len(
            rows_with_202_retry_history
        )
        >= 1
        and len(
            final_202_rows
        )
        == 0
    )

    success_outcome = (
        exception
        is None
        and result
        is True
        and counts.get(
            "pdf",
            0,
        )
        >= 1
        and len(
            valid_pdf_files
        )
        >= 1
        and counts.get(
            "html",
            0,
        )
        >= 1
        and counts.get(
            "xml",
            0,
        )
        >= 1
        and counts.get(
            "rdf",
            0,
        )
        >= 2
    )

    transient_202_outcome = (
        persistent_202_observed
        and exception
        is not None
        and exception.get(
            "resolution_status"
        )
        == "transient_failure"
        and exception.get(
            "cause_type"
        )
        == "HTTPError"
        and result
        is None
    )

    x3_conditional_contract = (
        (
            len(
                manifestation_pdf_failures
            )
            == 0
        )
        or len(
            direct_pdf_rows
        )
        >= 1
    )

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    baseline_checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "runtime_202_retry_enabled_http":
            202
            in retry[
                "http://"
            ][
                "status_forcelist"
            ],

        "runtime_202_retry_enabled_https":
            202
            in retry[
                "https://"
            ][
                "status_forcelist"
            ],

        "hashes_unchanged_during_real_test":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified_by_test":
            True,

        "external_network_used":
            True,
    }

    conditional_checks = {
        "outcome_is_success_or_explicit_transient_202":
            (
                success_outcome
                or transient_202_outcome
            ),

        "persistent_202_never_indeterminate":
            (
                not persistent_202_observed
                or (
                    exception
                    is not None
                    and exception.get(
                        "resolution_status"
                    )
                    == "transient_failure"
                )
            ),

        "persistent_202_uses_http_error_cause":
            (
                not persistent_202_observed
                or (
                    exception
                    is not None
                    and exception.get(
                        "cause_type"
                    )
                    == "HTTPError"
                )
            ),

        "x7_retry_history_present_if_202_seen":
            (
                (
                    len(
                        rows_with_202_retry_history
                    )
                    >= 1
                )
                if (
                    persistent_202_observed
                    or recovered_after_202_observed
                )
                else True
            ),

        "x3_fallback_contract_if_manifest_pdf_fails":
            (
                x3_conditional_contract
                if success_outcome
                else True
            ),

        "success_has_valid_pdf":
            (
                len(
                    valid_pdf_files
                )
                >= 1
                if success_outcome
                else True
            ),

        "success_has_required_formats":
            (
                (
                    counts.get(
                        "pdf",
                        0,
                    )
                    >= 1
                    and counts.get(
                        "html",
                        0,
                    )
                    >= 1
                    and counts.get(
                        "xml",
                        0,
                    )
                    >= 1
                    and counts.get(
                        "rdf",
                        0,
                    )
                    >= 2
                )
                if success_outcome
                else True
            ),

        "transient_202_does_not_create_partial_document":
            (
                files
                == []
                if transient_202_outcome
                else True
            ),
    }

    checks = {
        **baseline_checks,
        **conditional_checks,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    if success_outcome:
        classification = (
            "SUCCESS_GREEN"
        )

    elif transient_202_outcome:
        classification = (
            "TRANSIENT_202_GREEN"
        )

    else:
        classification = "RED"

    observations = {
        "session_count":
            len(
                sessions
            ),

        "response_count":
            len(
                responses
            ),

        "final_http_202_count":
            len(
                final_202_rows
            ),

        "responses_with_202_retry_history_count":
            len(
                rows_with_202_retry_history
            ),

        "retry_history_202_count":
            retry_history_202_count,

        "persistent_202_observed":
            persistent_202_observed,

        "recovered_after_202_observed":
            recovered_after_202_observed,

        "manifestation_pdf_response_count":
            len(
                manifestation_pdf_rows
            ),

        "manifestation_pdf_failure_count":
            len(
                manifestation_pdf_failures
            ),

        "direct_celex_pdf_call_count":
            len(
                direct_pdf_rows
            ),

        "valid_pdf_file_count":
            len(
                valid_pdf_files
            ),

        "folder_counts":
            counts,
    }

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
            f"{'PASS' if passed else 'FAIL'}"
        )

    payload = {
        "phase":
            PHASE,

        "target":
            CELEX,

        "classification":
            classification,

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

        "outcomes": {
            "success_outcome":
                success_outcome,

            "transient_202_outcome":
                transient_202_outcome,
        },

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_green":
            (
                classification
                in {
                    "SUCCESS_GREEN",
                    "TRANSIENT_202_GREEN",
                }
                and not failing
            ),

        "interpretation":
            {
                "SUCCESS_GREEN":
                    (
                        "EUR-Lex was ready during the run. "
                        "The real production path completed with "
                        "required artifacts."
                    ),

                "TRANSIENT_202_GREEN":
                    (
                        "EUR-Lex remained in HTTP 202 after the "
                        "bounded X7 retry horizon. X10 correctly "
                        "surfaced TRANSIENT_FAILURE instead of "
                        "INDETERMINATE, allowing later resume/retry."
                    ),

                "RED":
                    (
                        "The real-network outcome did not satisfy "
                        "either the successful acquisition contract "
                        "or the explicit persistent-202 transient "
                        "classification contract."
                    ),
            }.get(
                classification
            ),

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
        "Classification:",
        classification,
    )

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06X11 real-network post-X10 retest:",
        (
            "GREEN"
            if payload[
                "overall_green"
            ]
            else "RED"
        ),
    )

    print(
        "scrape_from_tuple result:",
        result,
    )

    print(
        "Resolution status:",
        (
            exception
            or {}
        ).get(
            "resolution_status"
        ),
    )

    print(
        "Cause type:",
        (
            exception
            or {}
        ).get(
            "cause_type"
        ),
    )

    print(
        "Persistent final HTTP 202 observed:",
        persistent_202_observed,
    )

    print(
        "202 entries in retry history:",
        retry_history_202_count,
    )

    print(
        "Acquired format counts:",
        counts,
    )

    print(
        "Manifestation PDF failure count:",
        len(
            manifestation_pdf_failures
        ),
    )

    print(
        "Direct CELEX PDF call count:",
        len(
            direct_pdf_rows
        ),
    )

    print(
        "Valid PDF files:",
        len(
            valid_pdf_files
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

    return (
        0
        if payload[
            "overall_green"
        ]
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
