from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-06F"
CHECKPOINT_NAME = "p1_06f_chronological_selection_clean_red_pre_patch_20260816"
CHECKPOINT_DIR = ROOT / "checkpoints" / CHECKPOINT_NAME

MANIFEST_PATH = CHECKPOINT_DIR / "MANIFEST.json"
SHA256SUMS_PATH = CHECKPOINT_DIR / "SHA256SUMS.txt"

P1_05_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_05d_offline_e2e_final_green_20260816"
)

P1_06C_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06c_content_validation_green_20260816"
)

E_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06e"
    / "eli_selection_order_invariance_clean_red.json"
)

F_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06f"
    / "eli_chronological_reference_date_selection_clean_red.json"
)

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
        "c2cb50e4554e243b8c31c2297a64161b09c8a5aee5b224cf880c4f9128f6498a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06d_eli_resolution_version_selection_anatomy.py":
        "d48d923775e6f34fd4672e42c35879b85ed33b9a05867c69f096ac6651078310",
    "tests_manual/test_p1_06e_eli_version_selection_order_invariance_clean_red.py":
        "499bad2dc9db63a5df1ae5d9a8c00edcc517de6fb9dad69f54b553c314828a00",
    "tests_manual/test_p1_06f_eli_chronological_reference_date_selection_clean_red.py":
        "2e9e6e71a899775f1511a90b73ae8a29515e4d96468bd74c170641ec79da3751",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",

    "P1-06C/MANIFEST.json":
        "18b595a4d8cfe19bf464eea91d3439f25cf2fb1b7812082e0a8ccb19be6d758f",
    "P1-06C/SHA256SUMS.txt":
        "254197ee4d7980c3f8f26f7039c75b3c3701edca3ba3dc27b2efbed599d4a081",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",
    "config.py":
        ROOT / "config.py",
    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",
    "modules/legal_addresses.py":
        ROOT / "modules" / "legal_addresses.py",
    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",
    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06d_eli_resolution_version_selection_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06d_eli_resolution_version_selection_anatomy.py",
    "tests_manual/test_p1_06e_eli_version_selection_order_invariance_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06e_eli_version_selection_order_invariance_clean_red.py",
    "tests_manual/test_p1_06f_eli_chronological_reference_date_selection_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06f_eli_chronological_reference_date_selection_clean_red.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06C/MANIFEST.json":
        P1_06C_CHECKPOINT / "MANIFEST.json",
    "P1-06C/SHA256SUMS.txt":
        P1_06C_CHECKPOINT / "SHA256SUMS.txt",
}

MANDATORY_RELATIVE_PATHS = [
    "main.py",
    "config.py",
    "modules/chunking.py",
    "modules/legal_addresses.py",
    "modules/xml_parser.py",
    "modules/eli_scraper.py",
    "modules/rts_download.py",

    "tests_manual/test_p1_06d_eli_resolution_version_selection_anatomy.py",
    "tests_manual/test_p1_06e_eli_version_selection_order_invariance_clean_red.py",
    "tests_manual/test_p1_06f_eli_chronological_reference_date_selection_clean_red.py",

    "tests_manual/test_p1_06d/eli_resolution_version_selection_anatomy.json",
    "tests_manual/test_p1_06e/eli_selection_order_invariance_clean_red.json",
    "tests_manual/test_p1_06f/eli_chronological_reference_date_selection_clean_red.json",

    "test_p1_06d_output.txt",
    "test_p1_06e_output.txt",
    "test_p1_06f_output.txt",
]

P1_05_SEALS = [
    P1_05_CHECKPOINT / "MANIFEST.json",
    P1_05_CHECKPOINT / "SHA256SUMS.txt",
]

P1_06C_SEALS = [
    P1_06C_CHECKPOINT / "MANIFEST.json",
    P1_06C_CHECKPOINT / "SHA256SUMS.txt",
]

E_EXPECTED_RED = [
    "no_in_force_selection_permutation_invariant",
    "multiple_in_force_selection_permutation_invariant",
]

F_EXPECTED_RED = [
    "multiple_in_force_current_matches_latest_eligible_oracle",
    "none_in_force_current_matches_latest_eligible_oracle",
    "future_version_excluded_at_reference_date",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def validate_hash_gates() -> dict[str, str]:
    actual = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(
                f"Hash-gated file missing: {path}"
            )

        value = digest(path)
        actual[name] = value

        if value != expected:
            raise RuntimeError(
                f"Hash mismatch for {name}\n"
                f"Expected: {expected}\n"
                f"Actual:   {value}"
            )

    return actual


def validate_clean_red(
    summary_path: Path,
    phase: str,
    expected_red: list[str],
) -> dict:
    if not summary_path.is_file():
        raise FileNotFoundError(
            summary_path
        )

    summary = load_json(
        summary_path
    )

    if not isinstance(
        summary,
        dict,
    ):
        raise RuntimeError(
            f"{phase} summary is not a JSON object."
        )

    if summary.get("phase") != phase:
        raise RuntimeError(
            f"Unexpected phase for {phase}: "
            f"{summary.get('phase')!r}"
        )

    if summary.get("clean_red") is not True:
        raise RuntimeError(
            f"{phase} is not a clean RED."
        )

    if summary.get("unexpected_failures") != []:
        raise RuntimeError(
            f"{phase} has unexpected failures: "
            f"{summary.get('unexpected_failures')!r}"
        )

    if (
        summary.get("intended_red_failures")
        != expected_red
    ):
        raise RuntimeError(
            f"{phase} intended RED failures mismatch: "
            f"{summary.get('intended_red_failures')!r}"
        )

    if (
        summary.get("failing_checks")
        != expected_red
    ):
        raise RuntimeError(
            f"{phase} failing checks mismatch: "
            f"{summary.get('failing_checks')!r}"
        )

    if (
        summary.get("production_code_modified")
        is not False
    ):
        raise RuntimeError(
            f"{phase} says production code was modified."
        )

    if (
        summary.get("network_used")
        is not False
    ):
        raise RuntimeError(
            f"{phase} says network was used."
        )

    return summary


def validate_f_oracle(
    summary: dict,
) -> None:
    checks = summary.get(
        "checks",
        {},
    )

    required_pass = [
        "all_initial_hashes_exact",
        "oracle_one_in_force_order_invariant",
        "oracle_multiple_in_force_order_invariant",
        "oracle_none_in_force_order_invariant",
        "oracle_future_version_order_invariant",
        "one_in_force_current_matches_oracle",
        "all_scenarios_exception_free",
        "fake_sessions_only",
        "production_hashes_unchanged",
        "production_code_unmodified",
        "network_not_used",
    ]

    for name in required_pass:
        if checks.get(name) is not True:
            raise RuntimeError(
                f"P1-06F required PASS is not true: {name}"
            )

    for name in F_EXPECTED_RED:
        if checks.get(name) is not False:
            raise RuntimeError(
                f"P1-06F required RED is not false: {name}"
            )

    contract = summary.get(
        "contract",
        {},
    )

    expected_contract = {
        "reference_date":
            "2026-07-11",
        "date_source":
            "last valid YYYY-MM-DD token in resource URL",
        "future_dates":
            "excluded",
        "primary_preference":
            "latest eligible in-force resource",
        "fallback":
            "latest eligible dated resource",
        "tie_break":
            "resource URL lexical order for identical dates only",
    }

    if contract != expected_contract:
        raise RuntimeError(
            "P1-06F oracle contract differs from expected:\n"
            + json.dumps(
                contract,
                ensure_ascii=False,
                indent=2,
            )
        )


def collect_sources() -> list[Path]:
    rows = []

    for relative in MANDATORY_RELATIVE_PATHS:
        path = ROOT / Path(
            relative
        )

        if not path.is_file():
            raise FileNotFoundError(
                f"Mandatory checkpoint source missing: {path}"
            )

        rows.append(
            path
        )

    for path in (
        P1_05_SEALS
        + P1_06C_SEALS
    ):
        if not path.is_file():
            raise FileNotFoundError(
                f"Checkpoint seal missing: {path}"
            )

        rows.append(
            path
        )

    unique = {}

    for path in rows:
        relative = (
            path
            .relative_to(ROOT)
            .as_posix()
        )
        unique[relative] = path

    return [
        unique[key]
        for key in sorted(
            unique
        )
    ]


def copy_sources(
    sources: list[Path],
) -> list[dict]:
    copied = []

    for source in sources:
        relative = source.relative_to(
            ROOT
        )

        destination = (
            CHECKPOINT_DIR
            / relative
        )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        shutil.copy2(
            source,
            destination,
        )

        source_hash = digest(
            source
        )
        destination_hash = digest(
            destination
        )

        if source_hash != destination_hash:
            raise RuntimeError(
                f"Copy verification failed: "
                f"{relative.as_posix()}"
            )

        copied.append(
            {
                "relative_path":
                    relative.as_posix(),
                "sha256":
                    destination_hash,
                "size_bytes":
                    source.stat().st_size,
            }
        )

    return copied


def write_sums(
    copied: list[dict],
) -> None:
    SHA256SUMS_PATH.write_text(
        "".join(
            f"{row['sha256']}  "
            f"{row['relative_path']}\n"
            for row in copied
        ),
        encoding="utf-8",
    )


def verify_copies(
    copied: list[dict],
) -> list[dict]:
    failures = []

    for row in copied:
        path = (
            CHECKPOINT_DIR
            / Path(
                row[
                    "relative_path"
                ]
            )
        )

        if not path.is_file():
            failures.append(
                {
                    "relative_path":
                        row[
                            "relative_path"
                        ],
                    "type":
                        "MISSING",
                }
            )
            continue

        actual = digest(
            path
        )

        if (
            actual
            != row[
                "sha256"
            ]
        ):
            failures.append(
                {
                    "relative_path":
                        row[
                            "relative_path"
                        ],
                    "type":
                        "HASH_MISMATCH",
                    "expected":
                        row[
                            "sha256"
                        ],
                    "actual":
                        actual,
                }
            )

    return failures


def main() -> int:
    print("=" * 120)
    print(
        "P1-06F CHRONOLOGICAL VERSION-SELECTION "
        "CLEAN RED PRE-PATCH CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH GATES")
    print("=" * 120)

    initial_hashes = (
        validate_hash_gates()
    )

    for name, value in initial_hashes.items():
        print(
            name,
            "=> PASS",
        )
        print(
            "  SHA256:",
            value,
        )

    print()
    print("=" * 120)
    print("2. CLEAN RED VALIDATION")
    print("=" * 120)

    e_summary = (
        validate_clean_red(
            E_SUMMARY,
            "P1-06E",
            E_EXPECTED_RED,
        )
    )

    f_summary = (
        validate_clean_red(
            F_SUMMARY,
            "P1-06F",
            F_EXPECTED_RED,
        )
    )

    validate_f_oracle(
        f_summary
    )

    print(
        "P1-06E clean_red:",
        e_summary[
            "clean_red"
        ],
    )
    print(
        "P1-06E intended RED failures:",
        e_summary[
            "intended_red_failures"
        ],
    )
    print(
        "P1-06F clean_red:",
        f_summary[
            "clean_red"
        ],
    )
    print(
        "P1-06F intended RED failures:",
        f_summary[
            "intended_red_failures"
        ],
    )
    print(
        "P1-06F contract:",
        json.dumps(
            f_summary[
                "contract"
            ],
            ensure_ascii=False,
            sort_keys=True,
        ),
    )

    print()
    print("=" * 120)
    print("3. CREATE CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT_DIR.exists():
        shutil.rmtree(
            CHECKPOINT_DIR
        )

    CHECKPOINT_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    sources = (
        collect_sources()
    )

    copied = copy_sources(
        sources
    )

    write_sums(
        copied
    )

    verification_failures = (
        verify_copies(
            copied
        )
    )

    final_hashes = {
        name:
            digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    if (
        final_hashes
        != EXPECTED_HASHES
    ):
        raise RuntimeError(
            "Hash-gated files changed during checkpoint creation."
        )

    if verification_failures:
        raise RuntimeError(
            f"Checkpoint verification failures: "
            f"{verification_failures}"
        )

    manifest = {
        "phase":
            PHASE,
        "status":
            "CLEAN RED / CHRONOLOGICAL SELECTION PRE-PATCH",
        "checkpoint_name":
            CHECKPOINT_NAME,
        "created_at_utc":
            datetime.now(
                timezone.utc
            ).isoformat(),

        "frozen_pre_patch": {
            "eli_scraper_sha256":
                EXPECTED_HASHES[
                    "modules/eli_scraper.py"
                ],
            "p1_06c_manifest_sha256":
                EXPECTED_HASHES[
                    "P1-06C/MANIFEST.json"
                ],
            "p1_06c_sha256sums_sha256":
                EXPECTED_HASHES[
                    "P1-06C/SHA256SUMS.txt"
                ],
        },

        "evidence": {
            "p1_06e": {
                "clean_red":
                    True,
                "intended_product_reds":
                    E_EXPECTED_RED,
                "summary_path":
                    "tests_manual/test_p1_06e/"
                    "eli_selection_order_invariance_clean_red.json",
                "summary_sha256":
                    digest(
                        E_SUMMARY
                    ),
            },
            "p1_06f": {
                "clean_red":
                    True,
                "intended_product_reds":
                    F_EXPECTED_RED,
                "summary_path":
                    "tests_manual/test_p1_06f/"
                    "eli_chronological_reference_date_selection_clean_red.json",
                "summary_sha256":
                    digest(
                        F_SUMMARY
                    ),
            },
        },

        "oracle_contract":
            f_summary[
                "contract"
            ],

        "scope": {
            "patch_target":
                "modules/eli_scraper.py",
            "intended_change":
                (
                    "Make multi-resource version selection deterministic "
                    "and chronological at reference_date using dated "
                    "resource URLs, preferring the latest eligible "
                    "in-force resource and otherwise the latest eligible "
                    "dated resource."
                ),
            "explicitly_not_in_scope": [
                "content-validation contract already frozen in P1-06C",
                "is_in_force_eli missing-meta semantics",
                "ELI type mapping",
                "recursion parameters",
                "RDF acquisition",
                "retry/backoff",
                "cache",
                "rts_download delegation",
            ],
        },

        "hash_gates":
            final_hashes,

        "checkpoint": {
            "copied_files":
                len(copied),
            "verification_failures":
                verification_failures,
            "sha256sums_file":
                "SHA256SUMS.txt",
        },

        "files":
            copied,

        "production_code_modified":
            False,
        "network_used":
            False,
        "overall_checkpoint_green":
            True,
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

    manifest_sha = digest(
        MANIFEST_PATH
    )
    sums_sha = digest(
        SHA256SUMS_PATH
    )

    print(
        "Checkpoint:",
        CHECKPOINT_DIR,
    )
    print(
        "Copied files:",
        len(copied),
    )
    print(
        "Verification failures:",
        len(
            verification_failures
        ),
    )
    print(
        "MANIFEST.json SHA256:",
        manifest_sha,
    )
    print(
        "SHA256SUMS.txt SHA256:",
        sums_sha,
    )

    print()
    print("=" * 120)
    print("4. FINAL ASSERTIONS")
    print("=" * 120)

    checks = {
        "hash_gates_exact":
            final_hashes
            == EXPECTED_HASHES,

        "p1_06e_clean_red_true":
            e_summary.get(
                "clean_red"
            )
            is True,

        "p1_06f_clean_red_true":
            f_summary.get(
                "clean_red"
            )
            is True,

        "p1_06e_intended_reds_exact":
            e_summary.get(
                "intended_red_failures"
            )
            == E_EXPECTED_RED,

        "p1_06f_intended_reds_exact":
            f_summary.get(
                "intended_red_failures"
            )
            == F_EXPECTED_RED,

        "p1_06e_unexpected_failures_0":
            e_summary.get(
                "unexpected_failures"
            )
            == [],

        "p1_06f_unexpected_failures_0":
            f_summary.get(
                "unexpected_failures"
            )
            == [],

        "checkpoint_verification_failures_0":
            not verification_failures,

        "eli_scraper_pre_patch_hash_exact":
            final_hashes[
                "modules/eli_scraper.py"
            ]
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    overall = not failing

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-06F pre-patch checkpoint:",
        "GREEN"
        if overall
        else "RED",
    )
    print(
        "P1-06 CHRONOLOGICAL-SELECTION PATCH GATE:",
        "READY"
        if overall
        else "NOT READY",
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
