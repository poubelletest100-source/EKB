from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-05D"
CHECKPOINT_NAME = "p1_05d_offline_e2e_final_green_20260816"
CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

REGULATION = "02013L0036-20260711"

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
        "71edcce44e4f4841899168d00024fae9e5be0926edac60ef4f74589de9313a8a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_05a_local_end_to_end_pipeline_anatomy.py":
        "4ed4be69e2a2554df6b8232a3c59c8b1f9d1b14ac4e3a49c070036d879820ffa",
    "tests_manual/test_p1_05a2_offline_execution_boundary_anatomy.py":
        "abe5b76a038011f06995846e6997643cd22737b12fe150f0485367db976171cd",
    "tests_manual/test_p1_05b_offline_main_from_step3_end_to_end_gate.py":
        "18f13a5099b7f3c0963b0ca27f663d22943985143d59424a16499f425b0d12ce",
    "tests_manual/test_p1_05b2_offline_main_from_step3_end_to_end_gate.py":
        "3a13ce67bae17d813869c100016756d4011c1cb6a1cf055146c36c98229c88ae",
    "tests_manual/test_p1_05b3_xml_stage3_chunk_differential_anatomy.py":
        "0bc2c6d9d6f6c34200e6b805e1c3e3997434237b2e70ea7529bec1397eaa4723",
    "tests_manual/test_p1_05b4_deleted_articles_legal_scopes_and_provenance_anatomy.py":
        "149f18b27958c486d7e5e55fe5c330299d782f91af288eab4725d783fc7c86a9",
    "tests_manual/test_p1_05b4v2_deleted_articles_legal_scopes_and_provenance_anatomy.py":
        "ca8b04963c0949c341f7627057a2388d9e522349c797e559ff0f8bc562fe640f",
    "tests_manual/test_p1_05c_offline_end_to_end_final_green_gate.py":
        "9c9c48d849a561f8ee1542f550c522338bbd636eb5885c154d746952f7a4a6f5",
    "tests_manual/test_p1_05c2_stage3_remaining_exact_diff_anatomy.py":
        "5a0aa4090546e7cab8fcf7ce4be6a310a68babae22150385104ccfe8d23211ce",
    "tests_manual/test_p1_05c3_three_article_exact_text_diff_xml_evidence.py":
        "626d0aa14a5527d04aff9dce812c146861680c990da48834d567bc9963f69b6a",
    "tests_manual/test_p1_05c4_formula_definition_whitespace_xml_structure_anatomy.py":
        "67c9b27fdf6352aba7ae979e5d72b1b872b04ddd45fcf9f05279bda803ebeac1",
    "tests_manual/test_p1_05d_offline_end_to_end_final_green_gate.py":
        "ad042ce7cb7fb5c07e7e16da5bc3782c6a086b48cc77bd51a8cdb816659e9cb3",

    f"data/input/{REGULATION}/xml/CL2013L0036EN0140010.0001.xml":
        "fa20dd1c4bd7c1361fd3641f41df8d9117e90dfd632bf7705710b3a421423c13",
    f"data/input/{REGULATION}/json/{REGULATION}.json":
        "4dac5f00f7d61f71602ec5312e7731aadc9934a79003a32c840e9f55727c1db6",
    f"tests_manual/test_p1_05d/work/data/input/{REGULATION}/json/{REGULATION}.json":
        "76f8e606072bd8e469e8c321dac689bf0593cd9fa59069a197f0740334ca81ab",
}

MANDATORY_RELATIVE_PATHS = [
    *EXPECTED_HASHES.keys(),

    f"data/input/{REGULATION}/xml/CL2013L0036EN0140010.0001.doc.xml",

    "tests_manual/test_p1_05d/offline_end_to_end_final_green_gate.json",
    f"tests_manual/test_p1_05d/work/data/input/{REGULATION}/json/{REGULATION}_chunked.json",
    "tests_manual/test_p1_05d/direct_current_stage3_chunked.json",

    "test_p1_05d_output.txt",
]

OPTIONAL_RELATIVE_PATHS = [
    "tests_manual/test_p1_05a/local_end_to_end_pipeline_anatomy.json",
    "tests_manual/test_p1_05a2/offline_execution_boundary_anatomy.json",
    "tests_manual/test_p1_05b/offline_main_from_step3_end_to_end_gate.json",
    "tests_manual/test_p1_05b2/offline_main_from_step3_end_to_end_gate_v2.json",
    "tests_manual/test_p1_05b3/xml_stage3_chunk_differential_anatomy.json",
    "tests_manual/test_p1_05b4v2/deleted_articles_legal_scopes_and_provenance_anatomy.json",
    "tests_manual/test_p1_05c/offline_end_to_end_final_green_gate.json",
    "tests_manual/test_p1_05c2/stage3_remaining_exact_diff_anatomy.json",
    "tests_manual/test_p1_05c3/three_article_exact_text_diff_xml_evidence.json",
    "tests_manual/test_p1_05c4/formula_definition_whitespace_xml_structure_anatomy.json",

    "test_p1_05a_output.txt",
    "test_p1_05a2_output.txt",
    "test_p1_05b_output.txt",
    "test_p1_05b2_output.txt",
    "test_p1_05b3_output.txt",
    "test_p1_05b4_output.txt",
    "test_p1_05b4v2_output.txt",
    "test_p1_05c_output.txt",
    "test_p1_05c2_output.txt",
    "test_p1_05c3_output.txt",
    "test_p1_05c4_output.txt",
]

FINAL_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_05d"
    / "offline_end_to_end_final_green_gate.json"
)

FINAL_STAGE3 = (
    ROOT
    / "tests_manual"
    / "test_p1_05d"
    / "work"
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}.json"
)

FINAL_CHUNKED = (
    ROOT
    / "tests_manual"
    / "test_p1_05d"
    / "work"
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}_chunked.json"
)

DIRECT_CHUNKED = (
    ROOT
    / "tests_manual"
    / "test_p1_05d"
    / "direct_current_stage3_chunked.json"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def relative_posix(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def validate_expected_hashes() -> dict[str, str]:
    actual = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / Path(relative)

        if not path.is_file():
            raise FileNotFoundError(
                f"Mandatory hash-gated file missing: {path}"
            )

        value = digest(path)
        actual[relative] = value

        if value != expected:
            raise RuntimeError(
                f"Hash mismatch for {relative}\n"
                f"Expected: {expected}\n"
                f"Actual:   {value}"
            )

    return actual


def validate_final_summary() -> dict:
    if not FINAL_SUMMARY.is_file():
        raise FileNotFoundError(FINAL_SUMMARY)

    summary = load_json(FINAL_SUMMARY)

    if not isinstance(summary, dict):
        raise RuntimeError("Final P1-05D summary is not a JSON object.")

    if summary.get("phase") != PHASE:
        raise RuntimeError(
            f"Unexpected summary phase: {summary.get('phase')!r}"
        )

    if summary.get("overall_final_green") is not True:
        raise RuntimeError("Final P1-05D summary is not GREEN.")

    if summary.get("failing_checks") != []:
        raise RuntimeError(
            f"Final P1-05D summary has failing checks: "
            f"{summary.get('failing_checks')!r}"
        )

    checks = summary.get("checks")

    if not isinstance(checks, dict):
        raise RuntimeError("Final P1-05D summary checks are missing.")

    failed = [
        name
        for name, passed in checks.items()
        if passed is not True
    ]

    if failed:
        raise RuntimeError(
            f"Final P1-05D summary contains non-PASS checks: {failed}"
        )

    if summary.get("production_code_modified") is not False:
        raise RuntimeError("Final summary says production was modified.")

    if summary.get("network_used") is not False:
        raise RuntimeError("Final summary says network was used.")

    return summary


def validate_final_artifacts(summary: dict) -> dict:
    for path in (
        FINAL_STAGE3,
        FINAL_CHUNKED,
        DIRECT_CHUNKED,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage3 = load_json(FINAL_STAGE3)
    chunked = load_json(FINAL_CHUNKED)
    direct = load_json(DIRECT_CHUNKED)

    if not isinstance(stage3, list):
        raise RuntimeError("Final Stage3 is not a list.")

    if not isinstance(chunked, list):
        raise RuntimeError("Final chunked artifact is not a list.")

    if not isinstance(direct, list):
        raise RuntimeError("Direct chunked artifact is not a list.")

    if len(stage3) != 191:
        raise RuntimeError(
            f"Unexpected final Stage3 count: {len(stage3)}"
        )

    if len(chunked) != 794:
        raise RuntimeError(
            f"Unexpected final chunk count: {len(chunked)}"
        )

    if len(direct) != 794:
        raise RuntimeError(
            f"Unexpected direct chunk count: {len(direct)}"
        )

    if chunked != direct:
        raise RuntimeError(
            "Final runtime chunked artifact differs from direct chunking."
        )

    attached = 0
    status = Counter()
    source_span_failures = 0
    local_span_failures = 0
    schema_failures = 0

    source_by_key = {}

    for document in stage3:
        if not isinstance(document, dict):
            raise RuntimeError("Stage3 contains a non-dict document.")

        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            continue

        celex = str(metadata.get("celex", "") or "")
        article = str(metadata.get("Article_number", "") or "")

        if article:
            key = (celex, article)

            if key in source_by_key:
                raise RuntimeError(
                    f"Duplicate Stage3 source identity: {key}"
                )

            source_by_key[key] = str(document.get("text", "") or "")

    for chunk_index, chunk in enumerate(chunked):
        if not isinstance(chunk, dict):
            schema_failures += 1
            continue

        metadata = chunk.get("metadata", {})

        if not isinstance(metadata, dict):
            schema_failures += 1
            continue

        owner_key = (
            str(metadata.get("celex", "") or ""),
            str(metadata.get("Article_number", "") or ""),
        )

        source_text = source_by_key.get(owner_key)
        chunk_text = str(chunk.get("text", "") or "")

        start = metadata.get("source_char_start")
        end = metadata.get("source_char_end")

        if (
            not isinstance(source_text, str)
            or not isinstance(start, int)
            or not isinstance(end, int)
            or start < 0
            or end < start
            or source_text[start:end] != chunk_text
        ):
            source_span_failures += 1

        payloads = metadata.get("legal_address_occurrences")

        if not isinstance(payloads, list):
            schema_failures += 1
            continue

        for payload in payloads:
            if not isinstance(payload, dict):
                schema_failures += 1
                continue

            attached += 1
            status[str(payload.get("resolution_status", "") or "")] += 1

            matched = str(payload.get("matched_text", "") or "")
            source_start = payload.get("source_char_start")
            source_end = payload.get("source_char_end")
            local_start = payload.get("chunk_char_start")
            local_end = payload.get("chunk_char_end")

            if (
                not isinstance(source_text, str)
                or not isinstance(source_start, int)
                or not isinstance(source_end, int)
                or source_start < 0
                or source_end < source_start
                or source_text[source_start:source_end] != matched
            ):
                source_span_failures += 1

            if (
                not isinstance(local_start, int)
                or not isinstance(local_end, int)
                or local_start < 0
                or local_end < local_start
                or chunk_text[local_start:local_end] != matched
            ):
                local_span_failures += 1

    if attached != 1549:
        raise RuntimeError(
            f"Unexpected legal-address occurrence count: {attached}"
        )

    expected_status = {
        "RESOLVED": 1070,
        "EXTERNAL_ACT": 432,
        "UNRESOLVED": 47,
    }

    if dict(status) != expected_status:
        raise RuntimeError(
            f"Unexpected legal-address status distribution: {dict(status)}"
        )

    if source_span_failures:
        raise RuntimeError(
            f"Source span verification failures: {source_span_failures}"
        )

    if local_span_failures:
        raise RuntimeError(
            f"Local span verification failures: {local_span_failures}"
        )

    if schema_failures:
        raise RuntimeError(
            f"Schema verification failures: {schema_failures}"
        )

    summary_stage3 = summary.get("stage3", {})
    summary_chunking = summary.get("chunking", {})
    summary_legal = summary.get("legal_addresses", {})

    if summary_stage3.get("documents") != 191:
        raise RuntimeError("Summary Stage3 count is not 191.")

    if summary_stage3.get("exact_xml_normalized_historical") is not True:
        raise RuntimeError(
            "Summary does not confirm exact XML-normalized Stage3 equality."
        )

    if summary_chunking.get("generated_chunks") != 794:
        raise RuntimeError("Summary chunk count is not 794.")

    if summary_chunking.get("generated_exact_direct") is not True:
        raise RuntimeError(
            "Summary does not confirm runtime/direct chunk equality."
        )

    if summary_legal.get("attached") != 1549:
        raise RuntimeError(
            "Summary legal-address occurrence count is not 1549."
        )

    return {
        "stage3_documents": len(stage3),
        "chunks": len(chunked),
        "direct_chunks": len(direct),
        "attached_occurrences": attached,
        "status": dict(status),
        "source_span_failures": source_span_failures,
        "local_span_failures": local_span_failures,
        "schema_failures": schema_failures,
        "stage3_sha256": digest(FINAL_STAGE3),
        "chunked_sha256": digest(FINAL_CHUNKED),
        "direct_chunked_sha256": digest(DIRECT_CHUNKED),
        "summary_sha256": digest(FINAL_SUMMARY),
    }


def collect_sources() -> tuple[list[Path], list[str]]:
    mandatory = []

    for relative in MANDATORY_RELATIVE_PATHS:
        path = ROOT / Path(relative)

        if not path.is_file():
            raise FileNotFoundError(
                f"Mandatory checkpoint file missing: {path}"
            )

        mandatory.append(path)

    optional = []
    missing_optional = []

    for relative in OPTIONAL_RELATIVE_PATHS:
        path = ROOT / Path(relative)

        if path.is_file():
            optional.append(path)
        else:
            missing_optional.append(relative)

    unique = {}

    for path in mandatory + optional:
        unique[relative_posix(path)] = path

    return (
        [
            unique[key]
            for key in sorted(unique)
        ],
        missing_optional,
    )


def copy_files(
    sources: list[Path],
) -> list[dict]:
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
                f"Checkpoint copy hash mismatch: {relative.as_posix()}"
            )

        copied.append(
            {
                "relative_path": relative.as_posix(),
                "source_sha256": source_hash,
                "checkpoint_sha256": destination_hash,
                "size_bytes": source.stat().st_size,
            }
        )

    return copied


def write_sha256sums(
    copied: list[dict],
) -> None:
    lines = [
        f"{row['checkpoint_sha256']}  {row['relative_path']}"
        for row in copied
    ]

    SHA256SUMS_PATH.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )


def verify_checkpoint(
    copied: list[dict],
) -> list[dict]:
    failures = []

    for row in copied:
        path = CHECKPOINT_DIR / Path(row["relative_path"])

        if not path.is_file():
            failures.append(
                {
                    "relative_path": row["relative_path"],
                    "type": "MISSING",
                }
            )
            continue

        actual = digest(path)

        if actual != row["checkpoint_sha256"]:
            failures.append(
                {
                    "relative_path": row["relative_path"],
                    "type": "HASH_MISMATCH",
                    "expected": row["checkpoint_sha256"],
                    "actual": actual,
                }
            )

    return failures


def main() -> int:
    print("=" * 120)
    print("P1-05D FINAL GREEN CHECKPOINT")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. PRE-CHECK HASH GATES")
    print("=" * 120)

    initial_hashes = validate_expected_hashes()

    for relative, actual in initial_hashes.items():
        print(relative, "=> PASS")
        print("  SHA256:", actual)

    print()
    print("=" * 120)
    print("2. FINAL SUMMARY / ARTIFACT VALIDATION")
    print("=" * 120)

    summary = validate_final_summary()
    artifact_validation = validate_final_artifacts(summary)

    print("Final P1-05D summary: GREEN")
    print("Stage3 documents:", artifact_validation["stage3_documents"])
    print("Chunks:", artifact_validation["chunks"])
    print(
        "Legal-address occurrences:",
        artifact_validation["attached_occurrences"],
    )
    print("Status:", artifact_validation["status"])
    print(
        "Source span failures:",
        artifact_validation["source_span_failures"],
    )
    print(
        "Local span failures:",
        artifact_validation["local_span_failures"],
    )
    print(
        "Schema failures:",
        artifact_validation["schema_failures"],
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

    sources, missing_optional = collect_sources()
    copied = copy_files(sources)

    write_sha256sums(copied)

    verification_failures = verify_checkpoint(copied)

    final_hashes = {
        relative: digest(ROOT / Path(relative))
        for relative in EXPECTED_HASHES
    }

    production_unchanged = (
        final_hashes == EXPECTED_HASHES
    )

    if not production_unchanged:
        raise RuntimeError(
            "A hash-gated source file changed during checkpoint creation."
        )

    if verification_failures:
        raise RuntimeError(
            f"Checkpoint verification failures: {verification_failures}"
        )

    manifest = {
        "phase": PHASE,
        "status": "CLOSED / GREEN / FROZEN",
        "checkpoint_name": CHECKPOINT_NAME,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "project_root": str(ROOT),
        "regulation_fixture": REGULATION,

        "canonical_baseline": {
            "historical_stage3_documents": 196,
            "current_stage3_documents": 191,
            "deleted_articles": [
                "028",
                "029",
                "030",
                "031",
                "032",
            ],
            "dlist_text_deltas": {
                "133": 12,
                "141": 2,
                "141B": 2,
                "total": 16,
            },
            "chunks": 794,
            "legal_address_occurrences": 1549,
            "legal_address_status": {
                "RESOLVED": 1070,
                "EXTERNAL_ACT": 432,
                "UNRESOLVED": 47,
            },
            "raw_article_representation_mismatches": 856,
            "article_normalization_failures": 0,
            "source_lookup_failures": 0,
            "source_roundtrip_failures": 0,
            "local_roundtrip_failures": 0,
            "schema_failures": 0,
            "network_used": False,
            "production_code_modified": False,
        },

        "final_gate": {
            "harness":
                "tests_manual/test_p1_05d_offline_end_to_end_final_green_gate.py",
            "harness_sha256":
                EXPECTED_HASHES[
                    "tests_manual/test_p1_05d_offline_end_to_end_final_green_gate.py"
                ],
            "summary":
                "tests_manual/test_p1_05d/offline_end_to_end_final_green_gate.json",
            "summary_sha256":
                artifact_validation["summary_sha256"],
            "generated_stage3_sha256":
                artifact_validation["stage3_sha256"],
            "generated_chunked_sha256":
                artifact_validation["chunked_sha256"],
            "direct_chunked_sha256":
                artifact_validation["direct_chunked_sha256"],
        },

        "frozen_hashes": final_hashes,

        "checkpoint": {
            "copied_files": len(copied),
            "missing_optional_files": missing_optional,
            "verification_failures": verification_failures,
            "sha256sums_file": "SHA256SUMS.txt",
        },

        "files": copied,

        "production_code_modified": False,
        "network_used": False,
        "overall_checkpoint_green": True,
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
    print("Missing optional files:", len(missing_optional))

    if missing_optional:
        for relative in missing_optional:
            print("  OPTIONAL_MISSING:", relative)

    print("Verification failures:", len(verification_failures))
    print("MANIFEST.json SHA256:", manifest_sha)
    print("SHA256SUMS.txt SHA256:", sums_sha)

    print()
    print("=" * 120)
    print("4. FINAL ASSERTIONS")
    print("=" * 120)

    checks = {
        "expected_hashes_exact":
            final_hashes == EXPECTED_HASHES,

        "final_summary_green":
            summary.get("overall_final_green") is True,

        "final_summary_failing_checks_0":
            summary.get("failing_checks") == [],

        "stage3_documents_191":
            artifact_validation["stage3_documents"] == 191,

        "chunks_794":
            artifact_validation["chunks"] == 794,

        "direct_chunks_794":
            artifact_validation["direct_chunks"] == 794,

        "attached_occurrences_1549":
            artifact_validation["attached_occurrences"] == 1549,

        "occurrence_status_exact":
            artifact_validation["status"]
            == {
                "RESOLVED": 1070,
                "EXTERNAL_ACT": 432,
                "UNRESOLVED": 47,
            },

        "source_span_failures_0":
            artifact_validation["source_span_failures"] == 0,

        "local_span_failures_0":
            artifact_validation["local_span_failures"] == 0,

        "schema_failures_0":
            artifact_validation["schema_failures"] == 0,

        "checkpoint_verification_failures_0":
            not verification_failures,

        "production_code_unmodified":
            production_unchanged,

        "network_used_false":
            summary.get("network_used") is False,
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
        "Overall P1-05 final checkpoint:",
        "GREEN" if overall else "RED",
    )
    print(
        "P1-05 FINAL STATUS:",
        "CLOSED / GREEN / FROZEN"
        if overall
        else "NOT CLOSED",
    )
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
