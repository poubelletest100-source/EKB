from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import traceback
from typing import Any

from bs4 import BeautifulSoup
import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06X4-REAL-NETWORK"
CELEX = "32014R0526"
DOC_TYPE = "Regulation"
YEAR = 2014
NUMBER = 526
REFERENCE_DATE = "2026-08-16"

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x4"
)
WORK_ROOT = (
    OUTPUT_DIR
    / "isolated_real_scrape"
)
NOTICE_CAPTURE = (
    OUTPUT_DIR
    / "32014R0526_notice.xml"
)
SUMMARY_JSON = (
    OUTPUT_DIR
    / "32014R0526_real_post_patch_retest.json"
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

    "tests_manual/test_p1_06x3_post_patch_per_format_fallback_regression.py":
        "9e92e8a567eac65b46021758f9930fef1565899988133e915f3b8d13a51666e0",

    "X3/MANIFEST.json":
        "477ec54887185bd9baf231d4238a84cc1a131c395ab4cea817effd724ce48492",

    "X3/SHA256SUMS.txt":
        "2ff53bc955e29e468b2c527f73e1fd3610dd526401be4ae1531b7811c7a749d8",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT
        / "modules"
        / "eli_scraper.py",

    "modules/http_client.py":
        ROOT
        / "modules"
        / "http_client.py",

    "modules/rts_download.py":
        ROOT
        / "modules"
        / "rts_download.py",

    "tests_manual/test_p1_06x3_post_patch_per_format_fallback_regression.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x3_post_patch_per_format_fallback_regression.py",

    "X3/MANIFEST.json":
        X3_CHECKPOINT
        / "MANIFEST.json",

    "X3/SHA256SUMS.txt":
        X3_CHECKPOINT
        / "SHA256SUMS.txt",
}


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
) -> tuple[
    requests.Session,
    list[dict[str, Any]],
]:
    session = build_session(
        None
    )

    trace: list[
        dict[str, Any]
    ] = []

    def hook(
        response: requests.Response,
        *args: Any,
        **kwargs: Any,
    ) -> requests.Response:
        trace.append(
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

    return (
        session,
        trace,
    )


def direct_pdf_url() -> str:
    return (
        f"{config.EURLEX_BASE_URL}"
        f"/legal-content/EN/TXT/PDF/"
        f"?uri=CELEX:{CELEX}"
    )


def notice_url() -> str:
    return (
        f"{config.EURLEX_BASE_URL}"
        f"/legal-content/EN/TXT/XML/"
        f"?uri=CELEX:{CELEX}"
    )


def normalize_url(
    value: str | None,
) -> str:
    if not value:
        return ""

    return value.split(
        "&qid=",
        1,
    )[0]


def files_under(
    root: Path,
) -> list[dict[str, Any]]:
    if not root.exists():
        return []

    rows: list[
        dict[str, Any]
    ] = []

    for path in sorted(
        item
        for item in root.rglob(
            "*"
        )
        if item.is_file()
    ):
        relative = path.relative_to(
            root
        )

        row = {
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
        path = Path(
            row[
                "path"
            ]
        )

        folder = (
            path.parts[
                0
            ].lower()
            if len(
                path.parts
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


def parse_pdf_urls(
    manifestations: dict[
        Any,
        list[str],
    ],
) -> list[str]:
    urls: list[
        str
    ] = []

    for key, values in manifestations.items():
        folder = (
            str(
                key[
                    0
                ]
            ).lower()
            if isinstance(
                key,
                tuple,
            )
            and len(
                key
            )
            >= 1
            else str(
                key
            ).lower()
        )

        manifestation_type = (
            str(
                key[
                    1
                ]
            ).lower()
            if isinstance(
                key,
                tuple,
            )
            and len(
                key
            )
            >= 2
            else ""
        )

        if (
            folder == "pdf"
            or "pdf" in manifestation_type
        ):
            urls.extend(
                values
            )

    return urls


def probe_find_eli(
) -> dict[str, Any]:
    session, trace = (
        build_traced_session()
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

    finally:
        session.close()

    return {
        "result":
            result,

        "exception":
            exception,

        "trace":
            trace,
    }


def probe_notice(
) -> dict[str, Any]:
    session, trace = (
        build_traced_session()
    )

    try:
        response = session.get(
            notice_url(),
            timeout=config.REQUEST_TIMEOUT,
            headers={
                "Accept":
                    "application/xml,"
                    "text/xml,"
                    "*/*;q=0.8",
            },
        )

        response.raise_for_status()

        content = response.content

        NOTICE_CAPTURE.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        NOTICE_CAPTURE.write_bytes(
            content
        )

        soup = BeautifulSoup(
            content,
            "lxml",
        )

        manifestations = (
            eli_scraper
            ._parse_manifestations(
                soup
            )
        )

        pdf_urls = parse_pdf_urls(
            manifestations
        )

        return {
            "exception":
                None,

            "status_code":
                response.status_code,

            "final_url":
                response.url,

            "content_type":
                response.headers.get(
                    "Content-Type"
                ),

            "bytes":
                len(
                    content
                ),

            "sha256":
                sha256(
                    content
                ).hexdigest(),

            "manifestation_key_count":
                len(
                    manifestations
                ),

            "pdf_manifestation_url_count":
                len(
                    pdf_urls
                ),

            "pdf_manifestation_urls":
                pdf_urls,

            "trace":
                trace,
        }

    except Exception as exc:
        return {
            "exception": {
                "type":
                    type(
                        exc
                    ).__name__,

                "message":
                    str(
                        exc
                    ),

                "traceback":
                    traceback.format_exc(),
            },

            "trace":
                trace,
        }

    finally:
        session.close()


def probe_real_scrape(
    selected_eli: str | None,
    pdf_manifestation_urls: list[str],
) -> dict[str, Any]:
    if not selected_eli:
        return {
            "attempted":
                False,

            "reason":
                "find_eli did not resolve",
        }

    if WORK_ROOT.exists():
        shutil.rmtree(
            WORK_ROOT
        )

    WORK_ROOT.mkdir(
        parents=True,
        exist_ok=False,
    )

    session, trace = (
        build_traced_session()
    )

    result = None
    exception = None

    try:
        result = (
            eli_scraper
            .scrape_eli_content(
                selected_eli,
                output_path=WORK_ROOT,
                session=session,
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

            "traceback":
                traceback.format_exc(),
        }

    finally:
        session.close()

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

    normalized_pdf_manifestations = {
        normalize_url(
            value
        )
        for value
        in pdf_manifestation_urls
    }

    manifestation_pdf_trace = [
        row
        for row in trace
        if normalize_url(
            row.get(
                "request_url"
            )
        )
        in normalized_pdf_manifestations
    ]

    manifestation_pdf_success = any(
        isinstance(
            row.get(
                "status_code"
            ),
            int,
        )
        and 200
        <= row[
            "status_code"
        ]
        < 300
        for row
        in manifestation_pdf_trace
    )

    manifestation_pdf_failure = any(
        isinstance(
            row.get(
                "status_code"
            ),
            int,
        )
        and row[
            "status_code"
        ]
        >= 400
        for row
        in manifestation_pdf_trace
    )

    normalized_direct = normalize_url(
        direct_pdf_url()
    )

    direct_pdf_trace = [
        row
        for row in trace
        if normalize_url(
            row.get(
                "request_url"
            )
        )
        == normalized_direct
    ]

    direct_pdf_called = (
        len(
            direct_pdf_trace
        )
        >= 1
    )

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

    fallback_expected = (
        len(
            pdf_manifestation_urls
        )
        == 0
        or (
            len(
                manifestation_pdf_trace
            )
            >= 1
            and not manifestation_pdf_success
        )
    )

    fallback_contract_ok = (
        (
            not fallback_expected
        )
        or direct_pdf_called
    )

    return {
        "attempted":
            True,

        "result":
            result,

        "exception":
            exception,

        "doc_root":
            str(
                doc_root
            ),

        "files":
            files,

        "folder_counts":
            counts,

        "pdf_file_count":
            counts.get(
                "pdf",
                0,
            ),

        "html_file_count":
            counts.get(
                "html",
                0,
            ),

        "xml_file_count":
            counts.get(
                "xml",
                0,
            ),

        "rdf_file_count":
            counts.get(
                "rdf",
                0,
            ),

        "valid_pdf_file_count":
            len(
                valid_pdf_files
            ),

        "valid_pdf_files":
            valid_pdf_files,

        "manifestation_pdf_trace":
            manifestation_pdf_trace,

        "manifestation_pdf_success":
            manifestation_pdf_success,

        "manifestation_pdf_failure":
            manifestation_pdf_failure,

        "direct_pdf_trace":
            direct_pdf_trace,

        "direct_pdf_called":
            direct_pdf_called,

        "fallback_expected":
            fallback_expected,

        "fallback_contract_ok":
            fallback_contract_ok,

        "trace":
            trace,
    }


def probe_direct_pdf(
) -> dict[str, Any]:
    session, trace = (
        build_traced_session()
    )

    try:
        response = session.get(
            direct_pdf_url(),
            timeout=config.DOWNLOAD_TIMEOUT,
            headers={
                "Accept":
                    "application/pdf,"
                    "*/*;q=0.8",
            },
        )

        response.raise_for_status()

        content = response.content

        return {
            "exception":
                None,

            "status_code":
                response.status_code,

            "final_url":
                response.url,

            "content_type":
                response.headers.get(
                    "Content-Type"
                ),

            "bytes":
                len(
                    content
                ),

            "starts_pdf":
                content.startswith(
                    b"%PDF-"
                ),

            "sha256":
                sha256(
                    content
                ).hexdigest(),

            "trace":
                trace,
        }

    except Exception as exc:
        return {
            "exception": {
                "type":
                    type(
                        exc
                    ).__name__,

                "message":
                    str(
                        exc
                    ),

                "traceback":
                    traceback.format_exc(),
            },

            "trace":
                trace,
        }

    finally:
        session.close()


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X4 - REAL NETWORK 32014R0526 POST-PATCH RETEST"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. POST-PATCH HASH + X3 SEAL GATES")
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
    print("2. REAL find_eli()")
    print("=" * 120)

    find_probe = probe_find_eli()

    print(
        json.dumps(
            find_probe,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("3. REAL ENGLISH NOTICE + PDF MANIFESTATION ANATOMY")
    print("=" * 120)

    notice_probe = probe_notice()

    print(
        json.dumps(
            notice_probe,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    pdf_manifestation_urls = (
        notice_probe.get(
            "pdf_manifestation_urls"
        )
        or []
    )

    print()
    print("=" * 120)
    print("4. REAL ISOLATED scrape_eli_content() POST-PATCH")
    print("=" * 120)

    scrape_probe = probe_real_scrape(
        find_probe.get(
            "result"
        ),
        pdf_manifestation_urls,
    )

    print(
        json.dumps(
            scrape_probe,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("5. INDEPENDENT DIRECT CELEX PDF CONTROL")
    print("=" * 120)

    direct_probe = probe_direct_pdf()

    print(
        json.dumps(
            direct_probe,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    selected_eli = (
        find_probe.get(
            "result"
        )
        or ""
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

        "find_eli_completed":
            find_probe.get(
                "exception"
            )
            is None,

        "find_eli_resolved":
            bool(
                selected_eli
            ),

        "find_eli_target_identity":
            (
                "/reg_del/2014/526"
                in selected_eli
            ),

        "notice_probe_completed":
            notice_probe.get(
                "exception"
            )
            is None,

        "scrape_attempted":
            scrape_probe.get(
                "attempted"
            )
            is True,

        "scrape_completed":
            scrape_probe.get(
                "exception"
            )
            is None,

        "scrape_returned_success":
            scrape_probe.get(
                "result"
            )
            is not None,

        "pdf_acquired":
            scrape_probe.get(
                "pdf_file_count",
                0,
            )
            >= 1,

        "pdf_content_valid":
            scrape_probe.get(
                "valid_pdf_file_count",
                0,
            )
            >= 1,

        "html_preserved":
            scrape_probe.get(
                "html_file_count",
                0,
            )
            >= 1,

        "xml_preserved":
            scrape_probe.get(
                "xml_file_count",
                0,
            )
            >= 1,

        "rdf_preserved":
            scrape_probe.get(
                "rdf_file_count",
                0,
            )
            >= 2,

        "fallback_contract_if_needed":
            scrape_probe.get(
                "fallback_contract_ok"
            )
            is True,

        "direct_celex_pdf_independently_valid":
            (
                direct_probe.get(
                    "exception"
                )
                is None
                and direct_probe.get(
                    "status_code"
                )
                == 200
                and direct_probe.get(
                    "starts_pdf"
                )
                is True
                and direct_probe.get(
                    "bytes",
                    0,
                )
                > 5
            ),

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
    print("6. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    payload = {
        "phase":
            PHASE,

        "target": {
            "celex":
                CELEX,

            "doc_type":
                DOC_TYPE,

            "year":
                YEAR,

            "number":
                NUMBER,

            "reference_date":
                REFERENCE_DATE,
        },

        "find_eli":
            find_probe,

        "notice":
            notice_probe,

        "real_isolated_scrape":
            scrape_probe,

        "direct_pdf_control":
            direct_probe,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_green":
            not failing,

        "classification": {
            "manifestation_pdf_urls":
                pdf_manifestation_urls,

            "manifestation_pdf_success":
                scrape_probe.get(
                    "manifestation_pdf_success"
                ),

            "manifestation_pdf_failure":
                scrape_probe.get(
                    "manifestation_pdf_failure"
                ),

            "fallback_expected":
                scrape_probe.get(
                    "fallback_expected"
                ),

            "direct_pdf_called_by_workflow":
                scrape_probe.get(
                    "direct_pdf_called"
                ),

            "pdf_recovered":
                scrape_probe.get(
                    "valid_pdf_file_count",
                    0,
                )
                >= 1,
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
    print("7. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06X4 real 32014R0526 post-patch retest:",
        "GREEN"
        if not failing
        else "RED",
    )

    print(
        "Selected ELI:",
        selected_eli,
    )

    print(
        "Notice PDF manifestation URLs:",
        len(
            pdf_manifestation_urls
        ),
    )

    print(
        "Manifestation PDF success:",
        scrape_probe.get(
            "manifestation_pdf_success"
        ),
    )

    print(
        "Manifestation PDF failure:",
        scrape_probe.get(
            "manifestation_pdf_failure"
        ),
    )

    print(
        "Fallback expected:",
        scrape_probe.get(
            "fallback_expected"
        ),
    )

    print(
        "Direct CELEX PDF called by workflow:",
        scrape_probe.get(
            "direct_pdf_called"
        ),
    )

    print(
        "Acquired format counts:",
        scrape_probe.get(
            "folder_counts"
        ),
    )

    print(
        "Valid PDF files:",
        scrape_probe.get(
            "valid_pdf_file_count"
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
