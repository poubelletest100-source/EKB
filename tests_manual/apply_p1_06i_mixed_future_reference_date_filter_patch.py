from __future__ import annotations

import difflib
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "eli_scraper.py"

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06h2_mixed_future_clean_red_pre_patch_20260816"
)

CHECKPOINT_TARGET = PREPATCH_CHECKPOINT / "modules" / "eli_scraper.py"
CHECKPOINT_MANIFEST = PREPATCH_CHECKPOINT / "MANIFEST.json"
CHECKPOINT_SUMS = PREPATCH_CHECKPOINT / "SHA256SUMS.txt"

P1_06G_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06g_chronological_selection_green_20260816"
)

EXPECTED_PRE_HASH = (
    "297fa0e62f583d2ef9e3795c6485adbf7121b9eafc146a992b6383c49737f3a3"
)

EXPECTED_PREPATCH_MANIFEST_HASH = (
    "a8c0edc9d3c8fc64ced058fda006c39a27b69a2bd6ebbc5a4ae359b93aae4aba"
)

EXPECTED_PREPATCH_SUMS_HASH = (
    "79b19525d0d0d75448eedc6fe4dca3a2b1919c6b425099ef0dcf15d6ccc6dfbb"
)

EXPECTED_P1_06G_MANIFEST_HASH = (
    "e41f6a4dae606150fb9bffaf490d94aece985899cb54c725ac34f349127c1ea5"
)

EXPECTED_P1_06G_SUMS_HASH = (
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

OLD_BLOCK = '''            resources = _legal_resources(soup)

            if not resources:
                continue

            if len(resources) == 1:
'''

NEW_BLOCK = '''            resources = _legal_resources(soup)

            if not resources:
                continue

            # P1-06H2: reference_date is a hard upper bound for every
            # explicitly dated resource, including mixed dated + OJ/root sets.
            try:
                reference = date.fromisoformat(str(reference_date))
            except ValueError:
                reference = None

            if reference is not None:
                resources = [
                    resource
                    for resource in resources
                    if (
                        (expression_date := _resource_expression_date(resource))
                        is None
                        or expression_date <= reference
                    )
                ]

                if not resources:
                    continue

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
        "P1-06I - APPLY MINIMAL MIXED-FUTURE "
        "REFERENCE-DATE FILTER PATCH"
    )
    print("=" * 120)

    verify_frozen_files()

    required_paths = [
        TARGET,
        CHECKPOINT_TARGET,
        CHECKPOINT_MANIFEST,
        CHECKPOINT_SUMS,
        P1_06G_CHECKPOINT / "MANIFEST.json",
        P1_06G_CHECKPOINT / "SHA256SUMS.txt",
    ]

    for path in required_paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    current_hash = digest(TARGET)
    checkpoint_target_hash = digest(CHECKPOINT_TARGET)
    checkpoint_manifest_hash = digest(CHECKPOINT_MANIFEST)
    checkpoint_sums_hash = digest(CHECKPOINT_SUMS)
    p1_06g_manifest_hash = digest(
        P1_06G_CHECKPOINT / "MANIFEST.json"
    )
    p1_06g_sums_hash = digest(
        P1_06G_CHECKPOINT / "SHA256SUMS.txt"
    )

    print("Current eli_scraper.py SHA256:", current_hash)
    print("Checkpoint eli_scraper.py SHA256:", checkpoint_target_hash)
    print("H2 checkpoint MANIFEST SHA256:", checkpoint_manifest_hash)
    print("H2 checkpoint SHA256SUMS SHA256:", checkpoint_sums_hash)
    print("P1-06G MANIFEST SHA256:", p1_06g_manifest_hash)
    print("P1-06G SHA256SUMS SHA256:", p1_06g_sums_hash)

    if current_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: current eli_scraper.py does not match "
            "the P1-06H2 pre-patch baseline."
        )

    if checkpoint_target_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: H2 checkpoint eli_scraper.py mismatch."
        )

    if checkpoint_manifest_hash != EXPECTED_PREPATCH_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: H2 checkpoint MANIFEST mismatch."
        )

    if checkpoint_sums_hash != EXPECTED_PREPATCH_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: H2 checkpoint SHA256SUMS mismatch."
        )

    if p1_06g_manifest_hash != EXPECTED_P1_06G_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: frozen P1-06G MANIFEST mismatch."
        )

    if p1_06g_sums_hash != EXPECTED_P1_06G_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: frozen P1-06G SHA256SUMS mismatch."
        )

    source = TARGET.read_text(encoding="utf-8")

    occurrence_count = source.count(OLD_BLOCK)

    if occurrence_count != 1:
        raise RuntimeError(
            f"Refusing patch: expected OLD_BLOCK exactly once, "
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
            "Refusing patch: H2 patch must be insertion-only "
            "at the guarded selection boundary."
        )

    if len(added_code_lines) < 10:
        raise RuntimeError(
            "Refusing patch: unexpectedly small guarded insertion."
        )

    tmp_path = TARGET.with_suffix(
        TARGET.suffix + ".p1_06i_tmp"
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
            "H2 pre-patch checkpoint copy changed unexpectedly."
        )

    if (
        digest(P1_06G_CHECKPOINT / "MANIFEST.json")
        != EXPECTED_P1_06G_MANIFEST_HASH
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
    print("H2 pre-patch checkpoint preserved:", True)
    print("P1-06G frozen checkpoint preserved:", True)
    print("Other frozen production files unchanged:", True)
    print("P1-06C content-validation scope untouched:", True)
    print("General OJ-vs-consolidated precedence changed:", False)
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
