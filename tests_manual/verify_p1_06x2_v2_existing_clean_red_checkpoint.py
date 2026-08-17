from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x2_per_format_fallback_clean_red_pre_patch_20260816"
)

EXPECTED = {
    "current_eli":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "current_http":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "current_rts":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "v1_checkpoint_script":
        "050f5e56443d68fc4e42781890eec96eb4145cc8d231a79edb881ad67f5e0da7",

    "checkpoint_manifest":
        "91cc2a01e4f16d67d42073a5464694e18a3245619f4f970dca79ed81cb8c1a37",

    "checkpoint_sums":
        "c283f1cbcc50a1c6506271722d9ea509512f2c4b57ede3fb09d0cd2aba3f50c2",
}

PATHS = {
    "current_eli":
        ROOT / "modules" / "eli_scraper.py",

    "current_http":
        ROOT / "modules" / "http_client.py",

    "current_rts":
        ROOT / "modules" / "rts_download.py",

    "v1_checkpoint_script":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06x2_per_format_fallback_clean_red_pre_patch.py",

    "checkpoint_manifest":
        CHECKPOINT / "MANIFEST.json",

    "checkpoint_sums":
        CHECKPOINT / "SHA256SUMS.txt",
}

CHECKPOINT_X2_SUMMARY = (
    CHECKPOINT
    / "tests_manual"
    / "test_p1_06x2"
    / "per_format_fallback_clean_red.json"
)

CHECKPOINT_ELI = (
    CHECKPOINT
    / "modules"
    / "eli_scraper.py"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def verify_sums_file() -> tuple[int, list[str]]:
    sums_path = CHECKPOINT / "SHA256SUMS.txt"

    lines = [
        line.strip()
        for line in sums_path.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]

    failures: list[str] = []

    for line in lines:
        try:
            expected_hash, relative = line.split(
                "  ",
                1,
            )
        except ValueError:
            failures.append(
                f"Malformed SHA256SUMS line: {line!r}"
            )
            continue

        target = (
            CHECKPOINT
            / Path(
                relative
            )
        )

        if not target.is_file():
            failures.append(
                f"Missing checkpoint file: {relative}"
            )
            continue

        actual = digest(
            target
        )

        if actual != expected_hash:
            failures.append(
                f"Hash mismatch: {relative} "
                f"expected={expected_hash} actual={actual}"
            )

    return (
        len(
            lines
        ),
        failures,
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X2-V2 - VERIFY EXISTING CLEAN RED PRE-PATCH CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. CURRENT PRODUCTION + V1/CHECKPOINT HASH GATES")
    print("=" * 120)

    observed: dict[str, str] = {}

    for name, expected in EXPECTED.items():
        path = PATHS[
            name
        ]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        observed[
            name
        ] = actual

        passed = (
            actual
            == expected
        )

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
    print("2. CHECKPOINT INTERNAL SHA256SUMS VERIFICATION")
    print("=" * 120)

    listed_count, sums_failures = verify_sums_file()

    print(
        "Listed files:",
        listed_count,
    )
    print(
        "Verification failures:",
        len(
            sums_failures
        ),
    )

    for failure in sums_failures:
        print(
            "FAIL:",
            failure,
        )

    print()
    print("=" * 120)
    print("3. MANIFEST CONTRACT VERIFICATION")
    print("=" * 120)

    manifest = load_json(
        CHECKPOINT
        / "MANIFEST.json"
    )

    x2 = load_json(
        CHECKPOINT_X2_SUMMARY
    )

    expected_red_checks = [
        "workflow_attempts_direct_pdf_after_manifest_pdf_failure",
        "workflow_recovers_available_pdf",
    ]

    manifest_checks = {
        "manifest_phase_exact":
            manifest.get(
                "phase"
            )
            == "P1-06X2",

        "manifest_status_clean_red":
            manifest.get(
                "status"
            )
            == (
                "CLEAN PRODUCT RED / EVIDENCE SEALED / "
                "READY FOR MINIMAL PER-FORMAT FALLBACK PATCH"
            ),

        "manifest_verification_failures_empty":
            (
                manifest.get(
                    "verification_failures"
                )
                or []
            )
            == [],

        "manifest_production_unmodified":
            manifest.get(
                "production_code_modified_by_checkpoint"
            )
            is False,

        "manifest_network_unused":
            manifest.get(
                "external_network_used_by_checkpoint"
            )
            is False,

        "manifest_patch_target_eli_only":
            (
                manifest.get(
                    "patch_scope_decision",
                    {}
                ).get(
                    "target_module"
                )
                == "modules/eli_scraper.py"
            ),

        "manifest_http_client_frozen":
            (
                manifest.get(
                    "patch_scope_decision",
                    {}
                ).get(
                    "http_client_frozen"
                )
                is True
            ),

        "manifest_rts_download_frozen":
            (
                manifest.get(
                    "patch_scope_decision",
                    {}
                ).get(
                    "rts_download_frozen"
                )
                is True
            ),

        "manifest_celex_specific_logic_forbidden":
            (
                manifest.get(
                    "patch_scope_decision",
                    {}
                ).get(
                    "celex_specific_logic_forbidden"
                )
                is True
            ),

        "x2_phase_exact":
            x2.get(
                "phase"
            )
            == "P1-06X2-CLEAN-RED",

        "x2_clean_red_exact":
            x2.get(
                "clean_red_exact"
            )
            is True,

        "x2_expected_red_set_exact":
            x2.get(
                "expected_clean_red_failures"
            )
            == expected_red_checks,

        "x2_actual_red_set_exact":
            x2.get(
                "actual_failures"
            )
            == expected_red_checks,

        "x2_production_unmodified":
            x2.get(
                "production_code_modified"
            )
            is False,

        "x2_external_network_unused":
            x2.get(
                "external_network_used"
            )
            is False,

        "checkpoint_eli_matches_current_prepatch":
            CHECKPOINT_ELI.is_file()
            and digest(
                CHECKPOINT_ELI
            )
            == EXPECTED[
                "current_eli"
            ],
    }

    for name, passed in manifest_checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print()
    print("=" * 120)
    print("4. CORRECTED FINAL LOGIC")
    print("=" * 120)

    final_checks = {
        "all_outer_hash_gates_exact":
            observed
            == EXPECTED,

        "checkpoint_internal_sums_clean":
            sums_failures
            == [],

        "manifest_contract_exact":
            all(
                manifest_checks.values()
            ),

        "eli_scraper_still_prepatch":
            digest(
                ROOT
                / "modules"
                / "eli_scraper.py"
            )
            == EXPECTED[
                "current_eli"
            ],

        "http_client_still_frozen":
            digest(
                ROOT
                / "modules"
                / "http_client.py"
            )
            == EXPECTED[
                "current_http"
            ],

        "rts_download_still_frozen":
            digest(
                ROOT
                / "modules"
                / "rts_download.py"
            )
            == EXPECTED[
                "current_rts"
            ],

        "production_code_unmodified":
            True,

        "product_patch_not_applied":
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
    print("5. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06X2-V2 checkpoint verification:",
        "GREEN"
        if not failing
        else "RED",
    )

    if not failing:
        print(
            "P1-06X2 PER-FORMAT FALLBACK DEFECT: "
            "CLEAN RED / EXISTING CHECKPOINT VERIFIED / "
            "READY FOR MINIMAL PRODUCT PATCH"
        )

    print(
        "Checkpoint reused, not recreated:",
        True,
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Product patch applied:",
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
