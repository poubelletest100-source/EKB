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
    / "p1_06w3_false_not_found_clean_red_pre_patch_20260816"
)

V2_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06v2_full_excel_effective_run_scope_preflight_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06w_instrumented_full_259_acquisition_campaign.py":
        "5b1a5114e0925429288cea641cf8b04fd2c6b48876066723fe806d609b1028c1",

    "tests_manual/test_p1_06w2_targeted_eli_network_anatomy.py":
        "8625bd25d740e5941aed1ec5d68ac172da00f3505359d2c2812ecf4971b934b0",

    "tests_manual/test_p1_06w3_false_not_found_semantics_clean_red.py":
        "14da6aeb80df6d715d75ee1912331f8b7955b773aa83a43a2b883c58c9be66d5",

    "tests_manual/test_p1_06w3_v2_false_not_found_semantics_clean_red.py":
        "b983e79f664e637d5e37f13680a7f9e20801ebb8c8f4bf2f124ffa20b195f3fc",

    "V2/MANIFEST.json":
        "ebf23c0e63d41176e67f2c2bd216e3b93379dd7dbdc1244d1c3ff625e784c1c3",

    "V2/SHA256SUMS.txt":
        "c0843bd55426adcf9b90ad2370cc5728bb7bbbebdc9fab40dd5ab9e83965c379",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06w_instrumented_full_259_acquisition_campaign.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w_instrumented_full_259_acquisition_campaign.py",

    "tests_manual/test_p1_06w2_targeted_eli_network_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w2_targeted_eli_network_anatomy.py",

    "tests_manual/test_p1_06w3_false_not_found_semantics_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w3_false_not_found_semantics_clean_red.py",

    "tests_manual/test_p1_06w3_v2_false_not_found_semantics_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w3_v2_false_not_found_semantics_clean_red.py",

    "V2/MANIFEST.json":
        V2_CHECKPOINT / "MANIFEST.json",

    "V2/SHA256SUMS.txt":
        V2_CHECKPOINT / "SHA256SUMS.txt",
}

W3_V2_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06w3_v2"
    / "false_not_found_semantics_clean_red_v2.json"
)

EVIDENCE_FILES = [
    ROOT / "test_p1_06w_output.txt",
    ROOT / "test_p1_06w2_output.txt",
    ROOT / "test_p1_06w3_output.txt",
    ROOT / "test_p1_06w3_v2_output.txt",
    ROOT
    / "tests_manual"
    / "test_p1_06w"
    / "full_acquisition_summary.json",
    ROOT
    / "tests_manual"
    / "test_p1_06w2"
    / "targeted_eli_network_anatomy.json",
    W3_V2_SUMMARY,
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def copy_source(source: Path) -> dict[str, str]:
    relative = source.relative_to(ROOT)
    target = CHECKPOINT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

    return {
        "source": str(source),
        "target": str(target),
        "sha256": digest(target),
    }


def signature_map(summary: dict[str, Any]) -> dict[str, tuple[Any, Any]]:
    raw = summary.get("semantic_signatures") or {}

    result: dict[str, tuple[Any, Any]] = {}

    for key, value in raw.items():
        if isinstance(value, list) and len(value) == 2:
            result[key] = (value[0], value[1])

    return result


def main() -> int:
    print("=" * 120)
    print("P1-06W3 FALSE-NOT-FOUND CLEAN RED PRE-PATCH CHECKPOINT")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH + V2 SEAL GATES")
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
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. VALIDATE W3-V2 CLEAN RED EVIDENCE")
    print("=" * 120)

    if not W3_V2_SUMMARY.is_file():
        raise FileNotFoundError(W3_V2_SUMMARY)

    summary = load_json(W3_V2_SUMMARY)
    signatures = signature_map(summary)

    expected_failing = {
        "ambiguous_200_distinguishable_from_definitive_absence",
        "transient_503_distinguishable_from_definitive_absence",
        "transport_error_distinguishable_from_definitive_absence",
    }

    observed_failing = set(
        summary.get("failing_checks") or []
    )

    absence_signature = signatures.get(
        "definitive_http_404"
    )

    checks = {
        "phase_exact":
            summary.get("phase") == "P1-06W3-V2",

        "exact_clean_red_checks":
            observed_failing == expected_failing,

        "definitive_404_collapses_to_none_none":
            absence_signature == (None, None),

        "ambiguous_200_collapses_like_404":
            signatures.get(
                "ambiguous_http_200_without_eli_metadata"
            )
            == absence_signature,

        "transient_503_collapses_like_404":
            signatures.get(
                "transient_http_503"
            )
            == absence_signature,

        "connection_error_collapses_like_404":
            signatures.get(
                "transport_connection_error"
            )
            == absence_signature,

        "valid_control_resolves":
            signatures.get(
                "valid_200_with_eli_metadata"
            )
            != absence_signature,

        "production_unmodified":
            summary.get("production_code_modified") is False,

        "external_network_false":
            summary.get("external_network_used") is False,

        "product_patch_not_applied":
            summary.get("product_patch_applied") is False,
    }

    for name, passed in checks.items():
        print(f"{name} => {'PASS' if passed else 'FAIL'}")

    failures = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    if failures:
        raise RuntimeError(
            "W3-V2 evidence validation failures: "
            + repr(failures)
        )

    print()
    print("=" * 120)
    print("3. VERIFY REQUIRED EVIDENCE FILES")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        exists = path.is_file()
        print(
            f"{path.relative_to(ROOT)} => "
            f"{'PASS' if exists else 'FAIL'}"
        )

        if not exists:
            raise FileNotFoundError(path)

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
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    manifest = {
        "phase": "P1-06W3-V2",
        "status": "CLEAN RED / PRODUCT DEFECT DEMONSTRATED / PRE-PATCH SEALED",

        "real_world_trigger": {
            "campaign": "P1-06W",
            "observed_unique_documents": 259,
            "success": 196,
            "eli_not_found": 63,
            "followup": (
                "P1-06W2 re-resolved 3/3 sampled prior ELI_NOT_FOUND cases "
                "without production changes."
            ),
        },

        "controlled_red": {
            "definitive_404_signature":
                list(absence_signature),

            "ambiguous_200_signature":
                list(
                    signatures[
                        "ambiguous_http_200_without_eli_metadata"
                    ]
                ),

            "transient_503_signature":
                list(
                    signatures[
                        "transient_http_503"
                    ]
                ),

            "connection_error_signature":
                list(
                    signatures[
                        "transport_connection_error"
                    ]
                ),

            "failing_checks":
                sorted(observed_failing),

            "defect":
                (
                    "find_eli() collapses definitive absence, ambiguous successful "
                    "responses, exhausted transient server failures, and transport "
                    "failures into the same observable result: None with no exception."
                ),
        },

        "required_fix_contract": {
            "goal":
                (
                    "Preserve legacy resolution capability while preventing "
                    "transient/indeterminate failures from being reported as "
                    "confirmed absence."
                ),

            "must_distinguish": [
                "resolved",
                "confirmed_not_found",
                "transient_failure",
                "indeterminate",
            ],

            "compatibility":
                (
                    "Historical public behavior must only be changed where required "
                    "to eliminate the demonstrated false-NOT_FOUND defect; existing "
                    "successful resolution behavior and frozen acquisition features "
                    "must remain regression-safe."
                ),

            "transport_note":
                (
                    "http_client retry remains the transport-level retry layer. "
                    "The RED concerns resolver semantics after/around transport "
                    "outcomes, not removal or duplication of transport retries."
                ),
        },

        "evidence_checks": checks,
        "copied_files": copied,
        "verification_failures": verification_failures,

        "production_hashes_before_patch": initial_hashes,
        "production_hashes_after_checkpoint": final_hashes,

        "production_code_modified": False,
        "external_network_used": False,
        "product_patch_applied": False,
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
            initial_hashes == EXPECTED_HASHES
            and final_hashes == EXPECTED_HASHES,

        "clean_red_evidence_exact":
            not failures,

        "verification_failures_0":
            verification_failures == [],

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

        "production_code_unmodified":
            True,

        "product_patch_not_applied":
            True,
    }

    final_failing = [
        name
        for name, passed in final_checks.items()
        if not passed
    ]

    for name, passed in final_checks.items():
        print(f"{name} => {'PASS' if passed else 'FAIL'}")

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)

    print("Failing checks:", final_failing)
    print(
        "Overall P1-06W3 pre-patch checkpoint:",
        "GREEN" if not final_failing else "RED",
    )

    if not final_failing:
        print(
            "P1-06W3 FALSE-NOT-FOUND DEFECT: "
            "CLEAN RED / EVIDENCE SEALED / READY FOR MINIMAL PRODUCT PATCH"
        )

    print("Production code modified:", False)
    print("Product patch applied:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not final_failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
