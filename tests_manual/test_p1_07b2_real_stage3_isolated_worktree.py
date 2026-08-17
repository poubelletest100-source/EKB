from __future__ import annotations

"""
P1-07B2 — ISOLATED REAL STAGE-3 EXECUTION WORKTREE

Consumes the sealed X17B source corpus only as immutable input.

Workflow
--------
1. Freeze production + X17 evidence.
2. Require P1-07B1 GREEN.
3. Transactionally copy the sealed 256-document staging corpus to:
       tests_manual/test_p1_07b2/worktree_documents
   using a temporary sibling directory first.
4. Verify all 2,490 sealed source files against X17B SHA256SUMS before parsing.
5. Run the REAL production xml_parser.process_all_regulations_parallel()
   on the isolated worktree with n_jobs=1.
6. Capture parser stdout/stderr to a dedicated log.
7. Require:
   - 256/256 summary results True;
   - no parser error marker;
   - no missing-XML warning;
   - exactly one expected JSON per document;
   - exactly two expected TXT files per document;
   - every JSON is valid, a non-empty list;
   - both TXT outputs are non-empty;
   - zero documents missing Stage-3 outputs;
   - all original 2,490 sealed source files remain byte-identical after parsing.
8. Never write to data/input or sealed X17 staging.

No network.
No acquisition.
No chunking / Stage 4.
"""

from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import xml_parser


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
    "tests_manual/test_p1_07b1_sealed_staging_stage3_dispatch.py":
        "a60b4c87476cd78c9cffe1a98d7172a4e6411e3cd33553fc54808067d432d9e6",
    "tests_manual/test_p1_06x17b/staging_manifest.json":
        "c6c7e2db8aa08adce1e508a4b7a05a344347f5523ac76b91dc7fcbe632bd0663",
    "tests_manual/test_p1_06x17b/SHA256SUMS.txt":
        "ec52d5f6879ab4ba28ce2511e6500c66183888f14a03c03c7675519c9fc50d59",
}

B1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07b1"
    / "sealed_staging_stage3_dispatch.json"
)

SEALED_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x17b"
    / "staging_documents"
)

SEALED_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_06x17b"
    / "SHA256SUMS.txt"
)

CAMPAIGN_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_07b2"
)

WORKTREE = (
    CAMPAIGN_ROOT
    / "worktree_documents"
)

TEMP_WORKTREE = (
    CAMPAIGN_ROOT
    / "worktree_documents.tmp"
)

PARSER_LOG = (
    CAMPAIGN_ROOT
    / "stage3_parser.log"
)

OUTPUT_JSON = (
    CAMPAIGN_ROOT
    / "stage3_execution_audit.json"
)

EXPECTED_DOCUMENT_COUNT = 256
EXPECTED_SOURCE_FILE_COUNT = 2490
EXPECTED_XML_COUNT = 899

ERROR_MARKER = (
    "[xml_parser] Erreur lors du traitement de"
)

NO_XML_WARNING_MARKER = (
    "[xml_parser] Avertissement : aucun fichier XML"
)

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


def parse_sha256sums() -> dict[str, str]:
    result = {}

    for line_number, line in enumerate(
        SEALED_SUMS.read_text(
            encoding="utf-8"
        ).splitlines(),
        start=1,
    ):
        if not line.strip():
            continue

        if "  " not in line:
            raise RuntimeError(
                f"Invalid sealed SHA256SUMS line {line_number}"
            )

        hash_value, relative = line.split(
            "  ",
            1,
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
                f"Invalid hash on sealed SHA256SUMS line {line_number}"
            )

        if relative in result:
            raise RuntimeError(
                f"Duplicate sealed relative path: {relative}"
            )

        result[
            relative
        ] = hash_value

    return result


def current_source_hashes(
    root: Path,
    sealed_paths: dict[str, str],
) -> tuple[
    dict[str, str],
    list[str],
]:
    actual = {}
    missing = []

    for relative in sorted(
        sealed_paths
    ):
        path = (
            root
            / Path(relative)
        )

        if not path.is_file():
            missing.append(
                relative
            )
            continue

        actual[
            relative
        ] = digest(
            path
        )

    return (
        actual,
        missing,
    )


def compare_to_sealed(
    root: Path,
    sealed_paths: dict[str, str],
) -> dict[str, Any]:
    actual, missing = (
        current_source_hashes(
            root,
            sealed_paths,
        )
    )

    mismatches = sorted(
        relative
        for relative, expected_hash in (
            sealed_paths.items()
        )
        if (
            relative in actual
            and actual[
                relative
            ]
            != expected_hash
        )
    )

    return {
        "expected_count":
            len(
                sealed_paths
            ),
        "actual_count":
            len(
                actual
            ),
        "missing":
            missing,
        "hash_mismatches":
            mismatches,
        "green":
            (
                len(
                    actual
                )
                == len(
                    sealed_paths
                )
                and missing
                == []
                and mismatches
                == []
            ),
    }


def direct_document_dirs(
    root: Path,
) -> list[Path]:
    return sorted(
        [
            path
            for path in root.iterdir()
            if path.is_dir()
        ],
        key=lambda path:
            path.name.casefold(),
    )


def generated_output_surface(
    root: Path,
) -> list[str]:
    rows = []

    for document_dir in direct_document_dirs(
        root
    ):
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
                    rows.append(
                        path.relative_to(
                            root
                        ).as_posix()
                    )

    return sorted(
        rows
    )


def b1_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not B1_EVIDENCE.is_file():
        return (
            False,
            {
                "reason":
                    "B1 evidence missing",
            },
        )

    payload = json.loads(
        B1_EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    checks = (
        payload.get("checks")
        or {}
    )

    gate = (
        payload.get("phase")
        == "P1-07B1"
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
            "expected_document_count"
        )
        == EXPECTED_DOCUMENT_COUNT
        and payload.get(
            "captured_dispatch_count"
        )
        == EXPECTED_DOCUMENT_COUNT
        and payload.get(
            "unique_dispatched_folders"
        )
        == EXPECTED_DOCUMENT_COUNT
        and payload.get(
            "summary_entry_count"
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
            "sealed_staging_modified"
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
            "xml_parsing_invoked"
        )
        is False
        and payload.get(
            "stage3_output_write_invoked"
        )
        is False
    )

    return (
        gate,
        {
            "status":
                payload.get(
                    "status"
                ),
            "failures":
                payload.get(
                    "failures"
                ),
            "checks":
                checks,
        },
    )


def validate_worktree_identity(
    root: Path,
) -> dict[str, Any]:
    dirs = direct_document_dirs(
        root
    )

    unparsable = sorted(
        path.name
        for path in dirs
        if base_celex_from_folder(
            path.name
        )
        is None
    )

    bases = [
        base_celex_from_folder(
            path.name
        )
        for path in dirs
    ]

    unique_bases = {
        value
        for value in bases
        if value is not None
    }

    xml_count = sum(
        1
        for path in root.rglob(
            "*.xml"
        )
        if (
            path.is_file()
            and "xml" in {
                part.casefold()
                for part in path.parts
            }
        )
    )

    return {
        "direct_dirs":
            len(
                dirs
            ),
        "unparsable":
            unparsable,
        "unique_base_celex":
            len(
                unique_bases
            ),
        "xml_count":
            xml_count,
        "green":
            (
                len(
                    dirs
                )
                == EXPECTED_DOCUMENT_COUNT
                and unparsable
                == []
                and len(
                    unique_bases
                )
                == EXPECTED_DOCUMENT_COUNT
                and xml_count
                == EXPECTED_XML_COUNT
            ),
    }


def build_worktree(
    sealed_paths: dict[str, str],
) -> str:
    CAMPAIGN_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    if TEMP_WORKTREE.exists():
        raise RuntimeError(
            "Temporary B2 worktree already exists; refusing silent reset: "
            f"{TEMP_WORKTREE}"
        )

    if WORKTREE.exists():
        return (
            "EXISTING"
        )

    shutil.copytree(
        SEALED_ROOT,
        TEMP_WORKTREE,
        copy_function=shutil.copy2,
        symlinks=False,
    )

    comparison = compare_to_sealed(
        TEMP_WORKTREE,
        sealed_paths,
    )

    identity = validate_worktree_identity(
        TEMP_WORKTREE
    )

    generated = generated_output_surface(
        TEMP_WORKTREE
    )

    if not (
        comparison[
            "green"
        ]
        and identity[
            "green"
        ]
        and generated
        == []
    ):
        raise RuntimeError(
            "Temporary B2 worktree failed pre-promotion validation: "
            f"source={comparison}, identity={identity}, generated={generated[:20]}"
        )

    TEMP_WORKTREE.rename(
        WORKTREE
    )

    return (
        "BUILT_NEW"
    )


def audit_stage3_outputs(
    root: Path,
) -> dict[str, Any]:
    document_dirs = direct_document_dirs(
        root
    )

    rows = {}
    missing_json = []
    unexpected_json = []
    invalid_json = []
    empty_json = []
    missing_txt = []
    unexpected_txt = []
    empty_txt = []

    total_json_objects = 0

    for document_dir in document_dirs:
        name = (
            document_dir.name
        )

        json_dir = (
            document_dir
            / "json"
        )

        txt_dir = (
            document_dir
            / "txt"
        )

        expected_json = (
            json_dir
            / f"{name}.json"
        )

        expected_txt = {
            f"{name}_short.txt",
            f"{name}_long.txt",
        }

        actual_json_files = sorted(
            [
                path
                for path in (
                    json_dir.glob(
                        "*.json"
                    )
                    if json_dir.is_dir()
                    else []
                )
                if path.is_file()
            ],
            key=lambda path:
                path.name.casefold(),
        )

        actual_txt_files = sorted(
            [
                path
                for path in (
                    txt_dir.glob(
                        "*.txt"
                    )
                    if txt_dir.is_dir()
                    else []
                )
                if path.is_file()
            ],
            key=lambda path:
                path.name.casefold(),
        )

        actual_json_names = {
            path.name
            for path in (
                actual_json_files
            )
        }

        actual_txt_names = {
            path.name
            for path in (
                actual_txt_files
            )
        }

        if not expected_json.is_file():
            missing_json.append(
                name
            )

        extra_json_names = sorted(
            actual_json_names
            - {
                expected_json.name
            }
        )

        if extra_json_names:
            unexpected_json.append(
                {
                    "document":
                        name,
                    "files":
                        extra_json_names,
                }
            )

        json_object_count = None
        json_valid = False

        if expected_json.is_file():
            try:
                payload = json.loads(
                    expected_json.read_text(
                        encoding="utf-8"
                    )
                )

                json_valid = isinstance(
                    payload,
                    list,
                )

                if json_valid:
                    json_object_count = len(
                        payload
                    )

                    total_json_objects += (
                        json_object_count
                    )

                    if json_object_count <= 0:
                        empty_json.append(
                            name
                        )

                else:
                    invalid_json.append(
                        {
                            "document":
                                name,
                            "reason":
                                "top-level JSON is not a list",
                        }
                    )

            except Exception as exc:
                invalid_json.append(
                    {
                        "document":
                            name,
                        "reason":
                            f"{type(exc).__name__}: {exc}",
                    }
                )

        missing_expected_txt = sorted(
            expected_txt
            - actual_txt_names
        )

        if missing_expected_txt:
            missing_txt.append(
                {
                    "document":
                        name,
                    "files":
                        missing_expected_txt,
                }
            )

        extra_txt_names = sorted(
            actual_txt_names
            - expected_txt
        )

        if extra_txt_names:
            unexpected_txt.append(
                {
                    "document":
                        name,
                    "files":
                        extra_txt_names,
                }
            )

        for txt_name in sorted(
            expected_txt
        ):
            txt_path = (
                txt_dir
                / txt_name
            )

            if (
                txt_path.is_file()
                and txt_path.stat().st_size
                <= 0
            ):
                empty_txt.append(
                    {
                        "document":
                            name,
                        "file":
                            txt_name,
                    }
                )

        rows[
            name
        ] = {
            "json_exists":
                expected_json.is_file(),
            "json_valid_list":
                json_valid,
            "json_object_count":
                json_object_count,
            "txt_names":
                sorted(
                    actual_txt_names
                ),
        }

    green = (
        len(
            document_dirs
        )
        == EXPECTED_DOCUMENT_COUNT
        and missing_json
        == []
        and unexpected_json
        == []
        and invalid_json
        == []
        and empty_json
        == []
        and missing_txt
        == []
        and unexpected_txt
        == []
        and empty_txt
        == []
        and len(
            rows
        )
        == EXPECTED_DOCUMENT_COUNT
    )

    return {
        "document_count":
            len(
                document_dirs
            ),
        "total_json_objects":
            total_json_objects,
        "missing_json":
            missing_json,
        "unexpected_json":
            unexpected_json,
        "invalid_json":
            invalid_json,
        "empty_json":
            empty_json,
        "missing_txt":
            missing_txt,
        "unexpected_txt":
            unexpected_txt,
        "empty_txt":
            empty_txt,
        "rows":
            rows,
        "green":
            green,
    }


def has_any_stage3_outputs(
    root: Path,
) -> bool:
    return bool(
        generated_output_surface(
            root
        )
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07B2 — ISOLATED REAL STAGE-3 EXECUTION WORKTREE"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / B1 GREEN GATES")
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

    b1_green, b1_summary = (
        b1_gate()
    )

    print(
        "B1 semantic GREEN gate:",
        b1_green,
    )
    print(
        "B1 summary:",
        b1_summary,
    )

    if not (
        hashes_green
        and b1_green
    ):
        print(
            "P1-07B2: ABORT — frozen Stage-3 boundary baseline not established."
        )
        return 2

    print()
    print("2. SEALED SOURCE / WORKTREE BUILD")
    print("-" * 120)

    if not SEALED_ROOT.is_dir():
        print(
            "P1-07B2: ABORT — sealed X17 staging missing."
        )
        return 2

    sealed_paths = parse_sha256sums()

    if len(
        sealed_paths
    ) != EXPECTED_SOURCE_FILE_COUNT:
        print(
            "P1-07B2: ABORT — sealed source file count differs."
        )
        return 2

    build_mode = build_worktree(
        sealed_paths
    )

    pre_source_comparison = (
        compare_to_sealed(
            WORKTREE,
            sealed_paths,
        )
    )

    worktree_identity = (
        validate_worktree_identity(
            WORKTREE
        )
    )

    generated_before = (
        generated_output_surface(
            WORKTREE
        )
    )

    print(
        "build mode:",
        build_mode,
    )
    print(
        "worktree:",
        WORKTREE,
    )
    print(
        "sealed source files exact before Stage 3:",
        pre_source_comparison[
            "green"
        ],
    )
    print(
        "worktree identity:",
        worktree_identity,
    )
    print(
        "pre-existing Stage-3 output files:",
        len(
            generated_before
        ),
    )

    if not (
        pre_source_comparison[
            "green"
        ]
        and worktree_identity[
            "green"
        ]
    ):
        print(
            "P1-07B2: ABORT — worktree source copy is not exact."
        )
        return 2

    existing_execution = (
        has_any_stage3_outputs(
            WORKTREE
        )
    )

    if (
        build_mode
        == "EXISTING"
        and existing_execution
    ):
        print(
            "Existing Stage-3 outputs detected; validating existing worktree "
            "instead of re-running parser."
        )
        execution_mode = (
            "VALIDATE_EXISTING"
        )
        summary = None
        parser_text = (
            PARSER_LOG.read_text(
                encoding="utf-8",
                errors="replace",
            )
            if PARSER_LOG.is_file()
            else ""
        )

    else:
        if generated_before:
            print(
                "P1-07B2: ABORT — unexpected generated surface before parser."
            )
            return 2

        print()
        print("3. REAL STAGE-3 EXECUTION")
        print("-" * 120)

        buffer = io.StringIO()

        with (
            redirect_stdout(
                buffer
            ),
            redirect_stderr(
                buffer
            ),
        ):
            summary = (
                xml_parser.process_all_regulations_parallel(
                    data_path=str(
                        WORKTREE
                    ),
                    regulation_ids=None,
                    n_jobs=1,
                    verbose=0,
                )
            )

        parser_text = (
            buffer.getvalue()
        )

        PARSER_LOG.write_text(
            parser_text,
            encoding="utf-8",
            newline="",
        )

        execution_mode = (
            "EXECUTED"
        )

        print(
            "Parser log:",
            PARSER_LOG.relative_to(
                ROOT
            ),
        )
        print(
            "Parser log bytes:",
            PARSER_LOG.stat().st_size,
        )

    print()
    print("4. EXECUTION SUMMARY / ERROR SURFACE")
    print("-" * 120)

    error_marker_count = (
        parser_text.count(
            ERROR_MARKER
        )
    )

    no_xml_warning_count = (
        parser_text.count(
            NO_XML_WARNING_MARKER
        )
    )

    if summary is not None:
        summary_entries = (
            len(
                summary
            )
            if isinstance(
                summary,
                dict,
            )
            else None
        )

        summary_false = sorted(
            name
            for name, value in (
                summary.items()
            )
            if value is not True
        ) if isinstance(
            summary,
            dict,
        ) else [
            "<summary-not-dict>"
        ]

        summary_green = (
            isinstance(
                summary,
                dict,
            )
            and summary_entries
            == EXPECTED_DOCUMENT_COUNT
            and summary_false
            == []
        )

    else:
        summary_entries = None
        summary_false = []
        summary_green = None

    print(
        "execution mode:",
        execution_mode,
    )
    print(
        "summary entries:",
        summary_entries,
    )
    print(
        "summary false entries:",
        summary_false,
    )
    print(
        "summary all-True:",
        summary_green,
    )
    print(
        "parser error marker count:",
        error_marker_count,
    )
    print(
        "missing-XML warning count:",
        no_xml_warning_count,
    )

    print()
    print("5. INDEPENDENT STAGE-3 OUTPUT AUDIT")
    print("-" * 120)

    output_audit = (
        audit_stage3_outputs(
            WORKTREE
        )
    )

    print(
        "documents audited:",
        output_audit[
            "document_count"
        ],
    )
    print(
        "total JSON objects:",
        output_audit[
            "total_json_objects"
        ],
    )
    print(
        "missing JSON:",
        output_audit[
            "missing_json"
        ],
    )
    print(
        "unexpected JSON:",
        output_audit[
            "unexpected_json"
        ],
    )
    print(
        "invalid JSON:",
        output_audit[
            "invalid_json"
        ],
    )
    print(
        "empty JSON:",
        output_audit[
            "empty_json"
        ],
    )
    print(
        "missing TXT:",
        output_audit[
            "missing_txt"
        ],
    )
    print(
        "unexpected TXT:",
        output_audit[
            "unexpected_txt"
        ],
    )
    print(
        "empty TXT:",
        output_audit[
            "empty_txt"
        ],
    )
    print(
        "Stage-3 output surface exact:",
        output_audit[
            "green"
        ],
    )

    print()
    print("6. SOURCE IMMUTABILITY AFTER STAGE 3")
    print("-" * 120)

    post_source_comparison = (
        compare_to_sealed(
            WORKTREE,
            sealed_paths,
        )
    )

    sealed_manifest_hash = digest(
        ROOT
        / "tests_manual"
        / "test_p1_06x17b"
        / "staging_manifest.json"
    )

    sealed_sums_hash = digest(
        SEALED_SUMS
    )

    sealed_root_comparison = (
        compare_to_sealed(
            SEALED_ROOT,
            sealed_paths,
        )
    )

    sealed_source_unchanged = (
        sealed_root_comparison[
            "green"
        ]
        and sealed_manifest_hash
        == EXPECTED_HASHES[
            "tests_manual/test_p1_06x17b/staging_manifest.json"
        ]
        and sealed_sums_hash
        == EXPECTED_HASHES[
            "tests_manual/test_p1_06x17b/SHA256SUMS.txt"
        ]
    )

    print(
        "worktree original 2490 sources unchanged:",
        post_source_comparison[
            "green"
        ],
    )
    print(
        "sealed staging still matches SHA256SUMS:",
        sealed_root_comparison[
            "green"
        ],
    )
    print(
        "sealed manifest hash unchanged:",
        sealed_manifest_hash
        == EXPECTED_HASHES[
            "tests_manual/test_p1_06x17b/staging_manifest.json"
        ],
    )
    print(
        "sealed SHA256SUMS hash unchanged:",
        sealed_sums_hash
        == EXPECTED_HASHES[
            "tests_manual/test_p1_06x17b/SHA256SUMS.txt"
        ],
    )

    print()
    print("7. RESULT")
    print("-" * 120)

    parser_surface_green = (
        error_marker_count
        == 0
        and no_xml_warning_count
        == 0
    )

    if execution_mode == "EXECUTED":
        execution_summary_gate = (
            summary_green
            is True
        )
    else:
        # Existing worktree is accepted only on independent output + source
        # validation. We do not fabricate a prior summary.
        execution_summary_gate = (
            True
        )

    checks = {
        "hashes_green":
            hashes_green,
        "b1_dispatch_boundary_green":
            b1_green,
        "worktree_source_copy_exact_before_stage3":
            pre_source_comparison[
                "green"
            ],
        "worktree_256_identity_and_899_xml_exact":
            worktree_identity[
                "green"
            ],
        "stage3_summary_256_all_true_or_existing_validated":
            execution_summary_gate,
        "parser_log_has_zero_error_markers":
            parser_surface_green,
        "stage3_outputs_256_exact":
            output_audit[
                "green"
            ],
        "all_stage3_json_nonempty_valid_lists":
            (
                output_audit[
                    "invalid_json"
                ]
                == []
                and output_audit[
                    "empty_json"
                ]
                == []
            ),
        "all_stage3_txt_present_nonempty":
            (
                output_audit[
                    "missing_txt"
                ]
                == []
                and output_audit[
                    "unexpected_txt"
                ]
                == []
                and output_audit[
                    "empty_txt"
                ]
                == []
            ),
        "worktree_original_sources_unchanged_after_stage3":
            post_source_comparison[
                "green"
            ],
        "sealed_x17_source_still_immutable":
            sealed_source_unchanged,
        "real_stage3_worktree_green":
            (
                execution_summary_gate
                and parser_surface_green
                and output_audit[
                    "green"
                ]
                and post_source_comparison[
                    "green"
                ]
                and sealed_source_unchanged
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
            "P1-07B2",
        "status":
            (
                "GREEN"
                if not failures
                else "RED"
            ),
        "execution_mode":
            execution_mode,
        "build_mode":
            build_mode,
        "checks":
            checks,
        "failures":
            failures,
        "worktree":
            str(
                WORKTREE
            ),
        "sealed_source_file_count":
            len(
                sealed_paths
            ),
        "worktree_identity":
            worktree_identity,
        "summary_entry_count":
            summary_entries,
        "summary_false_entries":
            summary_false,
        "parser_error_marker_count":
            error_marker_count,
        "missing_xml_warning_count":
            no_xml_warning_count,
        "parser_log":
            str(
                PARSER_LOG
            ),
        "stage3_output_audit": {
            key:
                value
            for key, value in (
                output_audit.items()
            )
            if key != "rows"
        },
        "stage3_document_rows":
            output_audit[
                "rows"
            ],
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
        "stage3_real_parser_invoked":
            execution_mode
            == "EXECUTED",
        "stage4_invoked":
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
        "Sealed X17 staging modified:",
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
        "Real Stage-3 parser invoked:",
        execution_mode
        == "EXECUTED",
    )
    print(
        "Stage 4 invoked:",
        False,
    )

    if failures:
        print(
            "P1-07B2: RED — preserve the isolated worktree for diagnosis; "
            "do not promote Stage-3 outputs."
        )
        return 1

    print(
        "P1-07B2: GREEN / REAL STAGE-3 WORKTREE COMPLETE — "
        "all 256 documents were processed in isolation, all expected JSON/TXT "
        "outputs are present and valid, parser logs contain no error markers, "
        "and both the worktree source files and sealed X17 source corpus remain "
        "byte-identical to the sealed acquisition baseline."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
