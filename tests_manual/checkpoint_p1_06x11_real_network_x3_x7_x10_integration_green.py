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
    / "p1_06x11_real_network_x3_x7_x10_integration_green_20260816"
)

X10_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x10_persistent_http_202_classification_post_patch_green_20260816"
)

SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x11"
    / "32014R0526_x3_x7_x10_real_network_retest.json"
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

    "tests_manual/test_p1_06x11_real_network_post_x10_retest.py":
        "bddf99d3c914a821c968fea0010261fe97e8f37c538634224c31332ce851db4c",

    "X10/MANIFEST.json":
        "59d5a73c6020c5e678a7742e52c308654663b4ee981cdde3de198dde40f931a2",

    "X10/SHA256SUMS.txt":
        "03c0bbe274c53d96a85860bf5d9e9129fa0a44ddd8060f6d2766202a03b77c70",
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

    "tests_manual/test_p1_06x11_real_network_post_x10_retest.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x11_real_network_post_x10_retest.py",

    "X10/MANIFEST.json":
        X10_CHECKPOINT / "MANIFEST.json",

    "X10/SHA256SUMS.txt":
        X10_CHECKPOINT / "SHA256SUMS.txt",
}

EVIDENCE_FILES = [
    ROOT / "test_p1_06x11_output.txt",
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
        "P1-06X11 REAL NETWORK X3/X7/X10 INTEGRATION GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + X10 SEALED BASELINE GATES")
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
    print("2. VALIDATE X11 REAL-NETWORK EVIDENCE")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        if not path.is_file():
            raise FileNotFoundError(path)

    summary = load_json(SUMMARY)
    checks = summary.get("checks") or {}
    observations = summary.get("observations") or {}
    outcomes = summary.get("outcomes") or {}
    files = summary.get("files") or []

    pdf_files = [
        row
        for row in files
        if str(
            row.get("path", "")
        ).lower().startswith("pdf/")
    ]

    evidence_checks = {
        "phase_exact":
            summary.get("phase")
            == "P1-06X11-REAL-NETWORK",

        "classification_success_green":
            summary.get("classification")
            == "SUCCESS_GREEN",

        "overall_green_true":
            summary.get("overall_green")
            is True,

        "failing_checks_empty":
            (
                summary.get("failing_checks")
                or []
            )
            == [],

        "all_assertions_true":
            bool(checks)
            and all(
                value is True
                for value in checks.values()
            ),

        "scrape_result_true":
            summary.get("result")
            is True,

        "exception_absent":
            summary.get("exception")
            is None,

        "success_outcome_true":
            outcomes.get("success_outcome")
            is True,

        "transient_outcome_false":
            outcomes.get("transient_202_outcome")
            is False,

        "no_final_202":
            observations.get(
                "final_http_202_count"
            )
            == 0,

        "no_202_retry_history_this_run":
            observations.get(
                "retry_history_202_count"
            )
            == 0,

        "manifestation_pdf_failed_once":
            observations.get(
                "manifestation_pdf_failure_count"
            )
            == 1,

        "direct_celex_pdf_called_once":
            observations.get(
                "direct_celex_pdf_call_count"
            )
            == 1,

        "valid_pdf_count_one":
            observations.get(
                "valid_pdf_file_count"
            )
            == 1,

        "required_format_counts_exact":
            observations.get(
                "folder_counts"
            )
            == {
                "html": 1,
                "other": 1,
                "pdf": 1,
                "rdf": 2,
                "xml": 2,
            },

        "pdf_is_valid_and_expected_size":
            any(
                row.get("starts_pdf") is True
                and row.get("size") == 334030
                and row.get("sha256")
                == "2e6c8f98935fec27fc0f9329a8fa84012cf400acde1b66bad11e507dcc30d7f8"
                for row in pdf_files
            ),

        "production_unmodified_by_test":
            summary.get(
                "production_code_modified_by_test"
            )
            is False,

        "external_network_used":
            summary.get(
                "external_network_used"
            )
            is True,

        "x10_baseline_hash_exact":
            (
                summary.get("hashes")
                or {}
            ).get("final", {}).get(
                "modules/eli_scraper.py"
            )
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "x7_baseline_hash_exact":
            (
                summary.get("hashes")
                or {}
            ).get("final", {}).get(
                "modules/http_client.py"
            )
            == EXPECTED_HASHES[
                "modules/http_client.py"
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
            "X11 evidence validation failures: "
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
    print("4. CREATE REAL-NETWORK GREEN CHECKPOINT")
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
            "P1-06X11",

        "status":
            (
                "GREEN / REAL-NETWORK X3+X7+X10 INTEGRATION "
                "SUCCESS / EVIDENCE SEALED"
            ),

        "target":
            "32014R0526",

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

        "real_network_result": {
            "classification":
                "SUCCESS_GREEN",

            "scrape_from_tuple":
                True,

            "final_http_202_seen":
                False,

            "x7_retry_policy_runtime_enabled":
                True,

            "x10_transient_202_branch_exercised":
                False,

            "x10_no_nominal_path_regression":
                True,

            "manifestation_pdf_404":
                True,

            "x3_direct_celex_pdf_fallback":
                True,

            "valid_pdf":
                {
                    "size":
                        334030,

                    "sha256":
                        "2e6c8f98935fec27fc0f9329a8fa84012cf400acde1b66bad11e507dcc30d7f8",
                },

            "formats":
                {
                    "html": 1,
                    "pdf": 1,
                    "xml": 2,
                    "rdf": 2,
                    "other": 1,
                },
        },

        "known_non_causal_debt": {
            "XMLParsedAsHTMLWarning":
                (
                    "Still emitted while parsing the XML notice with "
                    'BeautifulSoup(..., "lxml"). It did not prevent or '
                    "alter the successful X11 acquisition and remains "
                    "separate technical debt."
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

        "next_phase":
            (
                "Rerun the full 259-document effective Excel acquisition "
                "scope under the X7+X10 production baselines to validate "
                "large-scale non-regression and surface any remaining "
                "transient/indeterminate/confirmed-not-found cases before "
                "final P1-06 closure."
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

        "x11_real_network_evidence_exact":
            evidence_failures
            == [],

        "checkpoint_copy_verification_0":
            verification_failures
            == [],

        "eli_scraper_x10_still_frozen":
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
        "Overall P1-06X11 real-network integration checkpoint:",
        "GREEN"
        if not failing
        else "RED",
    )

    if not failing:
        print(
            "P1-06X11 X3/X7/X10 REAL-NETWORK INTEGRATION: "
            "GREEN / SEALED / READY FOR FULL 259-DOCUMENT RERUN"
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
