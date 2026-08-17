from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06P5"

CHECKPOINT_NAME = (
    "p1_06p5_rdf_object_tree_acquisition_green_20260816"
)

CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME
MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

P4_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06p4_rdf_object_tree_acquisition_clean_red_pre_patch_20260816"
)

O6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06o6_validated_local_download_cache_green_20260816"
)

P3_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06p3"
    / "real_cellar_rdf_notice_endpoint_anatomy.json"
)

P4_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06p4"
    / "rdf_object_and_tree_acquisition_clean_red.json"
)

P5_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06p5"
    / "rdf_object_tree_post_patch_green_gate.json"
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
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06p_manifestation_format_coverage_source_anatomy.py":
        "ed45bf4670e8171f964d4a22dd670a638e805fc79b842475f0c9d93377278b2b",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        "230140af29012f43e4563643b8d62214f42ff3d2660d0a7277ea1a65161c9421",

    "tests_manual/test_p1_06p3_real_cellar_rdf_notice_endpoint_anatomy.py":
        "dfe0d6eea0fcc5098965b50efeef2fec10c5133309c5bd2689a000b6d42bf1ee",

    "tests_manual/test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py":
        "24c54987db260c339df97e8a6b21dcf28bc30d110ef11485a5745535b906ac5a",

    "tests_manual/checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py":
        "f1276a53bf13db9f7354d06065e231035ebf56b0c6cdd25595527193ce5896f7",

    "tests_manual/apply_p1_06p5_rdf_object_tree_acquisition_patch.py":
        "0142668265426a13682c8adc51081b9cba1d92e5201190bd9cbc61f7800c6b7b",

    "tests_manual/test_p1_06p5_post_patch_rdf_object_tree_green_gate.py":
        "f61945b06b6deabf02ec50c56f460ee92e8197288046f06c3dce4c953be8c52c",

    "tests_manual/checkpoint_p1_06p5_rdf_object_tree_acquisition_green.py":
        "ccb70a71e3bac12a6e0d67fd8b92996d9876b3166fc5171ca8db1473f91097a4",

    "P4/MANIFEST.json":
        "b28cdb091964fb43b8ce9915f50d57294564c35d30acaa0d6736503402a55c13",

    "P4/SHA256SUMS.txt":
        "0e4b406f0df88c00bde14866eeb20a010ea624b78f9438fe9983451cf3dd17ac",

    "O6/MANIFEST.json":
        "e92240d8898af7653bd1581f7ebc7c563997238649db5cc038a7afd647b6425c",

    "O6/SHA256SUMS.txt":
        "0a608813a75a127f033af029d05ce1ba9b7cd4ac70d523a55724ab355077fe65",
}

HASH_PATHS = {
    "main.py": ROOT / "main.py",
    "config.py": ROOT / "config.py",
    "modules/chunking.py": ROOT / "modules" / "chunking.py",
    "modules/legal_addresses.py": ROOT / "modules" / "legal_addresses.py",
    "modules/xml_parser.py": ROOT / "modules" / "xml_parser.py",
    "modules/http_client.py": ROOT / "modules" / "http_client.py",
    "modules/eli_scraper.py": ROOT / "modules" / "eli_scraper.py",
    "modules/rts_download.py": ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06p_manifestation_format_coverage_source_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06p_manifestation_format_coverage_source_anatomy.py",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06p2_real_eurlex_manifestation_type_anatomy.py",

    "tests_manual/test_p1_06p3_real_cellar_rdf_notice_endpoint_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06p3_real_cellar_rdf_notice_endpoint_anatomy.py",

    "tests_manual/test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py",

    "tests_manual/checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py":
        ROOT / "tests_manual" / "checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py",

    "tests_manual/apply_p1_06p5_rdf_object_tree_acquisition_patch.py":
        ROOT / "tests_manual" / "apply_p1_06p5_rdf_object_tree_acquisition_patch.py",

    "tests_manual/test_p1_06p5_post_patch_rdf_object_tree_green_gate.py":
        ROOT / "tests_manual" / "test_p1_06p5_post_patch_rdf_object_tree_green_gate.py",

    "tests_manual/checkpoint_p1_06p5_rdf_object_tree_acquisition_green.py":
        ROOT / "tests_manual" / "checkpoint_p1_06p5_rdf_object_tree_acquisition_green.py",

    "P4/MANIFEST.json": P4_CHECKPOINT / "MANIFEST.json",
    "P4/SHA256SUMS.txt": P4_CHECKPOINT / "SHA256SUMS.txt",
    "O6/MANIFEST.json": O6_CHECKPOINT / "MANIFEST.json",
    "O6/SHA256SUMS.txt": O6_CHECKPOINT / "SHA256SUMS.txt",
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

    "tests_manual/test_p1_06p_manifestation_format_coverage_source_anatomy.py",
    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py",
    "tests_manual/test_p1_06p3_real_cellar_rdf_notice_endpoint_anatomy.py",
    "tests_manual/test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py",
    "tests_manual/checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py",
    "tests_manual/apply_p1_06p5_rdf_object_tree_acquisition_patch.py",
    "tests_manual/test_p1_06p5_post_patch_rdf_object_tree_green_gate.py",
    "tests_manual/checkpoint_p1_06p5_rdf_object_tree_acquisition_green.py",

    "tests_manual/test_p1_06p/manifestation_format_coverage_source_anatomy.json",
    "tests_manual/test_p1_06p2/real_eurlex_manifestation_type_anatomy.json",
    "tests_manual/test_p1_06p3/real_cellar_rdf_notice_endpoint_anatomy.json",
    "tests_manual/test_p1_06p4/rdf_object_and_tree_acquisition_clean_red.json",
    "tests_manual/test_p1_06p5/rdf_object_tree_post_patch_green_gate.json",

    "test_p1_06p_output.txt",
    "test_p1_06p2_output.txt",
    "test_p1_06p3_output.txt",
    "test_p1_06p4_output.txt",
    "checkpoint_p1_06p4_output.txt",
    "apply_p1_06p5_output.txt",
    "test_p1_06p5_output.txt",
    "checkpoint_p1_06p5_output.txt",
]

P5_GATE_HASH_KEYS = [
    "main.py",
    "config.py",
    "modules/chunking.py",
    "modules/legal_addresses.py",
    "modules/xml_parser.py",
    "modules/http_client.py",
    "modules/eli_scraper.py",
    "modules/rts_download.py",
    "tests_manual/test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py",
    "tests_manual/checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py",
    "tests_manual/apply_p1_06p5_rdf_object_tree_acquisition_patch.py",
    "P4/MANIFEST.json",
    "P4/SHA256SUMS.txt",
    "O6/MANIFEST.json",
    "O6/SHA256SUMS.txt",
]


EXPECTED_P4_REDS = [
    "original_object_full_rdf_acquired",
    "original_tree_full_rdf_acquired",
    "consolidated_object_full_rdf_acquired",
    "consolidated_tree_full_rdf_acquired",
]

EXPECTED_P5_REQUIRED_CHECKS = [
    "all_initial_hashes_exact",
    "p3_real_rdf_evidence_exact",
    "p4_original_document_pipeline_preserved",
    "p4_consolidated_document_pipeline_preserved",
    "p4_original_object_full_rdf_now_green",
    "p4_original_tree_full_rdf_now_green",
    "p4_consolidated_object_full_rdf_now_green",
    "p4_consolidated_tree_full_rdf_now_green",
    "original_two_exact_rdf_requests",
    "consolidated_two_exact_rdf_requests",
    "original_rdf_no_part_residue",
    "consolidated_rdf_no_part_residue",
    "valid_rdf_cache_reuses_both_without_get",
    "invalid_object_refreshes_only_object",
    "zero_tree_refreshes_only_tree",
    "part_only_is_not_cache_hit",
    "invalid_tree_fails_closed",
    "http_client_retry_transport_hash_preserved",
    "p4_prepatch_seals_preserved",
    "o6_seals_preserved",
    "production_hashes_unchanged_during_gate",
    "production_code_unmodified_during_gate",
    "fake_sessions_only",
    "network_not_used",
]

EXPECTED_RDF_SCOPE = [
    {
        "filename": "object_full.rdf",
        "accept": "application/rdf+xml",
    },
    {
        "filename": "tree_full.rdf",
        "accept": "application/rdf+xml;notice=tree",
    },
]

EXPECTED_OUT_OF_SCOPE = [
    "notice=non-inferred",
    "notice=non-inferred-tree",
    "Turtle",
    "JSON-LD",
    "print manifestation",
    "xhtml5-specific acquisition",
    "RDF graph parsing/indexing",
    "Graph RAG",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_hashes() -> dict[str, str]:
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


def validate_p3() -> dict:
    summary = load_json(P3_SUMMARY)
    observations = summary.get("observations", {})

    exact = (
        summary.get("phase") == "P1-06P3"
        and summary.get("overall_anatomy_green") is True
        and summary.get("failing_checks") == []
        and observations.get("successful_http_probe_count") == 16
        and observations.get("successful_rdf_xml_probe_count") == 16
        and observations.get("original_celex_rdf_available") is True
        and observations.get("dora_celex_rdf_available") is True
        and observations.get("consolidated_celex_rdf_available") is True
        and observations.get("consolidation_ps_rdf_available") is True
        and observations.get("plain_application_rdf_xml_works_somewhere") is True
        and observations.get("tree_notice_works_somewhere") is True
        and summary.get("production_code_modified") is False
        and summary.get("network_used") is True
        and summary.get("contract_defined") is False
    )

    if not exact:
        raise RuntimeError("P3 real RDF evidence is not exact.")

    return summary


def validate_p4() -> dict:
    summary = load_json(P4_SUMMARY)

    if summary.get("phase") != "P1-06P4":
        raise RuntimeError("P4 phase mismatch.")

    if summary.get("clean_red") is not True:
        raise RuntimeError("P4 is not a clean RED.")

    if summary.get("intended_red_names") != EXPECTED_P4_REDS:
        raise RuntimeError("P4 intended RED names mismatch.")

    if summary.get("intended_red_failures") != EXPECTED_P4_REDS:
        raise RuntimeError("P4 intended RED failures mismatch.")

    if summary.get("unexpected_failures") != []:
        raise RuntimeError("P4 has unexpected failures.")

    if summary.get("failing_checks") != EXPECTED_P4_REDS:
        raise RuntimeError("P4 failing checks mismatch.")

    checks = summary.get("checks", {})

    for name in [
        "all_initial_hashes_exact",
        "p3_real_rdf_evidence_exact",
        "original_document_pipeline_preserved",
        "consolidated_document_pipeline_preserved",
        "production_hashes_unchanged",
        "production_code_unmodified",
        "network_not_used",
    ]:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"P4 required GREEN control failed: {name}"
            )

    return summary


def validate_p5() -> dict:
    summary = load_json(P5_SUMMARY)

    if summary.get("phase") != "P1-06P5":
        raise RuntimeError("P5 phase mismatch.")

    if summary.get("overall_green") is not True:
        raise RuntimeError("P5 is not GREEN.")

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"P5 failing checks: {summary.get('failing_checks')!r}"
        )

    checks = summary.get("checks", {})

    missing_or_false = [
        name
        for name in EXPECTED_P5_REQUIRED_CHECKS
        if checks.get(name) is not True
    ]

    if missing_or_false:
        raise RuntimeError(
            f"P5 required checks not PASS: {missing_or_false}"
        )

    if summary.get("rdf_scope") != EXPECTED_RDF_SCOPE:
        raise RuntimeError("P5 RDF scope mismatch.")

    if summary.get("explicitly_out_of_scope") != EXPECTED_OUT_OF_SCOPE:
        raise RuntimeError("P5 out-of-scope mismatch.")

    if summary.get("production_code_modified_during_gate") is not False:
        raise RuntimeError("P5 says production changed during gate.")

    if summary.get("network_used") is not False:
        raise RuntimeError("P5 gate unexpectedly used network.")

    hashes = summary.get("hashes", {})

    p5_expected_hashes = {
        name: EXPECTED_HASHES[name]
        for name in P5_GATE_HASH_KEYS
    }

    if hashes.get("expected") != p5_expected_hashes:
        raise RuntimeError(
            "P5 expected hash set mismatch against the exact "
            "P5 gate hash contract."
        )

    if hashes.get("initial") != p5_expected_hashes:
        raise RuntimeError(
            "P5 initial hash set mismatch against the exact "
            "P5 gate hash contract."
        )

    if hashes.get("final") != p5_expected_hashes:
        raise RuntimeError(
            "P5 final hash set mismatch against the exact "
            "P5 gate hash contract."
        )

    return summary


def collect_sources() -> list[Path]:
    sources: list[Path] = []

    for relative in MANDATORY_RELATIVE_PATHS:
        path = ROOT / Path(relative)

        if not path.is_file():
            raise FileNotFoundError(
                f"Mandatory checkpoint source missing: {path}"
            )

        sources.append(path)

    corrected_harness = Path(__file__).resolve()

    if not corrected_harness.is_file():
        raise FileNotFoundError(corrected_harness)

    sources.append(corrected_harness)

    for path in [
        P4_CHECKPOINT / "MANIFEST.json",
        P4_CHECKPOINT / "SHA256SUMS.txt",
        O6_CHECKPOINT / "MANIFEST.json",
        O6_CHECKPOINT / "SHA256SUMS.txt",
    ]:
        if not path.is_file():
            raise FileNotFoundError(path)

        sources.append(path)

    unique: dict[str, Path] = {}

    for path in sources:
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
        path = (
            CHECKPOINT_DIR
            / Path(row["relative_path"])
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
        "P1-06P5 RDF OBJECT/FULL + TREE/FULL ACQUISITION FINAL GREEN CHECKPOINT V2"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH GATES")
    print("=" * 120)

    initial_hashes = validate_hashes()

    for name, value in initial_hashes.items():
        print(name, "=> PASS")
        print("  SHA256:", value)

    print()
    print("=" * 120)
    print("2. P3 / P4 / P5 EVIDENCE VALIDATION")
    print("=" * 120)

    p3 = validate_p3()
    p4 = validate_p4()
    p5 = validate_p5()

    print(
        "P3 successful RDF/XML probes:",
        p3["observations"]["successful_rdf_xml_probe_count"],
    )
    print(
        "P3 object/full available:",
        p3["observations"]["plain_application_rdf_xml_works_somewhere"],
    )
    print(
        "P3 tree/full available:",
        p3["observations"]["tree_notice_works_somewhere"],
    )

    print("P4 clean_red:", p4["clean_red"])
    print(
        "P4 intended RED failures:",
        p4["intended_red_failures"],
    )
    print(
        "P4 unexpected failures:",
        p4["unexpected_failures"],
    )

    print("P5 overall_green:", p5["overall_green"])
    print(
        "P5 failing_checks:",
        p5["failing_checks"],
    )
    print(
        "P5 RDF scope:",
        p5["rdf_scope"],
    )
    print(
        "P5 network_used:",
        p5["network_used"],
    )
    print(
        "P5 production_code_modified_during_gate:",
        p5["production_code_modified_during_gate"],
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
            f"Checkpoint verification failures: {verification_failures}"
        )

    manifest = {
        "phase": PHASE,

        "status":
            "RDF OBJECT/FULL + TREE/FULL ACQUISITION CLOSED / GREEN / FROZEN",

        "checkpoint_name":
            CHECKPOINT_NAME,

        "created_at_utc":
            datetime.now(timezone.utc).isoformat(),

        "official_frozen_baseline": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],

            "http_client_sha256":
                EXPECTED_HASHES["modules/http_client.py"],

            "p1_06p4_prepatch_manifest_sha256":
                EXPECTED_HASHES["P4/MANIFEST.json"],

            "p1_06p4_prepatch_sha256sums_sha256":
                EXPECTED_HASHES["P4/SHA256SUMS.txt"],

            "p1_06o6_manifest_sha256":
                EXPECTED_HASHES["O6/MANIFEST.json"],

            "p1_06o6_sha256sums_sha256":
                EXPECTED_HASHES["O6/SHA256SUMS.txt"],
        },

        "checkpoint_harness_correction": {
            "classification":
                "HARNESS DEFECT ONLY - NO PRODUCT RED",

            "failed_harness":
                "tests_manual/checkpoint_p1_06p5_rdf_object_tree_acquisition_green.py",

            "failed_harness_sha256":
                EXPECTED_HASHES[
                    "tests_manual/checkpoint_p1_06p5_rdf_object_tree_acquisition_green.py"
                ],

            "failure":
                (
                    "validate_p5 compared the P5 summary hash dictionaries "
                    "against the broader final-checkpoint EXPECTED_HASHES set."
                ),

            "correction":
                (
                    "validate_p5 now compares expected/initial/final hashes "
                    "against the exact P5_GATE_HASH_KEYS contract used by the "
                    "P1-06P5 GREEN gate. Broad checkpoint hash gates remain "
                    "independent and unchanged in purpose."
                ),

            "production_code_changed":
                False,
        },

        "evidence_chain": {
            "p1_06p3":
                (
                    "Real CELLAR anatomy GREEN: 16/16 RDF/XML probes succeeded "
                    "for original/consolidated identifiers and object/tree variants."
                ),

            "p1_06p4":
                {
                    "result":
                        "CLEAN PRODUCT RED",

                    "intended_red_failures":
                        EXPECTED_P4_REDS,

                    "unexpected_failures":
                        [],

                    "documentary_pipeline_preserved":
                        True,

                    "network_used":
                        False,
                },

            "p1_06p5":
                {
                    "result":
                        "POST-PATCH GREEN",

                    "failing_checks":
                        [],

                    "all_required_checks_pass":
                        True,

                    "production_code_modified_during_gate":
                        False,

                    "network_used":
                        False,
                },
        },

        "closed_contract": {
            "documentary_scope_preserved": [
                "PDF",
                "HTML/XHTML",
                "FORMEX/XML",
            ],

            "rdf_files": [
                "rdf/object_full.rdf",
                "rdf/tree_full.rdf",
            ],

            "rdf_scope":
                EXPECTED_RDF_SCOPE,

            "transport_and_safety": [
                "shared requests session / existing retry transport",
                "DOWNLOAD_TIMEOUT",
                "streamed writes",
                ".part temporary file",
                "RDF/XML parse validation",
                "rdf:RDF root validation",
                "atomic replace",
                "validated local RDF cache reuse",
                "invalid/zero-byte targeted refresh",
                ".part is never a cache hit",
                "fail closed if a required RDF notice is invalid",
            ],

            "explicitly_out_of_scope":
                EXPECTED_OUT_OF_SCOPE,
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

        "production_code_modified_during_checkpoint":
            False,

        "network_used_during_checkpoint":
            False,

        "overall_checkpoint_green":
            True,

        "p1_06p5_status":
            "CLOSED / GREEN / FROZEN",

        "p1_06_format_scope_status":
            "CLOSED / GREEN / FROZEN",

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

    print(
        "Checkpoint:",
        CHECKPOINT_DIR,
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

        "p3_real_rdf_16_of_16":
            (
                p3["observations"]["successful_rdf_xml_probe_count"]
                == 16
            ),

        "p4_clean_red_preserved":
            p4.get("clean_red") is True,

        "p4_intended_reds_exact":
            p4.get("intended_red_failures")
            == EXPECTED_P4_REDS,

        "p4_unexpected_failures_0":
            p4.get("unexpected_failures") == [],

        "p5_overall_green":
            p5.get("overall_green") is True,

        "p5_failing_checks_0":
            p5.get("failing_checks") == [],

        "p5_all_required_checks_pass":
            all(
                p5["checks"].get(name) is True
                for name in EXPECTED_P5_REQUIRED_CHECKS
            ),

        "p5_gate_hash_contract_exact":
            (
                p5["hashes"]["expected"]
                == {
                    name: EXPECTED_HASHES[name]
                    for name in P5_GATE_HASH_KEYS
                }
                and
                p5["hashes"]["initial"]
                == {
                    name: EXPECTED_HASHES[name]
                    for name in P5_GATE_HASH_KEYS
                }
                and
                p5["hashes"]["final"]
                == {
                    name: EXPECTED_HASHES[name]
                    for name in P5_GATE_HASH_KEYS
                }
            ),

        "failed_checkpoint_harness_hash_preserved":
            (
                final_hashes[
                    "tests_manual/checkpoint_p1_06p5_rdf_object_tree_acquisition_green.py"
                ]
                == EXPECTED_HASHES[
                    "tests_manual/checkpoint_p1_06p5_rdf_object_tree_acquisition_green.py"
                ]
            ),

        "p5_rdf_scope_exact":
            p5.get("rdf_scope") == EXPECTED_RDF_SCOPE,

        "p5_out_of_scope_exact":
            p5.get("explicitly_out_of_scope")
            == EXPECTED_OUT_OF_SCOPE,

        "checkpoint_verification_failures_0":
            not verification_failures,

        "eli_scraper_final_hash_exact":
            (
                final_hashes["modules/eli_scraper.py"]
                == EXPECTED_HASHES["modules/eli_scraper.py"]
            ),

        "http_client_hash_exact_and_frozen":
            (
                final_hashes["modules/http_client.py"]
                == EXPECTED_HASHES["modules/http_client.py"]
            ),

        "p4_prepatch_seals_preserved":
            (
                final_hashes["P4/MANIFEST.json"]
                == EXPECTED_HASHES["P4/MANIFEST.json"]
                and
                final_hashes["P4/SHA256SUMS.txt"]
                == EXPECTED_HASHES["P4/SHA256SUMS.txt"]
            ),

        "o6_seals_preserved":
            (
                final_hashes["O6/MANIFEST.json"]
                == EXPECTED_HASHES["O6/MANIFEST.json"]
                and
                final_hashes["O6/SHA256SUMS.txt"]
                == EXPECTED_HASHES["O6/SHA256SUMS.txt"]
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
        "Overall P1-06P5 final checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06P5 RDF OBJECT/FULL + TREE/FULL ACQUISITION:",
        "CLOSED / GREEN / FROZEN"
        if overall
        else "NOT CLOSED",
    )
    print(
        "P1-06 FORMAT SCOPE:",
        "CLOSED / GREEN / FROZEN"
        if overall
        else "IN PROGRESS",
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
