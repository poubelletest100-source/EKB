from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06N3"

CHECKPOINT_NAME = (
    "p1_06n3_unknown_oj_status_clean_red_pre_patch_20260816"
)

CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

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

N_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06n"
    / "unknown_oj_status_selection_impact_anatomy.json"
)

N2_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06n2"
    / "unknown_oj_status_selection_impact_corrected_anatomy.json"
)

N3_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06n3"
    / "unknown_oj_status_must_not_count_as_confirmed_true_clean_red.json"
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
        "e533d38e9705eb8341d93b9f73e8551a75b8484c0260bd4fc0df9c4bef9ef5ba",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06n_unknown_oj_status_selection_impact_anatomy.py":
        "c0d0eeb44ed79c19cf606f3917e0f716d11d5b0db94b6e5a4eaf05023aa3db21",

    "tests_manual/test_p1_06n2_corrected_unknown_oj_status_selection_impact_anatomy.py":
        "b6e7f7ff5ad11168245589ed1c76a86bfab842b91bbba6a60f09364baea28e17",

    "tests_manual/test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py":
        "1dae10cce35bcc22ff6ae345f0ba90441daf3a7a733892181fef4646b641aa5c",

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
        ROOT
        / "tests_manual"
        / "test_p1_06n_unknown_oj_status_selection_impact_anatomy.py",

    "tests_manual/test_p1_06n2_corrected_unknown_oj_status_selection_impact_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06n2_corrected_unknown_oj_status_selection_impact_anatomy.py",

    "tests_manual/test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py",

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

    "tests_manual/test_p1_06n/unknown_oj_status_selection_impact_anatomy.json",
    "tests_manual/test_p1_06n2/unknown_oj_status_selection_impact_corrected_anatomy.json",
    "tests_manual/test_p1_06n3/unknown_oj_status_must_not_count_as_confirmed_true_clean_red.json",

    "test_p1_06n_output.txt",
    "test_p1_06n2_output.txt",
    "test_p1_06n3_output.txt",
]

SEAL_PATHS = [
    P1_06M_CHECKPOINT / "MANIFEST.json",
    P1_06M_CHECKPOINT / "SHA256SUMS.txt",
    P1_06K_CHECKPOINT / "MANIFEST.json",
    P1_06K_CHECKPOINT / "SHA256SUMS.txt",
]

EXPECTED_N_FAILING = [
    "positive_control_both_false_latest",
    "positive_control_old_true_selected",
    "unknown_oj_missing_behavior_recorded",
    "unknown_oj_http_failure_behavior_recorded",
    "all_scenarios_order_invariant",
    "all_scenarios_exception_free",
]

EXPECTED_N2_OBSERVATIONS = {
    "all_runs_start_at_reference_date_discovery_url": True,
    "all_scenarios_exception_free": True,
    "all_scenarios_order_invariant": True,
    "both_explicit_false_selects_latest": True,
    "explicit_old_true_latest_false_selects_old": True,
    "oj_http_failure_case_queries_oj": True,
    "oj_http_failure_unknown_is_currently_treated_as_true": True,
    "oj_missing_meta_case_queries_oj": True,
    "oj_missing_meta_unknown_is_currently_treated_as_true": True,
}

EXPECTED_N3_REDS = [
    "unknown_oj_missing_must_not_outrank_latest",
    "unknown_oj_http_failure_must_not_outrank_latest",
]

REQUIRED_N3_PASS_CHECKS = [
    "all_initial_hashes_exact",
    "p1_06n2_anatomy_evidence_gate",
    "positive_control_both_explicit_false_selects_latest",
    "positive_control_explicit_old_true_still_outranks_latest_false",
    "unknown_cases_still_query_oj",
    "all_cases_order_invariant",
    "production_hashes_unchanged",
    "production_code_unmodified",
    "network_not_used",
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


def validate_evidence() -> tuple[dict, dict, dict]:
    for path in (
        N_SUMMARY,
        N2_SUMMARY,
        N3_SUMMARY,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    n = load_json(N_SUMMARY)
    n2 = load_json(N2_SUMMARY)
    n3 = load_json(N3_SUMMARY)

    if n.get("phase") != "P1-06N":
        raise RuntimeError(
            f"Unexpected N phase: {n.get('phase')!r}"
        )

    if n.get("failing_checks") != EXPECTED_N_FAILING:
        raise RuntimeError(
            f"Unexpected P1-06N failing checks: "
            f"{n.get('failing_checks')!r}"
        )

    if n.get("overall_anatomy_green") is not False:
        raise RuntimeError(
            "Historical P1-06N must remain harness RED."
        )

    if n.get("production_code_modified") is not False:
        raise RuntimeError(
            "P1-06N says production changed."
        )

    if n.get("network_used") is not False:
        raise RuntimeError(
            "P1-06N unexpectedly used network."
        )

    if n2.get("phase") != "P1-06N2":
        raise RuntimeError(
            f"Unexpected N2 phase: {n2.get('phase')!r}"
        )

    if n2.get("overall_anatomy_green") is not True:
        raise RuntimeError(
            "P1-06N2 anatomy is not GREEN."
        )

    if n2.get("failing_checks") != []:
        raise RuntimeError(
            f"P1-06N2 failing checks: "
            f"{n2.get('failing_checks')!r}"
        )

    if n2.get("observations") != EXPECTED_N2_OBSERVATIONS:
        raise RuntimeError(
            "P1-06N2 observations mismatch."
        )

    if n2.get("contract_defined") is not False:
        raise RuntimeError(
            "P1-06N2 must remain anatomy-only."
        )

    if n2.get("production_code_modified") is not False:
        raise RuntimeError(
            "P1-06N2 says production changed."
        )

    if n2.get("network_used") is not False:
        raise RuntimeError(
            "P1-06N2 unexpectedly used network."
        )

    if n3.get("phase") != "P1-06N3":
        raise RuntimeError(
            f"Unexpected N3 phase: {n3.get('phase')!r}"
        )

    if n3.get("clean_red") is not True:
        raise RuntimeError(
            "P1-06N3 is not a clean RED."
        )

    if n3.get("intended_red_names") != EXPECTED_N3_REDS:
        raise RuntimeError(
            "P1-06N3 intended RED names mismatch."
        )

    if n3.get("intended_red_failures") != EXPECTED_N3_REDS:
        raise RuntimeError(
            "P1-06N3 intended RED failures mismatch."
        )

    if n3.get("failing_checks") != EXPECTED_N3_REDS:
        raise RuntimeError(
            "P1-06N3 failing checks mismatch."
        )

    if n3.get("unexpected_failures") != []:
        raise RuntimeError(
            f"P1-06N3 unexpected failures: "
            f"{n3.get('unexpected_failures')!r}"
        )

    checks = n3.get("checks", {})

    for name in REQUIRED_N3_PASS_CHECKS:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"P1-06N3 required PASS is not true: {name}"
            )

    for name in EXPECTED_N3_REDS:
        if checks.get(name) is not False:
            raise RuntimeError(
                f"P1-06N3 intended RED is not false: {name}"
            )

    if n3.get("production_code_modified") is not False:
        raise RuntimeError(
            "P1-06N3 says production changed."
        )

    if n3.get("network_used") is not False:
        raise RuntimeError(
            "P1-06N3 clean RED must be offline."
        )

    return n, n2, n3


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
                    "relative_path":
                        row["relative_path"],
                    "type":
                        "MISSING",
                }
            )
            continue

        actual = digest(path)

        if actual != row["sha256"]:
            failures.append(
                {
                    "relative_path":
                        row["relative_path"],
                    "type":
                        "HASH_MISMATCH",
                    "expected":
                        row["sha256"],
                    "actual":
                        actual,
                }
            )

    return failures


def main() -> int:
    print("=" * 120)
    print(
        "P1-06N3 UNKNOWN /OJ STATUS CLEAN RED "
        "PRE-PATCH CHECKPOINT"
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
    print("2. N / N2 / N3 EVIDENCE VALIDATION")
    print("=" * 120)

    n, n2, n3 = validate_evidence()

    print("N phase:", n["phase"])
    print(
        "N anatomy GREEN:",
        n["overall_anatomy_green"],
    )
    print(
        "N failing checks:",
        n["failing_checks"],
    )

    print("N2 phase:", n2["phase"])
    print(
        "N2 anatomy GREEN:",
        n2["overall_anatomy_green"],
    )
    print(
        "N2 observations:",
        json.dumps(
            n2["observations"],
            ensure_ascii=False,
            sort_keys=True,
        ),
    )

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
    print(
        "production_code_modified:",
        n3["production_code_modified"],
    )
    print(
        "network_used:",
        n3["network_used"],
    )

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
                "UNKNOWN /OJ STATUS MUST NOT COUNT AS CONFIRMED TRUE "
                "CLEAN RED / PRE-PATCH"
            ),

        "checkpoint_name":
            CHECKPOINT_NAME,

        "created_at_utc":
            datetime.now(timezone.utc).isoformat(),

        "frozen_pre_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],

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
            "p1_06n": {
                "status":
                    "HARNESS RED / NOT PRODUCT EVIDENCE",

                "cause":
                    (
                        "Synthetic discovery server did not model "
                        "find_eli's reference-date discovery URL."
                    ),

                "failing_checks":
                    EXPECTED_N_FAILING,

                "summary_path":
                    (
                        "tests_manual/test_p1_06n/"
                        "unknown_oj_status_selection_impact_anatomy.json"
                    ),

                "summary_sha256":
                    digest(N_SUMMARY),
            },

            "p1_06n2": {
                "status":
                    "ANATOMY GREEN",

                "key_observations":
                    EXPECTED_N2_OBSERVATIONS,

                "summary_path":
                    (
                        "tests_manual/test_p1_06n2/"
                        "unknown_oj_status_selection_impact_corrected_anatomy.json"
                    ),

                "summary_sha256":
                    digest(N2_SUMMARY),
            },

            "p1_06n3": {
                "status":
                    "CLEAN RED",

                "intended_product_reds":
                    EXPECTED_N3_REDS,

                "unexpected_failures":
                    [],

                "summary_path":
                    (
                        "tests_manual/test_p1_06n3/"
                        "unknown_oj_status_must_not_count_as_confirmed_true_clean_red.json"
                    ),

                "summary_sha256":
                    digest(N3_SUMMARY),
            },
        },

        "contract": {
            "confirmed_true":
                (
                    "An eligible dated candidate explicitly confirmed "
                    "in force may retain frozen P1-06G priority over a "
                    "newer explicit False candidate."
                ),

            "unknown_not_confirmed_true":
                (
                    "A dated candidate whose status remains unknown "
                    "because the derived /oj lacks eli:in_force or the "
                    "/oj request fails must not receive confirmed-True "
                    "ranking priority."
                ),

            "latest_fallback":
                (
                    "When no eligible dated candidate is confirmed True, "
                    "preserve frozen P1-06G fallback and select the latest "
                    "eligible dated representation."
                ),
        },

        "explicitly_not_defined": [
            "whether unknown is represented internally as False or None",
            "public tri-state TRUE/FALSE/UNKNOWN API",
            "retry/backoff policy for /oj HTTP failures",
            "behavior for multiple eli:in_force meta elements",
            "general network error/status model",
            "language validation",
            "RDF acquisition",
            "rts_download delegation",
        ],

        "patch_scope": {
            "target":
                "modules/eli_scraper.py",

            "required_behavior":
                (
                    "Prevent unresolved /oj status from being interpreted "
                    "as confirmed True by find_eli ranking."
                ),

            "must_preserve": [
                "P1-06M explicit /oj status inheritance",
                "P1-06K mixed-representation precedence",
                "P1-06I future-date filtering",
                "P1-06G chronological ranking",
                "P1-06C content validation",
                "explicit eli:in_force behavior",
            ],
        },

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

        "production_code_modified":
            False,

        "network_used_during_checkpoint":
            False,

        "overall_checkpoint_green":
            True,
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

        "p1_06n_harness_red_preserved":
            (
                n.get("overall_anatomy_green") is False
                and
                n.get("failing_checks") == EXPECTED_N_FAILING
            ),

        "p1_06n2_anatomy_green":
            n2.get("overall_anatomy_green") is True,

        "p1_06n2_observations_exact":
            (
                n2.get("observations")
                == EXPECTED_N2_OBSERVATIONS
            ),

        "p1_06n3_clean_red_true":
            n3.get("clean_red") is True,

        "p1_06n3_intended_reds_exact":
            (
                n3.get("intended_red_failures")
                == EXPECTED_N3_REDS
            ),

        "p1_06n3_unexpected_failures_0":
            n3.get("unexpected_failures") == [],

        "p1_06n3_positive_controls_all_pass":
            all(
                n3["checks"].get(name) is True
                for name in REQUIRED_N3_PASS_CHECKS
            ),

        "checkpoint_verification_failures_0":
            not verification_failures,

        "eli_scraper_pre_patch_hash_exact":
            (
                final_hashes["modules/eli_scraper.py"]
                == EXPECTED_HASHES["modules/eli_scraper.py"]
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

        "production_code_unmodified":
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
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-06N3 pre-patch checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06 UNKNOWN /OJ STATUS RANKING PATCH GATE:",
        "READY" if overall else "NOT READY",
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
