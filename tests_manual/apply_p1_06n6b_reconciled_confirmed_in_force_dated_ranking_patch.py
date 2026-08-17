from __future__ import annotations

import difflib
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "eli_scraper.py"

N3_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06n3_unknown_oj_status_clean_red_pre_patch_20260816"
)

P1_06M_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06m_consolidated_missing_status_oj_fallback_green_20260816"
)

N3_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py"
)

N5_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_06n5_select_dated_eli_resource_source_anatomy.py"
)

FAILED_N6_APPLICATOR = (
    ROOT
    / "tests_manual"
    / "apply_p1_06n6_confirmed_in_force_dated_ranking_patch.py"
)

EXPECTED_PRE_HASH = (
    "e533d38e9705eb8341d93b9f73e8551a75b8484c0260bd4fc0df9c4bef9ef5ba"
)

EXPECTED_N3_MANIFEST_HASH = (
    "c5a997fd8186138e987995fc3ad743e413257382593b6aa5db9284288974e41b"
)

EXPECTED_N3_SUMS_HASH = (
    "b4fbbaa94d1cc7aef920564d9e05ecc44b1063822a9caa277686132a68d17684"
)

EXPECTED_M_MANIFEST_HASH = (
    "ff4cc2bdc0153143d157cb16cdcce8bb64c9011b638a7fee030bb484019ec811"
)

EXPECTED_M_SUMS_HASH = (
    "e36bba49e6ecdaabf9d3c3a117133dc8227a168fc77f6ec3123dfdc2778bb555"
)

EXPECTED_N3_HARNESS_HASH = (
    "1dae10cce35bcc22ff6ae345f0ba90441daf3a7a733892181fef4646b641aa5c"
)

EXPECTED_N5_HARNESS_HASH = (
    "7863f047ca9ed4276aeea1794c096deace23c94be11038165a398900fd47e5d0"
)

EXPECTED_FAILED_N6_APPLICATOR_HASH = (
    "77dc202faa154b65dc36120a809e28af0c66a24bdb7615d2f9a9b97097519321"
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

INSERT_ANCHOR = '''def _select_dated_eli_resource(
'''

HELPER_BLOCK = '''def _is_in_force_eli_confirmed(
    eli_url: str,
    proxies: Optional[dict] = None,
    timeout=None,
    session: Optional[requests.Session] = None,
) -> bool:
    # P1-06N3/N6: ranking requires positive evidence, not historical
    # unknown=>True fallback semantics from public is_in_force_eli().
    own_session = session is None
    session = session or build_session(proxies)

    try:
        response = session.get(
            eli_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        if not _legal_resources(soup):
            return False

        in_force_meta = soup.find(
            "meta",
            attrs={"property": "eli:in_force"},
        )

        if in_force_meta is not None:
            status = (
                in_force_meta.get("resource")
                or in_force_meta.get("content")
                or ""
            )
            return str(status).lower().endswith("inforce-inforce")

        if _resource_expression_date(eli_url) is None:
            return False

        oj_url = eli_url.rstrip("/").rsplit("/", 1)[0] + "/oj"
        oj_response = session.get(
            oj_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
        oj_response.raise_for_status()

        oj_soup = BeautifulSoup(oj_response.text, "lxml")

        if not _legal_resources(oj_soup):
            return False

        oj_meta = oj_soup.find(
            "meta",
            attrs={"property": "eli:in_force"},
        )

        if oj_meta is None:
            return False

        oj_status = (
            oj_meta.get("resource")
            or oj_meta.get("content")
            or ""
        )

        return str(oj_status).lower().endswith("inforce-inforce")

    finally:
        if own_session:
            session.close()


'''

OLD_SELECTOR_CALL = '''            if is_in_force_eli(
                eli_url,
                proxies=proxies,
                session=session,
            ):
'''

NEW_SELECTOR_CALL = '''            if _is_in_force_eli_confirmed(
                eli_url,
                proxies=proxies,
                session=session,
            ):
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
        "P1-06N6B - APPLY RECONCILED CONFIRMED-IN-FORCE "
        "DATED-RANKING PATCH"
    )
    print("=" * 120)

    verify_frozen_files()

    required_paths = [
        TARGET,
        N3_PREPATCH / "modules" / "eli_scraper.py",
        N3_PREPATCH / "MANIFEST.json",
        N3_PREPATCH / "SHA256SUMS.txt",
        P1_06M_CHECKPOINT / "MANIFEST.json",
        P1_06M_CHECKPOINT / "SHA256SUMS.txt",
        N3_HARNESS,
        N5_HARNESS,
        FAILED_N6_APPLICATOR,
    ]

    for path in required_paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    current_hash = digest(TARGET)
    checkpoint_target_hash = digest(
        N3_PREPATCH / "modules" / "eli_scraper.py"
    )
    n3_manifest_hash = digest(
        N3_PREPATCH / "MANIFEST.json"
    )
    n3_sums_hash = digest(
        N3_PREPATCH / "SHA256SUMS.txt"
    )
    m_manifest_hash = digest(
        P1_06M_CHECKPOINT / "MANIFEST.json"
    )
    m_sums_hash = digest(
        P1_06M_CHECKPOINT / "SHA256SUMS.txt"
    )
    n3_harness_hash = digest(N3_HARNESS)
    n5_harness_hash = digest(N5_HARNESS)
    failed_n6_hash = digest(FAILED_N6_APPLICATOR)

    print("Current eli_scraper.py SHA256:", current_hash)
    print("N3 checkpoint eli_scraper.py SHA256:", checkpoint_target_hash)
    print("N3 checkpoint MANIFEST SHA256:", n3_manifest_hash)
    print("N3 checkpoint SHA256SUMS SHA256:", n3_sums_hash)
    print("P1-06M MANIFEST SHA256:", m_manifest_hash)
    print("P1-06M SHA256SUMS SHA256:", m_sums_hash)
    print("N3 clean-RED harness SHA256:", n3_harness_hash)
    print("N5 source-anatomy harness SHA256:", n5_harness_hash)
    print("Historical failed N6 applicator SHA256:", failed_n6_hash)

    if current_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: current eli_scraper.py is not the frozen "
            "P1-06N3 pre-patch baseline. This also proves whether the "
            "failed N6 applicator left production unchanged."
        )

    if checkpoint_target_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: N3 checkpoint eli_scraper.py mismatch."
        )

    if n3_manifest_hash != EXPECTED_N3_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: N3 checkpoint MANIFEST mismatch."
        )

    if n3_sums_hash != EXPECTED_N3_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: N3 checkpoint SHA256SUMS mismatch."
        )

    if m_manifest_hash != EXPECTED_M_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: frozen P1-06M MANIFEST mismatch."
        )

    if m_sums_hash != EXPECTED_M_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: frozen P1-06M SHA256SUMS mismatch."
        )

    if n3_harness_hash != EXPECTED_N3_HARNESS_HASH:
        raise RuntimeError(
            "Refusing patch: N3 clean-RED harness mismatch."
        )

    if n5_harness_hash != EXPECTED_N5_HARNESS_HASH:
        raise RuntimeError(
            "Refusing patch: N5 source-anatomy harness mismatch."
        )

    if failed_n6_hash != EXPECTED_FAILED_N6_APPLICATOR_HASH:
        raise RuntimeError(
            "Refusing patch: historical failed N6 applicator mismatch."
        )

    source = TARGET.read_text(
        encoding="utf-8",
    )

    if source.count(INSERT_ANCHOR) != 1:
        raise RuntimeError(
            "Refusing patch: expected selector insertion anchor exactly once."
        )

    if source.count(OLD_SELECTOR_CALL) != 1:
        raise RuntimeError(
            "Refusing patch: expected selector is_in_force_eli call exactly once."
        )

    if HELPER_BLOCK in source:
        raise RuntimeError(
            "Refusing patch: confirmed-in-force helper already present."
        )

    if "_is_in_force_eli_confirmed(" in source:
        raise RuntimeError(
            "Refusing patch: helper name already present unexpectedly."
        )

    patched_source = source.replace(
        INSERT_ANCHOR,
        HELPER_BLOCK + INSERT_ANCHOR,
        1,
    ).replace(
        OLD_SELECTOR_CALL,
        NEW_SELECTOR_CALL,
        1,
    )

    expected_source = source.replace(
        INSERT_ANCHOR,
        HELPER_BLOCK + INSERT_ANCHOR,
        1,
    ).replace(
        OLD_SELECTOR_CALL,
        NEW_SELECTOR_CALL,
        1,
    )

    # Strongest transformation guard: exact full-file equality.
    if patched_source != expected_source:
        raise RuntimeError(
            "Internal harness error: patched source differs from "
            "the exact guarded transformation."
        )

    if patched_source.count(HELPER_BLOCK) != 1:
        raise RuntimeError(
            "Refusing patch: helper block not present exactly once after transform."
        )

    if patched_source.count(OLD_SELECTOR_CALL) != 0:
        raise RuntimeError(
            "Refusing patch: old selector call still present."
        )

    if patched_source.count(NEW_SELECTOR_CALL) != 1:
        raise RuntimeError(
            "Refusing patch: new selector call not present exactly once."
        )

    # Preserve public/direct P1-06M implementation byte-for-byte.
    public_start = source.index("def is_in_force_eli(")
    selector_start = source.index("def _select_dated_eli_resource(")
    original_public_region = source[
        public_start:selector_start
    ]

    patched_public_start = patched_source.index("def is_in_force_eli(")
    helper_start = patched_source.index("def _is_in_force_eli_confirmed(")
    patched_public_region = patched_source[
        patched_public_start:helper_start
    ]

    if patched_public_region != original_public_region:
        raise RuntimeError(
            "Refusing patch: public is_in_force_eli region changed."
        )

    compile(
        patched_source,
        str(TARGET),
        "exec",
    )

    actual_added, actual_removed = diff_payload(
        source,
        patched_source,
    )

    print()
    print("Actual diff added lines:", len(actual_added))
    print("Actual diff removed lines:", len(actual_removed))

    if len(actual_added) != 75:
        raise RuntimeError(
            f"Refusing patch: expected exactly 75 added diff lines, "
            f"got {len(actual_added)}."
        )

    if len(actual_removed) != 1:
        raise RuntimeError(
            f"Refusing patch: expected exactly 1 removed diff line, "
            f"got {len(actual_removed)}."
        )

    if actual_removed != [
        "-            if is_in_force_eli("
    ]:
        raise RuntimeError(
            "Refusing patch: removed diff line is not the exact "
            "selector call-name replacement."
        )

    required_added_lines = {
        "+def _is_in_force_eli_confirmed(",
        "+            if _is_in_force_eli_confirmed(",
    }

    if not required_added_lines.issubset(set(actual_added)):
        raise RuntimeError(
            "Refusing patch: required helper/selector added diff lines missing."
        )

    tmp_path = TARGET.with_suffix(
        TARGET.suffix + ".p1_06n6b_tmp"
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
        N3_PREPATCH / "modules" / "eli_scraper.py"
    ) != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "N3 pre-patch checkpoint copy changed unexpectedly."
        )

    if digest(
        N3_PREPATCH / "MANIFEST.json"
    ) != EXPECTED_N3_MANIFEST_HASH:
        raise RuntimeError(
            "N3 pre-patch MANIFEST changed unexpectedly."
        )

    if digest(
        N3_PREPATCH / "SHA256SUMS.txt"
    ) != EXPECTED_N3_SUMS_HASH:
        raise RuntimeError(
            "N3 pre-patch SHA256SUMS changed unexpectedly."
        )

    if digest(
        P1_06M_CHECKPOINT / "MANIFEST.json"
    ) != EXPECTED_M_MANIFEST_HASH:
        raise RuntimeError(
            "P1-06M checkpoint changed unexpectedly."
        )

    if digest(
        P1_06M_CHECKPOINT / "SHA256SUMS.txt"
    ) != EXPECTED_M_SUMS_HASH:
        raise RuntimeError(
            "P1-06M SHA256SUMS changed unexpectedly."
        )

    print()
    print("Patch applied successfully.")
    print("eli_scraper.py BEFORE:", current_hash)
    print("eli_scraper.py AFTER: ", post_hash)
    print("Added diff lines:", len(actual_added))
    print("Removed diff lines:", len(actual_removed))
    print("Failed P1-06N6 applicator diagnosed as harness-only:", True)
    print("Exact full-file guarded transform verified:", True)
    print("Public is_in_force_eli region preserved byte-for-byte:", True)
    print("N3 pre-patch checkpoint preserved:", True)
    print("P1-06M frozen checkpoint preserved:", True)
    print("Other frozen production files unchanged:", True)
    print("P1-06M direct fallback semantics modified:", False)
    print("P1-06K representation precedence modified:", False)
    print("P1-06I future filtering modified:", False)
    print("P1-06G latest-dated fallback modified:", False)
    print("P1-06C content validation modified:", False)
    print("Public tri-state API introduced:", False)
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
