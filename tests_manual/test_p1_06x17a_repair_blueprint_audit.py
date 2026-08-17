from __future__ import annotations

"""
P1-06X17A — READ-ONLY REPAIR BLUEPRINT AUDIT FOR THE NEW 256-DOCUMENT SCOPE

Goal
----
Determine whether a clean 256-document staging corpus can be assembled from:
- historical X12 acquisitions for all currently in-scope documents except the
  seven historical wrong-identity requests; and
- the seven isolated X14D repaired acquisitions.

No staging directory is created here.
No network.
No acquisition.
No production corpus writes.

Expected blueprint if all evidence remains valid:
- current business scope: 256 = 246 Regulation + 10 Directive + 0 Decision
- X12 source documents retained: 249
- X14D repair documents used: 7
- selected physical source folders: 256 unique
- requested/base identity exact: 256/256
- core artifacts valid: 256/256
- staging blueprint ready: True
"""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any

import pandas as pd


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
        "0cad94c76b90e2d09f93917fc304e4ae25c01e5c6ebb9a7e13c58712bf59c886",
    "modules/eli_scraper.py.p1_06x16_pre_patch.bak":
        "2cfc63b91095567579e623d4ab9a7c75528804774fab926d40990da4cc237a36",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",
    "tests_manual/test_p1_06x16c_post_patch_scope_green.py":
        "02326e2c316853c430e1cac0d006f8390308f4c0a3690883d1a8b4a0e6842d08",
    "tests_manual/test_p1_06x14d_targeted_reacquisition_campaign.py":
        "4b492c139776259368225e227768c107ab1f290c30815e3cec252aa8852c52d3",
}

X16C_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_06x16c"
    / "post_patch_scope_green.json"
)

X12_RESULTS = (
    ROOT
    / "tests_manual"
    / "test_p1_06x12"
    / "full_acquisition_results.jsonl"
)

X12_DOCUMENT_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x12"
    / "acquired_documents"
)

X14D_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x14d"
    / "campaign_summary.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x17a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "repair_blueprint_audit.json"
)

REPAIR_CELEX = {
    "32016R0098",
    "32016R0099",
    "32021R0931",
    "32022R1210",
    "32022R1994",
    "32022R2060",
    "32024R0855",
}

EXCLUDED_DECISIONS = {
    "32013D0797",
    "32014D0077",
    "32021D1753",
}

FOLDER_RE = re.compile(
    r"^(?P<sector>[023])"
    r"(?P<year>\d{4})"
    r"(?P<kind>[RLD])"
    r"(?P<number>\d{4})"
    r"(?:-(?P<date>\d{8}))?$",
    re.IGNORECASE,
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def canonical_celex_from_tuple(
    doc_type: str,
    year: int,
    number: int,
) -> str:
    code = {
        "Regulation": "R",
        "Directive": "L",
        "Decision": "D",
    }[str(doc_type).strip()]

    return (
        "3"
        + f"{int(year):04d}"
        + code
        + f"{int(number):04d}"
    )


def canonical_base_from_folder(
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


def core_inventory(
    folder: Path,
) -> dict[str, Any]:
    files = [
        path
        for path in folder.rglob("*")
        if path.is_file()
    ]

    counts = {
        "html": 0,
        "pdf": 0,
        "xml": 0,
        "rdf": 0,
    }

    valid = {
        "html": 0,
        "pdf": 0,
        "xml": 0,
        "rdf": 0,
    }

    for path in files:
        suffix = path.suffix.lower()

        if suffix in {
            ".html",
            ".htm",
            ".xhtml",
        }:
            key = "html"

        elif suffix == ".pdf":
            key = "pdf"

        elif suffix == ".xml":
            key = "xml"

        elif suffix == ".rdf":
            key = "rdf"

        else:
            continue

        counts[key] += 1

        try:
            if path.stat().st_size <= 0:
                continue

            if key == "pdf":
                if path.read_bytes()[:5] == b"%PDF-":
                    valid[key] += 1
            else:
                valid[key] += 1

        except OSError:
            pass

    green = all(
        valid[key] >= 1
        for key in (
            "html",
            "pdf",
            "xml",
            "rdf",
        )
    )

    return {
        "counts": counts,
        "valid_counts": valid,
        "green": green,
        "total_files": len(files),
    }


def record_requested_celex(
    record: dict[str, Any],
) -> str | None:
    for key in (
        "requested_celex",
        "source_celex",
        "celex",
    ):
        value = record.get(key)
        if (
            isinstance(value, str)
            and value.strip()
        ):
            text = value.strip().upper()
            if re.fullmatch(
                r"3\d{4}[RLD]\d{4}",
                text,
            ):
                return text

    doc_type = (
        record.get("type")
        or record.get("doc_type")
        or record.get("document_type")
    )
    year = record.get("year")
    number = record.get("number")

    if (
        doc_type is not None
        and year is not None
        and number is not None
    ):
        try:
            return canonical_celex_from_tuple(
                str(doc_type),
                int(year),
                int(number),
            )
        except Exception:
            return None

    return None


def record_returned_path(
    record: dict[str, Any],
) -> Path | None:
    for key in (
        "returned_path",
        "document_dir",
        "output_path",
        "path",
    ):
        value = record.get(key)

        if (
            isinstance(value, str)
            and value.strip()
        ):
            path = Path(
                value.strip()
            )

            if not path.is_absolute():
                path = ROOT / path

            return path

    return None


def record_success(
    record: dict[str, Any],
) -> bool:
    value = record.get(
        "status"
    )

    if isinstance(
        value,
        str,
    ):
        return (
            value.strip().upper()
            == "SUCCESS"
        )

    success = record.get(
        "success"
    )

    if isinstance(
        success,
        bool,
    ):
        return success

    return False


def load_latest_x12() -> tuple[
    list[dict[str, Any]],
    dict[str, dict[str, Any]],
]:
    records = []

    with X12_RESULTS.open(
        "r",
        encoding="utf-8",
    ) as handle:
        for line_number, line in enumerate(
            handle,
            start=1,
        ):
            text = line.strip()

            if not text:
                continue

            record = json.loads(
                text
            )

            if not isinstance(
                record,
                dict,
            ):
                raise RuntimeError(
                    f"X12 JSONL line {line_number} is not an object."
                )

            requested = (
                record_requested_celex(
                    record
                )
            )

            if requested is None:
                raise RuntimeError(
                    "Cannot derive requested CELEX from X12 JSONL line "
                    f"{line_number}; keys={sorted(record.keys())}"
                )

            normalized = dict(
                record
            )
            normalized[
                "_requested_celex"
            ] = requested
            normalized[
                "_line_number"
            ] = line_number

            records.append(
                normalized
            )

    latest: dict[
        str,
        dict[str, Any],
    ] = {}

    for record in records:
        latest[
            record[
                "_requested_celex"
            ]
        ] = record

    return records, latest


def x16c_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not X16C_EVIDENCE.is_file():
        return False, {
            "reason":
                "missing X16C evidence",
        }

    payload = json.loads(
        X16C_EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    checks = (
        payload.get("checks")
        or {}
    )

    gate = (
        payload.get("phase")
        == "P1-06X16C"
        and payload.get("status")
        == "GREEN"
        and bool(checks)
        and all(
            value is True
            for value in checks.values()
        )
        and payload.get(
            "failures"
        )
        in (
            None,
            [],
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
            "external_network_used"
        )
        is False
        and payload.get(
            "acquisition_invoked"
        )
        is False
    )

    return gate, {
        "phase":
            payload.get("phase"),
        "status":
            payload.get("status"),
        "checks":
            checks,
        "failures":
            payload.get("failures"),
    }


def x14d_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not X14D_SUMMARY.is_file():
        return False, {
            "reason":
                "missing X14D summary",
        }

    payload = json.loads(
        X14D_SUMMARY.read_text(
            encoding="utf-8"
        )
    )

    documents = (
        payload.get("documents")
        or {}
    )

    success_repairs = {
        celex
        for celex, row in documents.items()
        if (
            celex in REPAIR_CELEX
            and isinstance(
                row,
                dict,
            )
            and row.get(
                "status"
            )
            == "SUCCESS"
        )
    }

    gate = (
        payload.get("phase")
        == "P1-06X14D"
        and payload.get(
            "repair_pack_ready"
        )
        is True
        and payload.get(
            "success_count"
        )
        == 7
        and success_repairs
        == REPAIR_CELEX
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "production_corpus_modified"
        )
        is False
        and payload.get(
            "historical_x12_modified"
        )
        is False
    )

    return gate, {
        "phase":
            payload.get("phase"),
        "repair_pack_ready":
            payload.get(
                "repair_pack_ready"
            ),
        "success_repairs":
            sorted(
                success_repairs
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X17A — READ-ONLY REPAIR BLUEPRINT AUDIT "
        "FOR THE 256-DOCUMENT SCOPE"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / GREEN EVIDENCE GATES")
    print("-" * 120)

    hashes_green = True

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

        hashes_green = (
            hashes_green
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

    x16c_ok, x16c_summary = (
        x16c_gate()
    )

    x14d_ok, x14d_summary = (
        x14d_gate()
    )

    print(
        "X16C semantic GREEN gate:",
        "PASS"
        if x16c_ok
        else "FAIL",
    )
    print(
        "  X16C:",
        x16c_summary,
    )

    print(
        "X14D repair-pack gate:",
        "PASS"
        if x14d_ok
        else "FAIL",
    )
    print(
        "  X14D:",
        x14d_summary,
    )

    if not (
        hashes_green
        and x16c_ok
        and x14d_ok
    ):
        print(
            "P1-06X17A: ABORT — frozen GREEN baseline not established."
        )
        return 2

    print()
    print("2. REBUILD CURRENT PRODUCT SCOPE")
    print("-" * 120)

    df_links = pd.read_excel(
        ROOT
        / "data"
        / "RTS_links.xlsx"
    )

    main_df = (
        df_links[
            [
                "Type",
                "Year",
                "Number",
            ]
        ]
        .dropna()
        .drop_duplicates()
        .reset_index(
            drop=True
        )
    )

    related_df = (
        eli_scraper._related_documents(
            df_links
        )
        .dropna()
        .drop_duplicates()
        .reset_index(
            drop=True
        )
    )

    effective_df = (
        pd.concat(
            [
                main_df,
                related_df,
            ],
            ignore_index=True,
        )
        .dropna()
        .drop_duplicates()
        .reset_index(
            drop=True
        )
    )

    desired = {
        canonical_celex_from_tuple(
            str(row["Type"]).strip(),
            int(row["Year"]),
            int(row["Number"]),
        )
        for _, row in (
            effective_df.iterrows()
        )
    }

    type_distribution = dict(
        sorted(
            Counter(
                str(
                    row["Type"]
                ).strip()
                for _, row in (
                    effective_df.iterrows()
                )
            ).items()
        )
    )

    desired_decisions = sorted(
        celex
        for celex in desired
        if celex[
            5
        ].upper()
        == "D"
    )

    scope_green = (
        len(desired)
        == 256
        and type_distribution
        == {
            "Directive": 10,
            "Regulation": 246,
        }
        and desired_decisions
        == []
        and not (
            desired
            & EXCLUDED_DECISIONS
        )
    )

    print(
        "effective CELEX count:",
        len(desired),
    )
    print(
        "type distribution:",
        type_distribution,
    )
    print(
        "Decision CELEX:",
        desired_decisions,
    )
    print(
        "scope exact 256:",
        scope_green,
    )

    if not scope_green:
        print(
            "P1-06X17A: ABORT — product scope no longer matches X16C."
        )
        return 2

    print()
    print("3. LOAD HISTORICAL X12 LATEST RECORDS")
    print("-" * 120)

    all_x12_records, latest_x12 = (
        load_latest_x12()
    )

    print(
        "X12 JSONL records:",
        len(
            all_x12_records
        ),
    )
    print(
        "X12 latest unique requested CELEX:",
        len(
            latest_x12
        ),
    )

    missing_in_x12 = sorted(
        desired
        - set(
            latest_x12
        )
    )

    in_scope_x12 = {
        celex:
            latest_x12[
                celex
            ]
        for celex in desired
        if celex in latest_x12
    }

    failed_latest = sorted(
        celex
        for celex, record in (
            in_scope_x12.items()
        )
        if not record_success(
            record
        )
    )

    print(
        "desired CELEX missing from X12 latest:",
        missing_in_x12,
    )
    print(
        "in-scope X12 latest non-SUCCESS:",
        failed_latest,
    )

    x12_contract_green = (
        len(
            latest_x12
        )
        == 259
        and missing_in_x12
        == []
        and failed_latest
        == []
    )

    print(
        "X12 latest covers all current 256:",
        x12_contract_green,
    )

    if not x12_contract_green:
        print(
            "P1-06X17A: NOT READY — X12 latest-result contract incomplete."
        )
        return 1

    print()
    print("4. BUILD SOURCE SELECTION BLUEPRINT")
    print("-" * 120)

    x14d_payload = json.loads(
        X14D_SUMMARY.read_text(
            encoding="utf-8"
        )
    )

    x14d_documents = (
        x14d_payload[
            "documents"
        ]
    )

    blueprint: dict[
        str,
        dict[str, Any],
    ] = {}

    problems = []

    for celex in sorted(
        desired
    ):
        if celex in REPAIR_CELEX:
            row = (
                x14d_documents.get(
                    celex
                )
                or {}
            )

            raw_path = (
                row.get(
                    "returned_path"
                )
            )

            source_kind = (
                "X14D_REPAIR"
            )

        else:
            row = (
                latest_x12[
                    celex
                ]
            )

            path_obj = (
                record_returned_path(
                    row
                )
            )

            raw_path = (
                str(
                    path_obj
                )
                if path_obj is not None
                else None
            )

            source_kind = (
                "X12_RETAIN"
            )

        if not raw_path:
            problems.append(
                (
                    celex,
                    source_kind,
                    "missing returned path",
                )
            )
            continue

        source_path = Path(
            raw_path
        )

        if not source_path.is_absolute():
            source_path = (
                ROOT
                / source_path
            )

        exists = (
            source_path.is_dir()
        )

        folder_name = (
            source_path.name
        )

        base_celex = (
            canonical_base_from_folder(
                folder_name
            )
        )

        identity_green = (
            base_celex
            == celex
        )

        inventory = (
            core_inventory(
                source_path
            )
            if exists
            else {
                "counts": {},
                "valid_counts": {},
                "green": False,
                "total_files": 0,
            }
        )

        row_blueprint = {
            "requested_celex":
                celex,
            "source_kind":
                source_kind,
            "source_path":
                str(
                    source_path
                ),
            "folder_name":
                folder_name,
            "base_celex":
                base_celex,
            "folder_exists":
                exists,
            "identity_green":
                identity_green,
            "artifact_inventory":
                inventory,
        }

        blueprint[
            celex
        ] = (
            row_blueprint
        )

        if not exists:
            problems.append(
                (
                    celex,
                    source_kind,
                    "source folder missing",
                )
            )

        elif not identity_green:
            problems.append(
                (
                    celex,
                    source_kind,
                    (
                        "folder identity mismatch "
                        f"{base_celex}"
                    ),
                )
            )

        elif not inventory[
            "green"
        ]:
            problems.append(
                (
                    celex,
                    source_kind,
                    "core artifacts invalid",
                )
            )

    source_counts = dict(
        sorted(
            Counter(
                row[
                    "source_kind"
                ]
                for row in (
                    blueprint.values()
                )
            ).items()
        )
    )

    source_paths = [
        row[
            "source_path"
        ]
        for row in (
            blueprint.values()
        )
    ]

    folder_names = [
        row[
            "folder_name"
        ]
        for row in (
            blueprint.values()
        )
    ]

    base_celexes = [
        row[
            "base_celex"
        ]
        for row in (
            blueprint.values()
        )
    ]

    unique_paths = len(
        set(
            source_paths
        )
    )

    unique_folder_names = len(
        set(
            folder_names
        )
    )

    unique_base_celex = len(
        set(
            base_celexes
        )
    )

    all_identity_green = (
        len(
            blueprint
        )
        == 256
        and all(
            row[
                "identity_green"
            ]
            for row in (
                blueprint.values()
            )
        )
    )

    all_artifacts_green = (
        len(
            blueprint
        )
        == 256
        and all(
            row[
                "artifact_inventory"
            ][
                "green"
            ]
            for row in (
                blueprint.values()
            )
        )
    )

    expected_source_mix = (
        source_counts
        == {
            "X12_RETAIN": 249,
            "X14D_REPAIR": 7,
        }
    )

    unique_physical_sources = (
        unique_paths
        == 256
        and unique_folder_names
        == 256
        and unique_base_celex
        == 256
    )

    print(
        "blueprint entries:",
        len(
            blueprint
        ),
    )
    print(
        "source mix:",
        source_counts,
    )
    print(
        "unique source paths:",
        unique_paths,
    )
    print(
        "unique source folder names:",
        unique_folder_names,
    )
    print(
        "unique base CELEX:",
        unique_base_celex,
    )
    print(
        "all requested/base identities exact:",
        all_identity_green,
    )
    print(
        "all core artifacts valid:",
        all_artifacts_green,
    )
    print(
        "problems:",
        problems,
    )

    print()
    print("5. REPAIR / EXCLUSION ACCOUNTING")
    print("-" * 120)

    repair_present = (
        set(
            celex
            for celex, row in (
                blueprint.items()
            )
            if row[
                "source_kind"
            ]
            == "X14D_REPAIR"
        )
        == REPAIR_CELEX
    )

    excluded_absent = (
        not (
            set(
                blueprint
            )
            & EXCLUDED_DECISIONS
        )
    )

    print(
        "exact 7 repair CELEX sourced from X14D:",
        repair_present,
    )
    print(
        "excluded Decision CELEX absent:",
        excluded_absent,
    )
    print(
        "excluded Decisions:",
        sorted(
            EXCLUDED_DECISIONS
        ),
    )

    staging_blueprint_ready = (
        hashes_green
        and x16c_ok
        and x14d_ok
        and scope_green
        and x12_contract_green
        and expected_source_mix
        and repair_present
        and excluded_absent
        and unique_physical_sources
        and all_identity_green
        and all_artifacts_green
        and problems
        == []
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    checks = {
        "hashes_green":
            hashes_green,
        "x16c_green":
            x16c_ok,
        "x14d_repair_pack_green":
            x14d_ok,
        "current_scope_256_exact":
            scope_green,
        "x12_latest_covers_256":
            x12_contract_green,
        "source_mix_249_x12_plus_7_x14d":
            expected_source_mix,
        "exact_7_repairs_used":
            repair_present,
        "excluded_3_decisions_absent":
            excluded_absent,
        "256_unique_physical_sources":
            unique_physical_sources,
        "256_identity_exact":
            all_identity_green,
        "256_core_artifacts_green":
            all_artifacts_green,
        "staging_blueprint_ready":
            staging_blueprint_ready,
    }

    failures = [
        name
        for name, passed in (
            checks.items()
        )
        if not passed
    ]

    for name, passed in (
        checks.items()
    ):
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            "P1-06X17A",
        "status":
            (
                "GREEN"
                if staging_blueprint_ready
                else "NOT_READY"
            ),
        "checks":
            checks,
        "failures":
            failures,
        "scope": {
            "count":
                len(
                    desired
                ),
            "type_distribution":
                type_distribution,
        },
        "source_mix":
            source_counts,
        "repairs":
            sorted(
                REPAIR_CELEX
            ),
        "excluded_decisions":
            sorted(
                EXCLUDED_DECISIONS
            ),
        "blueprint":
            blueprint,
        "problems":
            problems,
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "historical_x12_modified":
            False,
        "x14d_modified":
            False,
        "staging_created":
            False,
        "external_network_used":
            False,
        "acquisition_invoked":
            False,
    }

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(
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
    print(
        "X14D modified:",
        False,
    )
    print(
        "Staging created:",
        False,
    )
    print(
        "External network used:",
        False,
    )
    print(
        "Acquisition invoked:",
        False,
    )

    if staging_blueprint_ready:
        print(
            "P1-06X17A: GREEN / STAGING BLUEPRINT READY — "
            "the current 256-document EKB_rpc scope can be assembled from "
            "249 retained X12 acquisitions plus the 7 X14D repairs, with "
            "256 unique exact identities and valid core artifacts."
        )
        return 0

    print(
        "P1-06X17A: NOT READY — do not build staging until failures above "
        "are diagnosed."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
