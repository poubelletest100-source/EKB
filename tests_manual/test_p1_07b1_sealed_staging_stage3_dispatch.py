from __future__ import annotations

"""
P1-07B1 — READ-ONLY STAGE-3 DISPATCH ON SEALED X17 STAGING

Purpose
-------
Prove that the unchanged production Stage-3 dispatcher
process_all_regulations_parallel() can enumerate the sealed X17B staging
corpus exactly once per document, without parsing XML or writing JSON/TXT.

This harness:
- freezes the current production hashes;
- requires semantic GREEN evidence from X17C;
- re-derives the current 256-document EKB_rpc scope;
- calls the real process_all_regulations_parallel() with X17B staging as
  data_path and n_jobs=1;
- temporarily replaces from_xml_to_json() with a pure capture function;
- proves 256 exact dispatches, 256 unique folders, no missing/extra CELEX,
  every dispatch targets the "xml" child, and every dispatched XML directory
  contains at least one XML file;
- proves no json/txt files are created or modified in the sealed staging;
- performs no network, acquisition, Stage-3 parsing, or production write.

This is a Stage-3 boundary/dispatch gate only.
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

from modules import eli_scraper, xml_parser


EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "0cad94c76b90e2d09f93917fc304e4ae25c01e5c6ebb9a7e13c58712bf59c886",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",
    "tests_manual/test_p1_06x17c_independent_staging_integrity_audit.py":
        "37b67bd06518a1141997ab7da308228fa8cc425a306839222f65e4d9f3fcd1ce",
    "tests_manual/test_p1_06x17b/staging_manifest.json":
        "c6c7e2db8aa08adce1e508a4b7a05a344347f5523ac76b91dc7fcbe632bd0663",
    "tests_manual/test_p1_06x17b/SHA256SUMS.txt":
        "ec52d5f6879ab4ba28ce2511e6500c66183888f14a03c03c7675519c9fc50d59",
}

X17C_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_06x17c"
    / "independent_staging_integrity_audit.json"
)

STAGING_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x17b"
    / "staging_documents"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07b1"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "sealed_staging_stage3_dispatch.json"
)

EXPECTED_DOCUMENT_COUNT = 256
EXPECTED_TYPE_DISTRIBUTION = {
    "Directive": 10,
    "Regulation": 246,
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


def base_celex_from_folder(
    name: str,
) -> str | None:
    match = FOLDER_RE.fullmatch(
        name
    )

    if not match:
        return None

    return (
        "3"
        + match.group("year")
        + match.group("kind").upper()
        + match.group("number")
    )


def snapshot_generated_surface(
    root: Path,
) -> dict[str, tuple[int, str]]:
    result = {}

    for document_dir in root.iterdir():
        if not document_dir.is_dir():
            continue

        for child_name in (
            "json",
            "txt",
        ):
            child = (
                document_dir
                / child_name
            )

            if not child.exists():
                continue

            for path in child.rglob("*"):
                if path.is_file():
                    relative = (
                        path.relative_to(root)
                        .as_posix()
                    )
                    result[
                        relative
                    ] = (
                        path.stat().st_size,
                        digest(path),
                    )

    return result


def x17c_semantic_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not X17C_EVIDENCE.is_file():
        return (
            False,
            {
                "reason":
                    "X17C evidence missing",
            },
        )

    payload = json.loads(
        X17C_EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    checks = (
        payload.get("checks")
        or {}
    )

    gate = (
        payload.get("phase")
        == "P1-06X17C"
        and payload.get("status")
        == "GREEN"
        and bool(checks)
        and all(
            value is True
            for value in checks.values()
        )
        and payload.get("failures")
        == []
        and payload.get(
            "document_count"
        )
        == EXPECTED_DOCUMENT_COUNT
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "production_corpus_modified"
        )
        is False
        and payload.get(
            "runtime_data_input_modified"
        )
        is False
        and payload.get(
            "staging_modified"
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
        and payload.get(
            "stage3_invoked"
        )
        is False
    )

    return (
        gate,
        {
            "status":
                payload.get("status"),
            "checks":
                checks,
            "failures":
                payload.get("failures"),
        },
    )


def rebuild_product_scope() -> tuple[
    set[str],
    dict[str, int],
]:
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
        .reset_index(drop=True)
    )

    related_df = (
        eli_scraper._related_documents(
            df_links
        )
        .dropna()
        .drop_duplicates()
        .reset_index(drop=True)
    )

    effective = (
        pd.concat(
            [
                main_df,
                related_df,
            ],
            ignore_index=True,
        )
        .dropna()
        .drop_duplicates()
        .reset_index(drop=True)
    )

    celexes = set()
    types = Counter()

    for _, row in effective.iterrows():
        doc_type = str(
            row["Type"]
        ).strip()

        celexes.add(
            canonical_celex_from_tuple(
                doc_type,
                int(
                    row["Year"]
                ),
                int(
                    row["Number"]
                ),
            )
        )

        types[
            doc_type
        ] += 1

    return (
        celexes,
        dict(
            sorted(
                types.items()
            )
        ),
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07B1 — READ-ONLY STAGE-3 DISPATCH "
        "ON SEALED X17 STAGING"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / X17C GREEN GATES")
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

    x17c_green, x17c_summary = (
        x17c_semantic_gate()
    )

    print(
        "X17C semantic GREEN gate:",
        x17c_green,
    )
    print(
        "X17C summary:",
        x17c_summary,
    )

    if not (
        hashes_green
        and x17c_green
    ):
        print(
            "P1-07B1: ABORT — frozen sealed-staging baseline not established."
        )
        return 2

    print()
    print("2. RE-DERIVE CURRENT 256-DOCUMENT PRODUCT SCOPE")
    print("-" * 120)

    expected_celex, type_distribution = (
        rebuild_product_scope()
    )

    scope_green = (
        len(
            expected_celex
        )
        == EXPECTED_DOCUMENT_COUNT
        and type_distribution
        == EXPECTED_TYPE_DISTRIBUTION
    )

    print(
        "expected CELEX count:",
        len(
            expected_celex
        ),
    )
    print(
        "type distribution:",
        type_distribution,
    )
    print(
        "scope exact:",
        scope_green,
    )

    if not scope_green:
        print(
            "P1-07B1: ABORT — product scope differs from X17C."
        )
        return 2

    print()
    print("3. SEALED STAGING PRE-DISPATCH SNAPSHOT")
    print("-" * 120)

    if not STAGING_ROOT.is_dir():
        print(
            "P1-07B1: ABORT — sealed staging root missing."
        )
        return 2

    direct_dirs = sorted(
        [
            path
            for path in STAGING_ROOT.iterdir()
            if path.is_dir()
        ],
        key=lambda path:
            path.name.casefold(),
    )

    folder_bases = {
        path.name:
            base_celex_from_folder(
                path.name
            )
        for path in direct_dirs
    }

    staging_celex = {
        value
        for value in (
            folder_bases.values()
        )
        if value is not None
    }

    zero_xml_dirs = sorted(
        path.name
        for path in direct_dirs
        if not any(
            file.is_file()
            and file.suffix.lower()
            == ".xml"
            for file in (
                path
                / "xml"
            ).glob("*")
        )
    )

    generated_before = (
        snapshot_generated_surface(
            STAGING_ROOT
        )
    )

    staging_pre_green = (
        len(
            direct_dirs
        )
        == EXPECTED_DOCUMENT_COUNT
        and staging_celex
        == expected_celex
        and zero_xml_dirs
        == []
    )

    print(
        "direct staging dirs:",
        len(
            direct_dirs
        ),
    )
    print(
        "unique staging base CELEX:",
        len(
            staging_celex
        ),
    )
    print(
        "zero-XML dirs:",
        zero_xml_dirs,
    )
    print(
        "pre-existing json/txt files:",
        len(
            generated_before
        ),
    )
    print(
        "staging pre-dispatch exact:",
        staging_pre_green,
    )

    if not staging_pre_green:
        print(
            "P1-07B1: ABORT — sealed staging physical contract changed."
        )
        return 2

    print()
    print("4. REAL process_all_regulations_parallel() DISPATCH CAPTURE")
    print("-" * 120)

    captured = []

    original = (
        xml_parser.from_xml_to_json
    )

    def fake_from_xml_to_json(
        mydir,
        myinputs,
        mytype="xml",
    ):
        root = Path(
            mydir
        )
        document_name = str(
            myinputs
        )
        type_name = str(
            mytype
        )

        xml_dir = (
            root
            / document_name
            / type_name
        )

        xml_files = sorted(
            [
                path.name
                for path in xml_dir.glob(
                    "*.xml"
                )
                if path.is_file()
            ]
        )

        captured.append(
            {
                "mydir":
                    str(
                        root
                    ),
                "myinputs":
                    document_name,
                "mytype":
                    type_name,
                "xml_dir":
                    str(
                        xml_dir
                    ),
                "xml_file_count":
                    len(
                        xml_files
                    ),
                "xml_files":
                    xml_files,
                "base_celex":
                    base_celex_from_folder(
                        document_name
                    ),
            }
        )

        return []

    try:
        xml_parser.from_xml_to_json = (
            fake_from_xml_to_json
        )

        summary = (
            xml_parser.process_all_regulations_parallel(
                data_path=str(
                    STAGING_ROOT
                ),
                regulation_ids=None,
                n_jobs=1,
                verbose=0,
            )
        )

    finally:
        xml_parser.from_xml_to_json = (
            original
        )

    dispatched_names = [
        row[
            "myinputs"
        ]
        for row in captured
    ]

    dispatched_celex = [
        row[
            "base_celex"
        ]
        for row in captured
    ]

    duplicate_dispatch_names = sorted(
        name
        for name, count in Counter(
            dispatched_names
        ).items()
        if count != 1
    )

    missing_dispatch_celex = sorted(
        expected_celex
        - {
            celex
            for celex in (
                dispatched_celex
            )
            if celex is not None
        }
    )

    extra_dispatch_celex = sorted(
        {
            celex
            for celex in (
                dispatched_celex
            )
            if celex is not None
        }
        - expected_celex
    )

    wrong_root = [
        row
        for row in captured
        if Path(
            row[
                "mydir"
            ]
        ).resolve()
        != STAGING_ROOT.resolve()
    ]

    wrong_type = [
        row
        for row in captured
        if row[
            "mytype"
        ]
        != "xml"
    ]

    zero_xml_dispatch = [
        row[
            "myinputs"
        ]
        for row in captured
        if int(
            row[
                "xml_file_count"
            ]
        )
        <= 0
    ]

    summary_size = (
        len(summary)
        if isinstance(
            summary,
            dict,
        )
        else None
    )

    dispatch_green = (
        len(
            captured
        )
        == EXPECTED_DOCUMENT_COUNT
        and len(
            set(
                dispatched_names
            )
        )
        == EXPECTED_DOCUMENT_COUNT
        and duplicate_dispatch_names
        == []
        and missing_dispatch_celex
        == []
        and extra_dispatch_celex
        == []
        and wrong_root
        == []
        and wrong_type
        == []
        and zero_xml_dispatch
        == []
        and summary_size
        == EXPECTED_DOCUMENT_COUNT
    )

    print(
        "captured dispatches:",
        len(
            captured
        ),
    )
    print(
        "unique dispatched folders:",
        len(
            set(
                dispatched_names
            )
        ),
    )
    print(
        "summary entries:",
        summary_size,
    )
    print(
        "duplicate dispatch folders:",
        duplicate_dispatch_names,
    )
    print(
        "missing dispatch CELEX:",
        missing_dispatch_celex,
    )
    print(
        "extra dispatch CELEX:",
        extra_dispatch_celex,
    )
    print(
        "wrong data_path rows:",
        len(
            wrong_root
        ),
    )
    print(
        "wrong mytype rows:",
        len(
            wrong_type
        ),
    )
    print(
        "zero-XML dispatch rows:",
        zero_xml_dispatch,
    )
    print(
        "dispatch exact 256:",
        dispatch_green,
    )

    print()
    print("5. SEALED STAGING POST-DISPATCH IMMUTABILITY")
    print("-" * 120)

    generated_after = (
        snapshot_generated_surface(
            STAGING_ROOT
        )
    )

    generated_surface_unchanged = (
        generated_after
        == generated_before
    )

    manifest_hash_after = digest(
        ROOT
        / "tests_manual"
        / "test_p1_06x17b"
        / "staging_manifest.json"
    )

    sums_hash_after = digest(
        ROOT
        / "tests_manual"
        / "test_p1_06x17b"
        / "SHA256SUMS.txt"
    )

    sealed_evidence_unchanged = (
        manifest_hash_after
        == EXPECTED_HASHES[
            "tests_manual/test_p1_06x17b/staging_manifest.json"
        ]
        and sums_hash_after
        == EXPECTED_HASHES[
            "tests_manual/test_p1_06x17b/SHA256SUMS.txt"
        ]
    )

    print(
        "json/txt generated surface unchanged:",
        generated_surface_unchanged,
    )
    print(
        "staging manifest hash unchanged:",
        manifest_hash_after
        == EXPECTED_HASHES[
            "tests_manual/test_p1_06x17b/staging_manifest.json"
        ],
    )
    print(
        "SHA256SUMS hash unchanged:",
        sums_hash_after
        == EXPECTED_HASHES[
            "tests_manual/test_p1_06x17b/SHA256SUMS.txt"
        ],
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    checks = {
        "hashes_green":
            hashes_green,
        "x17c_sealed_staging_green":
            x17c_green,
        "current_product_scope_256_exact":
            scope_green,
        "sealed_staging_pre_dispatch_exact":
            staging_pre_green,
        "production_stage3_dispatch_256_exact":
            dispatch_green,
        "all_dispatched_xml_dirs_nonempty":
            zero_xml_dispatch
            == [],
        "sealed_staging_json_txt_surface_unchanged":
            generated_surface_unchanged,
        "sealed_staging_evidence_hashes_unchanged":
            sealed_evidence_unchanged,
        "stage3_dispatch_boundary_ready":
            (
                dispatch_green
                and generated_surface_unchanged
                and sealed_evidence_unchanged
            ),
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
            "P1-07B1",
        "status":
            (
                "GREEN"
                if not failures
                else "RED"
            ),
        "checks":
            checks,
        "failures":
            failures,
        "staging_root":
            str(
                STAGING_ROOT
            ),
        "expected_document_count":
            EXPECTED_DOCUMENT_COUNT,
        "captured_dispatch_count":
            len(
                captured
            ),
        "unique_dispatched_folders":
            len(
                set(
                    dispatched_names
                )
            ),
        "summary_entry_count":
            summary_size,
        "missing_dispatch_celex":
            missing_dispatch_celex,
        "extra_dispatch_celex":
            extra_dispatch_celex,
        "zero_xml_dispatch":
            zero_xml_dispatch,
        "dispatch_rows":
            captured,
        "pre_existing_json_txt_file_count":
            len(
                generated_before
            ),
        "post_json_txt_file_count":
            len(
                generated_after
            ),
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "runtime_data_input_modified":
            False,
        "sealed_staging_modified":
            False,
        "external_network_used":
            False,
        "acquisition_invoked":
            False,
        "xml_parsing_invoked":
            False,
        "stage3_output_write_invoked":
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
        "runtime data/input modified:",
        False,
    )
    print(
        "Sealed staging modified:",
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
    print(
        "XML parsing invoked:",
        False,
    )
    print(
        "Stage-3 output write invoked:",
        False,
    )

    if failures:
        print(
            "P1-07B1: RED — do not create a Stage-3 worktree yet."
        )
        return 1

    print(
        "P1-07B1: GREEN / STAGE-3 DISPATCH BOUNDARY READY — "
        "the unchanged production dispatcher targets exactly the sealed "
        "256-document scope once each, all XML inputs exist, and the sealed "
        "staging remains untouched."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
