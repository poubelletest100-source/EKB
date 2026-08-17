from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06N6"

CHECKPOINT_NAME = (
    "p1_06n6_confirmed_in_force_dated_ranking_green_20260816"
)

CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

N3_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06n3_unknown_oj_status_clean_red_pre_patch_20260816"
)

P1_06M_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06m_consolidated_missing_status_oj_fallback_green_20260816"
)

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
)

N3_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06n3"
    / "unknown_oj_status_must_not_count_as_confirmed_true_clean_red.json"
)

N6_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06n6"
    / "confirmed_in_force_dated_ranking_post_patch_green_gate.json"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",

    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",

    "modules/eli_scraper.py":
        "539212b2c330a2a6853701e406932b0f802f445baaee02ccfeef197969a82d90",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06n_unknown_oj_status_selection_impact_anatomy.py":
        "c0d0eeb44ed79c19cf606f3917e0f716d11d5b0db94b6e5a4eaf05023aa3db21",

    "tests_manual/test_p1_06n2_corrected_unknown_oj_status_selection_impact_anatomy.py":
        "b6e7f7ff5ad11168245589ed1c76a86bfab842b91bbba6a60f09364baea28e17",

    "tests_manual/test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py":
        "1dae10cce35bcc22ff6ae345f0ba90441daf3a7a733892181fef4646b641aa5c",

    "tests_manual/checkpoint_p1_06n3_unknown_oj_status_clean_red_pre_patch.py":
        "b464cd5624338482eeee435c917eb2c1b85c020a9e17234710e11b9c76302a57",

    "tests_manual/test_p1_06n4_find_eli_ranking_source_anatomy.py":
        "1939df644356285d32f95da02484b614a1f0895cecc200dc69b8ffadcdb02c87",

    "tests_manual/test_p1_06n5_select_dated_eli_resource_source_anatomy.py":
        "7863f047ca9ed4276aeea1794c096deace23c94be11038165a398900fd47e5d0",

    "tests_manual/apply_p1_06n6_confirmed_in_force_dated_ranking_patch.py":
        "77dc202faa154b65dc36120a809e28af0c66a24bdb7615d2f9a9b97097519321",

    "tests_manual/apply_p1_06n6b_reconciled_confirmed_in_force_dated_ranking_patch.py":
        "e6e066d836f3b42983975a8e41d3e94a069b0c18531e96ad934111fb9709c62c",

    "tests_manual/test_p1_06n6_post_patch_confirmed_in_force_dated_ranking_green_gate.py":
        "9b52f63d23fef16c281775c40080e51990ec89a215b26879c226cb9299a0351c",

    "N3-PREPATCH/MANIFEST.json":
        "c5a997fd8186138e987995fc3ad743e413257382593b6aa5db9284288974e41b",

    "N3-PREPATCH/SHA256SUMS.txt":
        "b4fbbaa94d1cc7aef920564d9e05ecc44b1063822a9caa277686132a68d17684",

    "P1-06M/MANIFEST.json":
        "ff4cc2bdc0153143d157cb16cdcce8bb64c9011b638a7fee030bb484019ec811",

    "P1-06M/SHA256SUMS.txt":
        "e36bba49e6ecdaabf9d3c3a117133dc8227a168fc77f6ec3123dfdc2778bb555",

    "P1-06K/MANIFEST.json":
        "af01de88103b193d6913f6abf0ab7376854a15d01b022a7294aace75b297b5ec",

    "P1-06K/SHA256SUMS.txt":
        "a0aeb808a0ed4d5bddf15bccb0360cf9b0b2736a67eb27e5c745f20c9be6ee35",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",

    "config.py":
        ROOT / "config.py",

    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",

    "modules/legal_addresses.py":
        ROOT / "modules" / "legal_addresses.py",

    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06n_unknown_oj_status_selection_impact_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06n_unknown_oj_status_selection_impact_anatomy.py",

    "tests_manual/test_p1_06n2_corrected_unknown_oj_status_selection_impact_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06n2_corrected_unknown_oj_status_selection_impact_anatomy.py",

    "tests_manual/test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py",

    "tests_manual/checkpoint_p1_06n3_unknown_oj_status_clean_red_pre_patch.py":
        ROOT / "tests_manual" / "checkpoint_p1_06n3_unknown_oj_status_clean_red_pre_patch.py",

    "tests_manual/test_p1_06n4_find_eli_ranking_source_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06n4_find_eli_ranking_source_anatomy.py",

    "tests_manual/test_p1_06n5_select_dated_eli_resource_source_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06n5_select_dated_eli_resource_source_anatomy.py",

    "tests_manual/apply_p1_06n6_confirmed_in_force_dated_ranking_patch.py":
        ROOT / "tests_manual" / "apply_p1_06n6_confirmed_in_force_dated_ranking_patch.py",

    "tests_manual/apply_p1_06n6b_reconciled_confirmed_in_force_dated_ranking_patch.py":
        ROOT / "tests_manual" / "apply_p1_06n6b_reconciled_confirmed_in_force_dated_ranking_patch.py",

    "tests_manual/test_p1_06n6_post_patch_confirmed_in_force_dated_ranking_green_gate.py":
        ROOT / "tests_manual" / "test_p1_06n6_post_patch_confirmed_in_force_dated_ranking_green_gate.py",

    "N3-PREPATCH/MANIFEST.json":
        N3_PREPATCH / "MANIFEST.json",

    "N3-PREPATCH/SHA256SUMS.txt":
        N3_PREPATCH / "SHA256SUMS.txt",

    "P1-06M/MANIFEST.json":
        P1_06M_CHECKPOINT / "MANIFEST.json",

    "P1-06M/SHA256SUMS.txt":
        P1_06M_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06K/MANIFEST.json":
        P1_06K_CHECKPOINT / "MANIFEST.json",

    "P1-06K/SHA256SUMS.txt":
        P1_06K_CHECKPOINT / "SHA256SUMS.txt",
}

MANDATORY_RELATIVE_PATHS = [
    "main.py",
    "config.py",
    "modules/chunking.py",
    "modules/legal_addresses.py",
    "modules/xml_parser.py",
    "modules/eli_scraper.py",
    "modules/rts_download.py",

    "tests_manual/test_p1_06n_unknown_oj_status_selection_impact_anatomy.py",
    "tests_manual/test_p1_06n2_corrected_unknown_oj_status_selection_impact_anatomy.py",
    "tests_manual/test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py",
    "tests_manual/checkpoint_p1_06n3_unknown_oj_status_clean_red_pre_patch.py",
    "tests_manual/test_p1_06n4_find_eli_ranking_source_anatomy.py",
    "tests_manual/test_p1_06n5_select_dated_eli_resource_source_anatomy.py",
    "tests_manual/apply_p1_06n6_confirmed_in_force_dated_ranking_patch.py",
    "tests_manual/apply_p1_06n6b_reconciled_confirmed_in_force_dated_ranking_patch.py",
    "tests_manual/test_p1_06n6_post_patch_confirmed_in_force_dated_ranking_green_gate.py",

    "tests_manual/test_p1_06n/unknown_oj_status_selection_impact_anatomy.json",
    "tests_manual/test_p1_06n2/unknown_oj_status_selection_impact_corrected_anatomy.json",
    "tests_manual/test_p1_06n3/unknown_oj_status_must_not_count_as_confirmed_true_clean_red.json",
    "tests_manual/test_p1_06n4/ranking_source_anatomy.json",
    "tests_manual/test_p1_06n5/dated_selector_source_anatomy.json",
    "tests_manual/test_p1_06n6/confirmed_in_force_dated_ranking_post_patch_green_gate.json",

    "test_p1_06n_output.txt",
    "test_p1_06n2_output.txt",
    "test_p1_06n3_output.txt",
    "checkpoint_p1_06n3_output.txt",
    "test_p1_06n4_output.txt",
    "test_p1_06n5_output.txt",
    "apply_p1_06n6_output.txt",
    "apply_p1_06n6b_output.txt",
    "test_p1_06n6_output.txt",
]

SEAL_PATHS = [
    N3_PREPATCH / "MANIFEST.json",
    N3_PREPATCH / "SHA256SUMS.txt",
    P1_06M_CHECKPOINT / "MANIFEST.json",
    P1_06M_CHECKPOINT / "SHA256SUMS.txt",
    P1_06K_CHECKPOINT / "MANIFEST.json",
    P1_06K_CHECKPOINT / "SHA256SUMS.txt",
]

EXPECTED_N3_REDS = [
    "unknown_oj_missing_must_not_outrank_latest",
    "unknown_oj_http_failure_must_not_outrank_latest",
]

REQUIRED_N6_GREEN_CHECKS = [
    "all_initial_hashes_exact",
    "p1_06m_direct_explicit_true_preserved",
    "p1_06m_direct_explicit_false_preserved",
    "p1_06m_direct_oj_true_inheritance_preserved",
    "p1_06m_direct_oj_false_inheritance_preserved",
    "p1_06m_direct_oj_missing_historical_true_preserved",
    "p1_06m_direct_oj_http_failure_historical_true_preserved",
    "n3_unknown_oj_missing_now_selects_latest",
    "n3_unknown_oj_http_failure_now_selects_latest",
    "n3_unknown_cases_still_query_oj",
    "confirmed_explicit_old_true_still_outranks_latest_false",
    "confirmed_inherited_old_true_still_outranks_latest_false",
    "inherited_old_false_does_not_outrank_latest_false",
    "p1_06g_all_false_latest_fallback_preserved",
    "p1_06k_dated_precedence_over_oj_preserved",
    "p1_06i_future_filter_preserved",
    "p1_06g_latest_dated_fallback_preserved",
    "all_selection_scenarios_order_invariant",
    "p1_06c_valid_pdf_still_accepted",
    "p1_06c_valid_xml_still_accepted",
    "p1_06c_html_as_pdf_still_rejected",
    "p1_06c_html_as_xml_still_rejected",
    "production_hashes_unchanged_during_gate",
    "production_code_unmodified_during_gate",
    "fake_sessions_only",
    "network_not_used",
]

EXPECTED_STILL_OPEN = [
    "public tri-state TRUE/FALSE/UNKNOWN API",
    "retry/backoff policy for derived /oj HTTP failures",
    "precedence among multiple eli:in_force meta elements",
    "general acquisition status/error model",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def validate_hash_gates() -> dict[str, str]:
    actual = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(
                f"Hash-gated file missing: {path}"
            )

        value = digest(path)
        actual[name] = value

        if value != expected:
            raise RuntimeError(
                f"Hash mismatch for {name}\n"
                f"Expected: {expected}\n"
                f"Actual:   {value}"
            )

    return actual


def validate_n3_clean_red() -> dict:
    if not N3_SUMMARY.is_file():
        raise FileNotFoundError(N3_SUMMARY)

    summary = load_json(N3_SUMMARY)

    if summary.get("phase") != "P1-06N3":
        raise RuntimeError(
            f"Unexpected N3 phase: {summary.get('phase')!r}"
        )

    if summary.get("clean_red") is not True:
        raise RuntimeError(
            "P1-06N3 is not a clean RED."
        )

    if summary.get("intended_red_failures") != EXPECTED_N3_REDS:
        raise RuntimeError(
            "P1-06N3 intended RED failures mismatch."
        )

    if summary.get("unexpected_failures") != []:
        raise RuntimeError(
            f"P1-06N3 unexpected failures: "
            f"{summary.get('unexpected_failures')!r}"
        )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError(
            "P1-06N3 says production changed."
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06N3 unexpectedly used network."
        )

    return summary


def validate_n6_green() -> dict:
    if not N6_SUMMARY.is_file():
        raise FileNotFoundError(N6_SUMMARY)

    summary = load_json(N6_SUMMARY)

    if summary.get("phase") != "P1-06N6":
        raise RuntimeError(
            f"Unexpected N6 phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_green") is not True:
        raise RuntimeError(
            "P1-06N6 post-patch summary is not GREEN."
        )

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"P1-06N6 failing checks: "
            f"{summary.get('failing_checks')!r}"
        )

    checks = summary.get("checks", {})

    for name in REQUIRED_N6_GREEN_CHECKS:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"Required N6 GREEN check is not true: {name}"
            )

    if summary.get("production_code_modified_during_gate") is not False:
        raise RuntimeError(
            "P1-06N6 says production changed during gate."
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06N6 post-patch gate must be offline."
        )

    if summary.get("still_open") != EXPECTED_STILL_OPEN:
        raise RuntimeError(
            f"Unexpected still_open list: "
            f"{summary.get('still_open')!r}"
        )

    return summary


def collect_sources() -> list[Path]:
    rows = []

    for relative in MANDATORY_RELATIVE_PATHS:
        path = ROOT / Path(relative)

        if not path.is_file():
            raise FileNotFoundError(
                f"Mandatory checkpoint source missing: {path}"
            )

        rows.append(path)

    for path in SEAL_PATHS:
        if not path.is_file():
            raise FileNotFoundError(
                f"Checkpoint seal missing: {path}"
            )

        rows.append(path)

    unique = {}

    for path in rows:
        relative = path.relative_to(ROOT).as_posix()
        unique[relative] = path

    return [
        unique[key]
        for key in sorted(unique)
    ]


def copy_sources(sources: list[Path]) -> list[dict]:
    copied = []

    for source in sources:
        relative = source.relative_to(ROOT)
        destination = CHECKPOINT_DIR / relative

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        shutil.copy2(
            source,
            destination,
        )

        source_hash = digest(source)
        destination_hash = digest(destination)

        if source_hash != destination_hash:
            raise RuntimeError(
                f"Copy verification failed: {relative.as_posix()}"
            )

        copied.append(
            {
                "relative_path": relative.as_posix(),
                "sha256": destination_hash,
                "size_bytes": source.stat().st_size,
            }
        )

    return copied


def write_sums(copied: list[dict]) -> None:
    SHA256SUMS_PATH.write_text(
        "".join(
            f"{row['sha256']}  {row['relative_path']}\n"
            for row in copied
        ),
        encoding="utf-8",
    )


def verify_copies(copied: list[dict]) -> list[dict]:
    failures = []

    for row in copied:
        path = CHECKPOINT_DIR / Path(
            row["relative_path"]
        )

        if not path.is_file():
            failures.append(
                {
                    "relative_path": row["relative_path"],
                    "type": "MISSING",
                }
            )
            continue

        actual = digest(path)

        if actual != row["sha256"]:
            failures.append(
                {
                    "relative_path": row["relative_path"],
                    "type": "HASH_MISMATCH",
                    "expected": row["sha256"],
                    "actual": actual,
                }
            )

    return failures


def main() -> int:
    print("=" * 120)
    print(
        "P1-06N6 CONFIRMED-IN-FORCE DATED-RANKING "
        "GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH GATES")
    print("=" * 120)

    initial_hashes = validate_hash_gates()

    for name, value in initial_hashes.items():
        print(name, "=> PASS")
        print("  SHA256:", value)

    print()
    print("=" * 120)
    print("2. N3 RED / N6 GREEN EVIDENCE VALIDATION")
    print("=" * 120)

    n3 = validate_n3_clean_red()
    n6 = validate_n6_green()

    print("N3 phase:", n3["phase"])
    print("N3 clean_red:", n3["clean_red"])
    print(
        "N3 intended RED failures:",
        n3["intended_red_failures"],
    )
    print(
        "N3 unexpected failures:",
        n3["unexpected_failures"],
    )

    print("N6 phase:", n6["phase"])
    print("N6 overall_green:", n6["overall_green"])
    print("N6 failing_checks:", n6["failing_checks"])
    print(
        "N6 production_code_modified_during_gate:",
        n6["production_code_modified_during_gate"],
    )
    print("N6 network_used:", n6["network_used"])
    print("N6 still_open:")
    for item in n6["still_open"]:
        print("  -", item)

    print()
    print("=" * 120)
    print("3. CREATE CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT_DIR.exists():
        shutil.rmtree(CHECKPOINT_DIR)

    CHECKPOINT_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    sources = collect_sources()
    copied = copy_sources(sources)
    write_sums(copied)

    verification_failures = verify_copies(copied)

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    if final_hashes != EXPECTED_HASHES:
        raise RuntimeError(
            "Hash-gated files changed during checkpoint creation."
        )

    if verification_failures:
        raise RuntimeError(
            f"Checkpoint verification failures: "
            f"{verification_failures}"
        )

    manifest = {
        "phase": PHASE,

        "status":
            (
                "CONFIRMED-IN-FORCE DATED-RANKING "
                "CLOSED / GREEN / FROZEN"
            ),

        "checkpoint_name":
            CHECKPOINT_NAME,

        "created_at_utc":
            datetime.now(timezone.utc).isoformat(),

        "frozen_post_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],

            "pre_patch_eli_scraper_sha256":
                "e533d38e9705eb8341d93b9f73e8551a75b8484c0260bd4fc0df9c4bef9ef5ba",

            "n3_prepatch_manifest_sha256":
                EXPECTED_HASHES["N3-PREPATCH/MANIFEST.json"],

            "n3_prepatch_sha256sums_sha256":
                EXPECTED_HASHES["N3-PREPATCH/SHA256SUMS.txt"],

            "p1_06m_manifest_sha256":
                EXPECTED_HASHES["P1-06M/MANIFEST.json"],

            "p1_06m_sha256sums_sha256":
                EXPECTED_HASHES["P1-06M/SHA256SUMS.txt"],

            "p1_06k_manifest_sha256":
                EXPECTED_HASHES["P1-06K/MANIFEST.json"],

            "p1_06k_sha256sums_sha256":
                EXPECTED_HASHES["P1-06K/SHA256SUMS.txt"],
        },

        "evidence_history": {
            "p1_06n":
                "HARNESS RED; discovery URL modeled incorrectly.",

            "p1_06n2":
                (
                    "ANATOMY GREEN; unresolved /oj metadata or HTTP failure "
                    "was shown to influence find_eli ranking as historical True."
                ),

            "p1_06n3": {
                "status":
                    "CLEAN RED",

                "intended_reds":
                    EXPECTED_N3_REDS,

                "unexpected_failures":
                    [],
            },

            "p1_06n4":
                (
                    "SOURCE ANATOMY GREEN; find_eli enters "
                    "_select_dated_eli_resource before legacy fallback."
                ),

            "p1_06n5":
                (
                    "SELECTOR ANATOMY GREEN; exact selector call-site "
                    "to is_in_force_eli identified."
                ),

            "p1_06n6_first_applicator": {
                "sha256":
                    EXPECTED_HASHES[
                        "tests_manual/apply_p1_06n6_confirmed_in_force_dated_ranking_patch.py"
                    ],

                "result":
                    "ABORTED SAFELY BEFORE PRODUCTION WRITE",

                "cause":
                    (
                        "Applicator compared separately generated difflib "
                        "added-line lists with the full-file diff. Counts "
                        "were exact (+75/-1), but difflib alignment differed."
                    ),
            },

            "p1_06n6b_reconciled_applicator": {
                "sha256":
                    EXPECTED_HASHES[
                        "tests_manual/apply_p1_06n6b_reconciled_confirmed_in_force_dated_ranking_patch.py"
                    ],

                "result":
                    "APPLIED",

                "diff_added_lines":
                    75,

                "diff_removed_lines":
                    1,

                "post_patch_eli_scraper_sha256":
                    EXPECTED_HASHES["modules/eli_scraper.py"],
            },

            "p1_06n6_postpatch_gate": {
                "sha256":
                    EXPECTED_HASHES[
                        "tests_manual/test_p1_06n6_post_patch_confirmed_in_force_dated_ranking_green_gate.py"
                    ],

                "result":
                    "GREEN",

                "failing_checks":
                    [],
            },
        },

        "closed_contract": {
            "direct_is_in_force_eli":
                (
                    "Public/direct is_in_force_eli behavior from P1-06M "
                    "is preserved, including historical True fallback when "
                    "derived /oj status remains unresolved."
                ),

            "dated_ranking_confirmed_true":
                (
                    "_select_dated_eli_resource gives in-force priority only "
                    "to status positively confirmed on the dated representation "
                    "or explicitly inherited from its /oj representation."
                ),

            "unknown_not_priority":
                (
                    "A dated candidate whose /oj status remains unresolved "
                    "because metadata is absent or the /oj request fails does "
                    "not receive confirmed-True ranking priority."
                ),

            "latest_fallback":
                (
                    "When no eligible dated candidate is confirmed True, "
                    "the frozen P1-06G latest-eligible-dated fallback remains."
                ),

            "representation_precedence":
                (
                    "P1-06K dated-over-undated representation precedence "
                    "remains unchanged."
                ),

            "future_filter":
                (
                    "P1-06I future-date filtering remains unchanged."
                ),
        },

        "preserved_regressions": [
            "P1-06M direct is_in_force_eli behavior",
            "P1-06K mixed-representation precedence",
            "P1-06I future-date filtering",
            "P1-06G latest-dated fallback",
            "P1-06C PDF/XML content validation",
            "selection order invariance",
        ],

        "still_open":
            n6["still_open"],

        "hash_gates":
            final_hashes,

        "checkpoint": {
            "copied_files":
                len(copied),

            "verification_failures":
                verification_failures,

            "sha256sums_file":
                "SHA256SUMS.txt",
        },

        "files":
            copied,

        "production_code_modified_during_checkpoint":
            False,

        "network_used_during_checkpoint":
            False,

        "overall_checkpoint_green":
            True,

        "p1_06_overall_status":
            "IN PROGRESS",
    }

    MANIFEST_PATH.write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    manifest_sha = digest(MANIFEST_PATH)
    sums_sha = digest(SHA256SUMS_PATH)

    print("Checkpoint:", CHECKPOINT_DIR)
    print("Copied files:", len(copied))
    print(
        "Verification failures:",
        len(verification_failures),
    )
    print(
        "MANIFEST.json SHA256:",
        manifest_sha,
    )
    print(
        "SHA256SUMS.txt SHA256:",
        sums_sha,
    )

    print()
    print("=" * 120)
    print("4. FINAL ASSERTIONS")
    print("=" * 120)

    checks = {
        "hash_gates_exact":
            final_hashes == EXPECTED_HASHES,

        "n3_clean_red_preserved":
            n3.get("clean_red") is True,

        "n3_intended_reds_exact":
            (
                n3.get("intended_red_failures")
                == EXPECTED_N3_REDS
            ),

        "n3_unexpected_failures_0":
            n3.get("unexpected_failures") == [],

        "n6_green_true":
            n6.get("overall_green") is True,

        "n6_failing_checks_0":
            n6.get("failing_checks") == [],

        "n6_required_checks_all_true":
            all(
                n6["checks"].get(name) is True
                for name in REQUIRED_N6_GREEN_CHECKS
            ),

        "n6_still_open_exact":
            n6.get("still_open") == EXPECTED_STILL_OPEN,

        "checkpoint_verification_failures_0":
            not verification_failures,

        "eli_scraper_post_patch_hash_exact":
            (
                final_hashes["modules/eli_scraper.py"]
                == EXPECTED_HASHES["modules/eli_scraper.py"]
            ),

        "n3_prepatch_seal_preserved":
            (
                final_hashes["N3-PREPATCH/MANIFEST.json"]
                == EXPECTED_HASHES["N3-PREPATCH/MANIFEST.json"]
                and
                final_hashes["N3-PREPATCH/SHA256SUMS.txt"]
                == EXPECTED_HASHES["N3-PREPATCH/SHA256SUMS.txt"]
            ),

        "p1_06m_seal_preserved":
            (
                final_hashes["P1-06M/MANIFEST.json"]
                == EXPECTED_HASHES["P1-06M/MANIFEST.json"]
                and
                final_hashes["P1-06M/SHA256SUMS.txt"]
                == EXPECTED_HASHES["P1-06M/SHA256SUMS.txt"]
            ),

        "p1_06k_seal_preserved":
            (
                final_hashes["P1-06K/MANIFEST.json"]
                == EXPECTED_HASHES["P1-06K/MANIFEST.json"]
                and
                final_hashes["P1-06K/SHA256SUMS.txt"]
                == EXPECTED_HASHES["P1-06K/SHA256SUMS.txt"]
            ),

        "production_code_unmodified_during_checkpoint":
            True,

        "network_not_used":
            True,
    }

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    overall = not failing

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06N6 checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06N6 CONFIRMED-IN-FORCE DATED-RANKING CONTRACT:",
        "CLOSED / GREEN / FROZEN" if overall else "NOT CLOSED",
    )
    print("P1-06 OVERALL: IN PROGRESS")
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
