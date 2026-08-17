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
    / "p1_06s4_public_tristate_in_force_clean_red_pre_patch_20260816"
)

R_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06r_crr_original_pdfa2a_anomaly_resolved_green_20260816"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",

    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/legal_references.py":
        "8b0aaaf1a3618c61331f33266bcca90d6dd2954a8a36cc0c1fdb02af9d9a53a8",

    "tests_manual/test_p1_06s_in_force_public_private_tristate_source_anatomy.py":
        "82610a46c0059b2cf9278ee0263db3665e48141036764e97feaf7e1e4c23a5b7",

    "tests_manual/test_p1_06s2_real_in_force_metadata_public_private_anatomy.py":
        "b7c45260dcfbdd28776cd46f40efb9a012c74b283ae14954ed5dd77f774951c3",

    "tests_manual/test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py":
        "d285ba8a13bec757c0f44773fbc7d12016aeaed744e9530316d53be038dda675",

    "tests_manual/test_p1_06s4_public_tristate_in_force_status_clean_red.py":
        "0315f173c1cc4f22c4d960ce8afe897dbea9027b5d09fc977d3416b79a912de5",

    "R/MANIFEST.json":
        "e0bb6ec830cbe0f572230a1ae77b1d2d465f74c60e7463c7fff8bb7d039378e6",

    "R/SHA256SUMS.txt":
        "62888763adc176e56fb2a4528ea3bd5007ae5c983a1b3047c07c503f93e543a0",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",

    "config.py":
        ROOT / "config.py",

    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",

    "modules/legal_addresses.py":
        ROOT / "modules" / "legal_addresses.py",

    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "modules/legal_references.py":
        ROOT / "modules" / "legal_references.py",

    "tests_manual/test_p1_06s_in_force_public_private_tristate_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s_in_force_public_private_tristate_source_anatomy.py",

    "tests_manual/test_p1_06s2_real_in_force_metadata_public_private_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s2_real_in_force_metadata_public_private_anatomy.py",

    "tests_manual/test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py",

    "tests_manual/test_p1_06s4_public_tristate_in_force_status_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s4_public_tristate_in_force_status_clean_red.py",

    "R/MANIFEST.json":
        R_CHECKPOINT / "MANIFEST.json",

    "R/SHA256SUMS.txt":
        R_CHECKPOINT / "SHA256SUMS.txt",
}


SUMMARY_PATHS = {
    "S":
        ROOT
        / "tests_manual"
        / "test_p1_06s"
        / "in_force_public_private_tristate_source_anatomy.json",

    "S2":
        ROOT
        / "tests_manual"
        / "test_p1_06s2"
        / "real_in_force_metadata_public_private_anatomy.json",

    "S3":
        ROOT
        / "tests_manual"
        / "test_p1_06s3"
        / "controlled_unknown_public_private_in_force_anatomy.json",

    "S4":
        ROOT
        / "tests_manual"
        / "test_p1_06s4"
        / "public_tristate_in_force_status_clean_red.json",
}


OUTPUT_PATHS = [
    ROOT / "test_p1_06s_output.txt",
    ROOT / "test_p1_06s2_output.txt",
    ROOT / "test_p1_06s3_output.txt",
    ROOT / "test_p1_06s4_output.txt",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8",
        )
    )


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(
            message
        )


def validate_s(summary: dict[str, Any]) -> dict[str, bool]:
    return {
        "phase_s":
            summary.get(
                "phase"
            )
            == "P1-06S",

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
    }


def validate_s2(summary: dict[str, Any]) -> dict[str, bool]:
    observations = summary.get(
        "observations",
        {},
    )

    return {
        "phase_s2":
            summary.get(
                "phase"
            )
            == "P1-06S2",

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

        "three_real_pages":
            observations.get(
                "successful_real_page_count"
            )
            == 3,

        "two_explicit_meta_pages":
            observations.get(
                "explicit_in_force_meta_page_count"
            )
            == 2,

        "no_multiple_meta_observed":
            observations.get(
                "multiple_in_force_meta_page_count"
            )
            == 0,

        "real_values_exact":
            set(
                observations.get(
                    "observed_meta_selected_values",
                    [],
                )
            )
            == {
                "http://data.europa.eu/eli/ontology#InForce-inForce",
                "http://data.europa.eu/eli/ontology#InForce-notInForce",
            },

        "crr_public_private_true":
            (
                observations.get(
                    "crr_public"
                )
                is True
                and observations.get(
                    "crr_private_confirmed"
                )
                is True
            ),

        "dora_public_private_true":
            (
                observations.get(
                    "dora_public"
                )
                is True
                and observations.get(
                    "dora_private_confirmed"
                )
                is True
            ),

        "repealed_public_private_false":
            (
                observations.get(
                    "repealed_public"
                )
                is False
                and observations.get(
                    "repealed_private_confirmed"
                )
                is False
            ),

        "contract_not_defined":
            summary.get(
                "contract_defined"
            )
            is False,

        "production_unmodified":
            summary.get(
                "production_code_modified"
            )
            is False,

        "network_true":
            summary.get(
                "network_used"
            )
            is True,
    }


def validate_s3(summary: dict[str, Any]) -> dict[str, bool]:
    observations = summary.get(
        "observations",
        {},
    )

    divergence = observations.get(
        "public_private_divergence_cases",
        [],
    )

    checks = summary.get(
        "checks",
        {},
    )

    return {
        "phase_s3":
            summary.get(
                "phase"
            )
            == "P1-06S3",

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

        "twelve_cases":
            observations.get(
                "case_count"
            )
            == 12,

        "all_public_expectations":
            observations.get(
                "all_public_expectations_met"
            )
            is True,

        "all_private_expectations":
            observations.get(
                "all_private_expectations_met"
            )
            is True,

        "divergence_cases_exact":
            divergence
            == [
                "oj_unknown_missing_meta",
                "dated_missing_meta_oj_missing_meta",
                "dated_missing_meta_oj_http_503",
            ],

        "undated_unknown_public_true_private_false":
            checks.get(
                "undated_unknown_public_true_private_false"
            )
            is True,

        "dated_unknown_public_true_private_false":
            checks.get(
                "dated_unknown_after_oj_unknown_public_true_private_false"
            )
            is True,

        "multiple_meta_characterized_only":
            checks.get(
                "multiple_meta_first_match_semantics_characterized"
            )
            is True,

        "contract_not_defined":
            summary.get(
                "contract_defined"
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
    }


def validate_s4(summary: dict[str, Any]) -> dict[str, bool]:
    checks = summary.get(
        "checks",
        {},
    )

    intended = [
        "tri_state_enum_contract_present",
        "tri_state_public_resolver_present",
    ]

    return {
        "phase_s4":
            summary.get(
                "phase"
            )
            == "P1-06S4",

        "contract_defined":
            summary.get(
                "contract_defined"
            )
            is True,

        "clean_red_true":
            summary.get(
                "clean_red"
            )
            is True,

        "intended_failures_exact":
            summary.get(
                "intended_failures"
            )
            == intended,

        "failing_checks_exact":
            summary.get(
                "failing_checks"
            )
            == intended,

        "unexpected_failures_empty":
            summary.get(
                "unexpected_failures"
            )
            == [],

        "missing_intended_failures_empty":
            summary.get(
                "missing_intended_failures"
            )
            == [],

        "existing_bool_controls_green":
            checks.get(
                "all_existing_bool_controls_green"
            )
            is True,

        "enum_is_only_missing_capability_1":
            checks.get(
                "tri_state_enum_contract_present"
            )
            is False,

        "resolver_is_only_missing_capability_2":
            checks.get(
                "tri_state_public_resolver_present"
            )
            is False,

        "hashes_unchanged":
            checks.get(
                "frozen_hashes_unchanged"
            )
            is True,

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
    }


def copy_source(
    source: Path,
    checkpoint_root: Path,
) -> Path:
    try:
        relative = source.relative_to(
            ROOT
        )
    except ValueError:
        relative = Path(
            source.name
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
        "P1-06S4 PUBLIC TRI-STATE IN-FORCE CLEAN RED PRE-PATCH CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH GATES")
    print("=" * 120)

    initial_hashes = {}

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
            name,
            "=>",
            (
                "PASS"
                if passed
                else "FAIL"
            ),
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
    print("2. LOAD + VALIDATE S EVIDENCE")
    print("=" * 120)

    summaries = {}

    for name, path in SUMMARY_PATHS.items():
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        summaries[
            name
        ] = load_json(
            path
        )

        print(
            name,
            "summary => FOUND"
        )

    validations = {
        "S":
            validate_s(
                summaries[
                    "S"
                ]
            ),

        "S2":
            validate_s2(
                summaries[
                    "S2"
                ]
            ),

        "S3":
            validate_s3(
                summaries[
                    "S3"
                ]
            ),

        "S4":
            validate_s4(
                summaries[
                    "S4"
                ]
            ),
    }

    for phase, rows in validations.items():
        print()
        print(
            f"--- {phase} ---"
        )

        for name, passed in rows.items():
            print(
                f"{name} => "
                + (
                    "PASS"
                    if passed
                    else "FAIL"
                )
            )

    evidence_failures = [
        f"{phase}.{name}"
        for phase, rows
        in validations.items()
        for name, passed
        in rows.items()
        if not passed
    ]

    require(
        not evidence_failures,
        (
            "Evidence validation failures: "
            + repr(
                evidence_failures
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. CREATE PRE-PATCH CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists: {CHECKPOINT}"
        )

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    sources: list[Path] = []

    sources.extend(
        HASH_PATHS.values()
    )

    sources.extend(
        SUMMARY_PATHS.values()
    )

    for path in OUTPUT_PATHS:
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        sources.append(
            path
        )

    sources.append(
        Path(
            __file__
        ).resolve()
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
            "P1-06S4",

        "status":
            "CLEAN RED / PRE-PATCH / SEALED",

        "scope":
            (
                "Additive public tri-state legal in-force status API. "
                "Historical is_in_force_eli() bool semantics and private "
                "_is_in_force_eli_confirmed() ranking semantics are frozen."
            ),

        "contract": {
            "enum":
                {
                    "name":
                        "InForceStatus",

                    "members":
                        {
                            "TRUE":
                                "true",

                            "FALSE":
                                "false",

                            "UNKNOWN":
                                "unknown",
                        },
                },

            "resolver":
                "get_in_force_status_eli",

            "resolver_semantics":
                {
                    "explicit_true":
                        "TRUE",

                    "explicit_false":
                        "FALSE",

                    "missing_or_unrecognized_status":
                        "UNKNOWN",

                    "dated_missing_with_oj_true":
                        "TRUE",

                    "dated_missing_with_oj_false":
                        "FALSE",

                    "dated_missing_with_oj_missing":
                        "UNKNOWN",

                    "transport_failure":
                        "propagate requests.RequestException",

                    "multiple_meta_precedence":
                        "OUT OF SCOPE / NOT DEFINED",
                },

            "compatibility":
                {
                    "is_in_force_eli":
                        "MUST remain behaviorally unchanged",

                    "_is_in_force_eli_confirmed":
                        "MUST remain behaviorally unchanged",
                },
        },

        "clean_red": {
            "intended_failures":
                [
                    "tri_state_enum_contract_present",
                    "tri_state_public_resolver_present",
                ],

            "unexpected_failures":
                [],

            "product_red":
                True,
        },

        "frozen_product_hashes": {
            key: value
            for key, value
            in EXPECTED_HASHES.items()
            if key.startswith(
                (
                    "main.py",
                    "config.py",
                    "modules/",
                )
            )
        },

        "evidence_validations":
            validations,

        "copied_files":
            copied,

        "verification_failures":
            verification_failures,

        "production_code_modified":
            False,

        "network_used_by_checkpoint":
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

        "all_s_evidence_validated":
            not evidence_failures,

        "s4_contract_defined":
            validations[
                "S4"
            ][
                "contract_defined"
            ],

        "s4_clean_red_true":
            validations[
                "S4"
            ][
                "clean_red_true"
            ],

        "s4_only_two_intended_failures":
            (
                validations[
                    "S4"
                ][
                    "intended_failures_exact"
                ]
                and validations[
                    "S4"
                ][
                    "failing_checks_exact"
                ]
                and validations[
                    "S4"
                ][
                    "unexpected_failures_empty"
                ]
                and validations[
                    "S4"
                ][
                    "missing_intended_failures_empty"
                ]
            ),

        "historical_bool_controls_green":
            validations[
                "S4"
            ][
                "existing_bool_controls_green"
            ],

        "s3_unknown_semantics_proven":
            (
                validations[
                    "S3"
                ][
                    "undated_unknown_public_true_private_false"
                ]
                and validations[
                    "S3"
                ][
                    "dated_unknown_public_true_private_false"
                ]
            ),

        "s2_real_true_false_values_proven":
            validations[
                "S2"
            ][
                "real_values_exact"
            ],

        "multiple_meta_precedence_not_promoted_to_contract":
            (
                validations[
                    "S2"
                ][
                    "no_multiple_meta_observed"
                ]
                and validations[
                    "S3"
                ][
                    "multiple_meta_characterized_only"
                ]
            ),

        "checkpoint_verification_failures_0":
            verification_failures
            == [],

        "eli_scraper_pre_patch_hash_exact":
            final_hashes[
                "modules/eli_scraper.py"
            ]
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "http_client_hash_exact":
            final_hashes[
                "modules/http_client.py"
            ]
            == EXPECTED_HASHES[
                "modules/http_client.py"
            ],

        "production_code_unmodified":
            True,

        "network_not_used_by_checkpoint":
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
        "Overall P1-06S4 pre-patch checkpoint:",
        (
            "GREEN"
            if not failing_checks
            else "RED"
        ),
    )

    if not failing_checks:
        print(
            "P1-06S4 PUBLIC TRI-STATE PATCH GATE: READY"
        )

    print(
        "Production code modified:",
        False,
    )

    print(
        "Network used by checkpoint:",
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
