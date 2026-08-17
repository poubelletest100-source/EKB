from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import inspect
import json
from pathlib import Path
import shutil
import sys
import time
import traceback
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import eli_scraper
from modules.http_client import build_session as real_build_session


PHASE = "P1-06X5-HTTP-202-ANATOMY"

CELEX = "32014R0526"
DOC_TYPE = "Regulation"
YEAR = 2014
NUMBER = 526
REFERENCE_DATE = "2026-08-16"

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x5"
)

WORK_ROOT = (
    OUTPUT_DIR
    / "isolated_production_path"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "http_202_resolution_transport_anatomy.json"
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

    "tests_manual/test_p1_06x4_real_32014r0526_post_patch_retest.py":
        "cd05810e70ff58bc42f9aa54830f5e4be9cab6596bcc13f01e33e92b98836dea",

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

    "tests_manual/test_p1_06x4_real_32014r0526_post_patch_retest.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x4_real_32014r0526_post_patch_retest.py",

    "X3/MANIFEST.json":
        X3_CHECKPOINT / "MANIFEST.json",

    "X3/SHA256SUMS.txt":
        X3_CHECKPOINT / "SHA256SUMS.txt",
}


DATED_CANDIDATES = [
    (
        f"{config.ELI_BASE_URL}/"
        f"reg/{YEAR}/{NUMBER}/{REFERENCE_DATE}"
    ),
    (
        f"{config.ELI_BASE_URL}/"
        f"reg_del/{YEAR}/{NUMBER}/{REFERENCE_DATE}"
    ),
    (
        f"{config.ELI_BASE_URL}/"
        f"reg_impl/{YEAR}/{NUMBER}/{REFERENCE_DATE}"
    ),
]

CANONICAL_OJ = (
    f"{config.ELI_BASE_URL}/"
    f"reg_del/{YEAR}/{NUMBER}/oj"
)

CANONICAL_OJ_ENG = (
    f"{CANONICAL_OJ}/eng"
)

DIRECT_PDF = (
    f"{config.EURLEX_BASE_URL}"
    f"/legal-content/EN/TXT/PDF/"
    f"?uri=CELEX:{CELEX}"
)

DIRECT_XML = (
    f"{config.EURLEX_BASE_URL}"
    f"/legal-content/EN/TXT/XML/"
    f"?uri=CELEX:{CELEX}"
)

CELEX_EXISTENCE = (
    "https://publications.europa.eu/"
    f"resource/celex/{CELEX}"
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def response_row(
    response: requests.Response,
) -> dict[str, Any]:
    request = getattr(
        response,
        "request",
        None,
    )

    content = response.content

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

        "content_length_header":
            response.headers.get(
                "Content-Length"
            ),

        "retry_after":
            response.headers.get(
                "Retry-After"
            ),

        "location":
            response.headers.get(
                "Location"
            ),

        "body_bytes":
            len(
                content
            ),

        "starts_pdf":
            content.startswith(
                b"%PDF-"
            ),

        "body_sha256":
            sha256(
                content
            ).hexdigest(),

        "history":
            [
                {
                    "status_code":
                        item.status_code,

                    "url":
                        item.url,
                }
                for item
                in response.history
            ],
    }


def build_traced_session(
    registry: list[
        dict[str, Any]
    ],
    *,
    label: str,
) -> requests.Session:
    session = real_build_session(
        None
    )

    record = {
        "label":
            label,

        "session_id":
            id(
                session
            ),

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
            response_row(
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


def retry_config() -> dict[str, Any]:
    session = real_build_session(
        None
    )

    try:
        adapters = {}

        for prefix in (
            "https://",
            "http://",
        ):
            adapter = session.get_adapter(
                prefix
            )

            retry = adapter.max_retries

            adapters[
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
            }

        return adapters

    finally:
        session.close()


def exception_row(
    exc: Exception,
) -> dict[str, Any]:
    return {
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


def probe_url_once(
    *,
    url: str,
    accept: str,
    label: str,
) -> dict[str, Any]:
    registry: list[
        dict[str, Any]
    ] = []

    session = build_traced_session(
        registry,
        label=label,
    )

    try:
        response = session.get(
            url,
            timeout=config.REQUEST_TIMEOUT,
            headers={
                "Accept":
                    accept,
            },
        )

        return {
            "exception":
                None,

            "response":
                response_row(
                    response
                ),

            "registry":
                registry,
        }

    except Exception as exc:
        return {
            "exception":
                exception_row(
                    exc
                ),

            "registry":
                registry,
        }

    finally:
        session.close()


def probe_series(
    *,
    url: str,
    accept: str,
    attempts: int,
    delay_seconds: float,
    label: str,
) -> dict[str, Any]:
    rows = []

    for index in range(
        1,
        attempts + 1,
    ):
        started = time.monotonic()

        row = probe_url_once(
            url=url,
            accept=accept,
            label=(
                f"{label}-attempt-{index}"
            ),
        )

        row[
            "attempt"
        ] = index

        row[
            "elapsed_seconds"
        ] = round(
            time.monotonic()
            - started,
            3,
        )

        rows.append(
            row
        )

        if (
            index
            < attempts
            and delay_seconds
            > 0
        ):
            time.sleep(
                delay_seconds
            )

    statuses = [
        (
            row.get(
                "response"
            )
            or {}
        ).get(
            "status_code"
        )
        for row in rows
    ]

    return {
        "url":
            url,

        "attempts":
            rows,

        "statuses":
            statuses,

        "ever_2xx_non202":
            any(
                isinstance(
                    status,
                    int,
                )
                and 200
                <= status
                < 300
                and status
                != 202
                for status
                in statuses
            ),

        "all_202":
            bool(
                statuses
            )
            and all(
                status
                == 202
                for status
                in statuses
            ),
    }


def probe_find_eli_explicit_session(
) -> dict[str, Any]:
    registry: list[
        dict[str, Any]
    ] = []

    session = build_traced_session(
        registry,
        label="find-eli-explicit",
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
                session=session,
            )
        )

    except Exception as exc:
        exception = exception_row(
            exc
        )

    finally:
        session.close()

    return {
        "result":
            result,

        "exception":
            exception,

        "sessions":
            registry,

        "session_count":
            len(
                registry
            ),

        "response_count":
            sum(
                len(
                    item[
                        "responses"
                    ]
                )
                for item
                in registry
            ),
    }


@contextmanager
def traced_internal_build_sessions(
):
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

        return build_traced_session(
            registry,
            label=(
                "eli-internal-"
                f"{counter['value']}"
            ),
        )

    eli_scraper.build_session = (
        factory
    )

    try:
        yield registry

    finally:
        eli_scraper.build_session = (
            original
        )


def probe_find_eli_internal_session(
) -> dict[str, Any]:
    result = None
    exception = None

    with traced_internal_build_sessions() as registry:
        try:
            result = (
                eli_scraper
                .find_eli(
                    DOC_TYPE,
                    YEAR,
                    NUMBER,
                    reference_date=REFERENCE_DATE,
                )
            )

        except Exception as exc:
            exception = exception_row(
                exc
            )

    return {
        "result":
            result,

        "exception":
            exception,

        "sessions":
            registry,

        "session_count":
            len(
                registry
            ),

        "response_count":
            sum(
                len(
                    item[
                        "responses"
                    ]
                )
                for item
                in registry
            ),
    }


def probe_scrape_from_tuple_production_path(
) -> dict[str, Any]:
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

    with traced_internal_build_sessions() as registry:
        try:
            result = (
                eli_scraper
                .scrape_from_tuple(
                    (
                        DOC_TYPE,
                        YEAR,
                        NUMBER,
                    ),
                    output_path=WORK_ROOT,
                )
            )

        except Exception as exc:
            exception = exception_row(
                exc
            )

    files = []

    if WORK_ROOT.exists():
        for path in sorted(
            item
            for item
            in WORK_ROOT.rglob(
                "*"
            )
            if item.is_file()
        ):
            files.append(
                {
                    "path":
                        path.relative_to(
                            WORK_ROOT
                        ).as_posix(),

                    "size":
                        path.stat().st_size,

                    "sha256":
                        digest(
                            path
                        ),
                }
            )

    return {
        "result":
            result,

        "exception":
            exception,

        "files":
            files,

        "sessions":
            registry,

        "session_count":
            len(
                registry
            ),

        "response_count":
            sum(
                len(
                    item[
                        "responses"
                    ]
                )
                for item
                in registry
            ),
    }


def source_contract() -> dict[str, Any]:
    find_source = inspect.getsource(
        eli_scraper.find_eli
    )

    scrape_tuple_source = inspect.getsource(
        eli_scraper.scrape_from_tuple
    )

    return {
        "find_eli_signature":
            str(
                inspect.signature(
                    eli_scraper.find_eli
                )
            ),

        "scrape_from_tuple_signature":
            str(
                inspect.signature(
                    eli_scraper.scrape_from_tuple
                )
            ),

        "find_eli_mentions_202":
            (
                "202"
                in find_source
            ),

        "find_eli_mentions_status_code":
            (
                "status_code"
                in find_source
            ),

        "find_eli_mentions_build_session":
            (
                "build_session"
                in find_source
            ),

        "scrape_from_tuple_mentions_build_session":
            (
                "build_session"
                in scrape_tuple_source
            ),

        "scrape_from_tuple_mentions_find_eli":
            (
                "find_eli"
                in scrape_tuple_source
            ),

        "find_eli_source":
            find_source,

        "scrape_from_tuple_source":
            scrape_tuple_source,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X5 - HTTP 202 EUR-LEX TRANSPORT / RESOLUTION ANATOMY"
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

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print()
    print("=" * 120)
    print("2. TRANSPORT RETRY + SOURCE CONTRACT")
    print("=" * 120)

    retry = retry_config()
    source = source_contract()

    print(
        "Retry configuration:"
    )
    print(
        json.dumps(
            retry,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print(
        "Source contract:"
    )
    print(
        json.dumps(
            {
                key:
                    value
                for key, value
                in source.items()
                if not key.endswith(
                    "_source"
                )
            },
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("3. CURRENT ENDPOINT SERIES")
    print("=" * 120)

    series = {
        "dated_reg_del":
            probe_series(
                url=DATED_CANDIDATES[
                    1
                ],
                accept=(
                    "text/html,"
                    "application/xhtml+xml,"
                    "*/*;q=0.8"
                ),
                attempts=3,
                delay_seconds=1.0,
                label="dated-reg-del",
            ),

        "canonical_oj_eng":
            probe_series(
                url=CANONICAL_OJ_ENG,
                accept=(
                    "text/html,"
                    "application/xhtml+xml,"
                    "*/*;q=0.8"
                ),
                attempts=3,
                delay_seconds=1.0,
                label="canonical-oj-eng",
            ),

        "direct_pdf":
            probe_series(
                url=DIRECT_PDF,
                accept=(
                    "application/pdf,"
                    "*/*;q=0.8"
                ),
                attempts=3,
                delay_seconds=1.0,
                label="direct-pdf",
            ),

        "direct_xml":
            probe_series(
                url=DIRECT_XML,
                accept=(
                    "application/xml,"
                    "text/xml,"
                    "*/*;q=0.8"
                ),
                attempts=3,
                delay_seconds=1.0,
                label="direct-xml",
            ),

        "celex_existence":
            probe_series(
                url=CELEX_EXISTENCE,
                accept="application/rdf+xml",
                attempts=2,
                delay_seconds=1.0,
                label="celex-existence",
            ),
    }

    for name, row in series.items():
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

    print()
    print("=" * 120)
    print("4. find_eli() WITH EXPLICIT SESSION")
    print("=" * 120)

    explicit = (
        probe_find_eli_explicit_session()
    )

    print(
        json.dumps(
            explicit,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("5. find_eli() WITH PRODUCTION-OWNED INTERNAL SESSION(S)")
    print("=" * 120)

    internal = (
        probe_find_eli_internal_session()
    )

    print(
        json.dumps(
            internal,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("6. REAL scrape_from_tuple() PRODUCTION PATH")
    print("=" * 120)

    production_path = (
        probe_scrape_from_tuple_production_path()
    )

    print(
        json.dumps(
            production_path,
            ensure_ascii=False,
            indent=2,
            default=str,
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

    retry_statuses = set(
        retry[
            "https://"
        ][
            "status_forcelist"
        ]
    )

    celex_statuses = (
        series[
            "celex_existence"
        ][
            "statuses"
        ]
    )

    celex_positive = any(
        isinstance(
            status,
            int,
        )
        and 200
        <= status
        < 300
        and status
        != 202
        for status
        in celex_statuses
    )

    eurlex_202_observed = any(
        202
        in (
            row[
                "statuses"
            ]
        )
        for key, row
        in series.items()
        if key
        != "celex_existence"
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "retry_config_readable":
            bool(
                retry
            ),

        "202_not_in_transport_status_forcelist":
            202
            not in retry_statuses,

        "endpoint_series_completed":
            all(
                len(
                    row[
                        "attempts"
                    ]
                )
                >= 2
                for row
                in series.values()
            ),

        "eurlex_202_observed":
            eurlex_202_observed,

        "explicit_find_probe_completed":
            (
                explicit.get(
                    "result"
                )
                is not None
                or explicit.get(
                    "exception"
                )
                is not None
            ),

        "internal_find_probe_completed":
            (
                internal.get(
                    "result"
                )
                is not None
                or internal.get(
                    "exception"
                )
                is not None
            ),

        "production_path_probe_completed":
            (
                production_path.get(
                    "result"
                )
                is not None
                or production_path.get(
                    "exception"
                )
                is not None
            ),

        "hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "external_network_used":
            True,

        "product_red_claimed":
            False,
    }

    # This is anatomy: CELEX existence may itself be transient during the run.
    # We record it, but do not make GREEN depend on it.
    observations = {
        "celex_existence_positive":
            celex_positive,

        "celex_existence_statuses":
            celex_statuses,

        "dated_reg_del_statuses":
            series[
                "dated_reg_del"
            ][
                "statuses"
            ],

        "canonical_oj_eng_statuses":
            series[
                "canonical_oj_eng"
            ][
                "statuses"
            ],

        "direct_pdf_statuses":
            series[
                "direct_pdf"
            ][
                "statuses"
            ],

        "direct_xml_statuses":
            series[
                "direct_xml"
            ][
                "statuses"
            ],

        "explicit_find_result":
            explicit.get(
                "result"
            ),

        "explicit_find_exception_status":
            (
                explicit.get(
                    "exception"
                )
                or {}
            ).get(
                "resolution_status"
            ),

        "internal_find_result":
            internal.get(
                "result"
            ),

        "internal_find_exception_status":
            (
                internal.get(
                    "exception"
                )
                or {}
            ).get(
                "resolution_status"
            ),

        "internal_find_session_count":
            internal.get(
                "session_count"
            ),

        "internal_find_response_count":
            internal.get(
                "response_count"
            ),

        "production_path_result":
            production_path.get(
                "result"
            ),

        "production_path_session_count":
            production_path.get(
                "session_count"
            ),

        "production_path_response_count":
            production_path.get(
                "response_count"
            ),

        "find_eli_source_mentions_202":
            source[
                "find_eli_mentions_202"
            ],

        "transport_retries_202":
            202
            in retry_statuses,
    }

    # `product_red_claimed` is intentionally false and is not a required PASS.
    required_checks = {
        key:
            value
        for key, value
        in checks.items()
        if key
        != "product_red_claimed"
    }

    failing = [
        name
        for name, passed
        in required_checks.items()
        if not passed
    ]

    print()
    print("=" * 120)
    print("7. ASSERTIONS / OBSERVATIONS")
    print("=" * 120)

    for name, passed in required_checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print()
    print(
        "Observations:"
    )
    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Classify the real EUR-Lex HTTP 202 regime seen in X4, "
                "compare explicit-session and production-owned-session "
                "find_eli behavior, inspect transport retry policy, and "
                "probe the true scrape_from_tuple production path. "
                "Anatomy only; no product RED assertion."
            ),

        "retry_configuration":
            retry,

        "source_contract":
            source,

        "endpoint_series":
            series,

        "find_eli_explicit_session":
            explicit,

        "find_eli_internal_session":
            internal,

        "scrape_from_tuple_production_path":
            production_path,

        "observations":
            observations,

        "checks":
            checks,

        "required_failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "production_code_modified":
            False,

        "external_network_used":
            True,

        "product_red_claimed":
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
        newline="\n",
    )

    print()
    print("=" * 120)
    print("8. RESULT")
    print("=" * 120)

    print(
        "Failing required checks:",
        failing,
    )

    print(
        "Overall P1-06X5 HTTP 202 anatomy:",
        "GREEN"
        if not failing
        else "RED",
    )

    print(
        "Product RED claimed:",
        False,
    )

    print(
        "Production code modified:",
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
        if not failing
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
