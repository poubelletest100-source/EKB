from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06u3_eli_acquisition_source_audit_green_20260816"
)

T_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06t_derived_oj_retry_transport_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "modules/legal_references.py":
        "8b0aaaf1a3618c61331f33266bcca90d6dd2954a8a36cc0c1fdb02af9d9a53a8",

    "tests_manual/test_p1_06u2_eli_acquisition_source_responsibility_audit.py":
        "cc161c01d23f6f99b371029230156f26e445649b576b77ee5ecafbb29e31318a",

    "tests_manual/test_p1_06u3_eli_acquisition_source_responsibility_audit.py":
        "2fa2eddd11e45a9867838b42b3d8f0c5795e18a5969d87a75317048684e1286a",

    "T/MANIFEST.json":
        "eedde4654b79fba37a1cad1dfbafb597e0a91077d4756e3542ac7079d452d03a",

    "T/SHA256SUMS.txt":
        "648a69aca9be4df6248640cc7468a077c2460063417753e63b5f538a0ff46a29",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",

    "modules/legal_references.py":
        ROOT / "modules" / "legal_references.py",

    "tests_manual/test_p1_06u2_eli_acquisition_source_responsibility_audit.py":
        ROOT
        / "tests_manual"
        / "test_p1_06u2_eli_acquisition_source_responsibility_audit.py",

    "tests_manual/test_p1_06u3_eli_acquisition_source_responsibility_audit.py":
        ROOT
        / "tests_manual"
        / "test_p1_06u3_eli_acquisition_source_responsibility_audit.py",

    "T/MANIFEST.json":
        T_CHECKPOINT / "MANIFEST.json",

    "T/SHA256SUMS.txt":
        T_CHECKPOINT / "SHA256SUMS.txt",
}

SUMMARY_PATH = (
    ROOT
    / "tests_manual"
    / "test_p1_06u"
    / "eli_acquisition_source_audit_v3.json"
)

OUTPUT_PATH = (
    ROOT
    / "test_p1_06u3_output.txt"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8",
        )
    )


def require(
    condition: bool,
    message: str,
) -> None:
    if not condition:
        raise RuntimeError(
            message
        )


def copy_source(
    source: Path,
    checkpoint_root: Path,
) -> Path:
    relative = source.relative_to(
        ROOT
    )

    target = (
        checkpoint_root
        / relative
    )

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copy2(
        source,
        target,
    )

    return target


def main() -> int:
    print("=" * 120)
    print(
        "P1-06U3 ELI ACQUISITION SOURCE AUDIT "
        "GREEN NON-CLOSING CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + T SEAL GATES")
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
    print("2. LOAD + VALIDATE U3 EVIDENCE")
    print("=" * 120)

    if not SUMMARY_PATH.is_file():
        raise FileNotFoundError(
            SUMMARY_PATH
        )

    if not OUTPUT_PATH.is_file():
        raise FileNotFoundError(
            OUTPUT_PATH
        )

    summary = load_json(
        SUMMARY_PATH
    )

    checks = summary.get(
        "checks",
        {},
    )

    callers = summary.get(
        "project_callers",
        {},
    )

    eli_info = summary.get(
        "eli_scraper",
        {},
    )

    markers = summary.get(
        "feature_markers",
        {},
    )

    runtime_paths = {
        str(
            row.get(
                "path",
                "",
            )
        ).replace(
            "\\",
            "/",
        )
        for row in callers.get(
            "runtime_candidate_callers",
            [],
        )
    }

    runtime_called_functions = set(
        callers.get(
            "runtime_candidate_called_functions",
            [],
        )
    )

    validation = {
        "phase_exact":
            summary.get(
                "phase"
            )
            == "P1-06U3",

        "overall_green":
            summary.get(
                "overall_anatomy_green"
            )
            is True,

        "failing_checks_empty":
            summary.get(
                "failing_checks"
            )
            == [],

        "contract_not_defined":
            summary.get(
                "contract_defined"
            )
            is False,

        "closure_deferred":
            summary.get(
                "closure_decision"
            )
            == "DEFERRED UNTIL FULL EXCEL CELEX ACQUISITION",

        "caller_scan_non_closing":
            summary.get(
                "caller_scan_is_closure_evidence"
            )
            is False,

        "production_unmodified":
            summary.get(
                "production_code_modified"
            )
            is False,

        "network_false":
            summary.get(
                "network_used"
            )
            is False,

        "all_original_u3_checks_green":
            all(
                checks.values()
            ),

        "main_runtime_caller_found":
            "main.py"
            in runtime_paths,

        "chunking_runtime_caller_found":
            "modules/chunking.py"
            in runtime_paths,

        "runtime_run_found":
            "run"
            in runtime_called_functions,

        "runtime_scrape_from_tuple_found":
            "scrape_from_tuple"
            in runtime_called_functions,

        "network_inventory_nonempty":
            len(
                eli_info.get(
                    "network_functions",
                    [],
                )
            )
            > 0,

        "transport_setup_inventory_nonempty":
            len(
                eli_info.get(
                    "transport_setup_functions",
                    [],
                )
            )
            > 0,

        "feature_markers_all_present":
            bool(
                markers
            )
            and all(
                markers.values()
            ),
    }

    for name, passed in validation.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    failures = [
        name
        for name, passed
        in validation.items()
        if not passed
    ]

    require(
        not failures,
        (
            "U3 evidence validation failures: "
            + repr(
                failures
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. CREATE NON-CLOSING EVIDENCE CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists: {CHECKPOINT}"
        )

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    sources = list(
        HASH_PATHS.values()
    )

    sources.extend(
        [
            SUMMARY_PATH,
            OUTPUT_PATH,
            Path(
                __file__
            ).resolve(),
        ]
    )

    unique_sources = []
    seen = set()

    for source in sources:
        resolved = source.resolve()

        if resolved in seen:
            continue

        seen.add(
            resolved
        )

        unique_sources.append(
            source
        )

    copied = []

    for source in unique_sources:
        target = copy_source(
            source,
            CHECKPOINT,
        )

        copied.append(
            {
                "source":
                    str(
                        source
                    ),

                "target":
                    str(
                        target
                    ),

                "sha256":
                    digest(
                        target
                    ),
            }
        )

    verification_failures = []

    for row in copied:
        source = Path(
            row[
                "source"
            ]
        )

        target = Path(
            row[
                "target"
            ]
        )

        if digest(
            source
        ) != digest(
            target
        ):
            verification_failures.append(
                str(
                    target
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

    manifest = {
        "phase":
            "P1-06U3",

        "status":
            "GREEN / EVIDENCE SEALED / NON-CLOSING",

        "scope":
            (
                "Source responsibility audit of existing EKB_rpc acquisition "
                "behavior. No new functionality and no product patch."
            ),

        "closure_decision":
            "DEFERRED UNTIL FULL EXCEL CELEX ACQUISITION",

        "why_non_closing":
            (
                "The full acquisition campaign over all CELEX rows in the Excel "
                "source remains the required real-world integration validation. "
                "Any real failure found there may reopen eli_scraper.py, "
                "rts_download.py, or another existing module."
            ),

        "u1_u2_harness_history": {
            "U1":
                (
                    "Harness defect: PHASE undefined; no product RED and no "
                    "production modification."
                ),

            "U2":
                (
                    "Harness defect: network_used assertion inverted and "
                    "requests.Response overclassified as network; no product RED "
                    "and no production modification."
                ),

            "U3":
                (
                    "Corrected harness: true HTTP calls separated from transport "
                    "setup/accessors; runtime caller heuristic explicitly "
                    "non-closing."
                ),
        },

        "runtime_candidate_callers": {
            "main.py":
                "eli_scraper.run",

            "modules/chunking.py":
                "eli_scraper.scrape_from_tuple",
        },

        "non_runtime_or_historical_candidates":
            [
                "chunking_before_p1_01b.py",
                "chunking_P1_01B_FINAL.py",
            ],

        "frozen_product_hashes": {
            "modules/eli_scraper.py":
                EXPECTED_HASHES[
                    "modules/eli_scraper.py"
                ],

            "modules/http_client.py":
                EXPECTED_HASHES[
                    "modules/http_client.py"
                ],

            "modules/rts_download.py":
                EXPECTED_HASHES[
                    "modules/rts_download.py"
                ],

            "modules/chunking.py":
                EXPECTED_HASHES[
                    "modules/chunking.py"
                ],
        },

        "parent_t_seals": {
            "MANIFEST.json":
                EXPECTED_HASHES[
                    "T/MANIFEST.json"
                ],

            "SHA256SUMS.txt":
                EXPECTED_HASHES[
                    "T/SHA256SUMS.txt"
                ],
        },

        "evidence_validation":
            validation,

        "copied_files":
            copied,

        "verification_failures":
            verification_failures,

        "contract_defined":
            False,

        "production_code_modified":
            False,

        "network_used":
            False,
    }

    manifest_path = (
        CHECKPOINT
        / "MANIFEST.json"
    )

    manifest_path.write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    sums_path = (
        CHECKPOINT
        / "SHA256SUMS.txt"
    )

    checkpoint_files = sorted(
        path
        for path
        in CHECKPOINT.rglob(
            "*"
        )
        if (
            path.is_file()
            and path.name
            != "SHA256SUMS.txt"
        )
    )

    sums_lines = [
        (
            f"{digest(path)}  "
            f"{path.relative_to(CHECKPOINT).as_posix()}"
        )
        for path
        in checkpoint_files
    ]

    sums_path.write_text(
        "\n".join(
            sums_lines
        )
        + "\n",
        encoding="utf-8",
    )

    print(
        "Checkpoint:",
        CHECKPOINT,
    )

    print(
        "Copied files:",
        len(
            copied
        ),
    )

    print(
        "Verification failures:",
        len(
            verification_failures
        ),
    )

    print(
        "MANIFEST.json SHA256:",
        digest(
            manifest_path
        ),
    )

    print(
        "SHA256SUMS.txt SHA256:",
        digest(
            sums_path
        ),
    )

    print()
    print("=" * 120)
    print("4. FINAL ASSERTIONS")
    print("=" * 120)

    final_checks = {
        "hash_gates_exact":
            (
                initial_hashes
                == EXPECTED_HASHES
                and final_hashes
                == EXPECTED_HASHES
            ),

        "u3_evidence_green":
            not failures,

        "runtime_callers_characterized":
            (
                validation[
                    "main_runtime_caller_found"
                ]
                and validation[
                    "chunking_runtime_caller_found"
                ]
                and validation[
                    "runtime_run_found"
                ]
                and validation[
                    "runtime_scrape_from_tuple_found"
                ]
            ),

        "feature_markers_all_present":
            validation[
                "feature_markers_all_present"
            ],

        "checkpoint_verification_failures_0":
            verification_failures
            == [],

        "closure_explicitly_deferred":
            validation[
                "closure_deferred"
            ],

        "no_product_patch_required":
            True,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    failing_checks = [
        name
        for name, passed
        in final_checks.items()
        if not passed
    ]

    for name, passed in final_checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing_checks,
    )

    print(
        "Overall P1-06U3 evidence checkpoint:",
        (
            "GREEN"
            if not failing_checks
            else "RED"
        ),
    )

    if not failing_checks:
        print(
            "P1-06U3 SOURCE RESPONSIBILITY AUDIT: "
            "GREEN / EVIDENCE SEALED / NON-CLOSING"
        )

    print(
        "P1-06 closure decision: "
        "DEFERRED UNTIL FULL EXCEL CELEX ACQUISITION"
    )

    print(
        "Production patch required:",
        False,
    )

    print(
        "Production code modified:",
        False,
    )

    print(
        "Network used:",
        False,
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if not failing_checks
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
