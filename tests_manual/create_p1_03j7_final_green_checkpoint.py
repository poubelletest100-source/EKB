from __future__ import annotations

from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_03j7_final_green_20260816"
)

J7_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_03j7"
    / "p1_03_final_closure_green.json"
)

EXPECTED_HASHES = {
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",

    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",

    "tests_manual/test_p1_03j5c4b4/final_reconciled_strict_structure_oracle_v4.json":
        "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec",

    "tests_manual/test_p1_03j6_global_transition_non_regression_gate.py":
        "6f4608d038e3df54810c635004e5683b52e6c46f31d76600aa290cc01bab5da4",

    "tests_manual/test_p1_03j6/transition_non_regression_global_green.json":
        "027cf5504aaf0b0149440cd00053a00e5aa84f591a1bb4e01ce5940c8c51df09",

    "tests_manual/test_p1_03j7_final_closure_gate.py":
        "2defea43eeec29e0b2dc728dcee7d49c113455d7bd9a2f79d9281a82721c5075",

    "checkpoints/p1_03j5c4d7_green_post_target_aware_20260816/checkpoint_manifest.json":
        "6e89b3c318b17cf84e33cc054d63023712f8103115fd178eb51ebd7553b10d5d",
}

OPTIONAL_FILES = [
    "tests_manual/test_p1_03j7/p1_03_final_closure_green.json",
    "test_p1_03j6_output.txt",
    "test_p1_03j7_output.txt",
    "tests_manual/test_p1_03j5c4d7/official_post_d6_target_aware_contract_green.json",
    "tests_manual/test_p1_03j5c4d7_official_post_d6_generic_target_aware_contract.py",
    "tests_manual/apply_p1_03j5c4d6_generic_target_aware_host_scope_override.py",
    "tests_manual/test_p1_03j5c4d5_host_scope_override_span_prototype.py",
    "tests_manual/test_p1_03j5c4d3/article520_target_aware_host_override_contract_red.json",
    "tests_manual/test_p1_03j5c4c5/post_c4_annex_semantic_contract_green.json",
    "tests_manual/test_p1_03j5c4b8d/post_b8c_external_semantic_contract_green.json",
]


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def copy_preserving_relative(
    relative: str,
) -> dict:
    source = ROOT / relative
    destination = CHECKPOINT / relative

    if not source.exists():
        return {
            "relative_path": relative,
            "present": False,
            "copied": False,
        }

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copy2(
        source,
        destination,
    )

    return {
        "relative_path": relative,
        "present": True,
        "copied": True,
        "sha256": digest(
            source
        ),
        "size_bytes": source.stat().st_size,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-03J7 FINAL GREEN CHECKPOINT"
    )
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists: {CHECKPOINT}"
        )

    verified = {}

    print()
    print("1. VERIFY FROZEN INPUTS")
    print("-" * 120)

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative

        if not path.exists():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        ok = actual == expected

        verified[
            relative
        ] = {
            "expected_sha256": expected,
            "actual_sha256": actual,
            "match": ok,
        }

        print(
            relative,
            "=>",
            "PASS" if ok else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not ok:
            raise RuntimeError(
                f"Hash mismatch for {relative}"
            )

    print()
    print("2. VERIFY J7 FINAL DECISION")
    print("-" * 120)

    if not J7_SUMMARY.exists():
        raise FileNotFoundError(
            J7_SUMMARY
        )

    j7 = json.loads(
        J7_SUMMARY.read_text(
            encoding="utf-8"
        )
    )

    j7_hash = digest(
        J7_SUMMARY
    )

    j7_checks = dict(
        j7.get(
            "checks",
            {}
        )
    )

    j7_assertions_all_pass = (
        bool(
            j7_checks
        )
        and all(
            bool(
                value
            )
            for value
            in j7_checks.values()
        )
    )

    j7_final_green = (
        str(
            j7.get(
                "p1_03_final_status",
                "",
            )
        )
        == "GREEN"
    )

    chunking_ready = (
        str(
            j7.get(
                "chunking_integration_gate",
                "",
            )
        )
        == "READY"
    )

    j7_production_unmodified = (
        j7.get(
            "production_code_modified"
        )
        is False
    )

    j7_network_unused = (
        j7.get(
            "network_used"
        )
        is False
    )

    print(
        "J7 summary SHA256:",
        j7_hash,
    )
    print(
        "J7 all assertions PASS:",
        j7_assertions_all_pass,
    )
    print(
        "P1-03 final status GREEN:",
        j7_final_green,
    )
    print(
        "Chunking integration gate READY:",
        chunking_ready,
    )
    print(
        "Production unmodified by J7:",
        j7_production_unmodified,
    )
    print(
        "Network unused by J7:",
        j7_network_unused,
    )

    if not all(
        (
            j7_assertions_all_pass,
            j7_final_green,
            chunking_ready,
            j7_production_unmodified,
            j7_network_unused,
        )
    ):
        raise RuntimeError(
            "Refusing final checkpoint: J7 final decision is not fully GREEN/READY."
        )

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    copied = []

    print()
    print("3. COPY REQUIRED FILES")
    print("-" * 120)

    for relative in EXPECTED_HASHES:
        item = copy_preserving_relative(
            relative
        )
        copied.append(
            item
        )
        print(
            relative,
            "=> COPIED",
        )

    # J7 summary is required semantically, although its hash is discovered at
    # checkpoint time after validating its contents.
    j7_relative = str(
        J7_SUMMARY.relative_to(
            ROOT
        )
    ).replace(
        "\\",
        "/",
    )

    j7_item = copy_preserving_relative(
        j7_relative
    )
    copied.append(
        j7_item
    )

    print(
        j7_relative,
        "=> COPIED",
    )

    print()
    print("4. COPY OPTIONAL TRACE FILES")
    print("-" * 120)

    already = {
        item[
            "relative_path"
        ]
        for item
        in copied
    }

    for relative in OPTIONAL_FILES:
        if relative in already:
            continue

        item = copy_preserving_relative(
            relative
        )
        copied.append(
            item
        )

        print(
            relative,
            "=>",
            "COPIED"
            if item[
                "copied"
            ]
            else "NOT PRESENT",
        )

    manifest = {
        "checkpoint":
            "p1_03j7_final_green_20260816",

        "created_local":
            datetime.now().astimezone().isoformat(),

        "purpose":
            (
                "Final immutable local checkpoint for P1-03 after J7 closure. "
                "P1-03 is GREEN and the legal-address engine is READY for "
                "chunking integration."
            ),

        "final_decision": {
            "p1_03_final_status":
                "GREEN",
            "chunking_integration_gate":
                "READY",
            "j7_summary_sha256":
                j7_hash,
            "j7_all_assertions_pass":
                True,
            "production_code_modified_by_j7":
                False,
            "network_used_by_j7":
                False,
        },

        "final_state": {
            "stage3": {
                "documents":
                    738,
                "articles":
                    737,
                "active_hierarchy_paths":
                    185,
            },

            "legacy": {
                "total":
                    4997,
                "status": {
                    "RESOLVED":
                        4508,
                    "EXTERNAL_ACT":
                        476,
                    "UNRESOLVED":
                        13,
                },
            },

            "contextual": {
                "total":
                    6117,
                "status": {
                    "RESOLVED":
                        5572,
                    "EXTERNAL_ACT":
                        526,
                    "UNRESOLVED":
                        19,
                },
            },

            "strict": {
                "total":
                    1120,
                "status": {
                    "RESOLVED":
                        1064,
                    "EXTERNAL_ACT":
                        50,
                    "UNRESOLVED":
                        6,
                },
            },

            "strict_semantic_classes": {
                "ordinary_current_exact":
                    "973/973",
                "target_aware_current_exact":
                    "4/4",
                "external_exact":
                    "50/50",
                "annex_exact":
                    "58/58",
                "subsection_exact":
                    "29/29",
                "fail_closed_exact":
                    "6/6",
            },

            "strict_unresolved": {
                "meaning":
                    "Exactly the six intended fail-closed references.",
                "keys": [
                    ["293", 194, 204],
                    ["293", 206, 214],
                    ["293", 216, 225],
                    ["325BA", 649, 658],
                    ["325BA", 1055, 1064],
                    ["512", 206, 215],
                ],
            },

            "transition_identity":
                "6117 contextual = 4997 exact legacy non-strict + 1120 strict",

            "global_safety": {
                "exact_span_failures":
                    0,
                "heading_overlaps":
                    0,
                "public_occurrence_overlaps":
                    0,
                "resolved_without_target":
                    0,
                "external_or_unresolved_with_internal_target":
                    0,
                "external_target_celex_on_non_external_status":
                    0,
                "resolved_overlap_strict_external_oracle":
                    0,
            },

            "genericity": {
                "target_aware_helper_celex_literals":
                    0,
                "target_aware_helper_article_520_literal":
                    False,
                "celex_or_article_hardcoding_required":
                    False,
            },
        },

        "verified_hashes":
            verified,

        "files":
            copied,

        "network_used":
            False,

        "git_used":
            False,
    }

    manifest_path = (
        CHECKPOINT
        / "checkpoint_manifest.json"
    )

    manifest_path.write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    manifest_hash = digest(
        manifest_path
    )

    hash_lines = []

    for item in copied:
        if item.get(
            "copied"
        ):
            hash_lines.append(
                f"{item['sha256']}  {item['relative_path']}"
            )

    hash_lines.append(
        f"{manifest_hash}  checkpoint_manifest.json"
    )

    hashes_path = (
        CHECKPOINT
        / "SHA256SUMS.txt"
    )

    hashes_path.write_text(
        "\n".join(
            hash_lines
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("5. FINAL CHECKPOINT RESULT")
    print("-" * 120)
    print(
        "Checkpoint:",
        CHECKPOINT,
    )
    print(
        "Manifest:",
        manifest_path,
    )
    print(
        "Manifest SHA256:",
        manifest_hash,
    )
    print(
        "SHA256SUMS:",
        hashes_path,
    )
    print(
        "P1-03 status: GREEN"
    )
    print(
        "Chunking integration gate: READY"
    )
    print(
        "Checkpoint status: GREEN / CREATED"
    )
    print("=" * 120)

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
