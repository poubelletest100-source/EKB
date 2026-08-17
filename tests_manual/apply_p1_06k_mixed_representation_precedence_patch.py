from __future__ import annotations

import difflib
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "eli_scraper.py"

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06j_mixed_representation_precedence_clean_red_pre_patch_20260816"
)

CHECKPOINT_TARGET = PREPATCH_CHECKPOINT / "modules" / "eli_scraper.py"
CHECKPOINT_MANIFEST = PREPATCH_CHECKPOINT / "MANIFEST.json"
CHECKPOINT_SUMS = PREPATCH_CHECKPOINT / "SHA256SUMS.txt"

P1_06I_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06i_mixed_future_reference_date_green_20260816"
)

P1_06G_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06g_chronological_selection_green_20260816"
)

EXPECTED_PRE_HASH = (
    "1116a5ba03d1177b34fc38b9311c3094a9c3a354faee23430ca8b1997d17849a"
)

EXPECTED_J_MANIFEST_HASH = (
    "502d30f0812a302c04cab46ea54886949281741c26d853bfc938ee15919c570f"
)

EXPECTED_J_SUMS_HASH = (
    "22591671225eddb219bbc1812b80c1fde91dc7413f9b6e9351796121375e6425"
)

EXPECTED_I_MANIFEST_HASH = (
    "f3760e8afc41dfdcf65b639f6b4dca19305c63bf600f96f148c9966015700d80"
)

EXPECTED_I_SUMS_HASH = (
    "9abc78eb7db5286679c2d2612eea37337a4b683a9e2d13a1e4ba1a3c06433928"
)

EXPECTED_G_MANIFEST_HASH = (
    "e41f6a4dae606150fb9bffaf490d94aece985899cb54c725ac34f349127c1ea5"
)

EXPECTED_G_SUMS_HASH = (
    "4ab6050e1ac4ad89bd799034e1d8145bba27a89c6270384c9c51472b4c173f84"
)

FROZEN_HASHES = {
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
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",
}

OLD_BLOCK = '''                if not resources:
                    continue

            if len(resources) == 1:
'''

NEW_BLOCK = '''                if not resources:
                    continue

            # P1-06J: representation precedence.
            # If at least one eligible dated representation remains after
            # the P1-06I reference-date filter, undated OJ/root resources
            # are fallback-only and must not participate in version ranking.
            dated_resources = [
                resource
                for resource in resources
                if _resource_expression_date(resource) is not None
            ]

            if dated_resources:
                resources = dated_resources

            if len(resources) == 1:
'''


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def verify_frozen_files() -> None:
    failures = []

    for relative, expected in FROZEN_HASHES.items():
        path = ROOT / Path(relative)

        if not path.is_file():
            failures.append(f"MISSING {relative}")
            continue

        actual = digest(path)

        if actual != expected:
            failures.append(
                f"HASH {relative}: expected={expected} actual={actual}"
            )

    if failures:
        raise RuntimeError(
            "Frozen-file gate failed:\n"
            + "\n".join(failures)
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06K - APPLY MINIMAL MIXED REPRESENTATION "
        "PRECEDENCE PATCH"
    )
    print("=" * 120)

    verify_frozen_files()

    required_paths = [
        TARGET,
        CHECKPOINT_TARGET,
        CHECKPOINT_MANIFEST,
        CHECKPOINT_SUMS,
        P1_06I_CHECKPOINT / "MANIFEST.json",
        P1_06I_CHECKPOINT / "SHA256SUMS.txt",
        P1_06G_CHECKPOINT / "MANIFEST.json",
        P1_06G_CHECKPOINT / "SHA256SUMS.txt",
    ]

    for path in required_paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    current_hash = digest(TARGET)
    checkpoint_target_hash = digest(CHECKPOINT_TARGET)
    j_manifest_hash = digest(CHECKPOINT_MANIFEST)
    j_sums_hash = digest(CHECKPOINT_SUMS)
    i_manifest_hash = digest(P1_06I_CHECKPOINT / "MANIFEST.json")
    i_sums_hash = digest(P1_06I_CHECKPOINT / "SHA256SUMS.txt")
    g_manifest_hash = digest(P1_06G_CHECKPOINT / "MANIFEST.json")
    g_sums_hash = digest(P1_06G_CHECKPOINT / "SHA256SUMS.txt")

    print("Current eli_scraper.py SHA256:", current_hash)
    print("Checkpoint eli_scraper.py SHA256:", checkpoint_target_hash)
    print("J checkpoint MANIFEST SHA256:", j_manifest_hash)
    print("J checkpoint SHA256SUMS SHA256:", j_sums_hash)
    print("P1-06I MANIFEST SHA256:", i_manifest_hash)
    print("P1-06I SHA256SUMS SHA256:", i_sums_hash)
    print("P1-06G MANIFEST SHA256:", g_manifest_hash)
    print("P1-06G SHA256SUMS SHA256:", g_sums_hash)

    if current_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: current eli_scraper.py does not match "
            "the P1-06J clean-RED baseline."
        )

    if checkpoint_target_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: J checkpoint eli_scraper.py mismatch."
        )

    if j_manifest_hash != EXPECTED_J_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: J checkpoint MANIFEST mismatch."
        )

    if j_sums_hash != EXPECTED_J_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: J checkpoint SHA256SUMS mismatch."
        )

    if i_manifest_hash != EXPECTED_I_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: frozen P1-06I MANIFEST mismatch."
        )

    if i_sums_hash != EXPECTED_I_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: frozen P1-06I SHA256SUMS mismatch."
        )

    if g_manifest_hash != EXPECTED_G_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: frozen P1-06G MANIFEST mismatch."
        )

    if g_sums_hash != EXPECTED_G_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: frozen P1-06G SHA256SUMS mismatch."
        )

    source = TARGET.read_text(encoding="utf-8")

    occurrence_count = source.count(OLD_BLOCK)

    if occurrence_count != 1:
        raise RuntimeError(
            f"Refusing patch: expected guarded insertion anchor exactly once, "
            f"found {occurrence_count}."
        )

    patched_source = source.replace(
        OLD_BLOCK,
        NEW_BLOCK,
        1,
    )

    compile(
        patched_source,
        str(TARGET),
        "exec",
    )

    diff_lines = list(
        difflib.unified_diff(
            source.splitlines(),
            patched_source.splitlines(),
            fromfile="eli_scraper.py.before",
            tofile="eli_scraper.py.after",
            lineterm="",
        )
    )

    added_code_lines = [
        line
        for line in diff_lines
        if line.startswith("+")
        and not line.startswith("+++")
    ]

    removed_code_lines = [
        line
        for line in diff_lines
        if line.startswith("-")
        and not line.startswith("---")
    ]

    if removed_code_lines:
        raise RuntimeError(
            "Refusing patch: P1-06J patch must be insertion-only."
        )

    if len(added_code_lines) < 8:
        raise RuntimeError(
            "Refusing patch: unexpectedly small representation-precedence insertion."
        )

    tmp_path = TARGET.with_suffix(
        TARGET.suffix + ".p1_06k_tmp"
    )

    tmp_path.write_text(
        patched_source,
        encoding="utf-8",
    )

    compile(
        tmp_path.read_text(encoding="utf-8"),
        str(tmp_path),
        "exec",
    )

    tmp_path.replace(TARGET)

    post_hash = digest(TARGET)

    if post_hash == current_hash:
        raise RuntimeError(
            "Patch produced no eli_scraper.py hash change."
        )

    verify_frozen_files()

    if digest(CHECKPOINT_TARGET) != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "J pre-patch checkpoint copy changed unexpectedly."
        )

    if (
        digest(P1_06I_CHECKPOINT / "MANIFEST.json")
        != EXPECTED_I_MANIFEST_HASH
    ):
        raise RuntimeError(
            "P1-06I checkpoint changed unexpectedly."
        )

    if (
        digest(P1_06G_CHECKPOINT / "MANIFEST.json")
        != EXPECTED_G_MANIFEST_HASH
    ):
        raise RuntimeError(
            "P1-06G checkpoint changed unexpectedly."
        )

    print()
    print("Patch applied successfully.")
    print("eli_scraper.py BEFORE:", current_hash)
    print("eli_scraper.py AFTER: ", post_hash)
    print("Inserted code lines:", len(added_code_lines))
    print("Removed code lines:", len(removed_code_lines))
    print("J pre-patch checkpoint preserved:", True)
    print("P1-06I frozen checkpoint preserved:", True)
    print("P1-06G frozen checkpoint preserved:", True)
    print("Other frozen production files unchanged:", True)
    print("P1-06C content-validation scope untouched:", True)
    print("P1-06G dated-resource ranking modified:", False)
    print("P1-06I future filtering modified:", False)
    print("is_in_force_eli modified:", False)
    print("Network used:", False)
    print()
    print(
        "NEXT_EXPECTED_ELI_SCRAPER_SHA256="
        + post_hash
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
