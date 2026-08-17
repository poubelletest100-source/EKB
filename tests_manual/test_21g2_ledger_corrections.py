from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

RUN_LOG = (
    PROJECT_ROOT
    / "full_run_20260814_output.txt"
)

STAGE1_CSV = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_21g_stage1_manifest.csv"
)

STAGE2_CSV = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_21g_stage2_ledger.csv"
)

OUTPUT_STAGE2 = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_21g2_stage2_ledger_corrected.csv"
)

OUTPUT_SUMMARY = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_21g2_summary.md"
)


print("=" * 120)
print("TEST 21g2 — CORRECTIONS MÉTHODOLOGIQUES DU LEDGER 21g")
print("=" * 120)


# =============================================================================
# LOAD
# =============================================================================

stage1 = pd.read_csv(
    STAGE1_CSV
)

stage2 = pd.read_csv(
    STAGE2_CSV
)

log_text = RUN_LOG.read_text(
    encoding="utf-8",
    errors="replace",
)

log_lines = log_text.splitlines()


# =============================================================================
# 1. XMLParsedAsHTMLWarning — VRAIES ÉMISSIONS
# =============================================================================

warning_lines = [
    line
    for line in log_lines
    if ": XMLParsedAsHTMLWarning:" in line
]

eli_warning_lines = [
    line
    for line in warning_lines
    if "eli_scraper.py" in line
]

xml_warning_lines = [
    line
    for line in warning_lines
    if "xml_parser.py" in line
]


print()
print("=" * 120)
print("1. XMLParsedAsHTMLWarning")
print("=" * 120)

print(
    "Actual warning emissions :",
    len(warning_lines),
)

print(
    "eli_scraper warnings :",
    len(eli_warning_lines),
)

print(
    "xml_parser warnings :",
    len(xml_warning_lines),
)


# =============================================================================
# 2. CLASSIFICATION DIAGNOSTIC POST-RUN
# =============================================================================

def bool_value(value):

    if pd.isna(value):
        return None

    text = str(value).strip().lower()

    if text in {
        "true",
        "1",
    }:
        return True

    if text in {
        "false",
        "0",
    }:
        return False

    return None


diagnostic_classes = []


for _, row in stage2.iterrows():

    requested = str(
        row["requested_celex"]
    )

    status = str(
        row["diagnostic_current_status"]
    )

    identity_match = bool_value(
        row[
            "diagnostic_current_identity_match"
        ]
    )

    id_local = row[
        "diagnostic_current_id_local"
    ]

    target = row[
        "diagnostic_current_target_base"
    ]


    if status != "OK":

        classification = (
            "POST_RUN_RESOLUTION_FAILURE"
        )

    elif identity_match is True:

        classification = (
            "POST_RUN_IDENTITY_EXACT"
        )

    elif (
        pd.notna(id_local)
        and pd.isna(target)
    ):

        classification = (
            "POST_RUN_ID_LOCAL_FORMAT_ANOMALY"
        )

    elif (
        pd.notna(target)
        and str(target) != requested
    ):

        classification = (
            "POST_RUN_IDENTITY_SUBSTITUTION"
        )

    else:

        classification = (
            "POST_RUN_IDENTITY_UNCLASSIFIED"
        )


    diagnostic_classes.append(
        classification
    )


stage2[
    "diagnostic_corrected_classification"
] = diagnostic_classes


diag_counts = (
    stage2[
        "diagnostic_corrected_classification"
    ]
    .value_counts()
    .to_dict()
)


print()
print("=" * 120)
print("2. CLASSIFICATION POST-RUN CORRIGÉE")
print("=" * 120)


for key, value in sorted(
    diag_counts.items()
):

    print(
        key,
        ":",
        value,
    )


substitutions = stage2[
    stage2[
        "diagnostic_corrected_classification"
    ]
    == "POST_RUN_IDENTITY_SUBSTITUTION"
]


format_anomalies = stage2[
    stage2[
        "diagnostic_corrected_classification"
    ]
    == "POST_RUN_ID_LOCAL_FORMAT_ANOMALY"
]


resolution_failures = stage2[
    stage2[
        "diagnostic_corrected_classification"
    ]
    == "POST_RUN_RESOLUTION_FAILURE"
]


print()
print("SUBSTITUTIONS :")

for _, row in substitutions.sort_values(
    "requested_celex"
).iterrows():

    print(
        row["requested_celex"],
        "->",
        row[
            "diagnostic_current_target_base"
        ],
        "| id_local=",
        row[
            "diagnostic_current_id_local"
        ],
        "| ELI=",
        row[
            "diagnostic_current_eli_url"
        ],
    )


print()
print("FORMAT ANOMALIES :")

for _, row in format_anomalies.iterrows():

    print(
        row["requested_celex"],
        "| id_local=",
        row[
            "diagnostic_current_id_local"
        ],
        "| ELI=",
        row[
            "diagnostic_current_eli_url"
        ],
    )


print()
print("RESOLUTION FAILURES :")

for _, row in resolution_failures.sort_values(
    "requested_celex"
).iterrows():

    print(
        row["requested_celex"],
        "| status=",
        row[
            "diagnostic_current_status"
        ],
    )


# =============================================================================
# 3. CORRIGER LES FLAGS
# =============================================================================

corrected_flags = []


for _, row in stage2.iterrows():

    flags = []


    original_flags = str(
        row.get(
            "flags",
            "",
        )
    )

    if (
        "ROOT_NO_FINAL_FOLDER"
        in original_flags
    ):
        flags.append(
            "ROOT_NO_FINAL_FOLDER"
        )

    if (
        "RUN_ELI_NOT_FOUND"
        in original_flags
    ):
        flags.append(
            "RUN_ELI_NOT_FOUND"
        )

    if (
        "RUN_CELEX_EXTRACTION_FAILED"
        in original_flags
    ):
        flags.append(
            "RUN_CELEX_EXTRACTION_FAILED"
        )

    if (
        "FINAL_NO_MANIFESTATIONS"
        in original_flags
    ):
        flags.append(
            "FINAL_NO_MANIFESTATIONS"
        )


    diag_class = row[
        "diagnostic_corrected_classification"
    ]


    if (
        diag_class
        == "POST_RUN_IDENTITY_SUBSTITUTION"
    ):

        flags.append(
            "POST_RUN_IDENTITY_SUBSTITUTION"
        )

    elif (
        diag_class
        == "POST_RUN_ID_LOCAL_FORMAT_ANOMALY"
    ):

        flags.append(
            "POST_RUN_ID_LOCAL_FORMAT_ANOMALY"
        )

    elif (
        diag_class
        == "POST_RUN_RESOLUTION_FAILURE"
    ):

        flags.append(
            "POST_RUN_RESOLUTION_FAILURE"
        )


    corrected_flags.append(
        " | ".join(flags)
    )


stage2[
    "flags_corrected"
] = corrected_flags


# =============================================================================
# 4. STAGE1 DEPTH2 / DEPTH3
# =============================================================================

depth2 = stage1[
    stage1["depth"] == 2
]

depth3 = stage1[
    stage1["depth"] == 3
]


depth2_supported = depth2[
    depth2[
        "supported_rld_celex"
    ].astype(str).str.lower()
    == "true"
]


depth2_external = depth2[
    depth2[
        "supported_rld_celex"
    ].astype(str).str.lower()
    != "true"
]


depth3_supported = depth3[
    depth3[
        "supported_rld_celex"
    ].astype(str).str.lower()
    == "true"
]


depth3_external = depth3[
    depth3[
        "supported_rld_celex"
    ].astype(str).str.lower()
    != "true"
]


stage2_no_manifest = stage2[
    stage2[
        "stage1_manifest_occurrences"
    ]
    == 0
]


print()
print("=" * 120)
print("3. STAGE1 → STAGE2")
print("=" * 120)

print(
    "depth2 total :",
    len(depth2),
)

print(
    "depth2 supported CELEX :",
    len(depth2_supported),
)

print(
    "depth2 external/non-CELEX :",
    len(depth2_external),
)

print(
    "depth3 total :",
    len(depth3),
)

print(
    "depth3 supported CELEX :",
    len(depth3_supported),
)

print(
    "depth3 external/non-CELEX :",
    len(depth3_external),
)

print(
    "Stage2 tasks without manifest node :",
    len(stage2_no_manifest),
)


for _, row in stage2_no_manifest.sort_values(
    "requested_celex"
).iterrows():

    print(
        "  ",
        row["requested_celex"],
        "| status=",
        row[
            "original_stage2_status"
        ],
    )


# =============================================================================
# 5. ASSERTIONS
# =============================================================================

checks = {
    "actual_xml_warnings_31":
        len(warning_lines) == 31,

    "eli_scraper_warnings_15":
        len(eli_warning_lines) == 15,

    "xml_parser_warnings_16":
        len(xml_warning_lines) == 16,

    "post_run_substitutions_8":
        len(substitutions) == 8,

    "post_run_format_anomalies_1":
        len(format_anomalies) == 1,

    "post_run_resolution_failures_9":
        len(resolution_failures) == 9,

    "depth2_supported_celex_235":
        len(depth2_supported) == 235,

    "depth2_external_5":
        len(depth2_external) == 5,

    "depth3_supported_celex_0":
        len(depth3_supported) == 0,

    "depth3_external_5":
        len(depth3_external) == 5,

    "stage2_without_manifest_5":
        len(stage2_no_manifest) == 5,
}


print()
print("=" * 120)
print("4. ASSERTIONS")
print("=" * 120)


for key, value in checks.items():

    print(
        key,
        "=>",
        "PASS"
        if value
        else "FAIL",
    )


# =============================================================================
# 6. SAVE CORRECTED CSV
# =============================================================================

stage2.to_csv(
    OUTPUT_STAGE2,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 7. SUMMARY MD
# =============================================================================

lines = []

lines.append(
    "# Test 21g2 — Corrections méthodologiques du ledger"
)

lines.append("")

lines.append(
    "## Warnings XML"
)

lines.append("")

lines.append(
    f"- Warnings réels : **{len(warning_lines)}**"
)

lines.append(
    f"- `eli_scraper.py` : **{len(eli_warning_lines)}**"
)

lines.append(
    f"- `xml_parser.py` : **{len(xml_warning_lines)}**"
)

lines.append("")

lines.append(
    "Le chiffre 93 du Test21g correspondait aux occurrences "
    "textuelles de la chaîne `XMLParsedAsHTMLWarning`, "
    "pas au nombre d'émissions de warning."
)

lines.append("")

lines.append(
    "## Diagnostic ELI post-run corrigé"
)

lines.append("")

lines.append(
    f"- Substitutions d'identité : **{len(substitutions)}**"
)

lines.append(
    f"- Anomalies de format id_local : **{len(format_anomalies)}**"
)

lines.append(
    f"- Échecs de résolution : **{len(resolution_failures)}**"
)

lines.append("")

lines.append(
    "## Stage1 vers Stage2"
)

lines.append("")

lines.append(
    f"- Depth2 : **{len(depth2)}**"
)

lines.append(
    f"- Depth2 CELEX supportés : **{len(depth2_supported)}**"
)

lines.append(
    f"- Depth2 externes/non-CELEX : **{len(depth2_external)}**"
)

lines.append(
    f"- Depth3 : **{len(depth3)}**"
)

lines.append(
    f"- Depth3 CELEX supportés : **{len(depth3_supported)}**"
)

lines.append(
    f"- Depth3 externes/non-CELEX : **{len(depth3_external)}**"
)

lines.append(
    f"- Tâches Stage2 sans nœud manifest : **{len(stage2_no_manifest)}**"
)

lines.append("")

lines.append(
    "Les cinq tâches Stage2 sans nœud manifest correspondent "
    "à des CELEX dont le PDF Stage1 a échoué, mais qui restent "
    "présents dans RTS_links et sont donc envoyés à Stage2."
)

lines.append("")

lines.append(
    "## Assertions"
)

lines.append("")


for key, value in checks.items():

    lines.append(
        f"- `{key}` : **"
        f"{'PASS' if value else 'FAIL'}**"
    )


OUTPUT_SUMMARY.write_text(
    "\n".join(lines),
    encoding="utf-8",
)


print()
print("=" * 120)
print("5. OUTPUTS")
print("=" * 120)

print(
    "Corrected Stage2 ledger :",
    OUTPUT_STAGE2,
)

print(
    "Corrected summary :",
    OUTPUT_SUMMARY,
)


print()
print("=" * 120)

if all(
    checks.values()
):

    print(
        "TEST 21g2 : PASS — ledger corrigé prêt "
        "pour la synthèse finale."
    )

else:

    print(
        "TEST 21g2 : ATTENTION — au moins une "
        "assertion doit être examinée."
    )

print("=" * 120)
print("FIN")
print("=" * 120)