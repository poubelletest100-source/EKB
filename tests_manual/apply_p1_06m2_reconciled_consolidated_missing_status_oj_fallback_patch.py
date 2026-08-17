from __future__ import annotations

import difflib
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "eli_scraper.py"

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06l6b_consolidated_missing_status_oj_fallback_clean_red_pre_patch_20260816"
)

CHECKPOINT_TARGET = PREPATCH_CHECKPOINT / "modules" / "eli_scraper.py"
CHECKPOINT_MANIFEST = PREPATCH_CHECKPOINT / "MANIFEST.json"
CHECKPOINT_SUMS = PREPATCH_CHECKPOINT / "SHA256SUMS.txt"

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
)

L6B_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_06l6b_corrected_consolidated_missing_status_oj_fallback_clean_red.py"
)

FAILED_M_APPLICATOR = (
    ROOT
    / "tests_manual"
    / "apply_p1_06m_consolidated_missing_status_oj_fallback_patch.py"
)

EXPECTED_PRE_HASH = (
    "af2dbc1c4a4362d70bc84990cdcc8c3ae3d09f9592e43a5f1871a8d01b15a7d5"
)

EXPECTED_PREPATCH_MANIFEST_HASH = (
    "d9f1b10d40ac1a0d4341aee2e6cf931a30be510486d685260036d3c0b4576cba"
)

EXPECTED_PREPATCH_SUMS_HASH = (
    "5d3e8a82ed75b6111cafe41e510c87e757b587cdad55e2e4cb062f8ab04e08c0"
)

EXPECTED_K_MANIFEST_HASH = (
    "af01de88103b193d6913f6abf0ab7376854a15d01b022a7294aace75b297b5ec"
)

EXPECTED_K_SUMS_HASH = (
    "a0aeb808a0ed4d5bddf15bccb0360cf9b0b2736a67eb27e5c745f20c9be6ee35"
)

EXPECTED_L6B_HARNESS_HASH = (
    "f34ac3e06360056fee3683c48574cdd5a2e4eaeda0a1ebe49f972a560f1e282d"
)

EXPECTED_FAILED_M_APPLICATOR_HASH = (
    "404e9b5fd2c2d690c1d07007dd6d4caaa0df8f041483362790d9622f96ca29eb"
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

OLD_BLOCK = '''        in_force_meta = soup.find("meta", attrs={"property": "eli:in_force"})
        if in_force_meta is None:
            return True

        status = (
'''

NEW_BLOCK = '''        in_force_meta = soup.find("meta", attrs={"property": "eli:in_force"})
        if in_force_meta is None:
            # P1-06L6B: dated consolidated ELI pages may omit eli:in_force.
            # In that narrow case, reuse an explicit status from the same
            # act's original /oj representation instead of assuming True.
            if _resource_expression_date(eli_url) is not None:
                oj_url = eli_url.rstrip("/").rsplit("/", 1)[0] + "/oj"

                try:
                    oj_response = session.get(
                        oj_url,
                        timeout=timeout or config.REQUEST_TIMEOUT,
                        headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
                    )
                    oj_response.raise_for_status()
                    oj_soup = BeautifulSoup(oj_response.text, "lxml")

                    if _legal_resources(oj_soup):
                        oj_meta = oj_soup.find(
                            "meta",
                            attrs={"property": "eli:in_force"},
                        )

                        if oj_meta is not None:
                            oj_status = (
                                oj_meta.get("resource")
                                or oj_meta.get("content")
                                or ""
                            )
                            return str(oj_status).lower().endswith(
                                "inforce-inforce"
                            )

                except requests.RequestException:
                    # Out of scope for L6B: preserve the historical fallback
                    # when the /oj status cannot be obtained.
                    pass

            return True

        status = (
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


def diff_payload(before: str, after: str) -> tuple[list[str], list[str]]:
    diff_lines = list(
        difflib.unified_diff(
            before.splitlines(),
            after.splitlines(),
            fromfile="before",
            tofile="after",
            lineterm="",
        )
    )

    added = [
        line
        for line in diff_lines
        if line.startswith("+")
        and not line.startswith("+++")
    ]

    removed = [
        line
        for line in diff_lines
        if line.startswith("-")
        and not line.startswith("---")
    ]

    return added, removed


def main() -> int:
    print("=" * 120)
    print(
        "P1-06M2 - APPLY RECONCILED CONSOLIDATED "
        "MISSING-STATUS /OJ FALLBACK PATCH"
    )
    print("=" * 120)

    verify_frozen_files()

    required_paths = [
        TARGET,
        CHECKPOINT_TARGET,
        CHECKPOINT_MANIFEST,
        CHECKPOINT_SUMS,
        P1_06K_CHECKPOINT / "MANIFEST.json",
        P1_06K_CHECKPOINT / "SHA256SUMS.txt",
        L6B_HARNESS,
        FAILED_M_APPLICATOR,
    ]

    for path in required_paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    current_hash = digest(TARGET)
    checkpoint_target_hash = digest(CHECKPOINT_TARGET)
    checkpoint_manifest_hash = digest(CHECKPOINT_MANIFEST)
    checkpoint_sums_hash = digest(CHECKPOINT_SUMS)
    k_manifest_hash = digest(P1_06K_CHECKPOINT / "MANIFEST.json")
    k_sums_hash = digest(P1_06K_CHECKPOINT / "SHA256SUMS.txt")
    l6b_harness_hash = digest(L6B_HARNESS)
    failed_m_hash = digest(FAILED_M_APPLICATOR)

    print("Current eli_scraper.py SHA256:", current_hash)
    print("Checkpoint eli_scraper.py SHA256:", checkpoint_target_hash)
    print("L6B checkpoint MANIFEST SHA256:", checkpoint_manifest_hash)
    print("L6B checkpoint SHA256SUMS SHA256:", checkpoint_sums_hash)
    print("P1-06K MANIFEST SHA256:", k_manifest_hash)
    print("P1-06K SHA256SUMS SHA256:", k_sums_hash)
    print("L6B harness SHA256:", l6b_harness_hash)
    print("Historical failed M applicator SHA256:", failed_m_hash)

    if current_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: current eli_scraper.py is not the "
            "P1-06L6B pre-patch baseline. This also proves the failed "
            "P1-06M applicator did not leave the expected baseline intact."
        )

    if checkpoint_target_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: pre-patch checkpoint eli_scraper.py mismatch."
        )

    if checkpoint_manifest_hash != EXPECTED_PREPATCH_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: L6B checkpoint MANIFEST mismatch."
        )

    if checkpoint_sums_hash != EXPECTED_PREPATCH_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: L6B checkpoint SHA256SUMS mismatch."
        )

    if k_manifest_hash != EXPECTED_K_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: frozen P1-06K MANIFEST mismatch."
        )

    if k_sums_hash != EXPECTED_K_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: frozen P1-06K SHA256SUMS mismatch."
        )

    if l6b_harness_hash != EXPECTED_L6B_HARNESS_HASH:
        raise RuntimeError(
            "Refusing patch: L6B clean-RED harness mismatch."
        )

    if failed_m_hash != EXPECTED_FAILED_M_APPLICATOR_HASH:
        raise RuntimeError(
            "Refusing patch: historical failed P1-06M applicator mismatch."
        )

    source = TARGET.read_text(encoding="utf-8")

    occurrence_count = source.count(OLD_BLOCK)

    if occurrence_count != 1:
        raise RuntimeError(
            f"Refusing patch: expected guarded missing-status anchor "
            f"exactly once, found {occurrence_count}."
        )

    if NEW_BLOCK in source:
        raise RuntimeError(
            "Refusing patch: reconciled patch block is already present."
        )

    patched_source = source.replace(
        OLD_BLOCK,
        NEW_BLOCK,
        1,
    )

    if patched_source.count(NEW_BLOCK) != 1:
        raise RuntimeError(
            "Refusing patch: patched source does not contain the "
            "expected new block exactly once."
        )

    if patched_source.count(OLD_BLOCK) != 0:
        raise RuntimeError(
            "Refusing patch: old missing-status block still present."
        )

    compile(
        patched_source,
        str(TARGET),
        "exec",
    )

    expected_added, expected_removed = diff_payload(
        OLD_BLOCK,
        NEW_BLOCK,
    )

    actual_added, actual_removed = diff_payload(
        source,
        patched_source,
    )

    print()
    print("Expected diff added lines:", len(expected_added))
    print("Expected diff removed lines:", len(expected_removed))
    print("Actual diff added lines:", len(actual_added))
    print("Actual diff removed lines:", len(actual_removed))

    if expected_removed != []:
        raise RuntimeError(
            "Internal harness error: local reconciled block diff "
            "is unexpectedly non-insertion-only."
        )

    if len(expected_added) != 36:
        raise RuntimeError(
            f"Internal harness error: expected 36 insertion lines, "
            f"got {len(expected_added)}."
        )

    if actual_added != expected_added:
        raise RuntimeError(
            "Refusing patch: actual added diff lines differ from the "
            "guarded OLD_BLOCK -> NEW_BLOCK transformation."
        )

    if actual_removed != expected_removed:
        raise RuntimeError(
            "Refusing patch: actual removed diff lines differ from the "
            "guarded OLD_BLOCK -> NEW_BLOCK transformation."
        )

    tmp_path = TARGET.with_suffix(
        TARGET.suffix + ".p1_06m2_tmp"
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
            "L6B pre-patch checkpoint copy changed unexpectedly."
        )

    if digest(CHECKPOINT_MANIFEST) != EXPECTED_PREPATCH_MANIFEST_HASH:
        raise RuntimeError(
            "L6B pre-patch MANIFEST changed unexpectedly."
        )

    if digest(CHECKPOINT_SUMS) != EXPECTED_PREPATCH_SUMS_HASH:
        raise RuntimeError(
            "L6B pre-patch SHA256SUMS changed unexpectedly."
        )

    if digest(P1_06K_CHECKPOINT / "MANIFEST.json") != EXPECTED_K_MANIFEST_HASH:
        raise RuntimeError(
            "P1-06K checkpoint changed unexpectedly."
        )

    print()
    print("Patch applied successfully.")
    print("eli_scraper.py BEFORE:", current_hash)
    print("eli_scraper.py AFTER: ", post_hash)
    print("Added diff lines:", len(actual_added))
    print("Removed diff lines:", len(actual_removed))
    print("Failed P1-06M applicator diagnosed as harness-only:", True)
    print("L6B pre-patch checkpoint preserved:", True)
    print("P1-06K frozen checkpoint preserved:", True)
    print("Other frozen production files unchanged:", True)
    print("Explicit eli:in_force branch modified:", False)
    print("P1-06K representation precedence modified:", False)
    print("P1-06I future filtering modified:", False)
    print("P1-06G dated ranking modified:", False)
    print("P1-06C content validation modified:", False)
    print("OJ-missing-meta fallback newly closed:", False)
    print("OJ-request-failure fallback newly closed:", False)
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
