from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06O6"

CHECKPOINT_NAME = (
    "p1_06o6_validated_local_download_cache_green_20260816"
)

CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

O5_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06o5_validated_local_download_cache_clean_red_pre_patch_20260816"
)

N6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06n6_confirmed_in_force_dated_ranking_green_20260816"
)

O5_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06o5"
    / "validated_local_download_cache_clean_red.json"
)

O6_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06o6"
    / "validated_local_download_cache_post_patch_green_gate.json"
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
        "528cb2f3f0060f1aac9e7135cc62bebcc548da2617e0b6887b99fa9b6e4df32e",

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

    "tests_manual/checkpoint_p1_06o5_validated_local_download_cache_clean_red_pre_patch.py":
        "13edfee79b5ed29fc822d6f0e5c291ab228e0ee6d93b0f7f98b3cf152eb17909",

    "tests_manual/apply_p1_06o6_validated_local_download_cache_patch.py":
        "9aec745b70108a43c2e861f1685c2c95c2635f95fcea5b105b904fdd51c98ec7",

    "tests_manual/test_p1_06o6_post_patch_validated_local_download_cache_green_gate.py":
        "3d50d2f94c57aeea642cf8fdaf4857af81cb59f6ea53f9d5db2f23622c5ccba9",

    "O5-PREPATCH/MANIFEST.json":
        "161bb9a474162292a4b95e057c243bada257af5c56dcf158edda82e71de743d5",

    "O5-PREPATCH/SHA256SUMS.txt":
        "40a167604638b573d19810ea60db33d24f23918309d458d9f9a7fc57a60d96c6",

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

    "tests_manual/checkpoint_p1_06o5_validated_local_download_cache_clean_red_pre_patch.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06o5_validated_local_download_cache_clean_red_pre_patch.py",

    "tests_manual/apply_p1_06o6_validated_local_download_cache_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06o6_validated_local_download_cache_patch.py",

    "tests_manual/test_p1_06o6_post_patch_validated_local_download_cache_green_gate.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o6_post_patch_validated_local_download_cache_green_gate.py",

    "O5-PREPATCH/MANIFEST.json":
        O5_PREPATCH / "MANIFEST.json",

    "O5-PREPATCH/SHA256SUMS.txt":
        O5_PREPATCH / "SHA256SUMS.txt",

    "N6/MANIFEST.json":
        N6_CHECKPOINT / "MANIFEST.json",

    "N6/SHA256SUMS.txt":
        N6_CHECKPOINT / "SHA256SUMS.txt",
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
    "tests_manual/checkpoint_p1_06o5_validated_local_download_cache_clean_red_pre_patch.py",
    "tests_manual/apply_p1_06o6_validated_local_download_cache_patch.py",
    "tests_manual/test_p1_06o6_post_patch_validated_local_download_cache_green_gate.py",

    "tests_manual/test_p1_06o2/corrected_transport_retry_timeout_cache_source_anatomy.json",
    "tests_manual/test_p1_06o3/cache_callsite_and_duplicate_download_anatomy.json",
    "tests_manual/test_p1_06o4/cache_validation_reuse_anatomy.json",
    "tests_manual/test_p1_06o5/validated_local_download_cache_clean_red.json",
    "tests_manual/test_p1_06o6/validated_local_download_cache_post_patch_green_gate.json",

    "test_p1_06o_output.txt",
    "test_p1_06o2_output.txt",
    "test_p1_06o3_output.txt",
    "test_p1_06o4_output.txt",
    "test_p1_06o5_output.txt",
    "checkpoint_p1_06o5_output.txt",
    "apply_p1_06o6_output.txt",
    "test_p1_06o6_output.txt",
]

SEAL_PATHS = [
    O5_PREPATCH / "MANIFEST.json",
    O5_PREPATCH / "SHA256SUMS.txt",
    N6_CHECKPOINT / "MANIFEST.json",
    N6_CHECKPOINT / "SHA256SUMS.txt",
]

EXPECTED_O5_REDS = [
    "valid_pdf_cache_short_circuits_network",
    "valid_xml_cache_short_circuits_network",
    "second_identical_pdf_download_reuses_first",
]

REQUIRED_O6_GREEN_CHECKS = [
    "all_initial_hashes_exact",
    "o5_valid_pdf_cache_now_short_circuits_network",
    "o5_valid_xml_cache_now_short_circuits_network",
    "o5_second_identical_pdf_download_reuses_first",
    "pdfa2a_valid_cache_short_circuits_network",
    "invalid_pdf_cache_still_refreshes",
    "invalid_xml_cache_still_refreshes",
    "zero_byte_pdf_cache_still_refreshes",
    "part_only_still_not_cache_hit",
    "html_cache_semantics_not_newly_enabled",
    "n6_direct_explicit_true_preserved",
    "n6_direct_unknown_oj_missing_historical_true_preserved",
    "n6_direct_unknown_oj_http_failure_historical_true_preserved",
    "n6_ranking_unknown_oj_missing_selects_latest",
    "n6_ranking_unknown_oj_http_failure_selects_latest",
    "http_client_retry_transport_hash_preserved",
    "o5_prepatch_seals_preserved",
    "n6_seals_preserved",
    "production_hashes_unchanged_during_gate",
    "production_code_unmodified_during_gate",
    "fake_sessions_only",
    "network_not_used",
]

EXPECTED_STILL_OPEN = [
    "HTML cache reuse",
    "RDF cache reuse",
    "TTL/freshness expiry",
    "ETag/If-None-Match revalidation",
    "Last-Modified/If-Modified-Since revalidation",
    "cross-process cache locking",
    "cache metadata sidecars",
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


def validate_o5_clean_red() -> dict:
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
            "P1-06O5 failing checks mismatch."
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


def validate_o6_green() -> dict:
    if not O6_SUMMARY.is_file():
        raise FileNotFoundError(O6_SUMMARY)

    summary = load_json(O6_SUMMARY)

    if summary.get("phase") != "P1-06O6":
        raise RuntimeError(
            f"Unexpected O6 phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_green") is not True:
        raise RuntimeError(
            "P1-06O6 post-patch summary is not GREEN."
        )

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"P1-06O6 failing checks: "
            f"{summary.get('failing_checks')!r}"
        )

    checks = summary.get("checks", {})

    for name in REQUIRED_O6_GREEN_CHECKS:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"Required O6 GREEN check is not true: {name}"
            )

    if summary.get("still_open") != EXPECTED_STILL_OPEN:
        raise RuntimeError(
            f"Unexpected O6 still_open list: "
            f"{summary.get('still_open')!r}"
        )

    if summary.get("production_code_modified_during_gate") is not False:
        raise RuntimeError(
            "P1-06O6 says production changed during gate."
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P1-06O6 post-patch gate must be offline."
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
        "P1-06O6 VALIDATED LOCAL DOWNLOAD CACHE GREEN CHECKPOINT"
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
    print("2. O5 RED / O6 GREEN EVIDENCE VALIDATION")
    print("=" * 120)

    o5 = validate_o5_clean_red()
    o6 = validate_o6_green()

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

    print("O6 phase:", o6["phase"])
    print("O6 overall_green:", o6["overall_green"])
    print("O6 failing_checks:", o6["failing_checks"])
    print(
        "O6 production_code_modified_during_gate:",
        o6["production_code_modified_during_gate"],
    )
    print("O6 network_used:", o6["network_used"])
    print("O6 still_open:")
    for item in o6["still_open"]:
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
            "VALIDATED LOCAL DOWNLOAD CACHE CLOSED / GREEN / FROZEN",

        "checkpoint_name":
            CHECKPOINT_NAME,

        "created_at_utc":
            datetime.now(timezone.utc).isoformat(),

        "frozen_post_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],

            "pre_patch_eli_scraper_sha256":
                "539212b2c330a2a6853701e406932b0f802f445baaee02ccfeef197969a82d90",

            "http_client_sha256":
                EXPECTED_HASHES["modules/http_client.py"],

            "o5_prepatch_manifest_sha256":
                EXPECTED_HASHES["O5-PREPATCH/MANIFEST.json"],

            "o5_prepatch_sha256sums_sha256":
                EXPECTED_HASHES["O5-PREPATCH/SHA256SUMS.txt"],

            "p1_06n6_manifest_sha256":
                EXPECTED_HASHES["N6/MANIFEST.json"],

            "p1_06n6_sha256sums_sha256":
                EXPECTED_HASHES["N6/SHA256SUMS.txt"],
        },

        "evidence_history": {
            "p1_06o":
                (
                    "HARNESS RED only; build_session was imported from "
                    "modules/http_client.py and absent from eli_scraper AST."
                ),

            "p1_06o2":
                (
                    "ANATOMY GREEN; retries/backoff/timeouts already robust, "
                    "but no explicit local cache short-circuit."
                ),

            "p1_06o3":
                (
                    "CACHE ANATOMY GREEN; no higher-level cache, duplicate "
                    "downloads perform repeated GETs and overwrite valid finals."
                ),

            "p1_06o4":
                (
                    "CACHE-VALIDATION ANATOMY GREEN; local PDF/XML content "
                    "can be validated safely with a response shim while "
                    "HTML-as-PDF/XML and empty files remain rejected."
                ),

            "p1_06o5": {
                "result":
                    "CLEAN PRODUCT RED",

                "intended_reds":
                    EXPECTED_O5_REDS,

                "unexpected_failures":
                    [],
            },

            "p1_06o6_applicator": {
                "sha256":
                    EXPECTED_HASHES[
                        "tests_manual/apply_p1_06o6_validated_local_download_cache_patch.py"
                    ],

                "result":
                    "APPLIED",

                "diff_added_lines":
                    23,

                "diff_removed_lines":
                    0,

                "post_patch_eli_scraper_sha256":
                    EXPECTED_HASHES["modules/eli_scraper.py"],
            },

            "p1_06o6_postpatch_gate": {
                "sha256":
                    EXPECTED_HASHES[
                        "tests_manual/test_p1_06o6_post_patch_validated_local_download_cache_green_gate.py"
                    ],

                "result":
                    "GREEN",

                "failing_checks":
                    [],
            },
        },

        "closed_contract": {
            "scope": [
                "pdfa1a",
                "pdfa2a",
                "fmx4",
            ],

            "validated_cache_hit":
                (
                    "If the computed final destination exists and passes "
                    "local P1-06C validation, _download_file returns it "
                    "without issuing session.get()."
                ),

            "invalid_or_empty_final":
                (
                    "An invalid or zero-byte final file is not a cache hit; "
                    "the existing transport/download/validation/atomic-replace "
                    "path remains active."
                ),

            "part_file":
                (
                    "A .part file is never treated as a cache hit."
                ),

            "transport_preserved":
                (
                    "modules/http_client.py remains byte-identical; retries, "
                    "backoff, status-forcelist, Retry-After and timeouts are "
                    "outside this patch."
                ),

            "html_scope":
                (
                    "HTML cache reuse is not enabled by this contract."
                ),
        },

        "preserved_regressions": [
            "P1-06C local PDF/XML content validation",
            "P1-06N6 direct is_in_force_eli behavior",
            "P1-06N6 unknown-/oj dated-ranking behavior",
            "P1-06 transport retries/backoff/timeouts in modules/http_client.py",
            "O5 invalid/zero-byte refresh behavior",
            "O5 .part-not-cache behavior",
            "HTML cache semantics remain unchanged",
        ],

        "still_open":
            o6["still_open"],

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

        "o5_clean_red_preserved":
            o5.get("clean_red") is True,

        "o5_intended_reds_exact":
            (
                o5.get("intended_red_failures")
                == EXPECTED_O5_REDS
            ),

        "o5_unexpected_failures_0":
            o5.get("unexpected_failures") == [],

        "o6_green_true":
            o6.get("overall_green") is True,

        "o6_failing_checks_0":
            o6.get("failing_checks") == [],

        "o6_required_checks_all_true":
            all(
                o6["checks"].get(name) is True
                for name in REQUIRED_O6_GREEN_CHECKS
            ),

        "o6_still_open_exact":
            o6.get("still_open") == EXPECTED_STILL_OPEN,

        "checkpoint_verification_failures_0":
            not verification_failures,

        "eli_scraper_post_patch_hash_exact":
            (
                final_hashes["modules/eli_scraper.py"]
                == EXPECTED_HASHES["modules/eli_scraper.py"]
            ),

        "http_client_hash_exact_and_frozen":
            (
                final_hashes["modules/http_client.py"]
                == EXPECTED_HASHES["modules/http_client.py"]
            ),

        "o5_prepatch_seal_preserved":
            (
                final_hashes["O5-PREPATCH/MANIFEST.json"]
                == EXPECTED_HASHES["O5-PREPATCH/MANIFEST.json"]
                and
                final_hashes["O5-PREPATCH/SHA256SUMS.txt"]
                == EXPECTED_HASHES["O5-PREPATCH/SHA256SUMS.txt"]
            ),

        "p1_06n6_seal_preserved":
            (
                final_hashes["N6/MANIFEST.json"]
                == EXPECTED_HASHES["N6/MANIFEST.json"]
                and
                final_hashes["N6/SHA256SUMS.txt"]
                == EXPECTED_HASHES["N6/SHA256SUMS.txt"]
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
        "Overall P1-06O6 checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06O6 VALIDATED LOCAL DOWNLOAD CACHE CONTRACT:",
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
