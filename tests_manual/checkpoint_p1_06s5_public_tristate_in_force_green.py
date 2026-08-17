from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06s5_public_tristate_in_force_green_20260816"
)

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06s4_public_tristate_in_force_clean_red_pre_patch_20260816"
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

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/legal_references.py":
        "8b0aaaf1a3618c61331f33266bcca90d6dd2954a8a36cc0c1fdb02af9d9a53a8",

    "tests_manual/test_p1_06s_in_force_public_private_tristate_source_anatomy.py":
        "82610a46c0059b2cf9278ee0263db3665e48141036764e97feaf7e1e4c23a5b7",

    "tests_manual/test_p1_06s2_real_in_force_metadata_public_private_anatomy.py":
        "b7c45260dcfbdd28776cd46f40efb9a012c74b283ae14954ed5dd77f774951c3",

    "tests_manual/test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py":
        "d285ba8a13bec757c0f44773fbc7d12016aeaed744e9530316d53be038dda675",

    "tests_manual/test_p1_06s4_public_tristate_in_force_status_clean_red.py":
        "0315f173c1cc4f22c4d960ce8afe897dbea9027b5d09fc977d3416b79a912de5",

    "tests_manual/checkpoint_p1_06s4_public_tristate_in_force_clean_red_pre_patch.py":
        "05958d3829e9bbb04269e6bbb1b5cbfcd46409916b3d4679af6aafc946060011",

    "tests_manual/apply_p1_06s5_public_tristate_in_force_status_patch.py":
        "e51710c6b93446bd0692980789a9ae585942c3cd81fb02881c88b7f87402db24",

    "tests_manual/apply_p1_06s5_v2_public_tristate_in_force_status_patch.py":
        "4c52a479cb469608e9209accf5c7a30202567ae23311cd548197150356ac5cbd",

    "tests_manual/test_p1_06s5_public_tristate_in_force_status_post_patch_regression.py":
        "fa6d75c836042b765db567199f5e98403de4a01b74b72fb1c43601cd5294fc89",

    "S4/MANIFEST.json":
        "5f1d8effcf80f6043295313b30dab0495d4873b5b1deda1fb730c2a89f2b1574",

    "S4/SHA256SUMS.txt":
        "c8ecf2182660cc76c3d93a170e7a26be0bc16bb07db2d4ea3d2893b217dcd972",

    "S4/prepatch/modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",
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

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "modules/legal_references.py":
        ROOT / "modules" / "legal_references.py",

    "tests_manual/test_p1_06s_in_force_public_private_tristate_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s_in_force_public_private_tristate_source_anatomy.py",

    "tests_manual/test_p1_06s2_real_in_force_metadata_public_private_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s2_real_in_force_metadata_public_private_anatomy.py",

    "tests_manual/test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py",

    "tests_manual/test_p1_06s4_public_tristate_in_force_status_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s4_public_tristate_in_force_status_clean_red.py",

    "tests_manual/checkpoint_p1_06s4_public_tristate_in_force_clean_red_pre_patch.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06s4_public_tristate_in_force_clean_red_pre_patch.py",

    "tests_manual/apply_p1_06s5_public_tristate_in_force_status_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06s5_public_tristate_in_force_status_patch.py",

    "tests_manual/apply_p1_06s5_v2_public_tristate_in_force_status_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06s5_v2_public_tristate_in_force_status_patch.py",

    "tests_manual/test_p1_06s5_public_tristate_in_force_status_post_patch_regression.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s5_public_tristate_in_force_status_post_patch_regression.py",

    "S4/MANIFEST.json":
        PREPATCH_CHECKPOINT / "MANIFEST.json",

    "S4/SHA256SUMS.txt":
        PREPATCH_CHECKPOINT / "SHA256SUMS.txt",

    "S4/prepatch/modules/eli_scraper.py":
        PREPATCH_CHECKPOINT / "modules" / "eli_scraper.py",
}


SUMMARY_PATHS = {
    "S":
        ROOT
        / "tests_manual"
        / "test_p1_06s"
        / "in_force_public_private_tristate_source_anatomy.json",

    "S2":
        ROOT
        / "tests_manual"
        / "test_p1_06s2"
        / "real_in_force_metadata_public_private_anatomy.json",

    "S3":
        ROOT
        / "tests_manual"
        / "test_p1_06s3"
        / "controlled_unknown_public_private_in_force_anatomy.json",

    "S4":
        ROOT
        / "tests_manual"
        / "test_p1_06s4"
        / "public_tristate_in_force_status_clean_red.json",

    "S5":
        ROOT
        / "tests_manual"
        / "test_p1_06s5"
        / "public_tristate_in_force_status_post_patch_regression.json",
}


OUTPUT_PATHS = [
    ROOT / "test_p1_06s_output.txt",
    ROOT / "test_p1_06s2_output.txt",
    ROOT / "test_p1_06s3_output.txt",
    ROOT / "test_p1_06s4_output.txt",
    ROOT / "checkpoint_p1_06s4_pre_patch_output.txt",
    ROOT / "apply_p1_06s5_output.txt",
    ROOT / "apply_p1_06s5_v2_output.txt",
    ROOT / "test_p1_06s5_output.txt",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8",
        )
    )


def function_ast(
    source: str,
    name: str,
) -> str:
    tree = ast.parse(
        source
    )

    matches = [
        node
        for node in tree.body
        if isinstance(
            node,
            ast.FunctionDef,
        )
        and node.name
        == name
    ]

    if len(
        matches
    ) != 1:
        raise RuntimeError(
            f"Expected one function {name!r}, found {len(matches)}"
        )

    return ast.dump(
        matches[0],
        include_attributes=False,
    )


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(
            message
        )


def validate_s4(summary: dict[str, Any]) -> dict[str, bool]:
    intended = [
        "tri_state_enum_contract_present",
        "tri_state_public_resolver_present",
    ]

    return {
        "phase":
            summary.get("phase")
            == "P1-06S4",

        "contract_defined":
            summary.get("contract_defined")
            is True,

        "clean_red":
            summary.get("clean_red")
            is True,

        "intended_failures_exact":
            summary.get("intended_failures")
            == intended,

        "failing_checks_exact":
            summary.get("failing_checks")
            == intended,

        "unexpected_failures_empty":
            summary.get("unexpected_failures")
            == [],

        "production_unmodified":
            summary.get("production_code_modified")
            is False,

        "network_false":
            summary.get("network_used")
            is False,
    }


def validate_s5(summary: dict[str, Any]) -> dict[str, bool]:
    checks = summary.get(
        "checks",
        {},
    )

    return {
        "phase":
            summary.get("phase")
            == "P1-06S5",

        "overall_green":
            summary.get("overall_post_patch_green")
            is True,

        "failing_checks_empty":
            summary.get("failing_checks")
            == [],

        "contract_defined":
            summary.get("contract_defined")
            is True,

        "post_patch_hash_exact":
            summary.get("post_patch_hash")
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "prepatch_hash_exact":
            summary.get("prepatch_hash")
            == EXPECTED_HASHES[
                "S4/prepatch/modules/eli_scraper.py"
            ],

        "historical_public_ast":
            checks.get(
                "historical_public_ast_unchanged"
            )
            is True,

        "historical_private_ast":
            checks.get(
                "historical_private_ast_unchanged"
            )
            is True,

        "enum_contract":
            checks.get(
                "enum_contract_exact"
            )
            is True,

        "resolver_contract":
            checks.get(
                "resolver_signature_contract"
            )
            is True,

        "tri_state_cases":
            checks.get(
                "all_tri_state_cases_match"
            )
            is True,

        "transport_errors":
            checks.get(
                "transport_errors_propagated"
            )
            is True,

        "historical_bool_semantics":
            checks.get(
                "historical_bool_semantics_preserved"
            )
            is True,

        "hash_stable":
            checks.get(
                "current_eli_scraper_hash_unchanged_during_test"
            )
            is True,

        "http_client_unchanged":
            checks.get(
                "http_client_unchanged"
            )
            is True,

        "prepatch_seals_preserved":
            checks.get(
                "prepatch_checkpoint_seals_preserved"
            )
            is True,

        "test_unmodified_product":
            summary.get(
                "production_code_modified_by_test"
            )
            is False,

        "network_false":
            summary.get("network_used")
            is False,

        "multiple_meta_out_of_scope":
            summary.get(
                "multiple_meta_precedence"
            )
            == "OUT OF SCOPE / NOT DEFINED",
    }


def copy_source(
    source: Path,
    checkpoint_root: Path,
) -> Path:
    try:
        relative = source.relative_to(
            ROOT
        )
    except ValueError:
        relative = Path(
            source.name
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


def main() -> int:
    print("=" * 120)
    print(
        "P1-06S5 PUBLIC TRI-STATE IN-FORCE FINAL GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + SEAL GATES")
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
            actual == expected
        )

        print(
            name,
            "=>",
            "PASS"
            if passed
            else "FAIL",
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
    print("2. HISTORICAL AST RE-CHECK")
    print("=" * 120)

    current_source = (
        ROOT
        / "modules"
        / "eli_scraper.py"
    ).read_text(
        encoding="utf-8"
    )

    prepatch_source = (
        PREPATCH_CHECKPOINT
        / "modules"
        / "eli_scraper.py"
    ).read_text(
        encoding="utf-8"
    )

    ast_checks = {
        "public_bool_ast_unchanged":
            function_ast(
                current_source,
                "is_in_force_eli",
            )
            == function_ast(
                prepatch_source,
                "is_in_force_eli",
            ),

        "private_confirmed_ast_unchanged":
            function_ast(
                current_source,
                "_is_in_force_eli_confirmed",
            )
            == function_ast(
                prepatch_source,
                "_is_in_force_eli_confirmed",
            ),
    }

    for name, passed in ast_checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    require(
        all(
            ast_checks.values()
        ),
        "Historical AST regression",
    )

    print()
    print("=" * 120)
    print("3. LOAD + VALIDATE S EVIDENCE")
    print("=" * 120)

    summaries = {}

    for name, path in SUMMARY_PATHS.items():
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        summaries[
            name
        ] = load_json(
            path
        )

        print(
            name,
            "summary => FOUND"
        )

    validations = {
        "S4":
            validate_s4(
                summaries[
                    "S4"
                ]
            ),

        "S5":
            validate_s5(
                summaries[
                    "S5"
                ]
            ),
    }

    for phase, rows in validations.items():
        print()
        print(
            f"--- {phase} ---"
        )

        for name, passed in rows.items():
            print(
                f"{name} => "
                + (
                    "PASS"
                    if passed
                    else "FAIL"
                )
            )

    evidence_failures = [
        f"{phase}.{name}"
        for phase, rows
        in validations.items()
        for name, passed
        in rows.items()
        if not passed
    ]

    require(
        not evidence_failures,
        (
            "Evidence validation failures: "
            + repr(
                evidence_failures
            )
        ),
    )

    print()
    print("=" * 120)
    print("4. CREATE FINAL CHECKPOINT")
    print("=" * 120)

    if CHECKPOINT.exists():
        raise RuntimeError(
            f"Checkpoint already exists: {CHECKPOINT}"
        )

    CHECKPOINT.mkdir(
        parents=True,
        exist_ok=False,
    )

    sources: list[Path] = []

    sources.extend(
        HASH_PATHS.values()
    )

    sources.extend(
        SUMMARY_PATHS.values()
    )

    for path in OUTPUT_PATHS:
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        sources.append(
            path
        )

    sources.append(
        Path(
            __file__
        ).resolve()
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
            "P1-06S5",

        "status":
            "CLOSED / GREEN / FROZEN",

        "scope":
            (
                "Additive public tri-state legal in-force status API."
            ),

        "prepatch_eli_scraper_sha256":
            EXPECTED_HASHES[
                "S4/prepatch/modules/eli_scraper.py"
            ],

        "postpatch_eli_scraper_sha256":
            EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "public_contract": {
            "enum":
                {
                    "name":
                        "InForceStatus",

                    "TRUE":
                        "true",

                    "FALSE":
                        "false",

                    "UNKNOWN":
                        "unknown",
                },

            "resolver":
                "get_in_force_status_eli",

            "semantics":
                {
                    "explicit_in_force":
                        "TRUE",

                    "explicit_not_in_force":
                        "FALSE",

                    "missing_status":
                        "UNKNOWN",

                    "unrecognized_status":
                        "UNKNOWN",

                    "no_legal_resource":
                        "UNKNOWN",

                    "dated_missing_with_oj_true":
                        "TRUE",

                    "dated_missing_with_oj_false":
                        "FALSE",

                    "dated_missing_with_oj_missing":
                        "UNKNOWN",

                    "transport_error":
                        "propagate requests.RequestException",
                },
        },

        "applicator_history": {
            "v1":
                (
                    "Validator defect only: in-memory patch was valid but the "
                    "structural validator incorrectly required duplicated "
                    "_legal_resources/meta lookup source text. Execution stopped "
                    "before ATOMIC WRITE; no product file was modified."
                ),

            "v2":
                (
                    "Validator corrected to recognize the local status_from_soup "
                    "factorization; additive patch applied atomically and passed "
                    "all structural/post-write guards."
                ),
        },

        "compatibility": {
            "is_in_force_eli":
                (
                    "AST and behavior unchanged; historical UNKNOWN -> True "
                    "fallback preserved."
                ),

            "_is_in_force_eli_confirmed":
                (
                    "AST and behavior unchanged; ranking requires positive "
                    "evidence, UNKNOWN -> False."
                ),

            "http_client":
                "unchanged",
        },

        "out_of_scope": {
            "multiple_eli_in_force_meta_precedence":
                (
                    "Not defined. S2 observed zero real pages with multiple "
                    "eli:in_force metas; S3 only characterized current first-match "
                    "behavior."
                ),
        },

        "s4_prepatch_checkpoint": {
            "path":
                str(
                    PREPATCH_CHECKPOINT
                ),

            "manifest_sha256":
                EXPECTED_HASHES[
                    "S4/MANIFEST.json"
                ],

            "sha256sums_sha256":
                EXPECTED_HASHES[
                    "S4/SHA256SUMS.txt"
                ],
        },

        "evidence_validations":
            validations,

        "historical_ast_checks":
            ast_checks,

        "copied_files":
            copied,

        "verification_failures":
            verification_failures,

        "production_code_modified_by_checkpoint":
            False,

        "network_used_by_checkpoint":
            False,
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
    print("5. FINAL ASSERTIONS")
    print("=" * 120)

    final_checks = {
        "hash_and_seal_gates_exact":
            (
                initial_hashes
                == EXPECTED_HASHES
                and final_hashes
                == EXPECTED_HASHES
            ),

        "historical_public_ast_unchanged":
            ast_checks[
                "public_bool_ast_unchanged"
            ],

        "historical_private_ast_unchanged":
            ast_checks[
                "private_confirmed_ast_unchanged"
            ],

        "s4_clean_red_proven":
            validations[
                "S4"
            ][
                "clean_red"
            ],

        "s5_post_patch_green":
            validations[
                "S5"
            ][
                "overall_green"
            ],

        "tri_state_contract_green":
            (
                validations[
                    "S5"
                ][
                    "enum_contract"
                ]
                and validations[
                    "S5"
                ][
                    "resolver_contract"
                ]
                and validations[
                    "S5"
                ][
                    "tri_state_cases"
                ]
            ),

        "transport_errors_remain_errors":
            validations[
                "S5"
            ][
                "transport_errors"
            ],

        "historical_bool_semantics_preserved":
            validations[
                "S5"
            ][
                "historical_bool_semantics"
            ],

        "prepatch_checkpoint_seals_preserved":
            validations[
                "S5"
            ][
                "prepatch_seals_preserved"
            ],

        "checkpoint_verification_failures_0":
            verification_failures
            == [],

        "eli_scraper_postpatch_hash_exact":
            final_hashes[
                "modules/eli_scraper.py"
            ]
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "http_client_hash_exact":
            final_hashes[
                "modules/http_client.py"
            ]
            == EXPECTED_HASHES[
                "modules/http_client.py"
            ],

        "multiple_meta_precedence_still_out_of_scope":
            validations[
                "S5"
            ][
                "multiple_meta_out_of_scope"
            ],

        "production_code_unmodified_by_checkpoint":
            True,

        "network_not_used_by_checkpoint":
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
    print("6. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing_checks,
    )

    print(
        "Overall P1-06S5 final checkpoint:",
        (
            "GREEN"
            if not failing_checks
            else "RED"
        ),
    )

    if not failing_checks:
        print(
            "P1-06S PUBLIC TRI-STATE IN-FORCE STATUS: "
            "CLOSED / GREEN / FROZEN"
        )

    print(
        "Frozen eli_scraper SHA256:",
        EXPECTED_HASHES[
            "modules/eli_scraper.py"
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
        "Network used by checkpoint:",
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
