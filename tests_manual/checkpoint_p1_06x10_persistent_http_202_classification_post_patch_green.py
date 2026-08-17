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
    / "p1_06x10_persistent_http_202_classification_post_patch_green_20260816"
)

X9_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x9_persistent_http_202_classification_clean_red_pre_patch_20260816"
)

SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x10"
    / "persistent_http_202_classification_post_patch_regression.json"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "12b8942c82e98beff029f2e2789120300fea8a9ed3990bcd9bf8dc33b8dd67a0",

    "modules/http_client.py":
        "d4094a6336e51af80b4e71b84ccc615c8eb1b61f53bfee7156fdbd397e9bda49",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "tests_manual/apply_p1_06x10_persistent_http_202_classification_patch.py":
        "ec872f847cd481478a7feb61fc5f866a2807effd8972643dbaabd152f1df9df9",

    "tests_manual/test_p1_06x10_post_patch_persistent_http_202_classification_regression.py":
        "57b824cc53d75efef2b752c8c6082b7ca058e6a242b4ca007a2c85e1ee918b0d",

    "X9/MANIFEST.json":
        "69bdfd4741bd0f2613dbbc2282e2766db602e0878f1950d2a581fbfc3d9de41f",

    "X9/SHA256SUMS.txt":
        "55d42af21e81ec3862fbb6db763612095b27073f762f05b3dd138c21a38f99d9",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "config.py":
        ROOT / "config.py",

    "tests_manual/apply_p1_06x10_persistent_http_202_classification_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06x10_persistent_http_202_classification_patch.py",

    "tests_manual/test_p1_06x10_post_patch_persistent_http_202_classification_regression.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x10_post_patch_persistent_http_202_classification_regression.py",

    "X9/MANIFEST.json":
        X9_CHECKPOINT / "MANIFEST.json",

    "X9/SHA256SUMS.txt":
        X9_CHECKPOINT / "SHA256SUMS.txt",
}

EVIDENCE_FILES = [
    ROOT / "apply_p1_06x10_output.txt",
    ROOT / "test_p1_06x10_output.txt",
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
        "P1-06X10 PERSISTENT HTTP 202 CLASSIFICATION POST-PATCH GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + X9 PRE-PATCH SEAL GATES")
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
    print("2. VALIDATE X10 POST-PATCH BEHAVIORAL EVIDENCE")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        if not path.is_file():
            raise FileNotFoundError(path)

    summary = load_json(SUMMARY)
    checks = summary.get("checks") or {}
    cases = summary.get("cases") or {}

    pending = cases.get("persistent_202") or {}
    ambiguous = cases.get("ambiguous_200") or {}
    unavailable = cases.get("http_503") or {}
    connection = cases.get("connection_error") or {}

    evidence_checks = {
        "phase_exact":
            summary.get("phase")
            == "P1-06X10-POSTPATCH",

        "status_green":
            summary.get("status")
            == "GREEN",

        "overall_green_true":
            summary.get("overall_green")
            is True,

        "failing_checks_empty":
            (
                summary.get("failing_checks")
                or []
            )
            == [],

        "all_behavioral_checks_true":
            bool(checks)
            and all(
                value is True
                for value in checks.values()
            ),

        "persistent_202_transient":
            (
                pending.get("exception")
                or {}
            ).get("resolution_status")
            == "transient_failure",

        "persistent_202_http_error_cause":
            (
                pending.get("exception")
                or {}
            ).get("cause_type")
            == "HTTPError",

        "ambiguous_200_indeterminate":
            (
                ambiguous.get("exception")
                or {}
            ).get("resolution_status")
            == "indeterminate",

        "ambiguous_200_value_error_cause":
            (
                ambiguous.get("exception")
                or {}
            ).get("cause_type")
            == "ValueError",

        "http_503_transient":
            (
                unavailable.get("exception")
                or {}
            ).get("resolution_status")
            == "transient_failure",

        "connection_error_transient":
            (
                connection.get("exception")
                or {}
            ).get("resolution_status")
            == "transient_failure",

        "sessions_not_closed":
            all(
                row.get("session_closed")
                is False
                for row in cases.values()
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

        "postpatch_eli_hash_exact":
            (
                summary.get("hashes")
                or {}
            ).get("final", {}).get(
                "modules/eli_scraper.py"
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
            "X10 evidence validation failures: "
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
            "P1-06X10",

        "status":
            (
                "GREEN / PERSISTENT HTTP 202 CLASSIFICATION PATCH "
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

            "config_sha256":
                EXPECTED_HASHES[
                    "config.py"
                ],
        },

        "defect_fixed": {
            "class":
                (
                    "persistent HTTP 202 after bounded transport retries "
                    "misclassified as INDETERMINATE"
                ),

            "behavior":
                (
                    "Persistent HTTP 202 is now classified as "
                    "TRANSIENT_FAILURE after transport retry exhaustion."
                ),

            "ambiguous_200_preserved":
                "indeterminate",

            "http_503_preserved":
                "transient_failure",

            "connection_error_preserved":
                "transient_failure",

            "confirmed_not_found_semantics_changed":
                False,

            "public_signature_changed":
                False,

            "http_client_changed":
                False,

            "rts_download_changed":
                False,

            "config_changed":
                False,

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
                "Real-network production-path retest after X10, "
                "recording whether EUR-Lex is still returning persistent "
                "HTTP 202 and verifying that such a condition is surfaced "
                "as TRANSIENT_FAILURE rather than INDETERMINATE. If the "
                "service is ready, verify normal acquisition and the X3 "
                "per-format PDF fallback."
            ),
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

        "x10_behavioral_evidence_exact":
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

        "http_client_x7_still_frozen":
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

        "config_still_frozen":
            final_hashes[
                "config.py"
            ]
            == EXPECTED_HASHES[
                "config.py"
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
        "Overall P1-06X10 post-patch green checkpoint:",
        "GREEN"
        if not failing
        else "RED",
    )

    if not failing:
        print(
            "P1-06X10 PERSISTENT HTTP 202 CLASSIFICATION FIX: "
            "GREEN / SEALED / READY FOR REAL NETWORK RETEST"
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
    raise SystemExit(main())
