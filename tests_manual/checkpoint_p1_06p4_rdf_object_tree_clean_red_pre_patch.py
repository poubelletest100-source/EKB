from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06P4"

CHECKPOINT_NAME = (
    "p1_06p4_rdf_object_tree_acquisition_clean_red_pre_patch_20260816"
)

CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

O6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06o6_validated_local_download_cache_green_20260816"
)

P_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06p"
    / "manifestation_format_coverage_source_anatomy.json"
)

P2_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06p2"
    / "real_eurlex_manifestation_type_anatomy.json"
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

    "tests_manual/test_p1_06p_manifestation_format_coverage_source_anatomy.py":
        "ed45bf4670e8171f964d4a22dd670a638e805fc79b842475f0c9d93377278b2b",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        "230140af29012f43e4563643b8d62214f42ff3d2660d0a7277ea1a65161c9421",

    "tests_manual/test_p1_06p3_real_cellar_rdf_notice_endpoint_anatomy.py":
        "dfe0d6eea0fcc5098965b50efeef2fec10c5133309c5bd2689a000b6d42bf1ee",

    "tests_manual/test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py":
        "24c54987db260c339df97e8a6b21dcf28bc30d110ef11485a5745535b906ac5a",

    "O6/MANIFEST.json":
        "e92240d8898af7653bd1581f7ebc7c563997238649db5cc038a7afd647b6425c",

    "O6/SHA256SUMS.txt":
        "0a608813a75a127f033af029d05ce1ba9b7cd4ac70d523a55724ab355077fe65",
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

    "tests_manual/test_p1_06p_manifestation_format_coverage_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p_manifestation_format_coverage_source_anatomy.py",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p2_real_eurlex_manifestation_type_anatomy.py",

    "tests_manual/test_p1_06p3_real_cellar_rdf_notice_endpoint_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p3_real_cellar_rdf_notice_endpoint_anatomy.py",

    "tests_manual/test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py",

    "O6/MANIFEST.json":
        O6_CHECKPOINT / "MANIFEST.json",

    "O6/SHA256SUMS.txt":
        O6_CHECKPOINT / "SHA256SUMS.txt",
}


EXPECTED_P4_REDS = [
    "original_object_full_rdf_acquired",
    "original_tree_full_rdf_acquired",
    "consolidated_object_full_rdf_acquired",
    "consolidated_tree_full_rdf_acquired",
]

EXPECTED_RDF_SCOPE = [
    {
        "filename": "object_full.rdf",
        "endpoint":
            "https://publications.europa.eu/resource/celex/{celex}",
        "accept":
            "application/rdf+xml",
        "expected_cellar_representation":
            "rdf/object/full",
    },
    {
        "filename": "tree_full.rdf",
        "endpoint":
            "https://publications.europa.eu/resource/celex/{celex}",
        "accept":
            "application/rdf+xml;notice=tree",
        "expected_cellar_representation":
            "rdf/tree/full",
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

    "tests_manual/test_p1_06p/manifestation_format_coverage_source_anatomy.json",
    "tests_manual/test_p1_06p2/real_eurlex_manifestation_type_anatomy.json",
    "tests_manual/test_p1_06p3/real_cellar_rdf_notice_endpoint_anatomy.json",
    "tests_manual/test_p1_06p4/rdf_object_and_tree_acquisition_clean_red.json",

    "test_p1_06p_output.txt",
    "test_p1_06p2_output.txt",
    "test_p1_06p3_output.txt",
    "test_p1_06p4_output.txt",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict:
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


def validate_p_anatomy() -> dict:
    summary = load_json(P_SUMMARY)

    if summary.get("phase") != "P1-06P":
        raise RuntimeError(
            f"Unexpected P phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_anatomy_green") is not True:
        raise RuntimeError(
            "P source anatomy is not GREEN."
        )

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"P failing checks: {summary.get('failing_checks')!r}"
        )

    observations = summary.get("observations", {})

    required = {
        "parse_mentions_rdf": False,
        "fallback_mentions_rdf": False,
        "module_mentions_rdf": False,
        "module_mentions_turtle": False,
        "module_mentions_jsonld": False,
        "module_mentions_fmx4": True,
        "module_mentions_formex_word": True,
    }

    for name, expected in required.items():
        if observations.get(name) is not expected:
            raise RuntimeError(
                f"P observation mismatch: {name} "
                f"expected={expected!r} actual={observations.get(name)!r}"
            )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError("P says production changed.")

    if summary.get("network_used") is not False:
        raise RuntimeError("P unexpectedly used network.")

    if summary.get("contract_defined") is not False:
        raise RuntimeError("P must remain anatomy-only.")

    return summary


def validate_p2_anatomy() -> dict:
    summary = load_json(P2_SUMMARY)

    if summary.get("phase") != "P1-06P2":
        raise RuntimeError(
            f"Unexpected P2 phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_anatomy_green") is not True:
        raise RuntimeError("P2 anatomy is not GREEN.")

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"P2 failing checks: {summary.get('failing_checks')!r}"
        )

    observations = summary.get("observations", {})

    if observations.get("successful_probe_count") != 3:
        raise RuntimeError(
            "P2 successful probe count mismatch."
        )

    if observations.get("rdf_like_manifestation_types_seen") != []:
        raise RuntimeError(
            "P2 unexpectedly saw RDF manifestation types."
        )

    if observations.get("fmx_like_manifestation_types_seen") != ["fmx4"]:
        raise RuntimeError(
            "P2 FORMEX manifestation observation mismatch."
        )

    if observations.get("runtime_and_independent_type_sets_match") is not True:
        raise RuntimeError(
            "P2 runtime/independent manifestation inventory mismatch."
        )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError("P2 says production changed.")

    if summary.get("network_used") is not True:
        raise RuntimeError("P2 real anatomy should use network.")

    if summary.get("contract_defined") is not False:
        raise RuntimeError("P2 must remain anatomy-only.")

    return summary


def validate_p3_anatomy() -> dict:
    summary = load_json(P3_SUMMARY)

    if summary.get("phase") != "P1-06P3":
        raise RuntimeError(
            f"Unexpected P3 phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_anatomy_green") is not True:
        raise RuntimeError("P3 anatomy is not GREEN.")

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"P3 failing checks: {summary.get('failing_checks')!r}"
        )

    observations = summary.get("observations", {})

    expected_true = [
        "original_celex_rdf_available",
        "dora_celex_rdf_available",
        "consolidated_celex_rdf_available",
        "consolidation_ps_rdf_available",
        "plain_application_rdf_xml_works_somewhere",
        "tree_notice_works_somewhere",
    ]

    if observations.get("successful_http_probe_count") != 16:
        raise RuntimeError(
            "P3 successful HTTP probe count mismatch."
        )

    if observations.get("successful_rdf_xml_probe_count") != 16:
        raise RuntimeError(
            "P3 successful RDF/XML probe count mismatch."
        )

    for name in expected_true:
        if observations.get(name) is not True:
            raise RuntimeError(
                f"P3 RDF evidence missing: {name}"
            )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError("P3 says production changed.")

    if summary.get("network_used") is not True:
        raise RuntimeError("P3 real anatomy should use network.")

    if summary.get("contract_defined") is not False:
        raise RuntimeError("P3 must remain anatomy-only.")

    return summary


def validate_p4_clean_red() -> dict:
    summary = load_json(P4_SUMMARY)

    if summary.get("phase") != "P1-06P4":
        raise RuntimeError(
            f"Unexpected P4 phase: {summary.get('phase')!r}"
        )

    if summary.get("clean_red") is not True:
        raise RuntimeError(
            "P1-06P4 is not a clean RED."
        )

    if summary.get("intended_red_names") != EXPECTED_P4_REDS:
        raise RuntimeError(
            "P4 intended RED names mismatch."
        )

    if summary.get("intended_red_failures") != EXPECTED_P4_REDS:
        raise RuntimeError(
            "P4 intended RED failures mismatch."
        )

    if summary.get("unexpected_failures") != []:
        raise RuntimeError(
            f"P4 unexpected failures: "
            f"{summary.get('unexpected_failures')!r}"
        )

    if summary.get("failing_checks") != EXPECTED_P4_REDS:
        raise RuntimeError(
            "P4 failing checks mismatch."
        )

    checks = summary.get("checks", {})

    required_passes = [
        "all_initial_hashes_exact",
        "p3_real_rdf_evidence_exact",
        "original_document_pipeline_preserved",
        "consolidated_document_pipeline_preserved",
        "production_hashes_unchanged",
        "production_code_unmodified",
        "network_not_used",
    ]

    for name in required_passes:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"P4 required GREEN control failed: {name}"
            )

    for name in EXPECTED_P4_REDS:
        if checks.get(name) is not False:
            raise RuntimeError(
                f"P4 intended RED is not false: {name}"
            )

    contract = summary.get("contract", {})

    if contract.get("documentary_scope_preserved") != [
        "PDF",
        "HTML/XHTML",
        "FORMEX/XML",
    ]:
        raise RuntimeError(
            "P4 documentary scope mismatch."
        )

    if contract.get("rdf_scope") != EXPECTED_RDF_SCOPE:
        raise RuntimeError(
            "P4 RDF scope mismatch."
        )

    if contract.get("storage") != (
        "<document_dir>/rdf/{object_full.rdf,tree_full.rdf}"
    ):
        raise RuntimeError(
            "P4 RDF storage contract mismatch."
        )

    if contract.get("validation") != [
        "non-zero body",
        "XML parse succeeds",
        "root element is rdf:RDF",
    ]:
        raise RuntimeError(
            "P4 RDF validation contract mismatch."
        )

    if contract.get("explicitly_out_of_scope") != EXPECTED_OUT_OF_SCOPE:
        raise RuntimeError(
            "P4 out-of-scope list mismatch."
        )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError(
            "P4 says production changed."
        )

    if summary.get("network_used") is not False:
        raise RuntimeError(
            "P4 clean RED must be offline."
        )

    return summary


def collect_sources() -> list[Path]:
    sources = []

    for relative in MANDATORY_RELATIVE_PATHS:
        path = ROOT / Path(relative)

        if not path.is_file():
            raise FileNotFoundError(
                f"Mandatory checkpoint source missing: {path}"
            )

        sources.append(path)

    for path in (
        O6_CHECKPOINT / "MANIFEST.json",
        O6_CHECKPOINT / "SHA256SUMS.txt",
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

        sources.append(path)

    unique = {}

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

        shutil.copy2(source, destination)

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
        "P1-06P4 RDF OBJECT/FULL + TREE/FULL CLEAN RED PRE-PATCH CHECKPOINT"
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
    print("2. P / P2 / P3 / P4 EVIDENCE VALIDATION")
    print("=" * 120)

    p = validate_p_anatomy()
    p2 = validate_p2_anatomy()
    p3 = validate_p3_anatomy()
    p4 = validate_p4_clean_red()

    print("P anatomy GREEN:", p["overall_anatomy_green"])
    print(
        "P RDF mentions:",
        {
            "parse": p["observations"]["parse_mentions_rdf"],
            "fallback": p["observations"]["fallback_mentions_rdf"],
            "module": p["observations"]["module_mentions_rdf"],
        },
    )

    print("P2 anatomy GREEN:", p2["overall_anatomy_green"])
    print(
        "P2 RDF manifestation types:",
        p2["observations"]["rdf_like_manifestation_types_seen"],
    )
    print(
        "P2 FORMEX manifestation types:",
        p2["observations"]["fmx_like_manifestation_types_seen"],
    )

    print("P3 anatomy GREEN:", p3["overall_anatomy_green"])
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

    print("P4 phase:", p4["phase"])
    print("P4 clean_red:", p4["clean_red"])
    print(
        "P4 intended RED failures:",
        p4["intended_red_failures"],
    )
    print(
        "P4 unexpected failures:",
        p4["unexpected_failures"],
    )
    print(
        "P4 original document pipeline preserved:",
        p4["checks"]["original_document_pipeline_preserved"],
    )
    print(
        "P4 consolidated document pipeline preserved:",
        p4["checks"]["consolidated_document_pipeline_preserved"],
    )
    print(
        "P4 production_code_modified:",
        p4["production_code_modified"],
    )
    print(
        "P4 network_used:",
        p4["network_used"],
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
            "RDF OBJECT/FULL + TREE/FULL CLEAN RED PRE-PATCH",

        "checkpoint_name":
            CHECKPOINT_NAME,

        "created_at_utc":
            datetime.now(timezone.utc).isoformat(),

        "frozen_pre_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES["modules/eli_scraper.py"],

            "http_client_sha256":
                EXPECTED_HASHES["modules/http_client.py"],

            "p1_06o6_manifest_sha256":
                EXPECTED_HASHES["O6/MANIFEST.json"],

            "p1_06o6_sha256sums_sha256":
                EXPECTED_HASHES["O6/SHA256SUMS.txt"],
        },

        "evidence_history": {
            "p1_06p":
                (
                    "Source anatomy GREEN: current manifestation parser and "
                    "direct fallback have no RDF support."
                ),

            "p1_06p2":
                (
                    "Real EUR-Lex anatomy GREEN: RDF is not exposed as a "
                    "document manifestation type on the representative probes."
                ),

            "p1_06p3":
                (
                    "Real CELLAR anatomy GREEN: object/full and tree/full "
                    "RDF/XML are available for original and consolidated acts."
                ),

            "p1_06p4": {
                "result":
                    "CLEAN PRODUCT RED",

                "intended_reds":
                    EXPECTED_P4_REDS,

                "unexpected_failures":
                    [],

                "documentary_pipeline_preserved":
                    True,

                "network_used":
                    False,
            },
        },

        "target_contract": {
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

            "validation": [
                "non-zero body",
                "XML parse succeeds",
                "root element is rdf:RDF",
            ],

            "identity":
                (
                    "RDF acquisition uses the selected document/version CELEX, "
                    "including consolidated CELEX identifiers."
                ),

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

        "patch_gate":
            "READY",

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

        "p_anatomy_green":
            p.get("overall_anatomy_green") is True,

        "p2_real_manifestation_anatomy_green":
            p2.get("overall_anatomy_green") is True,

        "p3_real_rdf_anatomy_green":
            p3.get("overall_anatomy_green") is True,

        "p3_rdf_16_of_16_preserved":
            (
                p3["observations"]["successful_rdf_xml_probe_count"]
                == 16
            ),

        "p4_clean_red_true":
            p4.get("clean_red") is True,

        "p4_intended_reds_exact":
            p4.get("intended_red_failures") == EXPECTED_P4_REDS,

        "p4_unexpected_failures_0":
            p4.get("unexpected_failures") == [],

        "p4_documentary_pipeline_preserved":
            (
                p4["checks"]["original_document_pipeline_preserved"]
                and
                p4["checks"]["consolidated_document_pipeline_preserved"]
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

        "p1_06o6_seal_preserved":
            (
                final_hashes["O6/MANIFEST.json"]
                == EXPECTED_HASHES["O6/MANIFEST.json"]
                and
                final_hashes["O6/SHA256SUMS.txt"]
                == EXPECTED_HASHES["O6/SHA256SUMS.txt"]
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
        "Overall P1-06P4 pre-patch checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-06 RDF OBJECT/FULL + TREE/FULL PATCH GATE:",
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
