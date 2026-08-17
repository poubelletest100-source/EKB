from __future__ import annotations

import argparse
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import time
import traceback
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06X12"

CAMPAIGN_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x12"
)

DOCUMENT_ROOT = (
    CAMPAIGN_ROOT
    / "acquired_documents"
)

LOG_ROOT = (
    CAMPAIGN_ROOT
    / "logs"
)

RESULTS_JSONL = (
    CAMPAIGN_ROOT
    / "full_acquisition_results.jsonl"
)

RESULTS_CSV = (
    CAMPAIGN_ROOT
    / "full_acquisition_results.csv"
)

SUMMARY_JSON = (
    CAMPAIGN_ROOT
    / "full_acquisition_summary.json"
)

PROGRESS_JSON = (
    CAMPAIGN_ROOT
    / "progress.json"
)

V2_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06v2_full_excel_effective_run_scope_preflight_green_20260816"
)

X11_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x11_real_network_x3_x7_x10_integration_green_20260816"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/eli_scraper.py":
        "12b8942c82e98beff029f2e2789120300fea8a9ed3990bcd9bf8dc33b8dd67a0",

    "modules/http_client.py":
        "d4094a6336e51af80b4e71b84ccc615c8eb1b61f53bfee7156fdbd397e9bda49",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "runtime_input:data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",

    "V2/MANIFEST.json":
        "ebf23c0e63d41176e67f2c2bd216e3b93379dd7dbdc1244d1c3ff625e784c1c3",

    "V2/SHA256SUMS.txt":
        "c0843bd55426adcf9b90ad2370cc5728bb7bbbebdc9fab40dd5ab9e83965c379",

    "X11/MANIFEST.json":
        "a7c7096cbfb22176033e1eb01f4f60bc03c0cbe9f278e24a49e99003a2cff736",

    "X11/SHA256SUMS.txt":
        "e4f053289bf57fc3597aaf2e5886770530a69df187102b6ad4f0356cd956b15c",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",

    "config.py":
        ROOT / "config.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",

    "runtime_input:data/RTS_links.xlsx":
        ROOT / "data" / "RTS_links.xlsx",

    "V2/MANIFEST.json":
        V2_CHECKPOINT / "MANIFEST.json",

    "V2/SHA256SUMS.txt":
        V2_CHECKPOINT / "SHA256SUMS.txt",

    "X11/MANIFEST.json":
        X11_CHECKPOINT / "MANIFEST.json",

    "X11/SHA256SUMS.txt":
        X11_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def resolve_configured_path(value: Any) -> Path:
    path = Path(value)

    if path.is_absolute():
        return path.resolve()

    return (ROOT / path).resolve()


def normalize_type(value: Any) -> str | None:
    if pd.isna(value):
        return None

    text = str(value).strip()
    return text or None


def normalize_int(value: Any) -> int | None:
    if pd.isna(value):
        return None

    try:
        return int(float(value))
    except Exception:
        return None


def tuple_from_values(
    doc_type: Any,
    year: Any,
    number: Any,
) -> tuple[str, int, int] | None:
    normalized_type = normalize_type(doc_type)
    normalized_year = normalize_int(year)
    normalized_number = normalize_int(number)

    if (
        normalized_type is None
        or normalized_year is None
        or normalized_number is None
    ):
        return None

    return (
        normalized_type,
        normalized_year,
        normalized_number,
    )


def celex_from_tuple(
    doc_type: str,
    year: int,
    number: int,
) -> str:
    code = {
        "regulation": "R",
        "directive": "L",
        "decision": "D",
        "reg": "R",
        "dir": "L",
        "dec": "D",
    }.get(
        doc_type.strip().lower()
    )

    if code is None:
        return (
            f"UNKNOWN-{doc_type}-{year}-{number}"
        )

    return (
        f"3{year:04d}{code}{number:04d}"
    )


def dataframe_tuples(
    df: pd.DataFrame,
) -> set[tuple[str, int, int]]:
    rows: set[
        tuple[str, int, int]
    ] = set()

    for _, row in df.iterrows():
        values = (
            row.get("Type"),
            row.get("Year"),
            row.get("Number"),
        )

        if all(
            pd.isna(value)
            for value in values
        ):
            continue

        tup = tuple_from_values(
            *values
        )

        if tup is None:
            raise RuntimeError(
                "Invalid acquisition tuple: "
                + repr(values)
            )

        rows.add(
            tup
        )

    return rows


def build_effective_scope() -> tuple[
    list[dict[str, Any]],
    Path,
]:
    configured_path = resolve_configured_path(
        config.RTS_LINKS_FILE
    )

    if not configured_path.is_file():
        raise FileNotFoundError(
            configured_path
        )

    df = pd.read_excel(
        configured_path,
        engine="openpyxl",
    )

    main_df = (
        df[
            [
                "Type",
                "Year",
                "Number",
            ]
        ]
        .drop_duplicates()
    )

    related_df = (
        eli_scraper
        ._related_documents(
            df
        )
    )

    main = dataframe_tuples(
        main_df
    )

    related = dataframe_tuples(
        related_df
    )

    effective = (
        main
        | related
    )

    rows = []

    for doc_type, year, number in sorted(
        effective,
        key=lambda item: (
            celex_from_tuple(
                *item
            ),
            item[
                0
            ].lower(),
            item[
                1
            ],
            item[
                2
            ],
        ),
    ):
        role = (
            "main"
            if (
                doc_type,
                year,
                number,
            )
            in main
            else "related"
        )

        rows.append(
            {
                "doc_type":
                    doc_type,

                "year":
                    year,

                "number":
                    number,

                "celex":
                    celex_from_tuple(
                        doc_type,
                        year,
                        number,
                    ),

                "role":
                    role,
            }
        )

    return (
        rows,
        configured_path,
    )


def classify_artifacts(
    doc_path: Path,
) -> dict[str, Any]:
    counts = {
        "pdf": 0,
        "html": 0,
        "xml": 0,
        "rdf": 0,
        "zip": 0,
        "other": 0,
    }

    valid_counts = {
        "pdf": 0,
        "nonempty_html": 0,
        "nonempty_xml": 0,
        "nonempty_rdf": 0,
    }

    files: list[
        dict[str, Any]
    ] = []

    if not doc_path.is_dir():
        return {
            "counts":
                counts,

            "valid_counts":
                valid_counts,

            "total_files":
                0,

            "files":
                files,

            "eli_identity":
                None,
        }

    eli_identity = None

    for path in sorted(
        doc_path.rglob("*")
    ):
        if not path.is_file():
            continue

        relative = (
            path
            .relative_to(
                doc_path
            )
            .as_posix()
        )

        suffix = (
            path
            .suffix
            .lower()
        )

        size = path.stat().st_size

        file_row: dict[
            str,
            Any,
        ] = {
            "path":
                relative,

            "size":
                size,
        }

        if path.name == "eli_url.txt":
            try:
                eli_identity = (
                    path
                    .read_text(
                        encoding="utf-8",
                    )
                    .strip()
                )
            except Exception:
                eli_identity = None

            counts[
                "other"
            ] += 1

            files.append(
                file_row
            )

            continue

        if suffix == ".pdf":
            counts[
                "pdf"
            ] += 1

            starts_pdf = (
                path.read_bytes()[
                    :5
                ]
                == b"%PDF-"
            )

            file_row[
                "starts_pdf"
            ] = starts_pdf

            if (
                starts_pdf
                and size > 5
            ):
                valid_counts[
                    "pdf"
                ] += 1

        elif suffix in {
            ".html",
            ".htm",
            ".xhtml",
        }:
            counts[
                "html"
            ] += 1

            if size > 0:
                valid_counts[
                    "nonempty_html"
                ] += 1

        elif suffix == ".xml":
            counts[
                "xml"
            ] += 1

            if size > 0:
                valid_counts[
                    "nonempty_xml"
                ] += 1

        elif suffix == ".rdf":
            counts[
                "rdf"
            ] += 1

            if size > 0:
                valid_counts[
                    "nonempty_rdf"
                ] += 1

        elif suffix == ".zip":
            counts[
                "zip"
            ] += 1

        else:
            counts[
                "other"
            ] += 1

        files.append(
            file_row
        )

    return {
        "counts":
            counts,

        "valid_counts":
            valid_counts,

        "total_files":
            len(
                files
            ),

        "files":
            files,

        "eli_identity":
            eli_identity,
    }


def load_latest_results() -> dict[
    str,
    dict[str, Any],
]:
    latest: dict[
        str,
        dict[str, Any],
    ] = {}

    if not RESULTS_JSONL.is_file():
        return latest

    for raw in RESULTS_JSONL.read_text(
        encoding="utf-8"
    ).splitlines():
        raw = raw.strip()

        if not raw:
            continue

        row = json.loads(
            raw
        )

        celex = str(
            row.get(
                "celex",
                "",
            )
        )

        if celex:
            latest[
                celex
            ] = row

    return latest


def append_result(
    row: dict[str, Any],
) -> None:
    with RESULTS_JSONL.open(
        "a",
        encoding="utf-8",
    ) as handle:
        handle.write(
            json.dumps(
                row,
                ensure_ascii=False,
                default=str,
            )
            + "\n"
        )


def write_progress(
    *,
    total: int,
    completed: int,
    latest: dict[
        str,
        dict[str, Any],
    ],
) -> None:
    statuses = Counter(
        row.get(
            "status",
            "UNKNOWN",
        )
        for row in latest.values()
    )

    payload = {
        "phase":
            PHASE,

        "total":
            total,

        "completed_records_this_run":
            completed,

        "latest_unique_records":
            len(
                latest
            ),

        "statuses":
            dict(
                sorted(
                    statuses.items()
                )
            ),
    }

    PROGRESS_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def resolution_status_value(
    exc: BaseException,
) -> str | None:
    status = getattr(
        exc,
        "status",
        None,
    )

    value = getattr(
        status,
        "value",
        None,
    )

    if value is not None:
        return str(
            value
        )

    if status is not None:
        return str(
            status
        )

    return None


def classify_exception_status(
    exc: BaseException,
) -> str:
    resolution = (
        resolution_status_value(
            exc
        )
        or ""
    ).strip().lower()

    if resolution == "transient_failure":
        return "TRANSIENT_FAILURE"

    if resolution == "indeterminate":
        return "INDETERMINATE"

    if resolution == "confirmed_not_found":
        return "CONFIRMED_NOT_FOUND"

    return "EXCEPTION"


def run_one(
    item: dict[str, Any],
) -> dict[str, Any]:
    celex = item[
        "celex"
    ]

    log_path = (
        LOG_ROOT
        / f"{celex}.log"
    )

    buffer = io.StringIO()

    started = time.perf_counter()

    eli_url = None
    returned_path = None
    exception = None
    status = "EXCEPTION"
    resolution_status = None
    exception_cause_type = None

    session = build_session(
        None
    )

    try:
        with redirect_stdout(
            buffer
        ), redirect_stderr(
            buffer
        ):
            eli_url = (
                eli_scraper
                .find_eli(
                    item[
                        "doc_type"
                    ],
                    item[
                        "year"
                    ],
                    item[
                        "number"
                    ],
                    session=session,
                )
            )

            if not eli_url:
                status = (
                    "CONFIRMED_NOT_FOUND"
                )

                resolution_status = (
                    "confirmed_not_found"
                )

            else:
                returned_path = (
                    eli_scraper
                    .scrape_eli_content(
                        eli_url,
                        output_path=DOCUMENT_ROOT,
                        session=session,
                    )
                )

                if returned_path is None:
                    status = (
                        "SCRAPE_FAILED"
                    )

                else:
                    status = (
                        "SUCCESS"
                    )

    except Exception as exc:
        resolution_status = (
            resolution_status_value(
                exc
            )
        )

        cause = getattr(
            exc,
            "cause",
            None,
        )

        exception_cause_type = (
            type(
                cause
            ).__name__
            if cause is not None
            else None
        )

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
                resolution_status,

            "cause_type":
                exception_cause_type,

            "traceback":
                traceback.format_exc(),
        }

        status = classify_exception_status(
            exc
        )

    finally:
        session.close()

    elapsed = (
        time.perf_counter()
        - started
    )

    log_text = buffer.getvalue()

    log_path.write_text(
        log_text,
        encoding="utf-8",
    )

    artifact_info = {
        "counts": {
            "pdf": 0,
            "html": 0,
            "xml": 0,
            "rdf": 0,
            "zip": 0,
            "other": 0,
        },

        "valid_counts": {
            "pdf": 0,
            "nonempty_html": 0,
            "nonempty_xml": 0,
            "nonempty_rdf": 0,
        },

        "total_files":
            0,

        "files":
            [],

        "eli_identity":
            None,
    }

    resolved_doc_path = None

    if returned_path:
        resolved_doc_path = Path(
            returned_path
        )

        artifact_info = classify_artifacts(
            resolved_doc_path
        )

        non_identity_files = (
            artifact_info[
                "counts"
            ][
                "pdf"
            ]
            + artifact_info[
                "counts"
            ][
                "html"
            ]
            + artifact_info[
                "counts"
            ][
                "xml"
            ]
            + artifact_info[
                "counts"
            ][
                "rdf"
            ]
            + artifact_info[
                "counts"
            ][
                "zip"
            ]
        )

        if (
            status
            == "SUCCESS"
            and non_identity_files
            == 0
        ):
            status = (
                "ARTIFACTS_EMPTY"
            )

    row = {
        **item,

        "status":
            status,

        "resolution_status":
            resolution_status,

        "eli_url":
            eli_url,

        "returned_path":
            (
                str(
                    resolved_doc_path
                )
                if resolved_doc_path
                is not None
                else None
            ),

        "elapsed_seconds":
            round(
                elapsed,
                3,
            ),

        "artifact_counts":
            artifact_info[
                "counts"
            ],

        "artifact_valid_counts":
            artifact_info[
                "valid_counts"
            ],

        "artifact_total_files":
            artifact_info[
                "total_files"
            ],

        "artifact_files":
            artifact_info[
                "files"
            ],

        "persisted_eli_identity":
            artifact_info[
                "eli_identity"
            ],

        "log_path":
            str(
                log_path
            ),

        "log_nonempty":
            bool(
                log_text.strip()
            ),

        "exception_cause_type":
            exception_cause_type,

        "exception":
            exception,
    }

    return row


def write_csv(
    latest: dict[
        str,
        dict[str, Any],
    ],
) -> None:
    rows = []

    for celex in sorted(
        latest
    ):
        row = latest[
            celex
        ]

        counts = row.get(
            "artifact_counts",
            {},
        )

        valid = row.get(
            "artifact_valid_counts",
            {},
        )

        exception = (
            row.get(
                "exception"
            )
            or {}
        )

        rows.append(
            {
                "celex":
                    celex,

                "role":
                    row.get(
                        "role"
                    ),

                "doc_type":
                    row.get(
                        "doc_type"
                    ),

                "year":
                    row.get(
                        "year"
                    ),

                "number":
                    row.get(
                        "number"
                    ),

                "status":
                    row.get(
                        "status"
                    ),

                "resolution_status":
                    row.get(
                        "resolution_status"
                    ),

                "eli_url":
                    row.get(
                        "eli_url"
                    ),

                "persisted_eli_identity":
                    row.get(
                        "persisted_eli_identity"
                    ),

                "elapsed_seconds":
                    row.get(
                        "elapsed_seconds"
                    ),

                "pdf_files":
                    counts.get(
                        "pdf",
                        0,
                    ),

                "valid_pdf_files":
                    valid.get(
                        "pdf",
                        0,
                    ),

                "html_files":
                    counts.get(
                        "html",
                        0,
                    ),

                "xml_files":
                    counts.get(
                        "xml",
                        0,
                    ),

                "rdf_files":
                    counts.get(
                        "rdf",
                        0,
                    ),

                "zip_files":
                    counts.get(
                        "zip",
                        0,
                    ),

                "other_files":
                    counts.get(
                        "other",
                        0,
                    ),

                "artifact_total_files":
                    row.get(
                        "artifact_total_files",
                        0,
                    ),

                "log_path":
                    row.get(
                        "log_path"
                    ),

                "exception_type":
                    exception.get(
                        "type"
                    ),

                "exception_cause_type":
                    exception.get(
                        "cause_type"
                    ),

                "exception_message":
                    exception.get(
                        "message"
                    ),
            }
        )

    pd.DataFrame(
        rows
    ).to_csv(
        RESULTS_CSV,
        index=False,
        encoding="utf-8-sig",
    )


def build_summary(
    *,
    scope: list[dict[str, Any]],
    runtime_input: Path,
    initial_hashes: dict[str, str],
    final_hashes: dict[str, str],
    latest: dict[
        str,
        dict[str, Any],
    ],
) -> dict[str, Any]:
    statuses = Counter(
        row.get(
            "status",
            "UNKNOWN",
        )
        for row in latest.values()
    )

    resolution_statuses = Counter(
        (
            row.get(
                "resolution_status"
            )
            or "none"
        )
        for row in latest.values()
    )

    format_docs = Counter()
    format_files = Counter()
    valid_format_docs = Counter()

    failures = []

    incomplete_successes = []

    for celex, row in sorted(
        latest.items()
    ):
        counts = row.get(
            "artifact_counts",
            {},
        )

        valid = row.get(
            "artifact_valid_counts",
            {},
        )

        for fmt in (
            "pdf",
            "html",
            "xml",
            "rdf",
            "zip",
            "other",
        ):
            count = int(
                counts.get(
                    fmt,
                    0,
                )
            )

            format_files[
                fmt
            ] += count

            if count > 0:
                format_docs[
                    fmt
                ] += 1

        if int(
            valid.get(
                "pdf",
                0,
            )
        ) > 0:
            valid_format_docs[
                "pdf"
            ] += 1

        if int(
            valid.get(
                "nonempty_html",
                0,
            )
        ) > 0:
            valid_format_docs[
                "html"
            ] += 1

        if int(
            valid.get(
                "nonempty_xml",
                0,
            )
        ) > 0:
            valid_format_docs[
                "xml"
            ] += 1

        if int(
            valid.get(
                "nonempty_rdf",
                0,
            )
        ) > 0:
            valid_format_docs[
                "rdf"
            ] += 1

        if row.get(
            "status"
        ) != "SUCCESS":
            failures.append(
                {
                    "celex":
                        celex,

                    "role":
                        row.get(
                            "role"
                        ),

                    "status":
                        row.get(
                            "status"
                        ),

                    "resolution_status":
                        row.get(
                            "resolution_status"
                        ),

                    "eli_url":
                        row.get(
                            "eli_url"
                        ),

                    "log_path":
                        row.get(
                            "log_path"
                        ),

                    "exception":
                        row.get(
                            "exception"
                        ),
                }
            )

        if row.get(
            "status"
        ) == "SUCCESS":
            required_ok = (
                counts.get(
                    "pdf",
                    0,
                )
                >= 1
                and valid.get(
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

            if not required_ok:
                incomplete_successes.append(
                    {
                        "celex":
                            celex,

                        "counts":
                            counts,

                        "valid_counts":
                            valid,
                    }
                )

    total = len(
        scope
    )

    observed = len(
        latest
    )

    success = statuses.get(
        "SUCCESS",
        0,
    )

    all_success = (
        observed
        == total
        and success
        == total
    )

    all_required_formats = (
        all_success
        and len(
            incomplete_successes
        )
        == 0
        and format_docs.get(
            "pdf",
            0,
        )
        == total
        and valid_format_docs.get(
            "pdf",
            0,
        )
        == total
        and format_docs.get(
            "html",
            0,
        )
        == total
        and format_docs.get(
            "xml",
            0,
        )
        == total
        and format_docs.get(
            "rdf",
            0,
        )
        == total
    )

    return {
        "phase":
            PHASE,

        "runtime_input": {
            "path":
                str(
                    runtime_input
                ),

            "sha256":
                digest(
                    runtime_input
                ),
        },

        "scope": {
            "effective_unique_documents":
                total,

            "observed_unique_documents":
                observed,

            "scope_complete":
                observed
                == total,
        },

        "statuses":
            dict(
                sorted(
                    statuses.items()
                )
            ),

        "resolution_statuses":
            dict(
                sorted(
                    resolution_statuses.items()
                )
            ),

        "success_documents":
            success,

        "failure_documents":
            observed
            - success,

        "all_259_success":
            all_success,

        "format_document_coverage":
            dict(
                sorted(
                    format_docs.items()
                )
            ),

        "valid_format_document_coverage":
            dict(
                sorted(
                    valid_format_docs.items()
                )
            ),

        "format_file_totals":
            dict(
                sorted(
                    format_files.items()
                )
            ),

        "all_required_formats_present":
            all_required_formats,

        "incomplete_successes":
            incomplete_successes,

        "failures":
            failures,

        "failure_class_counts": {
            "CONFIRMED_NOT_FOUND":
                statuses.get(
                    "CONFIRMED_NOT_FOUND",
                    0,
                ),

            "TRANSIENT_FAILURE":
                statuses.get(
                    "TRANSIENT_FAILURE",
                    0,
                ),

            "INDETERMINATE":
                statuses.get(
                    "INDETERMINATE",
                    0,
                ),

            "SCRAPE_FAILED":
                statuses.get(
                    "SCRAPE_FAILED",
                    0,
                ),

            "ARTIFACTS_EMPTY":
                statuses.get(
                    "ARTIFACTS_EMPTY",
                    0,
                ),

            "EXCEPTION":
                statuses.get(
                    "EXCEPTION",
                    0,
                ),
        },

        "production_hashes": {
            "initial":
                initial_hashes,

            "final":
                final_hashes,

            "unchanged":
                initial_hashes
                == final_hashes
                == EXPECTED_HASHES,
        },

        "production_code_modified":
            False,

        "network_used":
            True,

        "campaign_contract": {
            "fresh_full_scope":
                True,

            "expected_scope":
                259,

            "expected_success_if_service_available":
                259,

            "expected_required_formats_per_success":
                {
                    "pdf":
                        ">=1 and valid %PDF-",

                    "html":
                        ">=1",

                    "xml":
                        ">=1",

                    "rdf":
                        ">=2",
                },

            "non_success_is_automatic_product_red":
                False,

            "resume_semantics":
                (
                    "--resume skips only latest SUCCESS records; "
                    "all non-success records are retried."
                ),
        },

        "product_red_claimed":
            False,

        "decision":
            (
                "This is a large-scale integration/robustness gate. "
                "Any non-success is classified explicitly but remains "
                "evidence requiring FACT/HYPOTHESIS/DECISION diagnosis "
                "before any product RED or patch is declared."
            ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "P1-06X12 fresh instrumented full acquisition "
            "campaign over the exact 259-document runtime scope "
            "under the sealed X7+X10 baselines."
        )
    )

    parser.add_argument(
        "--resume",
        action="store_true",
        help=(
            "Skip documents whose latest recorded status is SUCCESS. "
            "Retry every non-success document."
        ),
    )

    parser.add_argument(
        "--pause",
        type=float,
        default=0.0,
        help=(
            "Optional pause in seconds between documents. "
            "Default: 0."
        ),
    )

    return parser.parse_args()


def main() -> int:
    args = parse_args()

    print("=" * 120)
    print(
        "P1-06X12 - FULL 259-DOCUMENT POST-X11 ACQUISITION CAMPAIGN"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH + V2/X11 SEAL GATES")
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
            + (
                "PASS"
                if passed
                else "FAIL"
            )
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
    print("2. BUILD EXACT EFFECTIVE SCOPE")
    print("=" * 120)

    scope, runtime_input = (
        build_effective_scope()
    )

    print(
        "Runtime input:",
        runtime_input,
    )

    print(
        "Runtime input SHA256:",
        digest(
            runtime_input
        ),
    )

    print(
        "Effective unique documents:",
        len(
            scope
        ),
    )

    if len(
        scope
    ) != 259:
        raise RuntimeError(
            "Expected exactly 259 effective documents, got "
            + str(
                len(
                    scope
                )
            )
        )

    roles = Counter(
        row[
            "role"
        ]
        for row in scope
    )

    types = Counter(
        row[
            "doc_type"
        ]
        for row in scope
    )

    print(
        "Role distribution:",
        dict(
            sorted(
                roles.items()
            )
        ),
    )

    print(
        "Type distribution:",
        dict(
            sorted(
                types.items()
            )
        ),
    )

    CAMPAIGN_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    DOCUMENT_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    LOG_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    if (
        RESULTS_JSONL.exists()
        and not args.resume
    ):
        raise RuntimeError(
            "X12 campaign result file already exists. "
            "Use --resume to retry non-success records: "
            + str(
                RESULTS_JSONL
            )
        )

    latest = load_latest_results()

    print()
    print("=" * 120)
    print("3. CAMPAIGN")
    print("=" * 120)

    completed_now = 0
    skipped_success = 0

    total = len(
        scope
    )

    for index, item in enumerate(
        scope,
        start=1,
    ):
        celex = item[
            "celex"
        ]

        previous = latest.get(
            celex
        )

        if (
            args.resume
            and previous is not None
            and previous.get(
                "status"
            )
            == "SUCCESS"
        ):
            skipped_success += 1

            print(
                f"[{index:03d}/{total:03d}] "
                f"{celex} SKIP SUCCESS"
            )

            continue

        print(
            f"[{index:03d}/{total:03d}] "
            f"{celex} START "
            f"({item['role']})"
        )

        row = run_one(
            item
        )

        append_result(
            row
        )

        latest[
            celex
        ] = row

        completed_now += 1

        counts = row[
            "artifact_counts"
        ]

        valid = row[
            "artifact_valid_counts"
        ]

        print(
            f"[{index:03d}/{total:03d}] "
            f"{celex} {row['status']} "
            f"resolution={row['resolution_status']} "
            f"pdf={counts['pdf']}/{valid['pdf']}valid "
            f"html={counts['html']} "
            f"xml={counts['xml']} "
            f"rdf={counts['rdf']} "
            f"files={row['artifact_total_files']} "
            f"seconds={row['elapsed_seconds']}"
        )

        write_progress(
            total=total,
            completed=completed_now,
            latest=latest,
        )

        write_csv(
            latest
        )

        if args.pause > 0:
            time.sleep(
                args.pause
            )

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path in HASH_PATHS.items()
    }

    write_csv(
        latest
    )

    summary = build_summary(
        scope=scope,
        runtime_input=runtime_input,
        initial_hashes=initial_hashes,
        final_hashes=final_hashes,
        latest=latest,
    )

    SUMMARY_JSON.write_text(
        json.dumps(
            summary,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("4. CAMPAIGN SUMMARY")
    print("=" * 120)

    print(
        "Completed now:",
        completed_now,
    )

    print(
        "Skipped prior SUCCESS:",
        skipped_success,
    )

    print(
        "Observed unique documents:",
        summary[
            "scope"
        ][
            "observed_unique_documents"
        ],
    )

    print(
        "Scope complete:",
        summary[
            "scope"
        ][
            "scope_complete"
        ],
    )

    print(
        "Statuses:",
        summary[
            "statuses"
        ],
    )

    print(
        "Resolution statuses:",
        summary[
            "resolution_statuses"
        ],
    )

    print(
        "Failure class counts:",
        summary[
            "failure_class_counts"
        ],
    )

    print(
        "Format document coverage:",
        summary[
            "format_document_coverage"
        ],
    )

    print(
        "Valid format document coverage:",
        summary[
            "valid_format_document_coverage"
        ],
    )

    print(
        "Format file totals:",
        summary[
            "format_file_totals"
        ],
    )

    print(
        "Incomplete SUCCESS records:",
        len(
            summary[
                "incomplete_successes"
            ]
        ),
    )

    print(
        "Failures:",
        len(
            summary[
                "failures"
            ]
        ),
    )

    print(
        "All 259 SUCCESS:",
        summary[
            "all_259_success"
        ],
    )

    print(
        "All required formats present:",
        summary[
            "all_required_formats_present"
        ],
    )

    print(
        "Production hashes unchanged:",
        summary[
            "production_hashes"
        ][
            "unchanged"
        ],
    )

    print(
        "Results JSONL:",
        RESULTS_JSONL,
    )

    print(
        "Results CSV:",
        RESULTS_CSV,
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Progress JSON:",
        PROGRESS_JSON,
    )

    print(
        "Document root:",
        DOCUMENT_ROOT,
    )

    print(
        "Log root:",
        LOG_ROOT,
    )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)

    campaign_completed = (
        summary[
            "scope"
        ][
            "scope_complete"
        ]
    )

    source_unchanged = (
        summary[
            "production_hashes"
        ][
            "unchanged"
        ]
    )

    harness_green = (
        campaign_completed
        and source_unchanged
    )

    full_green = (
        harness_green
        and summary[
            "all_259_success"
        ]
        and summary[
            "all_required_formats_present"
        ]
    )

    print(
        "Campaign evidence harness:",
        (
            "GREEN"
            if harness_green
            else "RED"
        ),
    )

    print(
        "Full acquisition integration gate:",
        (
            "GREEN"
            if full_green
            else "NEEDS_DIAGNOSIS"
        ),
    )

    print(
        "All 259 documents observed:",
        campaign_completed,
    )

    print(
        "All 259 documents SUCCESS:",
        summary[
            "all_259_success"
        ],
    )

    print(
        "All required formats present:",
        summary[
            "all_required_formats_present"
        ],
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

    print(
        "Important: any non-success or incomplete-success "
        "record requires FACT/HYPOTHESIS/DECISION diagnosis "
        "before a product RED or patch is declared."
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if harness_green
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
