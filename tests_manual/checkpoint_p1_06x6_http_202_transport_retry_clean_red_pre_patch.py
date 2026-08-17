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
    / "p1_06x6_http_202_transport_retry_clean_red_pre_patch_20260816"
)

X3_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x3_per_format_fallback_post_patch_green_20260816"
)

X4_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x4"
    / "32014R0526_real_post_patch_retest.json"
)

X5_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x5"
    / "http_202_resolution_transport_anatomy.json"
)

X6_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x6"
    / "http_202_transport_retry_clean_red.json"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "b8407ca79cdb27af6f32ad87bc7e0b249aa38da63556eb014e761ee909c04004",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06x4_real_32014r0526_post_patch_retest.py":
        "cd05810e70ff58bc42f9aa54830f5e4be9cab6596bcc13f01e33e92b98836dea",

    "tests_manual/test_p1_06x5_http_202_transport_resolution_anatomy.py":
        "11dd2d0ebb99c58f0347394e80671f3f88905da0768ab59e8085e88ea92126a3",

    "tests_manual/test_p1_06x6_http_202_transport_retry_clean_red.py":
        "940f6692dfcf0a0590947defd627243665ba45fe866cbc76849edf78c69a3c06",

    "X3/MANIFEST.json":
        "477ec54887185bd9baf231d4238a84cc1a131c395ab4cea817effd724ce48492",

    "X3/SHA256SUMS.txt":
        "2ff53bc955e29e468b2c527f73e1fd3610dd526401be4ae1531b7811c7a749d8",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06x4_real_32014r0526_post_patch_retest.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x4_real_32014r0526_post_patch_retest.py",

    "tests_manual/test_p1_06x5_http_202_transport_resolution_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x5_http_202_transport_resolution_anatomy.py",

    "tests_manual/test_p1_06x6_http_202_transport_retry_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x6_http_202_transport_retry_clean_red.py",

    "X3/MANIFEST.json":
        X3_CHECKPOINT / "MANIFEST.json",

    "X3/SHA256SUMS.txt":
        X3_CHECKPOINT / "SHA256SUMS.txt",
}

EVIDENCE_FILES = [
    ROOT / "test_p1_06x4_output.txt",
    ROOT / "test_p1_06x5_output.txt",
    ROOT / "test_p1_06x6_output.txt",
    X4_SUMMARY,
    X5_SUMMARY,
    X6_SUMMARY,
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
        "P1-06X6 HTTP 202 TRANSPORT RETRY CLEAN RED PRE-PATCH CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + X3 SEALED BASELINE GATES")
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
    print("2. VALIDATE REAL X4/X5 + LOCAL X6 EVIDENCE")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        if not path.is_file():
            raise FileNotFoundError(path)

    x4 = load_json(X4_SUMMARY)
    x5 = load_json(X5_SUMMARY)
    x6 = load_json(X6_SUMMARY)

    x4_find_exception = (
        (x4.get("find_eli") or {}).get("exception")
        or {}
    )

    x4_notice = (
        x4.get("notice")
        or {}
    )

    x4_direct_pdf = (
        x4.get("direct_pdf_control")
        or {}
    )

    x4_scrape = (
        x4.get("real_isolated_scrape")
        or {}
    )

    x5_observations = (
        x5.get("observations")
        or {}
    )

    x5_production = (
        x5.get("scrape_from_tuple_production_path")
        or {}
    )

    x5_files = (
        x5_production.get("files")
        or []
    )

    x6_factual = (
        x6.get("factual_checks")
        or {}
    )

    x6_contract = (
        x6.get("product_contract_checks")
        or {}
    )

    expected_x6_failures = [
        "202_is_retried",
        "202_then_200_recovers",
    ]

    evidence_checks = {
        # X4: real transient 202 prevented the scrape from starting.
        "x4_phase_exact":
            x4.get("phase")
            == "P1-06X4-REAL-NETWORK",

        "x4_find_eli_indeterminate":
            x4_find_exception.get(
                "resolution_status"
            )
            == "indeterminate",

        "x4_notice_http_202":
            x4_notice.get(
                "status_code"
            )
            == 202,

        "x4_direct_pdf_http_202":
            x4_direct_pdf.get(
                "status_code"
            )
            == 202,

        "x4_scrape_not_attempted":
            x4_scrape.get(
                "attempted"
            )
            is False,

        # X5: same resources recovered to 200; production path succeeded.
        "x5_phase_exact":
            x5.get("phase")
            == "P1-06X5-HTTP-202-ANATOMY",

        "x5_celex_exists":
            x5_observations.get(
                "celex_existence_positive"
            )
            is True,

        "x5_eurlex_dated_recovered_200":
            x5_observations.get(
                "dated_reg_del_statuses"
            )
            == [
                200,
                200,
                200,
            ],

        "x5_direct_pdf_recovered_200":
            x5_observations.get(
                "direct_pdf_statuses"
            )
            == [
                200,
                200,
                200,
            ],

        "x5_direct_xml_recovered_200":
            x5_observations.get(
                "direct_xml_statuses"
            )
            == [
                200,
                200,
                200,
            ],

        "x5_find_eli_recovered":
            (
                x5_observations.get(
                    "internal_find_result"
                )
                == "http://data.europa.eu/eli/reg_del/2014/526/oj"
            ),

        "x5_real_production_path_success":
            x5_production.get(
                "result"
            )
            is True
            and x5_production.get(
                "exception"
            )
            is None,

        "x5_real_pdf_acquired":
            any(
                str(
                    row.get(
                        "path",
                        ""
                    )
                ).replace(
                    "\\",
                    "/"
                ).endswith(
                    "32014R0526/pdf/32014R0526.pdf"
                )
                and row.get(
                    "size",
                    0
                )
                > 5
                for row in x5_files
            ),

        "x5_harness_red_only_expected":
            x5.get(
                "required_failing_checks"
            )
            == [
                "eurlex_202_observed"
            ]
            and x5.get(
                "product_red_claimed"
            )
            is False,

        # X6: deterministic shared-transport CLEAN RED.
        "x6_phase_exact":
            x6.get("phase")
            == "P1-06X6-CLEAN-RED",

        "x6_factual_checks_all_green":
            bool(x6_factual)
            and all(
                value is True
                for value in x6_factual.values()
            ),

        "x6_202_is_not_retried":
            x6_contract.get(
                "202_is_retried"
            )
            is False,

        "x6_202_then_200_not_recovered":
            x6_contract.get(
                "202_then_200_recovers"
            )
            is False,

        "x6_expected_failure_set_exact":
            x6.get(
                "expected_clean_red_failures"
            )
            == expected_x6_failures,

        "x6_actual_failure_set_exact":
            x6.get(
                "actual_failures"
            )
            == expected_x6_failures,

        "x6_clean_red_exact":
            x6.get(
                "clean_red_exact"
            )
            is True,

        "x6_503_retry_control_green":
            (
                (x6.get("control_503") or {}).get(
                    "request_count"
                )
                == 2
                and (x6.get("control_503") or {}).get(
                    "final_status"
                )
                == 200
            ),

        "x6_202_single_request_observed":
            (
                (x6.get("target_202") or {}).get(
                    "request_count"
                )
                == 1
                and (x6.get("target_202") or {}).get(
                    "final_status"
                )
                == 202
            ),

        "x6_production_unmodified":
            x6.get(
                "production_code_modified"
            )
            is False,

        "x6_external_network_false":
            x6.get(
                "external_network_used"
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
            "P1-06X6",

        "status":
            (
                "CLEAN PRODUCT RED / HTTP 202 TRANSIENT RETRY GAP / "
                "EVIDENCE SEALED / READY FOR MINIMAL HTTP CLIENT PATCH"
            ),

        "real_world_evidence": {
            "x4":
                (
                    "EUR-Lex ELI/XML/PDF endpoints returned transient HTTP 202; "
                    "find_eli became INDETERMINATE and the scrape never started."
                ),

            "x5":
                (
                    "The same EUR-Lex endpoints later returned HTTP 200; "
                    "CELEX existence was independently confirmed and the real "
                    "scrape_from_tuple production path succeeded."
                ),

            "x3_pdf_fix_real_validation":
                (
                    "During X5 the Publications Office pdfa1a URL still returned "
                    "404, then the X3 per-format direct CELEX fallback acquired "
                    "a valid PDF and the full real document completed."
                ),
        },

        "controlled_clean_red": {
            "control":
                (
                    "Local shared transport receives 503 then 200: "
                    "two GETs are issued and final 200 is returned."
                ),

            "target":
                (
                    "Local shared transport receives 202 then 200: "
                    "only one GET is issued and final 202 is returned."
                ),

            "expected_red_checks":
                expected_x6_failures,
        },

        "patch_scope_decision": {
            "target_module":
                "modules/http_client.py",

            "eli_scraper_frozen_at_x3":
                True,

            "rts_download_frozen":
                True,

            "celex_specific_logic_forbidden":
                True,

            "intended_behavior":
                (
                    "Treat HTTP 202 returned to safe GET/HEAD acquisition "
                    "requests as a retryable transient transport status using "
                    "the existing bounded Retry/backoff policy, while preserving "
                    "the existing retry behavior for 429/500/502/503/504."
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

        "x4_x5_x6_evidence_exact":
            evidence_failures
            == [],

        "checkpoint_copy_verification_0":
            verification_failures
            == [],

        "eli_scraper_x3_still_frozen":
            final_hashes[
                "modules/eli_scraper.py"
            ]
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "http_client_still_prepatch":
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
        "Overall P1-06X6 pre-patch checkpoint:",
        "GREEN"
        if not failing
        else "RED",
    )

    if not failing:
        print(
            "P1-06X6 HTTP 202 RETRY DEFECT: "
            "CLEAN RED / EVIDENCE SEALED / "
            "READY FOR MINIMAL HTTP CLIENT PATCH"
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
    raise SystemExit(
        main()
    )
