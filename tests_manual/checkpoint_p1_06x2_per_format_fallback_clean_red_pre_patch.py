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
    / "p1_06x2_per_format_fallback_clean_red_pre_patch_20260816"
)

W6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06w6_full_259_acquisition_post_fix_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06x_32014r0526_pdf_acquisition_anatomy.py":
        "b7ecce1f68adc731830411eb597e3af77de6d39dad42e4f3ef061276342314fb",

    "tests_manual/test_p1_06x2_per_format_fallback_clean_red.py":
        "df106a714df2c4afeb412a0d1fc121c2f292feeaf9350a1ed48e7faf02029787",

    "W6/MANIFEST.json":
        "62770f93fce09bd3eba73c598db9161e260f74ce1c2280e789bb75495dc61db9",

    "W6/SHA256SUMS.txt":
        "2a95fb411a5db40b3badaef923cc657e244bf4aa3540091ef46f7b843577114f",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06x_32014r0526_pdf_acquisition_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06x_32014r0526_pdf_acquisition_anatomy.py",

    "tests_manual/test_p1_06x2_per_format_fallback_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06x2_per_format_fallback_clean_red.py",

    "W6/MANIFEST.json":
        W6_CHECKPOINT / "MANIFEST.json",

    "W6/SHA256SUMS.txt":
        W6_CHECKPOINT / "SHA256SUMS.txt",
}

X_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x"
    / "32014R0526_pdf_acquisition_anatomy.json"
)

X2_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x2"
    / "per_format_fallback_clean_red.json"
)

EVIDENCE_FILES = [
    ROOT / "test_p1_06x_output.txt",
    ROOT / "test_p1_06x2_output.txt",
    X_SUMMARY,
    X2_SUMMARY,
    ROOT / "tests_manual" / "test_p1_06x" / "32014R0526_notice.xml",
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
        "P1-06X2 PER-FORMAT FALLBACK CLEAN RED PRE-PATCH CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + W6 SEAL GATES")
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
    print("2. VALIDATE X / X2 EVIDENCE")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        if not path.is_file():
            raise FileNotFoundError(path)

    x = load_json(X_SUMMARY)
    x2 = load_json(X2_SUMMARY)

    x_obs = (
        x.get("observations")
        or {}
    )

    x2_factual = (
        x2.get("factual_checks")
        or {}
    )

    x2_contract = (
        x2.get("product_contract_checks")
        or {}
    )

    expected_failures = [
        "workflow_attempts_direct_pdf_after_manifest_pdf_failure",
        "workflow_recovers_available_pdf",
    ]

    evidence_checks = {
        "x_phase_exact":
            x.get("phase")
            == "P1-06X",

        "x_campaign_pdf_missing":
            x_obs.get("campaign_pdf_missing")
            is True,

        "x_find_eli_resolved":
            x_obs.get("find_eli_resolved")
            is True,

        "x_notice_contains_parsed_pdf":
            x_obs.get("notice_parsed_pdf_url_count")
            == 1,

        "x_direct_celex_pdf_valid":
            x_obs.get("direct_celex_pdf_valid")
            is True,

        "x_isolated_workflow_pdf_missing":
            x_obs.get("isolated_scrape_pdf_count")
            == 0,

        "x_workflow_did_not_call_direct_pdf":
            x_obs.get("isolated_scrape_called_direct_celex_pdf")
            is False,

        "x_fallback_helper_recovers_pdf":
            x_obs.get("fallback_only_pdf_count")
            == 1,

        "x2_phase_exact":
            x2.get("phase")
            == "P1-06X2-CLEAN-RED",

        "x2_factual_checks_all_green":
            bool(x2_factual)
            and all(
                value is True
                for value in x2_factual.values()
            ),

        "x2_direct_pdf_after_failure_is_red":
            x2_contract.get(
                "workflow_attempts_direct_pdf_after_manifest_pdf_failure"
            )
            is False,

        "x2_pdf_recovery_is_red":
            x2_contract.get(
                "workflow_recovers_available_pdf"
            )
            is False,

        "x2_expected_failure_set_exact":
            x2.get(
                "expected_clean_red_failures"
            )
            == expected_failures,

        "x2_actual_failure_set_exact":
            x2.get(
                "actual_failures"
            )
            == expected_failures,

        "x2_clean_red_exact":
            x2.get(
                "clean_red_exact"
            )
            is True,

        "x2_production_unmodified":
            x2.get(
                "production_code_modified"
            )
            is False,

        "x2_external_network_false":
            x2.get(
                "external_network_used"
            )
            is False,
    }

    for name, passed in evidence_checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    evidence_failures = [
        name
        for name, passed
        in evidence_checks.items()
        if not passed
    ]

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

    verification_failures = []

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
            "P1-06X2",

        "status":
            (
                "CLEAN PRODUCT RED / EVIDENCE SEALED / "
                "READY FOR MINIMAL PER-FORMAT FALLBACK PATCH"
            ),

        "defect": {
            "class":
                "manifestation-format failure without per-format CELEX fallback",

            "real_case":
                "32014R0526",

            "real_observation":
                (
                    "The English notice exposes a pdfa1a manifestation URL, "
                    "that URL returns 404, the direct EUR-Lex CELEX PDF returns "
                    "a valid PDF, the normal workflow returns SUCCESS without "
                    "PDF, and the existing direct fallback helper can acquire "
                    "the PDF when invoked separately."
                ),

            "controlled_clean_red":
                (
                    "When HTML/XML manifestations succeed and the PDF "
                    "manifestation fails, scrape_eli_content returns success "
                    "without attempting the available direct CELEX PDF."
                ),

            "expected_red_checks":
                expected_failures,
        },

        "patch_scope_decision": {
            "target_module":
                "modules/eli_scraper.py",

            "http_client_frozen":
                True,

            "rts_download_frozen":
                True,

            "celex_specific_logic_forbidden":
                True,

            "intended_behavior":
                (
                    "After manifestation downloads, use existing direct CELEX "
                    "fallback only for formats whose successful manifestation "
                    "count is zero; do not replace or redownload formats that "
                    "already succeeded."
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
        "hash_gates_exact":
            initial_hashes
            == EXPECTED_HASHES
            and final_hashes
            == EXPECTED_HASHES,

        "clean_red_evidence_exact":
            evidence_failures
            == [],

        "checkpoint_copy_verification_0":
            verification_failures
            == [],

        "eli_scraper_still_prepatch":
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

        "production_code_unmodified":
            True,

        "product_patch_applied":
            False,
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
        "Overall P1-06X2 pre-patch checkpoint:",
        "GREEN"
        if not failing
        else "RED",
    )

    if not failing:
        print(
            "P1-06X2 PER-FORMAT FALLBACK DEFECT: "
            "CLEAN RED / EVIDENCE SEALED / "
            "READY FOR MINIMAL PRODUCT PATCH"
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
    raise SystemExit(main())
