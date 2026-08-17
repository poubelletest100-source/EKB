from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06O5"

CHECKPOINT_NAME = (
    "p1_06o5_validated_local_download_cache_clean_red_pre_patch_20260816"
)

CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

P1_06N6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06n6_confirmed_in_force_dated_ranking_green_20260816"
)

O2_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06o2"
    / "corrected_transport_retry_timeout_cache_source_anatomy.json"
)

O3_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06o3"
    / "cache_callsite_and_duplicate_download_anatomy.json"
)

O4_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06o4"
    / "cache_validation_reuse_anatomy.json"
)

O5_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06o5"
    / "validated_local_download_cache_clean_red.json"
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

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "539212b2c330a2a6853701e406932b0f802f445baaee02ccfeef197969a82d90",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06o_transport_retry_timeout_cache_source_anatomy.py":
        "7b8b55b8ebfd80d142d9fae990a5740978c8f986cb61de98088464b22dd724b2",

    "tests_manual/test_p1_06o2_corrected_transport_retry_timeout_cache_source_anatomy.py":
        "1faab43b5f3eeba1d924957b92dc9fdd374c29a3f07595495c02066db4efe2bf",

    "tests_manual/test_p1_06o3_cache_callsite_and_duplicate_download_anatomy.py":
        "77cd60a17fe17c69b78a24ad992db9477f1283736d5490ac8352e4194c77c26c",

    "tests_manual/test_p1_06o4_cache_validation_reuse_anatomy.py":
        "6dab81b51775e324733693d864fd0b11169bee3a84573d5a22dc720c898312d6",

    "tests_manual/test_p1_06o5_validated_local_download_cache_clean_red.py":
        "9e836269521e436654479c032c311b0b01d07877a5be9148966df5f7ca0a57f1",

    "N6/MANIFEST.json":
        "14f37ceb65576b01cea7355981d6d8dad20cfb86fd525bc7c41cb33b039937b9",

    "N6/SHA256SUMS.txt":
        "c179e3b4c6ce809c37416275f91732a820141185c68fc84837792f66e302350c",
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

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06o_transport_retry_timeout_cache_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o_transport_retry_timeout_cache_source_anatomy.py",

    "tests_manual/test_p1_06o2_corrected_transport_retry_timeout_cache_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o2_corrected_transport_retry_timeout_cache_source_anatomy.py",

    "tests_manual/test_p1_06o3_cache_callsite_and_duplicate_download_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o3_cache_callsite_and_duplicate_download_anatomy.py",

    "tests_manual/test_p1_06o4_cache_validation_reuse_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o4_cache_validation_reuse_anatomy.py",

    "tests_manual/test_p1_06o5_validated_local_download_cache_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o5_validated_local_download_cache_clean_red.py",

    "N6/MANIFEST.json":
        P1_06N6_CHECKPOINT / "MANIFEST.json",

    "N6/SHA256SUMS.txt":
        P1_06N6_CHECKPOINT / "SHA256SUMS.txt",
}

MANDATORY_RELATIVE_PATHS = [
    "main.py",
    "config.py",
    "modules/chunking.py",
    "modules/legal_addresses.py",
    "modules/xml_parser.py",
    "modules/http_client.py",
    "modules/eli_scraper.py",
    "modules/rts_download.py",

    "tests_manual/test_p1_06o_transport_retry_timeout_cache_source_anatomy.py",
    "tests_manual/test_p1_06o2_corrected_transport_retry_timeout_cache_source_anatomy.py",
    "tests_manual/test_p1_06o3_cache_callsite_and_duplicate_download_anatomy.py",
    "tests_manual/test_p1_06o4_cache_validation_reuse_anatomy.py",
    "tests_manual/test_p1_06o5_validated_local_download_cache_clean_red.py",

    "tests_manual/test_p1_06o2/corrected_transport_retry_timeout_cache_source_anatomy.json",
    "tests_manual/test_p1_06o3/cache_callsite_and_duplicate_download_anatomy.json",
    "tests_manual/test_p1_06o4/cache_validation_reuse_anatomy.json",
    "tests_manual/test_p1_06o5/validated_local_download_cache_clean_red.json",

    "test_p1_06o_output.txt",
    "test_p1_06o2_output.txt",
    "test_p1_06o3_output.txt",
    "test_p1_06o4_output.txt",
    "test_p1_06o5_output.txt",
]

SEAL_PATHS = [
    P1_06N6_CHECKPOINT / "MANIFEST.json",
    P1_06N6_CHECKPOINT / "SHA256SUMS.txt",
]

EXPECTED_O5_REDS = [
    "valid_pdf_cache_short_circuits_network",
    "valid_xml_cache_short_circuits_network",
    "second_identical_pdf_download_reuses_first",
]

EXPECTED_O5_SAFETY_PASSES = [
    "all_initial_hashes_exact",
    "invalid_pdf_cache_is_refreshed",
    "invalid_xml_cache_is_refreshed",
    "zero_byte_pdf_cache_is_refreshed",
    "part_only_is_not_cache_hit",
    "production_hashes_unchanged",
    "production_code_unmodified",
    "network_not_used",
]

EXPECTED_O3_OBSERVATIONS = {
    "higher_levels_have_explicit_cache_short_circuit": False,
    "duplicate_download_performs_two_gets": True,
    "duplicate_download_overwrites_existing_final": True,
    "duplicate_download_leaves_no_part_file": True,
    "preexisting_valid_file_does_not_prevent_get": True,
    "preexisting_valid_file_http_failure_raises": True,
    "preexisting_valid_file_survives_http_failure": True,
}

EXPECTED_O4_OBSERVATIONS = {
    "validator_reads_response_attributes": True,
    "valid_pdf_can_validate_with_none": False,
    "valid_xml_can_validate_with_none": False,
    "valid_pdf_can_validate_with_empty_headers": True,
    "valid_xml_can_validate_with_empty_headers": True,
    "html_as_pdf_rejected_with_empty_headers": True,
    "html_as_xml_rejected_with_empty_headers": True,
    "empty_pdf_rejected_with_empty_headers": True,
}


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


def validate_o2() -> dict:
    if not O2_SUMMARY.is_file():
        raise FileNotFoundError(O2_SUMMARY)

    summary = load_json(O2_SUMMARY)

    if summary.get("phase") != "P1-06O2":
        raise RuntimeError(
            f"Unexpected O2 phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_anatomy_green") is not True:
        raise RuntimeError(
            "P1-06O2 anatomy is not GREEN."
        )

    if summary.get("contract_defined") is not False:
        raise RuntimeError(
            "P1-06O2 must not define a contract."
        )

    diagnosis = summary.get("p1_06o_diagnosis", {})

    if diagnosis.get("product_red") is not False:
        raise RuntimeError(
            "P1-06O must remain classified as non-product RED."
        )

    if diagnosis.get("harness_red") is not True:
        raise RuntimeError(
            "P1-06O harness-RED diagnosis missing."
        )

    observations = summary.get("observations", {})

    required_true = [
        "build_session_has_retry_object",
        "build_session_has_http_adapter",
        "build_session_mounts_adapters",
        "build_session_uses_configured_backoff",
        "build_session_uses_status_forcelist",
        "build_session_respects_retry_after",
        "build_session_retry_methods_are_explicit",
        "download_uses_streaming_get",
        "download_uses_raise_for_status",
        "download_uses_configured_timeout",
        "download_uses_part_file",
        "download_validates_before_replace",
    ]

    for name in required_true:
        if observations.get(name) is not True:
            raise RuntimeError(
                f"Required O2 transport observation not true: {name}"
            )

    if observations.get(
        "download_has_explicit_cache_exists_short_circuit"
    ) is not False:
        raise RuntimeError(
            "O2 cache-gap observation changed."
        )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError(
            "P1-06O2 says production changed."
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06O2 unexpectedly used network."
        )

    return summary


def validate_o3() -> dict:
    if not O3_SUMMARY.is_file():
        raise FileNotFoundError(O3_SUMMARY)

    summary = load_json(O3_SUMMARY)

    if summary.get("phase") != "P1-06O3":
        raise RuntimeError(
            f"Unexpected O3 phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_anatomy_green") is not True:
        raise RuntimeError(
            "P1-06O3 anatomy is not GREEN."
        )

    if summary.get("observations") != EXPECTED_O3_OBSERVATIONS:
        raise RuntimeError(
            "P1-06O3 observations mismatch."
        )

    if summary.get("contract_defined") is not False:
        raise RuntimeError(
            "P1-06O3 must not define a contract."
        )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError(
            "P1-06O3 says production changed."
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06O3 unexpectedly used network."
        )

    return summary


def validate_o4() -> dict:
    if not O4_SUMMARY.is_file():
        raise FileNotFoundError(O4_SUMMARY)

    summary = load_json(O4_SUMMARY)

    if summary.get("phase") != "P1-06O4":
        raise RuntimeError(
            f"Unexpected O4 phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_anatomy_green") is not True:
        raise RuntimeError(
            "P1-06O4 anatomy is not GREEN."
        )

    if summary.get("observations") != EXPECTED_O4_OBSERVATIONS:
        raise RuntimeError(
            "P1-06O4 observations mismatch."
        )

    if summary.get("contract_defined") is not False:
        raise RuntimeError(
            "P1-06O4 must not define a contract."
        )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError(
            "P1-06O4 says production changed."
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06O4 unexpectedly used network."
        )

    return summary


def validate_o5() -> dict:
    if not O5_SUMMARY.is_file():
        raise FileNotFoundError(O5_SUMMARY)

    summary = load_json(O5_SUMMARY)

    if summary.get("phase") != "P1-06O5":
        raise RuntimeError(
            f"Unexpected O5 phase: {summary.get('phase')!r}"
        )

    if summary.get("clean_red") is not True:
        raise RuntimeError(
            "P1-06O5 is not a clean RED."
        )

    if summary.get("intended_red_names") != EXPECTED_O5_REDS:
        raise RuntimeError(
            "P1-06O5 intended RED names mismatch."
        )

    if summary.get("intended_red_failures") != EXPECTED_O5_REDS:
        raise RuntimeError(
            "P1-06O5 intended RED failures mismatch."
        )

    if summary.get("unexpected_failures") != []:
        raise RuntimeError(
            f"P1-06O5 unexpected failures: "
            f"{summary.get('unexpected_failures')!r}"
        )

    if summary.get("failing_checks") != EXPECTED_O5_REDS:
        raise RuntimeError(
            "P1-06O5 failing checks are not exactly the intended REDs."
        )

    checks = summary.get("checks", {})

    for name in EXPECTED_O5_REDS:
        if checks.get(name) is not False:
            raise RuntimeError(
                f"Expected O5 RED check is not false: {name}"
            )

    for name in EXPECTED_O5_SAFETY_PASSES:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"Expected O5 safety/control check is not true: {name}"
            )

    contract = summary.get("contract", {})

    if contract.get("scope") != [
        "pdfa1a",
        "pdfa2a",
        "fmx4",
    ]:
        raise RuntimeError(
            "P1-06O5 cache scope mismatch."
        )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError(
            "P1-06O5 says production changed."
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06O5 unexpectedly used network."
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
        "P1-06O5 VALIDATED LOCAL DOWNLOAD CACHE "
        "CLEAN RED PRE-PATCH CHECKPOINT"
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
    print("2. O / O2 / O3 / O4 / O5 EVIDENCE VALIDATION")
    print("=" * 120)

    o2 = validate_o2()
    o3 = validate_o3()
    o4 = validate_o4()
    o5 = validate_o5()

    print("O initial diagnosis: HARNESS RED / NOT PRODUCT RED")
    print("O2 phase:", o2["phase"])
    print("O2 anatomy GREEN:", o2["overall_anatomy_green"])
    print(
        "O2 cache short-circuit observed:",
        o2["observations"][
            "download_has_explicit_cache_exists_short_circuit"
        ],
    )

    print("O3 phase:", o3["phase"])
    print("O3 anatomy GREEN:", o3["overall_anatomy_green"])
    print(
        "O3 observations:",
        json.dumps(
            o3["observations"],
            ensure_ascii=False,
            sort_keys=True,
        ),
    )

    print("O4 phase:", o4["phase"])
    print("O4 anatomy GREEN:", o4["overall_anatomy_green"])
    print(
        "O4 observations:",
        json.dumps(
            o4["observations"],
            ensure_ascii=False,
            sort_keys=True,
        ),
    )

    print("O5 phase:", o5["phase"])
    print("O5 clean_red:", o5["clean_red"])
    print(
        "O5 intended RED failures:",
        o5["intended_red_failures"],
    )
    print(
        "O5 unexpected failures:",
        o5["unexpected_failures"],
    )
    print(
        "production_code_modified:",
        o5["production_code_modified"],
    )
    print(
        "network_used:",
        o5["network_used"],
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
            "VALIDATED LOCAL DOWNLOAD CACHE CLEAN RED PRE-PATCH",

        "checkpoint_name":
            CHECKPOINT_NAME,

        "created_at_utc":
            datetime.now(timezone.utc).isoformat(),

        "frozen_pre_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],

            "http_client_sha256":
                EXPECTED_HASHES["modules/http_client.py"],

            "p1_06n6_manifest_sha256":
                EXPECTED_HASHES["N6/MANIFEST.json"],

            "p1_06n6_sha256sums_sha256":
                EXPECTED_HASHES["N6/SHA256SUMS.txt"],
        },

        "evidence_history": {
            "p1_06o": {
                "result":
                    "HARNESS RED / NOT PRODUCT RED",

                "cause":
                    (
                        "The initial anatomy searched the eli_scraper AST "
                        "for imported build_session instead of parsing its "
                        "real owner modules/http_client.py."
                    ),
            },

            "p1_06o2": {
                "result":
                    "ANATOMY GREEN",

                "facts": [
                    "build_session owner is modules/http_client.py",
                    "Retry/HTTPAdapter/backoff/status_forcelist already present",
                    "download timeout already configured",
                    "_download_file uses .part and validates before replace",
                    "no explicit cache short-circuit in _download_file",
                ],
            },

            "p1_06o3": {
                "result":
                    "CACHE ANATOMY GREEN",

                "facts": [
                    "no higher-level cache short-circuit",
                    "duplicate same-URL download performs two GETs",
                    "second download overwrites first valid final file",
                    "pre-existing valid final file does not prevent a GET",
                    "HTTP failure is still raised while existing final file survives",
                ],
            },

            "p1_06o4": {
                "result":
                    "CACHE-VALIDATION ANATOMY GREEN",

                "facts": [
                    "P1-06C validator requires response-like headers/url attributes",
                    "local PDF/XML validation works with a minimal response shim",
                    "HTML-as-PDF/XML remains rejected",
                    "zero-byte PDF remains rejected",
                ],
            },

            "p1_06o5": {
                "result":
                    "CLEAN PRODUCT RED",

                "intended_reds":
                    EXPECTED_O5_REDS,

                "unexpected_failures":
                    [],
            },
        },

        "proposed_patch_contract": {
            "scope": [
                "pdfa1a",
                "pdfa2a",
                "fmx4",
            ],

            "valid_final_file":
                (
                    "If the computed final destination already exists and "
                    "passes local P1-06C validation, return it without issuing "
                    "session.get()."
                ),

            "invalid_final_file":
                (
                    "An existing invalid or zero-byte final file is not a "
                    "cache hit and must follow the normal download, validation "
                    "and atomic replace path."
                ),

            "part_file":
                "A .part file is never a cache hit.",

            "out_of_scope": [
                "HTML cache reuse",
                "RDF cache reuse",
                "TTL/freshness expiry",
                "ETag/If-None-Match",
                "Last-Modified/If-Modified-Since",
                "cross-process locking",
                "cache metadata sidecars",
                "changes to retry/backoff/timeouts in modules/http_client.py",
            ],
        },

        "patch_gate":
            "READY",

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

        "p1_06o_harness_red_preserved":
            (
                o2["p1_06o_diagnosis"]["harness_red"] is True
                and o2["p1_06o_diagnosis"]["product_red"] is False
            ),

        "p1_06o2_anatomy_green":
            o2.get("overall_anatomy_green") is True,

        "p1_06o3_cache_gap_evidence_exact":
            o3.get("observations") == EXPECTED_O3_OBSERVATIONS,

        "p1_06o4_local_validation_evidence_exact":
            o4.get("observations") == EXPECTED_O4_OBSERVATIONS,

        "p1_06o5_clean_red_true":
            o5.get("clean_red") is True,

        "p1_06o5_intended_reds_exact":
            (
                o5.get("intended_red_failures")
                == EXPECTED_O5_REDS
            ),

        "p1_06o5_unexpected_failures_0":
            o5.get("unexpected_failures") == [],

        "p1_06o5_safety_controls_all_pass":
            all(
                o5["checks"].get(name) is True
                for name in EXPECTED_O5_SAFETY_PASSES
            ),

        "checkpoint_verification_failures_0":
            not verification_failures,

        "eli_scraper_pre_patch_hash_exact":
            (
                final_hashes["modules/eli_scraper.py"]
                == EXPECTED_HASHES["modules/eli_scraper.py"]
            ),

        "http_client_hash_exact_and_frozen":
            (
                final_hashes["modules/http_client.py"]
                == EXPECTED_HASHES["modules/http_client.py"]
            ),

        "p1_06n6_seal_preserved":
            (
                final_hashes["N6/MANIFEST.json"]
                == EXPECTED_HASHES["N6/MANIFEST.json"]
                and
                final_hashes["N6/SHA256SUMS.txt"]
                == EXPECTED_HASHES["N6/SHA256SUMS.txt"]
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
    print("Failing checks:", failing)
    print(
        "Overall P1-06O5 pre-patch checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06 VALIDATED LOCAL DOWNLOAD CACHE PATCH GATE:",
        "READY" if overall else "NOT READY",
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
