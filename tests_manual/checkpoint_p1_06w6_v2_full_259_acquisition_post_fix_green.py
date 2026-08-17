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
    / "p1_06w6_full_259_acquisition_post_fix_green_20260816"
)

W5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06w5_false_not_found_fix_green_20260816"
)

CAMPAIGN_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_06w"
)

SUMMARY = (
    CAMPAIGN_DIR
    / "full_acquisition_summary.json"
)

RESULTS_JSONL = (
    CAMPAIGN_DIR
    / "full_acquisition_results.jsonl"
)

RESULTS_CSV = (
    CAMPAIGN_DIR
    / "full_acquisition_results.csv"
)

PROGRESS = (
    CAMPAIGN_DIR
    / "progress.json"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/eli_scraper.py":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "tests_manual/test_p1_06w6_post_fix_full_acquisition_resume.py":
        "f69f2830a56f7d1b0f3a13ecf4ecc07b2438b88383aaa1aa1e91d9c41c9fd570",

    "W5/MANIFEST.json":
        "82ddffb30d7aaeae0b8c9ff532073a21188af6d70f55c942c1c042c0fd30e130",

    "W5/SHA256SUMS.txt":
        "24a75b98a46698c830e6429f9a8c1a1a440fadeb0b71a2cc2bb07f837e12a869",

    "tests_manual/checkpoint_p1_06w6_full_259_acquisition_post_fix_green.py":
        "c6117dd85f30a181af41d01225d6269696253d1fc69830a0adce4ec412b54e74",
}


EXPECTED_W6_CAMPAIGN_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/eli_scraper.py":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "tests_manual/test_p1_06v2_full_excel_effective_run_scope_preflight.py":
        "dc0cbf9bbdaa0a70ab36b7b25cd233d3559beb87ca73e118f70fcc759b7c5da8",

    "tests_manual/checkpoint_p1_06v2_full_excel_effective_run_scope_preflight_green.py":
        "bee678e2c3e0af6fe7b0233082aa9fd5ee65e3bc36c1f67edcc1388c8390e617",

    "V2/MANIFEST.json":
        "ebf23c0e63d41176e67f2c2bd216e3b93379dd7dbdc1244d1c3ff625e784c1c3",

    "V2/SHA256SUMS.txt":
        "c0843bd55426adcf9b90ad2370cc5728bb7bbbebdc9fab40dd5ab9e83965c379",

    "runtime_input:data/RTS_links.xlsx":
        "6d5cc42c5c98290c6eeb66a798f4b7cd1280e4dac17ee9e09406c0acb86b16fa",

    "tests_manual/test_p1_06w_instrumented_full_259_acquisition_campaign.py":
        "5b1a5114e0925429288cea641cf8b04fd2c6b48876066723fe806d609b1028c1",

    "W5/MANIFEST.json":
        "82ddffb30d7aaeae0b8c9ff532073a21188af6d70f55c942c1c042c0fd30e130",

    "W5/SHA256SUMS.txt":
        "24a75b98a46698c830e6429f9a8c1a1a440fadeb0b71a2cc2bb07f837e12a869",
}


HASH_PATHS = {
    "main.py":
        ROOT / "main.py",

    "config.py":
        ROOT / "config.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",

    "tests_manual/test_p1_06w6_post_fix_full_acquisition_resume.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w6_post_fix_full_acquisition_resume.py",

    "W5/MANIFEST.json":
        W5_CHECKPOINT / "MANIFEST.json",

    "W5/SHA256SUMS.txt":
        W5_CHECKPOINT / "SHA256SUMS.txt",

    "tests_manual/checkpoint_p1_06w6_full_259_acquisition_post_fix_green.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06w6_full_259_acquisition_post_fix_green.py",
}

EVIDENCE_FILES = [
    ROOT / "test_p1_06w6_output.txt",
    SUMMARY,
    RESULTS_JSONL,
    RESULTS_CSV,
    PROGRESS,
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def copy_source(source: Path) -> dict[str, str]:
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
        "P1-06W6-V2 FULL 259 ACQUISITION POST-FIX GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + W5 SEAL GATES")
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
    print("2. VALIDATE W6 CAMPAIGN SUMMARY")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

    summary = load_json(
        SUMMARY
    )

    scope = (
        summary.get(
            "scope"
        )
        or {}
    )

    statuses = (
        summary.get(
            "statuses"
        )
        or {}
    )

    format_coverage = (
        summary.get(
            "format_document_coverage"
        )
        or {}
    )

    production_hashes = (
        summary.get(
            "production_hashes"
        )
        or {}
    )

    failures = (
        summary.get(
            "failures"
        )
        or []
    )

    checks = {
        "phase_exact":
            summary.get(
                "phase"
            )
            == "P1-06W6",

        "effective_scope_259":
            scope.get(
                "effective_unique_documents"
            )
            == 259,

        "observed_scope_259":
            scope.get(
                "observed_unique_documents"
            )
            == 259,

        "scope_complete_true":
            scope.get(
                "scope_complete"
            )
            is True,

        "statuses_exact_success_259":
            statuses
            == {
                "SUCCESS":
                    259,
            },

        "success_documents_259":
            summary.get(
                "success_documents"
            )
            == 259,

        "failure_documents_0":
            summary.get(
                "failure_documents"
            )
            == 0,

        "failure_list_empty":
            failures
            == [],

        "html_coverage_259":
            format_coverage.get(
                "html"
            )
            == 259,

        "xml_coverage_259":
            format_coverage.get(
                "xml"
            )
            == 259,

        "rdf_coverage_259":
            format_coverage.get(
                "rdf"
            )
            == 259,

        "pdf_coverage_258":
            format_coverage.get(
                "pdf"
            )
            == 258,

        "production_hashes_unchanged":
            production_hashes.get(
                "unchanged"
            )
            is True,

        "production_hashes_match_w6_campaign_contract":
            production_hashes.get(
                "final"
            )
            == EXPECTED_W6_CAMPAIGN_HASHES
            and production_hashes.get(
                "initial"
            )
            == EXPECTED_W6_CAMPAIGN_HASHES,
    }

    for name, passed in checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    if failing:
        raise RuntimeError(
            "W6 campaign evidence failures: "
            + repr(
                failing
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
            digest(
                path
            ),
        )
        print(
            "  Size:",
            path.stat().st_size,
        )

    print()
    print("=" * 120)
    print("4. CREATE W6 GREEN CHECKPOINT")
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
        Path(
            __file__
        ).resolve()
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
            "P1-06W6",

        "status":
            (
                "GREEN / 259 OF 259 SUCCESS / "
                "POST-FIX FULL ACQUISITION SEALED"
            ),

        "campaign": {
            "effective_unique_documents":
                259,

            "prior_success_skipped":
                196,

            "retried_now":
                63,

            "retried_success":
                63,

            "final_statuses":
                statuses,

            "final_failures":
                0,

            "format_document_coverage":
                format_coverage,

            "known_remaining_anomaly":
                (
                    "PDF document coverage is 258/259. "
                    "32014R0526 was already known as SUCCESS with pdf=0 "
                    "and must be investigated before final P1-06 closure."
                ),
        },

        "checkpoint_v1_harness_defect": {
            "failed_script_sha256":
                "c6117dd85f30a181af41d01225d6269696253d1fc69830a0adce4ec412b54e74",

            "classification":
                "HARNESS DEFECT / W6 CAMPAIGN REMAINS GREEN",

            "cause":
                (
                    "The V1 checkpoint compared W6 production_hashes.initial/final "
                    "(14 W6 hash-gate entries) against the checkpoint script's own "
                    "EXPECTED_HASHES mapping (9 entries). Shared values were valid, "
                    "but dictionary equality was structurally impossible."
                ),

            "production_code_modified":
                False,

            "checkpoint_created_by_v1":
                False,
        },

        "interpretation": {
            "false_not_found_fix_real_world_validation":
                (
                    "All 63 records that were ELI_NOT_FOUND during the "
                    "original campaign were successfully acquired on resume "
                    "after the W4/W5 resolver hardening."
                ),

            "not_found_remaining":
                0,

            "transient_failure_remaining":
                0,

            "indeterminate_remaining":
                0,

            "product_red_claimed":
                False,
        },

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

        "campaign_checks":
            checks,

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
                "Targeted 32014R0526 PDF manifestation/acquisition anatomy. "
                "Do not close P1-06 before classifying the 258/259 PDF gap."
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

    sums_lines = [
        (
            f"{digest(path)}  "
            f"{path.relative_to(CHECKPOINT).as_posix()}"
        )
        for path in checkpoint_files
    ]

    sums_path.write_text(
        "\n".join(
            sums_lines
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
    print("5. FINAL ASSERTIONS")
    print("=" * 120)

    final_checks = {
        "all_hash_gates_exact":
            initial_hashes
            == EXPECTED_HASHES
            and final_hashes
            == EXPECTED_HASHES,

        "campaign_green_exact":
            failing
            == [],

        "checkpoint_copy_verification_0":
            verification_failures
            == [],

        "eli_scraper_postfix_exact":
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

    final_failing = [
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
        final_failing,
    )

    print(
        "Overall P1-06W6-V2 green checkpoint:",
        "GREEN"
        if not final_failing
        else "RED",
    )

    if not final_failing:
        print(
            "P1-06W6 FULL ACQUISITION: "
            "259/259 SUCCESS / SEALED / "
            "PDF GAP 258/259 REMAINS TO DIAGNOSE"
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

    return (
        0
        if not final_failing
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
