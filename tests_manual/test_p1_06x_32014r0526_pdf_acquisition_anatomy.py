from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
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


PHASE = "P1-06X"
CELEX = "32014R0526"
DOC_TYPE = "Regulation"
YEAR = 2014
NUMBER = 526
REFERENCE_DATE = "2026-08-16"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06x"
WORK_DIR = OUTPUT_DIR / "work"
ISOLATED_ROOT = WORK_DIR / "isolated_scrape"
FALLBACK_ROOT = WORK_DIR / "fallback_only"
SUMMARY_JSON = OUTPUT_DIR / "32014R0526_pdf_acquisition_anatomy.json"
NOTICE_CAPTURE = OUTPUT_DIR / "32014R0526_notice.xml"

W6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06w6_full_259_acquisition_post_fix_green_20260816"
)

W5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06w5_false_not_found_fix_green_20260816"
)

CAMPAIGN_DIR = ROOT / "tests_manual" / "test_p1_06w"
CAMPAIGN_JSONL = CAMPAIGN_DIR / "full_acquisition_results.jsonl"
CAMPAIGN_DOC = CAMPAIGN_DIR / "acquired_documents" / CELEX

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06w6_post_fix_full_acquisition_resume.py":
        "f69f2830a56f7d1b0f3a13ecf4ecc07b2438b88383aaa1aa1e91d9c41c9fd570",

    "W6/MANIFEST.json":
        "62770f93fce09bd3eba73c598db9161e260f74ce1c2280e789bb75495dc61db9",

    "W6/SHA256SUMS.txt":
        "2a95fb411a5db40b3badaef923cc657e244bf4aa3540091ef46f7b843577114f",

    "W5/MANIFEST.json":
        "82ddffb30d7aaeae0b8c9ff532073a21188af6d70f55c942c1c042c0fd30e130",

    "W5/SHA256SUMS.txt":
        "24a75b98a46698c830e6429f9a8c1a1a440fadeb0b71a2cc2bb07f837e12a869",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06w6_post_fix_full_acquisition_resume.py":
        ROOT / "tests_manual" / "test_p1_06w6_post_fix_full_acquisition_resume.py",

    "W6/MANIFEST.json":
        W6_CHECKPOINT / "MANIFEST.json",

    "W6/SHA256SUMS.txt":
        W6_CHECKPOINT / "SHA256SUMS.txt",

    "W5/MANIFEST.json":
        W5_CHECKPOINT / "MANIFEST.json",

    "W5/SHA256SUMS.txt":
        W5_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def response_row(response: requests.Response) -> dict[str, Any]:
    request = getattr(response, "request", None)

    return {
        "method":
            getattr(request, "method", None),

        "request_url":
            getattr(request, "url", None),

        "status_code":
            response.status_code,

        "final_url":
            response.url,

        "content_type":
            response.headers.get("Content-Type"),

        "content_length":
            response.headers.get("Content-Length"),

        "history":
            [
                {
                    "status_code": item.status_code,
                    "url": item.url,
                }
                for item in response.history
            ],
    }


def build_traced_session() -> tuple[requests.Session, list[dict[str, Any]]]:
    session = build_session(None)
    trace: list[dict[str, Any]] = []

    def hook(
        response: requests.Response,
        *args: Any,
        **kwargs: Any,
    ) -> requests.Response:
        trace.append(
            response_row(response)
        )
        return response

    session.hooks.setdefault(
        "response",
        [],
    ).append(
        hook
    )

    return session, trace


def files_under(root: Path) -> list[dict[str, Any]]:
    if not root.exists():
        return []

    rows = []

    for path in sorted(
        item
        for item in root.rglob("*")
        if item.is_file()
    ):
        relative = path.relative_to(root)

        rows.append(
            {
                "path":
                    relative.as_posix(),

                "size":
                    path.stat().st_size,

                "sha256":
                    digest(path),
            }
        )

    return rows


def folder_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: Counter[str] = Counter()

    for row in rows:
        path = Path(
            row["path"]
        )

        if len(path.parts) >= 2:
            key = path.parts[0].lower()
        else:
            key = "other"

        counts[
            key
        ] += 1

    return dict(
        sorted(
            counts.items()
        )
    )


def latest_campaign_rows() -> list[dict[str, Any]]:
    if not CAMPAIGN_JSONL.is_file():
        raise FileNotFoundError(
            CAMPAIGN_JSONL
        )

    rows = []

    for line in CAMPAIGN_JSONL.read_text(
        encoding="utf-8"
    ).splitlines():
        if not line.strip():
            continue

        row = json.loads(
            line
        )

        if row.get(
            "celex"
        ) == CELEX:
            rows.append(
                row
            )

    return rows


def serialize_manifestations(
    manifestations: dict[Any, list[str]],
) -> list[dict[str, Any]]:
    rows = []

    for key, urls in sorted(
        manifestations.items(),
        key=lambda item: str(
            item[0]
        ),
    ):
        if isinstance(
            key,
            tuple,
        ):
            folder = (
                str(
                    key[0]
                )
                if len(key) >= 1
                else None
            )

            manifestation_type = (
                str(
                    key[1]
                )
                if len(key) >= 2
                else None
            )

        else:
            folder = str(
                key
            )
            manifestation_type = None

        rows.append(
            {
                "key_repr":
                    repr(
                        key
                    ),

                "folder":
                    folder,

                "manifestation_type":
                    manifestation_type,

                "url_count":
                    len(
                        urls
                    ),

                "urls":
                    list(
                        urls
                    ),
            }
        )

    return rows


def parsed_pdf_urls(
    manifestations: dict[Any, list[str]],
) -> list[str]:
    urls = []

    for key, values in manifestations.items():
        folder = (
            str(
                key[0]
            ).lower()
            if isinstance(
                key,
                tuple,
            )
            and len(
                key
            ) >= 1
            else str(
                key
            ).lower()
        )

        manifestation_type = (
            str(
                key[1]
            ).lower()
            if isinstance(
                key,
                tuple,
            )
            and len(
                key
            ) >= 2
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


def keyword_counts(content: bytes) -> dict[str, int]:
    lowered = content.lower()

    return {
        keyword:
            lowered.count(
                keyword.encode(
                    "ascii"
                )
            )
        for keyword in (
            "pdfa1a",
            "pdfa2a",
            "fmx4",
            "xhtml",
            "xhtml5",
            "manifestation",
        )
    }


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


def probe_direct_pdf() -> dict[str, Any]:
    session, trace = build_traced_session()

    try:
        url = direct_pdf_url()

        response = session.get(
            url,
            timeout=config.DOWNLOAD_TIMEOUT,
            headers={
                "Accept":
                    "application/pdf,*/*;q=0.8",
            },
        )

        response.raise_for_status()

        content = response.content

        return {
            "url":
                url,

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
            "url":
                direct_pdf_url(),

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


def probe_find_eli() -> dict[str, Any]:
    session, trace = build_traced_session()

    result = None
    exception = None

    try:
        result = eli_scraper.find_eli(
            DOC_TYPE,
            YEAR,
            NUMBER,
            reference_date=REFERENCE_DATE,
            session=session,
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

            "status":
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


def probe_notice() -> dict[str, Any]:
    session, trace = build_traced_session()

    try:
        url = notice_url()

        response = session.get(
            url,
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

        serialized = serialize_manifestations(
            manifestations
        )

        pdf_urls = parsed_pdf_urls(
            manifestations
        )

        return {
            "url":
                url,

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

            "raw_keyword_counts":
                keyword_counts(
                    content
                ),

            "parsed_manifestation_key_count":
                len(
                    manifestations
                ),

            "parsed_manifestations":
                serialized,

            "parsed_pdf_url_count":
                len(
                    pdf_urls
                ),

            "parsed_pdf_urls":
                pdf_urls,

            "trace":
                trace,
        }

    except Exception as exc:
        return {
            "url":
                notice_url(),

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


def probe_isolated_scrape(
    selected_eli: str | None,
) -> dict[str, Any]:
    if not selected_eli:
        return {
            "attempted":
                False,

            "reason":
                "find_eli did not resolve",
        }

    if ISOLATED_ROOT.exists():
        shutil.rmtree(
            ISOLATED_ROOT
        )

    ISOLATED_ROOT.mkdir(
        parents=True,
        exist_ok=False,
    )

    session, trace = build_traced_session()

    result = None
    exception = None

    try:
        result = (
            eli_scraper
            .scrape_eli_content(
                selected_eli,
                output_path=ISOLATED_ROOT,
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
        ISOLATED_ROOT
        / CELEX
    )

    files = files_under(
        doc_root
    )

    counts = folder_counts(
        files
    )

    direct_pdf = direct_pdf_url()

    direct_pdf_called = any(
        (
            row.get(
                "request_url"
            )
            or ""
        )
        .split(
            "&qid=",
            1,
        )[
            0
        ]
        == direct_pdf
        for row in trace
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

        "direct_celex_pdf_called":
            direct_pdf_called,

        "trace":
            trace,
    }


def probe_fallback_only() -> dict[str, Any]:
    if FALLBACK_ROOT.exists():
        shutil.rmtree(
            FALLBACK_ROOT
        )

    doc_root = (
        FALLBACK_ROOT
        / CELEX
    )

    doc_root.mkdir(
        parents=True,
        exist_ok=False,
    )

    session, trace = build_traced_session()

    exception = None

    try:
        eli_scraper._fallback_direct_formats(
            CELEX,
            doc_root,
            session,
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

    files = files_under(
        doc_root
    )

    counts = folder_counts(
        files
    )

    return {
        "doc_root":
            str(
                doc_root
            ),

        "exception":
            exception,

        "files":
            files,

        "folder_counts":
            counts,

        "pdf_file_count":
            counts.get(
                "pdf",
                0,
            ),

        "trace":
            trace,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X - 32014R0526 PDF ACQUISITION ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + W5/W6 SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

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

    if WORK_DIR.exists():
        shutil.rmtree(
            WORK_DIR
        )

    WORK_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    print()
    print("=" * 120)
    print("2. HISTORICAL W/W6 CAMPAIGN EVIDENCE")
    print("=" * 120)

    campaign_rows = latest_campaign_rows()
    campaign_files = files_under(
        CAMPAIGN_DOC
    )
    campaign_counts = folder_counts(
        campaign_files
    )

    print(
        "Campaign records for target:",
        len(
            campaign_rows
        ),
    )

    for index, row in enumerate(
        campaign_rows,
        start=1,
    ):
        print(
            f"record[{index}]:",
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            ),
        )

    print(
        "Campaign folder counts:",
        campaign_counts,
    )

    print(
        "Campaign PDF files:",
        campaign_counts.get(
            "pdf",
            0,
        ),
    )

    print()
    print("=" * 120)
    print("3. REAL find_eli()")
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
    print("4. REAL ENGLISH XML NOTICE + RUNTIME MANIFESTATION PARSER")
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

    print()
    print("=" * 120)
    print("5. DIRECT CELEX PDF PROBE")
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

    print()
    print("=" * 120)
    print("6. FULL ISOLATED scrape_eli_content()")
    print("=" * 120)

    isolated_probe = probe_isolated_scrape(
        find_probe.get(
            "result"
        )
    )

    print(
        json.dumps(
            isolated_probe,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("7. DIRECT FALLBACK HELPER IN ISOLATION")
    print("=" * 120)

    fallback_probe = probe_fallback_only()

    print(
        json.dumps(
            fallback_probe,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    parsed_key_count = (
        notice_probe.get(
            "parsed_manifestation_key_count"
        )
        if isinstance(
            notice_probe,
            dict,
        )
        else None
    )

    parsed_pdf_count = (
        notice_probe.get(
            "parsed_pdf_url_count"
        )
        if isinstance(
            notice_probe,
            dict,
        )
        else None
    )

    direct_pdf_valid = (
        direct_probe.get(
            "status_code"
        )
        == 200
        and direct_probe.get(
            "starts_pdf"
        )
        is True
    )

    isolated_pdf_count = (
        isolated_probe.get(
            "pdf_file_count"
        )
        if isinstance(
            isolated_probe,
            dict,
        )
        else None
    )

    fallback_pdf_count = (
        fallback_probe.get(
            "pdf_file_count"
        )
        if isinstance(
            fallback_probe,
            dict,
        )
        else None
    )

    normal_called_direct_pdf = (
        isolated_probe.get(
            "direct_celex_pdf_called"
        )
        if isinstance(
            isolated_probe,
            dict,
        )
        else None
    )

    likely_format_gap = (
        isinstance(
            parsed_key_count,
            int,
        )
        and parsed_key_count > 0
        and parsed_pdf_count == 0
        and direct_pdf_valid
        and isolated_pdf_count == 0
        and fallback_pdf_count
        is not None
        and fallback_pdf_count > 0
        and normal_called_direct_pdf is False
    )

    observations = {
        "campaign_pdf_missing":
            campaign_counts.get(
                "pdf",
                0,
            )
            == 0,

        "find_eli_resolved":
            bool(
                find_probe.get(
                    "result"
                )
            ),

        "selected_eli":
            find_probe.get(
                "result"
            ),

        "notice_manifestations_nonempty":
            (
                isinstance(
                    parsed_key_count,
                    int,
                )
                and parsed_key_count > 0
            ),

        "notice_parsed_pdf_url_count":
            parsed_pdf_count,

        "direct_celex_pdf_valid":
            direct_pdf_valid,

        "isolated_scrape_pdf_count":
            isolated_pdf_count,

        "isolated_scrape_called_direct_celex_pdf":
            normal_called_direct_pdf,

        "fallback_only_pdf_count":
            fallback_pdf_count,

        "likely_per_format_fallback_gap":
            likely_format_gap,
    }

    print()
    print("=" * 120)
    print("8. CROSS-OBSERVATIONS")
    print("=" * 120)

    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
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

        "campaign_target_record_present":
            len(
                campaign_rows
            )
            >= 1,

        "find_probe_completed":
            (
                find_probe.get(
                    "exception"
                )
                is None
            ),

        "notice_probe_completed":
            (
                notice_probe.get(
                    "exception"
                )
                is None
            ),

        "direct_pdf_probe_completed":
            (
                direct_probe.get(
                    "exception"
                )
                is None
            ),

        "isolated_scrape_attempted":
            isolated_probe.get(
                "attempted"
            )
            is True,

        "fallback_probe_completed":
            fallback_probe.get(
                "exception"
            )
            is None,

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_used":
            True,

        "product_red_claimed":
            False,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    payload = {
        "phase":
            PHASE,

        "target":
            {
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

                "direct_pdf_url":
                    direct_pdf_url(),

                "notice_url":
                    notice_url(),
            },

        "purpose":
            (
                "Diagnose why 32014R0526 is SUCCESS with pdf=0 in the "
                "259-document campaign even though a direct EUR-Lex CELEX "
                "PDF representation exists. This is anatomy only: no "
                "production patch and no normative product RED assertion."
            ),

        "campaign_rows":
            campaign_rows,

        "campaign_files":
            campaign_files,

        "campaign_folder_counts":
            campaign_counts,

        "find_eli":
            find_probe,

        "notice":
            notice_probe,

        "direct_pdf":
            direct_probe,

        "isolated_scrape":
            isolated_probe,

        "fallback_only":
            fallback_probe,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "production_code_modified":
            False,

        "network_used":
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
    print("9. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print()
    print("=" * 120)
    print("10. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06X 32014R0526 PDF anatomy:",
        "GREEN"
        if not failing
        else "RED",
    )

    print(
        "Likely per-format fallback gap:",
        likely_format_gap,
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Notice capture:",
        NOTICE_CAPTURE,
    )

    print(
        "Production code modified:",
        False,
    )

    print(
        "Network used:",
        True,
    )

    print(
        "Product RED claimed:",
        False,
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
