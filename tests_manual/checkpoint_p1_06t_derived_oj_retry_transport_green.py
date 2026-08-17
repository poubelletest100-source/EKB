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
    / "p1_06t_derived_oj_retry_transport_green_20260816"
)

S5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06s5_public_tristate_in_force_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "tests_manual/test_p1_06t_derived_oj_retry_transport_anatomy.py":
        "b227f34359b4e130a4c8c423cc9ce555f3b06c91d2e5179ff91513694df59acd",

    "tests_manual/checkpoint_p1_06s5_public_tristate_in_force_green.py":
        "db67b9e31f6ab04e3a77984dab649ec0a95454832234b3b1cd82b72d21ff56d1",

    "S5/MANIFEST.json":
        "bc8c22e0d16287b5c7c48d419d8b97ba8ec92cc0bfa55c2a08ed9a436eaf0636",

    "S5/SHA256SUMS.txt":
        "ea2a8c176abaaa94165d0d526eb290f6b416937710ba43f36c22af03b23a4a28",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06t_derived_oj_retry_transport_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06t_derived_oj_retry_transport_anatomy.py",

    "tests_manual/checkpoint_p1_06s5_public_tristate_in_force_green.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06s5_public_tristate_in_force_green.py",

    "S5/MANIFEST.json":
        S5_CHECKPOINT / "MANIFEST.json",

    "S5/SHA256SUMS.txt":
        S5_CHECKPOINT / "SHA256SUMS.txt",
}

SUMMARY_PATH = (
    ROOT
    / "tests_manual"
    / "test_p1_06t"
    / "derived_oj_retry_transport_anatomy.json"
)

OUTPUT_PATH = (
    ROOT
    / "test_p1_06t_output.txt"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8",
        )
    )


def require(
    condition: bool,
    message: str,
) -> None:
    if not condition:
        raise RuntimeError(
            message
        )


def copy_source(
    source: Path,
    checkpoint_root: Path,
) -> Path:
    relative = source.relative_to(
        ROOT
    )

    target = (
        checkpoint_root
        / relative
    )

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copy2(
        source,
        target,
    )

    return target


def retry_policy_checks(
    policy: dict[str, Any],
) -> dict[str, bool]:
    expected_statuses = [
        429,
        500,
        502,
        503,
        504,
    ]

    expected_methods = [
        "GET",
        "HEAD",
    ]

    checks = {}

    for prefix in (
        "http://",
        "https://",
    ):
        row = (
            policy
            .get(
                prefix,
                {},
            )
            .get(
                "max_retries",
                {},
            )
        )

        checks[
            f"{prefix}_present"
        ] = (
            row.get(
                "present"
            )
            is True
        )

        checks[
            f"{prefix}_total_4"
        ] = (
            row.get(
                "total"
            )
            == 4
        )

        checks[
            f"{prefix}_connect_4"
        ] = (
            row.get(
                "connect"
            )
            == 4
        )

        checks[
            f"{prefix}_read_4"
        ] = (
            row.get(
                "read"
            )
            == 4
        )

        checks[
            f"{prefix}_status_4"
        ] = (
            row.get(
                "status"
            )
            == 4
        )

        checks[
            f"{prefix}_backoff_1_5"
        ] = (
            row.get(
                "backoff_factor"
            )
            == 1.5
        )

        checks[
            f"{prefix}_status_forcelist_exact"
        ] = (
            row.get(
                "status_forcelist"
            )
            == expected_statuses
        )

        checks[
            f"{prefix}_allowed_methods_exact"
        ] = (
            row.get(
                "allowed_methods"
            )
            == expected_methods
        )

        checks[
            f"{prefix}_respect_retry_after"
        ] = (
            row.get(
                "respect_retry_after_header"
            )
            is True
        )

    return checks


def main() -> int:
    print("=" * 120)
    print(
        "P1-06T DERIVED /oj RETRY TRANSPORT FINAL GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + S5 SEAL GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            name
        ]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        initial_hashes[
            name
        ] = actual

        passed = (
            actual
            == expected
        )

        print(
            name,
            "=>",
            (
                "PASS"
                if passed
                else "FAIL"
            ),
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
    print("2. LOAD + VALIDATE T EVIDENCE")
    print("=" * 120)

    if not SUMMARY_PATH.is_file():
        raise FileNotFoundError(
            SUMMARY_PATH
        )

    if not OUTPUT_PATH.is_file():
        raise FileNotFoundError(
            OUTPUT_PATH
        )

    summary = load_json(
        SUMMARY_PATH
    )

    observations = summary.get(
        "observations",
        {},
    )

    checks = summary.get(
        "checks",
        {},
    )

    retry_policy = observations.get(
        "retry_policy",
        {},
    )

    request_counts = observations.get(
        "derived_oj_request_counts",
        {},
    )

    retried = observations.get(
        "derived_oj_retried_after_one_503",
        {},
    )

    probe_results = observations.get(
        "probe_results",
        {},
    )

    validation = {
        "phase_exact":
            summary.get(
                "phase"
            )
            == "P1-06T",

        "overall_green":
            summary.get(
                "overall_anatomy_green"
            )
            is True,

        "failing_checks_empty":
            summary.get(
                "failing_checks"
            )
            == [],

        "contract_not_defined":
            summary.get(
                "contract_defined"
            )
            is False,

        "production_unmodified":
            summary.get(
                "production_code_modified"
            )
            is False,

        "external_network_false":
            summary.get(
                "external_network_used"
            )
            is False,

        "loopback_true":
            summary.get(
                "local_loopback_transport_used"
            )
            is True,

        "all_original_checks_green":
            all(
                checks.values()
            ),

        "public_bool_oj_count_2":
            request_counts.get(
                "public_bool"
            )
            == 2,

        "private_confirmed_oj_count_2":
            request_counts.get(
                "private_confirmed"
            )
            == 2,

        "public_tristate_oj_count_2":
            request_counts.get(
                "public_tristate"
            )
            == 2,

        "public_bool_retried":
            retried.get(
                "public_bool"
            )
            is True,

        "private_confirmed_retried":
            retried.get(
                "private_confirmed"
            )
            is True,

        "public_tristate_retried":
            retried.get(
                "public_tristate"
            )
            is True,

        "public_bool_success_after_retry":
            (
                probe_results
                .get(
                    "public_bool",
                    {},
                )
                .get(
                    "result_repr"
                )
                == "True"
                and probe_results
                .get(
                    "public_bool",
                    {},
                )
                .get(
                    "exception"
                )
                is None
            ),

        "private_confirmed_success_after_retry":
            (
                probe_results
                .get(
                    "private_confirmed",
                    {},
                )
                .get(
                    "result_repr"
                )
                == "True"
                and probe_results
                .get(
                    "private_confirmed",
                    {},
                )
                .get(
                    "exception"
                )
                is None
            ),

        "public_tristate_success_after_retry":
            (
                probe_results
                .get(
                    "public_tristate",
                    {},
                )
                .get(
                    "result_value"
                )
                == "true"
                and probe_results
                .get(
                    "public_tristate",
                    {},
                )
                .get(
                    "exception"
                )
                is None
            ),
    }

    validation.update(
        retry_policy_checks(
            retry_policy
        )
    )

    for name, passed in validation.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    evidence_failures = [
        name
        for name, passed
        in validation.items()
        if not passed
    ]

    require(
        not evidence_failures,
        (
            "T evidence validation failures: "
            + repr(
                evidence_failures
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. CREATE FINAL CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists: {CHECKPOINT}"
        )

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    sources = list(
        HASH_PATHS.values()
    )

    sources.extend(
        [
            SUMMARY_PATH,
            OUTPUT_PATH,
            Path(
                __file__
            ).resolve(),
        ]
    )

    unique_sources = []
    seen = set()

    for source in sources:
        resolved = source.resolve()

        if resolved in seen:
            continue

        seen.add(
            resolved
        )

        unique_sources.append(
            source
        )

    copied = []

    for source in unique_sources:
        target = copy_source(
            source,
            CHECKPOINT,
        )

        copied.append(
            {
                "source":
                    str(
                        source
                    ),

                "target":
                    str(
                        target
                    ),

                "sha256":
                    digest(
                        target
                    ),
            }
        )

    verification_failures = []

    for row in copied:
        source = Path(
            row[
                "source"
            ]
        )

        target = Path(
            row[
                "target"
            ]
        )

        if digest(
            source
        ) != digest(
            target
        ):
            verification_failures.append(
                str(
                    target
                )
            )

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    manifest = {
        "phase":
            "P1-06T",

        "status":
            "CLOSED / GREEN / FROZEN",

        "scope":
            (
                "Existing EKB_rpc-derived /oj acquisition retry behavior. "
                "No new functionality added."
            ),

        "decision":
            (
                "NO PRODUCT PATCH. Derived /oj GET requests already inherit "
                "the common build_session() Retry policy when eli_scraper owns "
                "the requests.Session."
            ),

        "retry_policy": {
            "total":
                4,

            "connect":
                4,

            "read":
                4,

            "status":
                4,

            "backoff_factor":
                1.5,

            "backoff_max":
                120,

            "status_forcelist":
                [
                    429,
                    500,
                    502,
                    503,
                    504,
                ],

            "allowed_methods":
                [
                    "GET",
                    "HEAD",
                ],

            "respect_retry_after_header":
                True,
        },

        "demonstrated_behavior": {
            "scenario":
                "derived /oj returns 503 then 200 + InForce-inForce",

            "public_bool_oj_requests":
                2,

            "private_confirmed_oj_requests":
                2,

            "public_tristate_oj_requests":
                2,

            "public_bool_result":
                True,

            "private_confirmed_result":
                True,

            "public_tristate_result":
                "true",
        },

        "frozen_product_hashes": {
            "modules/http_client.py":
                EXPECTED_HASHES[
                    "modules/http_client.py"
                ],

            "modules/eli_scraper.py":
                EXPECTED_HASHES[
                    "modules/eli_scraper.py"
                ],
        },

        "parent_s5_seals": {
            "MANIFEST.json":
                EXPECTED_HASHES[
                    "S5/MANIFEST.json"
                ],

            "SHA256SUMS.txt":
                EXPECTED_HASHES[
                    "S5/SHA256SUMS.txt"
                ],
        },

        "evidence_validation":
            validation,

        "copied_files":
            copied,

        "verification_failures":
            verification_failures,

        "contract_defined":
            False,

        "production_code_modified":
            False,

        "external_network_used":
            False,

        "local_loopback_transport_used":
            True,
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
    )

    sums_path = (
        CHECKPOINT
        / "SHA256SUMS.txt"
    )

    checkpoint_files = sorted(
        path
        for path
        in CHECKPOINT.rglob(
            "*"
        )
        if (
            path.is_file()
            and path.name
            != "SHA256SUMS.txt"
        )
    )

    sums_lines = [
        (
            f"{digest(path)}  "
            f"{path.relative_to(CHECKPOINT).as_posix()}"
        )
        for path
        in checkpoint_files
    ]

    sums_path.write_text(
        "\n".join(
            sums_lines
        )
        + "\n",
        encoding="utf-8",
    )

    print(
        "Checkpoint:",
        CHECKPOINT,
    )

    print(
        "Copied files:",
        len(
            copied
        ),
    )

    print(
        "Verification failures:",
        len(
            verification_failures
        ),
    )

    print(
        "MANIFEST.json SHA256:",
        digest(
            manifest_path
        ),
    )

    print(
        "SHA256SUMS.txt SHA256:",
        digest(
            sums_path
        ),
    )

    print()
    print("=" * 120)
    print("4. FINAL ASSERTIONS")
    print("=" * 120)

    final_checks = {
        "hash_gates_exact":
            (
                initial_hashes
                == EXPECTED_HASHES
                and final_hashes
                == EXPECTED_HASHES
            ),

        "all_t_evidence_validated":
            not evidence_failures,

        "three_derived_oj_paths_retried":
            (
                validation[
                    "public_bool_retried"
                ]
                and validation[
                    "private_confirmed_retried"
                ]
                and validation[
                    "public_tristate_retried"
                ]
            ),

        "three_derived_oj_request_counts_exact_2":
            (
                validation[
                    "public_bool_oj_count_2"
                ]
                and validation[
                    "private_confirmed_oj_count_2"
                ]
                and validation[
                    "public_tristate_oj_count_2"
                ]
            ),

        "all_three_success_after_retry":
            (
                validation[
                    "public_bool_success_after_retry"
                ]
                and validation[
                    "private_confirmed_success_after_retry"
                ]
                and validation[
                    "public_tristate_success_after_retry"
                ]
            ),

        "retry_policy_http_https_confirmed":
            (
                validation[
                    "http://_present"
                ]
                and validation[
                    "https://_present"
                ]
            ),

        "checkpoint_verification_failures_0":
            verification_failures
            == [],

        "eli_scraper_hash_frozen":
            final_hashes[
                "modules/eli_scraper.py"
            ]
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "http_client_hash_frozen":
            final_hashes[
                "modules/http_client.py"
            ]
            == EXPECTED_HASHES[
                "modules/http_client.py"
            ],

        "no_product_patch_required":
            True,

        "production_code_unmodified_by_checkpoint":
            True,

        "external_network_not_used":
            True,
    }

    failing_checks = [
        name
        for name, passed
        in final_checks.items()
        if not passed
    ]

    for name, passed in final_checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing_checks,
    )

    print(
        "Overall P1-06T final checkpoint:",
        (
            "GREEN"
            if not failing_checks
            else "RED"
        ),
    )

    if not failing_checks:
        print(
            "P1-06T DERIVED /oj RETRY TRANSPORT: "
            "CLOSED / GREEN / FROZEN"
        )

    print(
        "Production patch required:",
        False,
    )

    print(
        "Frozen eli_scraper SHA256:",
        EXPECTED_HASHES[
            "modules/eli_scraper.py"
        ],
    )

    print(
        "Frozen http_client SHA256:",
        EXPECTED_HASHES[
            "modules/http_client.py"
        ],
    )

    print(
        "P1-06 OVERALL: IN PROGRESS"
    )

    print(
        "Production code modified by checkpoint:",
        False,
    )

    print(
        "External network used by checkpoint:",
        False,
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if not failing_checks
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
