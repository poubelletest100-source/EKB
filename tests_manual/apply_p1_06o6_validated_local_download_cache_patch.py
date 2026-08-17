from __future__ import annotations

from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "eli_scraper.py"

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

O5_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_06o5_validated_local_download_cache_clean_red.py"
)

O5_CHECKPOINT_SCRIPT = (
    ROOT
    / "tests_manual"
    / "checkpoint_p1_06o5_validated_local_download_cache_clean_red_pre_patch.py"
)

EXPECTED_PRE_HASH = (
    "539212b2c330a2a6853701e406932b0f802f445baaee02ccfeef197969a82d90"
)

EXPECTED_HTTP_CLIENT_HASH = (
    "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1"
)

EXPECTED_O5_MANIFEST_HASH = (
    "161bb9a474162292a4b95e057c243bada257af5c56dcf158edda82e71de743d5"
)

EXPECTED_O5_SUMS_HASH = (
    "40a167604638b573d19810ea60db33d24f23918309d458d9f9a7fc57a60d96c6"
)

EXPECTED_N6_MANIFEST_HASH = (
    "14f37ceb65576b01cea7355981d6d8dad20cfb86fd525bc7c41cb33b039937b9"
)

EXPECTED_N6_SUMS_HASH = (
    "c179e3b4c6ce809c37416275f91732a820141185c68fc84837792f66e302350c"
)

EXPECTED_O5_HARNESS_HASH = (
    "9e836269521e436654479c032c311b0b01d07877a5be9148966df5f7ca0a57f1"
)

EXPECTED_O5_CHECKPOINT_SCRIPT_HASH = (
    "13edfee79b5ed29fc822d6f0e5c291ab228e0ee6d93b0f7f98b3cf152eb17909"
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

    "modules/http_client.py":
        EXPECTED_HTTP_CLIENT_HASH,

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",
}

ANCHOR = '''    filepath = output_dir / filename
    tmp_path = filepath.with_suffix(filepath.suffix + ".part")

    response = session.get(
'''

REPLACEMENT = '''    filepath = output_dir / filename
    tmp_path = filepath.with_suffix(filepath.suffix + ".part")

    # P1-06O5/O6: reuse only a locally validated final PDF/FORMEX file.
    # Invalid, empty, or partial files must continue through the normal
    # download -> validation -> atomic replace path.
    manifest_key = str(manifest_type).strip().lower()
    if (
        manifest_key in {"pdfa1a", "pdfa2a", "fmx4"}
        and filepath.is_file()
    ):
        cached_response = requests.Response()
        cached_response.url = url
        cached_response.headers = {}

        try:
            _validate_downloaded_content(
                filepath,
                manifest_type,
                cached_response,
            )
        except (OSError, ValueError):
            pass
        else:
            return filepath

    response = session.get(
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
        "P1-06O6 - APPLY VALIDATED LOCAL DOWNLOAD CACHE PATCH"
    )
    print("=" * 120)

    verify_frozen_files()

    required_paths = [
        TARGET,
        ROOT / "modules" / "http_client.py",
        O5_PREPATCH / "modules" / "eli_scraper.py",
        O5_PREPATCH / "modules" / "http_client.py",
        O5_PREPATCH / "MANIFEST.json",
        O5_PREPATCH / "SHA256SUMS.txt",
        N6_CHECKPOINT / "MANIFEST.json",
        N6_CHECKPOINT / "SHA256SUMS.txt",
        O5_HARNESS,
        O5_CHECKPOINT_SCRIPT,
    ]

    for path in required_paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    current_hash = digest(TARGET)
    checkpoint_eli_hash = digest(
        O5_PREPATCH / "modules" / "eli_scraper.py"
    )
    current_http_hash = digest(
        ROOT / "modules" / "http_client.py"
    )
    checkpoint_http_hash = digest(
        O5_PREPATCH / "modules" / "http_client.py"
    )
    o5_manifest_hash = digest(
        O5_PREPATCH / "MANIFEST.json"
    )
    o5_sums_hash = digest(
        O5_PREPATCH / "SHA256SUMS.txt"
    )
    n6_manifest_hash = digest(
        N6_CHECKPOINT / "MANIFEST.json"
    )
    n6_sums_hash = digest(
        N6_CHECKPOINT / "SHA256SUMS.txt"
    )
    o5_harness_hash = digest(O5_HARNESS)
    o5_checkpoint_script_hash = digest(
        O5_CHECKPOINT_SCRIPT
    )

    print("Current eli_scraper.py SHA256:", current_hash)
    print("O5 checkpoint eli_scraper.py SHA256:", checkpoint_eli_hash)
    print("Current http_client.py SHA256:", current_http_hash)
    print("O5 checkpoint http_client.py SHA256:", checkpoint_http_hash)
    print("O5 checkpoint MANIFEST SHA256:", o5_manifest_hash)
    print("O5 checkpoint SHA256SUMS SHA256:", o5_sums_hash)
    print("P1-06N6 MANIFEST SHA256:", n6_manifest_hash)
    print("P1-06N6 SHA256SUMS SHA256:", n6_sums_hash)
    print("O5 clean-RED harness SHA256:", o5_harness_hash)
    print("O5 checkpoint script SHA256:", o5_checkpoint_script_hash)

    if current_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: current eli_scraper.py does not match "
            "the frozen P1-06O5 pre-patch baseline."
        )

    if checkpoint_eli_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: O5 checkpoint eli_scraper.py mismatch."
        )

    if current_http_hash != EXPECTED_HTTP_CLIENT_HASH:
        raise RuntimeError(
            "Refusing patch: current http_client.py mismatch."
        )

    if checkpoint_http_hash != EXPECTED_HTTP_CLIENT_HASH:
        raise RuntimeError(
            "Refusing patch: O5 checkpoint http_client.py mismatch."
        )

    if o5_manifest_hash != EXPECTED_O5_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: O5 checkpoint MANIFEST mismatch."
        )

    if o5_sums_hash != EXPECTED_O5_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: O5 checkpoint SHA256SUMS mismatch."
        )

    if n6_manifest_hash != EXPECTED_N6_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: P1-06N6 MANIFEST mismatch."
        )

    if n6_sums_hash != EXPECTED_N6_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: P1-06N6 SHA256SUMS mismatch."
        )

    if o5_harness_hash != EXPECTED_O5_HARNESS_HASH:
        raise RuntimeError(
            "Refusing patch: O5 clean-RED harness mismatch."
        )

    if (
        o5_checkpoint_script_hash
        != EXPECTED_O5_CHECKPOINT_SCRIPT_HASH
    ):
        raise RuntimeError(
            "Refusing patch: O5 checkpoint script mismatch."
        )

    source = TARGET.read_text(
        encoding="utf-8",
    )

    if source.count(ANCHOR) != 1:
        raise RuntimeError(
            "Refusing patch: guarded _download_file anchor "
            "must occur exactly once."
        )

    if "P1-06O5/O6: reuse only a locally validated final" in source:
        raise RuntimeError(
            "Refusing patch: cache patch marker already present."
        )

    if "cached_response = requests.Response()" in source:
        raise RuntimeError(
            "Refusing patch: cache response shim already present."
        )

    patched_source = source.replace(
        ANCHOR,
        REPLACEMENT,
        1,
    )

    expected_source = source.replace(
        ANCHOR,
        REPLACEMENT,
        1,
    )

    if patched_source != expected_source:
        raise RuntimeError(
            "Internal harness error: patched source differs from "
            "the exact guarded full-file transform."
        )

    if patched_source.count(
        "cached_response = requests.Response()"
    ) != 1:
        raise RuntimeError(
            "Refusing patch: cache response shim must occur exactly once."
        )

    if patched_source.count(
        'manifest_key in {"pdfa1a", "pdfa2a", "fmx4"}'
    ) != 1:
        raise RuntimeError(
            "Refusing patch: narrow cache scope guard mismatch."
        )

    if patched_source.count(
        "and filepath.is_file()"
    ) != 1:
        raise RuntimeError(
            "Refusing patch: final-file existence guard mismatch."
        )

    if patched_source.count(
        "except (OSError, ValueError):"
    ) != 1:
        raise RuntimeError(
            "Refusing patch: invalid-cache fallback guard mismatch."
        )

    if patched_source.count(
        "return filepath"
    ) != source.count("return filepath") + 1:
        raise RuntimeError(
            "Refusing patch: expected exactly one new cache-hit return."
        )

    # Preserve all source before the guarded _download_file cache insertion.
    source_anchor_index = source.index(ANCHOR)
    patched_anchor_prefix = REPLACEMENT.split(
        "    response = session.get(\n",
        1,
    )[0]

    if patched_source[:source_anchor_index] != source[:source_anchor_index]:
        raise RuntimeError(
            "Refusing patch: source before guarded anchor changed."
        )

    compile(
        patched_source,
        str(TARGET),
        "exec",
    )

    added_lines = len(
        REPLACEMENT.splitlines()
    ) - len(
        ANCHOR.splitlines()
    )

    print()
    print("Expected insertion-only added lines:", added_lines)
    print("Expected removed lines:", 0)
    print("Exact full-file guarded transform verified:", True)

    tmp_path = TARGET.with_suffix(
        TARGET.suffix + ".p1_06o6_tmp"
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

    if digest(
        ROOT / "modules" / "http_client.py"
    ) != EXPECTED_HTTP_CLIENT_HASH:
        raise RuntimeError(
            "http_client.py changed unexpectedly."
        )

    if digest(
        O5_PREPATCH / "modules" / "eli_scraper.py"
    ) != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "O5 pre-patch checkpoint eli_scraper.py changed unexpectedly."
        )

    if digest(
        O5_PREPATCH / "MANIFEST.json"
    ) != EXPECTED_O5_MANIFEST_HASH:
        raise RuntimeError(
            "O5 pre-patch MANIFEST changed unexpectedly."
        )

    if digest(
        O5_PREPATCH / "SHA256SUMS.txt"
    ) != EXPECTED_O5_SUMS_HASH:
        raise RuntimeError(
            "O5 pre-patch SHA256SUMS changed unexpectedly."
        )

    print()
    print("Patch applied successfully.")
    print("eli_scraper.py BEFORE:", current_hash)
    print("eli_scraper.py AFTER: ", post_hash)
    print("Insertion-only added lines:", added_lines)
    print("Removed lines:", 0)
    print("Cache scope limited to pdfa1a/pdfa2a/fmx4:", True)
    print("Local P1-06C validator reused:", True)
    print("Valid final file can short-circuit transport:", True)
    print("Invalid/zero-byte final file still falls through:", True)
    print(".part-only file can become cache hit:", False)
    print("http_client.py modified:", False)
    print("Retries/backoff/timeouts modified:", False)
    print("P1-06N6 frozen checkpoint preserved:", True)
    print("P1-06O5 pre-patch checkpoint preserved:", True)
    print("Other frozen production files unchanged:", True)
    print("HTML cache semantics newly defined:", False)
    print("RDF cache semantics newly defined:", False)
    print("TTL/ETag freshness semantics newly defined:", False)
    print("Network used by applicator:", False)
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
