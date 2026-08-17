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
    / "p1_03j5c4b8d_green_post_external_20260815"
)

EXPECTED_HASHES = {
    "modules/legal_addresses.py":
        "8ad6822114384a75b8c7af1e0ec6d375fab608424061f25c3f92b7288a0acce7",

    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",

    "tests_manual/test_p1_03j5c4b4/final_reconciled_strict_structure_oracle_v4.json":
        "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec",

    "tests_manual/test_p1_03j5c4b8d_official_post_b8c_strict_external_contract.py":
        "463259813ee148422e37697eec82effc94b4bbcc8eae8bc24c612a836c011611",
}

OPTIONAL_FILES = [
    "tests_manual/apply_p1_03j5c4b7_strict_external_phrase_bindings.py",
    "tests_manual/apply_p1_03j5c4b7c_explicit_bridge_terminal_fix.py",
    "tests_manual/apply_p1_03j5c4b8c_strict_external_status_promotion.py",
    "tests_manual/test_p1_03j5c4b7b_explicit_bridge_validator_contract_red.py",
    "tests_manual/test_p1_03j5c4b8b_with_external_target_status_transition_contract_red.py",
    "tests_manual/test_p1_03j5c4b8d/post_b8c_external_semantic_contract_green.json",
    "test_p1_03j5c4b8d_output.txt",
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
        "P1-03J5C4B8D GREEN CHECKPOINT - POST EXTERNAL STRICT STRUCTURES"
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
            "p1_03j5c4b8d_green_post_external_20260815",

        "created_local":
            datetime.now().astimezone().isoformat(),

        "purpose":
            (
                "Freeze official GREEN state after strict external structure "
                "semantics: 50/50 EXTERNAL_ACT exact against oracle V4, before "
                "starting the Annex semantic phase."
            ),

        "binding_product_state": {
            "legacy_occurrences":
                4997,
            "contextual_occurrences":
                6117,
            "strict_occurrences":
                1120,

            "strict_status": {
                "RESOLVED":
                    1002,
                "EXTERNAL_ACT":
                    50,
                "UNRESOLVED":
                    68,
            },

            "semantic_classes": {
                "ordinary_current_exact":
                    "973/973",
                "article520_scoped_current_held":
                    "4/4",
                "external_exact":
                    "50/50",
                "annex_unresolved_targetless":
                    "58/58",
                "subsection_resolved":
                    "29/29",
                "fail_closed_safe":
                    "6/6",
                "non_external_externalized":
                    0,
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
