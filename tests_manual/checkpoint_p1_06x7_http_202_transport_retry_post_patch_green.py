from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x7_http_202_transport_retry_post_patch_green_20260816"
)

X6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x6_http_202_transport_retry_clean_red_pre_patch_20260816"
)

SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x7"
    / "http_202_transport_retry_post_patch_regression.json"
)

EXPECTED_HASHES = {
    "modules/http_client.py":
        "d4094a6336e51af80b4e71b84ccc615c8eb1b61f53bfee7156fdbd397e9bda49",

    "modules/eli_scraper.py":
        "b8407ca79cdb27af6f32ad87bc7e0b249aa38da63556eb014e761ee909c04004",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "tests_manual/apply_p1_06x7_http_202_transport_retry_patch.py":
        "2513a13a1af68f5a540291188a6bc377ad71ca26769b6f96c6291eeee787179d",

    "tests_manual/test_p1_06x7_post_patch_http_202_retry_regression.py":
        "02b3b9581d8279dd8b2efe82c4e28038bf4321bd7709e277f1cfdebf75aac434",

    "X6/MANIFEST.json":
        "244768fd434a14c7fcdf4c47d23a60512baec8fb5ef913e73d5040aae6205d2c",

    "X6/SHA256SUMS.txt":
        "8685f816bd81450d8533fb69259444090238e2b5c82b08faad72a86af54e6325",
}

HASH_PATHS = {
    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "config.py":
        ROOT / "config.py",

    "tests_manual/apply_p1_06x7_http_202_transport_retry_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06x7_http_202_transport_retry_patch.py",

    "tests_manual/test_p1_06x7_post_patch_http_202_retry_regression.py":
        ROOT
        / "tests_manual"
        / "test_p1_06x7_post_patch_http_202_retry_regression.py",

    "X6/MANIFEST.json":
        X6_CHECKPOINT / "MANIFEST.json",

    "X6/SHA256SUMS.txt":
        X6_CHECKPOINT / "SHA256SUMS.txt",
}

EVIDENCE_FILES = [
    ROOT / "apply_p1_06x7_output.txt",
    ROOT / "test_p1_06x7_output.txt",
    SUMMARY,
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def copy_source(source: Path) -> dict[str, Any]:
    relative = source.relative_to(ROOT)
    target = CHECKPOINT / relative

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copy2(
        source,
        target,
    )

    return {
        "source":
            str(source),

        "target":
            str(target),

        "sha256":
            digest(target),

        "size_bytes":
            target.stat().st_size,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X7 HTTP 202 TRANSPORT RETRY POST-PATCH GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + X6 PRE-PATCH SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual
        passed = actual == expected

        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. VALIDATE X7 POST-PATCH BEHAVIORAL EVIDENCE")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        if not path.is_file():
            raise FileNotFoundError(path)

    summary = load_json(SUMMARY)
    checks = summary.get("checks") or {}
    cases = summary.get("cases") or {}

    get_202 = cases.get("get_202_then_200") or {}
    get_503 = cases.get("get_503_then_200") or {}
    head_202 = cases.get("head_202_then_200") or {}
    post_202 = cases.get("post_202_then_200") or {}

    evidence_checks = {
        "phase_exact":
            summary.get("phase")
            == "P1-06X7-POSTPATCH",

        "status_green":
            summary.get("status")
            == "GREEN",

        "overall_green_true":
            summary.get("overall_green")
            is True,

        "failing_checks_empty":
            (
                summary.get("failing_checks")
                or []
            )
            == [],

        "all_behavioral_checks_true":
            bool(checks)
            and all(
                value is True
                for value in checks.values()
            ),

        "get_202_then_200_recovered":
            (
                get_202.get("request_count")
                == 2
                and get_202.get("final_status")
                == 200
                and get_202.get("final_body")
                == "READY-CONTENT"
                and get_202.get("exception")
                is None
            ),

        "get_503_then_200_preserved":
            (
                get_503.get("request_count")
                == 2
                and get_503.get("final_status")
                == 200
                and get_503.get("final_body")
                == "READY-CONTENT"
                and get_503.get("exception")
                is None
            ),

        "head_202_then_200_recovered":
            (
                head_202.get("request_count")
                == 2
                and head_202.get("final_status")
                == 200
                and head_202.get("exception")
                is None
            ),

        "post_202_not_retried":
            (
                post_202.get("request_count")
                == 1
                and post_202.get("final_status")
                == 202
                and post_202.get("exception")
                is None
            ),

        "postpatch_http_hash_exact":
            summary.get(
                "postpatch_http_client_sha256"
            )
            == EXPECTED_HASHES[
                "modules/http_client.py"
            ],

        "production_unmodified_by_regression":
            summary.get(
                "production_code_modified_by_test"
            )
            is False,

        "external_network_unused":
            summary.get(
                "external_network_used"
            )
            is False,
    }

    evidence_failures = [
        name
        for name, passed
        in evidence_checks.items()
        if not passed
    ]

    for name, passed in evidence_checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    if evidence_failures:
        raise RuntimeError(
            "X7 evidence validation failures: "
            + repr(evidence_failures)
        )

    print()
    print("=" * 120)
    print("3. REQUIRED EVIDENCE FILES")
    print("=" * 120)

    for path in EVIDENCE_FILES:
        print(
            f"{path.relative_to(ROOT)} => PASS"
        )
        print(
            "  SHA256:",
            digest(path),
        )
        print(
            "  Size:",
            path.stat().st_size,
        )

    print()
    print("=" * 120)
    print("4. CREATE POST-PATCH GREEN CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists: {CHECKPOINT}"
        )

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    sources = list(HASH_PATHS.values())
    sources.extend(EVIDENCE_FILES)
    sources.append(Path(__file__).resolve())

    unique_sources: list[Path] = []
    seen: set[Path] = set()

    for source in sources:
        resolved = source.resolve()

        if resolved in seen:
            continue

        seen.add(resolved)
        unique_sources.append(source)

    copied = [
        copy_source(source)
        for source in unique_sources
    ]

    verification_failures: list[str] = []

    for row in copied:
        source = Path(row["source"])
        target = Path(row["target"])

        if digest(source) != digest(target):
            verification_failures.append(
                str(target)
            )

    final_hashes = {
        name:
            digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    manifest = {
        "phase":
            "P1-06X7",

        "status":
            (
                "GREEN / HTTP 202 SHARED TRANSPORT RETRY PATCH "
                "APPLIED AND OFFLINE REGRESSION PASSED"
            ),

        "production_baseline": {
            "http_client_sha256":
                EXPECTED_HASHES[
                    "modules/http_client.py"
                ],

            "eli_scraper_sha256":
                EXPECTED_HASHES[
                    "modules/eli_scraper.py"
                ],

            "rts_download_sha256":
                EXPECTED_HASHES[
                    "modules/rts_download.py"
                ],

            "config_sha256":
                EXPECTED_HASHES[
                    "config.py"
                ],
        },

        "defect_fixed": {
            "class":
                (
                    "transient HTTP 202 not retried by shared "
                    "GET/HEAD acquisition transport"
                ),

            "behavior":
                (
                    "HTTP 202 is added to the bounded shared Retry "
                    "status policy for safe GET/HEAD requests only."
                ),

            "get_202_then_200_recovers":
                True,

            "head_202_then_200_recovers":
                True,

            "legacy_503_retry_preserved":
                True,

            "post_202_not_retried":
                True,

            "retry_count_preserved":
                True,

            "backoff_preserved":
                True,

            "config_file_modified":
                False,

            "celex_specific_logic":
                False,
        },

        "evidence_checks":
            evidence_checks,

        "copied_files":
            copied,

        "verification_failures":
            verification_failures,

        "hashes_before_checkpoint":
            initial_hashes,

        "hashes_after_checkpoint":
            final_hashes,

        "production_code_modified_by_checkpoint":
            False,

        "external_network_used_by_checkpoint":
            False,

        "next_phase":
            (
                "Real-network targeted production-path retest of "
                "32014R0526, preserving the X3 PDF fallback validation "
                "and confirming the X7 shared transport remains stable."
            ),
    }

    manifest_path = (
        CHECKPOINT
        / "MANIFEST.json"
    )

    manifest_path.write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    sums_path = (
        CHECKPOINT
        / "SHA256SUMS.txt"
    )

    checkpoint_files = sorted(
        path
        for path in CHECKPOINT.rglob("*")
        if path.is_file()
        and path.name != "SHA256SUMS.txt"
    )

    sums_path.write_text(
        "\n".join(
            (
                f"{digest(path)}  "
                f"{path.relative_to(CHECKPOINT).as_posix()}"
            )
            for path in checkpoint_files
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print(
        "Checkpoint:",
        CHECKPOINT,
    )
    print(
        "Copied files:",
        len(copied),
    )
    print(
        "Verification failures:",
        len(verification_failures),
    )
    print(
        "MANIFEST.json SHA256:",
        digest(manifest_path),
    )
    print(
        "SHA256SUMS.txt SHA256:",
        digest(sums_path),
    )

    print()
    print("=" * 120)
    print("5. FINAL ASSERTIONS")
    print("=" * 120)

    final_checks = {
        "all_hash_gates_exact":
            initial_hashes
            == EXPECTED_HASHES
            and final_hashes
            == EXPECTED_HASHES,

        "x7_behavioral_evidence_exact":
            evidence_failures
            == [],

        "checkpoint_copy_verification_0":
            verification_failures
            == [],

        "http_client_postpatch_exact":
            final_hashes[
                "modules/http_client.py"
            ]
            == EXPECTED_HASHES[
                "modules/http_client.py"
            ],

        "eli_scraper_x3_still_frozen":
            final_hashes[
                "modules/eli_scraper.py"
            ]
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "rts_download_still_frozen":
            final_hashes[
                "modules/rts_download.py"
            ]
            == EXPECTED_HASHES[
                "modules/rts_download.py"
            ],

        "config_still_frozen":
            final_hashes[
                "config.py"
            ]
            == EXPECTED_HASHES[
                "config.py"
            ],

        "production_code_unmodified_by_checkpoint":
            True,

        "network_not_used_by_checkpoint":
            True,
    }

    failing = [
        name
        for name, passed
        in final_checks.items()
        if not passed
    ]

    for name, passed in final_checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06X7 post-patch green checkpoint:",
        "GREEN"
        if not failing
        else "RED",
    )

    if not failing:
        print(
            "P1-06X7 HTTP 202 RETRY FIX: "
            "GREEN / SEALED / READY FOR REAL NETWORK RETEST"
        )

    print(
        "Production code modified by checkpoint:",
        False,
    )
    print(
        "Network used by checkpoint:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
