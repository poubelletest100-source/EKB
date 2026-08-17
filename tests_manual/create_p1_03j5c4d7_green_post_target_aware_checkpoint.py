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
    / "p1_03j5c4d7_green_post_target_aware_20260816"
)

EXPECTED_HASHES = {
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",

    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",

    "tests_manual/test_p1_03j5c4b4/final_reconciled_strict_structure_oracle_v4.json":
        "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec",

    "tests_manual/test_p1_03j5c4d7_official_post_d6_generic_target_aware_contract.py":
        "a01656a437f5d3722e6d31a3dcc35e3fef96da94bf9730ce452548142629baef",
}

OPTIONAL_FILES = [
    "tests_manual/test_p1_03j5c4d1_article520_scoped_current_target_aware_inventory.py",
    "tests_manual/test_p1_03j5c4d2_global_foreign_scope_strict_host_antecedent_inventory.py",
    "tests_manual/test_p1_03j5c4d3_article520_target_aware_host_override_contract_red.py",
    "tests_manual/test_p1_03j5c4d4_target_aware_scope_override_source_anatomy.py",
    "tests_manual/test_p1_03j5c4d5_host_scope_override_span_prototype.py",
    "tests_manual/apply_p1_03j5c4d6_generic_target_aware_host_scope_override.py",
    "tests_manual/test_p1_03j5c4d7/official_post_d6_target_aware_contract_green.json",
    "test_p1_03j5c4d1_output.txt",
    "test_p1_03j5c4d2_output.txt",
    "test_p1_03j5c4d3_output.txt",
    "test_p1_03j5c4d4_output.txt",
    "test_p1_03j5c4d5_output.txt",
    "test_p1_03j5c4d7_output.txt",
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
        "P1-03J5C4D7 GREEN CHECKPOINT - POST TARGET-AWARE"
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

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    copied = []

    print()
    print("2. COPY REQUIRED FILES")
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

    print()
    print("3. COPY OPTIONAL TRACE FILES")
    print("-" * 120)

    for relative in OPTIONAL_FILES:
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
            "p1_03j5c4d7_green_post_target_aware_20260816",

        "created_local":
            datetime.now().astimezone().isoformat(),

        "purpose":
            (
                "Freeze official GREEN state after generic target-aware "
                "host-act override in resolved foreign legal scopes, before "
                "P1-03 J6 transition/non-regression."
            ),

        "product_state": {
            "legacy_occurrences":
                4997,

            "legacy_status": {
                "RESOLVED":
                    4508,
                "EXTERNAL_ACT":
                    476,
                "UNRESOLVED":
                    13,
            },

            "contextual_occurrences":
                6117,

            "contextual_status": {
                "RESOLVED":
                    5572,
                "EXTERNAL_ACT":
                    526,
                "UNRESOLVED":
                    19,
            },

            "strict_occurrences":
                1120,

            "strict_status": {
                "RESOLVED":
                    1064,
                "EXTERNAL_ACT":
                    50,
                "UNRESOLVED":
                    6,
            },

            "semantic_classes": {
                "ordinary_current_exact":
                    "973/973",
                "target_aware_scoped_current_exact":
                    "4/4",
                "external_exact":
                    "50/50",
                "annex_exact":
                    "58/58",
                "subsection_exact":
                    "29/29",
                "fail_closed_safe":
                    "6/6",
                "non_external_externalized":
                    0,
            },

            "strict_unresolved": {
                "total":
                    6,
                "meaning":
                    "Exactly the six intended fail-closed rows.",
                "keys": [
                    ["293", 194, 204],
                    ["293", 206, 214],
                    ["293", 216, 225],
                    ["325BA", 649, 658],
                    ["325BA", 1055, 1064],
                    ["512", 206, 215],
                ],
            },

            "genericity": {
                "celex_literals_in_target_aware_helper":
                    0,
                "article_520_literal":
                    False,
                "runtime_source_celex":
                    True,
                "runtime_scope_target_celex":
                    True,
                "runtime_active_hierarchy":
                    True,
                "runtime_textual_antecedent":
                    True,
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
    print("4. CHECKPOINT RESULT")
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
        "Checkpoint status: GREEN / CREATED"
    )
    print("=" * 120)

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
