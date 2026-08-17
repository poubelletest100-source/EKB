from __future__ import annotations

"""
P1-06X17C — INDEPENDENT FINAL STAGING INTEGRITY / STAGE-3 READINESS AUDIT

Purpose
-------
Independently audit the final X17B repaired staging corpus without copying,
downloading, promoting, or invoking Stage 3.

The audit re-derives the current EKB_rpc acquisition scope from the real
RTS_links.xlsx + patched eli_scraper, then validates the physical staging tree,
its provenance manifest, its SHA256SUMS file, CELEX identity coverage and core
artifact availability.

Expected final staging contract
-------------------------------
- 256 direct document directories
- 246 Regulations + 10 Directives + 0 Decisions
- exact requested CELEX coverage: 256/256
- unique base CELEX identity: 256/256
- exact provenance mix: 249 X12_RETAIN + 7 X14D_REPAIR
- exact repair CELEX set:
    32016R0098
    32016R0099
    32021R0931
    32022R1210
    32022R1994
    32022R2060
    32024R0855
- excluded Decisions absent:
    32013D0797
    32014D0077
    32021D1753
- every document has >=1 valid HTML, PDF, XML and RDF
- zero document directories with no XML
- staging_manifest.json matches the physical tree exactly
- SHA256SUMS.txt matches the physical tree exactly
- no residual staging_documents.tmp
- no network
- no acquisition
- no Stage 3 execution
- no production writes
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
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",
    "tests_manual/test_p1_06x16c_post_patch_scope_green.py":
        "02326e2c316853c430e1cac0d006f8390308f4c0a3690883d1a8b4a0e6842d08",
    "tests_manual/test_p1_06x17a_repair_blueprint_audit.py":
        "74cfe766fcd523b3b0530975db2cc6fcac5abc04be8fe7aeedbdafa297a0af2d",
    "tests_manual/test_p1_06x17b_build_repaired_staging.py":
        "66fb831892dc849de2a643edf631e0d3d2eeea03025bb82c1a04f0a643728bee",
    "tests_manual/test_p1_06x17b_build_repaired_staging_v2.py":
        "70f491743a09f60cba7f86d0612f691a8ed1e5080259de70171cc749d71cd8e5",
    "tests_manual/test_p1_06x17b/staging_manifest.json":
        "c6c7e2db8aa08adce1e508a4b7a05a344347f5523ac76b91dc7fcbe632bd0663",
    "tests_manual/test_p1_06x17b/SHA256SUMS.txt":
        "ec52d5f6879ab4ba28ce2511e6500c66183888f14a03c03c7675519c9fc50d59",
}

CAMPAIGN_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x17b"
)

STAGING_ROOT = (
    CAMPAIGN_ROOT
    / "staging_documents"
)

TEMP_ROOT = (
    CAMPAIGN_ROOT
    / "staging_documents.tmp"
)

MANIFEST_JSON = (
    CAMPAIGN_ROOT
    / "staging_manifest.json"
)

SHA256SUMS = (
    CAMPAIGN_ROOT
    / "SHA256SUMS.txt"
)

BUILD_EVIDENCE = (
    CAMPAIGN_ROOT
    / "build_evidence.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06x17c"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "independent_staging_integrity_audit.json"
)

EXPECTED_DOCUMENT_COUNT = 256
EXPECTED_TOTAL_FILES = 2490

EXPECTED_TYPE_DISTRIBUTION = {
    "Directive": 10,
    "Regulation": 246,
}

EXPECTED_SOURCE_MIX = {
    "X12_RETAIN": 249,
    "X14D_REPAIR": 7,
}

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
    match = FOLDER_RE.fullmatch(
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
    return sorted(
        [
            path
            for path in root.rglob("*")
            if path.is_file()
        ],
        key=lambda path:
            path.relative_to(root)
            .as_posix()
            .casefold(),
    )


def physical_manifest(
    root: Path,
) -> dict[str, dict[str, Any]]:
    result = {}

    for path in all_files(
        root
    ):
        relative = (
            path.relative_to(root)
            .as_posix()
        )

        result[
            relative
        ] = {
            "size":
                path.stat().st_size,
            "sha256":
                digest(path),
        }

    return result


def artifact_inventory(
    document_dir: Path,
) -> dict[str, Any]:
    counts = {
        "html": 0,
        "pdf": 0,
        "xml": 0,
        "rdf": 0,
    }

    valid_counts = {
        "html": 0,
        "pdf": 0,
        "xml": 0,
        "rdf": 0,
    }

    files = [
        path
        for path in document_dir.rglob("*")
        if path.is_file()
    ]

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
            size = path.stat().st_size

            if size <= 0:
                continue

            if key == "pdf":
                if path.read_bytes()[:5] == b"%PDF-":
                    valid_counts[
                        key
                    ] += 1
            else:
                valid_counts[
                    key
                ] += 1

        except OSError:
            continue

    core_green = all(
        valid_counts[
            key
        ] >= 1
        for key in (
            "html",
            "pdf",
            "xml",
            "rdf",
        )
    )

    return {
        "file_count":
            len(files),
        "counts":
            counts,
        "valid_counts":
            valid_counts,
        "core_green":
            core_green,
    }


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
        .reset_index(
            drop=True
        )
    )

    celex_set = set()
    types = Counter()

    for _, row in effective.iterrows():
        doc_type = str(
            row["Type"]
        ).strip()

        celex = (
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

        celex_set.add(
            celex
        )
        types[
            doc_type
        ] += 1

    return (
        celex_set,
        dict(
            sorted(
                types.items()
            )
        ),
    )


def load_staging_manifest() -> dict[str, Any]:
    payload = json.loads(
        MANIFEST_JSON.read_text(
            encoding="utf-8"
        )
    )

    if not isinstance(
        payload,
        dict,
    ):
        raise RuntimeError(
            "staging_manifest.json is not an object."
        )

    return payload


def manifest_file_map(
    payload: dict[str, Any],
) -> tuple[
    dict[str, dict[str, Any]],
    dict[str, dict[str, Any]],
]:
    documents = (
        payload.get("documents")
        or []
    )

    by_requested = {}
    files = {}

    for document in documents:
        requested = str(
            document[
                "requested_celex"
            ]
        ).upper()

        if requested in by_requested:
            raise RuntimeError(
                f"Duplicate requested CELEX in manifest: {requested}"
            )

        by_requested[
            requested
        ] = document

        folder = str(
            document[
                "staging_folder"
            ]
        )

        for row in (
            document.get(
                "files"
            )
            or []
        ):
            relative = (
                Path(folder)
                / str(
                    row[
                        "relative_path"
                    ]
                )
            ).as_posix()

            if relative in files:
                raise RuntimeError(
                    f"Duplicate manifest file path: {relative}"
                )

            files[
                relative
            ] = {
                "size":
                    int(
                        row[
                            "size"
                        ]
                    ),
                "sha256":
                    str(
                        row[
                            "sha256"
                        ]
                    ).lower(),
                "requested_celex":
                    requested,
                "source_kind":
                    str(
                        document[
                            "source_kind"
                        ]
                    ),
            }

    return (
        by_requested,
        files,
    )


def parse_sha256sums() -> dict[str, str]:
    result = {}

    for line_number, line in enumerate(
        SHA256SUMS.read_text(
            encoding="utf-8"
        ).splitlines(),
        start=1,
    ):
        if not line.strip():
            continue

        if "  " not in line:
            raise RuntimeError(
                f"Invalid SHA256SUMS line {line_number}: {line!r}"
            )

        hash_value, relative = (
            line.split(
                "  ",
                1,
            )
        )

        hash_value = (
            hash_value.strip()
            .lower()
        )
        relative = (
            relative.strip()
            .replace(
                "\\",
                "/",
            )
        )

        if not re.fullmatch(
            r"[0-9a-f]{64}",
            hash_value,
        ):
            raise RuntimeError(
                f"Invalid SHA256 on line {line_number}"
            )

        if relative in result:
            raise RuntimeError(
                f"Duplicate SHA256SUMS path: {relative}"
            )

        result[
            relative
        ] = hash_value

    return result


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X17C — INDEPENDENT FINAL STAGING "
        "INTEGRITY / STAGE-3 READINESS AUDIT"
    )
    print("=" * 120)

    print()
    print("1. FROZEN PRODUCTION / EVIDENCE HASH GATES")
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

    if not hashes_green:
        print(
            "P1-06X17C: ABORT — frozen baseline/evidence changed."
        )
        return 2

    print()
    print("2. X17B BUILD EVIDENCE / TRANSACTION STATE")
    print("-" * 120)

    if not BUILD_EVIDENCE.is_file():
        print(
            "P1-06X17C: ABORT — build_evidence.json missing."
        )
        return 2

    build = json.loads(
        BUILD_EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    build_gate = (
        build.get(
            "phase"
        )
        == "P1-06X17B"
        and build.get(
            "status"
        )
        == "GREEN"
        and build.get(
            "document_count"
        )
        == EXPECTED_DOCUMENT_COUNT
        and build.get(
            "source_mix"
        )
        == EXPECTED_SOURCE_MIX
        and build.get(
            "total_files"
        )
        == EXPECTED_TOTAL_FILES
        and build.get(
            "all_source_trees_exact"
        )
        is True
        and build.get(
            "manifest_sha256"
        )
        == EXPECTED_HASHES[
            "tests_manual/test_p1_06x17b/staging_manifest.json"
        ]
        and build.get(
            "sha256sums_sha256"
        )
        == EXPECTED_HASHES[
            "tests_manual/test_p1_06x17b/SHA256SUMS.txt"
        ]
        and build.get(
            "production_code_modified"
        )
        is False
        and build.get(
            "production_corpus_modified"
        )
        is False
        and build.get(
            "historical_x12_modified"
        )
        is False
        and build.get(
            "x14d_modified"
        )
        is False
        and build.get(
            "runtime_data_input_modified"
        )
        is False
        and build.get(
            "external_network_used"
        )
        is False
        and build.get(
            "acquisition_invoked"
        )
        is False
        and build.get(
            "stage3_invoked"
        )
        is False
    )

    temp_absent = (
        not TEMP_ROOT.exists()
    )

    staging_exists = (
        STAGING_ROOT.is_dir()
    )

    print(
        "X17B build evidence semantic gate:",
        build_gate,
    )
    print(
        "final staging exists:",
        staging_exists,
    )
    print(
        "temporary staging absent:",
        temp_absent,
    )

    if not (
        build_gate
        and staging_exists
        and temp_absent
    ):
        print(
            "P1-06X17C: ABORT — X17B final transaction state not clean."
        )
        return 2

    print()
    print("3. RE-DERIVE CURRENT EKB_rpc PRODUCT SCOPE")
    print("-" * 120)

    expected_celex, type_distribution = (
        rebuild_product_scope()
    )

    product_scope_green = (
        len(
            expected_celex
        )
        == EXPECTED_DOCUMENT_COUNT
        and type_distribution
        == EXPECTED_TYPE_DISTRIBUTION
        and not (
            expected_celex
            & EXCLUDED_DECISIONS
        )
    )

    print(
        "effective CELEX:",
        len(
            expected_celex
        ),
    )
    print(
        "type distribution:",
        type_distribution,
    )
    print(
        "Decision overlap:",
        sorted(
            expected_celex
            & EXCLUDED_DECISIONS
        ),
    )
    print(
        "product scope exact:",
        product_scope_green,
    )

    if not product_scope_green:
        print(
            "P1-06X17C: ABORT — current product scope no longer matches X16."
        )
        return 2

    print()
    print("4. PHYSICAL STAGING DIRECTORY / IDENTITY AUDIT")
    print("-" * 120)

    direct_dirs = sorted(
        [
            path
            for path in STAGING_ROOT.iterdir()
            if path.is_dir()
        ],
        key=lambda path:
            path.name.casefold(),
    )

    direct_files = sorted(
        [
            path.name
            for path in STAGING_ROOT.iterdir()
            if path.is_file()
        ],
        key=str.casefold,
    )

    folder_to_base = {
        path.name:
            canonical_base_from_folder(
                path.name
            )
        for path in direct_dirs
    }

    unparsable_folders = sorted(
        name
        for name, base in (
            folder_to_base.items()
        )
        if base is None
    )

    bases = [
        base
        for base in (
            folder_to_base.values()
        )
        if base is not None
    ]

    staged_celex = set(
        bases
    )

    duplicate_base_count = (
        len(bases)
        - len(staged_celex)
    )

    missing_celex = sorted(
        expected_celex
        - staged_celex
    )

    extra_celex = sorted(
        staged_celex
        - expected_celex
    )

    decisions_in_staging = sorted(
        staged_celex
        & EXCLUDED_DECISIONS
    )

    identity_green = (
        len(direct_dirs)
        == EXPECTED_DOCUMENT_COUNT
        and direct_files
        == []
        and unparsable_folders
        == []
        and duplicate_base_count
        == 0
        and missing_celex
        == []
        and extra_celex
        == []
        and decisions_in_staging
        == []
    )

    print(
        "direct document directories:",
        len(
            direct_dirs
        ),
    )
    print(
        "unexpected direct files:",
        direct_files,
    )
    print(
        "unparsable folder names:",
        unparsable_folders,
    )
    print(
        "unique base CELEX:",
        len(
            staged_celex
        ),
    )
    print(
        "duplicate base CELEX count:",
        duplicate_base_count,
    )
    print(
        "missing requested CELEX:",
        missing_celex,
    )
    print(
        "extra CELEX:",
        extra_celex,
    )
    print(
        "excluded Decisions present:",
        decisions_in_staging,
    )
    print(
        "physical identity coverage exact:",
        identity_green,
    )

    print()
    print("5. INDEPENDENT CORE ARTIFACT / XML READINESS AUDIT")
    print("-" * 120)

    inventories = {}
    zero_xml = []
    core_failures = []

    aggregate_counts = Counter()
    aggregate_valid = Counter()

    for directory in direct_dirs:
        base = folder_to_base[
            directory.name
        ]

        inventory = (
            artifact_inventory(
                directory
            )
        )

        inventories[
            base
        ] = {
            "folder":
                directory.name,
            **inventory,
        }

        for key, value in (
            inventory[
                "counts"
            ].items()
        ):
            aggregate_counts[
                key
            ] += int(
                value
            )

        for key, value in (
            inventory[
                "valid_counts"
            ].items()
        ):
            aggregate_valid[
                key
            ] += int(
                value
            )

        if inventory[
            "counts"
        ][
            "xml"
        ] == 0:
            zero_xml.append(
                base
            )

        if not inventory[
            "core_green"
        ]:
            core_failures.append(
                base
            )

    zero_xml = sorted(
        zero_xml
    )
    core_failures = sorted(
        core_failures
    )

    artifact_green = (
        zero_xml
        == []
        and core_failures
        == []
        and len(
            inventories
        )
        == EXPECTED_DOCUMENT_COUNT
    )

    print(
        "documents audited:",
        len(
            inventories
        ),
    )
    print(
        "aggregate artifact counts:",
        dict(
            sorted(
                aggregate_counts.items()
            )
        ),
    )
    print(
        "aggregate valid counts:",
        dict(
            sorted(
                aggregate_valid.items()
            )
        ),
    )
    print(
        "zero-XML documents:",
        zero_xml,
    )
    print(
        "core artifact failures:",
        core_failures,
    )
    print(
        "all 256 Stage-3 source documents XML/core ready:",
        artifact_green,
    )

    print()
    print("6. MANIFEST vs PHYSICAL TREE")
    print("-" * 120)

    staging_manifest = (
        load_staging_manifest()
    )

    manifest_docs, manifest_files = (
        manifest_file_map(
            staging_manifest
        )
    )

    physical_files = (
        physical_manifest(
            STAGING_ROOT
        )
    )

    manifest_requested = set(
        manifest_docs
    )

    manifest_source_mix = dict(
        sorted(
            Counter(
                str(
                    row[
                        "source_kind"
                    ]
                )
                for row in (
                    manifest_docs.values()
                )
            ).items()
        )
    )

    manifest_repairs = {
        requested
        for requested, row in (
            manifest_docs.items()
        )
        if row[
            "source_kind"
        ]
        == "X14D_REPAIR"
    }

    only_manifest_files = sorted(
        set(
            manifest_files
        )
        - set(
            physical_files
        )
    )

    only_physical_files = sorted(
        set(
            physical_files
        )
        - set(
            manifest_files
        )
    )

    manifest_hash_mismatches = sorted(
        relative
        for relative in (
            set(
                manifest_files
            )
            & set(
                physical_files
            )
        )
        if (
            int(
                manifest_files[
                    relative
                ][
                    "size"
                ]
            )
            != int(
                physical_files[
                    relative
                ][
                    "size"
                ]
            )
            or str(
                manifest_files[
                    relative
                ][
                    "sha256"
                ]
            ).lower()
            != str(
                physical_files[
                    relative
                ][
                    "sha256"
                ]
            ).lower()
        )
    )

    manifest_green = (
        staging_manifest.get(
            "phase"
        )
        == "P1-06X17B"
        and staging_manifest.get(
            "status"
        )
        == "GREEN"
        and staging_manifest.get(
            "document_count"
        )
        == EXPECTED_DOCUMENT_COUNT
        and staging_manifest.get(
            "source_mix"
        )
        == EXPECTED_SOURCE_MIX
        and staging_manifest.get(
            "total_files"
        )
        == EXPECTED_TOTAL_FILES
        and staging_manifest.get(
            "source_trees_exact"
        )
        is True
        and manifest_requested
        == expected_celex
        and manifest_source_mix
        == EXPECTED_SOURCE_MIX
        and manifest_repairs
        == REPAIR_CELEX
        and len(
            manifest_files
        )
        == EXPECTED_TOTAL_FILES
        and len(
            physical_files
        )
        == EXPECTED_TOTAL_FILES
        and only_manifest_files
        == []
        and only_physical_files
        == []
        and manifest_hash_mismatches
        == []
    )

    print(
        "manifest requested CELEX:",
        len(
            manifest_requested
        ),
    )
    print(
        "manifest source mix:",
        manifest_source_mix,
    )
    print(
        "manifest repair CELEX:",
        sorted(
            manifest_repairs
        ),
    )
    print(
        "manifest files:",
        len(
            manifest_files
        ),
    )
    print(
        "physical files:",
        len(
            physical_files
        ),
    )
    print(
        "only manifest files:",
        only_manifest_files,
    )
    print(
        "only physical files:",
        only_physical_files,
    )
    print(
        "manifest/physical hash-size mismatches:",
        manifest_hash_mismatches,
    )
    print(
        "manifest exactly matches physical staging:",
        manifest_green,
    )

    print()
    print("7. SHA256SUMS vs PHYSICAL TREE")
    print("-" * 120)

    sums = parse_sha256sums()

    only_sums = sorted(
        set(
            sums
        )
        - set(
            physical_files
        )
    )

    only_physical_vs_sums = sorted(
        set(
            physical_files
        )
        - set(
            sums
        )
    )

    sums_mismatches = sorted(
        relative
        for relative in (
            set(
                sums
            )
            & set(
                physical_files
            )
        )
        if (
            sums[
                relative
            ]
            != physical_files[
                relative
            ][
                "sha256"
            ]
        )
    )

    sums_green = (
        len(
            sums
        )
        == EXPECTED_TOTAL_FILES
        and only_sums
        == []
        and only_physical_vs_sums
        == []
        and sums_mismatches
        == []
    )

    print(
        "SHA256SUMS entries:",
        len(
            sums
        ),
    )
    print(
        "only SHA256SUMS entries:",
        only_sums,
    )
    print(
        "physical files absent from SHA256SUMS:",
        only_physical_vs_sums,
    )
    print(
        "SHA256SUMS hash mismatches:",
        sums_mismatches,
    )
    print(
        "SHA256SUMS exactly matches physical staging:",
        sums_green,
    )

    print()
    print("8. FINAL RESULT")
    print("-" * 120)

    checks = {
        "hashes_green":
            hashes_green,
        "x17b_build_evidence_green":
            build_gate,
        "transaction_final_state_clean":
            (
                staging_exists
                and temp_absent
            ),
        "current_product_scope_256_exact":
            product_scope_green,
        "physical_identity_coverage_256_exact":
            identity_green,
        "excluded_3_decisions_absent":
            decisions_in_staging
            == [],
        "exact_7_repairs_provenance":
            manifest_repairs
            == REPAIR_CELEX,
        "all_256_core_artifacts_green":
            artifact_green,
        "zero_xml_documents":
            zero_xml
            == [],
        "manifest_matches_physical_tree":
            manifest_green,
        "sha256sums_matches_physical_tree":
            sums_green,
        "stage3_source_readiness_green":
            (
                identity_green
                and artifact_green
                and manifest_green
                and sums_green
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

    payload = {
        "phase":
            "P1-06X17C",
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
        "document_count":
            len(
                direct_dirs
            ),
        "type_distribution":
            type_distribution,
        "physical_unique_base_celex":
            len(
                staged_celex
            ),
        "missing_celex":
            missing_celex,
        "extra_celex":
            extra_celex,
        "excluded_decisions_present":
            decisions_in_staging,
        "repair_celex":
            sorted(
                manifest_repairs
            ),
        "artifact_aggregate_counts":
            dict(
                sorted(
                    aggregate_counts.items()
                )
            ),
        "artifact_aggregate_valid_counts":
            dict(
                sorted(
                    aggregate_valid.items()
                )
            ),
        "zero_xml_documents":
            zero_xml,
        "core_artifact_failures":
            core_failures,
        "physical_file_count":
            len(
                physical_files
            ),
        "manifest_file_count":
            len(
                manifest_files
            ),
        "sha256sums_entry_count":
            len(
                sums
            ),
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "runtime_data_input_modified":
            False,
        "staging_modified":
            False,
        "external_network_used":
            False,
        "acquisition_invoked":
            False,
        "stage3_invoked":
            False,
    }

    atomic_json_write(
        OUTPUT_JSON,
        payload,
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
        "Staging modified:",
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
        "Stage 3 invoked:",
        False,
    )

    if failures:
        print(
            "P1-06X17C: RED — staging is not independently ready "
            "for Stage 3; do not promote."
        )
        return 1

    print(
        "P1-06X17C: GREEN / STAGING INTEGRITY SEALED — "
        "the repaired 256-document staging corpus independently matches "
        "the current EKB_rpc scope, has exact provenance and SHA256 "
        "integrity, contains zero Decisions, and all 256 documents have "
        "valid core artifacts including XML required for Stage 3."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
