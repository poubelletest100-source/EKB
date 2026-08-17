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
    / "p1_03j5c4c5_green_post_annex_20260816"
)

EXPECTED_HASHES = {
    "modules/legal_addresses.py":
        "49887369a116b2de8f8802842f7edf879c05744e92e041cf72088af054b294f7",

    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",

    "tests_manual/test_p1_03j5c4b4/final_reconciled_strict_structure_oracle_v4.json":
        "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec",

    "tests_manual/test_p1_03j5c4c5_official_post_c4_annex_semantic_contract.py":
        "b1f737828515614f42e06df88f96be013f9ff3063d8d856f7bf075b365c16265",
}

OPTIONAL_FILES = [
    "tests_manual/apply_p1_03j5c4c4_current_annex_legal_address_resolution.py",
    "tests_manual/test_p1_03j5c4c1_current_annex_semantic_inventory.py",
    "tests_manual/test_p1_03j5c4c2_current_annex_resolution_contract_red.py",
    "tests_manual/test_p1_03j5c4c3_strict_annex_production_source_anatomy.py",
    "tests_manual/test_p1_03j5c4c5/post_c4_annex_semantic_contract_green.json",
    "test_p1_03j5c4c1_output.txt",
    "test_p1_03j5c4c2_output.txt",
    "test_p1_03j5c4c3_output.txt",
    "test_p1_03j5c4c5_output.txt",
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
        "P1-03J5C4C5 GREEN CHECKPOINT - POST ANNEX"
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
            "p1_03j5c4c5_green_post_annex_20260816",

        "created_local":
            datetime.now().astimezone().isoformat(),

        "purpose":
            (
                "Freeze official GREEN state after current-act Annex legal-address "
                "resolution, before Article 520 target-aware semantics."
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
                    5568,
                "EXTERNAL_ACT":
                    526,
                "UNRESOLVED":
                    23,
            },

            "strict_occurrences":
                1120,

            "strict_status": {
                "RESOLVED":
                    1060,
                "EXTERNAL_ACT":
                    50,
                "UNRESOLVED":
                    10,
            },

            "semantic_classes": {
                "ordinary_current_exact":
                    "973/973",
                "article520_scoped_current_held":
                    "4/4",
                "external_exact":
                    "50/50",
                "annex_resolved_exact":
                    "58/58",
                "subsection_resolved":
                    "29/29",
                "fail_closed_safe":
                    "6/6",
                "non_external_externalized":
                    0,
            },

            "remaining_strict_unresolved": {
                "article520_scoped_current_held":
                    4,
                "fail_closed":
                    6,
                "total":
                    10,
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
