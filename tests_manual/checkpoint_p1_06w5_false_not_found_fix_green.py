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
    / "p1_06w5_false_not_found_fix_green_20260816"
)

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06w3_false_not_found_clean_red_pre_patch_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/apply_p1_06w4_v2_false_not_found_resolver_patch.py":
        "9dcf112cb261ac79e8609a4f5bd03a8a9fea4c8b9c491459431c5f024d42c679",

    "tests_manual/test_p1_06w4_false_not_found_post_patch_regression.py":
        "21ebdcfa797093c08c31f248d8c227529c0f9462b2e8f4b68acfb52cf89d3b6e",

    "tests_manual/test_p1_06w5_post_patch_legacy_selection_regression.py":
        "c7944f5b00b062f437f5edcedd3d6d4cdc04c41b4af451490b80db250be8e9d0",

    "PREPATCH/MANIFEST.json":
        "22eb8e6130255d3a8333e76412e56d8a1d77573a27582e0e1db7b7dd878a9d90",

    "PREPATCH/SHA256SUMS.txt":
        "c718251978c4e122c3720c6f1e435207a5a9e6fa7d106439a9aa99e48992f51a",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/apply_p1_06w4_v2_false_not_found_resolver_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06w4_v2_false_not_found_resolver_patch.py",

    "tests_manual/test_p1_06w4_false_not_found_post_patch_regression.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w4_false_not_found_post_patch_regression.py",

    "tests_manual/test_p1_06w5_post_patch_legacy_selection_regression.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w5_post_patch_legacy_selection_regression.py",

    "PREPATCH/MANIFEST.json":
        PREPATCH_CHECKPOINT / "MANIFEST.json",

    "PREPATCH/SHA256SUMS.txt":
        PREPATCH_CHECKPOINT / "SHA256SUMS.txt",
}

EVIDENCE_FILES = [
    ROOT / "apply_p1_06w4_v2_output.txt",
    ROOT / "test_p1_06w4_output.txt",
    ROOT / "test_p1_06w5_output.txt",

    ROOT
    / "tests_manual"
    / "test_p1_06w4"
    / "false_not_found_post_patch_regression.json",

    ROOT
    / "tests_manual"
    / "test_p1_06w5"
    / "post_patch_legacy_selection_regression.json",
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
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06W5 FALSE-NOT-FOUND FIX GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + PREPATCH SEAL GATES")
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
    print("2. VALIDATE W4 / W5 GREEN EVIDENCE")
    print("=" * 120)

    w4_summary_path = (
        ROOT
        / "tests_manual"
        / "test_p1_06w4"
        / "false_not_found_post_patch_regression.json"
    )

    w5_summary_path = (
        ROOT
        / "tests_manual"
        / "test_p1_06w5"
        / "post_patch_legacy_selection_regression.json"
    )

    for path in (
        w4_summary_path,
        w5_summary_path,
    ):
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

    w4 = load_json(
        w4_summary_path
    )

    w5 = load_json(
        w5_summary_path
    )

    w4_checks = (
        w4.get(
            "checks"
        )
        or {}
    )

    w5_checks = (
        w5.get(
            "checks"
        )
        or {}
    )

    evidence_checks = {
        "w4_phase_exact":
            w4.get(
                "phase"
            )
            == "P1-06W4-GREEN",

        "w4_overall_green":
            w4.get(
                "overall_green"
            )
            is True,

        "w4_no_failing_checks":
            (
                w4.get(
                    "failing_checks"
                )
                or []
            )
            == [],

        "w4_confirmed_absence_contract_green":
            w4_checks.get(
                "confirmed_absence_returns_none"
            )
            is True
            and w4_checks.get(
                "confirmed_absence_requires_all_eli_404"
            )
            is True
            and w4_checks.get(
                "confirmed_absence_requires_independent_celex_404"
            )
            is True,

        "w4_existing_celex_not_false_not_found":
            w4_checks.get(
                "celex_exists_never_returns_none_silently"
            )
            is True
            and w4_checks.get(
                "celex_exists_classified_indeterminate"
            )
            is True,

        "w4_transient_and_ambiguous_explicit":
            all(
                w4_checks.get(
                    name
                )
                is True
                for name in (
                    "ambiguous_200_never_returns_none_silently",
                    "ambiguous_200_classified_indeterminate",
                    "transient_503_never_returns_none_silently",
                    "transient_503_classified_transient",
                    "connection_error_never_returns_none_silently",
                    "connection_error_classified_transient",
                )
            ),

        "w5_phase_exact":
            w5.get(
                "phase"
            )
            == "P1-06W5",

        "w5_overall_green":
            w5.get(
                "overall_green"
            )
            is True,

        "w5_no_failing_checks":
            (
                w5.get(
                    "failing_checks"
                )
                or []
            )
            == [],

        "w5_source_isolation_green":
            all(
                w5_checks.get(
                    name
                )
                is True
                for name in (
                    "no_preexisting_top_level_node_missing",
                    "no_unexpected_top_level_addition",
                    "all_expected_helpers_added",
                    "all_preexisting_nodes_except_find_eli_ast_exact",
                    "top_level_imports_ast_exact",
                )
            ),

        "w5_public_contract_green":
            w5_checks.get(
                "find_eli_public_signature_exact"
            )
            is True
            and w5_checks.get(
                "all_historical_public_entry_points_present"
            )
            is True,

        "w5_selection_regressions_green":
            all(
                w5_checks.get(
                    name
                )
                is True
                for name in (
                    "candidate_order_regulation_exact",
                    "single_undated_resource_preserved",
                    "dated_representation_precedence_preserved",
                    "future_resource_exclusion_preserved",
                    "dated_in_force_ranking_preserved",
                )
            ),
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
            + repr(
                evidence_failures
            )
        )

    print()
    print("=" * 120)
    print("3. REQUIRED EVIDENCE FILES")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        exists = path.is_file()

        print(
            f"{path.relative_to(ROOT)} => "
            f"{'PASS' if exists else 'FAIL'}"
        )

        if not exists:
            raise FileNotFoundError(
                path
            )

    print()
    print("=" * 120)
    print("4. CREATE GREEN CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists: {CHECKPOINT}"
        )

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    sources = [
        path
        for path in HASH_PATHS.values()
        if ROOT in path.resolve().parents
    ]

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
            "P1-06W5",

        "status":
            (
                "GREEN / FALSE-NOT-FOUND FIX SEALED / "
                "READY FOR REAL ACQUISITION RESUME"
            ),

        "defect_fixed": {
            "prepatch_problem":
                (
                    "find_eli() collapsed definitive 404, ambiguous HTTP 200, "
                    "transient HTTP 503 and connection failures into None."
                ),

            "postpatch_contract": {
                "resolved":
                    "return resolved ELI URL",

                "confirmed_not_found":
                    (
                        "return None only after every ELI candidate is 404 "
                        "and independent Publications Office CELEX verification "
                        "is also 404"
                    ),

                "indeterminate":
                    (
                        "retry bounded resolver rounds then raise explicit "
                        "_EliResolutionError(status=indeterminate)"
                    ),

                "transient_failure":
                    (
                        "retry bounded resolver rounds then raise explicit "
                        "_EliResolutionError(status=transient_failure)"
                    ),
            },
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

        "w4_checks":
            w4_checks,

        "w5_checks":
            w5_checks,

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

        "external_network_used":
            False,

        "next_phase":
            (
                "Resume P1-06W real acquisition campaign. "
                "Previously successful documents remain skipped; "
                "previous failures are retried under the corrected resolver."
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

        "w4_w5_evidence_exact":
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

        "external_network_not_used":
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
        "Overall P1-06W5 green checkpoint:",
        "GREEN" if not final_failing else "RED",
    )

    if not final_failing:
        print(
            "P1-06W FALSE-NOT-FOUND FIX: "
            "GREEN / SEALED / READY FOR REAL ACQUISITION RESUME"
        )

    print(
        "Production code modified by checkpoint:",
        False,
    )

    print(
        "External network used:",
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
