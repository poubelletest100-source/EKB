from __future__ import annotations

from contextlib import redirect_stdout
from pathlib import Path
import inspect
import io
import json
import sys
import tempfile

import pandas as pd


# =============================================================================
# PROJECT
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

import main as pipeline_main
import modules.chunking as chunking
import modules.xml_parser as xml_parser


OUT_DIR = ROOT / "tests_manual" / "test_25"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "summary.json"
SCENARIO_CSV = OUT_DIR / "orchestration_scenarios.csv"
ISOLATION_CSV = OUT_DIR / "run_isolation_audit.csv"


print("=" * 120)
print("TEST 25 - PIPELINE ORCHESTRATION / ERROR PROPAGATION / RUN ISOLATION")
print("=" * 120)


# =============================================================================
# 1. RUNTIME
# =============================================================================

print()
print("=" * 120)
print("1. RUNTIME")
print("=" * 120)

print("main :", inspect.getfile(pipeline_main))
print("run_pipeline signature :", inspect.signature(pipeline_main.run_pipeline))
print("xml_parser :", inspect.getfile(xml_parser))
print("chunking :", inspect.getfile(chunking))

main_source = inspect.getsource(pipeline_main.run_pipeline)
xml_process_source = inspect.getsource(
    xml_parser.process_all_regulations_parallel
)
chunk_all_source = inspect.getsource(
    chunking.chunk_all_json_files
)
collect_refs_source = inspect.getsource(
    chunking.collect_all_references
)

print()
print("run_pipeline:")
print(main_source)


# =============================================================================
# 2. PATCH MANAGER
# =============================================================================

class PatchSet:
    def __init__(self):
        self._originals = []

    def set(self, obj, name, value):
        self._originals.append(
            (
                obj,
                name,
                getattr(obj, name),
            )
        )

        setattr(
            obj,
            name,
            value,
        )

    def restore(self):
        for obj, name, original in reversed(
            self._originals
        ):
            setattr(
                obj,
                name,
                original,
            )

        self._originals.clear()


# =============================================================================
# 3. FAKE STAGE1 DATAFRAME
# =============================================================================

def fake_links_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Type": "Regulation",
                "Year": 2013,
                "Number": 575,
                "Related_to_Type": "Regulation",
                "Related_to_Year": 2010,
                "Related_to_Number": 1093,
            },
            {
                "Type": "Directive",
                "Year": 2013,
                "Number": 36,
                "Related_to_Type": 0,
                "Related_to_Year": 0,
                "Related_to_Number": 0,
            },
        ]
    )


# =============================================================================
# 4. OFFLINE PIPELINE SCENARIO RUNNER
# =============================================================================

def run_offline_scenario(
    *,
    name,
    from_step,
    with_confluence=False,
    stage2_result=None,
    stage3_result=None,
    stage4_result=None,
    stage5_result=None,
    step1_loader_exception=None,
    stage3_exception=None,
):
    patches = PatchSet()

    calls = {
        "step1_run": 0,
        "step1_reload": 0,
        "stage2": 0,
        "stage3": 0,
        "stage4": 0,
        "stage5": 0,
    }

    df_links = fake_links_dataframe()

    def fake_validate_config(
        *args,
        **kwargs,
    ):
        return []

    def fake_ensure_directories(
        *args,
        **kwargs,
    ):
        return None

    def fake_step1_run(
        *args,
        **kwargs,
    ):
        calls["step1_run"] += 1

        return df_links.copy()

    def fake_step1_reload():
        calls["step1_reload"] += 1

        if step1_loader_exception is not None:
            raise step1_loader_exception

        return df_links.copy()

    def fake_stage2(
        *args,
        **kwargs,
    ):
        calls["stage2"] += 1

        if stage2_result is None:
            return [
                True,
                True,
            ]

        return stage2_result

    def fake_stage3(
        *args,
        **kwargs,
    ):
        calls["stage3"] += 1

        if stage3_exception is not None:
            raise stage3_exception

        if stage3_result is None:
            return {
                "A": True,
            }

        return stage3_result

    def fake_stage4(
        *args,
        **kwargs,
    ):
        calls["stage4"] += 1

        if stage4_result is None:
            return {
                "initial_chunks": {
                    "A": 1,
                },
                "recursive": {},
            }

        return stage4_result

    def fake_stage5(
        *args,
        **kwargs,
    ):
        calls["stage5"] += 1

        if stage5_result is None:
            return {
                "A": {
                    "created": 1,
                    "updated": 0,
                    "failed": 0,
                }
            }

        return stage5_result

    patches.set(
        pipeline_main.config,
        "validate_config",
        fake_validate_config,
    )

    patches.set(
        pipeline_main.config,
        "ensure_directories",
        fake_ensure_directories,
    )

    patches.set(
        pipeline_main.rts_download,
        "run",
        fake_step1_run,
    )

    patches.set(
        pipeline_main,
        "_load_step1_result",
        fake_step1_reload,
    )

    patches.set(
        pipeline_main.eli_scraper,
        "run",
        fake_stage2,
    )

    patches.set(
        pipeline_main.xml_parser,
        "run",
        fake_stage3,
    )

    patches.set(
        pipeline_main.chunking,
        "run",
        fake_stage4,
    )

    patches.set(
        pipeline_main.confluencer,
        "run",
        fake_stage5,
    )

    stdout = io.StringIO()

    exception = None
    result = None

    try:

        with redirect_stdout(
            stdout
        ):

            result = pipeline_main.run_pipeline(
                from_step=from_step,
                max_documents=None,
                with_confluence=with_confluence,
            )

    except Exception as exc:
        # Normally run_pipeline catches exceptions itself.
        exception = repr(
            exc
        )

    finally:
        patches.restore()

    return {
        "name": name,
        "from_step": from_step,
        "with_confluence": with_confluence,
        "pipeline_result": result,
        "uncaught_exception": exception,
        **calls,
        "stdout": stdout.getvalue(),
    }


# =============================================================================
# 5. ORCHESTRATION SCENARIOS
# =============================================================================

print()
print("=" * 120)
print("2. ORCHESTRATION SCENARIOS")
print("=" * 120)

scenarios = []


# -----------------------------------------------------------------------------
# A. Stage2 returns only False.
# -----------------------------------------------------------------------------

scenarios.append(
    run_offline_scenario(
        name="STAGE2_ALL_FALSE",
        from_step=2,
        stage2_result=[
            False,
            False,
        ],
    )
)


# -----------------------------------------------------------------------------
# B. Stage3 returns a failed summary.
# -----------------------------------------------------------------------------

scenarios.append(
    run_offline_scenario(
        name="STAGE3_FALSE_SUMMARY",
        from_step=3,
        stage3_result={
            "OLD_RESOURCE": False,
        },
    )
)


# -----------------------------------------------------------------------------
# C. Stage4 returns no chunks / no recursive work.
# -----------------------------------------------------------------------------

scenarios.append(
    run_offline_scenario(
        name="STAGE4_ZERO_CONTENT",
        from_step=4,
        stage4_result={
            "initial_chunks": {},
            "recursive": {},
        },
    )
)


# -----------------------------------------------------------------------------
# D. from_step=5 with Confluence disabled.
# -----------------------------------------------------------------------------

scenarios.append(
    run_offline_scenario(
        name="STAGE5_DISABLED_NOOP",
        from_step=5,
        with_confluence=False,
    )
)


# -----------------------------------------------------------------------------
# E. Confluence returns failed stats but raises no exception.
# -----------------------------------------------------------------------------

scenarios.append(
    run_offline_scenario(
        name="CONFLUENCE_FAILED_STATS",
        from_step=5,
        with_confluence=True,
        stage5_result={
            "REG_A": {
                "created": 0,
                "updated": 0,
                "failed": 3,
            }
        },
    )
)


# -----------------------------------------------------------------------------
# F. Stage3 resume is blocked if Step1 artefact loading fails.
# -----------------------------------------------------------------------------

scenarios.append(
    run_offline_scenario(
        name="STAGE3_BLOCKED_BY_STEP1_RELOAD",
        from_step=3,
        step1_loader_exception=RuntimeError(
            "synthetic missing Step1 artefact"
        ),
    )
)


# -----------------------------------------------------------------------------
# G. Positive control:
#    an actual Stage3 exception should make pipeline False.
# -----------------------------------------------------------------------------

scenarios.append(
    run_offline_scenario(
        name="STAGE3_EXCEPTION",
        from_step=3,
        stage3_exception=RuntimeError(
            "synthetic Stage3 fatal error"
        ),
    )
)


scenario_df = pd.DataFrame(
    scenarios
)

scenario_df.to_csv(
    SCENARIO_CSV,
    index=False,
    encoding="utf-8-sig",
)


for row in scenarios:

    print()
    print("-" * 120)

    print(
        row[
            "name"
        ]
    )

    print(
        "pipeline_result :",
        row[
            "pipeline_result"
        ],
    )

    print(
        "uncaught_exception :",
        row[
            "uncaught_exception"
        ],
    )

    print(
        "calls :",
        {
            key:
                row[
                    key
                ]

            for key
            in [
                "step1_run",
                "step1_reload",
                "stage2",
                "stage3",
                "stage4",
                "stage5",
            ]
        },
    )

    print()
    print("OUTPUT:")

    print(
        row[
            "stdout"
        ].strip()
    )


# =============================================================================
# 6. TEMPORARY CORPUS FOR RUN-ISOLATION TESTS
#
# Everything below is written only inside a TemporaryDirectory.
# Production data/input is NOT modified.
# =============================================================================

print()
print("=" * 120)
print("3. RUN ISOLATION - TEMPORARY CORPUS")
print("=" * 120)

isolation_rows = []


with tempfile.TemporaryDirectory(
    prefix="ekb_t25_"
) as temp_dir_name:

    temp_root = Path(
        temp_dir_name
    )

    temp_input = (
        temp_root
        / "input"
    )

    temp_input.mkdir(
        parents=True,
        exist_ok=True,
    )


    # =========================================================================
    # 6A. STAGE3 GLOBAL SCAN
    # =========================================================================

    (
        temp_input
        / "OLD_RUN_A"
    ).mkdir()

    (
        temp_input
        / "OLD_RUN_B"
    ).mkdir()


    seen_stage3_ids = []


    original_xml_safe = (
        xml_parser
        .from_xml_to_json_safe
    )


    def fake_from_xml_to_json_safe(
        data_path,
        regulation_id,
    ):

        seen_stage3_ids.append(
            str(
                regulation_id
            )
        )

        return True


    xml_parser.from_xml_to_json_safe = (
        fake_from_xml_to_json_safe
    )


    try:

        stage3_scan_summary = (
            xml_parser
            .process_all_regulations_parallel(
                data_path=temp_input,
                regulation_ids=None,
                n_jobs=1,
                verbose=0,
            )
        )

    finally:

        xml_parser.from_xml_to_json_safe = (
            original_xml_safe
        )


    isolation_rows.append(
        {
            "test":
                "STAGE3_GLOBAL_DIRECTORY_SCAN",

            "result":
                json.dumps(
                    sorted(
                        seen_stage3_ids
                    ),
                    ensure_ascii=False,
                ),

            "expected_signal":
                json.dumps(
                    [
                        "OLD_RUN_A",
                        "OLD_RUN_B",
                    ],
                    ensure_ascii=False,
                ),

            "observation":
                (
                    "Stage3 with regulation_ids=None scans every "
                    "directory already present under the input root."
                ),
        }
    )


    print(
        "Stage3 scanned ids :",
        sorted(
            seen_stage3_ids
        ),
    )

    print(
        "Stage3 returned :",
        stage3_scan_summary,
    )


    # =========================================================================
    # 6B. STAGE4 GLOBAL JSON SCAN
    # =========================================================================

    for reg_name in [
        "OLD_RUN_A",
        "OLD_RUN_B",
    ]:

        json_dir = (
            temp_input
            / reg_name
            / "json"
        )

        json_dir.mkdir(
            parents=True,
            exist_ok=True,
        )


        payload = [
            {
                "text":
                    (
                        "Historical pre-existing content "
                        f"from {reg_name}."
                    ),

                "metadata":
                    {
                        "Article_number":
                            "1",

                        "Article_Title":
                            (
                                "Old article from "
                                f"{reg_name}"
                            ),
                    },
            }
        ]


        (
            json_dir
            / f"{reg_name}.json"
        ).write_text(
            json.dumps(
                payload,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )


    stage4_chunk_summary = (
        chunking
        .chunk_all_json_files(
            temp_input
        )
    )


    stage4_outputs = sorted(
        str(
            path.relative_to(
                temp_input
            )
        )

        for path
        in temp_input.rglob(
            "*_chunked.json"
        )
    )


    isolation_rows.append(
        {
            "test":
                "STAGE4_GLOBAL_JSON_SCAN",

            "result":
                json.dumps(
                    stage4_chunk_summary,
                    ensure_ascii=False,
                ),

            "expected_signal":
                json.dumps(
                    {
                        "OLD_RUN_A":
                            1,

                        "OLD_RUN_B":
                            1,
                    },
                    ensure_ascii=False,
                ),

            "observation":
                (
                    "Stage4 chunks JSON files already present in "
                    "every input subdirectory, regardless of which "
                    "run created them."
                ),
        }
    )


    print()
    print(
        "Stage4 summary :",
        stage4_chunk_summary,
    )

    print(
        "Chunked outputs :",
        stage4_outputs,
    )


    # =========================================================================
    # 6C. PRE-EXISTING JSON CAN FEED REFERENCE DISCOVERY
    # =========================================================================

    stale_ref_dir = (
        temp_input
        / "OLD_RUN_REFERENCE"
        / "json"
    )

    stale_ref_dir.mkdir(
        parents=True,
        exist_ok=True,
    )


    stale_reference_payload = [
        {
            "text":
                (
                    "This pre-existing artefact mentions "
                    "CELEX:32010R1093."
                ),

            "metadata":
                {
                    "Article_number":
                        "99",

                    "Article_Title":
                        "Synthetic old reference",
                },
        }
    ]


    (
        stale_ref_dir
        / "OLD_RUN_REFERENCE.json"
    ).write_text(
        json.dumps(
            stale_reference_payload,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


    collected_refs = (
        chunking
        .collect_all_references(
            temp_input
        )
    )


    collected_ref_serialized = sorted(
        [
            [
                str(
                    ref[
                        0
                    ]
                ),
                int(
                    ref[
                        1
                    ]
                ),
                int(
                    ref[
                        2
                    ]
                ),
            ]

            for ref
            in collected_refs
        ],
        key=lambda value: (
            value[
                0
            ],
            value[
                1
            ],
            value[
                2
            ],
        ),
    )


    stale_32010R1093_found = any(
        str(
            ref[
                0
            ]
        )
        == "Regulation"

        and int(
            ref[
                1
            ]
        )
        == 2010

        and int(
            ref[
                2
            ]
        )
        == 1093

        for ref
        in collected_refs
    )


    isolation_rows.append(
        {
            "test":
                "STALE_REFERENCE_DISCOVERY",

            "result":
                json.dumps(
                    collected_ref_serialized,
                    ensure_ascii=False,
                ),

            "expected_signal":
                json.dumps(
                    [
                        "Regulation",
                        2010,
                        1093,
                    ],
                    ensure_ascii=False,
                ),

            "observation":
                (
                    "A CELEX stored only in a pre-existing JSON "
                    "folder is collected by the global Stage4 "
                    "reference scan."
                ),
        }
    )


    print()
    print(
        "Collected references :",
        collected_ref_serialized,
    )

    print(
        "Stale 32010R1093 discovered :",
        stale_32010R1093_found,
    )


isolation_df = pd.DataFrame(
    isolation_rows
)

isolation_df.to_csv(
    ISOLATION_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 7. STATIC CONTRACT OBSERVATIONS
# =============================================================================

print()
print("=" * 120)
print("4. STATIC CONTRACT OBSERVATIONS")
print("=" * 120)


static_observations = {
    "run_id_token_in_main_run_pipeline":
        (
            "run_id"
            in main_source.casefold()
        ),

    "main_calls_stage2_without_assigning_return":
        (
            "eli_scraper.run("
            in main_source

            and "stage2_result"
            not in main_source
        ),

    "xml_stage3_global_iterdir":
        (
            "iterdir"
            in xml_process_source

            and "regulation_ids is None"
            in xml_process_source
        ),

    "chunk_stage4_global_iterdir":
        (
            "iterdir"
            in chunk_all_source
        ),

    "reference_scan_global_iterdir":
        (
            "iterdir"
            in collect_refs_source
        ),
}


for key, value in (
    static_observations.items()
):

    print(
        key,
        "=>",
        value,
    )


# =============================================================================
# 8. SCENARIO LOOKUP
# =============================================================================

scenario_by_name = {
    row[
        "name"
    ]:
        row

    for row
    in scenarios
}


# =============================================================================
# 9. ASSERTIONS
#
# IMPORTANT:
#
# PASS means:
#   "the current runtime behaviour has been reproduced"
#
# For defect-oriented checks:
#   PASS confirms the defect.
# =============================================================================

checks = {
    # -------------------------------------------------------------------------
    # Result/error propagation
    # -------------------------------------------------------------------------

    "stage2_all_false_is_currently_ignored":
        (
            scenario_by_name[
                "STAGE2_ALL_FALSE"
            ][
                "pipeline_result"
            ]
            is True

            and

            scenario_by_name[
                "STAGE2_ALL_FALSE"
            ][
                "stage2"
            ]
            == 1
        ),

    "stage3_false_summary_is_currently_ignored":
        (
            scenario_by_name[
                "STAGE3_FALSE_SUMMARY"
            ][
                "pipeline_result"
            ]
            is True

            and

            scenario_by_name[
                "STAGE3_FALSE_SUMMARY"
            ][
                "stage3"
            ]
            == 1
        ),

    "stage4_zero_content_is_currently_ignored":
        (
            scenario_by_name[
                "STAGE4_ZERO_CONTENT"
            ][
                "pipeline_result"
            ]
            is True

            and

            scenario_by_name[
                "STAGE4_ZERO_CONTENT"
            ][
                "stage4"
            ]
            == 1
        ),

    "confluence_failed_stats_are_currently_ignored":
        (
            scenario_by_name[
                "CONFLUENCE_FAILED_STATS"
            ][
                "pipeline_result"
            ]
            is True

            and

            scenario_by_name[
                "CONFLUENCE_FAILED_STATS"
            ][
                "stage5"
            ]
            == 1
        ),

    # -------------------------------------------------------------------------
    # No-op / artificial coupling
    # -------------------------------------------------------------------------

    "from_step5_without_confluence_can_be_noop_success":
        (
            scenario_by_name[
                "STAGE5_DISABLED_NOOP"
            ][
                "pipeline_result"
            ]
            is True

            and

            scenario_by_name[
                "STAGE5_DISABLED_NOOP"
            ][
                "stage2"
            ]
            == 0

            and

            scenario_by_name[
                "STAGE5_DISABLED_NOOP"
            ][
                "stage3"
            ]
            == 0

            and

            scenario_by_name[
                "STAGE5_DISABLED_NOOP"
            ][
                "stage4"
            ]
            == 0

            and

            scenario_by_name[
                "STAGE5_DISABLED_NOOP"
            ][
                "stage5"
            ]
            == 0
        ),

    "stage3_resume_can_be_blocked_by_step1_reload":
        (
            scenario_by_name[
                "STAGE3_BLOCKED_BY_STEP1_RELOAD"
            ][
                "pipeline_result"
            ]
            is False

            and

            scenario_by_name[
                "STAGE3_BLOCKED_BY_STEP1_RELOAD"
            ][
                "stage3"
            ]
            == 0
        ),

    # -------------------------------------------------------------------------
    # Positive control
    # -------------------------------------------------------------------------

    "fatal_exception_produces_pipeline_false":
        (
            scenario_by_name[
                "STAGE3_EXCEPTION"
            ][
                "pipeline_result"
            ]
            is False
        ),

    # -------------------------------------------------------------------------
    # Run isolation
    # -------------------------------------------------------------------------

    "stage3_scans_preexisting_input_directories":
        (
            set(
                seen_stage3_ids
            )
            == {
                "OLD_RUN_A",
                "OLD_RUN_B",
            }
        ),

    "stage4_chunks_preexisting_json_directories":
        (
            set(
                stage4_chunk_summary.keys()
            )
            == {
                "OLD_RUN_A",
                "OLD_RUN_B",
            }
        ),

    "preexisting_json_can_feed_reference_discovery":
        (
            stale_32010R1093_found
        ),

    # -------------------------------------------------------------------------
    # Harness safety/control
    # -------------------------------------------------------------------------

    "no_uncaught_scenario_exception":
        all(
            row[
                "uncaught_exception"
            ]
            is None

            for row
            in scenarios
        ),
}


print()
print("=" * 120)
print("5. ASSERTIONS")
print("=" * 120)


for name, ok in (
    checks.items()
):

    print(
        name,
        "=>",
        "PASS"
        if ok
        else "FAIL",
    )


# =============================================================================
# 10. CLASSIFICATION
# =============================================================================

classification = {
    "stage2_result_contract":
        (
            "DEFECT_CONFIRMED"
            if checks[
                "stage2_all_false_is_currently_ignored"
            ]
            else "NOT_REPRODUCED"
        ),

    "stage3_result_contract":
        (
            "DEFECT_CONFIRMED"
            if checks[
                "stage3_false_summary_is_currently_ignored"
            ]
            else "NOT_REPRODUCED"
        ),

    "stage4_zero_content_contract":
        (
            "DEFECT_CONFIRMED"
            if checks[
                "stage4_zero_content_is_currently_ignored"
            ]
            else "NOT_REPRODUCED"
        ),

    "confluence_stats_contract":
        (
            "DEFECT_CONFIRMED"
            if checks[
                "confluence_failed_stats_are_currently_ignored"
            ]
            else "NOT_REPRODUCED"
        ),

    "stage5_noop":
        (
            "DEFECT_CONFIRMED"
            if checks[
                "from_step5_without_confluence_can_be_noop_success"
            ]
            else "NOT_REPRODUCED"
        ),

    "resume_artificial_dependency":
        (
            "DEFECT_CONFIRMED"
            if checks[
                "stage3_resume_can_be_blocked_by_step1_reload"
            ]
            else "NOT_REPRODUCED"
        ),

    "global_input_scan":
        (
            "DEFECT_CONFIRMED"

            if (
                checks[
                    "stage3_scans_preexisting_input_directories"
                ]

                and

                checks[
                    "stage4_chunks_preexisting_json_directories"
                ]

                and

                checks[
                    "preexisting_json_can_feed_reference_discovery"
                ]
            )

            else "NOT_REPRODUCED"
        ),

    "exception_propagation":
        (
            "POSITIVE_CONTROL_OK"
            if checks[
                "fatal_exception_produces_pipeline_false"
            ]
            else "CONTROL_FAILED"
        ),
}


# =============================================================================
# 11. SUMMARY
# =============================================================================

summary = {
    "runtime": {
        "main":
            inspect.getfile(
                pipeline_main
            ),

        "run_pipeline_signature":
            str(
                inspect.signature(
                    pipeline_main.run_pipeline
                )
            ),

        "xml_parser":
            inspect.getfile(
                xml_parser
            ),

        "chunking":
            inspect.getfile(
                chunking
            ),
    },

    "scenarios": [
        {
            key:
                value

            for key, value
            in row.items()

            if key
            != "stdout"
        }

        for row
        in scenarios
    ],

    "run_isolation": {
        "stage3_scanned_ids":
            sorted(
                seen_stage3_ids
            ),

        "stage3_summary":
            {
                str(
                    key
                ):
                    bool(
                        value
                    )

                for key, value
                in stage3_scan_summary.items()
            },

        "stage4_chunk_summary":
            {
                str(
                    key
                ):
                    int(
                        value
                    )

                for key, value
                in stage4_chunk_summary.items()
            },

        "stage4_outputs":
            stage4_outputs,

        "references_collected_from_preexisting_corpus":
            collected_ref_serialized,

        "stale_32010R1093_found":
            stale_32010R1093_found,
    },

    "static_observations": {
        key:
            bool(
                value
            )

        for key, value
        in static_observations.items()
    },

    "checks": {
        key:
            bool(
                value
            )

        for key, value
        in checks.items()
    },

    "classification":
        classification,

    "interpretation": {
        "pass_semantics":
            (
                "PASS means the current runtime contract was reproduced. "
                "For defect-oriented checks, PASS confirms the defect; "
                "it does not certify desirable behaviour."
            ),

        "network_used":
            False,

        "production_data_modified":
            False,

        "production_code_modified":
            False,
    },
}


SUMMARY_JSON.write_text(
    json.dumps(
        summary,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# =============================================================================
# 12. FINAL REPORT
# =============================================================================

print()
print("=" * 120)
print("6. CLASSIFICATION")
print("=" * 120)


for key, value in (
    classification.items()
):

    print(
        key,
        "=>",
        value,
    )


print()
print("=" * 120)
print("7. SAFETY")
print("=" * 120)

print(
    "Network used : False"
)

print(
    "Production data modified : False"
)

print(
    "Production code modified : False"
)

print(
    "Temporary filesystem only for isolation tests : True"
)


print()
print("=" * 120)
print("OUTPUTS")
print("=" * 120)

print(
    "Summary :",
    SUMMARY_JSON,
)

print(
    "Orchestration scenarios :",
    SCENARIO_CSV,
)

print(
    "Run isolation audit :",
    ISOLATION_CSV,
)

print("=" * 120)
print("FIN")
print("=" * 120)