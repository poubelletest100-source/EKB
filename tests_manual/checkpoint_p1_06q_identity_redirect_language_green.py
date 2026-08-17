from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06q_identity_redirect_language_green_20260816"
)

P5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06p5_rdf_object_tree_acquisition_green_20260816"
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
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/legal_references.py":
        "8b0aaaf1a3618c61331f33266bcca90d6dd2954a8a36cc0c1fdb02af9d9a53a8",

    "tests_manual/test_p1_06q_canonical_eli_redirect_language_source_anatomy.py":
        "800bb23879e0ae993a5813a9143fa314a90876511a8b6c85dd2a734738b38b2a",

    "tests_manual/test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py":
        "82ef79ed15ef92a8b4a48214ad234c8818fc944ac821b81b23698715822b5a83",

    "tests_manual/test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py":
        "ec29ef01957ab89c23a2fddccc4206d03cd66bdd3fa50f8156a9898843af478e",

    "tests_manual/test_p1_06q3_v2_real_find_eli_identity_pipeline_anatomy.py":
        "ddd93eddb94b23c1d65bc8a73e748e910e222fccc3a109db675ee6d8501fdc76",

    "tests_manual/test_p1_06q4_find_eli_type_mapping_and_callers_source_anatomy.py":
        "1aab1c0f80f97e890a894aa24fd6c8276e993ebe9713c35fac6486ffcdfb4ff0",

    "tests_manual/test_p1_06q5_scrape_tuple_origin_and_doc_type_contract_source_anatomy.py":
        "ab78b4966b87417f80d3ecdbe8558f72efbdc323086378405c28686d5297677a",

    "tests_manual/test_p1_06q6_doc_type_producers_rts_chunking_source_anatomy.py":
        "7bf3440f47e1f50476eb6e67177e10525dd11d8b705f9c1eaea104683d3032e8",

    "tests_manual/test_p1_06q7_real_find_eli_normal_workflow_identity_anatomy.py":
        "4cf8254e8088f85d6614042f55cb7343acbd412355a370384eacd983689ac843",

    "P5/MANIFEST.json":
        "b132be0c8e0b370b10e84a8a8675d3fccdf9a01d0be741928cbee9dd1b0b3fd3",

    "P5/SHA256SUMS.txt":
        "b469e419cb90d3ed06326cebece9e6e375d1649d667d60eb0942d49b6a3ed37a",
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

    "tests_manual/test_p1_06q_canonical_eli_redirect_language_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q_canonical_eli_redirect_language_source_anatomy.py",

    "tests_manual/test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py",

    "tests_manual/test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q3_real_find_eli_identity_pipeline_anatomy.py",

    "tests_manual/test_p1_06q3_v2_real_find_eli_identity_pipeline_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q3_v2_real_find_eli_identity_pipeline_anatomy.py",

    "tests_manual/test_p1_06q4_find_eli_type_mapping_and_callers_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q4_find_eli_type_mapping_and_callers_source_anatomy.py",

    "tests_manual/test_p1_06q5_scrape_tuple_origin_and_doc_type_contract_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q5_scrape_tuple_origin_and_doc_type_contract_source_anatomy.py",

    "tests_manual/test_p1_06q6_doc_type_producers_rts_chunking_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q6_doc_type_producers_rts_chunking_source_anatomy.py",

    "tests_manual/test_p1_06q7_real_find_eli_normal_workflow_identity_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q7_real_find_eli_normal_workflow_identity_anatomy.py",

    "P5/MANIFEST.json":
        P5_CHECKPOINT / "MANIFEST.json",

    "P5/SHA256SUMS.txt":
        P5_CHECKPOINT / "SHA256SUMS.txt",
}


SUMMARY_PATHS = {
    "Q1":
        ROOT
        / "tests_manual"
        / "test_p1_06q"
        / "canonical_eli_redirect_language_source_anatomy.json",

    "Q2":
        ROOT
        / "tests_manual"
        / "test_p1_06q2"
        / "real_eli_redirect_canonical_language_anatomy.json",

    "Q3V2":
        ROOT
        / "tests_manual"
        / "test_p1_06q3_v2"
        / "real_find_eli_identity_pipeline_anatomy_v2.json",

    "Q4":
        ROOT
        / "tests_manual"
        / "test_p1_06q4"
        / "find_eli_type_mapping_and_callers_source_anatomy.json",

    "Q5":
        ROOT
        / "tests_manual"
        / "test_p1_06q5"
        / "scrape_tuple_origin_and_doc_type_contract_source_anatomy.json",

    "Q6":
        ROOT
        / "tests_manual"
        / "test_p1_06q6"
        / "doc_type_producers_rts_chunking_source_anatomy.json",

    "Q7":
        ROOT
        / "tests_manual"
        / "test_p1_06q7"
        / "real_find_eli_normal_workflow_identity_anatomy.json",
}


OUTPUT_PATHS = [
    ROOT / "test_p1_06q_output.txt",
    ROOT / "test_p1_06q2_output.txt",
    ROOT / "test_p1_06q3_output.txt",
    ROOT / "test_p1_06q3_v2_output.txt",
    ROOT / "test_p1_06q4_output.txt",
    ROOT / "test_p1_06q5_output.txt",
    ROOT / "test_p1_06q6_output.txt",
    ROOT / "test_p1_06q7_output.txt",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(
            encoding="utf-8",
        )
    )


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(
            message
        )


def validate_q1(summary: dict[str, Any]) -> dict[str, bool]:
    checks = summary.get(
        "checks",
        {},
    )

    redirect = (
        summary.get(
            "observations",
            {},
        )
        .get(
            "redirect_characterization",
            {},
        )
    )

    return {
        "phase_q1":
            summary.get(
                "phase"
            )
            == "P1-06Q",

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

        "network_false":
            summary.get(
                "network_used"
            )
            is False,

        "redirect_characterized":
            checks.get(
                "redirect_characterization_completed"
            )
            is True,

        "english_notice_observed":
            checks.get(
                "english_notice_request_observed"
            )
            is True,

        "stored_requested_not_response_final":
            (
                redirect.get(
                    "stored_equals_requested"
                )
                is True
                and redirect.get(
                    "stored_equals_redirected_final"
                )
                is False
            ),
    }


def validate_q2(summary: dict[str, Any]) -> dict[str, bool]:
    observations = summary.get(
        "observations",
        {},
    )

    return {
        "phase_q2":
            summary.get(
                "phase"
            )
            == "P1-06Q2",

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

        "successful_6":
            observations.get(
                "successful_probe_count"
            )
            == 6,

        "persistent_success_2":
            observations.get(
                "persistent_success_count"
            )
            == 2,

        "persistent_final_is_expected_eli_0":
            observations.get(
                "persistent_final_is_expected_eli_count"
            )
            == 0,

        "persistent_eli_seen_in_html_2":
            observations.get(
                "persistent_expected_eli_seen_in_html_count"
            )
            == 2,

        "english_representation_suffix_2":
            observations.get(
                "eurlex_eng_final_has_eng_suffix_count"
            )
            == 2,

        "unsuffixed_html_lang_en":
            observations.get(
                "eurlex_unsuffixed_html_lang_values"
            )
            == [
                "en",
                "en",
            ],

        "production_unmodified":
            summary.get(
                "production_code_modified"
            )
            is False,

        "network_true":
            summary.get(
                "network_used"
            )
            is True,
    }


def validate_q3v2(summary: dict[str, Any]) -> dict[str, bool]:
    observations = summary.get(
        "observations",
        {},
    )

    return {
        "phase_q3v2":
            summary.get(
                "phase"
            )
            == "P1-06Q3-V2",

        "successful_find_0":
            observations.get(
                "successful_find_count"
            )
            == 0,

        "raw_R_did_not_resolve":
            observations.get(
                "resolved_selected_url_count"
            )
            == 0,

        "red_was_anatomy_not_contract":
            summary.get(
                "contract_defined"
            )
            is False,

        "production_unmodified":
            summary.get(
                "production_code_modified"
            )
            is False,
    }


def validate_q4(summary: dict[str, Any]) -> dict[str, bool]:
    observations = summary.get(
        "observations",
        {},
    )

    accepted = set(
        observations.get(
            "accepted_probe_inputs",
            [],
        )
    )

    rejected = set(
        observations.get(
            "rejected_probe_inputs",
            [],
        )
    )

    callers = observations.get(
        "find_eli_callers",
        [],
    )

    return {
        "phase_q4":
            summary.get(
                "phase"
            )
            == "P1-06Q4",

        "overall_green":
            summary.get(
                "overall_anatomy_green"
            )
            is True,

        "R_L_D_rejected":
            {
                "R",
                "L",
                "D",
            }.issubset(
                rejected
            ),

        "canonical_labels_accepted":
            {
                "regulation",
                "directive",
                "decision",
            }.issubset(
                accepted
            ),

        "only_internal_find_caller_scrape_from_tuple":
            callers
            == [
                "scrape_from_tuple",
            ],

        "production_unmodified":
            summary.get(
                "production_code_modified"
            )
            is False,

        "network_false":
            summary.get(
                "network_used"
            )
            is False,
    }


def validate_q5(summary: dict[str, Any]) -> dict[str, bool]:
    return {
        "phase_q5":
            summary.get(
                "phase"
            )
            == "P1-06Q5",

        "overall_green":
            summary.get(
                "overall_anatomy_green"
            )
            is True,

        "scrape_from_tuple_forwards_without_conversion":
            (
                summary.get(
                    "q4_facts",
                    {},
                )
                .get(
                    "scrape_from_tuple_forwards_doc_type_without_conversion"
                )
                is True
            ),

        "production_unmodified":
            summary.get(
                "production_code_modified"
            )
            is False,

        "network_false":
            summary.get(
                "network_used"
            )
            is False,
    }


def validate_q6(summary: dict[str, Any]) -> dict[str, bool]:
    observations = summary.get(
        "observations",
        {},
    )

    legal_outputs = set(
        observations.get(
            "legal_reference_canonical_type_outputs",
            [],
        )
    )

    return {
        "phase_q6":
            summary.get(
                "phase"
            )
            == "P1-06Q6",

        "overall_green":
            summary.get(
                "overall_anatomy_green"
            )
            is True,

        "legal_reference_outputs_exact_canonical_set":
            legal_outputs
            == {
                "Regulation",
                "Directive",
                "Decision",
            },

        "eli_accepts_regulation":
            observations.get(
                "eli_candidates_accepts_regulation"
            )
            is True,

        "eli_accepts_directive":
            observations.get(
                "eli_candidates_accepts_directive"
            )
            is True,

        "eli_accepts_decision":
            observations.get(
                "eli_candidates_accepts_decision"
            )
            is True,

        "rts_normalizer_has_canonical_outputs":
            {
                "Regulation",
                "Directive",
                "Decision",
            }.issubset(
                set(
                    observations.get(
                        "rts_normalizer_outputs",
                        [],
                    )
                )
            ),

        "production_unmodified":
            summary.get(
                "production_code_modified"
            )
            is False,

        "network_false":
            summary.get(
                "network_used"
            )
            is False,
    }


def validate_q7(summary: dict[str, Any]) -> dict[str, bool]:
    observations = summary.get(
        "observations",
        {},
    )

    checks = summary.get(
        "checks",
        {},
    )

    selected = observations.get(
        "selected_urls",
        [],
    )

    selected_by_celex = {
        row.get(
            "celex"
        ): row.get(
            "selected_url"
        )
        for row in selected
    }

    return {
        "phase_q7":
            summary.get(
                "phase"
            )
            == "P1-06Q7",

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

        "successful_find_2":
            observations.get(
                "successful_find_count"
            )
            == 2,

        "data_europa_selected_2":
            observations.get(
                "data_europa_selected_count"
            )
            == 2,

        "eurlex_selected_0":
            observations.get(
                "eurlex_selected_count"
            )
            == 0,

        "resolved_selected_2":
            observations.get(
                "resolved_selected_url_count"
            )
            == 2,

        "persistence_exact_selected_2":
            observations.get(
                "persistence_exact_selected_count"
            )
            == 2,

        "crr_selected_latest_consolidated":
            selected_by_celex.get(
                "32013R0575"
            )
            == (
                "http://data.europa.eu/"
                "eli/reg/2013/575/2026-06-26"
            ),

        "dora_selected_oj":
            selected_by_celex.get(
                "32022R2554"
            )
            == (
                "http://data.europa.eu/"
                "eli/reg/2022/2554/oj"
            ),

        "eli_url_txt_preserves_selection":
            checks.get(
                "eli_url_txt_preserves_find_eli_selection"
            )
            is True,

        "eli_url_txt_not_response_final":
            checks.get(
                "eli_url_txt_does_not_replace_with_final_response_url"
            )
            is True,

        "english_notice_used":
            checks.get(
                "english_notice_path_used"
            )
            is True,

        "production_unmodified":
            summary.get(
                "production_code_modified"
            )
            is False,

        "network_true":
            summary.get(
                "network_used"
            )
            is True,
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
        "P1-06Q IDENTITY / REDIRECT / ENGLISH FINAL GREEN CHECKPOINT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH GATES")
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
    print("2. LOAD + VALIDATE Q EVIDENCE")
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
        "Q1":
            validate_q1(
                summaries["Q1"]
            ),
        "Q2":
            validate_q2(
                summaries["Q2"]
            ),
        "Q3V2":
            validate_q3v2(
                summaries["Q3V2"]
            ),
        "Q4":
            validate_q4(
                summaries["Q4"]
            ),
        "Q5":
            validate_q5(
                summaries["Q5"]
            ),
        "Q6":
            validate_q6(
                summaries["Q6"]
            ),
        "Q7":
            validate_q7(
                summaries["Q7"]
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
    print("3. CREATE CHECKPOINT")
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

    corrected_self = Path(
        __file__
    ).resolve()

    sources.append(
        corrected_self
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
            "P1-06Q",

        "status":
            "CLOSED / GREEN / FROZEN",

        "scope":
            (
                "CELEX/type vocabulary -> find_eli persistent ELI selection; "
                "HTTP redirect separation; eli_url.txt identity persistence; "
                "English EUR-Lex notice path."
            ),

        "frozen_product_hashes": {
            key: value
            for key, value
            in EXPECTED_HASHES.items()
            if key.startswith(
                (
                    "main.py",
                    "config.py",
                    "modules/",
                )
            )
        },

        "identity_contract_evidence": {
            "producer_vocabulary":
                [
                    "Regulation",
                    "Directive",
                    "Decision",
                ],

            "find_eli_selected_identifier_kind":
                "persistent data.europa.eu ELI",

            "response_url_role":
                "HTTP representation URL after redirects, not persisted ELI identity",

            "eli_url_txt_role":
                "exact find_eli-selected persistent ELI",

            "english_acquisition":
                "EUR-Lex /legal-content/EN/TXT/XML/ notice path",

            "crr_selected":
                (
                    "http://data.europa.eu/"
                    "eli/reg/2013/575/2026-06-26"
                ),

            "dora_selected":
                (
                    "http://data.europa.eu/"
                    "eli/reg/2022/2554/oj"
                ),
        },

        "q3_harness_history": {
            "v1":
                (
                    "HARNESS DEFECT ONLY: assumed a CELEX-named "
                    "find_eli parameter."
                ),

            "v2":
                (
                    "HARNESS VOCABULARY ERROR ONLY: passed raw CELEX "
                    "type code 'R' instead of production vocabulary "
                    "'Regulation'."
                ),

            "product_red":
                False,
        },

        "evidence_validations":
            validations,

        "copied_files":
            copied,

        "verification_failures":
            verification_failures,

        "production_code_modified":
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
        for path in CHECKPOINT.rglob("*")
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
        for path in checkpoint_files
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
            initial_hashes
            == EXPECTED_HASHES
            and final_hashes
            == EXPECTED_HASHES,

        "all_q_evidence_validated":
            not evidence_failures,

        "q2_response_url_not_persistent_eli":
            validations[
                "Q2"
            ][
                "persistent_final_is_expected_eli_0"
            ],

        "q4_raw_codes_rejected_canonical_labels_accepted":
            (
                validations[
                    "Q4"
                ][
                    "R_L_D_rejected"
                ]
                and validations[
                    "Q4"
                ][
                    "canonical_labels_accepted"
                ]
            ),

        "q6_real_producers_emit_compatible_vocabulary":
            (
                validations[
                    "Q6"
                ][
                    "legal_reference_outputs_exact_canonical_set"
                ]
                and validations[
                    "Q6"
                ][
                    "rts_normalizer_has_canonical_outputs"
                ]
            ),

        "q7_real_find_two_of_two":
            validations[
                "Q7"
            ][
                "successful_find_2"
            ],

        "q7_selected_persistent_data_europa_two_of_two":
            validations[
                "Q7"
            ][
                "data_europa_selected_2"
            ],

        "q7_crr_latest_consolidated_exact":
            validations[
                "Q7"
            ][
                "crr_selected_latest_consolidated"
            ],

        "q7_dora_oj_exact":
            validations[
                "Q7"
            ][
                "dora_selected_oj"
            ],

        "q7_eli_url_txt_identity_exact":
            (
                validations[
                    "Q7"
                ][
                    "eli_url_txt_preserves_selection"
                ]
                and validations[
                    "Q7"
                ][
                    "eli_url_txt_not_response_final"
                ]
            ),

        "q7_english_notice_path":
            validations[
                "Q7"
            ][
                "english_notice_used"
            ],

        "checkpoint_verification_failures_0":
            verification_failures
            == [],

        "eli_scraper_hash_exact":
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

        "production_code_unmodified":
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
    print("5. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing_checks,
    )

    print(
        "Overall P1-06Q final checkpoint:",
        (
            "GREEN"
            if not failing_checks
            else "RED"
        ),
    )

    if not failing_checks:
        print(
            "P1-06Q IDENTITY / REDIRECT / ENGLISH: "
            "CLOSED / GREEN / FROZEN"
        )

    print(
        "P1-06 OVERALL: IN PROGRESS"
    )

    print(
        "Production code modified:",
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
