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


PHASE = "P1-06W6"

CAMPAIGN_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06w"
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

W5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06w5_false_not_found_fix_green_20260816"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/eli_scraper.py":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "tests_manual/test_p1_06v2_full_excel_effective_run_scope_preflight.py":
        "dc0cbf9bbdaa0a70ab36b7b25cd233d3559beb87ca73e118f70fcc759b7c5da8",

    "tests_manual/checkpoint_p1_06v2_full_excel_effective_run_scope_preflight_green.py":
        "bee678e2c3e0af6fe7b0233082aa9fd5ee65e3bc36c1f67edcc1388c8390e617",

    "V2/MANIFEST.json":
        "ebf23c0e63d41176e67f2c2bd216e3b93379dd7dbdc1244d1c3ff625e784c1c3",

    "V2/SHA256SUMS.txt":
        "c0843bd55426adcf9b90ad2370cc5728bb7bbbebdc9fab40dd5ab9e83965c379",

    "runtime_input:data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",

    "tests_manual/test_p1_06w_instrumented_full_259_acquisition_campaign.py":
        "5b1a5114e0925429288cea641cf8b04fd2c6b48876066723fe806d609b1028c1",

    "W5/MANIFEST.json":
        "82ddffb30d7aaeae0b8c9ff532073a21188af6d70f55c942c1c042c0fd30e130",

    "W5/SHA256SUMS.txt":
        "24a75b98a46698c830e6429f9a8c1a1a440fadeb0b71a2cc2bb07f837e12a869",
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

    "tests_manual/test_p1_06v2_full_excel_effective_run_scope_preflight.py":
        ROOT
        / "tests_manual"
        / "test_p1_06v2_full_excel_effective_run_scope_preflight.py",

    "tests_manual/checkpoint_p1_06v2_full_excel_effective_run_scope_preflight_green.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06v2_full_excel_effective_run_scope_preflight_green.py",

    "V2/MANIFEST.json":
        V2_CHECKPOINT / "MANIFEST.json",

    "V2/SHA256SUMS.txt":
        V2_CHECKPOINT / "SHA256SUMS.txt",

    "runtime_input:data/RTS_links.xlsx":
        ROOT / "data" / "RTS_links.xlsx",

    "tests_manual/test_p1_06w_instrumented_full_259_acquisition_campaign.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w_instrumented_full_259_acquisition_campaign.py",

    "W5/MANIFEST.json":
        W5_CHECKPOINT / "MANIFEST.json",

    "W5/SHA256SUMS.txt":
        W5_CHECKPOINT / "SHA256SUMS.txt",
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

    files = []

    if not doc_path.is_dir():
        return {
            "counts":
                counts,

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

            files.append(
                relative
            )
            continue

        if suffix == ".pdf":
            counts[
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

        elif suffix == ".xml":
            counts[
                "xml"
            ] += 1

        elif suffix == ".rdf":
            counts[
                "rdf"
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
            relative
        )

    return {
        "counts":
            counts,

        "total_files":
            len(
                files
            ),

        "files":
            files,

        "eli_identity":
            eli_identity,
    }


def load_latest_results() -> dict[str, dict[str, Any]]:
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
    latest: dict[str, dict[str, Any]],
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

        "completed_records":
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
                    "ELI_NOT_FOUND"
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
        resolution_status = getattr(
            getattr(
                exc,
                "status",
                None,
            ),
            "value",
            None,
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

        if resolution_status == "transient_failure":
            status = "ELI_TRANSIENT_FAILURE"

        elif resolution_status == "indeterminate":
            status = "ELI_INDETERMINATE"

        else:
            status = "EXCEPTION"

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
        "total_files": 0,
        "files": [],
        "eli_identity": None,
    }

    resolved_doc_path = None

    if returned_path:
        resolved_doc_path = Path(
            returned_path
        )

        artifact_info = classify_artifacts(
            resolved_doc_path
        )

        non_identity_files = sum(
            artifact_info[
                "counts"
            ].values()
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

        "exception":
            exception,
    }

    return row


def write_csv(
    latest: dict[str, dict[str, Any]],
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
                    (
                        (
                            row.get(
                                "exception"
                            )
                            or {}
                        )
                        .get(
                            "type"
                        )
                    ),

                "exception_message":
                    (
                        (
                            row.get(
                                "exception"
                            )
                            or {}
                        )
                        .get(
                            "message"
                        )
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
    latest: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    statuses = Counter(
        row.get(
            "status",
            "UNKNOWN",
        )
        for row in latest.values()
    )

    format_docs = Counter()
    format_files = Counter()

    failures = []

    for celex, row in sorted(
        latest.items()
    ):
        counts = row.get(
            "artifact_counts",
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

        "success_documents":
            success,

        "failure_documents":
            observed
            - success,

        "format_document_coverage":
            dict(
                sorted(
                    format_docs.items()
                )
            ),

        "format_file_totals":
            dict(
                sorted(
                    format_files.items()
                )
            ),

        "failures":
            failures,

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

        "contract_defined":
            False,

        "product_red_claimed":
            False,

        "decision":
            (
                "This campaign is evidence collection only. "
                "Any non-success requires FACT/HYPOTHESIS/DECISION "
                "diagnosis before a product RED or patch is declared."
            ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "P1-06W6 post-fix resume of the instrumented full acquisition "
            "campaign over the exact 259-document runtime scope."
        )
    )

    parser.add_argument(
        "--resume",
        action="store_true",
        help=(
            "Skip documents whose latest recorded status is SUCCESS. "
            "Non-success documents are retried."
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

    if not args.resume:
        raise RuntimeError(
            "P1-06W6 must be run with --resume so the 196 existing SUCCESS "
            "records and downloaded artifacts are preserved."
        )

    print("=" * 120)
    print(
        "P1-06W6 - POST-FIX RESUME OF FULL 259-DOCUMENT ACQUISITION CAMPAIGN"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. POST-FIX HASH + V2/W5 SEAL GATES")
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

    print(
        "Role distribution:",
        dict(
            roles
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
            "Campaign result file already exists. "
            "Use --resume to continue/retry non-success records: "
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

        print(
            f"[{index:03d}/{total:03d}] "
            f"{celex} {row['status']} "
            f"pdf={counts['pdf']} "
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
        "Format document coverage:",
        summary[
            "format_document_coverage"
        ],
    )

    print(
        "Format file totals:",
        summary[
            "format_file_totals"
        ],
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

    print(
        "Post-fix resume evidence harness:",
        (
            "GREEN"
            if harness_green
            else "RED"
        ),
    )

    print(
        "All 259 documents observed:",
        campaign_completed,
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
        "Important: non-success records are evidence for "
        "diagnosis, not automatic product REDs."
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
