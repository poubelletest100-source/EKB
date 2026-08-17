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
    / "p1_06r_crr_original_pdfa2a_anomaly_resolved_green_20260816"
)

Q_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06q_identity_redirect_language_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        "230140af29012f43e4563643b8d62214f42ff3d2660d0a7277ea1a65161c9421",

    "tests_manual/test_p1_06r_crr_original_pdfa2a_manifestation_anatomy.py":
        "67b3b27d0aa6ac094df411fe7f50b2827e9c582280844490a2a89b5c798584e0",

    "tests_manual/test_p1_06r2_production_faithful_manifestation_parser_anatomy.py":
        "6b32604845859651589688ed0267ff5bc03e11b14e1cdd24427a3fac2dc5ca2e",

    "Q/MANIFEST.json":
        "03bda17dbad2eb9ad3c4d914df939ac496232b999493797305be8bb12098728d",

    "Q/SHA256SUMS.txt":
        "500a762ab54e46bc429530511b65c5d47a938ac1fbecd7880077604bd90a098b",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p2_real_eurlex_manifestation_type_anatomy.py",

    "tests_manual/test_p1_06r_crr_original_pdfa2a_manifestation_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06r_crr_original_pdfa2a_manifestation_anatomy.py",

    "tests_manual/test_p1_06r2_production_faithful_manifestation_parser_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06r2_production_faithful_manifestation_parser_anatomy.py",

    "Q/MANIFEST.json":
        Q_CHECKPOINT / "MANIFEST.json",

    "Q/SHA256SUMS.txt":
        Q_CHECKPOINT / "SHA256SUMS.txt",
}


SUMMARY_PATHS = {
    "R":
        ROOT
        / "tests_manual"
        / "test_p1_06r"
        / "crr_original_pdfa2a_manifestation_anatomy.json",

    "R2":
        ROOT
        / "tests_manual"
        / "test_p1_06r2"
        / "production_faithful_manifestation_parser_anatomy.json",
}


OUTPUT_PATHS = [
    ROOT / "test_p1_06r_output.txt",
    ROOT / "test_p1_06r2_output.txt",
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


def type_row(
    summary: dict[str, Any],
    probe_name: str,
    manifest_type: str,
) -> dict[str, Any]:
    return (
        summary[
            "cross_probe_comparison"
        ][
            probe_name
        ][
            manifest_type
        ]
    )


def validate_r(summary: dict[str, Any]) -> dict[str, bool]:
    return {
        "phase_r":
            summary.get(
                "phase"
            )
            == "P1-06R",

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

        "network_true":
            summary.get(
                "network_used"
            )
            is True,
    }


def validate_r2(summary: dict[str, Any]) -> dict[str, bool]:
    checks = summary.get(
        "checks",
        {},
    )

    probes = {
        row[
            "name"
        ]:
            row
        for row in summary.get(
            "probes",
            [],
        )
    }

    crr = probes[
        "crr_original"
    ][
        "oracle_exact"
    ]

    crr_cons = probes[
        "crr_consolidated"
    ][
        "oracle_exact"
    ]

    dora = probes[
        "dora_original"
    ][
        "oracle_exact"
    ]

    crr_pdfa2a = type_row(
        summary,
        "crr_original",
        "pdfa2a",
    )

    cons_pdfa2a = type_row(
        summary,
        "crr_consolidated",
        "pdfa2a",
    )

    dora_pdfa2a = type_row(
        summary,
        "dora_original",
        "pdfa2a",
    )

    return {
        "phase_r2":
            summary.get(
                "phase"
            )
            == "P1-06R2",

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

        "production_lxml_path_confirmed":
            checks.get(
                "source_confirms_production_lxml_parser"
            )
            is True,

        "xml_control_explains_r_zero":
            checks.get(
                "xml_control_explains_R_zero"
            )
            is True,

        "crr_raw_total_472":
            crr.get(
                "total_manifestation_elements"
            )
            == 472,

        "crr_raw_counts_exact":
            {
                key:
                    value[
                        "manifestation_count"
                    ]
                for key, value
                in crr[
                    "type_summary"
                ].items()
            }
            == {
                "fmx4": 156,
                "pdfa1a": 59,
                "pdfa2a": 94,
                "print": 26,
                "xhtml": 136,
                "xhtml5": 1,
            },

        "crr_consolidated_raw_total_75":
            crr_cons.get(
                "total_manifestation_elements"
            )
            == 75,

        "crr_consolidated_raw_counts_exact":
            {
                key:
                    value[
                        "manifestation_count"
                    ]
                for key, value
                in crr_cons[
                    "type_summary"
                ].items()
            }
            == {
                "fmx4": 25,
                "pdfa2a": 25,
                "xhtml": 25,
            },

        "dora_raw_total_134":
            dora.get(
                "total_manifestation_elements"
            )
            == 134,

        "dora_raw_counts_exact":
            {
                key:
                    value[
                        "manifestation_count"
                    ]
                for key, value
                in dora[
                    "type_summary"
                ].items()
            }
            == {
                "fmx4": 45,
                "pdfa2a": 44,
                "xhtml": 44,
                "xhtml5": 1,
            },

        "crr_original_pdfa2a_94_declared":
            crr_pdfa2a[
                "oracle_manifestation_count"
            ]
            == 94,

        "crr_original_pdfa2a_zero_with_items":
            crr_pdfa2a[
                "oracle_manifestations_with_item_urls"
            ]
            == 0,

        "crr_original_pdfa2a_zero_item_urls":
            crr_pdfa2a[
                "oracle_total_item_urls"
            ]
            == 0,

        "crr_original_pdfa2a_runtime_absent":
            crr_pdfa2a[
                "runtime_present"
            ]
            is False,

        "consolidated_pdfa2a_has_item_and_runtime":
            (
                cons_pdfa2a[
                    "oracle_manifestations_with_item_urls"
                ]
                == 1
                and cons_pdfa2a[
                    "oracle_total_item_urls"
                ]
                > 0
                and cons_pdfa2a[
                    "runtime_present"
                ]
                is True
            ),

        "dora_pdfa2a_has_item_and_runtime":
            (
                dora_pdfa2a[
                    "oracle_manifestations_with_item_urls"
                ]
                == 1
                and dora_pdfa2a[
                    "oracle_total_item_urls"
                ]
                > 0
                and dora_pdfa2a[
                    "runtime_present"
                ]
                is True
            ),

        "r_harness_classified_no_product_red":
            (
                summary.get(
                    "r_harness_diagnosis",
                    {},
                )
                .get(
                    "classification"
                )
                == "HARNESS DEFECT ONLY - NO PRODUCT RED"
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

    target = checkpoint_root / relative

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
        "P1-06R CRR ORIGINAL pdfa2a ANOMALY RESOLUTION FINAL GREEN CHECKPOINT"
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
            actual == expected
        )

        print(
            name,
            "=>",
            "PASS"
            if passed
            else "FAIL",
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
    print("2. LOAD + VALIDATE R EVIDENCE")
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
        "R":
            validate_r(
                summaries[
                    "R"
                ]
            ),

        "R2":
            validate_r2(
                summaries[
                    "R2"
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
    print("3. CREATE CHECKPOINT")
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
            "P1-06R",

        "status":
            "CLOSED / GREEN / FROZEN",

        "scope":
            (
                "Resolution of the CRR-original pdfa2a manifestation anomaly. "
                "The notice declares 94 pdfa2a MANIFESTATION elements, but none "
                "contains a downloadable MANIFESTATION_HAS_ITEM/SAMEAS/VALUE. "
                "Runtime absence is therefore expected and is not a product RED."
            ),

        "facts": {
            "crr_original_raw_manifestations":
                472,

            "crr_original_raw_pdfa2a":
                94,

            "crr_original_pdfa2a_with_item_urls":
                0,

            "crr_original_pdfa2a_total_item_urls":
                0,

            "crr_original_runtime_pdfa2a_present":
                False,

            "crr_consolidated_raw_pdfa2a":
                25,

            "crr_consolidated_pdfa2a_with_item_urls":
                1,

            "crr_consolidated_runtime_pdfa2a_present":
                True,

            "dora_original_raw_pdfa2a":
                44,

            "dora_original_pdfa2a_with_item_urls":
                1,

            "dora_original_runtime_pdfa2a_present":
                True,
        },

        "r_harness_history": {
            "classification":
                "HARNESS DEFECT ONLY - NO PRODUCT RED",

            "parser_mode_error":
                (
                    "R used BeautifulSoup(content, 'xml'), while production uses "
                    "BeautifulSoup(notice_response.content, 'lxml')."
                ),

            "independent_oracle_error":
                (
                    "R counted ancestors carrying descendant manifestation-type "
                    "content rather than exact MANIFESTATION elements."
                ),
        },

        "technical_debt": {
            "XMLParsedAsHTMLWarning":
                (
                    "Still present because production intentionally parses the XML "
                    "notice with BeautifulSoup(..., 'lxml'). Not implicated in the "
                    "resolved pdfa2a anomaly; retained as separate debt."
                ),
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

        "all_r_evidence_validated":
            not evidence_failures,

        "r_harness_defect_only":
            validations[
                "R2"
            ][
                "r_harness_classified_no_product_red"
            ],

        "crr_raw_manifestation_counts_exact":
            (
                validations[
                    "R2"
                ][
                    "crr_raw_total_472"
                ]
                and validations[
                    "R2"
                ][
                    "crr_raw_counts_exact"
                ]
            ),

        "crr_pdfa2a_94_but_zero_downloadable_items":
            (
                validations[
                    "R2"
                ][
                    "crr_original_pdfa2a_94_declared"
                ]
                and validations[
                    "R2"
                ][
                    "crr_original_pdfa2a_zero_with_items"
                ]
                and validations[
                    "R2"
                ][
                    "crr_original_pdfa2a_zero_item_urls"
                ]
            ),

        "crr_runtime_absence_is_consistent":
            validations[
                "R2"
            ][
                "crr_original_pdfa2a_runtime_absent"
            ],

        "consolidated_pdfa2a_available_and_parsed":
            validations[
                "R2"
            ][
                "consolidated_pdfa2a_has_item_and_runtime"
            ],

        "dora_pdfa2a_available_and_parsed":
            validations[
                "R2"
            ][
                "dora_pdfa2a_has_item_and_runtime"
            ],

        "checkpoint_verification_failures_0":
            verification_failures
            == [],

        "eli_scraper_hash_exact":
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
        "Overall P1-06R final checkpoint:",
        (
            "GREEN"
            if not failing_checks
            else "RED"
        ),
    )

    if not failing_checks:
        print(
            "P1-06R CRR ORIGINAL pdfa2a ANOMALY: "
            "RESOLVED / CLOSED / GREEN / FROZEN"
        )

    print(
        "P1-06 OVERALL: IN PROGRESS"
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
