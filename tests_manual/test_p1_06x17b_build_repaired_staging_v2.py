from __future__ import annotations

"""
P1-06X17B V2 — TRANSACTIONAL BUILD OF THE 256-DOCUMENT REPAIRED STAGING CORPUS

Consumes the immutable/read-only X17A repair blueprint.

Source composition:
- 249 X12 retained acquisitions
- 7 X14D repaired acquisitions
- 3 related Decisions excluded by X16 scope

Writes ONLY under:
    tests_manual/test_p1_06x17b/

Final staging:
    tests_manual/test_p1_06x17b/staging_documents/

Safety / transaction contract:
- never writes to data/input;
- never modifies X12 or X14D source folders;
- source paths must remain inside their expected forensic roots;
- refuses an existing temporary staging tree (no silent reset);
- if final staging already exists, validates it instead of overwriting it;
- initial build occurs under staging_documents.tmp;
- every copied file is compared to its source by relative path, size and SHA256;
- final directory rename happens only after all 256 source trees validate;
- produces provenance manifest and SHA256SUMS;
- no external network;
- no acquisition;
- no Stage 3 execution.
"""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config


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
}

X17A_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_06x17a"
    / "repair_blueprint_audit.json"
)

X12_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x12"
    / "acquired_documents"
)

X14D_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x14d"
    / "acquired_documents"
)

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

EXPECTED_SOURCE_MIX = {
    "X12_RETAIN": 249,
    "X14D_REPAIR": 7,
}

EXPECTED_DOCUMENT_COUNT = 256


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


def is_within(
    child: Path,
    parent: Path,
) -> bool:
    try:
        child.resolve().relative_to(
            parent.resolve()
        )
        return True
    except ValueError:
        return False


def files_under(
    root: Path,
) -> list[Path]:
    return sorted(
        [
            path
            for path in root.rglob("*")
            if path.is_file()
        ],
        key=lambda p:
            p.relative_to(root)
            .as_posix()
            .casefold(),
    )


def symlinks_under(
    root: Path,
) -> list[Path]:
    return sorted(
        [
            path
            for path in root.rglob("*")
            if path.is_symlink()
        ],
        key=lambda p:
            p.relative_to(root)
            .as_posix()
            .casefold(),
    )


def tree_manifest(
    root: Path,
) -> list[dict[str, Any]]:
    rows = []

    for path in files_under(
        root
    ):
        rows.append(
            {
                "relative_path":
                    path.relative_to(
                        root
                    ).as_posix(),
                "size":
                    path.stat().st_size,
                "sha256":
                    digest(path),
            }
        )

    return rows


def compare_trees(
    source: Path,
    target: Path,
) -> dict[str, Any]:
    source_manifest = tree_manifest(
        source
    )
    target_manifest = tree_manifest(
        target
    )

    source_map = {
        row["relative_path"]:
            (
                row["size"],
                row["sha256"],
            )
        for row in source_manifest
    }

    target_map = {
        row["relative_path"]:
            (
                row["size"],
                row["sha256"],
            )
        for row in target_manifest
    }

    only_source = sorted(
        set(source_map)
        - set(target_map)
    )

    only_target = sorted(
        set(target_map)
        - set(source_map)
    )

    mismatches = sorted(
        path
        for path in (
            set(source_map)
            & set(target_map)
        )
        if source_map[path]
        != target_map[path]
    )

    exact = (
        not only_source
        and not only_target
        and not mismatches
    )

    return {
        "exact":
            exact,
        "source_file_count":
            len(source_manifest),
        "target_file_count":
            len(target_manifest),
        "only_source":
            only_source,
        "only_target":
            only_target,
        "hash_or_size_mismatches":
            mismatches,
        "manifest":
            target_manifest,
    }


def load_x17a() -> dict[str, Any]:
    if not X17A_EVIDENCE.is_file():
        raise RuntimeError(
            f"Missing X17A evidence: {X17A_EVIDENCE}"
        )

    payload = json.loads(
        X17A_EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    checks = (
        payload.get("checks")
        or {}
    )

    semantic_green = (
        payload.get("phase")
        == "P1-06X17A"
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
        and payload.get(
            "x14d_modified"
        )
        is False
        and payload.get(
            "staging_created"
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

    if not semantic_green:
        raise RuntimeError(
            "X17A semantic GREEN gate failed."
        )

    blueprint = (
        payload.get("blueprint")
        or {}
    )

    source_mix = dict(
        sorted(
            Counter(
                row.get(
                    "source_kind"
                )
                for row in (
                    blueprint.values()
                )
            ).items()
        )
    )

    if (
        len(blueprint)
        != EXPECTED_DOCUMENT_COUNT
        or source_mix
        != EXPECTED_SOURCE_MIX
    ):
        raise RuntimeError(
            "X17A blueprint cardinality/source mix changed."
        )

    return payload


def validate_blueprint_paths(
    blueprint: dict[str, Any],
) -> list[dict[str, Any]]:
    normalized = []

    for celex in sorted(
        blueprint
    ):
        row = blueprint[
            celex
        ]

        source_kind = row.get(
            "source_kind"
        )

        source_path = Path(
            str(
                row.get(
                    "source_path"
                )
            )
        )

        if not source_path.is_absolute():
            source_path = (
                ROOT
                / source_path
            )

        if source_kind == "X12_RETAIN":
            allowed_root = X12_ROOT

        elif source_kind == "X14D_REPAIR":
            allowed_root = X14D_ROOT

        else:
            raise RuntimeError(
                f"Unexpected source kind for {celex}: {source_kind}"
            )

        if not is_within(
            source_path,
            allowed_root,
        ):
            raise RuntimeError(
                f"Source escaped allowed forensic root for {celex}: "
                f"{source_path}"
            )

        if not source_path.is_dir():
            raise RuntimeError(
                f"Missing source directory for {celex}: {source_path}"
            )

        links = symlinks_under(
            source_path
        )

        if links:
            raise RuntimeError(
                f"Symlink(s) forbidden in source tree for {celex}: "
                + ", ".join(
                    str(
                        path.relative_to(
                            source_path
                        )
                    )
                    for path in links
                )
            )

        if row.get(
            "identity_green"
        ) is not True:
            raise RuntimeError(
                f"X17A identity not green for {celex}"
            )

        inventory = (
            row.get(
                "artifact_inventory"
            )
            or {}
        )

        if inventory.get(
            "green"
        ) is not True:
            raise RuntimeError(
                f"X17A core artifacts not green for {celex}"
            )

        folder_name = str(
            row.get(
                "folder_name"
            )
        )

        if (
            not folder_name
            or folder_name
            != source_path.name
        ):
            raise RuntimeError(
                f"Blueprint folder-name mismatch for {celex}"
            )

        normalized.append(
            {
                "requested_celex":
                    celex,
                "source_kind":
                    source_kind,
                "source_path":
                    source_path,
                "folder_name":
                    folder_name,
            }
        )

    folder_names = [
        row["folder_name"]
        for row in normalized
    ]

    if len(
        set(folder_names)
    ) != EXPECTED_DOCUMENT_COUNT:
        raise RuntimeError(
            "Blueprint destination folder names are not unique."
        )

    return normalized


def build_into_temp(
    rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    if TEMP_ROOT.exists():
        raise RuntimeError(
            "Temporary X17B staging already exists; refusing silent reset: "
            f"{TEMP_ROOT}"
        )

    TEMP_ROOT.mkdir(
        parents=True,
        exist_ok=False,
    )

    provenance = []

    for index, row in enumerate(
        rows,
        start=1,
    ):
        celex = row[
            "requested_celex"
        ]
        source_kind = row[
            "source_kind"
        ]
        source = row[
            "source_path"
        ]
        folder_name = row[
            "folder_name"
        ]

        destination = (
            TEMP_ROOT
            / folder_name
        )

        print(
            f"[{index:03d}/{len(rows)}] "
            f"{celex} <- {source_kind} / {folder_name}"
        )

        if destination.exists():
            raise RuntimeError(
                f"Destination collision during staging: {destination}"
            )

        shutil.copytree(
            source,
            destination,
            copy_function=shutil.copy2,
            symlinks=False,
        )

        comparison = compare_trees(
            source,
            destination,
        )

        if not comparison[
            "exact"
        ]:
            raise RuntimeError(
                f"Post-copy tree mismatch for {celex}: "
                f"{comparison}"
            )

        provenance.append(
            {
                "requested_celex":
                    celex,
                "source_kind":
                    source_kind,
                "source_path":
                    str(source),
                "staging_folder":
                    folder_name,
                "file_count":
                    comparison[
                        "target_file_count"
                    ],
                "files":
                    comparison[
                        "manifest"
                    ],
            }
        )

    return provenance


def validate_existing_final(
    rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    if TEMP_ROOT.exists():
        raise RuntimeError(
            "Both final and temporary X17B staging state cannot be accepted."
        )

    direct_dirs = sorted(
        [
            path
            for path in STAGING_ROOT.iterdir()
            if path.is_dir()
        ],
        key=lambda p:
            p.name.casefold(),
    )

    expected_names = {
        row[
            "folder_name"
        ]
        for row in rows
    }

    actual_names = {
        path.name
        for path in direct_dirs
    }

    if actual_names != expected_names:
        raise RuntimeError(
            "Existing final staging folder set differs from X17A blueprint."
        )

    provenance = []

    for row in rows:
        source = row[
            "source_path"
        ]
        target = (
            STAGING_ROOT
            / row[
                "folder_name"
            ]
        )

        comparison = compare_trees(
            source,
            target,
        )

        if not comparison[
            "exact"
        ]:
            raise RuntimeError(
                f"Existing final staging differs from source for "
                f"{row['requested_celex']}"
            )

        provenance.append(
            {
                "requested_celex":
                    row[
                        "requested_celex"
                    ],
                "source_kind":
                    row[
                        "source_kind"
                    ],
                "source_path":
                    str(source),
                "staging_folder":
                    row[
                        "folder_name"
                    ],
                "file_count":
                    comparison[
                        "target_file_count"
                    ],
                "files":
                    comparison[
                        "manifest"
                    ],
            }
        )

    return provenance


def final_global_validation(
    rows: list[dict[str, Any]],
    provenance: list[dict[str, Any]],
) -> dict[str, Any]:
    direct_dirs = sorted(
        [
            path
            for path in STAGING_ROOT.iterdir()
            if path.is_dir()
        ],
        key=lambda p:
            p.name.casefold(),
    )

    direct_files = sorted(
        [
            path
            for path in STAGING_ROOT.iterdir()
            if path.is_file()
        ],
        key=lambda p:
            p.name.casefold(),
    )

    expected_names = {
        row[
            "folder_name"
        ]
        for row in rows
    }

    actual_names = {
        path.name
        for path in direct_dirs
    }

    unexpected_direct_files = [
        path.name
        for path in direct_files
    ]

    source_mix = dict(
        sorted(
            Counter(
                row[
                    "source_kind"
                ]
                for row in provenance
            ).items()
        )
    )

    total_files = sum(
        int(
            row[
                "file_count"
            ]
        )
        for row in provenance
    )

    all_source_matches = True

    for row in rows:
        comparison = compare_trees(
            row[
                "source_path"
            ],
            STAGING_ROOT
            / row[
                "folder_name"
            ],
        )

        if not comparison[
            "exact"
        ]:
            all_source_matches = False
            break

    green = (
        len(direct_dirs)
        == EXPECTED_DOCUMENT_COUNT
        and actual_names
        == expected_names
        and unexpected_direct_files
        == []
        and source_mix
        == EXPECTED_SOURCE_MIX
        and len(provenance)
        == EXPECTED_DOCUMENT_COUNT
        and all_source_matches
    )

    return {
        "direct_document_directories":
            len(direct_dirs),
        "unexpected_direct_files":
            unexpected_direct_files,
        "source_mix":
            source_mix,
        "total_copied_files":
            total_files,
        "all_source_trees_exact":
            all_source_matches,
        "green":
            green,
    }


def write_manifests(
    provenance: list[dict[str, Any]],
    validation: dict[str, Any],
) -> None:
    manifest_payload = {
        "phase":
            "P1-06X17B",
        "harness_version":
            2,
        "status":
            "GREEN",
        "document_count":
            len(provenance),
        "source_mix":
            validation[
                "source_mix"
            ],
        "total_files":
            validation[
                "total_copied_files"
            ],
        "staging_root":
            str(
                STAGING_ROOT
            ),
        "documents":
            provenance,
        "source_trees_exact":
            validation[
                "all_source_trees_exact"
            ],
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "historical_x12_modified":
            False,
        "x14d_modified":
            False,
        "external_network_used":
            False,
        "acquisition_invoked":
            False,
        "stage3_invoked":
            False,
    }

    atomic_json_write(
        MANIFEST_JSON,
        manifest_payload,
    )

    sums = []

    for doc in sorted(
        provenance,
        key=lambda row:
            row[
                "staging_folder"
            ].casefold(),
    ):
        folder = doc[
            "staging_folder"
        ]

        for file_row in doc[
            "files"
        ]:
            relative = (
                Path(folder)
                / file_row[
                    "relative_path"
                ]
            ).as_posix()

            sums.append(
                (
                    relative,
                    file_row[
                        "sha256"
                    ],
                )
            )

    SHA256SUMS.write_text(
        "".join(
            f"{file_hash}  {relative}\n"
            for relative, file_hash in sums
        ),
        encoding="utf-8",
        newline="",
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X17B — TRANSACTIONAL BUILD OF THE "
        "256-DOCUMENT REPAIRED STAGING CORPUS"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / X17A GREEN GATES")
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
            "P1-06X17B: ABORT — frozen production baseline changed."
        )
        return 2

    x17a = load_x17a()

    print(
        "X17A semantic GREEN gate: PASS"
    )

    blueprint = (
        x17a[
            "blueprint"
        ]
    )

    rows = validate_blueprint_paths(
        blueprint
    )

    source_mix = dict(
        sorted(
            Counter(
                row[
                    "source_kind"
                ]
                for row in rows
            ).items()
        )
    )

    print(
        "blueprint documents:",
        len(rows),
    )
    print(
        "source mix:",
        source_mix,
    )

    print()
    print("2. ISOLATION GATES")
    print("-" * 120)

    runtime_input = (
        Path(
            config.DATA_PATH
        )
        / config.INPUTS_FOLDER
    )

    isolation_green = (
        not is_within(
            STAGING_ROOT,
            runtime_input,
        )
        and not is_within(
            STAGING_ROOT,
            X12_ROOT,
        )
        and not is_within(
            STAGING_ROOT,
            X14D_ROOT,
        )
        and STAGING_ROOT.resolve()
        != runtime_input.resolve()
        and STAGING_ROOT.resolve()
        != X12_ROOT.resolve()
        and STAGING_ROOT.resolve()
        != X14D_ROOT.resolve()
    )

    print(
        "runtime data/input:",
        runtime_input,
    )
    print(
        "X12 source root:",
        X12_ROOT,
    )
    print(
        "X14D source root:",
        X14D_ROOT,
    )
    print(
        "X17B staging root:",
        STAGING_ROOT,
    )
    print(
        "staging isolation GREEN:",
        isolation_green,
    )

    if not isolation_green:
        print(
            "P1-06X17B: ABORT — staging isolation gate failed."
        )
        return 2

    CAMPAIGN_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    print()
    print("3. BUILD / REVALIDATE STAGING")
    print("-" * 120)

    build_mode = None

    if STAGING_ROOT.exists():
        print(
            "Final staging already exists; validating instead of overwriting."
        )

        provenance = (
            validate_existing_final(
                rows
            )
        )

        build_mode = (
            "VALIDATE_EXISTING"
        )

    else:
        provenance = (
            build_into_temp(
                rows
            )
        )

        # One full temporary-tree validation before atomic promotion.
        temp_dirs = [
            path
            for path in TEMP_ROOT.iterdir()
            if path.is_dir()
        ]

        expected_names = {
            row[
                "folder_name"
            ]
            for row in rows
        }

        temp_names = {
            path.name
            for path in temp_dirs
        }

        if (
            len(temp_dirs)
            != EXPECTED_DOCUMENT_COUNT
            or temp_names
            != expected_names
        ):
            raise RuntimeError(
                "Temporary staging cardinality/folder-set validation failed."
            )

        TEMP_ROOT.rename(
            STAGING_ROOT
        )

        build_mode = (
            "BUILT_NEW"
        )

        print(
            "Atomic finalization:",
            f"{TEMP_ROOT.name} -> {STAGING_ROOT.name}",
        )

    print()
    print("4. FINAL GLOBAL VALIDATION")
    print("-" * 120)

    validation = (
        final_global_validation(
            rows,
            provenance,
        )
    )

    for key, value in (
        validation.items()
    ):
        print(
            f"{key}:",
            value,
        )

    if not validation[
        "green"
    ]:
        print(
            "P1-06X17B: RED — final staging validation failed."
        )
        return 1

    print()
    print("5. WRITE MANIFESTS")
    print("-" * 120)

    write_manifests(
        provenance,
        validation,
    )

    manifest_hash = digest(
        MANIFEST_JSON
    )

    sums_hash = digest(
        SHA256SUMS
    )

    print(
        "Manifest:",
        MANIFEST_JSON.relative_to(
            ROOT
        ),
    )
    print(
        "Manifest SHA256:",
        manifest_hash,
    )
    print(
        "SHA256SUMS:",
        SHA256SUMS.relative_to(
            ROOT
        ),
    )
    print(
        "SHA256SUMS SHA256:",
        sums_hash,
    )

    evidence = {
        "phase":
            "P1-06X17B",
        "harness_version":
            2,
        "status":
            "GREEN",
        "build_mode":
            build_mode,
        "staging_root":
            str(
                STAGING_ROOT
            ),
        "document_count":
            validation[
                "direct_document_directories"
            ],
        "source_mix":
            validation[
                "source_mix"
            ],
        "total_files":
            validation[
                "total_copied_files"
            ],
        "all_source_trees_exact":
            validation[
                "all_source_trees_exact"
            ],
        "manifest_sha256":
            manifest_hash,
        "sha256sums_sha256":
            sums_hash,
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "historical_x12_modified":
            False,
        "x14d_modified":
            False,
        "runtime_data_input_modified":
            False,
        "external_network_used":
            False,
        "acquisition_invoked":
            False,
        "stage3_invoked":
            False,
    }

    atomic_json_write(
        BUILD_EVIDENCE,
        evidence,
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    print(
        "build mode:",
        build_mode,
    )
    print(
        "staging documents:",
        validation[
            "direct_document_directories"
        ],
    )
    print(
        "source mix:",
        validation[
            "source_mix"
        ],
    )
    print(
        "total staged files:",
        validation[
            "total_copied_files"
        ],
    )
    print(
        "all staged trees byte-identical to selected sources:",
        validation[
            "all_source_trees_exact"
        ],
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
        "runtime data/input modified:",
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
    print(
        "Evidence:",
        BUILD_EVIDENCE.relative_to(
            ROOT
        ),
    )

    print(
        "P1-06X17B V2: GREEN / STAGING BUILT — "
        "256-document repaired staging corpus assembled transactionally "
        "from 249 retained X12 sources plus 7 X14D repairs; all staged "
        "file trees are byte-identical to their selected sources."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
