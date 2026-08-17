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
    / "p1_06x3_per_format_fallback_post_patch_green_20260816"
)

X2_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x2_per_format_fallback_clean_red_pre_patch_20260816"
)

SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x3"
    / "per_format_fallback_post_patch_regression.json"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "b8407ca79cdb27af6f32ad87bc7e0b249aa38da63556eb014e761ee909c04004",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/apply_p1_06x3_per_format_fallback_patch.py":
        "9428ae9541234c5813fb99a0e275f170f9ee9a8a0a6ff856a827c1f9c0baa664",

    "tests_manual/apply_p1_06x3_v2_per_format_fallback_patch.py":
        "adca02e8d97c0a25078228470af6f4ee8f4961d8f9e2f5f79bb34cf005947f24",

    "tests_manual/test_p1_06x3_post_patch_per_format_fallback_regression.py":
        "9e92e8a567eac65b46021758f9930fef1565899988133e915f3b8d13a51666e0",

    "X2/MANIFEST.json":
        "91cc2a01e4f16d67d42073a5464694e18a3245619f4f970dca79ed81cb8c1a37",

    "X2/SHA256SUMS.txt":
        "c283f1cbcc50a1c6506271722d9ea509512f2c4b57ede3fb09d0cd2aba3f50c2",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/apply_p1_06x3_per_format_fallback_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06x3_per_format_fallback_patch.py",

    "tests_manual/apply_p1_06x3_v2_per_format_fallback_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06x3_v2_per_format_fallback_patch.py",

    "tests_manual/test_p1_06x3_post_patch_per_format_fallback_regression.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x3_post_patch_per_format_fallback_regression.py",

    "X2/MANIFEST.json":
        X2_CHECKPOINT / "MANIFEST.json",

    "X2/SHA256SUMS.txt":
        X2_CHECKPOINT / "SHA256SUMS.txt",
}

EVIDENCE_FILES = [
    ROOT / "apply_p1_06x3_output.txt",
    ROOT / "apply_p1_06x3_v2_output.txt",
    ROOT / "test_p1_06x3_output.txt",
    SUMMARY,
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def copy_source(source: Path) -> dict[str, Any]:
    relative = source.relative_to(ROOT)
    target = CHECKPOINT / relative

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copy2(
        source,
        target,
    )

    return {
        "source":
            str(source),

        "target":
            str(target),

        "sha256":
            digest(target),

        "size_bytes":
            target.stat().st_size,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X3 PER-FORMAT FALLBACK POST-PATCH GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + X2 PRE-PATCH SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(path)
        initial_hashes[name] = actual
        passed = actual == expected

        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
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
    print("2. VALIDATE X3 POST-PATCH BEHAVIORAL EVIDENCE")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

    summary = load_json(
        SUMMARY
    )

    checks = (
        summary.get(
            "checks"
        )
        or {}
    )

    cases = (
        summary.get(
            "cases"
        )
        or {}
    )

    failed_pdf = (
        cases.get(
            "failed_pdf_manifestation"
        )
        or {}
    )

    all_ok = (
        cases.get(
            "all_manifestations_ok"
        )
        or {}
    )

    absent_pdf = (
        cases.get(
            "pdf_absent_from_notice"
        )
        or {}
    )

    no_manifestations = (
        cases.get(
            "no_manifestations"
        )
        or {}
    )

    targeted_helper = (
        summary.get(
            "targeted_fallback_helper"
        )
        or {}
    )

    evidence_checks = {
        "phase_exact":
            summary.get(
                "phase"
            )
            == "P1-06X3-POSTPATCH",

        "status_green":
            summary.get(
                "status"
            )
            == "GREEN",

        "overall_green_true":
            summary.get(
                "overall_green"
            )
            is True,

        "failing_checks_empty":
            (
                summary.get(
                    "failing_checks"
                )
                or []
            )
            == [],

        "all_behavioral_checks_true":
            bool(checks)
            and all(
                value is True
                for value in checks.values()
            ),

        "failed_pdf_manifestation_recovered":
            (
                failed_pdf.get(
                    "pdf_count"
                )
                == 1
                and failed_pdf.get(
                    "direct_pdf_called"
                )
                is True
                and failed_pdf.get(
                    "direct_html_called"
                )
                is False
                and failed_pdf.get(
                    "direct_xml_call_count"
                )
                == 1
            ),

        "all_manifestations_ok_no_fallback":
            (
                all_ok.get(
                    "pdf_count"
                )
                == 1
                and all_ok.get(
                    "html_count"
                )
                == 1
                and all_ok.get(
                    "xml_count"
                )
                == 1
                and all_ok.get(
                    "direct_pdf_called"
                )
                is False
                and all_ok.get(
                    "direct_html_called"
                )
                is False
                and all_ok.get(
                    "direct_xml_call_count"
                )
                == 1
            ),

        "absent_pdf_completed_only":
            (
                absent_pdf.get(
                    "pdf_count"
                )
                == 1
                and absent_pdf.get(
                    "direct_pdf_called"
                )
                is True
                and absent_pdf.get(
                    "direct_html_called"
                )
                is False
                and absent_pdf.get(
                    "direct_xml_call_count"
                )
                == 1
            ),

        "legacy_global_fallback_preserved":
            (
                no_manifestations.get(
                    "pdf_count"
                )
                == 1
                and no_manifestations.get(
                    "html_count"
                )
                == 1
                and no_manifestations.get(
                    "xml_count"
                )
                == 1
                and no_manifestations.get(
                    "direct_pdf_called"
                )
                is True
                and no_manifestations.get(
                    "direct_html_called"
                )
                is True
                and no_manifestations.get(
                    "direct_xml_call_count"
                )
                == 2
            ),

        "targeted_helper_pdf_only":
            (
                targeted_helper.get(
                    "result"
                )
                == {
                    "pdf":
                        1,

                    "html":
                        0,

                    "xml":
                        0,
                }
                and targeted_helper.get(
                    "pdf_count"
                )
                == 1
                and targeted_helper.get(
                    "html_count"
                )
                == 0
                and targeted_helper.get(
                    "xml_count"
                )
                == 0
            ),

        "production_unmodified_by_regression":
            summary.get(
                "production_code_modified_by_test"
            )
            is False,

        "external_network_unused":
            summary.get(
                "external_network_used"
            )
            is False,

        "postpatch_hash_exact":
            summary.get(
                "postpatch_eli_sha256"
            )
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],
    }

    evidence_failures = [
        name
        for name, passed
        in evidence_checks.items()
        if not passed
    ]

    for name, passed in evidence_checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    if evidence_failures:
        raise RuntimeError(
            "X3 evidence validation failures: "
            + repr(
                evidence_failures
            )
        )

    print()
    print("=" * 120)
    print("3. REQUIRED EVIDENCE FILES")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        print(
            f"{path.relative_to(ROOT)} => PASS"
        )
        print(
            "  SHA256:",
            digest(path),
        )
        print(
            "  Size:",
            path.stat().st_size,
        )

    print()
    print("=" * 120)
    print("4. CREATE POST-PATCH GREEN CHECKPOINT")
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
        EVIDENCE_FILES
    )
    sources.append(
        Path(__file__).resolve()
    )

    unique_sources: list[Path] = []
    seen: set[Path] = set()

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

    copied = [
        copy_source(
            source
        )
        for source in unique_sources
    ]

    verification_failures: list[str] = []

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

        if digest(source) != digest(target):
            verification_failures.append(
                str(
                    target
                )
            )

    final_hashes = {
        name:
            digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    manifest = {
        "phase":
            "P1-06X3",

        "status":
            (
                "GREEN / PER-FORMAT FALLBACK PATCH "
                "APPLIED AND OFFLINE REGRESSION PASSED"
            ),

        "production_baseline": {
            "eli_scraper_sha256":
                EXPECTED_HASHES[
                    "modules/eli_scraper.py"
                ],

            "http_client_sha256":
                EXPECTED_HASHES[
                    "modules/http_client.py"
                ],

            "rts_download_sha256":
                EXPECTED_HASHES[
                    "modules/rts_download.py"
                ],
        },

        "defect_fixed": {
            "class":
                (
                    "manifestation-format failure without "
                    "per-format CELEX fallback"
                ),

            "behavior":
                (
                    "After manifestation downloads, only formats "
                    "whose successful count is zero are completed "
                    "through the existing direct CELEX fallback."
                ),

            "successful_manifestation_formats_preserved":
                True,

            "missing_manifestation_format_completed":
                True,

            "failed_manifestation_format_completed":
                True,

            "legacy_global_fallback_preserved":
                True,

            "celex_specific_logic":
                False,
        },

        "evidence_checks":
            evidence_checks,

        "copied_files":
            copied,

        "verification_failures":
            verification_failures,

        "hashes_before_checkpoint":
            initial_hashes,

        "hashes_after_checkpoint":
            final_hashes,

        "production_code_modified_by_checkpoint":
            False,

        "external_network_used_by_checkpoint":
            False,

        "next_phase":
            (
                "Real-network isolated retest of 32014R0526. "
                "Expected result: SUCCESS with pdf >= 1 while "
                "HTML/XML/RDF remain available."
            ),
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
        newline="\n",
    )

    sums_path = (
        CHECKPOINT
        / "SHA256SUMS.txt"
    )

    checkpoint_files = sorted(
        path
        for path in CHECKPOINT.rglob(
            "*"
        )
        if path.is_file()
        and path.name
        != "SHA256SUMS.txt"
    )

    sums_path.write_text(
        "\n".join(
            (
                f"{digest(path)}  "
                f"{path.relative_to(CHECKPOINT).as_posix()}"
            )
            for path in checkpoint_files
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print(
        "Checkpoint:",
        CHECKPOINT,
    )
    print(
        "Copied files:",
        len(copied),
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
    print("5. FINAL ASSERTIONS")
    print("=" * 120)

    final_checks = {
        "all_hash_gates_exact":
            initial_hashes
            == EXPECTED_HASHES
            and final_hashes
            == EXPECTED_HASHES,

        "x3_behavioral_evidence_exact":
            evidence_failures
            == [],

        "checkpoint_copy_verification_0":
            verification_failures
            == [],

        "eli_scraper_postpatch_exact":
            final_hashes[
                "modules/eli_scraper.py"
            ]
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "http_client_still_frozen":
            final_hashes[
                "modules/http_client.py"
            ]
            == EXPECTED_HASHES[
                "modules/http_client.py"
            ],

        "rts_download_still_frozen":
            final_hashes[
                "modules/rts_download.py"
            ]
            == EXPECTED_HASHES[
                "modules/rts_download.py"
            ],

        "production_code_unmodified_by_checkpoint":
            True,

        "network_not_used_by_checkpoint":
            True,
    }

    failing = [
        name
        for name, passed
        in final_checks.items()
        if not passed
    ]

    for name, passed in final_checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06X3 post-patch green checkpoint:",
        "GREEN"
        if not failing
        else "RED",
    )

    if not failing:
        print(
            "P1-06X3 PER-FORMAT FALLBACK FIX: "
            "GREEN / SEALED / READY FOR REAL 32014R0526 RETEST"
        )

    print(
        "Production code modified by checkpoint:",
        False,
    )
    print(
        "Network used by checkpoint:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
