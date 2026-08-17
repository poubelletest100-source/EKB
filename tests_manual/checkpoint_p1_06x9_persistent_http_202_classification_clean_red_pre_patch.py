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
    / "p1_06x9_persistent_http_202_classification_clean_red_pre_patch_20260816"
)

X7_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x7_http_202_transport_retry_post_patch_green_20260816"
)

X8_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x8"
    / "32014R0526_x3_x7_real_network_integration.json"
)

X9_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x9"
    / "persistent_http_202_resolution_classification_clean_red.json"
)

EXPECTED_HASHES = {
    "modules/http_client.py":
        "d4094a6336e51af80b4e71b84ccc615c8eb1b61f53bfee7156fdbd397e9bda49",

    "modules/eli_scraper.py":
        "b8407ca79cdb27af6f32ad87bc7e0b249aa38da63556eb014e761ee909c04004",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "tests_manual/test_p1_06x8_real_network_x3_x7_integration.py":
        "303fac3686557130bf06c337d964ecc69501d2a271c019b3c22038bc40c7b26c",

    "tests_manual/test_p1_06x9_persistent_http_202_classification_clean_red.py":
        "ce72015e6afaf18ed230ea770341cf7843c70bda5d951e7a2cf74a475d7693c5",

    "X7/MANIFEST.json":
        "6ce8d12d8688161308429843c3f7fc08c425cb5260b95e0e0010444a125cb9a8",

    "X7/SHA256SUMS.txt":
        "600f447275636aa725493ac46274c3892c83309e3bdb5553fce01f71ebd08691",
}

HASH_PATHS = {
    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "config.py":
        ROOT / "config.py",

    "tests_manual/test_p1_06x8_real_network_x3_x7_integration.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x8_real_network_x3_x7_integration.py",

    "tests_manual/test_p1_06x9_persistent_http_202_classification_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x9_persistent_http_202_classification_clean_red.py",

    "X7/MANIFEST.json":
        X7_CHECKPOINT / "MANIFEST.json",

    "X7/SHA256SUMS.txt":
        X7_CHECKPOINT / "SHA256SUMS.txt",
}

EVIDENCE_FILES = [
    ROOT / "test_p1_06x8_output.txt",
    ROOT / "test_p1_06x9_output.txt",
    X8_SUMMARY,
    X9_SUMMARY,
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
        "P1-06X9 PERSISTENT HTTP 202 CLASSIFICATION CLEAN RED PRE-PATCH CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + X7 SEALED BASELINE GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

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
    print("2. VALIDATE REAL X8 + OFFLINE X9 EVIDENCE")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        if not path.is_file():
            raise FileNotFoundError(path)

    x8 = load_json(X8_SUMMARY)
    x9 = load_json(X9_SUMMARY)

    x8_observations = x8.get("observations") or {}
    x8_exception = x8.get("exception") or {}
    x8_checks = x8.get("checks") or {}

    x9_cases = x9.get("cases") or {}
    x9_pending = x9_cases.get("persistent_202") or {}
    x9_ambiguous = x9_cases.get("ambiguous_200") or {}
    x9_503 = x9_cases.get("http_503") or {}
    x9_connection = x9_cases.get("connection_error") or {}
    x9_contract = x9.get("product_contract_checks") or {}

    expected_x9_failures = [
        "persistent_202_classified_transient",
    ]

    evidence_checks = {
        # X8 real-network evidence.
        "x8_phase_exact":
            x8.get("phase")
            == "P1-06X8-REAL-NETWORK",

        "x8_real_202_retry_observed":
            x8_observations.get(
                "http_202_retry_observed"
            )
            is True,

        "x8_real_202_retry_count_12":
            x8_observations.get(
                "http_202_retry_observed_count"
            )
            == 12,

        "x8_final_http_202_count_12":
            x8_observations.get(
                "final_http_202_count"
            )
            == 12,

        "x8_four_semantic_sessions":
            x8_observations.get(
                "session_count"
            )
            == 4,

        "x8_resolution_indeterminate":
            x8_exception.get(
                "resolution_status"
            )
            == "indeterminate",

        "x8_transport_retry_runtime_enabled":
            x8_checks.get(
                "runtime_202_retry_enabled"
            )
            is True,

        "x8_no_product_write":
            x8.get(
                "production_code_modified_by_test"
            )
            is False,

        # X9 deterministic classification evidence.
        "x9_phase_exact":
            x9.get("phase")
            == "P1-06X9-CLEAN-RED",

        "x9_persistent_202_current_indeterminate":
            (
                x9_pending.get(
                    "exception"
                )
                or {}
            ).get(
                "resolution_status"
            )
            == "indeterminate",

        "x9_ambiguous_200_indeterminate":
            (
                x9_ambiguous.get(
                    "exception"
                )
                or {}
            ).get(
                "resolution_status"
            )
            == "indeterminate",

        "x9_http_503_transient":
            (
                x9_503.get(
                    "exception"
                )
                or {}
            ).get(
                "resolution_status"
            )
            == "transient_failure",

        "x9_connection_error_transient":
            (
                x9_connection.get(
                    "exception"
                )
                or {}
            ).get(
                "resolution_status"
            )
            == "transient_failure",

        "x9_target_contract_false":
            x9_contract.get(
                "persistent_202_classified_transient"
            )
            is False,

        "x9_expected_failure_set_exact":
            x9.get(
                "expected_clean_red_failures"
            )
            == expected_x9_failures,

        "x9_actual_failure_set_exact":
            x9.get(
                "actual_failures"
            )
            == expected_x9_failures,

        "x9_clean_red_exact":
            x9.get(
                "clean_red_exact"
            )
            is True,

        "x9_no_external_network":
            x9.get(
                "external_network_used"
            )
            is False,

        "x9_production_unmodified":
            x9.get(
                "production_code_modified"
            )
            is False,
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
            "Evidence validation failures: "
            + repr(evidence_failures)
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
    print("4. CREATE PRE-PATCH CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists: {CHECKPOINT}"
        )

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    sources = list(HASH_PATHS.values())
    sources.extend(EVIDENCE_FILES)
    sources.append(Path(__file__).resolve())

    unique_sources: list[Path] = []
    seen: set[Path] = set()

    for source in sources:
        resolved = source.resolve()

        if resolved in seen:
            continue

        seen.add(resolved)
        unique_sources.append(source)

    copied = [
        copy_source(source)
        for source in unique_sources
    ]

    verification_failures: list[str] = []

    for row in copied:
        source = Path(row["source"])
        target = Path(row["target"])

        if digest(source) != digest(target):
            verification_failures.append(
                str(target)
            )

    final_hashes = {
        name:
            digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    manifest = {
        "phase":
            "P1-06X9",

        "status":
            (
                "CLEAN PRODUCT RED / PERSISTENT HTTP 202 "
                "MISCLASSIFIED AS INDETERMINATE / "
                "EVIDENCE SEALED / READY FOR MINIMAL ELI CLASSIFICATION PATCH"
            ),

        "real_world_evidence": {
            "x8":
                (
                    "The X7 shared transport retried real EUR-Lex HTTP 202 "
                    "responses, but persistent 202 remained after the bounded "
                    "retry horizon across four semantic resolution sessions. "
                    "find_eli then raised INDETERMINATE."
                ),
        },

        "controlled_clean_red": {
            "persistent_202_current":
                "indeterminate",

            "persistent_202_expected":
                "transient_failure",

            "ambiguous_200_preserved":
                "indeterminate",

            "http_503_preserved":
                "transient_failure",

            "connection_error_preserved":
                "transient_failure",

            "expected_red_checks":
                expected_x9_failures,
        },

        "patch_scope_decision": {
            "target_module":
                "modules/eli_scraper.py",

            "http_client_x7_frozen":
                True,

            "rts_download_frozen":
                True,

            "config_frozen":
                True,

            "celex_specific_logic_forbidden":
                True,

            "intended_behavior":
                (
                    "After the shared transport has exhausted retries, "
                    "an HTTP 202 response from ELI resolution must be "
                    "classified as TRANSIENT_FAILURE rather than "
                    "INDETERMINATE. A successful 200 response lacking "
                    "usable ELI metadata must remain INDETERMINATE."
                ),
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
    }

    manifest_path = CHECKPOINT / "MANIFEST.json"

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

    sums_path = CHECKPOINT / "SHA256SUMS.txt"

    checkpoint_files = sorted(
        path
        for path in CHECKPOINT.rglob("*")
        if path.is_file()
        and path.name != "SHA256SUMS.txt"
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
        len(verification_failures),
    )
    print(
        "MANIFEST.json SHA256:",
        digest(manifest_path),
    )
    print(
        "SHA256SUMS.txt SHA256:",
        digest(sums_path),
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

        "x8_x9_evidence_exact":
            evidence_failures
            == [],

        "checkpoint_copy_verification_0":
            verification_failures
            == [],

        "http_client_x7_still_frozen":
            final_hashes[
                "modules/http_client.py"
            ]
            == EXPECTED_HASHES[
                "modules/http_client.py"
            ],

        "eli_scraper_still_prepatch":
            final_hashes[
                "modules/eli_scraper.py"
            ]
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "rts_download_still_frozen":
            final_hashes[
                "modules/rts_download.py"
            ]
            == EXPECTED_HASHES[
                "modules/rts_download.py"
            ],

        "config_still_frozen":
            final_hashes[
                "config.py"
            ]
            == EXPECTED_HASHES[
                "config.py"
            ],

        "production_code_unmodified":
            True,

        "product_patch_not_applied":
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
        "Overall P1-06X9 pre-patch checkpoint:",
        "GREEN"
        if not failing
        else "RED",
    )

    if not failing:
        print(
            "P1-06X9 PERSISTENT HTTP 202 CLASSIFICATION DEFECT: "
            "CLEAN RED / EVIDENCE SEALED / "
            "READY FOR MINIMAL ELI CLASSIFICATION PATCH"
        )

    print(
        "Production code modified:",
        False,
    )
    print(
        "Product patch applied:",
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
    raise SystemExit(main())
