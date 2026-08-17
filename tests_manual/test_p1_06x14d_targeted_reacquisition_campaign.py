from __future__ import annotations

"""
P1-06X14D — TARGETED REACQUISITION OF THE 7 HISTORICAL WRONG-IDENTITY DOCUMENTS

Real-network, isolated repair campaign after X14C proved all seven requests
now resolve to their own legal identity.

Safety:
- NEVER writes to data/input.
- NEVER mutates the historical X12 corpus.
- writes only under tests_manual/test_p1_06x14d/.
- 3 TOTAL attempts per requested CELEX.
- persistent state; validated SUCCESS entries are never replayed.
- selected ELI identity is checked before acquisition.
- returned physical folder identity is checked after acquisition.
- requires non-empty HTML, PDF, XML and RDF artifacts.
- no promotion to Stage 3 is performed here.

This campaign creates a repair pack only. Promotion/merge is a separate gate.
"""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import eli_scraper


EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "2cfc63b91095567579e623d4ab9a7c75528804774fab926d40990da4cc237a36",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "tests_manual/test_p1_06x14_post_patch_identity_integrity_green_v2.py":
        "5e88f647d5f944c6ab422c7fd5aabfc66ad699299ec18c43fe439850c644b467",
    "tests_manual/test_p1_06x14c_real_resolution_audit.py":
        "2c8118dadd70434398af59b9d0987e9a978d84ae1b9cc07c8c878057d4f9d163",
}

X14C_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "p1_06x14c_real_resolution_audit.json"
)

CAMPAIGN_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x14d"
)

DOCUMENT_ROOT = (
    CAMPAIGN_ROOT
    / "acquired_documents"
)

STATE_PATH = (
    CAMPAIGN_ROOT
    / "campaign_state.json"
)

RESULTS_JSONL = (
    CAMPAIGN_ROOT
    / "acquisition_results.jsonl"
)

SUMMARY_JSON = (
    CAMPAIGN_ROOT
    / "campaign_summary.json"
)

MAX_ATTEMPTS = 3

TARGETS = [
    "32016R0098",
    "32016R0099",
    "32021R0931",
    "32022R1210",
    "32022R1994",
    "32022R2060",
    "32024R0855",
]

CELEX_RE = re.compile(
    r"^3(?P<year>\d{4})(?P<kind>[RLD])(?P<number>\d{4})$",
    re.IGNORECASE,
)

ELI_RE = re.compile(
    r"/eli/"
    r"(?P<kind>"
    r"reg(?:_impl|_del)?"
    r"|dir(?:_impl|_del)?"
    r"|dec(?:_impl|_del)?"
    r")/"
    r"(?P<year>\d{4})/"
    r"(?P<number>\d+)"
    r"(?:/|$)",
    re.IGNORECASE,
)

FOLDER_RE = re.compile(
    r"^(?P<sector>[023])"
    r"(?P<year>\d{4})"
    r"(?P<kind>[RLD])"
    r"(?P<number>\d{4})"
    r"(?:-(?P<date>\d{8}))?$",
    re.IGNORECASE,
)

KIND_TO_TYPE = {
    "R": "Regulation",
    "L": "Directive",
    "D": "Decision",
}

ELI_KIND_TO_CELEX_KIND = {
    "reg": "R",
    "reg_impl": "R",
    "reg_del": "R",
    "dir": "L",
    "dir_impl": "L",
    "dir_del": "L",
    "dec": "D",
    "dec_impl": "D",
    "dec_del": "D",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def atomic_json_write(
    path: Path,
    payload: dict[str, Any],
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    tmp = path.with_suffix(
        path.suffix + ".tmp"
    )
    tmp.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def append_jsonl(
    path: Path,
    payload: dict[str, Any],
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    with path.open(
        "a",
        encoding="utf-8",
        newline="\n",
    ) as handle:
        handle.write(
            json.dumps(
                payload,
                ensure_ascii=False,
                default=str,
            )
            + "\n"
        )


def parse_celex(
    celex: str,
) -> tuple[str, int, int]:
    match = CELEX_RE.match(
        celex
    )
    if not match:
        raise ValueError(
            f"Unsupported CELEX shape: {celex}"
        )

    return (
        KIND_TO_TYPE[
            match.group("kind").upper()
        ],
        int(
            match.group("year")
        ),
        int(
            match.group("number")
        ),
    )


def eli_base_celex(
    eli_url: str | None,
) -> str | None:
    if not eli_url:
        return None

    match = ELI_RE.search(
        str(eli_url)
    )
    if not match:
        return None

    kind = (
        ELI_KIND_TO_CELEX_KIND.get(
            match.group("kind").lower()
        )
    )
    if kind is None:
        return None

    return (
        "3"
        + match.group("year")
        + kind
        + f"{int(match.group('number')):04d}"
    )


def folder_base_celex(
    folder_name: str,
) -> str | None:
    match = FOLDER_RE.match(
        folder_name
    )
    if not match:
        return None

    return (
        "3"
        + match.group("year")
        + match.group("kind").upper()
        + match.group("number")
    )


def all_files(
    root: Path,
) -> list[Path]:
    if not root.is_dir():
        return []

    return sorted(
        [
            path
            for path in root.rglob("*")
            if path.is_file()
        ],
        key=lambda path:
            path.relative_to(root)
            .as_posix()
            .lower(),
    )


def validate_pdf(
    path: Path,
) -> bool:
    if (
        not path.is_file()
        or path.stat().st_size <= 4
    ):
        return False

    try:
        return (
            path.read_bytes()[:5]
            == b"%PDF-"
        )
    except OSError:
        return False


def validate_textish(
    path: Path,
) -> bool:
    if (
        not path.is_file()
        or path.stat().st_size <= 0
    ):
        return False

    try:
        prefix = (
            path.read_bytes()[:4096]
            .lstrip()
            .lower()
        )
    except OSError:
        return False

    return bool(prefix)


def artifact_inventory(
    folder: Path,
) -> dict[str, Any]:
    files = all_files(
        folder
    )

    by_type: dict[
        str,
        list[Path],
    ] = {
        "html": [],
        "pdf": [],
        "xml": [],
        "rdf": [],
        "other": [],
    }

    for path in files:
        suffix = path.suffix.lower()

        if suffix in {
            ".html",
            ".htm",
            ".xhtml",
        }:
            by_type["html"].append(
                path
            )
        elif suffix == ".pdf":
            by_type["pdf"].append(
                path
            )
        elif suffix == ".xml":
            by_type["xml"].append(
                path
            )
        elif suffix == ".rdf":
            by_type["rdf"].append(
                path
            )
        else:
            by_type["other"].append(
                path
            )

    valid = {
        "html":
            sum(
                validate_textish(path)
                for path in by_type[
                    "html"
                ]
            ),
        "pdf":
            sum(
                validate_pdf(path)
                for path in by_type[
                    "pdf"
                ]
            ),
        "xml":
            sum(
                validate_textish(path)
                for path in by_type[
                    "xml"
                ]
            ),
        "rdf":
            sum(
                validate_textish(path)
                for path in by_type[
                    "rdf"
                ]
            ),
    }

    counts = {
        key: len(value)
        for key, value in (
            by_type.items()
        )
    }

    required_green = all(
        valid[key] >= 1
        for key in (
            "html",
            "pdf",
            "xml",
            "rdf",
        )
    )

    manifest = []

    for path in files:
        manifest.append(
            {
                "relative_path":
                    path.relative_to(
                        folder
                    ).as_posix(),
                "size":
                    path.stat().st_size,
                "sha256":
                    digest(path),
            }
        )

    return {
        "counts":
            counts,
        "valid_counts":
            valid,
        "required_artifacts_green":
            required_green,
        "total_files":
            len(files),
        "manifest":
            manifest,
    }


def load_x14c_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not X14C_EVIDENCE.is_file():
        return False, {
            "reason":
                "missing X14C evidence",
        }

    payload = json.loads(
        X14C_EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    rows = (
        payload.get("rows")
        or []
    )

    resolved_map = {
        row.get(
            "requested_celex"
        ):
            row.get(
                "selected_base_celex"
            )
        for row in rows
        if row.get(
            "classification"
        )
        == "CORRECT_RESOLVED"
    }

    gate = (
        payload.get("phase")
        == "P1-06X14C"
        and payload.get(
            "identity_safety_green"
        )
        is True
        and payload.get(
            "corpus_repair_ready"
        )
        is True
        and payload.get(
            "correct_resolved_count"
        )
        == 7
        and set(
            resolved_map
        )
        == set(
            TARGETS
        )
        and all(
            requested
            == resolved_map[
                requested
            ]
            for requested in TARGETS
        )
        and payload.get(
            "production_code_modified_by_test"
        )
        is False
        and payload.get(
            "production_corpus_modified_by_test"
        )
        is False
        and payload.get(
            "acquisition_download_invoked"
        )
        is False
    )

    return gate, {
        "phase":
            payload.get(
                "phase"
            ),
        "identity_safety_green":
            payload.get(
                "identity_safety_green"
            ),
        "corpus_repair_ready":
            payload.get(
                "corpus_repair_ready"
            ),
        "correct_resolved_count":
            payload.get(
                "correct_resolved_count"
            ),
        "resolved_map":
            resolved_map,
    }


def initial_state() -> dict[str, Any]:
    return {
        "schema_version":
            1,
        "phase":
            "P1-06X14D",
        "max_attempts":
            MAX_ATTEMPTS,
        "targets":
            TARGETS,
        "documents": {
            celex: {
                "status":
                    "PENDING",
                "attempts":
                    0,
                "selected_eli":
                    None,
                "returned_path":
                    None,
                "folder":
                    None,
                "folder_base_celex":
                    None,
                "artifact_inventory":
                    None,
                "last_error":
                    None,
            }
            for celex in TARGETS
        },
    }


def load_or_create_state() -> dict[str, Any]:
    CAMPAIGN_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )
    DOCUMENT_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not STATE_PATH.exists():
        state = initial_state()
        atomic_json_write(
            STATE_PATH,
            state,
        )
        return state

    state = json.loads(
        STATE_PATH.read_text(
            encoding="utf-8"
        )
    )

    if (
        state.get(
            "schema_version"
        )
        != 1
        or state.get(
            "phase"
        )
        != "P1-06X14D"
        or state.get(
            "max_attempts"
        )
        != MAX_ATTEMPTS
        or state.get(
            "targets"
        )
        != TARGETS
        or set(
            (
                state.get(
                    "documents"
                )
                or {}
            ).keys()
        )
        != set(
            TARGETS
        )
    ):
        raise RuntimeError(
            "Existing X14D state is incompatible; refusing silent reset."
        )

    return state


def update_state(
    state: dict[str, Any],
) -> None:
    atomic_json_write(
        STATE_PATH,
        state,
    )


def classify_exception(
    exc: BaseException,
) -> dict[str, Any]:
    status = getattr(
        exc,
        "status",
        None,
    )
    cause = getattr(
        exc,
        "cause",
        None,
    )

    return {
        "type":
            type(exc).__name__,
        "message":
            str(exc),
        "resolution_status":
            getattr(
                status,
                "value",
                None,
            ),
        "cause_type":
            (
                type(cause).__name__
                if cause is not None
                else None
            ),
        "cause_message":
            (
                str(cause)
                if cause is not None
                else None
            ),
    }


def acquire_one(
    celex: str,
    state: dict[str, Any],
) -> bool:
    record = state[
        "documents"
    ][celex]

    if record[
        "status"
    ] == "SUCCESS":
        print(
            celex,
            "already validated SUCCESS; skip",
        )
        return True

    if int(
        record[
            "attempts"
        ]
    ) >= MAX_ATTEMPTS:
        print(
            celex,
            "attempt budget exhausted; skip",
        )
        return False

    doc_type, year, number = (
        parse_celex(
            celex
        )
    )

    record[
        "attempts"
    ] = (
        int(
            record[
                "attempts"
            ]
        )
        + 1
    )
    record[
        "status"
    ] = "IN_PROGRESS"
    record[
        "last_error"
    ] = None

    update_state(
        state
    )

    attempt = record[
        "attempts"
    ]

    print()
    print(
        f"{celex} — attempt {attempt}/{MAX_ATTEMPTS}"
    )

    selected_eli = None

    try:
        selected_eli = (
            eli_scraper.find_eli(
                doc_type,
                year,
                number,
            )
        )

        selected_base = (
            eli_base_celex(
                selected_eli
            )
        )

        print(
            "  selected ELI:",
            selected_eli,
        )
        print(
            "  selected base CELEX:",
            selected_base,
        )

        if (
            selected_eli is None
            or selected_base
            != celex
        ):
            raise RuntimeError(
                "Identity safety gate failed before acquisition: "
                f"requested={celex}, selected={selected_base}, "
                f"eli={selected_eli}"
            )

        returned_path = (
            eli_scraper.scrape_eli_content(
                selected_eli,
                output_path=(
                    DOCUMENT_ROOT
                ),
            )
        )

        if not returned_path:
            raise RuntimeError(
                "scrape_eli_content returned no document path"
            )

        folder = Path(
            str(
                returned_path
            )
        )

        if not folder.is_absolute():
            folder = (
                ROOT
                / folder
            )

        try:
            folder.resolve().relative_to(
                DOCUMENT_ROOT.resolve()
            )
        except ValueError as exc:
            raise RuntimeError(
                "Returned acquisition path escaped isolated X14D document root: "
                f"{folder}"
            ) from exc

        if not folder.is_dir():
            raise RuntimeError(
                f"Returned document folder does not exist: {folder}"
            )

        folder_base = (
            folder_base_celex(
                folder.name
            )
        )

        print(
            "  returned folder:",
            folder.name,
        )
        print(
            "  folder base CELEX:",
            folder_base,
        )

        if folder_base != celex:
            raise RuntimeError(
                "Post-acquisition folder identity mismatch: "
                f"requested={celex}, folder={folder.name}, "
                f"folder_base={folder_base}"
            )

        inventory = (
            artifact_inventory(
                folder
            )
        )

        print(
            "  artifact counts:",
            inventory[
                "counts"
            ],
        )
        print(
            "  valid counts:",
            inventory[
                "valid_counts"
            ],
        )
        print(
            "  required artifacts GREEN:",
            inventory[
                "required_artifacts_green"
            ],
        )

        if not inventory[
            "required_artifacts_green"
        ]:
            raise RuntimeError(
                "Required artifact validation failed "
                "(need >=1 valid HTML/PDF/XML/RDF)"
            )

        record[
            "status"
        ] = "SUCCESS"
        record[
            "selected_eli"
        ] = selected_eli
        record[
            "returned_path"
        ] = str(
            folder
        )
        record[
            "folder"
        ] = folder.name
        record[
            "folder_base_celex"
        ] = folder_base
        record[
            "artifact_inventory"
        ] = inventory
        record[
            "last_error"
        ] = None

        update_state(
            state
        )

        append_jsonl(
            RESULTS_JSONL,
            {
                "requested_celex":
                    celex,
                "attempt":
                    attempt,
                "status":
                    "SUCCESS",
                "selected_eli":
                    selected_eli,
                "selected_base_celex":
                    selected_base,
                "returned_path":
                    str(
                        folder
                    ),
                "folder":
                    folder.name,
                "folder_base_celex":
                    folder_base,
                "artifact_counts":
                    inventory[
                        "counts"
                    ],
                "artifact_valid_counts":
                    inventory[
                        "valid_counts"
                    ],
            },
        )

        print(
            "  RESULT: SUCCESS"
        )

        return True

    except Exception as exc:
        error = (
            classify_exception(
                exc
            )
        )

        record[
            "status"
        ] = (
            "FAILED"
            if record[
                "attempts"
            ]
            >= MAX_ATTEMPTS
            else "PENDING"
        )
        record[
            "selected_eli"
        ] = selected_eli
        record[
            "last_error"
        ] = error

        update_state(
            state
        )

        append_jsonl(
            RESULTS_JSONL,
            {
                "requested_celex":
                    celex,
                "attempt":
                    attempt,
                "status":
                    record[
                        "status"
                    ],
                "selected_eli":
                    selected_eli,
                "selected_base_celex":
                    eli_base_celex(
                        selected_eli
                    ),
                "error":
                    error,
            },
        )

        print(
            "  RESULT:",
            record[
                "status"
            ],
        )
        print(
            "  error:",
            error,
        )

        return False


def summarize(
    state: dict[str, Any],
) -> dict[str, Any]:
    docs = state[
        "documents"
    ]

    statuses = Counter(
        row[
            "status"
        ]
        for row in (
            docs.values()
        )
    )

    success_rows = {
        celex: row
        for celex, row in (
            docs.items()
        )
        if row[
            "status"
        ]
        == "SUCCESS"
    }

    folders = [
        row[
            "folder"
        ]
        for row in (
            success_rows.values()
        )
        if row.get(
            "folder"
        )
    ]

    folder_bases = [
        row[
            "folder_base_celex"
        ]
        for row in (
            success_rows.values()
        )
        if row.get(
            "folder_base_celex"
        )
    ]

    all_success = (
        len(
            success_rows
        )
        == len(
            TARGETS
        )
    )

    unique_folder_count = len(
        set(
            folders
        )
    )

    zero_collisions = (
        len(
            folders
        )
        == unique_folder_count
    )

    identities_exact = (
        all_success
        and all(
            celex
            == row[
                "folder_base_celex"
            ]
            for celex, row in (
                success_rows.items()
            )
        )
    )

    artifacts_green = (
        all_success
        and all(
            (
                row.get(
                    "artifact_inventory"
                )
                or {}
            ).get(
                "required_artifacts_green"
            )
            is True
            for row in (
                success_rows.values()
            )
        )
    )

    repair_pack_ready = (
        all_success
        and zero_collisions
        and identities_exact
        and artifacts_green
    )

    return {
        "phase":
            "P1-06X14D",
        "status_counts":
            dict(
                sorted(
                    statuses.items()
                )
            ),
        "success_count":
            len(
                success_rows
            ),
        "target_count":
            len(
                TARGETS
            ),
        "folders":
            folders,
        "folder_bases":
            folder_bases,
        "unique_folder_count":
            unique_folder_count,
        "zero_folder_collisions":
            zero_collisions,
        "identities_exact":
            identities_exact,
        "artifacts_green":
            artifacts_green,
        "repair_pack_ready":
            repair_pack_ready,
        "documents":
            docs,
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "historical_x12_modified":
            False,
        "external_network_used":
            True,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X14D — TARGETED REACQUISITION "
        "OF 7 HISTORICAL WRONG-IDENTITY DOCUMENTS"
    )
    print("=" * 120)

    print()
    print("1. FROZEN X14 / X14C GATES")
    print("-" * 120)

    hashes_ok = True

    for relative, expected in (
        EXPECTED_HASHES.items()
    ):
        path = (
            ROOT
            / relative
        )
        actual = (
            digest(path)
            if path.is_file()
            else None
        )
        passed = (
            actual
            == expected
        )

        hashes_ok = (
            hashes_ok
            and passed
        )

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  expected:",
            expected,
        )
        print(
            "  actual:  ",
            actual,
        )

    x14c_ok, x14c_summary = (
        load_x14c_gate()
    )

    print(
        "X14C repair-ready semantic gate:",
        "PASS"
        if x14c_ok
        else "FAIL",
    )
    print(
        "  X14C:",
        x14c_summary,
    )

    if not (
        hashes_ok
        and x14c_ok
    ):
        print(
            "P1-06X14D: ABORT — frozen X14/X14C baseline not established."
        )
        return 2

    # Hard isolation guard.
    runtime_root = (
        Path(
            config.DATA_PATH
        )
        / config.INPUTS_FOLDER
    )

    historical_x12 = (
        ROOT
        / "tests_manual"
        / "test_p1_06x12"
        / "acquired_documents"
    )

    if (
        DOCUMENT_ROOT.resolve()
        == runtime_root.resolve()
        or DOCUMENT_ROOT.resolve()
        == historical_x12.resolve()
    ):
        raise RuntimeError(
            "X14D isolation guard failed"
        )

    print()
    print("2. CAMPAIGN ROOT / RESUME CONTRACT")
    print("-" * 120)
    print(
        "campaign root:",
        CAMPAIGN_ROOT,
    )
    print(
        "document root:",
        DOCUMENT_ROOT,
    )
    print(
        "runtime data/input:",
        runtime_root,
    )
    print(
        "historical X12 root:",
        historical_x12,
    )
    print(
        "max total attempts per CELEX:",
        MAX_ATTEMPTS,
    )
    print(
        "writes to runtime:",
        False,
    )
    print(
        "writes to historical X12:",
        False,
    )

    state = (
        load_or_create_state()
    )

    print()
    print("3. TARGETED REAL ACQUISITION")
    print("-" * 120)

    # Multiple rounds, but each document has a hard persisted total budget.
    for _round in range(
        MAX_ATTEMPTS
    ):
        pending = [
            celex
            for celex in TARGETS
            if state[
                "documents"
            ][celex][
                "status"
            ]
            != "SUCCESS"
            and int(
                state[
                    "documents"
                ][celex][
                    "attempts"
                ]
            )
            < MAX_ATTEMPTS
        ]

        if not pending:
            break

        print()
        print(
            "Pending this round:",
            pending,
        )

        for celex in pending:
            acquire_one(
                celex,
                state,
            )

    summary = summarize(
        state
    )

    atomic_json_write(
        SUMMARY_JSON,
        summary,
    )

    print()
    print("4. SUMMARY")
    print("-" * 120)
    print(
        "status counts:",
        summary[
            "status_counts"
        ],
    )
    print(
        "success count:",
        summary[
            "success_count"
        ],
        "/",
        summary[
            "target_count"
        ],
    )
    print(
        "unique physical folders:",
        summary[
            "unique_folder_count"
        ],
    )
    print(
        "zero folder collisions:",
        summary[
            "zero_folder_collisions"
        ],
    )
    print(
        "folder identities exact:",
        summary[
            "identities_exact"
        ],
    )
    print(
        "required artifacts all GREEN:",
        summary[
            "artifacts_green"
        ],
    )
    print(
        "REPAIR_PACK_READY:",
        summary[
            "repair_pack_ready"
        ],
    )
    print(
        "Summary:",
        SUMMARY_JSON.relative_to(
            ROOT
        ),
    )
    print(
        "State:",
        STATE_PATH.relative_to(
            ROOT
        ),
    )
    print(
        "Results JSONL:",
        RESULTS_JSONL.relative_to(
            ROOT
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Production corpus modified:",
        False,
    )
    print(
        "Historical X12 modified:",
        False,
    )

    print()
    print("5. RESULT")
    print("-" * 120)

    if summary[
        "repair_pack_ready"
    ]:
        print(
            "P1-06X14D: GREEN / REPAIR PACK READY — "
            "7/7 documents reacquired in isolation with exact legal identity, "
            "unique physical folders and validated HTML/PDF/XML/RDF artifacts."
        )
        return 0

    exhausted = [
        celex
        for celex in TARGETS
        if state[
            "documents"
        ][celex][
            "status"
        ]
        != "SUCCESS"
        and int(
            state[
                "documents"
            ][celex][
                "attempts"
            ]
        )
        >= MAX_ATTEMPTS
    ]

    print(
        "P1-06X14D: NOT READY — "
        "targeted campaign remains incomplete. "
        "No promotion performed."
    )
    print(
        "Exhausted CELEX:",
        exhausted,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
