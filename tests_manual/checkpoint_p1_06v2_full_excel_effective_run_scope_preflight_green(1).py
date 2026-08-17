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
    / "p1_06v2_full_excel_effective_run_scope_preflight_green_20260816"
)

U3_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06u3_eli_acquisition_source_audit_green_20260816"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "tests_manual/test_p1_06v2_full_excel_effective_run_scope_preflight.py":
        "dc0cbf9bbdaa0a70ab36b7b25cd233d3559beb87ca73e118f70fcc759b7c5da8",

    "U3/MANIFEST.json":
        "174b68940c51908c316bb620db7703e17fa26cd0d8b384e657933c828391e849",

    "U3/SHA256SUMS.txt":
        "fd155eb0baf5d57149ecbaf79bf73ea2094e0273cd762233b44d3f1e75a58c79",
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

    "tests_manual/test_p1_06v2_full_excel_effective_run_scope_preflight.py":
        ROOT
        / "tests_manual"
        / "test_p1_06v2_full_excel_effective_run_scope_preflight.py",

    "U3/MANIFEST.json":
        U3_CHECKPOINT / "MANIFEST.json",

    "U3/SHA256SUMS.txt":
        U3_CHECKPOINT / "SHA256SUMS.txt",
}

SUMMARY_PATH = (
    ROOT
    / "tests_manual"
    / "test_p1_06v2"
    / "full_excel_effective_run_scope_preflight.json"
)

OUTPUT_PATH = (
    ROOT
    / "test_p1_06v2_output.txt"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def copy_source(source: Path, checkpoint_root: Path) -> Path:
    relative = source.relative_to(ROOT)
    target = checkpoint_root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    return target


def main() -> int:
    print("=" * 120)
    print("P1-06V2 FULL EXCEL EFFECTIVE RUN SCOPE PREFLIGHT GREEN CHECKPOINT")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + U3 SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual
        passed = actual == expected

        print(f"{name} => {'PASS' if passed else 'FAIL'}")
        print("  SHA256:", actual)

        if not passed:
            raise RuntimeError(f"Hash mismatch: {name}")

    print()
    print("=" * 120)
    print("2. LOAD + VALIDATE V2 EVIDENCE")
    print("=" * 120)

    if not SUMMARY_PATH.is_file():
        raise FileNotFoundError(SUMMARY_PATH)

    if not OUTPUT_PATH.is_file():
        raise FileNotFoundError(OUTPUT_PATH)

    summary = load_json(SUMMARY_PATH)
    checks = summary.get("checks", {})
    runtime_input = summary.get("runtime_input", {})
    effective = summary.get("effective_scope", {})
    consistency = summary.get("celex_consistency", {})
    source_compare = summary.get("root_source_comparison", {})

    main_consistency = consistency.get("main") or {}
    related_consistency = consistency.get("related") or {}
    source_celex = source_compare.get("celex_validation") or {}

    validation = {
        "phase_exact":
            summary.get("phase") == "P1-06V2",

        "overall_green":
            summary.get("overall_preflight_green") is True,

        "failing_checks_empty":
            summary.get("failing_checks") == [],

        "all_original_checks_green":
            all(checks.values()),

        "runtime_input_exact":
            str(runtime_input.get("resolved_path", "")).lower().endswith(
                r"\data\rts_links.xlsx"
            ),

        "runtime_rows_349":
            runtime_input.get("rows") == 349,

        "main_unique_19":
            effective.get("main_unique_tuples") == 19,

        "related_unique_240":
            effective.get("related_unique_tuples") == 240,

        "related_only_240":
            effective.get("related_only_tuples") == 240,

        "main_related_overlap_0":
            effective.get("main_related_overlap") == 0,

        "effective_unique_documents_259":
            effective.get("effective_unique_documents") == 259,

        "type_distribution_exact":
            effective.get("type_distribution")
            == {
                "Decision": 3,
                "Directive": 10,
                "Regulation": 246,
            },

        "main_celex_checked_349":
            main_consistency.get("checked") == 349,

        "main_celex_exact_349":
            main_consistency.get("exact_matches") == 349,

        "main_celex_mismatches_0":
            main_consistency.get("mismatches") == [],

        "related_celex_checked_343":
            related_consistency.get("checked") == 343,

        "related_celex_exact_343":
            related_consistency.get("exact_matches") == 343,

        "related_celex_mismatches_0":
            related_consistency.get("mismatches") == [],

        "root_source_dora_mismatch_observed":
            len(source_celex.get("mismatches", [])) == 1
            and source_celex.get("mismatches", [])[0].get("actual_celex")
            == "32022R2554"
            and source_celex.get("mismatches", [])[0].get("expected_celex")
            == "32022L2554",

        "acquisition_not_started":
            summary.get("acquisition_started") is False,

        "production_unmodified":
            summary.get("production_code_modified") is False,

        "network_false":
            summary.get("network_used") is False,
    }

    for name, passed in validation.items():
        print(f"{name} => {'PASS' if passed else 'FAIL'}")

    failures = [
        name
        for name, passed in validation.items()
        if not passed
    ]

    if failures:
        raise RuntimeError(
            "V2 evidence validation failures: "
            + repr(failures)
        )

    print()
    print("=" * 120)
    print("3. CREATE GREEN PREFLIGHT CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists: {CHECKPOINT}"
        )

    CHECKPOINT.mkdir(parents=True, exist_ok=False)

    sources = list(HASH_PATHS.values())
    sources.extend(
        [
            SUMMARY_PATH,
            OUTPUT_PATH,
            Path(__file__).resolve(),
        ]
    )

    unique_sources = []
    seen = set()

    for source in sources:
        resolved = source.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        unique_sources.append(source)

    copied = []

    for source in unique_sources:
        target = copy_source(source, CHECKPOINT)
        copied.append(
            {
                "source": str(source),
                "target": str(target),
                "sha256": digest(target),
            }
        )

    verification_failures = []

    for row in copied:
        source = Path(row["source"])
        target = Path(row["target"])

        if digest(source) != digest(target):
            verification_failures.append(str(target))

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    manifest = {
        "phase": "P1-06V2",
        "status": "GREEN / PREFLIGHT SEALED / ACQUISITION NOT STARTED",

        "runtime_input": {
            "path": runtime_input.get("resolved_path"),
            "sha256": runtime_input.get("sha256"),
            "rows": 349,
        },

        "effective_scope": {
            "main_unique": 19,
            "related_unique": 240,
            "related_only": 240,
            "main_related_overlap": 0,
            "effective_unique_documents": 259,
            "type_distribution": {
                "Decision": 3,
                "Directive": 10,
                "Regulation": 246,
            },
        },

        "runtime_data_quality": {
            "main_celex_tuple": "349/349 exact",
            "related_celex_tuple": "343/343 exact where Related_to_CELEX is populated",
            "invalid_main_tuples": 0,
            "invalid_related_tuples": 0,
            "invalid_effective_tuples": 0,
        },

        "root_source_data_debt": {
            "file": "TEXTS_EURLEX.xlsx",
            "issue":
                (
                    "One row for DORA is typed Directive/2022/2554 while explicit "
                    "CELEX is 32022R2554. Runtime data/RTS_links.xlsx is correct."
                ),
            "product_red": False,
            "runtime_blocker": False,
        },

        "temporary_excel_file_observed":
            "~$TEXTS_EURLEX.xlsx",

        "closure_decision":
            (
                "DEFERRED UNTIL FULL 259-DOCUMENT ACQUISITION "
                "AND FAILURE ANALYSIS"
            ),

        "evidence_validation": validation,
        "copied_files": copied,
        "verification_failures": verification_failures,

        "production_code_modified": False,
        "acquisition_started": False,
        "network_used": False,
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
    )

    sums_path = CHECKPOINT / "SHA256SUMS.txt"

    checkpoint_files = sorted(
        path
        for path in CHECKPOINT.rglob("*")
        if path.is_file()
        and path.name != "SHA256SUMS.txt"
    )

    sums_lines = [
        f"{digest(path)}  {path.relative_to(CHECKPOINT).as_posix()}"
        for path in checkpoint_files
    ]

    sums_path.write_text(
        "\n".join(sums_lines) + "\n",
        encoding="utf-8",
    )

    print("Checkpoint:", CHECKPOINT)
    print("Copied files:", len(copied))
    print("Verification failures:", len(verification_failures))
    print("MANIFEST.json SHA256:", digest(manifest_path))
    print("SHA256SUMS.txt SHA256:", digest(sums_path))

    print()
    print("=" * 120)
    print("4. FINAL ASSERTIONS")
    print("=" * 120)

    final_checks = {
        "hash_gates_exact":
            initial_hashes == EXPECTED_HASHES
            and final_hashes == EXPECTED_HASHES,

        "v2_evidence_green":
            not failures,

        "effective_scope_259_sealed":
            validation["effective_unique_documents_259"],

        "runtime_celex_consistency_exact":
            validation["main_celex_mismatches_0"]
            and validation["related_celex_mismatches_0"],

        "root_source_dora_data_debt_recorded":
            validation["root_source_dora_mismatch_observed"],

        "checkpoint_verification_failures_0":
            verification_failures == [],

        "production_code_unmodified":
            True,

        "acquisition_not_started":
            True,

        "network_not_used":
            True,
    }

    failing_checks = [
        name
        for name, passed in final_checks.items()
        if not passed
    ]

    for name, passed in final_checks.items():
        print(f"{name} => {'PASS' if passed else 'FAIL'}")

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)

    print("Failing checks:", failing_checks)
    print(
        "Overall P1-06V2 preflight checkpoint:",
        "GREEN" if not failing_checks else "RED",
    )

    if not failing_checks:
        print(
            "P1-06V2 FULL EXCEL EFFECTIVE RUN SCOPE: "
            "GREEN / SEALED / READY FOR ACQUISITION PREPARATION"
        )

    print("Effective unique documents:", 259)
    print(
        "P1-06 closure decision: "
        "DEFERRED UNTIL FULL 259-DOCUMENT ACQUISITION AND FAILURE ANALYSIS"
    )
    print("Production code modified:", False)
    print("Acquisition started:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing_checks else 1


if __name__ == "__main__":
    raise SystemExit(main())
